// Modern Web Guidance compliant client interactions for richtrong.com (zero external deps).
'use strict';

const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const previews = [...document.querySelectorAll('video.motion-preview[data-preview]')];

// 1. Lazy load ambient previews only when near viewport.
if (!reducedMotion.matches && 'IntersectionObserver' in window && previews.length) {
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      const video = entry.target;
      if (entry.isIntersecting && !document.hidden) {
        if (!video.src) video.src = video.dataset.preview;
        video.play().catch(() => {});
      } else {
        video.pause();
      }
    }
  }, { threshold: 0.18, rootMargin: '100px 0px' });
  previews.forEach((video) => observer.observe(video));
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) previews.forEach((video) => video.pause());
  });
}

// 2. Progressive enhancement fallback for declarative Invoker Commands (commandfor / command).
if (!('commandForElement' in HTMLButtonElement.prototype)) {
  document.addEventListener('click', (event) => {
    const btn = event.target.closest('button[commandfor][command]');
    if (!btn) return;
    const target = document.getElementById(btn.getAttribute('commandfor'));
    if (!target) return;
    const cmd = btn.getAttribute('command');
    if (cmd === 'close' && typeof target.close === 'function') target.close();
    else if (cmd === 'show-modal' && typeof target.showModal === 'function') target.showModal();
    else if (cmd === 'toggle-popover' && typeof target.togglePopover === 'function') target.togglePopover();
    else if (cmd === 'hide-popover' && typeof target.hidePopover === 'function') target.hidePopover();
    else if (cmd === 'show-popover' && typeof target.showPopover === 'function') target.showPopover();
  });
}

// 3. Single-poster LCP Hero: on-demand video stream + mute/sound toggle.
const heroVideo = document.getElementById('hero-main-video');
const heroSoundBtn = document.getElementById('hero-sound-toggle');
if (heroVideo && heroSoundBtn) {
  let active = false;
  heroSoundBtn.addEventListener('click', () => {
    active = !active;
    heroSoundBtn.setAttribute('aria-pressed', String(active));
    if (active) {
      if (!heroVideo.src && heroVideo.dataset.src) {
        heroVideo.src = heroVideo.dataset.src;
        heroVideo.load();
      }
      heroVideo.muted = false;
      heroVideo.classList.add('is-playing');
      heroVideo.play().catch(() => {
        heroVideo.muted = true;
        heroVideo.play().catch(() => {});
      });
      heroSoundBtn.textContent = '🔊 旁白播放中 · 切回靜音';
    } else {
      heroVideo.muted = true;
      heroVideo.pause();
      heroSoundBtn.textContent = '🔇 靜音預覽 · 開啟旁白';
    }
  });
}

// 4. Accessible Tabs helper (Role Switcher + Species Video Hub).
function bindTabs(tablistSelector) {
  document.querySelectorAll(tablistSelector).forEach((tablist) => {
    const tabs = [...tablist.querySelectorAll('[role="tab"]')];
    const activate = (tab, moveFocus) => {
      tabs.forEach((t) => {
        const selected = t === tab;
        t.setAttribute('aria-selected', String(selected));
        t.tabIndex = selected ? 0 : -1;
        const panel = document.getElementById(t.getAttribute('aria-controls'));
        if (panel) panel.hidden = !selected;
      });
      if (moveFocus) tab.focus();
    };
    tabs.forEach((tab, idx) => {
      tab.tabIndex = tab.getAttribute('aria-selected') === 'true' ? 0 : -1;
      tab.addEventListener('click', () => activate(tab, false));
      tab.addEventListener('keydown', (e) => {
        let next = idx;
        if (e.key === 'ArrowRight') next = (idx + 1) % tabs.length;
        else if (e.key === 'ArrowLeft') next = (idx - 1 + tabs.length) % tabs.length;
        else if (e.key === 'Home') next = 0;
        else if (e.key === 'End') next = tabs.length - 1;
        else return;
        e.preventDefault();
        activate(tabs[next], true);
      });
    });
  });
}
bindTabs('.role-tabs');
bindTabs('.vtab-list');

// 5. Interactive Return Calculator (TWD / USD, 5 species).
const calcRoot = document.getElementById('return-calc');
if (calcRoot) {
  const SPECIES_CFG = {
    layer: {
      name: '蛋雞（殼力旺）', product: '殼力旺', href: '/products/keliwang.html', unit: '羽',
      minS: 1000, maxS: 200000, stepS: 1000, defS: 50000,
      priceLabel: '雞蛋單價（每顆）：', minP: 2, maxP: 10, stepP: 0.1, defP: 4.2, pUnit: '顆',
      basis: '計算依據：殼力旺破損率由 8.42% 降至 3.96%（挽回 4.46 個百分點破殼蛋），按年產 300 顆蛋估算可售增量。',
      // 8.42% - 3.96% = 4.46 個百分點 (0.0446)
      calcGainTwd: (scale, price) => Math.round(scale * 300 * 0.0446 * price),
    },
    broiler: {
      name: '肉雞（足斤旺）', product: '足斤旺', href: '/products/zujinwang.html', unit: '羽／年',
      minS: 5000, maxS: 500000, stepS: 5000, defS: 100000,
      priceLabel: '毛雞出欄單價（每公斤）：', minP: 45, maxP: 110, stepP: 1, defP: 68, pUnit: '公斤',
      basis: '計算依據：足斤旺出欄體重 +3.4–3.9%（採保守下限 3.4%）、胸肉 +15.24%、料肉比改善 2.5–3.2%，估算可售增量。',
      calcGainTwd: (scale, price) => Math.round(scale * 2.2 * 0.034 * price),
    },
    shrimp: {
      name: '養殖蝦（保苗旺）', product: '保苗旺', href: '/products/baomiaowang.html', unit: '萬尾',
      minS: 10, maxS: 1000, stepS: 10, defS: 100,
      priceLabel: '成蝦池邊單價（每公斤）：', minP: 180, maxP: 420, stepP: 5, defP: 260, pUnit: '公斤',
      basis: '計算依據：保苗旺幼蝦育成率由 60% 拉升至 80%+（提升 20% 存活率），估算可售增量。',
      calcGainTwd: (scale, price) => Math.round(scale * 10000 * 0.20 * 0.015 * price),
    },
    pig: {
      name: '育肥豬（長膘旺）', product: '長膘旺', href: '/products/zhangbiaowang.html', unit: '頭／年',
      minS: 200, maxS: 50000, stepS: 100, defS: 2000,
      priceLabel: '育肥飼料單價（每公斤）：', minP: 12, maxP: 26, stepP: 0.5, defP: 16.5, pUnit: '公斤',
      basis: '計算依據：長膘旺料肉比 2.8 → 2.0 目標（育肥 30→110kg 省料 56–64 kg，採下限 56 kg）、未消化殘渣 -74%。',
      calcGainTwd: (scale, price) => Math.round(scale * 56 * price),
    },
    sow: {
      name: '母豬（均仔旺）', product: '均仔旺', href: '/products/junzaiwang.html', unit: '頭母豬',
      minS: 50, maxS: 5000, stepS: 10, defS: 300,
      priceLabel: '斷奶仔豬單價（每頭）：', minP: 1500, maxP: 4000, stepS: 50, defP: 2400, pUnit: '頭',
      basis: '計算依據：均仔旺母豬 PSY 21–22 → >28、每頭母豬年多斷奶 6–7 頭仔豬（採下限 6 頭）、離乳重 >10.0kg。',
      calcGainTwd: (scale, price) => Math.round(scale * 6 * price),
    },
  };
  const USD_RATE = 32;
  let curSp = 'layer';
  let curCurrency = calcRoot.dataset.defaultCurrency || 'TWD';

  const scaleEl = document.getElementById('calc-scale');
  const priceEl = document.getElementById('calc-price');
  const scaleValEl = document.getElementById('calc-scale-val');
  const priceLblEl = document.getElementById('calc-price-label');
  const basisEl = document.getElementById('calc-basis');
  const gainEl = document.getElementById('calc-gain');
  const prodEl = document.getElementById('calc-product');
  const linkEl = document.getElementById('calc-product-link');

  const formatMoney = (twd) => {
    if (curCurrency === 'USD') return `US$ ${Math.round(twd / USD_RATE).toLocaleString('en-US')}`;
    return `NT$ ${Math.round(twd).toLocaleString('en-US')}`;
  };

  const renderCalc = () => {
    const cfg = SPECIES_CFG[curSp];
    const scale = Number(scaleEl.value);
    const price = Number(priceEl.value);
    scaleValEl.textContent = `${scale.toLocaleString('en-US')} ${cfg.unit}`;
    const displayPrice = curCurrency === 'USD' ? `US$ ${(price / USD_RATE).toFixed(2)}` : `NT$ ${price}`;
    priceLblEl.innerHTML = `${cfg.priceLabel}<strong>${displayPrice} / ${cfg.pUnit}</strong>`;
    basisEl.textContent = cfg.basis;
    gainEl.textContent = formatMoney(cfg.calcGainTwd(scale, price));
    prodEl.textContent = cfg.product;
    linkEl.href = cfg.href;
  };

  const applySpecies = (sp) => {
    curSp = sp;
    const cfg = SPECIES_CFG[sp];
    scaleEl.min = cfg.minS; scaleEl.max = cfg.maxS; scaleEl.step = cfg.stepS; scaleEl.value = cfg.defS;
    priceEl.min = cfg.minP; priceEl.max = cfg.maxP; priceEl.step = cfg.stepP; priceEl.value = cfg.defP;
    calcRoot.querySelectorAll('.calc-sp').forEach((b) => {
      const on = b.dataset.sp === sp;
      b.classList.toggle('is-active', on);
      b.setAttribute('aria-pressed', String(on));
    });
    renderCalc();
  };

  calcRoot.querySelectorAll('.calc-sp').forEach((btn) => btn.addEventListener('click', () => applySpecies(btn.dataset.sp)));
  calcRoot.querySelectorAll('.calc-cur').forEach((btn) => {
    btn.addEventListener('click', () => {
      curCurrency = btn.dataset.cur;
      calcRoot.querySelectorAll('.calc-cur').forEach((b) => {
        const on = b.dataset.cur === curCurrency;
        b.classList.toggle('is-active', on);
        b.setAttribute('aria-pressed', String(on));
      });
      renderCalc();
    });
  });
  scaleEl.addEventListener('input', renderCalc);
  priceEl.addEventListener('input', renderCalc);

  const prefillBtn = document.getElementById('calc-prefill');
  if (prefillBtn) {
    prefillBtn.addEventListener('click', () => {
      const cfg = SPECIES_CFG[curSp];
      const input = document.getElementById('c-species');
      if (input) {
        input.value = `${cfg.name}｜規模 ${Number(scaleEl.value).toLocaleString('en-US')} ${cfg.unit}｜預估年增 ${gainEl.textContent}`;
        input.scrollIntoView({ behavior: reducedMotion.matches ? 'auto' : 'smooth', block: 'center' });
        input.focus();
      }
    });
  }
  applySpecies('layer');
}

// 6. Technical consultant form validation (native :user-invalid + accessible status).
const consultForm = document.getElementById('consult-form');
if (consultForm) {
  const statusEl = document.getElementById('consult-status');
  consultForm.addEventListener('submit', (e) => {
    e.preventDefault();
    if (!consultForm.checkValidity()) {
      const firstInvalid = consultForm.querySelector(':invalid');
      firstInvalid?.focus();
      if (statusEl) statusEl.textContent = '請先補齊標示 * 的必填欄位。';
      return;
    }
    if (statusEl) {
      statusEl.textContent = '已記錄您的場域規模與聯絡方式，活力得® 技術顧問將於 1 個工作日內與您聯繫。';
    }
    consultForm.reset();
  });
}

// 7. Native <dialog closedby="any"> video player with declarative close & focus restoration.
if (typeof HTMLDialogElement === 'function') {
  const en = document.documentElement.lang === 'en';
  const dialog = document.createElement('dialog');
  dialog.id = 'video-dialog';
  dialog.className = 'video-dialog';
  dialog.setAttribute('closedby', 'any');
  dialog.setAttribute('aria-label', en ? 'Video player' : '影片播放器');
  dialog.innerHTML =
    `<button class="video-dialog-close" type="button" commandfor="video-dialog" command="close" aria-label="${en ? 'Close video' : '關閉影片'}">×</button>` +
    '<video controls playsinline preload="auto"></video>' +
    '<a class="video-dialog-link" rel="noopener"></a>';
  document.body.append(dialog);

  const player = dialog.querySelector('video');
  const link = dialog.querySelector('.video-dialog-link');
  const playback = typeof window.bindResponsiveVideo === 'function' ? window.bindResponsiveVideo(player, dialog) : null;
  let lastTrigger = null;

  // Guarded fallback for browsers that do not yet support closedby="any".
  if (!('closedBy' in HTMLDialogElement.prototype)) {
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) dialog.close();
    });
  }

  dialog.addEventListener('close', () => {
    if (playback) playback.clear();
    else { player.pause(); player.removeAttribute('src'); }
    if (lastTrigger && typeof lastTrigger.focus === 'function') lastTrigger.focus();
  });

  document.addEventListener('click', (event) => {
    const trigger = event.target.closest('[data-full]');
    if (!trigger || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    lastTrigger = trigger;
    previews.forEach((video) => video.pause());
    if (playback) {
      playback.select({
        landscape: { src: trigger.dataset.full, poster: trigger.dataset.fullPoster },
        portrait: { src: trigger.dataset.fullPortrait, poster: trigger.dataset.fullPortraitPoster },
      });
    } else {
      player.src = trigger.dataset.full;
    }
    player.querySelectorAll('track').forEach((t) => t.remove());
    if (trigger.dataset.vtt) {
      const track = document.createElement('track');
      track.kind = 'captions';
      track.srclang = en ? 'en' : 'zh-Hant';
      track.label = en ? 'Captions' : '繁體中文字幕';
      track.src = trigger.dataset.vtt;
      track.default = true;
      player.append(track);
    }
    player.setAttribute('aria-label', trigger.dataset.title || '');
    link.href = trigger.dataset.watch || trigger.getAttribute('href') || '';
    link.textContent = en ? 'Open full page ↗' : '前往完整頁面 ↗';
    dialog.showModal();
    player.muted = false;
    player.play().catch(() => { player.muted = true; player.play().catch(() => {}); });
  });
}

// 8. Gentle non-blocking Geo-IP / locale suggestion banner for Mainland China visitors.
const geoBanner = document.getElementById('geo-banner');
if (geoBanner && typeof geoBanner.showPopover === 'function') {
  const navLang = (navigator.language || '').toLowerCase();
  const dismissed = sessionStorage.getItem('rt_geo_dismissed') === '1';
  if ((navLang === 'zh-cn' || navLang === 'zh-hans') && !dismissed) {
    geoBanner.showPopover();
  }
  const stayBtn = geoBanner.querySelector('.geo-stay');
  if (stayBtn) {
    stayBtn.addEventListener('click', () => sessionStorage.setItem('rt_geo_dismissed', '1'));
  }
}
