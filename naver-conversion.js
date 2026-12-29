/* Review proposal. Disabled until the installation mail and privacy notice are verified. */
(function () {
  'use strict';
  if (window.orbitNaverConversion) return;
  const config = {
    enabled: false,
    accountId: '', // Naver common key (wa); NOT customer ID or an API secret.
    privacyReviewed: false,
    noticeText: '', // Final notice: recipient, purpose, fields, retention, refusal/withdrawal.
    domain: 'orbitlaw.co.kr'
  };
  const choiceKey = 'orbitlaw.naver.choice.v1';
  const seenKey = 'orbitlaw.naver.sent.v1';
  const ttl = 30 * 60 * 1000;
  const seen = new Set();
  let consent = false;
  let consentUntil = 0;
  let generation = 0;
  let loading = null;
  let initialized = false;
  let panel;

  function read(key) {
    try { return JSON.parse(window.sessionStorage.getItem(key)); } catch (_) { return null; }
  }
  function write(key, value) {
    try { window.sessionStorage.setItem(key, JSON.stringify(value)); } catch (_) {}
  }
  function enabled() {
    return config.enabled && config.privacyReviewed && config.noticeText.trim() &&
      /^[a-zA-Z0-9_-]+$/.test(config.accountId) && window.location.protocol === 'https:' &&
      ['orbitlaw.co.kr', 'www.orbitlaw.co.kr'].includes(window.location.hostname);
  }
  function safeUrl(value) {
    if (!value) return true;
    try {
      const u = new URL(value);
      if (!['http:', 'https:'].includes(u.protocol) || u.username || u.password) return false;
      if (!/^\/(?:[a-zA-Z0-9_./-]*)$/.test(u.pathname)) return false;
      if (u.hash && !/^#[a-zA-Z0-9_-]+$/.test(u.hash)) return false;
      for (const [key, val] of u.searchParams) {
        if (key === 'NaPm' && /^[a-zA-Z0-9_=.~%|:-]{1,2000}$/.test(val)) continue;
        if (['utm_source', 'utm_medium', 'utm_campaign'].includes(key) &&
            /^[a-zA-Z0-9_.-]{1,100}$/.test(val)) continue;
        // Unknown parameters may contain names, telephone numbers or case details.
        return false;
      }
      return true;
    } catch (_) { return false; }
  }
  function allowed() {
    return !!enabled() && consent && Date.now() < consentUntil &&
      safeUrl(window.location.href) && safeUrl(document.referrer);
  }
  function ready() {
    if (!allowed()) return Promise.resolve(false);
    if (loading) return loading;
    // A second WCS installation must be removed deliberately, never initialized twice.
    if (window.wcs || document.querySelector('script[src*="wcs.naver.net"]')) {
      return Promise.resolve(false);
    }
    loading = new Promise(resolve => {
      const script = document.createElement('script');
      script.src = 'https://wcs.naver.net/wcslog.js';
      script.async = true;
      script.referrerPolicy = 'origin';
      let settled = false;
      const timer = setTimeout(() => finish(false), 8000);
      function finish(value) {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        resolve(value);
      }
      script.onerror = () => finish(false);
      script.onload = () => {
        if (settled || !allowed()) return finish(false);
        try {
          if (!window.wcs || typeof window.wcs.trans !== 'function' ||
              typeof window.wcs_do !== 'function') return finish(false);
          window.wcs_add = window.wcs_add || {};
          window.wcs_add.wa = config.accountId;
          window.wcs.inflow(config.domain);
          window.wcs_do(); // One PV per document, before any conversion.
          initialized = true;
          finish(true);
        } catch (_) { finish(false); }
      };
      document.head.appendChild(script);
    });
    return loading;
  }
  async function lead(receiptId) {
    // Do not queue or replay inquiries made before consent.
    if (!allowed() || typeof receiptId !== 'string' || !receiptId) return false;
    const epoch = generation;
    let key = receiptId; // Memory-only fallback if browser digest is unavailable.
    let persistent = false;
    try {
      const digest = await window.crypto.subtle.digest('SHA-256', new TextEncoder().encode(receiptId));
      key = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, '0')).join('');
      persistent = !receiptId.startsWith('attempt:');
    } catch (_) {}
    if (!allowed() || epoch !== generation || seen.has(key)) return false;
    let saved = read(seenKey);
    saved = saved && saved.until > Date.now() && Array.isArray(saved.ids) ? saved : { until: Date.now() + ttl, ids: [] };
    if (persistent && saved.ids.includes(key)) return false;
    seen.add(key); // Claim before SDK loading; concurrent success handlers cannot race.
    if (!await ready() || !initialized || !allowed() || epoch !== generation) return false;
    if (persistent) {
      // Re-read after the await so parallel distinct receipts do not overwrite each other.
      const latest = read(seenKey);
      if (latest && latest.until > Date.now() && Array.isArray(latest.ids)) saved = latest;
      if (saved.ids.includes(key)) return false;
      saved.ids.push(key);
      write(seenKey, { until: saved.until, ids: saved.ids.slice(-100) });
    }
    try {
      window.wcs.trans({ type: 'lead' }); // No contact details, receipt, value or case type.
      return true; // SDK invocation, not a delivery acknowledgement.
    } catch (_) { return false; } // No retry after an uncertain send.
  }
  function setConsent(granted) {
    generation++;
    consent = granted === true;
    consentUntil = Date.now() + ttl;
    write(choiceKey, { granted: consent, until: consentUntil });
    if (panel) panel.hidden = true;
    if (consent) void ready().catch(function () {});
  }
  function settings() { if (panel) panel.hidden = false; }
  window.orbitNaverConversion = Object.freeze({ lead, setConsent, settings });

  function mount() {
    if (!enabled()) return;
    const saved = read(choiceKey);
    if (saved && saved.until > Date.now() && saved.until <= Date.now() + ttl) {
      consent = saved.granted === true;
      consentUntil = saved.until;
    }
    panel = document.createElement('aside');
    panel.setAttribute('aria-label', '네이버 광고 효과 측정 선택');
    panel.style.cssText = 'position:fixed;bottom:80px;left:12px;right:12px;max-width:620px;max-height:65vh;overflow:auto;background:#fff;color:#222;border:1px solid #888;padding:16px;z-index:10000;font:14px/1.6 sans-serif';
    const text = document.createElement('p');
    text.textContent = config.noticeText;
    panel.appendChild(text);
    for (const [label, granted] of [['동의하지 않음', false], ['측정에 동의', true]]) {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = label;
      button.style.cssText = 'margin:8px;padding:8px';
      button.addEventListener('click', () => setConsent(granted));
      panel.appendChild(button);
    }
    panel.hidden = !!saved && saved.until > Date.now() && saved.until <= Date.now() + ttl;
    document.body.appendChild(panel);
    const edit = document.createElement('button');
    edit.type = 'button';
    edit.textContent = '네이버 광고 측정 설정';
    edit.addEventListener('click', settings);
    document.body.appendChild(edit);
    if (consent) void ready().catch(function () {});
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount, { once: true });
  else mount();
})();
