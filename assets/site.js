(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const store = {
    get(k) { try { return localStorage.getItem("acp:" + k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem("acp:" + k, v); } catch { /* yok say */ } },
  };
  const trLower = (s) => (s || "").toLocaleLowerCase("tr-TR");

  // Menü: geniş ekranda hep açık
  const menu = $(".menu");
  const mq = matchMedia("(min-width: 900px)");
  const syncMenu = () => { if (menu) menu.open = mq.matches; };
  syncMenu(); mq.addEventListener?.("change", syncMenu);

  // YouTube: tıklanınca yükle
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".yt button");
    if (!btn) return;
    const box = btn.parentElement;
    const f = document.createElement("iframe");
    f.src = `https://www.youtube-nocookie.com/embed/${box.dataset.id}?autoplay=1&rel=0`;
    f.title = btn.getAttribute("aria-label") || "Video";
    f.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
    f.allowFullscreen = true;
    box.replaceChildren(f);
    f.focus();
  });

  // Kapak çevirme
  $$("[data-flip]").forEach((fig) => {
    const btn = $("[data-flip-btn]", fig);
    if (!btn) return;
    btn.addEventListener("click", () => {
      const on = fig.classList.toggle("flipped");
      btn.textContent = on ? "Ön kapağa dön" : "Arka kapağı çevir";
    });
  });

  // Ana sayfa vitrini: kapağın üstüne gelince kitabı öne çıkar
  const vitrin = $("[data-vitrin]");
  const raw = $("#raf-veri");
  if (vitrin && raw) {
    const books = JSON.parse(raw.textContent);
    const feat = $(".vitrin-feature", vitrin);
    let current = ($(".spine.is-on", vitrin) || {}).dataset?.book;
    const show = (slug) => {
      if (!slug || slug === current || !books[slug]) return;
      current = slug;
      const b = books[slug];
      vitrin.style.setProperty("--book", b.color);
      $$(".spine", vitrin).forEach((s) => s.classList.toggle("is-on", s.dataset.book === slug));
      const set = (k, v) => { const el = $(`[data-f="${k}"]`, feat); if (el) el.textContent = v; };
      set("series", b.series); set("title", b.title); set("author", b.author); set("summary", b.summary);
      const rd = $('[data-f="read"]', feat);
      rd.hidden = !b.read; if (b.read) rd.href = b.read;
      $('[data-f="href"]', feat).href = b.href;
      const au = $('[data-f="audio"]', feat);
      if (au) { au.hidden = !b.audio; if (b.audio) au.href = b.audio; }
      feat.classList.remove("swap");
      requestAnimationFrame(() => feat.classList.add("swap"));
    };
    $$(".spine", vitrin).forEach((s) => {
      s.addEventListener("mouseenter", () => show(s.dataset.book));
      s.addEventListener("focus", () => show(s.dataset.book));
    });
  }


  // Kapak büyütme
  const groups = $$("[data-zoom-group]");
  if (groups.length) {
    const dlg = document.createElement("dialog");
    dlg.className = "lightbox";
    dlg.setAttribute("aria-label", "Kapak");
    dlg.innerHTML = '<div class="lb-top"><p></p><button type="button" class="lb-close" aria-label="Kapat">×</button></div>' +
      '<div class="lb-stage"><img alt=""></div><div class="lb-bottom"></div>';
    document.body.append(dlg);
    const img = $(".lb-stage img", dlg), title = $(".lb-top p", dlg), bottom = $(".lb-bottom", dlg);
    let items = [], idx = 0;
    const show = (i) => {
      idx = (i + items.length) % items.length;
      const it = items[idx];
      dlg.classList.remove("zoomed");
      img.src = it.dataset.full; img.alt = it.dataset.label; title.textContent = it.dataset.label;
      $$("button:not([data-step]):not([data-zoomtoggle])", bottom).forEach((b, j) => b.setAttribute("aria-pressed", String(j === idx)));
    };
    groups.forEach((g) => $$(".zoom", g).forEach((btn, i) => btn.addEventListener("click", () => {
      items = $$(".zoom", g);
      const many = items.length > 4;
      bottom.innerHTML = (many ? '<button type="button" data-step="-1">‹ Önceki</button><button type="button" data-step="1">Sonraki ›</button>'
        : items.map((it) => `<button type="button">${it.querySelector("span").textContent}</button>`).join("")) +
        '<button type="button" data-zoomtoggle>Yakınlaştır</button>';
      $$("button", bottom).forEach((b, j) => b.addEventListener("click", () => {
        if (b.dataset.step) { show(idx + Number(b.dataset.step)); return; }
        if (b.hasAttribute("data-zoomtoggle")) { dlg.classList.toggle("zoomed"); b.textContent = dlg.classList.contains("zoomed") ? "Sığdır" : "Yakınlaştır"; }
        else show(j);
      }));
      show(i);
      dlg.showModal();
    })));
    img.addEventListener("click", () => {
      dlg.classList.toggle("zoomed");
      const t = $("[data-zoomtoggle]", bottom); if (t) t.textContent = dlg.classList.contains("zoomed") ? "Sığdır" : "Yakınlaştır";
    });
    $(".lb-close", dlg).addEventListener("click", () => dlg.close());
    dlg.addEventListener("click", (e) => { if (e.target === dlg || e.target.classList.contains("lb-stage")) dlg.close(); });
    dlg.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") show(idx + 1);
      if (e.key === "ArrowLeft") show(idx - 1);
    });
  }

  // Okuma: yazı boyutu, ilerleme, kaldığın yer
  const reader = $(".reader");
  if (reader) {
    const root = document.documentElement;
    let size = Number(store.get("size")) || 0;
    const apply = () => root.style.setProperty("--read", `${1.3 + size * 0.0625}rem`);
    apply();
    $$("[data-size]").forEach((b) => b.addEventListener("click", () => {
      size = Math.max(-2, Math.min(5, size + Number(b.dataset.size)));
      store.set("size", size); apply();
    }));
    const bar = $(".progress span");
    const onScroll = () => {
      const h = document.documentElement.scrollHeight - innerHeight;
      if (bar) bar.style.width = `${h > 0 ? Math.min(100, (scrollY / h) * 100) : 0}%`;
    };
    addEventListener("scroll", onScroll, { passive: true }); onScroll();
    if (reader.dataset.book) store.set("last:" + reader.dataset.book, location.pathname);
  }

  // Parça listeleri: alttaki tek oynatıcıda çal
  let dock;
  const play = (btn) => {
    if (!dock) {
      dock = document.createElement("div");
      dock.className = "player-dock";
      dock.innerHTML = '<p></p><audio controls preload="none"></audio><button type="button" aria-label="Oynatıcıyı kapat">×</button>';
      document.body.append(dock);
      document.body.classList.add("has-dock");
      $("button", dock).addEventListener("click", () => {
        $("audio", dock).pause(); dock.remove(); dock = null; document.body.classList.remove("has-dock");
        $$("[data-track][aria-current]").forEach((b) => b.removeAttribute("aria-current"));
      });
    }
    $$("[data-track][aria-current]").forEach((b) => b.removeAttribute("aria-current"));
    btn.setAttribute("aria-current", "true");
    const a = $("audio", dock);
    a.src = btn.dataset.track;
    $("p", dock).textContent = $(".toc-t", btn)?.textContent || "";
    a.play().catch(() => {});
    a.onended = () => {
      const next = btn.closest("li")?.nextElementSibling?.querySelector("[data-track]");
      if (next) play(next);
    };
  };
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-track]");
    if (b) play(b);
  });
  // Aynı anda tek ses
  document.addEventListener("play", (e) => {
    $$("audio").forEach((a) => { if (a !== e.target) a.pause(); });
  }, true);

  // Tablo ve liste süzgeçleri
  $$("[data-filter]").forEach((inp) => inp.addEventListener("input", () => {
    const q = trLower(inp.value.trim());
    $$("table[data-filterable] tbody tr").forEach((tr) => { tr.hidden = q && !trLower(tr.textContent).includes(q); });
  }));
  $$("[data-filter-list]").forEach((inp) => inp.addEventListener("input", () => {
    const q = trLower(inp.value.trim());
    $$(`${inp.dataset.filterList} > li`).forEach((li) => { li.hidden = q && !trLower(li.textContent).includes(q); });
  }));

  // Şehit Bilgi Kapısı
  const list = $("#list");
  if (list && document.body.classList.contains("page-martyrs")) {
    const q = $("#q"), war = $("#war"), ilce = $("#ilce"), count = $("#count"), more = $("#more");
    const PAGE = 60;
    let H = [], R = [], hits = [], shown = PAGE;
    const idx = (name) => H.indexOf(name);
    const v = (r, name) => { const x = r[idx(name)]; return x && x !== "-" ? x : ""; };
    const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const fill = (sel, name) => {
      const counts = {};
      R.forEach((r) => { const x = v(r, name); if (x) counts[x] = (counts[x] || 0) + 1; });
      Object.keys(counts).sort((a, b) => a.localeCompare(b, "tr")).forEach((k) => {
        const o = document.createElement("option"); o.value = k; o.textContent = `${k} (${counts[k]})`; sel.append(o);
      });
    };
    const render = () => {
      const t = trLower(q.value.trim());
      const ES = { gaysar: ["kayser"], "yeşilyuva": ["kayser"], kayser: ["yeşilyuva", "gaysar"], "karahöyük": ["karahüyük"], "karahüyük": ["karahöyük"], corum: ["çorum"], "çorum": ["corum"], dodurga: ["dodurgalar"] };
      const ts = t ? [t].concat(ES[t] || []) : [];
      hits = R.filter((r) => (!war.value || v(r, "HARP") === war.value) && (!ilce.value || v(r, "İLÇE") === ilce.value)
        && (!t || ts.some((x) => trLower(r.join(" ")).includes(x))));
      const fields = ["BABA ADI", "LAKABI", "DOĞUM TARİHİ", "İLÇE", "MAHALLE - KÖY", "SINIF", "RÜTBE", "CEPHE", "ŞEHADET TARİHİ", "ŞEHADET YERİ", "BİRLİK", "KOLORDU", "FIRKA", "ALAY", "TABUR", "BÖLÜK"];
      list.innerHTML = hits.slice(0, shown).map((r) => {
        const place = [v(r, "MAHALLE - KÖY"), v(r, "İLÇE")].filter(Boolean).join(", ") || "Denizli";
        const dl = fields.map((f) => v(r, f) ? `<dt>${esc(f.charAt(0) + trLower(f.slice(1)))}</dt><dd>${esc(v(r, f))}</dd>` : "").join("");
        return `<li><details><summary><b>${esc(v(r, "AD SOYAD"))}</b><span>${esc(place)}</span><span class="war">${esc(v(r, "HARP"))}${v(r, "ŞEHADET TARİHİ") ? " · " + esc(v(r, "ŞEHADET TARİHİ")) : ""}</span></summary><dl>${dl}</dl></details></li>`;
      }).join("");
      count.textContent = hits.length === R.length ? `${R.length.toLocaleString("tr-TR")} kaydın tamamı` :
        hits.length ? `${hits.length.toLocaleString("tr-TR")} kayıt bulundu` + (ts.length > 1 ? ` (eski yazımı “${ts.slice(1).join(", ")}” da arandı)` : "") : "";
      if (!hits.length) {
        const acp = R.filter((r) => v(r, "İLÇE") === "ACIPAYAM").length;
        count.innerHTML = `“${esc(q.value.trim())}” ile eşleşen kayıt bulunamadı. Arşivde köy adları dönemin yazımıyla geçer; kaydın olmadığı anlamına gelmeyebilir.` +
          `<span class="yok-adim">${ilce.value !== "ACIPAYAM" ? `<button type="button" data-ilce="ACIPAYAM" class="btn">Acıpayam ilçesindeki kayıtları göster (${acp.toLocaleString("tr-TR")})</button>` : ""}` +
          `${ilce.value || war.value ? `<button type="button" data-temizle class="btn btn-line">Süzgeçleri kaldır</button>` : ""}</span>`;
      }
      more.hidden = hits.length <= shown;
    };
    const restart = () => { shown = PAGE; render(); };
    fetch("/veri/sehitler.json").then((r) => r.json()).then((d) => {
      H = d.h; R = d.r;
      fill(war, "HARP"); fill(ilce, "İLÇE");
      const u = new URLSearchParams(location.search);
      if (u.get("q")) q.value = u.get("q");
      if (u.get("ilce")) ilce.value = u.get("ilce");
      render();
    }).catch(() => { count.textContent = "Kayıtlar yüklenemedi. Sayfayı yenileyin."; });
    q.addEventListener("input", restart); war.addEventListener("change", restart); ilce.addEventListener("change", restart);
    count.addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      if (b.dataset.ilce) { ilce.value = b.dataset.ilce; q.value = ""; }
      if (b.hasAttribute("data-temizle")) { ilce.value = ""; war.value = ""; }
      restart(); q.focus();
    });
    more.addEventListener("click", () => { shown += PAGE; render(); });
  }
})();

// Canlı Mini Sohbet: Messenger gibi; en yeni mesaj en altta, liste sürekli yukarı kayar.
(() => {
  const list = document.getElementById("chat-list");
  const form = document.getElementById("chat-form");
  if (!list || !form) return;
  const akis = document.getElementById("ms-akis") || list.parentElement;
  const status = document.getElementById("chat-status");
  const durBtn = document.getElementById("ms-dur");
  const kimlik = document.getElementById("ms-kimlik"), kim = document.getElementById("ms-kim"), kimAd = document.getElementById("ms-kim-ad");
  const ta = form.querySelector("textarea");
  const bellek = { al(k) { try { return localStorage.getItem(k); } catch { return null; } }, koy(k, v) { try { localStorage.setItem(k, v); } catch {} } };
  let benim = new Set(JSON.parse(bellek.al("ms-benim") || "[]"));
  let son = [], durdu = bellek.al("ms-durdu") === "1", elle = false, bekle = 0;

  // kim yazıyor: bir kez sorulur, hatırlanır
  const kimiGoster = () => {
    const ad = bellek.al("ms-ad"), yer = bellek.al("ms-yer") || "";
    if (ad && kim) {
      form.elements.name.value = ad; form.elements.hometown.value = yer;
      kimAd.textContent = ad + (yer ? " · " + yer : ""); kim.hidden = false; kimlik.hidden = true;
    } else if (kim) { kim.hidden = true; kimlik.hidden = false; }
  };
  document.getElementById("ms-degis")?.addEventListener("click", () => { kim.hidden = true; kimlik.hidden = false; form.elements.name.focus(); });
  kimiGoster();

  const zaman = (v) => {
    const d = new Date(String(v).includes("T") ? v : String(v).replace(" ", "T") + "Z");
    if (isNaN(d)) return "";
    const fark = (Date.now() - d) / 6e4;
    if (fark < 1) return "az önce";
    if (fark < 60) return Math.round(fark) + " dk önce";
    if (fark < 1440 && new Date().getDate() === d.getDate()) return "bugün " + d.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
    return d.toLocaleDateString("tr-TR", { day: "numeric", month: "short" }) + (d.getFullYear() !== new Date().getFullYear() ? " " + d.getFullYear() : "");
  };
  const balon = (m, yeni) => {
    const li = document.createElement("li");
    li.className = "ms-m" + (benim.has(String(m.id)) ? " ms-ben" : "") + (yeni ? " ms-yeni" : "");
    li.dataset.id = m.id;
    const kim = document.createElement("span"); kim.className = "ms-ad"; kim.textContent = m.name + (m.hometown ? " · " + m.hometown : "");
    const q = document.createElement("p"); q.textContent = m.message;
    const t = document.createElement("time"); t.textContent = zaman(m.created_at);
    li.append(kim, q, t); return li;
  };
  const ciz = (msgs, yeniIdler = new Set()) => {
    const sira = [...msgs].sort((a, b) => a.id - b.id);   // eski üstte, yeni altta
    list.replaceChildren();
    if (!sira.length) { const li = document.createElement("li"); li.className = "ms-bilgi"; li.textContent = "İlk selamı siz bırakın."; list.append(li); return; }
    sira.forEach((m) => list.append(balon(m, yeniIdler.has(m.id))));
    const sayi = document.getElementById("ms-sayi"); if (sayi) sayi.textContent = sira.length + " mesaj";
  };
  const enAlta = () => { akis.scrollTop = akis.scrollHeight; };

  // sürekli yukarı kayma (en alttaki en yeni mesaja doğru), sonra baştan
  let onceki = 0, birikim = 0;
  const hiz = 22; // piksel/saniye
  const adim = (t) => {
    const dt = onceki ? Math.min(0.1, (t - onceki) / 1000) : 0; onceki = t;
    const max = akis.scrollHeight - akis.clientHeight;
    if (!durdu && !elle && Date.now() > bekle && max > 4 && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      birikim += hiz * dt;
      if (birikim >= 1) { akis.scrollTop += Math.floor(birikim); birikim -= Math.floor(birikim); }
      if (akis.scrollTop >= max - 1) {           // sona geldi: en yeniyi biraz göster, sonra başa dön
        bekle = Date.now() + 3500;
        setTimeout(() => { if (!durdu && !elle) { akis.classList.add("ms-gecis"); setTimeout(() => { akis.scrollTop = 0; akis.classList.remove("ms-gecis"); }, 350); } }, 3500);
      }
    }
    requestAnimationFrame(adim);
  };
  requestAnimationFrame(adim);
  // kullanıcı elle kaydırırsa ya da üzerine gelirse kısa süre durur
  const elleDur = () => { elle = true; clearTimeout(elleDur.t); elleDur.t = setTimeout(() => { elle = false; }, 6000); };
  ["wheel", "touchstart", "pointerdown", "keydown"].forEach((e) => akis.addEventListener(e, elleDur, { passive: true }));
  akis.addEventListener("mouseenter", () => { elle = true; });
  akis.addEventListener("mouseleave", () => { elle = false; });
  const durGoster = () => { if (!durBtn) return; durBtn.setAttribute("aria-pressed", durdu); durBtn.querySelector("span").textContent = durdu ? "Kaydır" : "Durdur"; };
  durBtn?.addEventListener("click", () => { durdu = !durdu; bellek.koy("ms-durdu", durdu ? "1" : "0"); durGoster(); });
  durGoster();

  const load = async (ilk) => {
    try {
      const r = await fetch("/api/mini-sohbet", { cache: "no-store" });
      if (!r.ok) throw new Error();
      const msgs = ((await r.json()).messages) || [];
      const eski = new Set(son.map((m) => m.id));
      const yeniler = ilk ? new Set() : new Set(msgs.filter((m) => !eski.has(m.id)).map((m) => m.id));
      if (ilk || yeniler.size || msgs.length !== son.length) {
        const konum = akis.scrollTop; son = msgs; ciz(msgs, yeniler);
        if (yeniler.size) { enAlta(); bekle = Date.now() + 5000; } else if (ilk) { akis.scrollTop = 0; bekle = Date.now() + 2500; } else akis.scrollTop = konum;
      }
    } catch { if (ilk) list.innerHTML = '<li class="ms-bilgi">Mini Sohbet şu an yüklenemedi. Biraz sonra yeniden deneyin.</li>'; }
  };

  // yazma kutusu: kendiliğinden büyür; Enter gönderir, Shift+Enter alt satır
  const boyla = () => { ta.style.height = "auto"; ta.style.height = Math.min(ta.scrollHeight, 110) + "px"; };
  ta.addEventListener("input", boyla);
  ta.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); } });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!form.elements.name.value.trim()) { kim.hidden = true; kimlik.hidden = false; form.elements.name.focus(); status.textContent = "Önce adınızı yazın."; return; }
    const btn = form.querySelector(".ms-gonder") || form.querySelector("button[type=submit]"); btn.disabled = true; status.textContent = "Gönderiliyor…";
    try {
      const r = await fetch("/api/mini-sohbet", { method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify(Object.fromEntries(new FormData(form))) });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.error || "Mesaj gönderilemedi.");
      bellek.koy("ms-ad", form.elements.name.value.trim()); bellek.koy("ms-yer", form.elements.hometown.value.trim());
      if (d.message?.id) { benim.add(String(d.message.id)); bellek.koy("ms-benim", JSON.stringify([...benim].slice(-50))); }
      form.elements.message.value = ""; boyla(); status.textContent = ""; kimiGoster();
      await load(false); enAlta(); bekle = Date.now() + 5000;
    } catch (err) { status.textContent = err.message || "Mesaj gönderilemedi; yeniden deneyin."; }
    finally { btn.disabled = false; ta.focus(); }
  });
  load(true);
  setInterval(() => load(false), 20000);
})();

/* paylaş: bulunduğu adresi kullan */
document.querySelectorAll("[data-share]").forEach((a) => {
  const u = encodeURIComponent(location.href.split("#")[0]), t = encodeURIComponent(document.title);
  a.href = { wa: `https://wa.me/?text=${t}%20${u}`, fb: `https://www.facebook.com/sharer/sharer.php?u=${u}`,
             x: `https://x.com/intent/post?text=${t}&url=${u}` }[a.dataset.share];
});

/* zaman makinesi sekmeleri */
document.querySelectorAll(".zm").forEach((zm) => {
  const tabs = [...zm.querySelectorAll('[role="tab"]')];
  const pick = (t) => tabs.forEach((x) => {
    const on = x === t;
    x.setAttribute("aria-selected", on); x.tabIndex = on ? 0 : -1;
    const pnl = document.getElementById(x.getAttribute("aria-controls"));
    pnl.hidden = !on; if (on) pnl.querySelector(".zm-screen").scrollTop = 0;
  });
  tabs.forEach((t, i) => {
    t.addEventListener("click", () => pick(t));
    t.addEventListener("keydown", (e) => {
      const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (d) { const n = tabs[(i + d + tabs.length) % tabs.length]; pick(n); n.focus(); }
    });
  });
});

/* koyu / açık görünüm düğmesi */
(() => {
  const b = document.getElementById("tema");
  if (!b) return;
  const root = document.documentElement;
  const meta = document.querySelector('meta[name="theme-color"]');
  b.addEventListener("click", () => {
    const t = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", t);
    try { localStorage.setItem("tema", t); } catch { /* yok say */ }
  });
  const mq = matchMedia("(prefers-color-scheme: dark)");
  mq.addEventListener?.("change", (e) => {
    let saved = null;
    try { saved = localStorage.getItem("tema"); } catch { /* yok say */ }
    if (saved !== "light" && saved !== "dark") root.setAttribute("data-theme", e.matches ? "dark" : "light");
  });
  if (meta) meta.content = "#0f1924";
})();

/* bölümler arası kolay geçiş: klavye okları, telefonda kaydırma, alttaki küçük çubuk */
(() => {
  const prevA = document.querySelector(".pager-prev, .r-pager a:not(.nx)");
  const nextA = document.querySelector(".pager-next, .r-pager a.nx");
  if (!prevA && !nextA) return;
  const go = (a) => { if (a && a.href) location.href = a.href; };
  const label = (a) => (a ? [...a.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").trim() : "");

  // 1) Bilgisayar: ← → tuşları
  addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    const t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    if (document.querySelector("dialog[open]")) return;
    if (e.key === "ArrowRight") go(nextA);
    else if (e.key === "ArrowLeft") go(prevA);
  });

  // 2) Alttaki küçük geçiş çubuğu
  const pos = document.querySelector(".chap-band-in span, .r-band span");
  const bar = document.createElement("nav");
  bar.className = "gecis";
  bar.setAttribute("aria-label", "Bölüm geçişi");
  const mk = (a, cls, arrow, txt) => {
    const el = document.createElement(a ? "a" : "span");
    el.className = cls + (a ? "" : " is-off");
    if (a) { el.href = a.href; el.title = label(a); }
    el.innerHTML = cls === "g-prev" ? `<b aria-hidden="true">${arrow}</b><span>${txt}</span>` : `<span>${txt}</span><b aria-hidden="true">${arrow}</b>`;
    return el;
  };
  const mid = document.createElement("span");
  mid.className = "g-mid";
  mid.textContent = pos ? pos.textContent.replace(/^Bölüm\s*/, "") : "";
  bar.append(mk(prevA, "g-prev", "‹", "Önceki"), mid, mk(nextA, "g-next", "›", nextA && /sonu|sayfasına/i.test(nextA.textContent) ? "Kitaba dön" : "Sonraki"));
  document.body.append(bar);
  document.body.classList.add("has-gecis");

  // aşağı okurken gizlen, yukarı kaydırınca ya da sona gelince görün
  let lastY = scrollY;
  const onScroll = () => {
    const y = scrollY;
    const nearEnd = y + innerHeight > document.documentElement.scrollHeight - 600;
    bar.classList.toggle("is-hidden", y > lastY + 4 && y > 300 && !nearEnd);
    if (y < lastY - 4 || nearEnd) bar.classList.remove("is-hidden");
    lastY = y;
  };
  addEventListener("scroll", onScroll, { passive: true });

  // 3) Telefon: metni sağa/sola kaydırarak geç
  const area = document.querySelector(".reader") || document.body;
  let sx = 0, sy = 0, st = 0, ok = false;
  area.addEventListener("touchstart", (e) => {
    if (e.touches.length !== 1) { ok = false; return; }
    sx = e.touches[0].clientX; sy = e.touches[0].clientY; st = Date.now(); ok = true;
  }, { passive: true });
  area.addEventListener("touchend", (e) => {
    if (!ok || getSelection().toString()) return;
    const t = e.changedTouches[0], dx = t.clientX - sx, dy = t.clientY - sy;
    if (Date.now() - st < 700 && Math.abs(dx) > 90 && Math.abs(dx) > Math.abs(dy) * 2.2) {
      bar.classList.add(dx < 0 ? "go-next" : "go-prev");
      go(dx < 0 ? nextA : prevA);
    }
  }, { passive: true });
})();

/* okuma alanının iki yanında oklar + telefonda kaydırma ipucu */
(() => {
  const reader = document.querySelector(".reader");
  const prevA = document.querySelector(".pager-prev, .r-pager a:not(.nx)");
  const nextA = document.querySelector(".pager-next, .r-pager a.nx");
  if (!reader || (!prevA && !nextA)) return;
  const mk = (a, cls, ch, lab) => {
    const el = document.createElement(a ? "a" : "span");
    el.className = "yan-ok " + cls + (a ? "" : " is-off");
    if (a) { el.href = a.href; el.setAttribute("aria-label", lab); el.title = lab; }
    el.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ch}"/></svg>`;
    document.body.append(el);
    return el;
  };
  const L = mk(prevA, "yan-sol", "M15 5l-7 7 7 7", "Önceki bölüm");
  const R = mk(nextA, "yan-sag", "M9 5l7 7-7 7", nextA && /sonu|sayfasına/i.test(nextA.textContent) ? "Kitaba dön" : "Sonraki bölüm");
  const place = () => {
    const r = reader.getBoundingClientRect();
    L.style.left = Math.max(8, r.left - 64) + "px";
    R.style.left = Math.min(innerWidth - 56, r.right + 16) + "px";
    const room = r.left > 80;
    L.hidden = R.hidden = !room;
  };
  place();
  addEventListener("resize", place);
  const hint = document.createElement("p");
  hint.className = "kaydir-ipucu";
  hint.innerHTML = "<span aria-hidden=\"true\">←</span> Bölüm değiştirmek için yazıyı sağa ya da sola kaydırın <span aria-hidden=\"true\">→</span>";
  const pager = document.querySelector(".pager, .r-pager");
  (pager ? pager.parentNode : reader).insertBefore(hint, pager || null);
})();

/* kaldığın yerden devam et */
(() => {
  const K = (base) => "devam:" + base;
  const get = (k) => { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch { return null; } };
  const set = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* yok say */ } };
  const band = document.querySelector(".chap-band-in > a, .r-band > a");
  const reader = document.querySelector(".reader");
  if (band && reader) {
    const base = band.getAttribute("href");
    const num = (document.querySelector(".chap-num, .r-num") || {}).textContent || "";
    const title = (reader.querySelector("h1") || {}).textContent || "";
    const frac = () => { const h = document.documentElement.scrollHeight - innerHeight; return h > 0 ? scrollY / h : 0; };
    const save = () => {
      const f = frac();
      if (Number(num) > 1 || f > .08) set(K(base), { u: location.pathname, n: num.trim(), t: title.trim(), f: Math.round(f * 1000) / 1000, z: Date.now(), k: (band.textContent || "").trim() });
    };
    if (location.hash === "#devam") {
      const s = get(K(base));
      if (s && s.u === location.pathname && s.f > .02) {
        addEventListener("load", () => scrollTo(0, s.f * (document.documentElement.scrollHeight - innerHeight)));
      }
    }
    let t;
    addEventListener("scroll", () => { clearTimeout(t); t = setTimeout(save, 400); }, { passive: true });
    addEventListener("pagehide", save);
    if (Number(num) > 1) setTimeout(save, 1500);
    return;
  }
  const acts = document.querySelector(".bk-actions");
  if (!acts) return;
  const s = get(K(location.pathname));
  if (!s || !s.u) return;
  const a = document.createElement("a");
  a.className = "devam";
  a.href = s.u + "#devam";
  const pct = s.f ? ` · %${Math.max(1, Math.round(s.f * 100))}` : "";
  a.innerHTML = `<span class="devam-k">Kaldığınız yer${pct}</span><b></b><span class="devam-go">Devam et <span aria-hidden="true">→</span></span>`;
  a.querySelector("b").textContent = (s.n ? s.n + " · " : "") + s.t;
  acts.parentNode.insertBefore(a, acts);
  const main = acts.querySelector(".ba-main span");
  if (main) main.textContent = "Baştan başla";
})();

/* site içi arama */
(() => {
  const q = document.getElementById("ara-q");
  if (!q) return;
  const out = document.getElementById("ara-sonuc"), st = document.getElementById("ara-durum");
  const MAP = { "ı": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c", "â": "a", "î": "i", "û": "u" };
  const norm = (s) => s.toLocaleLowerCase("tr").replace(/[ışğüöçâîû]/g, (c) => MAP[c]);
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  let DOC = null, SEH = null;
  const load = () => Promise.all([
    DOC || fetch("/veri/ara.json").then((r) => r.json()).then((d) => (DOC = d.map((x) => ({ ...x, n: norm(x.x), nt: norm(x.t + " " + x.b) })))),
    SEH || fetch("/veri/sehitler.json").then((r) => r.json()).then((d) => (SEH = d)),
  ]);
  const snip = (x, nx, w) => {
    const i = nx.indexOf(w);
    if (i < 0) return esc(x.slice(0, 160)) + "…";
    const a = Math.max(0, i - 70), b = Math.min(x.length, i + w.length + 110);
    return (a ? "…" : "") + esc(x.slice(a, i)) + "<mark>" + esc(x.slice(i, i + w.length)) + "</mark>" + esc(x.slice(i + w.length, b)) + (b < x.length ? "…" : "");
  };
  const group = (title, rows, all) => rows.length ? `<section class="ara-grup"><h2>${title} <span>(${all})</span></h2><ul class="ara-list">${rows.join("")}</ul></section>` : "";
  const run = () => {
    const raw = q.value.trim(), w = norm(raw);
    history.replaceState(null, "", raw ? "?q=" + encodeURIComponent(raw) : location.pathname);
    if (w.length < 2) { out.innerHTML = ""; st.textContent = "En az iki harf yazın."; return; }
    st.textContent = "Aranıyor…";
    load().then(() => {
      const hits = DOC.filter((d) => d.n.includes(w) || d.nt.includes(w))
        .map((d) => ({ d, s: (d.nt.includes(w) ? 50 : 0) + d.n.split(w).length - 1 })).sort((a, b) => b.s - a.s);
      const row = ({ d }) => `<li><a href="${d.u}"><b>${esc(d.t || d.b)}</b><small>${esc(d.k)}${d.b && d.b !== d.t ? " · " + esc(d.b) : ""}</small><p>${snip(d.x, d.n, w)}</p></a></li>`;
      const by = (k) => hits.filter((h) => h.d.k === k);
      const ki = SEH.h.indexOf("AD SOYAD"), ko = SEH.h.indexOf("MAHALLE - KÖY"), kh = SEH.h.indexOf("HARP");
      const sh = SEH.r.filter((r) => norm(r.join(" ")).includes(w));
      const shRows = sh.slice(0, 8).map((r) => `<li><a href="/sehit-bilgi-kapisi/?q=${encodeURIComponent(r[0])}&ac=1"><b>${esc(r[ki])}</b><small>${esc([r[ko], r[kh]].filter((x) => x && x !== "-").join(" · "))}</small></a></li>`);
      if (sh.length > 8) shRows.push(`<li><a href="/sehit-bilgi-kapisi/?q=${encodeURIComponent(raw)}"><b>Bütün ${sh.length} şehit kaydını göster →</b></a></li>`);
      const kit = by("Kitap"), koy = by("Köy görüşmesi"), say = by("Sayfa");
      out.innerHTML = group("Kitaplar", kit.slice(0, 30).map(row), kit.length) + group("Köy görüşmeleri", koy.slice(0, 30).map(row), koy.length)
        + group("Şehit kayıtları", shRows, sh.length) + group("Diğer sayfalar", say.slice(0, 15).map(row), say.length);
      const n = hits.length + sh.length;
      st.textContent = n ? `“${raw}” için ${n.toLocaleString("tr-TR")} sonuç` : `“${raw}” için sonuç bulunamadı. Yazımı değiştirmeyi deneyin.`;
    }).catch(() => { st.textContent = "Arama yüklenemedi. Sayfayı yenileyin."; });
  };
  let t;
  q.addEventListener("input", () => { clearTimeout(t); t = setTimeout(run, 250); });
  q.form.addEventListener("submit", (e) => { e.preventDefault(); run(); });
  const init = new URLSearchParams(location.search).get("q");
  if (init) { q.value = init; run(); } else q.focus();
})();
/* şehit sayfası: ?q= ile gelen aramayı uygula */
(() => {
  const q = document.getElementById("q");
  const v = new URLSearchParams(location.search).get("q");
  if (q && v && document.body.classList.contains("page-martyrs")) {
    q.value = v;
    const ac = new URLSearchParams(location.search).get("ac");
    const go = () => {
      q.dispatchEvent(new Event("input"));
      if (ac) setTimeout(() => { const d = document.querySelectorAll("#list details"); if (d.length === 1) { d[0].open = true; d[0].scrollIntoView({ block: "center" }); } }, 100);
    };
    setTimeout(go, 600); setTimeout(go, 1800);
  }
})();

/* bölüm sesi: tam kaydın yalnızca bu bölüme ait kısmı */
document.querySelectorAll(".dinle-kutu audio[data-start]").forEach((au) => {
  const a = parseFloat(au.dataset.start), z = parseFloat(au.dataset.end);
  au.addEventListener("play", () => { if (au.currentTime < a - 1 || au.currentTime >= z) au.currentTime = a; });
  au.addEventListener("timeupdate", () => { if (au.currentTime >= z) { au.pause(); au.currentTime = a; } });
});

/* harita: tam ekran, yakınlaştır / sürükle */
document.querySelectorAll(".map").forEach((map) => {
  const ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>';
  const btn = document.createElement("button");
  btn.type = "button"; btn.className = "map-buyut"; btn.innerHTML = ICON + "<span>Büyüt</span>";
  btn.setAttribute("aria-label", "Haritayı tam ekran büyüt");
  map.appendChild(btn);
  const open = () => {
    const ov = document.createElement("div");
    ov.className = "harita-tam"; ov.setAttribute("role", "dialog"); ov.setAttribute("aria-modal", "true"); ov.setAttribute("aria-label", "Büyütülmüş köy haritası");
    ov.innerHTML = '<div class="ht-bar"><b>Köy köy Acıpayam</b><span class="ht-ipucu">Yakınlaştırın, sürükleyin, köye dokunun</span>' +
      '<button type="button" data-z="1" aria-label="Yakınlaştır">+</button><button type="button" data-z="-1" aria-label="Uzaklaştır">−</button>' +
      '<button type="button" class="ht-kapat" aria-label="Kapat">✕</button></div><div class="ht-alan"><div class="ht-ic"></div></div>';
    const alan = ov.querySelector(".ht-alan"), ic = ov.querySelector(".ht-ic");
    const kopya = map.cloneNode(true);
    kopya.querySelector(".map-buyut").remove();
    kopya.querySelector("img").removeAttribute("loading");
    ic.appendChild(kopya);
    document.body.appendChild(ov);
    document.documentElement.classList.add("ht-acik");
    let s = 1, tx = 0, ty = 0, W, H;
    const img = kopya.querySelector("img");
    const ratio = (img.naturalWidth || img.width) / (img.naturalHeight || img.height);
    const fit = () => {
      const r = alan.getBoundingClientRect();
      H = r.height - 24; W = H * ratio;
      if (W > r.width - 24) { W = r.width - 24; H = W / ratio; }
      kopya.style.width = W + "px";
      s = 1; tx = (r.width - W) / 2; ty = (r.height - H) / 2; apply();
    };
    const apply = () => {
      ic.style.transform = `translate(${tx}px,${ty}px) scale(${s})`;
      ov.classList.toggle("ht-yakin", s >= 1.5);
      kopya.style.setProperty("--ps", 1 / Math.sqrt(s));
    };
    const zoomAt = (f, cx, cy) => {
      const ns = Math.min(6, Math.max(1, s * f));
      tx = cx - (cx - tx) * ns / s; ty = cy - (cy - ty) * ns / s; s = ns;
      if (s === 1) { fit(); return; }
      apply();
    };
    const center = () => { const r = alan.getBoundingClientRect(); return [r.width / 2, r.height / 2]; };
    const close = () => { ov.remove(); document.documentElement.classList.remove("ht-acik"); removeEventListener("resize", fit); removeEventListener("keydown", key); btn.focus(); };
    const key = (e) => { if (e.key === "Escape") close(); else if (e.key === "+" || e.key === "=") zoomAt(1.4, ...center()); else if (e.key === "-") zoomAt(1 / 1.4, ...center()); };
    ov.querySelector(".ht-kapat").onclick = close;
    ov.querySelectorAll("[data-z]").forEach((b) => (b.onclick = () => zoomAt(b.dataset.z > 0 ? 1.5 : 1 / 1.5, ...center())));
    alan.addEventListener("wheel", (e) => { e.preventDefault(); const r = alan.getBoundingClientRect(); zoomAt(e.deltaY < 0 ? 1.15 : 1 / 1.15, e.clientX - r.left, e.clientY - r.top); }, { passive: false });
    const pts = new Map(); let moved = 0, last = null, pinch = null;
    alan.addEventListener("pointerdown", (e) => { pts.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; last = [e.clientX, e.clientY];
      if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); } });
    alan.addEventListener("pointermove", (e) => {
      if (!pts.has(e.pointerId)) return;
      pts.set(e.pointerId, [e.clientX, e.clientY]);
      if (pts.size === 2 && pinch) {
        const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), r = alan.getBoundingClientRect();
        zoomAt(d / pinch, (a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top); pinch = d; moved = 99; return;
      }
      const dx = e.clientX - last[0], dy = e.clientY - last[1]; last = [e.clientX, e.clientY];
      moved += Math.abs(dx) + Math.abs(dy);
      if (moved > 6) { alan.setPointerCapture(e.pointerId); tx += dx; ty += dy; apply(); }
    });
    const up = (e) => { pts.delete(e.pointerId); if (pts.size < 2) pinch = null; if (pts.size === 1) last = [...pts.values()][0]; };
    alan.addEventListener("pointerup", up); alan.addEventListener("pointercancel", up);
    alan.addEventListener("click", (e) => { if (moved > 6) { e.preventDefault(); e.stopPropagation(); } }, true);
    alan.addEventListener("dblclick", (e) => { const r = alan.getBoundingClientRect(); zoomAt(2, e.clientX - r.left, e.clientY - r.top); });
    addEventListener("resize", fit); addEventListener("keydown", key);
    if (img.complete) fit(); else img.onload = fit;
    ov.querySelector(".ht-kapat").focus();
  };
  btn.addEventListener("click", open);
  map.addEventListener("click", (e) => { if (!e.target.closest(".pin, .map-buyut")) open(); });
});

/* adres #radyo gibi bir kapalı bölümü gösteriyorsa aç */
(() => {
  const ac = () => {
    const h = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    const d = h && (h.tagName === "DETAILS" ? h : h.closest("details"));
    if (d && !d.open) { d.open = true; h.scrollIntoView(); }
  };
  ac(); addEventListener("hashchange", ac);
})();

/* çevrimdışı okuma */
if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("/sw.js").catch(() => {});

/* "Bu köyü siz anlatın" */
(() => {
  const d = document.getElementById("koy-dlg");
  if (!d) return;
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-koy]");
    if (!t) return;
    e.preventDefault(); e.stopPropagation();
    d.querySelector("[data-koy-ad]").textContent = t.dataset.koy;
    d.showModal ? d.showModal() : d.setAttribute("open", "");
  }, true);
  d.addEventListener("click", (e) => { if (e.target === d) d.close(); });
})();

/* "Bu fotoğrafı tanıyor musunuz?" */
(() => {
  const d = document.getElementById("foto-dlg");
  if (!d) return;
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-foto]");
    if (!t) return;
    e.preventDefault();
    d.querySelectorAll("[data-foto-no]").forEach((x) => (x.textContent = t.dataset.foto));
    d.showModal ? d.showModal() : d.setAttribute("open", "");
  });
  d.addEventListener("click", (e) => { if (e.target === d) d.close(); });
})();

/* Mahalleni bul */
document.querySelectorAll(".mh-bul").forEach((f) => {
  let map = {}; try { map = JSON.parse(f.dataset.mahalle); } catch (e) {}
  const N = (s) => s.toLocaleLowerCase("tr").replace(/[ıİ]/g, "i").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]/g, "");
  const idx = Object.entries(map).map(([k, v]) => [N(k), v, k]);
  const q = f.querySelector("input"), not = f.querySelector(".mh-bul-not");
  const bul = (t) => { const n = N(t); if (!n) return null; return (idx.find((x) => x[0] === n) || idx.find((x) => x[0].startsWith(n)) || idx.find((x) => x[0].includes(n)) || [])[1]; };
  f.addEventListener("submit", (e) => {
    e.preventDefault();
    const h = bul(q.value);
    if (h) location.href = "/mahalle/" + h + "/";
    else { not.hidden = false; not.textContent = "“" + q.value + "” adında bir mahalle bulamadık. Listeden seçmeyi deneyin."; }
  });
  q.addEventListener("change", () => { const h = map[q.value]; if (h) location.href = "/mahalle/" + h + "/"; });
});

/* radyo: kayıt bağlantısını kopyala; adresle gelinen kaydı vurgula */
(() => {
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-kopya]"); if (!b) return;
    const ok = () => { const t = b.textContent; b.textContent = "Kopyalandı ✓︎"; setTimeout(() => (b.textContent = t), 1800); };
    (navigator.clipboard ? navigator.clipboard.writeText(b.dataset.kopya) : Promise.reject()).then(ok).catch(() => prompt("Bağlantı:", b.dataset.kopya));
  });
  const h = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (h && h.classList.contains("rec")) { h.classList.add("rec-vurgu"); setTimeout(() => h.scrollIntoView({ block: "center" }), 200); }
})();

/* ana sayfa: son okunan kitaba devam */
(() => {
  const yer = document.querySelector("[data-devam-yer]");
  if (!yer) return;
  let son = null;
  try {
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (!k || !k.startsWith("devam:")) continue;
      const v = JSON.parse(localStorage.getItem(k) || "null");
      if (v && v.u && (!son || (v.z || 0) > (son.z || 0))) son = Object.assign({ base: k.slice(6) }, v);
    }
  } catch (e) { return; }
  if (!son) return;
  const kitap = son.k || (document.querySelector(`a[href="${son.base}"] .book-title`) || {}).textContent || "";
  // küçük hatırlatıcı: Kitaplarımız başlığının altında
  const hedef = document.querySelector("#kitaplar .blok-head");
  const a = document.createElement("a");
  a.className = "devam-hap";
  a.href = son.u + "#devam";
  const yuzde = son.f ? " · %" + Math.max(1, Math.round(son.f * 100)) : "";
  a.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12v18l-6-4-6 4z"/></svg><span class="dh-k">Kaldığınız yer</span><b></b><span class="dh-o" aria-hidden="true">→</span>`;
  a.querySelector("b").textContent = (kitap ? kitap.trim() : "") + yuzde + (son.n ? " · " + son.n + ". bölüm" : "");
  a.title = (son.t || "") + " — okumaya devam edin";
  if (hedef) hedef.appendChild(a); else yer.appendChild(a);

})();

(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  // Radyo gibi dinleme: cıngıl, sonra kayıtlar karışık sırayla art arda
  $$(".radyo-canli").forEach((kutu) => {
    let liste = []; try { liste = JSON.parse(kutu.dataset.liste || "[]"); } catch { return; }
    if (!liste.length) return;
    const cin = kutu.dataset.cingil, ses = new Audio(), panel = $(".rc-panel", kutu), ac = $(".rc-ac", kutu);
    ses.preload = "auto";
    let sira = [], kac = 0;
    const karistir = () => { sira = liste.map((_, i) => i); for (let i = sira.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [sira[i], sira[j]] = [sira[j], sira[i]]; } };
    const yaz = (t, p) => { $(".rc-t", kutu).textContent = t; $(".rc-p", kutu).textContent = p || ""; };
    const cal = (src) => { ses.src = src; ses.play().catch((err) => { if (err && err.name === "NotAllowedError") geri(); }); };
    const sonraki = () => {
      if (cin && kac > 0 && kac % 4 === 0) { kac++; yaz("Radyo ACIPAYAM.com", "cıngıl"); cal(cin); return; }
      if (!sira.length) karistir();
      const x = liste[sira.shift()]; kac++;
      yaz(x.t, x.p); cal(x.f);
    };
    ses.addEventListener("ended", sonraki);
    if ("otomatik" in kutu.dataset) setTimeout(() => ac.click(), 50);
    ses.addEventListener("error", () => setTimeout(sonraki, 500));
    const sahne = kutu.closest(".rp-govde") || kutu;
    ses.addEventListener("play", () => { $$("audio").forEach((a) => a.pause()); sahne.classList.add("caliyor"); });
    ses.addEventListener("pause", () => sahne.classList.remove("caliyor"));
    // Diğer sekmelere (sitenin sayfalarına) durum bildir; oradan durdur/devam komutu al.
    const kanal = "BroadcastChannel" in window ? new BroadcastChannel("acipayam-radyo") : null;
    const bildir = () => kanal && kanal.postMessage({ tur: "durum", caliyor: !ses.paused && !!ses.src, t: $(".rc-t", kutu).textContent, p: $(".rc-p", kutu).textContent, an: Date.now() });
    ["play", "pause", "ended"].forEach((ev) => ses.addEventListener(ev, bildir));
    setInterval(bildir, 4000);
    if (kanal) kanal.onmessage = (e) => {
      const m = e.data || {};
      if (m.tur === "dur") $("[data-rc=dur]", kutu)?.click();
      else if (m.tur === "devam") ac.click();
      else if (m.tur === "sor") bildir();
    };
    // Telefonun kilit ekranında ve bildirim alanında radyo kontrolleri
    const medya = (t, p) => { try { if ("mediaSession" in navigator) { navigator.mediaSession.metadata = new MediaMetadata({ title: t, artist: p || "Radyo ACIPAYAM.com", album: "Radyo ACIPAYAM.com · Memleket Kokusu", artwork: [{ src: "/img/uygulama3-512.png", sizes: "512x512", type: "image/png" }] }); } } catch {} };
    ses.addEventListener("play", () => medya($(".rc-t", kutu).textContent, $(".rc-p", kutu).textContent));
    try { if ("mediaSession" in navigator) {
      navigator.mediaSession.setActionHandler("play", () => ac.click());
      navigator.mediaSession.setActionHandler("pause", () => $("[data-rc=dur]", kutu)?.click());
      navigator.mediaSession.setActionHandler("nexttrack", () => sonraki());
    } } catch {}
    const geri = () => { panel.hidden = true; ac.hidden = false; ac.textContent = "► Dinlemeye başla"; };
    document.addEventListener("play", (e) => { if (e.target !== ses && e.target.tagName === "AUDIO") ses.pause(); }, true);
    kutu.addEventListener("click", (e) => {
      const b = e.target.closest("[data-rc]"); if (!b) return;
      if (b.dataset.rc === "ac") {
        ac.hidden = true; panel.hidden = false;
        if (ses.src && ses.paused) { ses.play().catch(() => {}); return; }
        kac = 0; karistir();
        if (cin) { yaz("Radyo ACIPAYAM.com", "cıngıl"); cal(cin); kac = 0; } else sonraki();
      } else if (b.dataset.rc === "dur") { ses.pause(); panel.hidden = true; ac.hidden = false; ac.textContent = "► Kaldığı yerden devam et"; }
      else if (b.dataset.rc === "sonraki") sonraki();
    });
  });
})();

/* radyo ayrı sekmede/pencerede çalarken sitede gezinme: sekme adı, "Radyo çalıyor" çubuğu, siteye dönüş */
(() => {
  const radyoSayfasi = document.body.classList.contains("radyo-popup");
  if (!radyoSayfasi) { try { if (!window.name || window.name === "acipayam-radyo") window.name = "acipayam-site"; } catch {} }
  if (!("BroadcastChannel" in window)) return;
  const kanal = new BroadcastChannel("acipayam-radyo");
  if (radyoSayfasi) {
    // radyo sayfasında: siteye dön düğmesi (radyo bu sekmede çalmaya devam eder)
    // Bu sekme siteyle aynı adı taşıyorsa (radyo aynı sekmede açıldıysa) adını değiştir; yoksa bağlantı radyoyu kapatır.
    try { if (window.name !== "acipayam-radyo") window.name = "acipayam-radyo"; } catch {}
    const don = document.getElementById("rp-don"); if (!don) return;
    // Siteye dön: site radyonun içinde açılır (çerçeve); ses bu sayfada kaldığı için radyo kesilmeden çalar.
    let cerceve = null, cubuk = null;
    const radyoyuGoster = () => { if (cerceve) cerceve.hidden = true; document.body.classList.remove("rp-sitede"); document.documentElement.classList.remove("rp-sitede"); if (cubuk) cubuk.hidden = true; window.scrollTo(0, 0); };
    const siteyiGoster = (adres) => {
      if (!cerceve) {
        cerceve = document.createElement("iframe");
        cerceve.className = "rp-site"; cerceve.title = "ACIPAYAM.com"; cerceve.src = adres || "/";
        document.body.append(cerceve);
        cubuk = document.createElement("div"); cubuk.className = "rp-mini";
        cubuk.innerHTML = '<button type="button" class="rp-mini-ac" aria-label="Radyoya dön"><span class="rp-mini-nok"></span><span class="rp-mini-y"><b>Radyo ACIPAYAM.com</b><span class="rp-mini-t"></span></span></button><button type="button" class="rp-mini-b" data-m="dur" aria-label="Durdur">❚❚</button><button type="button" class="rp-mini-b" data-m="sonraki" aria-label="Sonraki kayıt">►►</button>';
        document.body.append(cubuk);
        const kutu = document.querySelector(".radyo-canli");
        const guncelle = () => {
          const cal = document.querySelector(".rp-govde")?.classList.contains("caliyor");
          cubuk.querySelector(".rp-mini-t").textContent = kutu?.querySelector(".rc-t")?.textContent || "";
          const d = cubuk.querySelector('[data-m="dur"]'); d.textContent = cal ? "❚❚" : "►"; d.setAttribute("aria-label", cal ? "Durdur" : "Çal");
          cubuk.classList.toggle("rp-mini-dur", !cal);
        };
        setInterval(guncelle, 1000); guncelle();
        cubuk.addEventListener("click", (e) => {
          const b = e.target.closest("button"); if (!b) return;
          if (b.classList.contains("rp-mini-ac")) return radyoyuGoster();
          const cal = document.querySelector(".rp-govde")?.classList.contains("caliyor");
          if (b.dataset.m === "dur") (cal ? kutu.querySelector("[data-rc=dur]") : kutu.querySelector("[data-rc=ac]"))?.click();
          else kutu.querySelector("[data-rc=sonraki]")?.click();
          setTimeout(guncelle, 300);
        });
        // çerçevedeki sayfanın başlığını pencere başlığına yansıt
        cerceve.addEventListener("load", () => { try { document.title = cerceve.contentDocument.title + " · Radyo çalıyor"; } catch {} });
      }
      cerceve.hidden = false; cubuk.hidden = false; document.body.classList.add("rp-sitede"); document.documentElement.classList.add("rp-sitede");
    };
    window.radyoGoster = radyoyuGoster;
    don.addEventListener("click", (e) => {
      e.preventDefault();
      let acan = null;
      try { if (window.opener && !window.opener.closed && window.opener.location.origin === location.origin) acan = window.opener; } catch {}
      // Masaüstünde radyo ayrı küçük pencerede: açan pencereyi öne getir. Telefonda site radyonun içinde açılır.
      if (!matchMedia("(pointer: coarse)").matches) {
        // Masaüstü: sitenin açık penceresini adıyla bul ve öne getir (sayfası yenilenmez); yoksa yeni sekmede aç.
        let w = null;
        try { w = window.open("", "acipayam-site"); } catch {}
        if (w) {
          try { if (w.location.href === "about:blank") w.location.href = acan ? acan.location.href : "/"; } catch {}
          w.focus(); return;
        }
        if (acan) { acan.focus(); return; }
      }
      let adres = "/"; try { if (acan) adres = acan.location.pathname + acan.location.search + acan.location.hash; } catch {}
      siteyiGoster(adres);
    });
    return;
  }
  // site radyonun içinde (çerçevede) açıldıysa: radyo düğmeleri radyoya döndürür, alttaki çubuğu radyo sayfası gösterir
  let ustRadyo = null;
  try { if (window.top !== window && window.top.document.body.classList.contains("radyo-popup")) ustRadyo = window.top; } catch {}
  if (ustRadyo) {
    document.documentElement.classList.add("cerceve-ici");
    document.addEventListener("click", (e) => { const a = e.target.closest("[data-radyo-popup]"); if (!a) return; e.preventDefault(); e.stopImmediatePropagation(); ustRadyo.radyoGoster && ustRadyo.radyoGoster(); }, true);
    // dış bağlantılar çerçevede değil yeni sekmede açılsın
    document.addEventListener("click", (e) => { const a = e.target.closest("a[href]"); if (a && a.host && a.host !== location.host && !a.target) a.target = "_blank"; }, true);
    return;
  }
  // site sayfalarında: radyo çalıyorsa altta küçük çubuk
  const bar = document.createElement("div");
  bar.className = "rc-bar"; bar.hidden = true; bar.setAttribute("role", "region"); bar.setAttribute("aria-label", "Radyo");
  bar.innerHTML = '<span class="rc-bar-nok" aria-hidden="true"></span><span class="rc-bar-y"><b>Radyo çalıyor</b><span class="rc-bar-t"></span></span><button type="button" class="rc-bar-b" data-k="dur">Durdur</button><button type="button" class="rc-bar-b rc-bar-git" data-k="git">Radyoya git</button>';
  document.body.append(bar);
  let son = 0, caliyor = false;
  kanal.onmessage = (e) => {
    const m = e.data || {}; if (m.tur !== "durum") return;
    son = Date.now(); caliyor = m.caliyor;
    bar.querySelector(".rc-bar-t").textContent = m.t ? " · " + m.t : "";
    bar.querySelector("b").textContent = m.caliyor ? "Radyo çalıyor" : "Radyo durdu";
    bar.querySelector('[data-k="dur"]').textContent = m.caliyor ? "Durdur" : "Devam";
    bar.classList.toggle("rc-bar-dur", !m.caliyor);
    bar.hidden = false;
  };
  setInterval(() => { if (Date.now() - son > 12000) bar.hidden = true; }, 3000);
  kanal.postMessage({ tur: "sor" });
  bar.addEventListener("click", (e) => {
    const b = e.target.closest("[data-k]"); if (!b) return;
    if (b.dataset.k === "dur") kanal.postMessage({ tur: caliyor ? "dur" : "devam" });
    else { const w = window.open("", "acipayam-radyo"); try { if (!w || w.location.href === "about:blank") { if (w) w.location.href = "/radyo-calar/"; } } catch {} if (w) w.focus(); }
  });
})();

/* radyo: görsele tıklayınca ayrı küçük pencere (popup); engellenirse aynı sekmede açılır */
document.addEventListener("click", (e) => {
  const a = e.target.closest("[data-radyo-popup]"); if (!a) return;
  e.preventDefault();
  const w = Math.min(600, screen.availWidth), h = Math.min(900, screen.availHeight - 40);
  const p = window.open(a.href, "acipayam-radyo", `width=${w},height=${h},left=${Math.max(0, screen.availWidth - w - 40)},top=60,resizable=yes,scrollbars=yes`);
  if (p) p.focus(); else location.href = a.href;
});

/* Dün ve Bugün kaydırıcısı: sürükle, dokun veya ok tuşlarıyla */
(() => {
  const k = document.querySelector(".dunbugun"); if (!k) return;
  const r = k.querySelector(".db-kay");
  const koy = (y) => { y = Math.max(0, Math.min(100, y)); k.style.setProperty("--kes", y + "%"); r.value = Math.round(y); };
  const yer = (e) => { const b = k.getBoundingClientRect(); return (e.clientX - b.left) / b.width * 100; };
  let suruk = false, x0 = 0, y0 = 0, karar = null;
  k.addEventListener("pointerdown", (e) => { suruk = true; karar = e.pointerType === "mouse" ? "yatay" : null; x0 = e.clientX; y0 = e.clientY; if (karar) { koy(yer(e)); k.setPointerCapture(e.pointerId); } });
  k.addEventListener("pointermove", (e) => {
    if (!suruk) return;
    if (!karar) { const dx = Math.abs(e.clientX - x0), dy = Math.abs(e.clientY - y0); if (dx < 6 && dy < 6) return; karar = dx > dy ? "yatay" : "dikey"; if (karar === "yatay") k.setPointerCapture(e.pointerId); }
    if (karar === "yatay") koy(yer(e));
  });
  const bit = (e) => { if (suruk && !karar && e.type === "pointerup") koy(yer(e)); suruk = false; karar = null; };
  k.addEventListener("pointerup", bit); k.addEventListener("pointercancel", bit);
  r.addEventListener("input", () => koy(+r.value));
  k.tabIndex = -1;
})();
