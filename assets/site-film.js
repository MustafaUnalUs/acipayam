(() => {
  const player = document.querySelector('[data-film-player]');
  if (!player) return;
  const video = player.querySelector('video');
  const start = player.querySelector('[data-film-start]');
  const controls = player.querySelector('[data-film-controls]');
  const play = player.querySelector('[data-film-toggle]');
  const seek = player.querySelector('[data-film-seek]');
  const mute = player.querySelector('[data-film-mute]');
  const status = player.querySelector('[data-film-status]');
  if (!video || !start || !controls || !play || !seek || !mute || !status) return;
  video.playsInline = true;
  video.setAttribute('playsinline', '');
  video.setAttribute('webkit-playsinline', '');
  video.controls = false;
  player.classList.add('film-is-inline');
  let started = false;
  const syncPlay = () => {
    const paused = video.paused || video.ended;
    start.hidden = !paused;
    controls.hidden = !started;
    play.setAttribute('aria-label', paused ? 'Oynat' : 'Duraklat');
    play.querySelector('[data-film-play-icon]').hidden = !paused;
    play.querySelector('[data-film-pause-icon]').hidden = paused;
  };
  syncPlay();
  const setStatus = (message) => {
    status.textContent = message;
    status.hidden = !message;
  };
  const toggle = () => {
    setStatus('');
    if (!video.paused) { video.pause(); return; }
    if (video.ended) video.currentTime = 0;
    const attempt = video.play();
    if (attempt && attempt.catch) attempt.catch(() => {
      syncPlay();
      setStatus('Video başlatılamadı. Yeniden deneyin.');
    });
  };
  start.addEventListener('click', toggle);
  play.addEventListener('click', toggle);
  video.addEventListener('playing', () => {
    const moveFocus = document.activeElement === start;
    started = true;
    syncPlay();
    if (moveFocus) play.focus({preventScroll:true});
  });
  ['pause', 'ended'].forEach((name) => video.addEventListener(name, syncPlay));
  video.addEventListener('error', () => setStatus('Video yüklenemedi. Sayfayı yenileyip tekrar deneyin.'));
  video.addEventListener('loadedmetadata', () => {
    if (Number.isFinite(video.duration) && video.duration > 0) {
      seek.disabled = false;
      seek.max = String(video.duration);
    }
  });
  video.addEventListener('timeupdate', () => { seek.value = String(video.currentTime); });
  seek.addEventListener('change', () => { video.currentTime = Number(seek.value); });
  mute.addEventListener('click', () => {
    video.muted = !video.muted;
    mute.querySelector('[data-film-sound-icon]').hidden = video.muted;
    mute.querySelector('[data-film-muted-icon]').hidden = !video.muted;
    mute.setAttribute('aria-label', video.muted ? 'Sesi aç' : 'Sesi kapat');
  });
})();
