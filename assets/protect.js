/* 全站防取用層（2026-12-13 保護營業秘密）
 * 擋右鍵另存、拖曳圖片／影片、選取複製、Ctrl+S/U、手機長按存圖，影片關閉下載與子母畫面。
 * 只擋一般取用：截圖、錄屏與開發者工具無法完全防止，追溯靠影片浮水印與追查序號。
 * 文字仍在 HTML 內，不影響搜尋收錄；表單欄位照常可輸入、選取。 */
(function () {
  var d = document;
  var css = 'body{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}' +
    'img,video{-webkit-user-drag:none;user-drag:none}' +
    'input,textarea,select{-webkit-user-select:text;user-select:text}';
  var st = d.createElement('style');
  st.id = 'hld-protect';
  st.textContent = css;
  (d.head || d.documentElement).appendChild(st);

  var stop = function (e) { e.preventDefault(); };
  var inField = function (t) { return t && t.closest && t.closest('input,textarea,select'); };
  d.addEventListener('contextmenu', function (e) { if (!inField(e.target)) stop(e); });
  d.addEventListener('dragstart', function (e) { if (e.target.closest && e.target.closest('img,video,a')) stop(e); });
  d.addEventListener('copy', function (e) { if (!inField(e.target)) stop(e); });
  d.addEventListener('cut', function (e) { if (!inField(e.target)) stop(e); });
  d.addEventListener('keydown', function (e) {
    var k = (e.key || '').toLowerCase();
    if ((e.ctrlKey || e.metaKey) && (k === 's' || k === 'u')) stop(e);
  });

  // 影片（含之後由腳本動態插入的播放器）一律關下載鍵與子母畫面
  var lock = function (v) {
    v.setAttribute('controlsList', 'nodownload noremoteplayback');
    v.disablePictureInPicture = true;
    v.setAttribute('disablePictureInPicture', '');
  };
  var scan = function (root) {
    if (root.tagName === 'VIDEO') lock(root);
    if (root.querySelectorAll) root.querySelectorAll('video').forEach(lock);
  };
  var start = function () {
    scan(d);
    new MutationObserver(function (ms) {
      ms.forEach(function (m) { m.addedNodes.forEach(function (n) { if (n.nodeType === 1) scan(n); }); });
    }).observe(d.documentElement, { childList: true, subtree: true });
  };
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', start); else start();
})();
