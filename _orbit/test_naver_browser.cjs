/* All URLs are intercepted. No real intake, analytics or vendor requests leave the browser. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const tracker = fs.readFileSync(path.join(root, 'naver-conversion.js'), 'utf8');
const campaign = fs.readFileSync(path.join(root, 'campaign.js'), 'utf8');
async function run(browser, options) {
  const context = await browser.newContext();
  const events = [], requests = [];
  let posts = 0;
  await context.addInitScript(() => {
    let callbacks;
    window.turnstile = { render(_, c) { callbacks = c; return 'offline'; }, reset() {}, execute() {
      callbacks.callback('OFFLINE'); callbacks.callback('OFFLINE-DUPLICATE');
    } };
    window.__naverCalls = [];
  });
  await context.route('**/*', async route => {
    const url = route.request().url(); requests.push(url);
    if (url.startsWith('https://orbitlaw-intake.eknc1004.workers.dev/')) {
      posts++;
      return route.fulfill({ contentType: 'application/json', headers: { 'access-control-allow-origin': '*' },
        body: JSON.stringify(options.reject ? { ok: false, error: 'UPSTREAM_REJECTED' } : { ok: true, receipt_id: 'OFFLINE-001' }) });
    }
    if (url.startsWith('https://wcs.naver.net/')) {
      if (options.blocked) return route.abort();
      return route.fulfill({ contentType: 'text/javascript', body:
        `window.wcs={inflow:function(){},trans:function(c){window.__naverCalls.push(c);${options.throwVendor ? 'throw Error("offline vendor");' : ''}}};window.wcs_do=function(){};` });
    }
    const u = new URL(url);
    if (u.hostname === 'orbitlaw.co.kr' && u.pathname === '/') return route.fulfill({ contentType: 'text/html', body: html });
    if (u.hostname === 'orbitlaw.co.kr' && u.pathname === '/campaign.js') return route.fulfill({ contentType: 'text/javascript', body: campaign });
    if (u.hostname === 'orbitlaw.co.kr' && u.pathname === '/naver-conversion.js') {
      const source = options.disabled ? tracker : tracker.replace('enabled: false', 'enabled: true')
        .replace("accountId: ''", "accountId: 's_OFFLINE'").replace('privacyReviewed: false', 'privacyReviewed: true')
        .replace("noticeText: ''", "noticeText: 'Offline approved notice'");
      return route.fulfill({ contentType: 'text/javascript', body: source });
    }
    return route.abort();
  });
  const page = await context.newPage();
  page.on('pageerror', err => events.push(err.message));
  await page.goto('https://orbitlaw.co.kr/?NaPm=ct%3Dx%7Cci%3Dy');
  if (!options.disabled) await page.getByRole('button', { name: options.refuse ? '동의하지 않음' : '측정에 동의', exact: true }).click();
  await page.locator('[data-consult-open][data-consult-source="첫 화면"]').first().click();
  for (const [name, value] of [['intent', '유료상담'], ['urgency', '아니요'], ['contact_preference', '문자 먼저']]) {
    await page.locator('label').filter({ has: page.locator(`input[name="${name}"][value="${value}"]`) }).click();
  }
  await page.locator('#case_summary').fill('외부 전송 없이 검증하는 가상 상담 접수 내용입니다.');
  await page.locator('#client_name').fill('오프라인검증');
  await page.locator('#client_phone').fill('01000000000');
  await page.locator('#privacyConsent').check();
  await page.locator('#consultSubmit').click();
  await page.waitForFunction(reject => reject ? document.querySelector('#consultStatus').textContent.length > 0 :
    document.querySelector('#consultSuccess').classList.contains('visible'), !!options.reject);
  await page.waitForTimeout(150);
  const result = await page.evaluate(() => ({ calls: window.__naverCalls, success: document.querySelector('#consultSuccess').classList.contains('visible'),
    events: window.dataLayer.filter(x => x[0] === 'event' && x[1] === 'consult_submit').length }));
  assert.equal(posts, 1, 'duplicate Turnstile callback must not submit twice');
  assert.equal(result.success, !options.reject);
  assert.equal(result.events, options.reject ? 0 : 1);
  assert.equal(result.calls.length, options.disabled || options.refuse || options.reject || options.blocked ? 0 : 1);
  assert.equal(events.length, 0, JSON.stringify(events));
  if (options.disabled || options.refuse) assert.equal(requests.some(url => url.includes('wcs.naver.net')), false);
  await context.close();
}
(async () => {
  const browser = await chromium.launch({ ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}), headless: true, args: ['--no-sandbox'] });
  try {
    for (const options of [{ disabled: true }, { refuse: true }, {}, { reject: true }, { blocked: true }, { throwVendor: true }]) {
      await run(browser, options); console.log('PASS browser ' + JSON.stringify(options));
    }
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
