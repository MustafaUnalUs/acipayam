(() => {
  const player = document.querySelector('[data-film-player]');
  if (!player) return;
  const video = player.querySelector('video');
  const controls = player.querySelector('[data-film-controls]');
  const play = player.querySelector('[data-film-toggle]');
  const seek = player.querySelector('[data-film-seek]');
  const mute = player.querySelector('[data-film-mute]');
  const status = player.querySelector('[data-film-status]');
  if (!video || !controls || !play || !seek || !mute || !status) return;
  video.playsInline = true;
  video.setAttribute('playsinline', '');
  video.setAttribute('webkit-playsinline', '');
  video.controls = false;
  player.classList.add('film-is-inline');
  controls.hidden = false;

  const syncPlay = () => { play.textContent = video.paused ? 'Oynat' : 'Duraklat'; };
  const setStatus = (message) => {
    status.textContent = message;
    status.hidden = !message;
  };
  play.addEventListener('click', () => {
    setStatus('');
    if (!video.paused) { video.pause(); return; }
    if (video.ended) video.currentTime = 0;
    const attempt = video.play();
    if (attempt && attempt.catch) attempt.catch(() => {
      syncPlay();
      setStatus('Video başlatılamadı. Yeniden deneyin.');
    });
  });
  ['play', 'pause', 'ended'].forEach((name) => video.addEventListener(name, syncPlay));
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
    mute.textContent = video.muted ? 'Sessiz' : 'Ses';
    mute.setAttribute('aria-label', video.muted ? 'Sesi aç' : 'Sesi kapat');
  });
})();
