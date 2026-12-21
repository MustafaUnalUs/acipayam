(() => {
  'use strict';
  const editor = document.querySelector('[data-uye-editor]');
  if (new URLSearchParams(location.search).get('duzenle') !== '1') return;
  function preserveMode(selector) {
    document.querySelectorAll(selector).forEach(a => {
      const next = new URL(a.href, location.href);
      next.searchParams.set('duzenle', '1');
      a.href = next.href;
    });
  }
  const catalog = document.querySelector('[data-uye-catalog]');
  if (catalog) {
    preserveMode('[data-uye-catalog] .uye-kart');
    const note = catalog.querySelector('[data-uye-catalog-note]');
    if (note) note.hidden = false;
  }
  if (!editor) return;
  const ids = [...document.querySelectorAll('.uye-fotolar [data-uye-id]')];
  const quit = editor.querySelector('[data-uye-quit]');
  if (!ids.length || !quit) return;
  const editing = document.querySelector('.uye-fotolar');
  const selected = new Set();
  const toggles = new Map();
  const summary = editor.querySelector('[data-uye-count]');
  const submit = editor.querySelector('[data-uye-submit]');
  const selectAll = editor.querySelector('[data-uye-all]');
  const clear = editor.querySelector('[data-uye-clear]');
  const confirmation = editor.querySelector('dialog');
  const link = confirmation.querySelector('[data-uye-github]');
  const album = Number(editor.dataset.uyeAlbum);
  const generation = Number(editor.dataset.uyeGeneration);
  if (!Number.isSafeInteger(album) || !Number.isSafeInteger(generation)) return;
  const format = n => String(n).padStart(4, '0');

  function refresh() {
    summary.textContent = `${selected.size} / ${ids.length} seçili`;
    submit.disabled = !selected.size;
    clear.disabled = !selected.size;
    selectAll.disabled = selected.size === ids.length;
    for (const [id, button] of toggles) {
      const on = selected.has(id);
      button.setAttribute('aria-pressed', on ? 'true' : 'false');
      button.setAttribute('aria-label', `Fotoğraf ${format(id)}: ${on ? 'seçimi kaldır' : 'yayından kaldırmak için seç'}`);
      button.parentElement.classList.toggle('uye-secili', on);
    }
  }
  for (const item of ids) {
    const id = Number(item.dataset.uyeId);
    const button = item.querySelector('button.zoom');
    if (!Number.isSafeInteger(id) || id < 1 || !button) continue;
    const badge = document.createElement('span');
    badge.className = 'uye-secim-isaret';
    badge.setAttribute('aria-hidden', 'true');
    badge.textContent = '✓';
    button.append(badge);
    toggles.set(id, button);
  }
  // Capture the original photo button before its normal lightbox click handler.
  editing.addEventListener('click', event => {
    const button = event.target.closest('button.zoom');
    const item = button?.closest('[data-uye-id]');
    const id = Number(item?.dataset.uyeId);
    if (!item || toggles.get(id) !== button) return;
    event.preventDefault();
    event.stopPropagation();
    selected.has(id) ? selected.delete(id) : selected.add(id);
    refresh();
  }, {capture: true});
  selectAll.addEventListener('click', () => { for (const id of toggles.keys()) selected.add(id); refresh(); });
  clear.addEventListener('click', () => { selected.clear(); refresh(); });
  submit.addEventListener('click', () => {
    if (!selected.size) return;
    const chosen = [...selected].sort((a,b) => a-b);
    confirmation.querySelector('[data-uye-confirm-count]').textContent = String(chosen.length);
    const unique = Array.from(crypto.getRandomValues(new Uint8Array(10)), b => b.toString(16).padStart(2, '0')).join('');
    const url = new URL('https://github.com/MustafaUnalUs/acipayam/new/main/data/uye-secimler');
    url.searchParams.set('filename', `g${generation}-a${String(album).padStart(2,'0')}-${unique}.json`);
    url.searchParams.set('value', JSON.stringify({generation,album,hide:chosen}));
    link.href = url.href;
    if (typeof confirmation.showModal === 'function') confirmation.showModal();
    else confirmation.setAttribute('open', '');
  });
  confirmation.querySelector('[data-uye-cancel]').addEventListener('click', () => {
    if (typeof confirmation.close === 'function') confirmation.close();
    else confirmation.removeAttribute('open');
  });
  preserveMode('.uye-album-adim');
  editing.classList.add('uye-duzenleme-acik');
  editor.hidden = false;
  refresh();
})();
