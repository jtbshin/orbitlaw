'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const { webcrypto } = require('node:crypto');
const root = path.resolve(__dirname, '..');
const original = fs.readFileSync(path.join(root, 'naver-conversion.js'), 'utf8');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');

function fixture(options = {}) {
  const requests = [], conversions = [], pvs = [], storage = options.storage || new Map();
  const elements = [];
  function element(tag) {
    const e = { tag, children: [], handlers: {}, hidden: false, style: {},
      appendChild(child) { this.children.push(child); elements.push(child); },
      setAttribute() {}, addEventListener(name, fn) { this.handlers[name] = fn; } };
    return e;
  }
  const document = { readyState: 'complete', referrer: options.referrer || '',
    createElement: element, querySelector() { return options.existing ? {} : null; },
    body: element('body'), head: { appendChild(script) {
      requests.push(script);
      if (options.blockSdk) return script.onerror();
      context.wcs = { inflow(domain) { assert.equal(domain, 'orbitlaw.co.kr'); },
        trans(data) { conversions.push(JSON.parse(JSON.stringify(data))); if (options.throwSend) throw Error('vendor'); } };
      context.wcs_do = () => pvs.push('pv');
      queueMicrotask(() => script.onload());
    } } };
  const context = { document, URL, TextEncoder, Uint8Array, Date, Set, Promise,
    setTimeout, clearTimeout, crypto: webcrypto,
    sessionStorage: { getItem(key) { if (options.noStorage) throw Error('blocked'); return storage.get(key) || null; },
      setItem(key, value) { if (options.noStorage) throw Error('blocked'); storage.set(key, value); } },
    location: new URL(options.url || 'https://orbitlaw.co.kr/?NaPm=ct%3Dx%7Cci%3Dy') };
  context.window = context;
  vm.createContext(context);
  let source = original;
  if (!options.disabled) source = source.replace('enabled: false', 'enabled: true')
    .replace("accountId: ''", "accountId: 's_LOCAL_TEST'")
    .replace('privacyReviewed: false', 'privacyReviewed: true')
    .replace("noticeText: ''", "noticeText: 'Offline test notice'");
  vm.runInContext(source, context);
  return { context, api: context.orbitNaverConversion, requests, conversions, pvs, storage, elements };
}

test('proposal disabled: zero SDK loads even after consent', async () => {
  const f = fixture({ disabled: true });
  f.api.setConsent(true);
  assert.equal(await f.api.lead('R1'), false);
  assert.equal(f.requests.length, 0);
});
test('no consent, refusal and later consent do not replay old success', async () => {
  const f = fixture();
  assert.equal(await f.api.lead('R1'), false);
  f.api.setConsent(false);
  assert.equal(await f.api.lead('R2'), false);
  f.api.setConsent(true);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(f.conversions.length, 0);
});
test('one pageview; only lead; no receipt, amounts or form fields', async () => {
  const f = fixture(); f.api.setConsent(true);
  assert.equal(await f.api.lead('INTERNAL-RECEIPT'), true);
  assert.deepEqual(f.conversions, [{ type: 'lead' }]);
  assert.deepEqual(f.pvs, ['pv']);
  assert.equal(f.requests.length, 1);
  assert.equal(JSON.stringify([...f.storage]).includes('INTERNAL-RECEIPT'), false);
});
test('concurrent duplicates and reload with same receipt are suppressed', async () => {
  const f = fixture(); f.api.setConsent(true);
  await Promise.all([f.api.lead('R1'), f.api.lead('R1')]);
  assert.equal(f.conversions.length, 1);
  const second = fixture({ storage: f.storage });
  assert.equal(await second.api.lead('R1'), false);
  assert.equal(second.conversions.length, 0);
});
test('different receipts count independently; storage blocked still deduplicates in memory', async () => {
  const f = fixture({ noStorage: true }); f.api.setConsent(true);
  await f.api.lead('R1'); await f.api.lead('R1'); await f.api.lead('R2');
  assert.equal(f.conversions.length, 2);
});
test('parallel different receipts both remain deduplicated after reload', async () => {
  const f = fixture(); f.api.setConsent(true);
  await Promise.all([f.api.lead('R1'), f.api.lead('R2')]);
  const second = fixture({ storage: f.storage });
  await second.api.lead('R1'); await second.api.lead('R2');
  assert.equal(second.conversions.length, 0);
});
test('SDK failure and uncertain send do not retry', async () => {
  for (const opts of [{ blockSdk: true }, { throwSend: true }]) {
    const f = fixture(opts); f.api.setConsent(true);
    assert.equal(await f.api.lead('R1'), false);
    assert.equal(await f.api.lead('R1'), false);
    assert.ok(f.conversions.length <= 1);
  }
});
test('withdrawal before SDK ready blocks conversion', async () => {
  const f = fixture(); f.api.setConsent(true);
  const sent = f.api.lead('R1'); f.api.setConsent(false);
  assert.equal(await sent, false);
  assert.equal(f.conversions.length, 0);
});
test('sensitive URL/referrer, previews, HTTP and existing WCS block loading', async () => {
  for (const opts of [
    { url: 'https://orbitlaw.co.kr/?client_phone=01012345678' },
    { url: 'https://orbitlaw.co.kr/?utm_campaign=%ED%98%95%EC%82%AC' },
    { url: 'https://orbitlaw.co.kr/#contact@example.com' },
    { referrer: 'https://example.com/?case_summary=private' },
    { url: 'https://preview.invalid/' }, { url: 'http://orbitlaw.co.kr/' }, { existing: true }
  ]) {
    const f = fixture(opts); f.api.setConsent(true);
    assert.equal(await f.api.lead('R1'), false);
    assert.equal(f.requests.length, 0);
  }
});

function intake(reply, options = {}) {
  const source = html.slice(html.indexOf('  async function sendPayload(token)'), html.indexOf("  document.querySelectorAll('[data-consult-open]')"));
  const state = { posts: 0, events: [], visible: false, errors: '' };
  const classes = () => ({ add(name) { if (name === 'visible') state.visible = true; } });
  const context = { pendingPayload: { source_button: 'test', contact_preference: '문자 먼저', case_summary: 'PRIVATE' },
    isSubmitting: true, pendingInquiryPurpose: 'paid_consultation', pendingSubmissionId: 'attempt:1',
    INTAKE_ENDPOINT: 'https://invalid.test/', JSON, Error, String, console: { error() {} },
    fetch: async () => { state.posts++; if (options.network) throw Error('network'); return reply; },
    form: { classList: classes() }, success: { classList: classes() }, receipt: {}, dialog: { scrollTo() {} },
    status: { set textContent(value) { state.errors = value; } }, submitBtn: {},
    trackEvent(name, params, receipt) { state.events.push({ name, params, receipt }); },
    turnstileWidgetId: null, window: {} };
  vm.createContext(context); vm.runInContext(source, context);
  return { state, context };
}
test('intake counts after server success only; duplicate callback makes one POST', async () => {
  const f = intake({ ok: true, json: async () => ({ ok: true, receipt_id: 'R1' }) });
  await Promise.all([f.context.sendPayload('t'), f.context.sendPayload('t')]);
  assert.equal(f.state.posts, 1); assert.equal(f.state.visible, true);
  assert.equal(f.state.events.filter(e => e.name === 'consult_submit').length, 1);
  assert.equal(f.state.events[0].receipt, 'R1');
});
test('HTTP, rejected, invalid JSON and network errors never count a conversion', async () => {
  const replies = [
    [{ ok: false, json: async () => ({ ok: true }) }, {}],
    [{ ok: true, json: async () => ({ ok: false }) }, {}],
    [{ ok: true, json: async () => ({ ok: 'false' }) }, {}],
    [{ ok: true, json: async () => { throw Error('json'); } }, {}],
    [null, { network: true }]
  ];
  for (const [reply, options] of replies) {
    const f = intake(reply, options); await f.context.sendPayload('t');
    assert.equal(f.state.visible, false);
    assert.equal(f.state.events.some(e => e.name === 'consult_submit'), false);
  }
});
test('GA4/vendor exception isolation preserves stored success and limits Naver to consult_submit', async () => {
  const start = html.indexOf('  function trackEvent(');
  const code = html.slice(start, html.indexOf('  function campaignParams()', start));
  const context = { window: { gtag() { throw Error('blocked'); }, orbitNaverConversion: {
    lead() { throw Error('vendor'); }
  } } };
  vm.createContext(context); vm.runInContext(code, context);
  for (const name of ['consult_submit', 'tel_click', 'kakao_click', 'consult_open', 'consult_submit_error']) {
    assert.doesNotThrow(() => context.trackEvent(name, {}, 'R1'));
  }
  let leads = 0;
  context.window.orbitNaverConversion.lead = async () => { leads++; };
  for (const name of ['tel_click', 'kakao_click', 'consult_open']) context.trackEvent(name, {}, 'R1');
  assert.equal(leads, 0);
});
