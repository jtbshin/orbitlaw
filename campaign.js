/* Keep intake attribution across pages in this tab; never send events here. */
(function () {
  'use strict';

  const storageKey = 'orbitlaw.intake_campaign.v1';
  const lifetime = 30 * 60 * 1000;
  const keys = ['utm_source', 'utm_medium', 'utm_campaign'];
  const identifier = /^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}$/;
  const query = new URLSearchParams(window.location.search);
  let saved = null;

  function empty() {
    return { utm_source: '', utm_medium: '', utm_campaign: '' };
  }

  function valid(record) {
    return record && Number.isFinite(record.captured_at) &&
      record.captured_at <= Date.now() &&
      Date.now() - record.captured_at < lifetime &&
      keys.every(key => typeof record[key] === 'string' &&
        (record[key] === '' || identifier.test(record[key]))) &&
      record.utm_source !== '' && record.utm_medium !== '';
  }

  function clear() {
    saved = null;
    try { window.sessionStorage.removeItem(storageKey); } catch (_) {}
  }

  if (keys.some(key => query.has(key))) {
    // Replace the entire bundle. Partial/invalid tags cannot inherit old fields.
    clear();
    const current = { captured_at: Date.now(), ...empty() };
    keys.forEach(key => { current[key] = query.get(key) || ''; });
    if (valid(current)) {
      saved = current;
      try {
        window.sessionStorage.setItem(storageKey, JSON.stringify(saved));
      } catch (_) {
        // This page can still submit its tags when storage is unavailable.
      }
    }
  } else {
    try {
      saved = JSON.parse(window.sessionStorage.getItem(storageKey));
    } catch (_) {}
    if (!valid(saved)) clear();
  }

  window.orbitCampaignParams = function () {
    if (!valid(saved)) {
      clear();
      return empty();
    }
    const result = empty();
    keys.forEach(key => { result[key] = saved[key]; });
    return result;
  };
})();

/* Naver Ads. Configure only with the public site ID assigned to orbitlaw.co.kr. */
(function () {
  'use strict';
  const siteId = '';
  if (!siteId || window.location.origin !== 'https://orbitlaw.co.kr' ||
      window.orbitNaverLead) return;

  let ready = false;
  let pending = 0;
  function sendLead() {
    try { window.wcs.trans({type: 'lead'}); } catch (_) {}
  }
  // Called once per confirmed intake. No form values or receipt IDs are passed.
  window.orbitNaverLead = function () {
    if (ready) sendLead();
    else pending++;
  };
  const tag = document.createElement('script');
  tag.async = true;
  tag.src = 'https://wcs.naver.net/wcslog.js';
  tag.onload = function () {
    if (ready || !window.wcs) return;
    try {
      window.wcs_add = window.wcs_add || {};
      window.wcs_add.wa = siteId;
      window.wcs.inflow('orbitlaw.co.kr');
      window.wcs_do();
      ready = true;
      while (pending > 0) {
        pending--;
        sendLead();
      }
    } catch (_) {
      // A blocked tracker must never interrupt the intake form.
    }
  };
  document.head.appendChild(tag);
})();
