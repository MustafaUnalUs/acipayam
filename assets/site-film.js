(() => {
  const stage = document.querySelector('#tanitim-filmi [data-film-player]');
  if (!stage) return;
  const $ = (selector) => stage.querySelector(selector);
  const video = $('video'), start = $('[data-film-start]'), controls = $('[data-film-controls]');
  const play = $('[data-film-toggle]'), seek = $('[data-film-seek]'), mute = $('[data-film-mute]');
  const full = $('[data-film-full]'), status = $('[data-film-status]');
  if (![video,start,controls,play,seek,mute,full,status].every(Boolean)) return;
  const desktopHover = matchMedia('(any-hover: hover) and (any-pointer: fine)');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let mode = '', showing = false, initiated = 0;
  const fullscreen = () => document.fullscreenElement === stage;
  const say = (message = '') => { status.textContent = message; status.hidden = !message; };
  const render = () => {
    const paused = video.paused || video.ended;
    stage.classList.toggle('is-film-playing', showing);
    start.hidden = showing || fullscreen();
    controls.hidden = !showing && !fullscreen();
    play.setAttribute('aria-label', paused ? 'Oynat' : 'Duraklat');
    $('[data-film-play-icon]').hidden = !paused;
    $('[data-film-pause-icon]').hidden = paused;
    mute.setAttribute('aria-label', video.muted ? 'Sesi aç' : 'Sesi kapat');
    $('[data-film-sound-icon]').hidden = video.muted;
    $('[data-film-muted-icon]').hidden = !video.muted;
    const label = fullscreen() ? 'Tam ekrandan çık' : 'Tam ekran';
    full.setAttribute('aria-label',label);
    full.title = label;
  };
  full.hidden = !((stage.requestFullscreen && document.fullscreenEnabled) || typeof video.webkitEnterFullscreen === 'function');
  const begin = (nextMode) => {
    const token = ++initiated;
    mode = nextMode;
    say();
    if (video.ended) video.currentTime = 0;
    video.muted = false;
    const failed = (error) => {
      if (token !== initiated || error.name === 'AbortError') return;
      mode = '';
      render();
      if (nextMode !== 'hover') say('Video başlatılamadı. Yeniden deneyin.');
    };
    const attempt = video.play();
    if (attempt && attempt.catch) attempt.catch((error) => {
      if (token !== initiated) return;
      if (nextMode !== 'hover' || error.name !== 'NotAllowedError') {
        failed(error);
        return;
      }
      // Some browsers require a click before playing audio.
      video.muted = true;
      const silentAttempt = video.play();
      if (silentAttempt && silentAttempt.catch) silentAttempt.catch(failed);
    });
    render();
  };
  stage.addEventListener('pointerenter', (event) => {
    if (event.pointerType === 'mouse' && desktopHover.matches && !reducedMotion.matches && !mode && !showing && !fullscreen()) begin('hover');
  });
  stage.addEventListener('pointerleave', () => {
    if (mode !== 'hover') return;
    mode = ''; ++initiated; video.pause(); showing = false; render();
  });
  start.addEventListener('click', () => begin('manual'));
  play.addEventListener('click', () => {
    if (video.paused || video.ended) begin('manual');
    else { mode = 'manual'; video.pause(); }
  });
  mute.addEventListener('click', () => { mode = 'manual'; video.muted = !video.muted; render(); });
  seek.addEventListener('input', () => { mode = 'manual'; video.currentTime = Number(seek.value); });
  full.addEventListener('click', () => {
    if (fullscreen()) { document.exitFullscreen(); return; }
    const useStage = stage.requestFullscreen && document.fullscreenEnabled;
    if (!useStage && typeof video.webkitEnterFullscreen === 'function') {
      const enterNative = () => { try { video.webkitEnterFullscreen(); } catch { say('Tam ekran için video başladıktan sonra yeniden dokunun.'); } };
      if (video.readyState >= 1) enterNative();
      else video.addEventListener('loadedmetadata',enterNative,{once:true});
      begin('manual');
      return;
    }
    if (useStage) {
      stage.requestFullscreen().catch(() => say('Tam ekran açılamadı.'));
      begin('manual');
    }
  });
  video.addEventListener('playing', () => {
    const focus = document.activeElement === start;
    showing = true;
    render();
    if (focus) play.focus({preventScroll:true});
  });
  video.addEventListener('pause',render);
  video.addEventListener('ended', () => { showing = false; mode = ''; const focus = controls.contains(document.activeElement); render(); if (focus && !fullscreen()) start.focus({preventScroll:true}); });
  video.addEventListener('volumechange',render);
  video.addEventListener('loadedmetadata', () => {
    if (Number.isFinite(video.duration) && video.duration > 0) { seek.max = String(video.duration); seek.disabled = false; }
  });
  video.addEventListener('timeupdate', () => { seek.value = String(video.currentTime); });
  video.addEventListener('error', () => { showing = false; mode = ''; render(); say('Video yüklenemedi.'); });
  document.addEventListener('fullscreenchange',render);
  render();
})();