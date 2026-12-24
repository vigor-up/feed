// richtrong.com 互動：無外部相依，未啟用腳本時內容與連結仍可用。
'use strict';

const en = document.documentElement.lang === 'en';
const say = (zh, english) => (en ? english : zh);
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const saving = navigator.connection?.saveData === true;
const mayPlay = () => !reduced.matches && !saving && !document.hidden;
let motionPaused = false;

/* 影片只播開頭實拍段（data-clip 秒數），播到後從頭循環 */
function clipLoop(video) {
  const end = Number(video.dataset.clip);
  if (!end) return;
  video.addEventListener('timeupdate', () => { if (video.currentTime >= end) video.currentTime = 0; });
}
function start(video, src) {
  if (!video.src) video.src = src;
  video.play().then(() => video.classList.add('is-on')).catch(() => {});
}
function stop(video) { video.pause(); }

/* 1. 進入畫面自動播放 */
const previews = [...document.querySelectorAll('video.motion-preview')];
previews.forEach(clipLoop);
if ('IntersectionObserver' in window) {
  const inView = new Set();
  const sync = () => previews.forEach((v) => (inView.has(v) && mayPlay() && !motionPaused ? start(v, v.dataset.preview) : stop(v)));
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => (e.isIntersecting ? inView.add(e.target) : inView.delete(e.target)));
    sync();
  }, { threshold: 0.4 });
  previews.forEach((v) => io.observe(v));
  document.addEventListener('visibilitychange', sync);
}

/* 2. 卡片：滑鼠移入或鍵盤聚焦時預覽；觸控裝置播放最靠近畫面中央的一張 */
const cards = [...document.querySelectorAll('video[data-hover]')];
cards.forEach(clipLoop);
let active = null;
const activate = (video) => {
  if (active === video) return;
  if (active) { stop(active); active.classList.remove('is-on'); }
  active = video;
  if (video && mayPlay()) start(video, video.dataset.hover);
};
if (matchMedia('(hover: hover)').matches) {
  cards.forEach((v) => {
    const card = v.closest('a');
    card.addEventListener('pointerenter', () => activate(v));
    card.addEventListener('pointerleave', () => activate(null));
    card.addEventListener('focus', () => activate(v));
    card.addEventListener('blur', () => activate(null));
  });
} else if (cards.length) {
  const pick = () => {
    const cx = innerWidth / 2, cy = innerHeight / 2;
    let best = null, near = innerHeight * 0.32;
    cards.forEach((v) => {
      const r = v.getBoundingClientRect();
      if (!r.width || r.right < 0 || r.left > innerWidth) return;
      const d = Math.hypot((r.left + r.width / 2 - cx) * 1.2, r.top + r.height / 2 - cy);
      if (d < near) { near = d; best = v; }
    });
    activate(best);
  };
  let timer;
  const later = () => { clearTimeout(timer); timer = setTimeout(pick, 220); };
  addEventListener('scroll', later, { passive: true });
  document.querySelectorAll('.rail').forEach((r) => r.addEventListener('scroll', later, { passive: true }));
}

/* 3. 首頁主視覺：六條產品線的最新影片輪播 */
const reel = document.getElementById('reel');
if (reel) {
  const video = document.getElementById('reel-video');
  const img = document.getElementById('reel-img');
  const link = document.getElementById('reel-link');
  const title = document.getElementById('reel-title');
  const pause = document.getElementById('reel-pause');
  const tabs = [...document.querySelectorAll('.reel-tab')];
  const clip = Number(reel.dataset.clip);
  let index = 0, visible = true;
  const running = () => mayPlay() && !motionPaused && visible;
  const label = () => { pause.textContent = running() || (!motionPaused && !reduced.matches && !saving) ? say('暫停播放', 'Pause') : say('播放影片', 'Play'); };
  const load = () => {
    video.classList.remove('is-on');
    if (!running()) { video.removeAttribute('src'); return; }
    video.src = tabs[index].dataset.preview;
    video.play().then(() => video.classList.add('is-on')).catch(() => {});
  };
  const show = (i) => {
    index = (i + tabs.length) % tabs.length;
    const tab = tabs[index];
    tabs.forEach((t) => { t.removeAttribute('aria-current'); t.style.removeProperty('--p'); });
    tab.setAttribute('aria-current', 'true');
    video.classList.remove('is-on');
    img.removeAttribute('srcset');
    img.src = tab.dataset.img;
    img.alt = tab.dataset.title;
    title.textContent = tab.dataset.title;
    link.href = tab.dataset.watch;
    Object.assign(link.dataset, { full: tab.dataset.full, watch: tab.dataset.watch, title: tab.dataset.title, fullPoster: tab.dataset.fullPoster });
    load();
  };
  video.addEventListener('timeupdate', () => {
    tabs[index].style.setProperty('--p', Math.min(1, video.currentTime / clip));
    if (video.currentTime >= clip) show(index + 1);
  });
  video.addEventListener('error', () => { if (video.getAttribute('src') && running()) setTimeout(() => show(index + 1), 4000); });
  tabs.forEach((tab, i) => tab.addEventListener('click', (e) => { e.stopPropagation(); show(i); }));
  const resume = () => { if (running()) { if (video.getAttribute('src')) video.play().catch(() => {}); else load(); } else video.pause(); };
  pause.addEventListener('click', () => {
    if (reduced.matches || saving) { openFilm(link); return; }
    motionPaused = !motionPaused;
    label(); resume();
    if (motionPaused) previews.forEach(stop);
  });
  document.addEventListener('visibilitychange', resume);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; resume(); }, { threshold: 0.2 }).observe(reel);
  label();
  if (document.readyState === 'complete') load(); else addEventListener('load', load, { once: true });
}

/* 4. 導覽列：放得下就展開，放不下收進選單 */
const bar = document.querySelector('.bar');
const menu = document.getElementById('site-menu');
if (bar && menu) {
  const fit = () => {
    menu.removeAttribute('popover'); // 浮層狀態不佔寬度，先還原成一般清單再量
    document.documentElement.classList.add('nav-wide');
    const wide = bar.scrollWidth <= bar.clientWidth && innerWidth >= 760;
    document.documentElement.classList.toggle('nav-wide', wide);
    if (!wide) menu.setAttribute('popover', 'auto');
  };
  fit();
  let w = innerWidth;
  addEventListener('resize', () => { if (innerWidth !== w) { w = innerWidth; fit(); } });
}

/* 5. 分頁切換 */
document.querySelectorAll('[role="tablist"]').forEach((list) => {
  const tabs = [...list.querySelectorAll('[role="tab"]')];
  const select = (tab, focus) => {
    tabs.forEach((t) => {
      const on = t === tab;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
    });
    if (focus) tab.focus();
  };
  tabs.forEach((tab, i) => {
    tab.tabIndex = i ? -1 : 0;
    tab.addEventListener('click', () => select(tab));
    tab.addEventListener('keydown', (e) => {
      const next = { ArrowRight: i + 1, ArrowLeft: i - 1 + tabs.length, Home: 0, End: tabs.length - 1 }[e.key];
      if (next === undefined) return;
      e.preventDefault();
      select(tabs[next % tabs.length], true);
    });
  });
});

/* 6. 年度可售增量試算 */
const calc = document.getElementById('return-calc');
if (calc) {
  const S = {
    layer: { p: ['殼力旺', 'Keliwang'], href: 'products/keliwang.html', unit: ['羽', 'hens'], s: [1000, 200000, 1000, 50000], price: ['雞蛋單價', 'Egg price'], per: ['顆', 'egg'], v: [2, 10, 0.1, 4.2],
      basis: ['破損率由 8.42% 降到 3.96%，每羽一年 300 顆蛋。', 'Breakage falls from 8.42% to 3.96%, at 300 eggs per hen per year.'], gain: (n, p) => n * 300 * 0.0446 * p },
    broiler: { p: ['足斤旺', 'Zujinwang'], href: 'products/zujinwang.html', unit: ['羽／年', 'birds a year'], s: [5000, 500000, 5000, 100000], price: ['毛雞單價', 'Live price'], per: ['公斤', 'kg'], v: [45, 110, 1, 68],
      basis: ['出欄體重增加 3.4%，每羽 2.2 公斤。', 'Market weight up 3.4%, at 2.2 kg per bird.'], gain: (n, p) => n * 2.2 * 0.034 * p },
    shrimp: { p: ['保苗旺', 'Baomiaowang'], href: 'products/baomiaowang.html', unit: ['萬尾', '× 10,000 shrimp'], s: [10, 1000, 10, 100], price: ['池邊單價', 'Pond-side price'], per: ['公斤', 'kg'], v: [180, 420, 5, 260],
      basis: ['育成率由 60% 提升到 80%，每尾 15 公克。', 'Survival rises from 60% to 80%, at 15 g per shrimp.'], gain: (n, p) => n * 10000 * 0.2 * 0.015 * p },
    pig: { p: ['長膘旺', 'Zhangbiaowang'], href: 'products/zhangbiaowang.html', unit: ['頭／年', 'pigs a year'], s: [200, 50000, 100, 2000], price: ['育肥料單價', 'Feed price'], per: ['公斤', 'kg'], v: [12, 26, 0.5, 16.5],
      basis: ['料肉比由 2.8 降到目標 2.0，每頭省料 56 公斤。', 'FCR from 2.8 to the 2.0 target, saving 56 kg of feed per pig.'], gain: (n, p) => n * 56 * p },
    sow: { p: ['均仔旺', 'Junzaiwang'], href: 'products/junzaiwang.html', unit: ['頭母豬', 'sows'], s: [50, 5000, 10, 300], price: ['斷奶仔豬單價', 'Weaned pig price'], per: ['頭', 'pig'], v: [1500, 4000, 50, 2400],
      basis: ['每頭母豬每年多斷奶 6 頭仔豬。', 'Six more pigs weaned per sow per year.'], gain: (n, p) => n * 6 * p },
  };
  const L = (pair) => pair[en ? 1 : 0];
  const USD = 32;
  const $ = (id) => document.getElementById(id);
  const scale = $('calc-scale'), price = $('calc-price');
  let sp = 'layer', cur = calc.dataset.defaultCurrency;
  const money = (twd, digits = 0) => (cur === 'USD' ? `US$ ${(twd / USD).toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })}` : `NT$ ${twd.toLocaleString('en-US', { maximumFractionDigits: digits ? 1 : 0 })}`);
  const amount = () => `${Number(scale.value).toLocaleString('en-US')} ${L(S[sp].unit)}`;
  const render = () => {
    const c = S[sp];
    $('calc-scale-val').textContent = amount();
    $('calc-price-label').textContent = L(c.price);
    $('calc-price-val').textContent = `${money(Number(price.value), 2)} / ${L(c.per)}`;
    $('calc-gain').textContent = money(c.gain(Number(scale.value), Number(price.value)));
    $('calc-basis').textContent = L(c.basis);
    const link = $('calc-product-link');
    link.textContent = say(`看${c.p[0]}的田間對照`, `See ${c.p[1]} field data`);
    link.href = calc.dataset.base + c.href;
    [scale, price].forEach((r) => r.style.setProperty('--v', (r.value - r.min) / (r.max - r.min)));
  };
  const press = (sel, key, value) => calc.querySelectorAll(sel).forEach((b) => b.setAttribute('aria-pressed', String(b.dataset[key] === value)));
  const species = (key) => {
    sp = key;
    [[scale, S[sp].s], [price, S[sp].v]].forEach(([el, [min, max, step, value]]) => Object.assign(el, { min, max, step, value }));
    press('.calc-sp', 'sp', key);
    render();
  };
  calc.querySelectorAll('.calc-sp').forEach((b) => b.addEventListener('click', () => species(b.dataset.sp)));
  calc.querySelectorAll('.calc-cur').forEach((b) => b.addEventListener('click', () => { cur = b.dataset.cur; press('.calc-cur', 'cur', cur); render(); }));
  [scale, price].forEach((r) => r.addEventListener('input', render));
  $('calc-prefill')?.addEventListener('click', () => {
    const field = $('r-species');
    field.value = `${calc.querySelector('.calc-sp[aria-pressed="true"]').textContent} ${amount()}`;
    $('consult').scrollIntoView({ behavior: reduced.matches ? 'auto' : 'smooth' });
    field.focus({ preventScroll: true });
  });
  species('layer');
}

/* 7. 需求單：只在瀏覽器內整理，不送出任何資料 */
const request = document.getElementById('request-form');
if (request) {
  const status = document.getElementById('request-status');
  const { mail } = request.querySelector('[data-mail]').dataset;
  const text = () => {
    const d = new FormData(request);
    return `活力得技術諮詢需求單\n牧場或飼料廠：${d.get('org')}\n物種與規模：${d.get('species')}\n想改善的指標：${d.get('goal')}`;
  };
  const ready = () => {
    request.classList.add('checked');
    const bad = request.querySelector(':invalid');
    if (!bad) return true;
    status.textContent = '請先填完三個欄位。';
    bad.focus();
    return false;
  };
  document.getElementById('request-copy').addEventListener('click', async () => {
    if (!ready()) return;
    try {
      await navigator.clipboard.writeText(text());
      status.textContent = `已複製，可貼進郵件寄到 ${mail}。`;
    } catch {
      status.textContent = `這個瀏覽器不允許複製，請改用寄信按鈕，或來信 ${mail}。`;
    }
  });
  request.addEventListener('submit', (e) => {
    e.preventDefault();
    if (!ready()) return;
    status.textContent = `正在開啟您的郵件 App；若沒有反應，請複製需求單寄到 ${mail}。`;
    location.href = `mailto:${mail}?subject=${encodeURIComponent('活力得技術諮詢')}&body=${encodeURIComponent(text())}`;
  });
}

/* 8. 影片播放器 */
let dialog, player, playback, opener;
function openFilm(trigger) {
  if (!dialog) {
    dialog = document.createElement('dialog');
    dialog.className = 'player';
    dialog.setAttribute('closedby', 'any');
    dialog.innerHTML = `<div class="player-bar"><p></p><a rel="noopener"></a><form method="dialog"><button class="player-close">${say('關閉', 'Close')}</button></form></div><video controls playsinline preload="auto"></video>`;
    document.body.append(dialog);
    player = dialog.querySelector('video');
    playback = window.bindResponsiveVideo?.(player, dialog);
    if (!('closedBy' in HTMLDialogElement.prototype)) dialog.addEventListener('click', (e) => { if (e.target === dialog) dialog.close(); });
    dialog.addEventListener('close', () => {
      if (playback) playback.clear(); else { player.pause(); player.removeAttribute('src'); }
      opener?.focus();
      document.dispatchEvent(new Event('visibilitychange'));
    });
  }
  opener = trigger;
  const d = trigger.dataset;
  previews.forEach(stop);
  document.getElementById('reel-video')?.pause();
  activate(null);
  dialog.setAttribute('aria-label', d.title);
  dialog.querySelector('p').textContent = d.title;
  const link = dialog.querySelector('a');
  link.href = d.watch;
  link.textContent = say('影片頁面', 'Video page');
  if (playback) playback.select({ landscape: { src: d.full, poster: d.fullPoster }, portrait: {} });
  else Object.assign(player, { src: d.full, poster: d.fullPoster });
  dialog.showModal();
  player.muted = false;
  player.play().catch(() => { player.muted = true; player.play().catch(() => {}); });
}
document.addEventListener('click', (e) => {
  const trigger = e.target.closest('[data-full]');
  if (!trigger || trigger.classList.contains('reel-tab') || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || typeof HTMLDialogElement !== 'function') return;
  e.preventDefault();
  openFilm(trigger);
});

/* 9. 語言：依瀏覽器語言提示一次，不強制轉址 */
const suggest = document.getElementById('suggest');
if (suggest) {
  const key = 'hld-lang-hint';
  const lang = (navigator.language || '').toLowerCase();
  const want = /^zh-(cn|sg|hans)/.test(lang) ? 'zh-hans' : lang.startsWith('zh') ? '' : 'en';
  let seen = false;
  try { seen = localStorage.getItem(key) === '1'; } catch { /* 無痕模式 */ }
  const remember = () => { try { localStorage.setItem(key, '1'); } catch { /* 無痕模式 */ } };
  if (want && !seen) {
    suggest.querySelectorAll('a').forEach((a) => { a.hidden = a.dataset.for !== want; a.addEventListener('click', remember); });
    suggest.hidden = false;
    suggest.querySelector('button').addEventListener('click', () => { suggest.hidden = true; remember(); });
  }
  document.querySelectorAll('.lang-switch a').forEach((a) => a.addEventListener('click', remember));
}
/* 切換語言時保留目前段落 */
document.querySelectorAll('.lang-switch a').forEach((a) => a.addEventListener('click', () => { if (location.hash) a.hash = location.hash; }));
