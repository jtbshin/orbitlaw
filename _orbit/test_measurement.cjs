/* Offline browser regression: build with pages.py, then run with Node + Playwright. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { chromium } = require('playwright');

const root = path.resolve(__dirname, '..');
const site = path.join(root, '_site');
const baseRef = process.env.ORBIT_REVIEW_BASE || 'cdfa482a3a5e632c6fb661e5e39a1a66b6835f9f';
const baseline = execFileSync('git', ['show', baseRef + ':index.html'], { cwd: root });
const storageKey = 'orbitlaw.intake_campaign.v1';
const tags = '?utm_source=google&utm_medium=cpc&utm_campaign=c01';
const blank = { utm_source: '', utm_medium: '', utm_campaign: '' };
const google = { utm_source: 'google', utm_medium: 'cpc', utm_campaign: 'c01' };
let passed = 0;
let origin;

const server = http.createServer((req, res) => {
  const name = decodeURIComponent(new URL(req.url, 'http://local').pathname);
  if (name === '/__baseline/index.html') {
    res.setHeader('Content-Type', 'text/html; charset=utf-8');
    return res.end(baseline);
  }
  const file = path.resolve(site, '.' + (name === '/' ? '/index.html' : name));
  if (!file.startsWith(site + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    res.writeHead(404); return res.end();
  }
  res.setHeader('Content-Type', file.endsWith('.js') ? 'text/javascript; charset=utf-8' :
    file.endsWith('.css') ? 'text/css; charset=utf-8' :
    file.endsWith('.woff2') ? 'font/woff2' :
    file.endsWith('.html') ? 'text/html; charset=utf-8' : 'application/octet-stream');
  res.end(fs.readFileSync(file));
});

async function fixture(browser, options = {}) {
  const context = await browser.newContext();
  const requests = [];
  const external = [];
  const errors = [];
  const state = { reply: 'ok', hold: null, release: null };
  await context.addInitScript(({ blocked }) => {
    if (blocked) Object.defineProperty(window, 'sessionStorage', {
      get() { throw new Error('storage blocked for local test'); }
    });
    let callbacks;
    window.turnstile = {
      render(selector, config) { callbacks = config; return 'local-widget'; },
      execute() {
        if (window.__turnstileFailure) callbacks['error-callback']('LOCAL_TEST_FAILURE');
        else callbacks.callback('LOCAL_TEST_TOKEN');
      },
      reset() {}
    };
  }, { blocked: !!options.blocked });
  await context.route('**/*', async route => {
    const req = route.request();
    if (req.url().startsWith('https://orbitlaw-intake.eknc1004.workers.dev/')) {
      assert.equal(req.method(), 'POST');
      requests.push(req.postDataJSON());
      if (state.hold) await state.hold;
      const headers = { 'access-control-allow-origin': '*', 'content-type': 'application/json' };
      if (state.reply === 'network') return route.abort();
      if (state.reply === 'invalid') return route.fulfill({ status: 200, headers, body: 'invalid json' });
      return route.fulfill({ status: state.reply === 'http' ? 503 : 200, headers,
        body: JSON.stringify(state.reply === 'reject' ? { ok: false, error: 'UPSTREAM_REJECTED' } :
          { ok: true, receipt_id: 'LOCAL-ONLY-001' }) });
    }
    if (req.url().startsWith(origin + '/')) {
      if (options.missingHelper && req.url().endsWith('/campaign.js')) return route.abort();
      return route.continue();
    }
    external.push(req.url());
    return route.abort(); // Includes GA4, Google fonts and real Turnstile.
  });
  const page = await context.newPage();
  page.on('pageerror', error => errors.push(error.message));
  return { context, page, requests, external, errors, state };
}

async function choose(page, name, value) {
  await page.locator('label').filter({ has: page.locator(`input[name="${name}"][value="${value}"]`) }).click();
}

async function fill(page, intent = '유료상담', contact = '문자 먼저', deadline = '아니요') {
  await page.locator('[data-consult-open][data-consult-source="첫 화면"]').first().click();
  await choose(page, 'intent', intent);
  await page.locator('#case_summary').fill('실제 접수가 아닌 로컬 테스트입니다. 계약서 검토를 문의합니다.');
  await choose(page, 'urgency', deadline);
  await page.locator('#client_name').fill('로컬테스트');
  await choose(page, 'contact_preference', contact);
  await page.locator(contact === '이메일 회신' ? '#client_email' : '#client_phone')
    .fill(contact === '이메일 회신' ? 'local@example.invalid' : '01000000000');
  await page.locator('#privacyConsent').check();
}

async function success(page) {
  await page.waitForFunction(() => document.querySelector('#consultSuccess').classList.contains('visible'));
}

async function events(page) {
  return page.evaluate(() => window.dataLayer.filter(x => x[0] === 'event' && x[1] === 'consult_submit').map(x => x[2]));
}

function normalized(payload) {
  const copy = { ...payload };
  delete copy.form_started_at;
  delete copy.source_page; // Different local route for the original HTML.
  return copy;
}

async function test(name, work) {
  await work(); passed++; console.log('PASS ' + name);
}

(async () => {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  origin = 'http://127.0.0.1:' + server.address().port;
  const browser = await chromium.launch({ headless: true,
    ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
    args: ['--no-sandbox'] });
  try {
    const intents = [['유료상담', 'paid_consultation'], ['서류 작성·사건 위임', 'document_or_case'], ['미정', 'undecided']];
    const contacts = ['문자 먼저', '전화 가능', '이메일 회신'];
    const deadlines = ['아니요', '예', '잘 모르겠습니다'];
    for (const [intent, code] of intents) for (let i = 0; i < contacts.length; i++) {
      await test('original payload preserved: ' + intent + ' / ' + contacts[i], async () => {
        const results = [];
        for (const old of [true, false]) {
          const f = await fixture(browser);
          try {
            await f.page.goto(origin + (old ? '/__baseline/index.html' : '/index.html') + tags);
            await fill(f.page, intent, contacts[i], deadlines[i]);
            await f.page.locator('#consultSubmit').click(); await success(f.page);
            assert.equal(f.requests.length, 1);
            const submitted = await events(f.page);
            assert.equal(submitted.length, 1);
            if (!old) {
              assert.equal(submitted[0].inquiry_purpose, code);
              assert.equal('situation' in submitted[0], false);
              assert.deepEqual(Object.keys(submitted[0]).sort(), ['contact_preference', 'inquiry_purpose', 'source_button']);
              assert.equal(f.requests[0].situation, '기타·잘 모르겠음');
              assert.equal('inquiry_purpose' in f.requests[0], false);
            }
            assert.deepEqual(f.errors, []);
            results.push(normalized(f.requests[0]));
          } finally { await f.context.close(); }
        }
        assert.deepEqual(results[1], results[0]);
      });
    }
    await test('landing article → actual consultation link → preserved UTM in POST', async () => {
      const f = await fixture(browser);
      try {
        await f.page.goto(origin + '/question-001.html' + tags);
        const captured = await f.page.evaluate(key => JSON.parse(sessionStorage.getItem(key)).captured_at, storageKey);
        await f.page.locator('a[href="index.html#contact"]').first().click();
        await f.page.waitForURL('**/index.html#contact');
        assert.deepEqual(await f.page.evaluate(() => orbitCampaignParams()), google);
        assert.equal(await f.page.evaluate(key => JSON.parse(sessionStorage.getItem(key)).captured_at, storageKey), captured);
        await fill(f.page); await f.page.locator('#consultSubmit').click(); await success(f.page);
        for (const key of Object.keys(google)) assert.equal(f.requests[0][key], google[key]);
      } finally { await f.context.close(); }
    });
    await test('new campaign replaces entire bundle; missing campaign stays empty', async () => {
      const f = await fixture(browser);
      try {
        await f.page.goto(origin + '/index.html' + tags);
        await f.page.goto(origin + '/question-001.html?utm_source=naver_blog&utm_medium=referral');
        await f.page.goto(origin + '/index.html');
        assert.deepEqual(await f.page.evaluate(() => orbitCampaignParams()), {
          utm_source: 'naver_blog', utm_medium: 'referral', utm_campaign: '' });
      } finally { await f.context.close(); }
    });
    await test('partial/invalid new tags clear old attribution', async () => {
      const f = await fixture(browser);
      try {
        for (const invalid of ['?utm_source=naver', '?utm_source=google&utm_medium=cpc&utm_campaign=private%40example.invalid']) {
          await f.page.goto(origin + '/index.html' + tags);
          await f.page.goto(origin + '/question-001.html' + invalid);
          assert.deepEqual(await f.page.evaluate(() => orbitCampaignParams()), blank);
        }
      } finally { await f.context.close(); }
    });
    await test('expiry on navigation and while form is open', async () => {
      const f = await fixture(browser);
      try {
        await f.page.goto(origin + '/question-001.html' + tags);
        await f.page.evaluate(key => {
          const value = JSON.parse(sessionStorage.getItem(key)); value.captured_at -= 1800001;
          sessionStorage.setItem(key, JSON.stringify(value));
        }, storageKey);
        await f.page.goto(origin + '/index.html');
        assert.deepEqual(await f.page.evaluate(() => orbitCampaignParams()), blank);
        await f.page.goto(origin + '/index.html' + tags); await fill(f.page);
        await f.page.evaluate(() => { const now = Date.now(); Date.now = () => now + 1800001; });
        await f.page.locator('#consultSubmit').click(); await success(f.page);
        for (const key of Object.keys(blank)) assert.equal(f.requests[0][key], '');
      } finally { await f.context.close(); }
    });
    await test('blocked storage and missing helper both preserve direct intake', async () => {
      for (const options of [{ blocked: true }, { missingHelper: true }]) {
        const f = await fixture(browser, options);
        try {
          await f.page.goto(origin + '/index.html' + tags); await fill(f.page);
          await f.page.locator('#consultSubmit').click(); await success(f.page);
          for (const key of Object.keys(google)) assert.equal(f.requests[0][key], google[key]);
          assert.deepEqual(f.errors, []);
        } finally { await f.context.close(); }
      }
    });
    await test('corrupt storage, no tags and separate tab return empty attribution', async () => {
      const f = await fixture(browser);
      try {
        await f.page.goto(origin + '/index.html');
        assert.deepEqual(await f.page.evaluate(() => orbitCampaignParams()), blank);
        await f.page.evaluate(key => sessionStorage.setItem(key, '{bad-json'), storageKey);
        await f.page.reload();
        assert.deepEqual(await f.page.evaluate(() => orbitCampaignParams()), blank);
        await f.page.goto(origin + '/index.html' + tags);
        const second = await f.context.newPage(); await second.goto(origin + '/index.html');
        assert.deepEqual(await second.evaluate(() => orbitCampaignParams()), blank);
      } finally { await f.context.close(); }
    });
    await test('validation and Turnstile failure never create successful submissions', async () => {
      const f = await fixture(browser);
      try {
        await f.page.goto(origin + '/index.html');
        await f.page.locator('[data-consult-open][data-consult-source="첫 화면"]').first().click();
        await f.page.locator('#consultSubmit').click();
        assert.equal(f.requests.length, 0); assert.deepEqual(await events(f.page), []);
        await f.page.locator('#consultClose').click(); await fill(f.page);
        await f.page.evaluate(() => { window.__turnstileFailure = true; });
        await f.page.locator('#consultSubmit').click();
        await f.page.waitForFunction(() => document.querySelector('#consultStatus').textContent.includes('실패'));
        assert.equal(f.requests.length, 0); assert.deepEqual(await events(f.page), []);
        assert.equal(await f.page.locator('#consultSubmit').isEnabled(), true);
      } finally { await f.context.close(); }
    });
    for (const reply of ['reject', 'http', 'invalid', 'network']) {
      await test('failed submission emits no success and can retry: ' + reply, async () => {
        const f = await fixture(browser);
        try {
          await f.page.goto(origin + '/index.html' + tags); await fill(f.page);
          f.state.reply = reply; await f.page.locator('#consultSubmit').click();
          await f.page.waitForFunction(() => document.querySelector('#consultStatus').textContent.includes('오류'));
          assert.deepEqual(await events(f.page), []);
          assert.equal(await f.page.locator('#consultSubmit').isEnabled(), true);
          await choose(f.page, 'intent', '미정'); f.state.reply = 'ok';
          await f.page.locator('#consultSubmit').click(); await success(f.page);
          assert.equal(f.requests.length, 2);
          assert.equal((await events(f.page))[0].inquiry_purpose, 'undecided');
        } finally { await f.context.close(); }
      });
    }
    await test('in-flight intent snapshot and duplicate-submit guard', async () => {
      const f = await fixture(browser);
      try {
        await f.page.goto(origin + '/index.html'); await fill(f.page);
        f.state.hold = new Promise(resolve => { f.state.release = resolve; });
        await f.page.locator('#consultSubmit').click();
        await f.page.waitForTimeout(50);
        assert.equal(f.requests.length, 1);
        assert.equal(await f.page.locator('#consultSubmit').isDisabled(), true);
        await choose(f.page, 'intent', '미정');
        await f.page.evaluate(() => document.querySelector('#consultForm').requestSubmit());
        f.state.release(); await success(f.page);
        assert.equal(f.requests.length, 1);
        assert.equal((await events(f.page))[0].inquiry_purpose, 'paid_consultation');
        assert.ok(f.requests[0].case_summary.startsWith('[문의 목적: 유료상담]'));
      } finally { await f.context.close(); }
    });
    for (const width of [1440, 981, 980, 390]) {
      await test('fixed contact links after scrolling at ' + width + 'px', async () => {
        const f = await fixture(browser);
        const page = f.page;
        try {
          await page.setViewportSize({ width, height: 800 });
          await page.goto(origin + '/question-001.html' + tags);
          const dock = page.locator('.dock');
          assert.equal(await dock.locator('a').count(), 3);
          assert.equal(await dock.locator('.dock-tel').getAttribute('href'), 'tel:01046879128');
          assert.equal(await dock.locator('.dock-chat').getAttribute('href'), 'https://open.kakao.com/o/sQyeDNvh');
          const checkDock = () => dock.evaluate(el => {
            const r = el.getBoundingClientRect();
            return getComputedStyle(el).position === 'fixed' &&
              (innerWidth > 980 ? Math.abs(r.right - document.body.getBoundingClientRect().right) < 1 &&
                Math.abs(r.top + r.height / 2 - innerHeight / 2) < 1 : Math.abs(r.bottom - innerHeight) < 1) &&
              [...el.children].every(a => {
                const b = a.getBoundingClientRect();
                return b.width >= 44 && b.height >= 44 &&
                  a.contains(document.elementFromPoint(b.x + b.width/2, b.y + b.height/2));
              });
          });
          assert.ok(await checkDock());
          await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight / 2));
          assert.ok(await checkDock());
          await dock.locator('.dock-submit').click();
          await page.locator('#consultForm').waitFor({ state: 'visible' });
          assert.equal(await page.locator('#consultSourceButton').inputValue(), '플로팅 버튼');
          assert.deepEqual(await page.evaluate(() => orbitCampaignParams()), google);
          await page.locator('#consultClose').click();
          await dock.locator('.dock-submit').click();
          assert.ok(await page.locator('#consultForm').isVisible());
          assert.equal(f.requests.length, 0);
        } finally { await f.context.close(); }
      });
    }
    await test('existing telephone and Kakao click events remain single events', async () => {
      const f = await fixture(browser);
      try {
        await f.page.goto(origin + '/index.html');
        await f.page.evaluate(() => {
          document.addEventListener('click', event => event.preventDefault(), true);
          document.querySelector('a[href^="tel:"]').click();
          document.querySelector('a[href*="open.kakao.com"]').click();
        });
        const clicks = await f.page.evaluate(() => window.dataLayer.filter(x =>
          x[0] === 'event' && ['tel_click', 'kakao_click'].includes(x[1])).map(x => x[1]));
        assert.deepEqual(clicks, ['tel_click', 'kakao_click']);
        assert.equal(f.requests.length, 0);
      } finally { await f.context.close(); }
    });
    for (const file of fs.readdirSync(site).filter(name => name.endsWith('.html') && !name.startsWith('naver'))) {
      const html = fs.readFileSync(path.join(site, file), 'utf8');
      // The privacy notice is intentionally published without analytics.
      if (file === 'privacy.html') {
        assert.doesNotMatch(html, /campaign\.js|naver-conversion\.js|googletagmanager\.com/);
        continue;
      }
      assert.equal(html.split('<script src="campaign.js"></script>').length - 1, 1, file);
    }
    console.log(`All ${passed} browser scenarios passed; real intake and analytics traffic blocked.`);
  } finally { await browser.close(); await new Promise(resolve => server.close(resolve)); }
})().catch(error => { console.error(error); process.exitCode = 1; server.close(); });
