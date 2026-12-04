/* Approved portrait variants are opt-in and must include a matching poster. */
window.bindResponsiveVideo = function (video, frame = video) {
  const handset = window.matchMedia('(max-width: 600px) and (orientation: portrait)');
  let variants, chosen, failedPortrait, resume, autoplay;
  const update = (reset = false) => {
    if (!variants) return;
    const portrait = handset.matches && !failedPortrait && variants.portrait?.src && variants.portrait.poster;
    const next = portrait ? variants.portrait : variants.landscape;
    if (!reset && chosen?.src === next.src) return;
    if (!reset && !video.error && Number.isFinite(video.currentTime)) {
      resume = video.currentTime;
      autoplay = !video.paused;
    }
    chosen = next;
    frame.dataset.videoRatio = portrait ? 'portrait' : 'landscape';
    video.poster = next.poster || '';
    if (video.getAttribute('src') !== next.src) video.src = next.src;
  };
  video.addEventListener('loadedmetadata', () => {
    if (!chosen || video.currentSrc !== new URL(chosen.src, location.href).href) return;
    if (resume > 0 && Number.isFinite(video.duration)) {
      video.currentTime = Math.min(resume, Math.max(0, video.duration - 0.1));
    }
    resume = 0;
    if (autoplay) video.play().catch(() => {});
  });
  video.addEventListener('playing', () => { autoplay = true; });
  video.addEventListener('error', () => {
    if (chosen && chosen === variants?.portrait) {
      failedPortrait = true;
      update();
    }
  });
  const onResize = () => update();
  if (handset.addEventListener) handset.addEventListener('change', onResize);
  else handset.addListener(onResize);
  return {
    select(sources) {
      variants = sources;
      failedPortrait = false;
      resume = 0;
      autoplay = false;
      update(true);
    },
    clear() {
      variants = chosen = null;
      autoplay = false;
      video.pause();
      video.removeAttribute('src');
      video.load();
    },
  };
};

document.querySelectorAll('video[data-fit-player]').forEach((video) => {
  const player = window.bindResponsiveVideo(video, video.parentElement);
  player.select({
    landscape: { src: video.getAttribute('src'), poster: video.poster },
    portrait: { src: video.dataset.portrait, poster: video.dataset.portraitPoster },
  });
});
