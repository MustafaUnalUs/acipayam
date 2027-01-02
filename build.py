#!/usr/bin/env python3
"""ACIPAYAM.com test sitesi üreticisi.

data/ ve static/ klasörlerinden docs/ altına statik site üretir.
    python3 build.py
"""
import html
import json
import math
import re
import os
import shutil
from pathlib import Path
from uye_archive import read_selection, sections
from album_admin import get_state as album_state, write_panel as write_album_panel, local_photo_id

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "docs"
ORIGIN = "https://acipayam.com"
# SITE_MODE=canli: acipayam.com için (arama motorlarına açık, test notu yok, Mini Sohbet canlı).
CANLI = os.environ.get("SITE_MODE", "test") == "canli"
# Büyük ses dosyaları eski Worker’dan gelir. MEDIA_BASE ile adresi değiştirilebilir.
MEDIA_BASE = os.environ.get("MEDIA_BASE", "https://acipayam.com/")
MEDIA_RE = re.compile(r"https://acipayam\.com/([^\"\s<>]*?(?:\.mp3|/bolumler/))")
ASSET_V = "184"


MARK_LOGO = ('<svg class="mark-badem" viewBox="0 0 24 24" aria-hidden="true"><ellipse cx="12" cy="6.2" rx="4.3" ry="5.4" transform="rotate(0 12 12)" fill="#fff"/><ellipse cx="12" cy="6.2" rx="4.3" ry="5.4" transform="rotate(72 12 12)" fill="#fff"/><ellipse cx="12" cy="6.2" rx="4.3" ry="5.4" transform="rotate(144 12 12)" fill="#fff"/><ellipse cx="12" cy="6.2" rx="4.3" ry="5.4" transform="rotate(216 12 12)" fill="#fff"/><ellipse cx="12" cy="6.2" rx="4.3" ry="5.4" transform="rotate(288 12 12)" fill="#fff"/><circle cx="12" cy="12" r="2.6" fill="#cd5f8c"/><circle cx="15.95" cy="13.44" r=".7" fill="#e7c46e"/><circle cx="13.77" cy="15.81" r=".7" fill="#e7c46e"/><circle cx="10.56" cy="15.95" r=".7" fill="#e7c46e"/><circle cx="8.19" cy="13.77" r=".7" fill="#e7c46e"/><circle cx="8.05" cy="10.56" r=".7" fill="#e7c46e"/><circle cx="10.23" cy="8.19" r=".7" fill="#e7c46e"/><circle cx="13.44" cy="8.05" r=".7" fill="#e7c46e"/><circle cx="15.81" cy="10.23" r=".7" fill="#e7c46e"/></svg>')


def J(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


E = lambda s: html.escape(str(s or ""), quote=True)  # noqa: E731


def plain(s):
    return re.sub(r"<[^>]+>", "", html.unescape(s or ""))


def slugify(s):
    tr = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiuCGIOSUAIU")
    return re.sub(r"[^a-z0-9]+", "-", plain(s).translate(tr).lower()).strip("-")[:60]


def minutes(words):
    return max(1, math.ceil(words / 200))


def tr_title(s):
    """TAMAMI BÜYÜK başlıkları okunur hâle getirir (Türkçe i/ı kuralıyla)."""
    s = plain(s)
    if s in ("OPPSS! REPAIR", "NUH_BACKUP.ZIP"):
        return s
    if s.upper() != s:
        return s
    small = {"VE", "İLE", "DE", "DA", "Mİ", "MI", "MU", "MÜ", "Kİ", "YA"}
    keep = {"GAMEKS", "US", "PTT", "TRT", "ADB", "AI", "ADEBİR", "ACİBİR"}
    words = []
    for i, w in enumerate(s.split(" ")):
        low = w.replace("I", "ı").replace("İ", "i").lower()
        if i and w in small:
            words.append(low)
        elif re.sub(r"[’'].*$", "", w) in keep:
            words.append(w)
        else:
            words.append(low[:1].replace("i", "İ").upper() + low[1:] if low else low)
    return " ".join(words)


# ------------------------------------------------------------------ veriler
HOME = J("home.json")
PAGES = J("book-pages.json")
USLU = J("uslu-dusler.json")
SABIT = J("sabit.json")
COLORS = J("kapak-renkleri.json")

BOOKS = [
    {"slug": "uslu-dusler", "base": "/uslu-dusler/", "title": "US’lu Düşler", "subtitle": "Olmuş Zekâ",
     "author": "Mustafa Ünal", "series": "US’lu Anlatılar · Üçüncü kitap",
     "summary": HOME["books"][0]["summary"], "intro": USLU["intro"],
     "audio": USLU["audio_full"], "audio_len": USLU["listen"]["duration"], "overview": USLU["overview"]},
    {"slug": "bana-koyunu-anlat", "base": "/sabit/", "title": "Bana Köyünü Anlat", "author": "Sabit Kızılhan",
     "editor": "Mustafa Ünal", "series": "Sözlü tarih",
     "summary": HOME["books"][1]["summary"], "intro": SABIT["lead"], "audio": SABIT["audio_full"]},
    {"slug": "karanlik-odada-yedi-ay", "base": "/karanlik-odada-yedi-ay/", "title": "Karanlık Odada Yedi Ay",
     "author": "Mustafa Ünal", "series": "US’lu Anlatılar · İkinci kitap",
     "summary": HOME["books"][2]["summary"], "intro": PAGES["karanlik-odada-yedi-ay"]["intro"],
     "audio": PAGES["karanlik-odada-yedi-ay"]["audio_full"]},
    {"slug": "icimde-kalan-cocuk", "base": "/icimde-kalan-cocuk/", "title": "İçimde Kalan Çocuk",
     "author": "Mustafa Ünal", "series": "US’lu Anlatılar · Birinci kitap",
     "summary": HOME["books"][3]["summary"], "intro": PAGES["icimde-kalan-cocuk"]["intro"],
     "audio": PAGES["icimde-kalan-cocuk"]["audio_full"], "tracks": PAGES["icimde-kalan-cocuk"].get("tracks"),
     "tracks_base": PAGES["icimde-kalan-cocuk"]["chapters_audio_base"]},
    {"slug": "kelekcide-yasamak", "base": "/kelekcide-yasamak/", "title": "Kelekçi’de Yaşamak",
     "author": "Dr. Oktar Öner", "editor": "Mustafa Ünal", "series": "Bir ömrün son durağı · 1938–2010",
     "summary": HOME["books"][4]["summary"], "intro": PAGES["kelekcide-yasamak"]["intro"],
     "audio": PAGES["kelekcide-yasamak"]["audio_full"], "quote": PAGES["kelekcide-yasamak"]["quote"],
     "extra": [s for s in PAGES["kelekcide-yasamak"]["sections"] if s["title"] in ("Baskı Hakkında",)]},
]
for b in BOOKS:
    b["data"] = J(f"kitaplar/{b['slug']}.json")
    b["cover"] = f"/img/kapak/{b['slug']}.webp"
    b["back"] = f"/img/kapak/{b['slug']}-arka.webp"
    b["color"] = COLORS[b["slug"]]
    b["pdf"] = f"/indir/{b['slug']}.pdf"
    b["pdf_size"] = (ROOT / "static" / "indir" / f"{b['slug']}.pdf").stat().st_size
    b["words"] = sum(c["words"] for c in b["data"]["chapters"])

_soon = next(u for u in HOME["upcoming"] if u["title"].startswith("Adı Konmamış"))
_gonul = next(u for u in HOME["upcoming"] if u["title"].startswith("Gönül"))
SOON = {
    "slug": "adi-konmamis-islere-don-bicen-adam", "base": "/adi-konmamis-islere-don-bicen-adam/",
    "title": "Adı Konmamış İşlere Don Biçen Adam", "author": "Mustafa Ünal",
    "series": "US’lu Anlatılar · Dördüncü kitap · Henüz yayında değil", "status": _soon["status"],
    "summary": _soon["tagline"], "intro": " ".join(_soon["paragraphs"]),
    "cover": "/img/kapak/adi-konmamis-islere-don-bicen-adam.webp",
    "back": "/img/kapak/adi-konmamis-islere-don-bicen-adam-arka.webp",
    "color": COLORS["adi-konmamis-islere-don-bicen-adam"], "soon": True,
    "kicker": "US’lu Anlatılar · Dördüncü kitap · GAMEKS 1999–2026",
}
SOONS = [SOON]
for _b in [
    {"slug": "uslu-dimag", "title": "US’lu Dimağ", "author": "Mustafa Ünal",
     "series": "US’lu Anlatılar · Altıncı kitap · Henüz yayında değil", "kicker": "US’lu Anlatılar · Altıncı kitap · Final",
     "summary": "Doksan öğretide ölçüsü oturmuş bir zihin.", "status": "2027’de yayımlanması planlanıyor",
     "intro": "Bu kitap öğretmek ya da ikna etmek için yazılmadı. Bir insanın hayatın içinde düşe kalka, zamanla oluşmuş us izlerinin kaydı; davranıştan zamana, güvenden vedaya doksan kısa öğreti."},
    {"slug": "gonul-dostu", "title": "Gönül Dostu", "author": "Mustafa Ünal",
     "series": "US’lu Anlatılar · Beşinci kitap · Henüz yayında değil", "kicker": "US’lu Anlatılar · Beşinci kitap · Sabit Kızılhan ile Yol Yürümek",
     "summary": "2005–2026 arasındaki yol arkadaşlığından; dostluğun, memleketin ve hak mücadelesinin canlı tanıklığı.",
     "status": "2027’de yayımlanması planlanıyor", "intro": _gonul["paragraphs"][0]},
]:
    _b.update({"base": f"/{_b['slug']}/", "cover": f"/img/kapak/{_b['slug']}.webp",
               "back": f"/img/kapak/{_b['slug']}-arka.webp", "color": COLORS[_b["slug"]], "soon": True})
    SOONS.append(_b)

SERI = {"icimde-kalan-cocuk": (1, "Kitap I"), "karanlik-odada-yedi-ay": (2, "Kitap II"),
        "uslu-dusler": (3, "Kitap III · Bonus"), "adi-konmamis-islere-don-bicen-adam": (4, "Kitap IV · Hazırlanıyor"),
        "gonul-dostu": (5, "Kitap V · Hazırlanıyor"), "uslu-dimag": (6, "Kitap VI · Final · Hazırlanıyor")}
for b in BOOKS + SOONS:
    if b["slug"] in SERI:
        b["seri"], b["seri_ad"] = SERI[b["slug"]]
SERI_BOOKS = sorted((b for b in BOOKS + SOONS if b.get("seri")), key=lambda b: b["seri"])
OTHER_BOOKS = [b for b in BOOKS + SOONS if not b.get("seri")]

INTERVIEWS = {int(i["no"]): i for i in SABIT["interviews"]}
bana = next(b for b in BOOKS if b["slug"] == "bana-koyunu-anlat")
for c in bana["data"]["chapters"]:
    m = re.match(r"(\d+)\.\s", c["title"])
    if m and int(m.group(1)) in INTERVIEWS:
        c["interview"] = INTERVIEWS[int(m.group(1))]


def chapter_url(book, i, c):
    if c.get("interview"):
        return f"{book['base']}{c['interview']['slug']}/"
    return f"{book['base']}bolum/{i + 1:02d}/"


def first_url(book):
    return chapter_url(book, 0, book["data"]["chapters"][0])


def mb(n):
    return f"{n / 1_048_576:.0f} MB" if n > 1_048_576 else f"{n / 1024:.0f} KB"


# ------------------------------------------------------------------ iskelet
NAV = [
    ("/#kitaplar", "Kitaplarımız"),
    ("/radyo-arsivi/", "Radyo"),
    ("/sabit/", "Köyler"),
    ("/acipayam-dunu-bugunu/", "Söyleşiler"),
    ("/sehit-bilgi-kapisi/", "Şehitler"),
    ("/fotograflar/", "Fotoğraflar"),
    ("/videolar/", "Videolar"),
    ("/#hikaye", "Hikâyemiz"),
]

MARK = ('<svg class="mark-sign" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2 21 12 12 22 3 12Z" fill="none" '
        'stroke="currentColor" stroke-width="1.2"/><path d="M12 8 16 12 12 16 8 12Z" fill="currentColor"/></svg>')


NOINDEX = '<meta name="robots" content="noindex">\n'
TEST_NOTE = ('<p class="foot-note">Bu adres, acipayam.com içeriğiyle hazırlanmış yeni tasarımın test sürümüdür. '
             f'Asıl site: <a href="{ORIGIN}/">acipayam.com</a></p>')


def og_slug(path):
    """Paylaşım kartı: sayfa bir kitaba aitse o kitabın kartı; radyo sayfalarında radyo kartı."""
    if path.startswith(("/radyo-arsivi/", "/radyo-calar/")):
        return "radyo"
    if path.startswith("/denizlinin-insan-hafizasi/"):
        return "denizlinin-insan-hafizasi"
    for b in BOOKS + SOONS:
        if path.startswith(b["base"]):
            return b["slug"]
    return ""



WA_USER = "mustafaunal_tr"
WA_IC = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 0 0-7.8 13.5L3 21l4.6-1.2A9 9 0 1 0 12 3z"/><path d="M9 8.5c0 3.5 3 6.5 6.5 6.5l1-1.6-2-1-1 1c-1.2-.5-2.4-1.7-2.9-2.9l1-1-1-2z"/></svg>'


WA_URL = f"https://wa.me/{WA_USER}"


def wa_btn(label="WhatsApp’tan yazın", konu="", cls="btn btn-wa"):
    return f'<a class="{cls}" href="{WA_URL}" target="_blank" rel="noopener">{WA_IC}<span>{E(label)}</span></a>'




DIJITAL_KITAP_2027 = '<style>\n.dijital-kitap-2027{box-sizing:border-box;max-width:1220px;width:calc(100% - 2rem);margin:clamp(.75rem,2vw,1.6rem) auto;display:grid;grid-template-columns:minmax(0,.85fr) minmax(0,1.4fr);gap:clamp(1rem,3vw,2.6rem);align-items:center;padding:clamp(1rem,2.5vw,2rem);background:#14252f;color:#f4ecd9;border:1px solid #405861;border-radius:14px;overflow:hidden;font-family:inherit}\n.dijital-kitap-2027 *{box-sizing:border-box}\n.dijital-kitap-2027 .dk-kicker{font-size:.72rem;letter-spacing:.13em;color:#e0c58c;margin:0 0 .7rem;font-weight:700}\n.dijital-kitap-2027 h2{font-size:clamp(1.6rem,3.4vw,2.65rem);line-height:1.05;letter-spacing:-.025em;color:#f4ecd9;margin:0 0 .6rem}\n.dijital-kitap-2027 p{margin:.58rem 0;color:#e5dfce;line-height:1.45}\n.dijital-kitap-2027 .dk-links{display:flex;gap:.5rem;flex-wrap:wrap;margin-top:.85rem}\n.dijital-kitap-2027 .dk-link{display:inline-block;border:1px solid #b89c66;color:#f4ecd9;border-radius:5px;padding:.55rem .75rem;text-decoration:none;font-size:.9rem}\n.dijital-kitap-2027 .dk-link:hover,.dijital-kitap-2027 .dk-link:focus-visible{background:#30444c}\n.dijital-kitap-2027 figure{margin:0;min-width:0}\n.dijital-kitap-2027 video{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;background:#081419;border-radius:8px;max-width:100%}\n.dijital-kitap-2027 figcaption{font-size:.73rem;margin:.5rem 0 0;color:#c2c8bd}\n@media(max-width:700px){.dijital-kitap-2027{grid-template-columns:1fr;width:calc(100% - 1.1rem);gap:.9rem;padding:1rem}}\n</style>\n<section class="dijital-kitap-2027" aria-labelledby="dijital-kitap-baslik" id="neden-dijital-kitap">\n<div><p class="dk-kicker">MUSTAFA ÜNAL · KİTAPLIK</p>\n<h2 id="dijital-kitap-baslik">Neden dijital kitap?</h2>\n<p>Bilgi değişir, hafıza büyür; kitaplar da gelişir.</p>\n<p>Çevrimiçi okuyun, sesli sürümleri dinleyin. PDF ve baskı dosyalarıyla kitaplar dilediğimiz zaman kâğıda dönüşebilir.</p>\n<div class="dk-links"><a class="dk-link" href="/#kitaplar">Kitaplığa git →</a></div></div>\n<figure><video controls playsinline preload="none" width="1280" height="720" poster="/filmler/neden-dijital-kitap-20270102.webp" aria-label="Neden dijital kitap? 60 saniyelik sesli tanıtım"><source src="/filmler/neden-dijital-kitap-20270102-60s.mp4" type="video/mp4">Tarayıcınız videoyu oynatamıyor. <a href="/filmler/neden-dijital-kitap-20270102-60s.mp4">Filmi açın.</a></video><figcaption>60 saniyelik sesli tanıtım · 2 Ocak 2027</figcaption></figure>\n</section>'
HAFIZA_YILBASI_2027 = '<style>\n.hafiza-yilbasi-2027{box-sizing:border-box;max-width:1220px;width:calc(100% - 2rem);margin:clamp(.75rem,2vw,1.6rem) auto;display:grid;grid-template-columns:minmax(0,.85fr) minmax(0,1.4fr);gap:clamp(1rem,3vw,2.6rem);align-items:center;padding:clamp(1rem,2.5vw,2rem);background:#101e24;color:#e9e1ce;border:1px solid #3c5051;border-radius:14px;overflow:hidden;font-family:inherit}\n.hafiza-yilbasi-2027 *{box-sizing:border-box}\n.hafiza-yilbasi-2027 .hy-kicker{font-size:.72rem;letter-spacing:.13em;color:#a4d6c3;margin:0 0 .7rem;font-weight:700}\n.hafiza-yilbasi-2027 h2{font-size:clamp(1.6rem,3.4vw,2.65rem);line-height:1.05;letter-spacing:-.025em;color:#eee6d5;margin:0 0 .6rem}\n.hafiza-yilbasi-2027 p{margin:.58rem 0;color:#e5ddc8;line-height:1.45}\n.hafiza-yilbasi-2027 .hy-date{color:#b8e5d2;font-size:clamp(1.03rem,2vw,1.3rem);font-weight:700}\n.hafiza-yilbasi-2027 .hy-link{display:inline-block;border:1px solid #839b90;color:#e9e1ce;border-radius:5px;padding:.55rem .75rem;margin-top:.65rem;text-decoration:none;font-size:.9rem}\n.hafiza-yilbasi-2027 .hy-link:hover,.hafiza-yilbasi-2027 .hy-link:focus-visible{background:#28433e}\n.hafiza-yilbasi-2027 figure{margin:0;min-width:0}\n.hafiza-yilbasi-2027 video{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;background:#081419;border-radius:8px;max-width:100%}\n.hafiza-yilbasi-2027 figcaption{font-size:.73rem;margin:.5rem 0 0;color:#aebdb7}\n@media(max-width:700px){.hafiza-yilbasi-2027{grid-template-columns:1fr;width:calc(100% - 1.1rem);gap:.9rem;padding:1rem}.hafiza-yilbasi-2027 .hy-date{margin:.4rem 0}.hafiza-yilbasi-2027 figure{order:2}}\n</style>\n<section class="hafiza-yilbasi-2027" aria-labelledby="hafiza-yilbasi-baslik" id="hafiza-yilbasi">\n<div><p class="hy-kicker">2027 · YENİ YIL / YENİ KİTAP</p>\n<h2 id="hafiza-yilbasi-baslik">Denizli’nin İnsan Hafızası</h2>\n<p>Yapay zekâ çağında son organik Denizlililer.</p>\n<p class="hy-date">Yayında · <time datetime="2027-01-01">1 Ocak 2027</time> · 393 kişi, 316 sayfa</p>\n<p>Mustafa Ünal · Canlı dijital kitap</p>\n<a class="hy-link" href="/denizlinin-insan-hafizasi/">Kitabı oku →</a></div>\n<figure><video controls playsinline preload="none" width="1920" height="1080" poster="/filmler/insan-hafizasi-yayinda-20270101-60s.webp" aria-label="Denizli’nin İnsan Hafızası yayında: 2027’ye özel 60 saniyelik sesli duyuru"><source src="/filmler/insan-hafizasi-yayinda-20270101-60s.mp4" type="video/mp4">Tarayıcınız videoyu oynatamıyor. <a href="/filmler/insan-hafizasi-yayinda-20270101-60s.mp4">Filmi açın.</a></video><figcaption>2027’ye özel yayın duyurusu · 60 saniye · 1 Ocak 2027</figcaption></figure>\n</section>'

def layout(path, title, body, desc="", cls="", style=""):
    full = title if "ACIPAYAM" in title else f"{title} · ACIPAYAM.com"
    new_book_og = path.startswith("/denizlinin-insan-hafizasi/")
    og_image = "https://eskidenizli.com/img/denizlinin-insan-hafizasi-on-20270102-393.webp" if new_book_og else f"{ORIGIN}/img/paylas/{og_slug(path) or 'acipayam'}-v4.jpg"
    nav = "".join(
        f'<a href="{h}"{" aria-current=\"page\"" if path.startswith(h) and not h.startswith("/#") else ""}>{t}</a>'
        for h, t in NAV)
    return f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(full)}</title>
<meta name="description" content="{E(desc or 'Eskiyi arşivliyoruz, yeniyi eskitiyoruz. Acıpayam’ın ortak hafızası: kitaplar, köyler, sözlü tarih, radyo. Hepsi ücretsiz.')}">
{"" if CANLI else NOINDEX}<link rel="canonical" href="{ORIGIN}{path}">
<meta property="og:title" content="{E(full)}">
<meta property="og:locale" content="tr_TR">
<meta property="og:type" content="{'book' if og_slug(path) else 'website'}">
<meta property="og:site_name" content="ACIPAYAM.com">
<meta property="og:url" content="{ORIGIN}{path}">
<meta property="og:description" content="{E(desc or 'Eskiyi arşivliyoruz, yeniyi eskitiyoruz. Acıpayam’ın ortak hafızası: kitaplar, köyler, sözlü tarih, radyo. Hepsi ücretsiz.')}">
<meta property="og:image" content="{og_image}">
{"" if new_book_og else '<meta property="og:image:width" content="1200">'}
{"" if new_book_og else '<meta property="og:image:height" content="630">'}
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0f1924">
<script>(function(){{var t;try{{t=localStorage.getItem("tema")}}catch(e){{}}if(t!=="light"&&t!=="dark")t=(window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches)?"dark":"light";document.documentElement.setAttribute("data-theme",t)}})()</script>
<link rel="icon" href="/img/favicon.svg?v=3" type="image/svg+xml">
<link rel="manifest" href="/site.webmanifest">
<link rel="apple-touch-icon" href="/img/uygulama3-180.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Overpass:wght@400..800&family=Newsreader:ital,opsz,wght@0,6..72,400..600;1,6..72,400..500&display=swap">
<link rel="stylesheet" href="/assets/site.css?v={ASSET_V}">
</head>
<body class="{cls}"{f' style="{style}"' if style else ''}>
<a class="skip" href="#icerik">İçeriğe geç</a>
<header class="bar">
  <div class="bar-in">
    <a class="mark" href="/">{MARK_LOGO}<span>ACIPAYAM<em>.com</em></span></a>
    <a class="radyo-ikon" href="/radyo-calar/" target="acipayam-radyo" data-radyo-popup aria-label="Radyo ACIPAYAM.com ve Mini Sohbet (ayrı pencerede açılır)" title="Radyoyu aç"><svg viewBox="0 0 60 42" aria-hidden="true"><defs><pattern id="ri-ag" width="2.4" height="2.4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0H2.4M0 0V2.4" stroke="#9a6a2e" stroke-width=".55"/></pattern></defs><rect class="ri-kasa" x="1.5" y="2" width="57" height="35" rx="7"/><rect class="ri-ic" x="5" y="5" width="50" height="29" rx="4"/><rect class="ri-izgara" x="9" y="7.5" width="42" height="14" rx="3"/><rect x="9" y="7.5" width="42" height="14" rx="3" fill="url(#ri-ag)"/><rect class="ri-cizgi" x="21" y="22.6" width="18" height="1.4" rx=".7"/><rect class="ri-alt" x="5" y="25" width="50" height="9" rx="2"/><rect class="ri-kadran" x="22" y="26.3" width="16" height="4" rx="1"/><path class="ri-ibre" d="M27 26.6V30"/><circle class="ri-dugme" cx="13" cy="29.5" r="3.4"/><circle class="ri-dugme-ic" cx="13" cy="29.5" r="1.3"/><circle class="ri-dugme" cx="47" cy="29.5" r="3.4"/><circle class="ri-dugme-ic" cx="47" cy="29.5" r="1.3"/><path class="ri-tus" d="M24.5 32.4h1.6M27.5 32.4h1.6M30.9 32.4h1.6M34 32.4h1.6"/><path class="ri-ayak" d="M10 37v3M50 37v3"/></svg></a>
    <a class="tema ara-btn" href="/ara/" aria-label="Sitede ara" title="Sitede ara"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/></svg></a>
    <button type="button" class="tema" id="tema" aria-label="Koyu ya da açık görünüme geç" title="Koyu / açık görünüm">
      <svg class="gunes" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>
      <svg class="ay" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.5"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>
    </button>
    <details class="menu">
      <summary><span>Menü</span></summary>
      <nav aria-label="Ana menü">{nav}</nav>
    </details>
  </div>
</header>
<main id="icerik">
{DIJITAL_KITAP_2027 if path == "/" else ""}
{HAFIZA_YILBASI_2027 if path == "/" else ""}
{body}
{share_bar(path, full)}
</main>
{footer()}
<dialog class="koy-dlg" id="foto-dlg" aria-labelledby="foto-dlg-b"><form method="dialog"><button class="koy-kapat" aria-label="Kapat">✕</button></form>
  <p class="koy-k">Eski Acıpayam</p><h2 id="foto-dlg-b">Fotoğraf No. <span data-foto-no></span></h2>
  <p>Bu fotoğraftaki kişileri, yeri ya da yılı biliyor musunuz? Bildiklerinizi yazın; fotoğrafın altına sizin adınızla ekleyelim.</p>
  <p class="koy-not">WhatsApp’tan yazarken mesajın başına “Fotoğraf No. <span data-foto-no></span>” yazmanız yeterli.</p>
  <a class="btn btn-wa koy-wa" href="{WA_URL}" target="_blank" rel="noopener">{WA_IC}<span>WhatsApp’tan yazın</span></a>
</dialog>
<dialog class="koy-dlg" id="koy-dlg" aria-labelledby="koy-dlg-b"><form method="dialog"><button class="koy-kapat" aria-label="Kapat">✕</button></form>
  <p class="koy-k">Bana Köyünü Anlat</p><h2 id="koy-dlg-b"><span data-koy-ad></span></h2>
  <p>Bu köyde henüz görüşme yok. Köyünüzü siz anlatın: bir hatıra, eski bir fotoğraf, bir türkü, büyüklerinizden dinledikleriniz…</p>
  <p class="koy-not">WhatsApp’tan yazarken mesajın başına köyün adını yazmanız yeterli.</p>
  <a class="btn btn-wa koy-wa" href="{WA_URL}" target="_blank" rel="noopener">{WA_IC}<span>WhatsApp’tan anlatın</span></a>
</dialog>
<a class="wa-yuzen" href="{WA_URL}" target="_blank" rel="noopener" aria-label="WhatsApp’tan bize yazın">{WA_IC}<span>Bize yazın</span></a>
<script src="/assets/site.js?v={ASSET_V}" defer></script>
</body>
</html>
"""


SHARE_IC = {
    "wa": '<path d="M12 3a9 9 0 0 0-7.8 13.5L3 21l4.6-1.2A9 9 0 1 0 12 3z"/><path d="M9 8.5c0 3.5 3 6.5 6.5 6.5l1-1.6-2-1-1 1c-1.2-.5-2.4-1.7-2.9-2.9l1-1-1-2z"/>',
    "fb": '<path d="M14 8h3V4h-3a4 4 0 0 0-4 4v3H7v4h3v6h4v-6h3l1-4h-4V8z"/>',
    "x": '<path class="xl" d="M18.9 1.15h3.68l-8.04 9.19L24 22.85h-7.41l-5.8-7.58-6.64 7.58H.47l8.6-9.83L0 1.15h7.59l5.24 6.93zM17.6 20.64h2.04L6.49 3.24H4.3z"/>',
}


def share_mini():
    def a(cls, href, label):
        return (f'<a class="sh sh-{cls}" data-share="{cls}" href="{href}" target="_blank" rel="noopener" aria-label="{label} ile paylaş">'
                f'<svg viewBox="0 0 24 24" aria-hidden="true">{SHARE_IC[cls]}</svg><span>{label}</span></a>')
    return ('<div class="share-mini"><span>Paylaş:</span>'
            + a("wa", "https://wa.me/", "WhatsApp") + a("fb", "https://www.facebook.com/", "Facebook")
            + a("x", "https://x.com/", "X") + "</div>")


def share_bar(path, title):
    from urllib.parse import quote
    url = ORIGIN + path
    t = quote(title)
    u = quote(url, safe="")
    ic = {
        "wa": '<path d="M12 3a9 9 0 0 0-7.8 13.5L3 21l4.6-1.2A9 9 0 1 0 12 3z"/><path d="M9 8.5c0 3.5 3 6.5 6.5 6.5l1-1.6-2-1-1 1c-1.2-.5-2.4-1.7-2.9-2.9l1-1-1-2z"/>',
        "fb": '<path d="M14 8h3V4h-3a4 4 0 0 0-4 4v3H7v4h3v6h4v-6h3l1-4h-4V8z"/>',
        "x": '<path class="xl" d="M18.9 1.15h3.68l-8.04 9.19L24 22.85h-7.41l-5.8-7.58-6.64 7.58H.47l8.6-9.83L0 1.15h7.59l5.24 6.93zM17.6 20.64h2.04L6.49 3.24H4.3z"/>',
    }
    def a(cls, href, icon, label):
        return (f'<a class="sh sh-{cls}" data-share="{cls}" href="{href}" target="_blank" rel="noopener" aria-label="{label} ile paylaş" title="{label}">'
                f'<svg viewBox="0 0 24 24" aria-hidden="true">{ic[icon]}</svg><span>{label}</span></a>')
    return (f'<aside class="share" aria-label="Paylaş"><div class="share-in"><p>{"ACIPAYAM.com’u paylaşın" if path == "/" else "Bu bölümü paylaşın"}</p><div class="share-row">'
            + a("wa", f"https://wa.me/?text={t}%20{u}", "wa", "WhatsApp")
            + a("fb", f"https://www.facebook.com/sharer/sharer.php?u={u}", "fb", "Facebook")
            + a("x", f"https://x.com/intent/post?text={t}&url={u}", "x", "X")
            + "</div></div></aside>")


def footer():
    books = "".join(f'<li><a href="{b["base"]}">{E(b["title"])}</a></li>' for b in BOOKS)
    contacts = "".join(
        (f'<li><a class="foot-wa" href="{E(c["href"])}" target="_blank" rel="noopener">{WA_IC}<span><b>WhatsApp’tan yazın</b>{E(c["value"])}</span></a></li>'
         if c["label"] == "WhatsApp" else f'<li><a href="{E(c["href"])}">{E(c["value"])}</a></li>')
        for c in HOME["contacts"])
    sisters = "".join(
        f'<div><h4>{E(g["group"])}</h4><ul>' +
        "".join(f'<li><a href="{E(l["href"])}" rel="noopener">{E(l["label"])}</a></li>' for l in g["links"]) +
        "</ul></div>" for g in HOME["sisters"])
    return f"""<footer class="foot">
  <div class="foot-in">
    <div class="foot-brand">
      <a class="mark" href="/">{MARK_LOGO}<span>ACIPAYAM<em>.com</em></span></a>
      <p class="foot-motto">Ortak paydamız memleketimiz.</p>
      <p>2004’ten beri Acıpayam’ın kitapları, sözlü tarihi ve sesleri. Ticari amacı olmayan bağımsız bir kültür hizmeti.</p>
    </div>
    <div><h3>Kitaplar</h3><ul>{books}</ul></div>
    <div><h3>Arşivler</h3><ul>
      <li><a href="/sabit/">Köy haritası</a></li><li><a href="/sabit/kizilhan/">Görüşme dizini</a></li>
      <li><a href="/sabit/sozluk/">Yerel ağız sözlüğü</a></li><li><a href="/acipayam-dunu-bugunu/">Acıpayam Dünü Bugünü</a></li>
      <li><a href="/sehit-bilgi-kapisi/">Şehit Bilgi Kapısı</a></li><li><a href="/radyo-arsivi/">Radyo arşivi</a></li><li><a href="/videolar/">Videolar</a></li><li><a href="/kunye/">Künye ve kaynaklar</a></li><li><a href="https://eskidenizli.com/" rel="noopener">Eski Denizli fotoğraf arşivi</a></li></ul></div>
    <div id="iletisim" style="scroll-margin-top:6rem"><h3>İletişim</h3><ul>{contacts}</ul></div>
  </div>
  <details class="foot-sisters"><summary>Kardeş bağlantılar</summary><div class="sisters">{sisters}</div></details>
  {"" if CANLI else TEST_NOTE}
</footer>"""


def yt(vid, title="Video"):
    return (f'<div class="yt" data-id="{E(vid)}"><button type="button" aria-label="{E(title)} videosunu oynat">'
            f'<img src="https://i.ytimg.com/vi/{E(vid)}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360">'
            f'<span class="yt-play" aria-hidden="true"></span><span class="yt-title">{E(title)}</span></button></div>')


def fix_yt(htm):
    return re.sub(r'<div class="yt" data-id="([\w-]+)" data-title="([^"]*)"></div>',
                  lambda m: yt(m.group(1), html.unescape(m.group(2))), htm)


def audio(src, label):
    return (f'<figure class="audio"><figcaption>{E(label)}</figcaption>'
            f'<audio controls preload="none" src="{E(src)}"></audio>'
            f'<a class="quiet" href="{E(src)}">MP3 dosyasını aç</a></figure>')


def cover(book, cls="", lazy=True):
    url = book["cover"] if "?" in book["cover"] else book["cover"] + "?v=6"
    return (f'<img class="cover-img {cls}" src="{url}" alt="{E(book["title"])} kapağı" width="400" height="620"'
            f'{" loading=" + chr(34) + "lazy" + chr(34) if lazy else ""}>')


def build_pdf(book):
    """Kitabın PDF'ini site içinde sayfa sayfa gösterir."""
    body = (f'<div class="po" id="pdfoku" data-pdf="{book["pdf"]}">'
            f'<div class="po-bar"><a href="{book["base"]}">← Kitap</a><span class="po-title">{E(book["title"])}</span>'
            f'<span class="po-info">Yükleniyor…</span>'
            f'<button type="button" data-zoom="-0.2" aria-label="Küçült">A−</button><button type="button" data-zoom="0.2" aria-label="Büyüt">A+</button>'
            f'<button type="button" data-start>Başa dön</button><a href="{book["pdf"]}" download>İndir</a></div>'
            f'<div class="po-pages"></div></div>'
            f'<script src="/assets/pdfjs/pdf.min.js"></script><script src="/assets/pdfoku.js?v={ASSET_V}"></script>')
    write(book["base"] + "pdf/", layout(book["base"] + "pdf/", f"{book['title']} · PDF", body,
                                       desc=f"{book['title']} — PDF olarak oku", cls="page-pdf"))


BA_READ = '<path d="M3 5.5c3-1.2 6-1.2 9 .8 3-2 6-2 9-.8V19c-3-1.2-6-1.2-9 .8-3-2-6-2-9-.8z"/><path d="M12 6.3v13.5"/>'
BA_PDF = '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>'
BA_DL = '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>'
BA_AU = '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/>'


def book_actions(book, light=True):
    ic = lambda d: f'<svg viewBox="0 0 24 24" aria-hidden="true">{d}</svg>'
    a = [f'<a class="ba ba-main" href="{first_url(book)}">{ic(BA_READ)}<span>Okumaya başla</span></a>',
         f'<a class="ba" href="{book["base"]}pdf/">{ic(BA_PDF)}<span>PDF oku</span></a>',
         f'<a class="ba" href="{book["pdf"]}" download>{ic(BA_DL)}<span>İndir <small>{mb(book["pdf_size"])}</small></span></a>']
    if book.get("audio"):
        a.append(f'<a class="ba" href="{book["base"]}#dinle">{ic(BA_AU)}<span>Dinle</span></a>')
    return f'<div class="bk-actions ba-n{len(a) - 1}">' + "".join(a) + "</div>" + share_mini()


_IDS = {}


def _sub_ids(subs):
    seen = {}
    out = []
    for b in subs:
        k = slugify(plain(b["h"])); seen[k] = seen.get(k, 0) + 1
        out.append(k if seen[k] == 1 else f"{k}-{seen[k]}")
    return out


def uniq_id(base):
    """Aynı sayfada aynı başlık birden çok kez geçerse -2, -3 eki."""
    n = _IDS.get(base, 0) + 1
    _IDS[base] = n
    return base if n == 1 else f"{base}-{n}"


def render_blocks(blocks, book_slug=""):
    _IDS.clear()
    out = []
    first_p = True
    for b in blocks:
        k, h = b["k"], b.get("h", "")
        t = plain(h).strip()
        if k == "img":
            cap = b.get("cap", "")
            out.append(f'<figure class="photo"><img src="{b["src"]}" alt="{E(plain(cap) or "Kitaptan fotoğraf")}" '
                       f'width="{b["w"]}" height="{b["ht"]}" loading="lazy">'
                       + (f"<figcaption>{cap}</figcaption>" if cap else "") + "</figure>")
        elif k == "orn":
            out.append('<div class="orn" aria-hidden="true">' + MARK + "</div>")
        elif k == "h3":
            out.append(f'<h2 class="sub" id="{uniq_id(slugify(t))}">{h}</h2>')
        elif k == "verse":
            out.append(f'<p class="verse">{h}</p>')
        elif k == "small":
            out.append(f'<p class="note">{h}</p>')
        else:
            c = []
            if k == "alt":
                c.append("alt")
            if t.startswith("✧"):
                c = ["bro"]
                h = re.sub(r"^\s*✧\s*", "", h)
            elif t.startswith("—") and book_slug == "uslu-dusler":
                c.append("human")
            if first_p and k == "p" and not c and len(t) > 120:
                c.append("lead-p")
                first_p = False
            out.append(f'<p{" class=" + chr(34) + " ".join(c) + chr(34) if c else ""}>{h}</p>')
    return "\n".join(out)


written = []


def write(path, content):
    p = OUT / path.lstrip("/")
    if path.endswith("/"):
        p = p / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    content = MEDIA_RE.sub(lambda m: MEDIA_BASE + m.group(1), content)
    p.write_text(content, encoding="utf-8")
    written.append(path)


# ------------------------------------------------------------------ kitap sayfaları
def toc(book):
    rows, part = [], object()
    for i, c in enumerate(book["data"]["chapters"]):
        if c["part"] != part:
            part = c["part"]
            if rows:
                rows.append("</ol>")
            rows.append((f'<h3 class="toc-part">{E(tr_title(part))}</h3>' if part else "") + '<ol class="toc">')
        rows.append(f'<li><a href="{chapter_url(book, i, c)}"><span class="toc-n">{i + 1:02d}</span>'
                    f'<span class="toc-t">{E(tr_title(c["title"]))}</span></a></li>')
    rows.append("</ol>")
    return "\n".join(rows)


def cover_pair(book):
    """Ön ve arka kapak yan yana; dokununca büyük hâli açılır."""
    items = []
    for side, src, label in (("", book["cover"], "Ön kapak"), ("-arka", book["back"], "Arka kapak")):
        full = f"/img/kapak/{book['slug']}{side}-buyuk.webp?v=6"
        items.append(
            f'<button type="button" class="zoom" data-full="{full}" data-label="{E(book["title"])} · {label}" '
            f'aria-label="{E(book["title"])}, {label.lower()}: büyüt">'
            f'<img src="{src}?v=6" alt="{E(book["title"])} {label.lower()}" width="400" height="620"><span>{label}</span></button>')
    return (f'<figure class="covers" data-zoom-group>{"".join(items)}'
            f'<figcaption>Büyütmek ve okumak için kapağa dokunun</figcaption></figure>')


def book_hero(book, extra_meta=""):
    sub = f'<p class="hero-sub">{E(book["subtitle"])}</p>' if book.get("subtitle") else ""
    by = E(book["author"]) + (f' <span>· Editör: {E(book["editor"])}</span>' if book.get("editor") else "")
    hours = book["words"] / 200 / 60
    return f"""<header class="book-hero">
  <div class="book-hero-in">
    {cover_pair(book)}
    <div class="book-hero-copy">
      <p class="kicker">{E(book['series'])}</p>
      <h1>{E(book['title'])}</h1>
      {sub}
      <p class="hero-by">{by}</p>
      <p class="hero-intro">{E(book['intro'])}</p>
      {book_actions(book)}
    </div>
  </div>
</header>"""


def listen_section(book):
    if not book.get("audio"):
        return ""
    tracks = ""
    if book.get("tracks"):
        items = "".join(
            f'<li><button type="button" data-track="{E(book["tracks_base"] + t["file"])}">'
            f'<span class="toc-n">{t["track"]:02d}</span><span class="toc-t">{E(tr_title(t["title"]))}</span>'
            f'<span class="toc-m">{int(t["planned_duration_seconds"]) // 60}:{int(t["planned_duration_seconds"]) % 60:02d}</span></button></li>'
            for t in book["tracks"])
        tracks = f'<h3 class="toc-part">Bölüm bölüm dinle</h3><ol class="toc tracks">{items}</ol>'
    label = "Kitabın tamamı" + (" · " + book["audio_len"] if book.get("audio_len") else "")
    return (f'<section class="panel" id="dinle"><h2>Sesli kitap</h2>'
            f'<p class="muted">{"Bu ses kaydı önceki sürüme aittir (48:01). PDF ve çevrimiçi okuma metni 25 Aralık 2026 tarihinde güncellendi. Yeni ses kaydı hazırlanacak." if book["slug"] == "uslu-dusler" else "Ses kaydı kitabın ilk yayımlanan sürümünden hazırlandı; metinde sonradan yapılan düzeltmeler kayda yansımamış olabilir."}</p>'
            f'{audio(book["audio"], label)}{tracks}</section>')


def series_strip(book):
    if not book.get("seri"):
        return ""
    items = "".join(
        f'<li><a href="{b["base"]}"{" aria-current=" + chr(34) + "page" + chr(34) if b is book else ""} style="--book:{b["color"]}">'
        f'{cover(b)}<span class="seri-no">{E(b["seri_ad"])}</span><span class="seri-t">{E(b["title"])}</span></a></li>'
        for b in SERI_BOOKS)
    return f"""<section class="seri" aria-label="US’lu Anlatılar serisi">
  <div class="seri-in">
    <div class="seri-head"><p class="kicker">Seri</p><h2>US’lu Anlatılar</h2>
      <p>Mustafa Ünal’ın altı kitaplık serisi: çocukluktan bugüne bir hayatın hatıraları ve süzgeçten geçmiş düşünceleri. Her kitap tek başına da okunabilir.</p></div>
    <ol class="seri-list">{items}</ol>
  </div>
</section>"""


def build_book(book):
    side = []
    if book.get("overview"):
        side.append('<section class="panel"><h2>Kitabın içinden</h2>' + "".join(f"<p>{E(p)}</p>" for p in book["overview"]) + "</section>")
    if book.get("quote"):
        side.append(f'<blockquote class="pull">{E(book["quote"])}</blockquote>')
    for s in book.get("extra", []):
        side.append(f'<section class="panel"><h2>{E(s["title"])}</h2>{fix_yt(s["html"])}</section>')
    side.append(listen_section(book))
    others = "".join(
        f'<li><a href="{o["base"]}" style="--book:{o["color"]}">{cover(o)}<span>{E(o["title"])}</span></a></li>'
        for o in BOOKS if o is not book)
    body = f"""{book_hero(book)}
{series_strip(book)}
<div class="book-body">
  <section class="contents" id="icindekiler"><h2>İçindekiler</h2>{toc(book)}</section>
  <aside class="book-side">{''.join(side)}</aside>
</div>
<section class="more-books"><h2>Koleksiyondaki diğer kitaplar</h2><ul class="mini-shelf">{others}</ul></section>"""
    return layout(book["base"], book["title"], body, desc=book["summary"], cls="page-book", style=f"--book:{book['color']}")



def _tn(s):
    s = s.replace("İ", "i").replace("I", "ı").lower().translate(str.maketrans("ışğüöçâî", "isguocai"))
    return re.sub(r"[^a-z0-9]", "", s)


def chapter_track(book, title):
    """Bölümün kendi ses kaydı (başlık eşleştirmesiyle)."""
    tr = book.get("tracks") or []
    k = _tn(title)
    t = next((t for t in tr if _tn(t["title"]) == k), None) or \
        next((t for t in tr if _tn(t["title"])[:12] == k[:12]), None)
    return (book["tracks_base"] + t["file"], int(t["planned_duration_seconds"])) if t else None


def _segments():
    p = ROOT / "data/bolum-sesleri.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


SEGMENTS = _segments()


def listen_box(book, title):
    t = chapter_track(book, title)
    extra = ""
    if not t:
        seg = SEGMENTS.get(book["slug"], {}).get(title)
        if not seg or not book.get("audio"):
            return ""
        a, z = seg
        t = (f'{book["audio"]}#t={a},{z}', int(z - a))
        extra = f' data-start="{a}" data-end="{z}"'
    src, sec = t
    return (f'<figure class="dinle-kutu"><figcaption><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 14v-2a8 8 0 0 1 16 0v2"/>'
            f'<rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/></svg>'
            f'<span>{"Önceki sürümün ses kaydı" if book["slug"] == "uslu-dusler" else "Bu bölümü dinleyin"}</span><small>{sec // 60}:{sec % 60:02d} · {"önceki sürüm" if book["slug"] == "uslu-dusler" else "sesli kitap"}</small></figcaption>'
            f'<audio controls preload="none" src="{html.escape(src)}"{extra}></audio></figure>')


def ayni_koy(iv):
    """Aynı köyden yapılmış diğer görüşmelere bağlantı (ör. Acıpayam Merkez'in iki görüşmesi, Eskiköy'deki Kınteş Şükür)."""
    kok = lambda v: re.sub(r"\s*\(.*\)", "", v).strip()
    digerleri = [x for x in SABIT["interviews"] if x["slug"] != iv["slug"] and kok(x["village"]) == kok(iv["village"])]
    mh = next((m for m in mahalleler() if any(x["slug"] == iv["slug"] for x in m["ivs"])), None)
    mlink = (f'<p class="mh-link"><a href="/mahalle/{mh["slug"]}/">{E(mh["ad"])} mahallesinin sayfası →</a></p>') if mh else ""
    if not digerleri:
        return f'<aside class="ayni-koy">{mlink}</aside>' if mlink else ""
    li = "".join(f'<li><a href="/sabit/{x["slug"]}/"><b>{E(x["title"])}</b><span>{E(x["people"])}</span></a></li>' for x in digerleri)
    return f'<aside class="ayni-koy"><h2>Aynı yerden diğer görüşme{"ler" if len(digerleri) > 1 else ""} <small>· {E(kok(iv["village"]))}</small></h2><ul>{li}</ul>{mlink}</aside>'


def uc_yol(video, ses):
    """Görüşme sayfası: özgün video, sesli kitap ve yazılı anlatı için açık adlı düğmeler."""
    d = []
    if video:
        d.append('<a class="uy uy-v" href="#ozgun"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg><span><b>Özgün görüşmeyi izle</b><small>Anlatıcının kendi sesi</small></span></a>')
    if ses:
        d.append('<a class="uy uy-s" href="#sesli"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/></svg><span><b>Sesli kitap bölümünü dinle</b><small>Kitap metninin seslendirmesi</small></span></a>')
    d.append('<a class="uy uy-o" href="#anlati"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h7a2 2 0 0 1 2 2v12a2 2 0 0 0-2-2H4z"/><path d="M20 5h-7a2 2 0 0 0-2 2v12a2 2 0 0 1 2-2h7z"/></svg><span><b>Anlatıyı oku</b><small>Kitaptaki yazılı metin</small></span></a>')
    ses = ses.replace('<figure class="dinle-kutu">', '<figure class="dinle-kutu" id="sesli">').replace('<span>Bu bölümü dinleyin</span>', '<span>Sesli kitap bölümü</span>') if ses else ""
    return f'<nav class="uc-yol" aria-label="Bu görüşmeyi nasıl takip etmek istersiniz?">{"".join(d)}</nav>{ses}'

def build_chapter(book, i):
    ch = book["data"]["chapters"]
    c = ch[i]
    prev_ = (chapter_url(book, i - 1, ch[i - 1]), tr_title(ch[i - 1]["title"])) if i else None
    next_ = (chapter_url(book, i + 1, ch[i + 1]), tr_title(ch[i + 1]["title"])) if i + 1 < len(ch) else None
    title = tr_title(c["title"])
    iv = c.get("interview")
    lead = ""
    if iv:
        title = iv.get("title") or title
        lead = f'<p class="chap-lead">{E(iv["subtitle"])}</p>'
    video = yt(iv["video"], f'{iv["title"]} — {iv["subtitle"]}') if iv and iv.get("video") else ""
    subs = [b for b in c["blocks"] if b["k"] == "h3"]
    inpage = ""
    if len(subs) >= 4:
        inpage = ('<details class="inpage"><summary>Bu bölümde ' + str(len(subs)) + ' başlık var</summary><ol>' +
                  "".join(f'<li><a href="#{x}">{E(plain(b["h"]))}</a></li>' for b, x in zip(subs, _sub_ids(subs))) +
                  "</ol></details>")
    extra = ('<section class="chap-extra">' + "".join(fix_yt(x) for x in iv["extra"]) + "</section>") if iv and iv.get("extra") else ""
    if iv:
        extra += ayni_koy(iv)
    pager = '<nav class="pager" aria-label="Bölümler arasında gezin">'
    pager += (f'<a class="pager-prev" href="{prev_[0]}"><small>Önceki bölüm</small>{E(prev_[1])}</a>' if prev_ else "<span></span>")
    pager += (f'<a class="pager-next" href="{next_[0]}"><small>Sonraki bölüm</small>{E(next_[1])}</a>' if next_ else
              f'<a class="pager-next" href="{book["base"]}"><small>Kitabın sonu</small>Kitabın sayfasına dön</a>')
    pager += "</nav>"
    part = f'<p class="chap-part">{E(tr_title(c["part"]))}</p>' if c.get("part") else ""
    body = f"""<div class="progress" aria-hidden="true"><span></span></div>
<div class="chap-band"><div class="chap-band-in">
  <a href="{book['base']}"><img src="{book['cover']}" alt="" width="40" height="62">{E(book['title'])}</a>
  <span>{i + 1} / {len(ch)}</span>
</div></div>
<article data-kaynak="acipayam.com" class="reader" data-book="{book['slug']}">
  <header class="chap-head">
    <p class="chap-num" aria-hidden="true">{i + 1:02d}</p>
    {part}
    <h1>{E(title)}</h1>
    {lead}
    <div class="tools" role="group" aria-label="Okuma ayarları">
      <span>Yazı boyutu</span>
      <button type="button" data-size="-1" aria-label="Yazıyı küçült">A−</button>
      <button type="button" data-size="1" aria-label="Yazıyı büyüt">A+</button>
      <a href="{book['base']}#icindekiler">İçindekiler</a>
    </div>
    {share_mini()}
    {uc_yol(video, listen_box(book, c['title'])) if iv else listen_box(book, c['title'])}
  </header>
  {(f'<section class="uy-blok" id="ozgun"><h2 class="uy-b">Özgün görüşme <small>Anlatıcının kendi sesi ve görüntüsü</small></h2>{video}</section>') if (iv and video) else video}
  {inpage}
  <div class="text" id="anlati">
{render_blocks(c["blocks"], book["slug"])}
  </div>
  {extra}
  {pager}
</article>"""
    return layout(chapter_url(book, i, c), f"{title} · {book['title']}", body,
                  desc=f"{book['title']} — {title}", cls="page-reader", style=f"--book:{book['color']}")


# ------------------------------------------------------------------ ana sayfa
LIVE_CHAT = """<ul class="chat" id="chat-list" aria-live="polite"><li><p>Mesajlar getiriliyor…</p></li></ul>
<form class="chat-form" id="chat-form" autocomplete="off">
  <div class="chat-row"><label>Ad veya rumuz<input name="name" maxlength="32" required autocomplete="nickname"></label>
  <label>Memleket / köy<input name="hometown" maxlength="40"></label></div>
  <label>Mesajınız<textarea name="message" maxlength="250" required rows="3" placeholder="Selamınızı yazın"></textarea></label>
  <label class="hp" aria-hidden="true">Web sitesi<input name="website" tabindex="-1" autocomplete="off"></label>
  <p class="chat-foot"><button class="btn btn-gold" type="submit">Selamı gönder</button><span id="chat-status" role="status"></span></p>
  <p class="muted">Mesajlar herkese açık görünür. Telefon numarası ve kişisel bilgi paylaşmayın.</p>
</form>"""


SIGN_ICONS = {
    # basit, tabela piktogramları (beyaz çizgi)
    "koy": '<path d="M4 20V10l8-6 8 6v10"/><path d="M10 20v-6h4v6"/>',
    "kitap": '<path d="M4 5h6a2 2 0 0 1 2 2v13a2 2 0 0 0-2-2H4z"/><path d="M20 5h-6a2 2 0 0 0-2 2v13a2 2 0 0 1 2-2h6z"/>',
    "soylesi": '<path d="M4 5h11a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H9l-4 3v-3H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z"/><path d="M17 9h3a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-1v3l-4-3h-3a2 2 0 0 1-2-2"/>',
    "tarih": '<path d="M4 20h16"/><path d="M6 20V9M10 20V9M14 20V9M18 20V9"/><path d="M3 9l9-5 9 5z"/>',
    "sehit": '<path d="M12 3l2.6 5.6 6 .6-4.5 4 1.3 6-5.4-3.1-5.4 3.1 1.3-6-4.5-4 6-.6z"/>',
    "radyo": '<rect x="3" y="8" width="18" height="12" rx="2"/><circle cx="8" cy="14" r="3"/><path d="M14 12h4M14 16h4M7 8l9-5"/>',
    "sohbet": '<path d="M4 5h16v10H9l-5 4z"/>',
    "video": '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="M16 10l5-3v10l-5-3z"/>',
    "foto": '<path d="M4 7h4l2-3h4l2 3h4a1.5 1.5 0 0 1 1.5 1.5v10A1.5 1.5 0 0 1 20 20H4a1.5 1.5 0 0 1-1.5-1.5v-10A1.5 1.5 0 0 1 4 7z"/><circle cx="12" cy="13" r="3.5"/>',
    "iletisim": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 7 8 6 8-6"/>',
}



def _acp_sehit():
    d = J("sehitler.json"); k = d["h"].index("İLÇE")
    return f'{sum(1 for r in d["r"] if r[k] == "ACIPAYAM"):,}'.replace(",", ".")


ACP_SEHIT = _acp_sehit()

def sign(href, icon, title, sub):
    return (f'<li><a class="sign" href="{href}"><svg viewBox="0 0 24 24" aria-hidden="true">{SIGN_ICONS[icon]}</svg>'
            f'<span class="sign-t">{E(title)}</span><span class="sign-s">{E(sub)}</span>'
            f'<span class="sign-arrow" aria-hidden="true">→</span></a></li>')


ED_BOOKS = [
    {"slug": "hatirla-ey-denizli", "title": "Hatırla Ey Denizli", "author": "Mustafa Ünal",
     "cover": "https://eskidenizli.com/img/hatirla-ey-denizli-on.webp?v=20261224",
     "base": "/hatirla-ey-denizli/", "tag": "Araştırma kitabı · Eski Denizli", "soon": False,
     "summary": "29 bölüm, 713 sayfa. Eski Denizli’nin ortak hafızası, 24 Aralık 2026’da ücretsiz dijital kitap olarak yayımlandı; 27 Aralık 2026’da güncellendi.",
     "external": "https://eskidenizli.com/kitaplik/#hatirla-ey-denizli",
     "detail": "/hatirla-ey-denizli/"},
    {"slug": "denizlinin-insan-hafizasi", "title": "Denizli’nin İnsan Hafızası", "author": "Mustafa Ünal",
     "cover": "https://eskidenizli.com/img/denizlinin-insan-hafizasi-on-20270102-393.webp", "base": "/denizlinin-insan-hafizasi/", "tag": "Araştırma kitabı · Eski Denizli", "soon": False,
     "summary": "Yapay zekâ çağında son organik Denizlililer.", "external": "https://eskidenizli.com/kitaplik/#denizlinin-insan-hafizasi", "detail": "/denizlinin-insan-hafizasi/", "sahsiyet_project": True},
    {"slug": "eski-denizli-ortak-hafiza", "title": "Eski Denizli: Denizli’nin Ortak Hafızası", "author": "Mustafa Ünal",
     "cover": "https://mustafaunal.tr/img/kapak/eski-denizli-ortak-hafiza.webp",
     "base": "/eski-denizli-ortak-hafiza/", "tag": "Fotoğraf albümü · Eski Denizli", "soon": True,
     "summary": "Denizli’nin meydanları, çarşıları, okulları, Pamukkale ve ilçelerinden eski fotoğraf ve belgeler. Ücretsiz dağıtılacak; satılmayacak.",
     "external": "https://eskidenizli.com/kitaplik/#kitabimiz",
     "detail": "https://mustafaunal.tr/kitaplar/eski-denizli-ortak-hafiza/"},
]

def build_ed_books():
    for b in ED_BOOKS:
        live = not b.get("soon")
        state = "Yayında" if live else "Hazırlanıyor"
        status = '<p class="status-box"><b style="color:#237a42">Yayında</b> · Ücretsiz dijital sürüm · 29 bölüm · 713 sayfa · 17 × 24 cm · 27 Aralık 2026.</p>' if live else '<p class="status-box"><b>Hazırlanıyor</b> · Henüz yayımlanmadı.</p>'
        if b.get("sahsiyet_project"):
            body = (page_hero("Eski Denizli · Yayında", b["title"], b["summary"])
                + '<div class="page-body narrow"><section class="ed-kitap" aria-label="Kitap hakkında"><div><div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.7rem;align-items:start"><figure style="margin:0"><a href="https://eskidenizli.com/img/denizlinin-insan-hafizasi-on-20270102-393.webp"><img src="https://eskidenizli.com/img/denizlinin-insan-hafizasi-on-20270102-393.webp" alt="Denizli’nin İnsan Hafızası ön kapak" width="1085" height="1531" loading="lazy" style="display:block;width:100%;height:auto;border-radius:.3rem"></a><figcaption>Ön kapak</figcaption></figure><figure style="margin:0"><a href="https://eskidenizli.com/img/denizlinin-insan-hafizasi-arka-20270102-393.webp"><img src="https://eskidenizli.com/img/denizlinin-insan-hafizasi-arka-20270102-393.webp" alt="Denizli’nin İnsan Hafızası arka kapak" width="1085" height="1531" loading="lazy" style="display:block;width:100%;height:auto;border-radius:.3rem"></a><figcaption>Arka kapak</figcaption></figure></div></div><div><p class="koy-yazar"><span>Yazar</span><b>Mustafa Ünal</b></p><p class="status-box"><b style="color:#237a42">Yayında</b> · 393 kişi · 316 sayfa · 1 Ocak 2027.</p><p>İlk basılı baskıya kadar canlı dijital kitap. Ücretsiz okuyun veya indirin.</p><p class="blok-links"><a class="btn" href="/api/kitap-insan-hafizasi?v=20270102-393">Çevrimiçi oku</a> <a class="btn btn-line" href="/api/kitap-insan-hafizasi?download=web&amp;v=20270102-393">Web PDF indir</a> <a class="btn btn-line" href="/api/kitap-insan-hafizasi?download=full&amp;v=20270102-393">Tam kalite PDF indir</a></p><p><a href="https://eskidenizli.com/kitaplik/#denizlinin-insan-hafizasi">Eski Denizli’deki yayın bilgisi</a></p><p><a href="/#kitaplar">← Kitaplarımız</a></p></div></section></div>')
            write(b["base"], layout(b["base"], b["title"], body, desc=b["summary"], style="--book:#1f3557"))
            continue
        if live:
            body = (page_hero("Eski Denizli · Yayında", b["title"], b["summary"])
                + f'<div class="page-body narrow"><section class="ed-kitap" aria-label="Kitap hakkında"><div>{cover(b)}<img src="https://eskidenizli.com/img/hatirla-ey-denizli-arka-20261227-713.png" alt="Hatırla Ey Denizli arka kapağı" style="display:block;max-width:100%;height:auto;margin-top:.7rem" loading="lazy"></div><div><p class="koy-yazar"><span>Yayına hazırlayan</span><b>{E(b["author"])}</b></p>'
                + status + '<p>Denizli’nin mahalleleri, sokakları, okulları, fabrikaları ve ulaşım tarihi. Fotoğraflar, belgeler ve araştırmalarla hazırlanan 29 bölümlük ücretsiz dijital kitap.</p><p class="blok-links"><a class="btn" href="/api/kitap-hatirla?v=20261227-713">Çevrimiçi oku</a> <a class="btn btn-line" href="https://mustafaunal.tr/kitaplar/hatirla-ey-denizli/ara/">Kitabın tamamında ara</a> <a class="btn btn-line" href="/api/kitap-hatirla?download=web&amp;v=20261227-713">Web PDF indir (62 MB)</a> <a class="btn btn-line" href="/api/kitap-hatirla?download=full&amp;v=20261227-713">Tam kalite PDF indir (146 MB)</a></p><p><b>1. baskıya kadar canlı dijital kitap.</b> İçerik ve mizanpaj değiştikçe sayfa sayısı artabilir veya azalabilir.</p><h3>Sürüm geçmişi</h3><ul><li>24.12.2026 · 721 sayfa · İlk dijital yayın</li><li>25.12.2026 · 725 sayfa · Sağlık Yurdu ve dizinler</li><li>26.12.2026 · 527 sayfa · Yeni mizanpaj ve dizinler</li><li>27.12.2026 · 677 sayfa · Esnaf, kebap, türbe, özgün görsel seçkisi, önsöz, sonsöz, teşekkür ve dört dizin</li><li>27.12.2026 · 688 sayfa · Türbe araştırması, Eskiköy Müderris Süleyman Efendi, teşekkür ve dizinler</li><li><b>27.12.2026 · 713 sayfa</b> · Tarihî pazarlar, kronoloji ve dört dizin</li></ul><p>Kapak: Lise Caddesi, 1965–1966. Türkay Arkadaş arşivi.</p><p><a href="/#kitaplar">← Kitaplarımız</a></p></div></section></div>')
            write(b["base"], layout(b["base"], b["title"], body, desc=b["summary"], style="--book:#1f3557"))
            continue
        body = (page_hero("Eski Denizli · " + state, b["title"], b["summary"])
                + f'<div class="page-body narrow"><section class="ed-kitap" aria-label="Kitap hakkında">'
                f'<div>{cover(b)}</div><div><p class="koy-yazar"><span>Yayına hazırlayan</span><b>{E(b["author"])}</b></p>'
                + status + f'<p class="blok-links"><a class="btn" href="{E(b["detail"])}" rel="noopener">{"Kitabı oku ve indir →" if live else "Kitabın sayfası"}</a>'
                f'<a class="btn btn-line" href="{E(b["external"])}" rel="noopener">Eski Denizli’deki yayın bilgisi</a></p>'
                f'<p><a href="/#kitaplar">← Kitaplarımız</a></p></div></section></div>')
        write(b["base"], layout(b["base"], b["title"], body, desc=b["summary"], style="--book:#1f3557"))


def build_home():
    h = HOME
    dunu = J("acipayam-dunu-bugunu.json")
    radyo = J("radyo.json")
    mem = h["memorial"]
    signs = "".join([
        sign("#kitaplar", "kitap", "Kitaplarımız", f"{len(BOOKS)+len(SOONS)+len(ED_BOOKS)} kitap · {len(BOOKS)+sum(not b.get("soon") for b in ED_BOOKS)} yayında"),
        sign("#koyler", "koy", "Köyler", f"56 mahalle, {len(SABIT['interviews'])} görüşme, harita"),
        sign("/acipayam-dunu-bugunu/", "soylesi", "Söyleşiler", f"Acıpayam Dünü Bugünü, {len(dunu['episodes'])} bölüm"),
        sign("/sehit-bilgi-kapisi/", "sehit", "Şehitler", f"{mem['stat']} kayıt, {ACP_SEHIT}'i Acıpayam'dan"),
        sign("/radyo-arsivi/", "radyo", "Radyo", f"{len(radyo['records'])} kayıt, {radyo_sure(radyo)}"),
        sign("/fotograflar/", "foto", "Fotoğraflar", "Fotoğraf arşivleri ve albümler"),
        sign("/videolar/", "video", "Videolar", f"{len(h['videos'])} video · eski videolar ve etkinlikler"),
        sign("#iletisim", "iletisim", "İletişim", "WhatsApp, e-posta ve sosyal medya"),
    ])
    pins = map_pins()
    # Eight Acıpayam titles plus two sister-site research publications.
    order = ["bana-koyunu-anlat", "kelekcide-yasamak", "icimde-kalan-cocuk", "karanlik-odada-yedi-ay",
             "uslu-dusler", "adi-konmamis-islere-don-bicen-adam", "gonul-dostu", "uslu-dimag",
             "hatirla-ey-denizli", "denizlinin-insan-hafizasi", "eski-denizli-ortak-hafiza"]
    allb = {b["slug"]: b for b in BOOKS + SOONS + ED_BOOKS}
    cards = ""
    for slug in order:
        b = allb[slug]
        tag = b.get("tag") or b.get("seri_ad") or ("Sözlü tarih" if slug == "bana-koyunu-anlat" else "Bağımsız eser" if slug == "gonul-dostu" else "Hatıra kitabı")
        soon = b.get("soon")
        badge = '<span class="bk-ribbon is-live">Yayında</span>' if b.get("sahsiyet_project") else ('<span class="bk-ribbon">Hazırlanıyor</span>' if soon else '<span class="bk-ribbon is-live">Yayında</span>')
        target = b["detail"] if slug == "hatirla-ey-denizli" else b["base"]
        cards += (f'<li class="bk{" is-soon" if soon else ""}"><a href="{target}">'
                  f'<span class="bk-cover">{cover(b)}{badge}</span>'
                  f'<span class="bk-tag">{E(tag)}</span><span class="bk-t">{E(b["title"])}</span>'
                  f'<span class="bk-a">{E(b["author"])}</span></a></li>')
    story = h["story"]
    def _rec(x):
        return (f'<li><div class="r-head"><b>{E(x["title"])}</b><time>{E(x["duration"])}</time></div>'
                f'<p>{E(x["person"])}</p><audio controls preload="none" src="{E(x["file"])}"></audio></li>')
    recs = radyo["records"]
    radyo_html = f"""<details class="acil radyo" id="radyo">
      <summary><span class="acil-b">Radyo ACIPAYAM.com</span><span class="acil-s">{len(recs)} kayıt, {radyo_sure(radyo)}</span></summary>
      <p>Sitenin ilk yıllarında radyomuz da vardı. “Toprağın Sesi” gibi programlarda şiirler, türküler ve köşe yazıları okundu; memleketin sesi gurbete taşındı. O yayınlardan {len(recs)} kayıt bugün hâlâ dinlenebiliyor.</p>
      <ol class="radyo-list">{"".join(_rec(x) for x in recs[:3])}</ol>
      <details class="radyo-more"><summary>Bütün kayıtlar ({len(recs)})</summary><ol class="radyo-list" start="4">{"".join(_rec(x) for x in recs[3:])}</ol></details>
      <p class="radyo-link"><a href="/radyo-arsivi/">Radyo arşivi sayfası →</a></p>
    </details>"""
    split = story["body"].find("<p>Ancak ACIPAYAM.com")
    assert split > 0
    story_old, story_new = story["body"][:split], story["body"][split:]
    # ilk üç paragraf slogan girişinde anlatılıyor; metin "Bugünün fotoğrafları…" ile sürer
    k = story_new.find("<p>Bugünün fotoğrafları")
    if k > 0:
        story_new = story_new[k:]
    cut = story_new.find("<h3>")
    story_new = story_new if cut < 0 else (
        story_new[:cut] + '<details class="story-more"><summary>Devamını okuyun</summary>'
        + story_new[cut:] + "</details>")
    hist = h["history"]
    body = f"""
<section class="gece-giris" aria-labelledby="giris-b">
  <svg class="gg-gok" viewBox="0 0 1200 160" preserveAspectRatio="xMidYMin slice" aria-hidden="true"><g fill="#fff"><circle cx="483" cy="42" r="0.8" opacity="0.8"/><circle cx="811" cy="65" r="0.8" opacity="0.35"/><circle cx="136" cy="6" r="1" opacity="0.8"/><circle cx="592" cy="11" r="0.8" opacity="0.8"/><circle cx="1099" cy="50" r="1" opacity="0.35"/><circle cx="217" cy="37" r="0.8" opacity="0.35"/><circle cx="533" cy="38" r="0.8" opacity="0.35"/><circle cx="634" cy="41" r="1.3" opacity="0.8"/><circle cx="762" cy="15" r="1.3" opacity="0.55"/><circle cx="794" cy="68" r="0.8" opacity="0.35"/><circle cx="506" cy="64" r="1" opacity="0.35"/><circle cx="1121" cy="42" r="0.8" opacity="0.55"/><circle cx="1172" cy="43" r="1.3" opacity="0.35"/><circle cx="847" cy="58" r="1.3" opacity="0.55"/><circle cx="882" cy="61" r="0.8" opacity="0.35"/><circle cx="624" cy="37" r="0.8" opacity="0.35"/><circle cx="94" cy="63" r="1.3" opacity="0.55"/><circle cx="1062" cy="72" r="1.3" opacity="0.55"/><circle cx="702" cy="22" r="1.3" opacity="0.35"/><circle cx="136" cy="56" r="0.8" opacity="0.8"/><circle cx="903" cy="39" r="0.8" opacity="0.55"/><circle cx="892" cy="45" r="1.3" opacity="0.8"/><circle cx="406" cy="45" r="0.8" opacity="0.35"/><circle cx="468" cy="39" r="1.3" opacity="0.8"/><circle cx="486" cy="19" r="1" opacity="0.35"/><circle cx="595" cy="62" r="0.8" opacity="0.35"/><circle cx="731" cy="14" r="1" opacity="0.8"/><circle cx="669" cy="6" r="1" opacity="0.55"/><circle cx="658" cy="23" r="1.3" opacity="0.55"/><circle cx="159" cy="41" r="1.3" opacity="0.35"/><circle cx="909" cy="41" r="0.8" opacity="0.55"/><circle cx="781" cy="24" r="1" opacity="0.8"/><circle cx="19" cy="50" r="0.8" opacity="0.55"/><circle cx="347" cy="50" r="1" opacity="0.55"/><circle cx="1170" cy="16" r="1" opacity="0.35"/><circle cx="868" cy="30" r="0.8" opacity="0.35"/><circle cx="127" cy="11" r="1.3" opacity="0.35"/><circle cx="306" cy="9" r="1.3" opacity="0.55"/><circle cx="1193" cy="35" r="1" opacity="0.35"/><circle cx="250" cy="71" r="1" opacity="0.55"/><circle cx="410" cy="65" r="0.8" opacity="0.35"/><circle cx="898" cy="56" r="1" opacity="0.35"/><circle cx="448" cy="57" r="1" opacity="0.35"/><circle cx="876" cy="31" r="1" opacity="0.35"/><circle cx="64" cy="8" r="1" opacity="0.55"/><circle cx="496" cy="71" r="0.8" opacity="0.35"/><circle cx="854" cy="37" r="0.8" opacity="0.55"/><circle cx="105" cy="44" r="1.3" opacity="0.35"/></g></svg>
  <span class="gg-ay" aria-hidden="true"></span>
  <div class="gg-ic">
    <span class="gg-cicek">{MARK_LOGO}</span>
    <h1 id="giris-b" class="gg-ad">ACIPAYAM<span>.com</span></h1>
    <p class="gg-mk">Memleketimin Kokusu · 2004’ten beri</p>
    <p class="gg-payda">Eskiyi Arşivliyoruz, <em>Yeniyi Eskitiyoruz.</em></p>
  </div>
  <svg class="gg-dag" viewBox="0 0 1200 160" preserveAspectRatio="none" aria-hidden="true"><path d="M0 160 L0 118 L60 108 L130 112 L210 92 L280 98 L350 74 L410 80 L470 52 L520 60 L560 38 L600 46 L640 30 L690 44 L740 40 L790 58 L850 54 L910 72 L980 68 L1050 88 L1120 84 L1200 100 L1200 160Z" fill="#1b2c42"/><path d="M520 60 L560 38 L600 46 L640 30 L690 44 L740 40 L760 47 L720 49 L690 52 L655 41 L630 46 L600 54 L570 47 L540 62Z" fill="rgba(232,238,245,.6)"/><path d="M0 160 L0 136 L140 124 L260 132 L380 116 L500 126 L620 112 L760 124 L880 110 L1010 126 L1120 118 L1200 128 L1200 160Z" fill="#14202e"/></svg>
</section>


    <section id="tanitim-filmi" aria-labelledby="tanitim-baslik">
      <h2 id="tanitim-baslik">Acıpayam’ı 90 saniyede keşfet</h2>
      <div class="ed-film-stage" data-film-player>
        <video id="ac-intro-video" lang="tr" preload="none" playsinline webkit-playsinline width="1280" height="720" aria-labelledby="tanitim-baslik" poster="/video/acipayam-tanitim.jpg?v={ASSET_V}">
          <source src="/video/acipayam-tanitim.mp4?v={ASSET_V}" type="video/mp4">
        </video>
        <button type="button" class="ed-film-start" data-film-start aria-controls="ac-intro-video" aria-label="Tanıtım filmini oynat" hidden><span aria-hidden="true">▶</span></button>
      <div class="site-film-buttons" data-film-controls hidden>
        <button type="button" data-film-toggle aria-controls="ac-intro-video" aria-label="Oynat"><span data-film-play-icon><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><path fill="currentColor" d="M8 5v14l11-7z"/></svg></span><span data-film-pause-icon hidden><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><path fill="currentColor" d="M7 5h4v14H7zm6 0h4v14h-4z"/></svg></span></button>
        <input type="range" data-film-seek min="0" max="90" value="0" step="0.1" aria-label="Videoda ilerle" disabled>
        <button type="button" data-film-mute aria-controls="ac-intro-video" aria-label="Sesi kapat"><span data-film-sound-icon><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><path fill="currentColor" d="M3 9h4l5-4v14l-5-4H3zm11-1a4 4 0 010 8v-2a2 2 0 000-4zm2-4a8 8 0 010 16v-2a6 6 0 000-12z"/></svg></span><span data-film-muted-icon hidden><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><path fill="currentColor" d="M3 9h4l5-4v14l-5-4H3zm12 .3 2 2 2-2 1.4 1.4-2 2 2 2L19 16l-2-2-2 2-1.4-1.3 2-2-2-2z"/></svg></span></button>
      </div>
      <button type="button" class="hero-film-full" data-film-full aria-controls="ac-intro-video" aria-label="Tam ekran" title="Tam ekran" hidden><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      <p class="site-film-status" data-film-status role="status" hidden></p>
      </div>
      <noscript><p><a href="/video/acipayam-tanitim.mp4?v={ASSET_V}">Tanıtım filmini izle</a></p></noscript>
    </section>
<script src="/assets/site-film.js?v={ASSET_V}" defer></script>

<style>
.signs-wrap .signs-in .signs {{ grid-template-columns: repeat(4, minmax(0, 1fr)) !important; }}
@media (max-width: 899px) {{
  .signs-wrap .signs-in .sign {{ display: flex !important; flex-direction: column; align-items: center; justify-content: center; min-height: 0; text-align: center; padding: .65rem .2rem !important; gap: .35rem; }}
  .signs-wrap .signs-in .sign .sign-t {{ font-size: clamp(.71rem, 3.1vw, .88rem) !important; line-height: 1.15; }}
  .signs-wrap .signs-in .sign .sign-s, .signs-wrap .sign-arrow {{ display: none !important; }}
}}
@media (max-width: 359px) {{
  .signs-wrap .signs-in .signs {{ grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }}
}}
</style>
<div class="signs-wrap">
  <div class="signs-in">
    <div class="devam-yer" data-devam-yer></div>
    <nav aria-label="Bölümler"><ul class="signs">{signs}</ul></nav>
  </div>
</div>

<section class="blok" id="kitaplar" aria-labelledby="kitaplar-b">
  <header class="blok-head"><h2 id="kitaplar-b">Kitaplarımız <small class="blok-alt-b">Acıpayam Kültür Yayınları</small></h2>
    <p>Acıpayam Kültür Yayınları ve Eski Denizli’nin eserleri. Yayındaki kitaplar bölüm bölüm okunur, PDF olarak indirilir, kimi sesli dinlenir.</p></header>
  <style>#kitaplar .bk-ribbon.is-live {{ background:#e2f2db; color:#205d31 !important; }}</style>
  <section class="ed-kitap" id="hatirla-ey-denizli-tanitim" aria-labelledby="hatirla-film-baslik" style="max-width:740px;margin:1.2rem 0 1.8rem;padding:1rem 0">
    <p style="color:#27834e;font-weight:700;margin:0 0 .4rem">YAYINDA · 29 bölüm · 713 sayfa</p>
    <h3 id="hatirla-film-baslik" style="margin:0 0 .65rem">Hatırla Ey Denizli · Kitap tanıtımı</h3>
    <video controls playsinline preload="metadata" width="1280" height="720" style="display:block;width:100%;height:auto;background:#171b1c;border-radius:.4rem" poster="https://eskidenizli.com/img/hatirla-ey-denizli-3b.webp?v=20261224" aria-label="Hatırla Ey Denizli sesli tanıtım videosu"><source src="https://eskidenizli.com/filmler/hatirla-ey-denizli-tanitim.mp4" type="video/mp4"></video>
    <p style="margin:.65rem 0"><a href="/hatirla-ey-denizli/">Kitabı oku ve indir →</a></p>
  </section>
  <ul class="bks">{cards}</ul>
</section>

<section class="blok blok-alt" id="koyler" aria-labelledby="koyler-b">
  <header class="blok-head">
    <p class="koy-k">Sözlü tarih çalışması · Köy köy Acıpayam</p>
    <h2 id="koyler-b">Bana Köyünü Anlat</h2>
    <p class="koy-yazar"><span>Derleyen</span><b>Sabit Kızılhan</b></p>
    <p>{len(SABIT['interviews'])} sözlü tarih görüşmesi. Haritada bir mahalleye dokunun; mahallenin sayfası, görüşmeleri ve videoları açılır.</p></header>
  {mahalle_bul()}
  <div class="map"><img src="{MAP_IMG}" alt="Acıpayam ve köylerinin haritası" width="{MAP_W}" height="{MAP_H}" loading="lazy">{pins}</div>{map_legend()}
  <p class="blok-links"><a class="btn" href="/sabit/">Bana Köyünü Anlat</a><a class="btn btn-line" href="/sabit/kizilhan/">Bütün görüşmeler</a><a class="btn btn-line" href="/sabit/sozluk/">Yerel ağız sözlüğü</a></p>
</section>





<section class="hikaye hikaye-tek" id="hikaye">
  <div class="hikaye-in">
    <div class="hikaye-side">
      <p class="hikaye-k">2004–2014 · İlk on yıl</p>
      <h2>{E(story['title'])}</h2>
    </div>
    <div class="hikaye-text">{story_old}{radyo_html}</div>
  </div>
  <details class="acil kk" id="yolculuk">
    <summary><span class="acil-b">ACIPAYAM.com’un yolculuğu</span><span class="acil-s">2004–2013 · 5 ekran görüntüsü</span></summary>
    <p class="kk-not">3 Nisan 2004’te başladı, on yıl sürdü. Büyütmek için resme dokunun.</p>
    <ol class="kk-list" data-zoom-group><li><button type="button" class="zoom" data-full="/img/eski/2004-mayis.webp" data-label="ACIPAYAM.com · Mayıs 2004 · “Memlekete Hoş Geldiniz” · 62 üye" aria-label="ACIPAYAM.com 2004: büyüt"><img src="/img/eski/2004-mayis.webp" alt="ACIPAYAM.com’un 2004 görünümü" width="1028" height="982" loading="lazy"><span>2004</span></button><p class="kk-y">2004</p><p class="kk-t">İlk hal · 62 üye</p></li><li><button type="button" class="zoom" data-full="/img/eski/2005-nisan.webp" data-label="ACIPAYAM.com · Nisan 2005 · Birinci yaş · 1.339 üye" aria-label="ACIPAYAM.com 2005: büyüt"><img src="/img/eski/2005-nisan.webp" alt="ACIPAYAM.com’un 2005 görünümü" width="1036" height="1135" loading="lazy"><span>2005</span></button><p class="kk-y">2005</p><p class="kk-t">Birinci yaş · 1.339 üye</p></li><li><button type="button" class="zoom" data-full="/img/eski/2006-mayis.webp" data-label="ACIPAYAM.com · Mayıs 2006 · “Memleketin Kokusu” · 6.839 üye" aria-label="ACIPAYAM.com 2006: büyüt"><img src="/img/eski/2006-mayis.webp" alt="ACIPAYAM.com’un 2006 görünümü" width="1036" height="1166" loading="lazy"><span>2006</span></button><p class="kk-y">2006</p><p class="kk-t">Memleketin Kokusu · 6.839 üye</p></li><li><button type="button" class="zoom" data-full="/img/eski/2011.webp" data-label="ACIPAYAM.com · Temmuz 2011 · Bordo dönem · 30.487 üye" aria-label="ACIPAYAM.com 2011: büyüt"><img src="/img/eski/2011.webp" alt="ACIPAYAM.com’un 2011 görünümü" width="1036" height="1024" loading="lazy"><span>2011</span></button><p class="kk-y">2011</p><p class="kk-t">Bordo dönem · 30.487 üye</p></li><li><button type="button" class="zoom" data-full="/img/eski-site-2.webp" data-label="ACIPAYAM.com · Haziran 2013 · Mor dönem · 32.650 üye" aria-label="ACIPAYAM.com 2013: büyüt"><img src="/img/eski-site-2.webp" alt="ACIPAYAM.com’un 2013 görünümü" width="494" height="796" loading="lazy"><span>2013</span></button><p class="kk-y">2013</p><p class="kk-t">Mor dönem · 32.650 üye</p></li></ol>
  </details>
  <details class="acil yol ekip" id="ekip">
    <summary><span class="acil-b">Eski ekibimiz</span><span class="acil-s">2005, 2006, 2011 ve 2013 kadroları</span></summary>
    <p class="yol-not">ACIPAYAM.com’u gönüllü emekleriyle yıllarca ayakta tutanlar. Hepsine teşekkür ediyoruz.</p>
    <ol class="ekip-list" data-zoom-group><li class="ekip-kart"><p class="yol-yil">2005</p><button type="button" class="zoom" data-full="/img/eski/ekip-2005.webp" data-label="ACIPAYAM.com ekibi · 2005" aria-label="2005 ekibinin fotoğrafları: büyüt"><img src="/img/eski/ekip-2005.webp" alt="ACIPAYAM.com 2005 ekibinin fotoğrafları" width="1028" height="108" loading="lazy"><span>2005</span></button><ul class="ekip-adlar"><li><b>Mustafa Ünal</b><span>Kurucu</span></li><li><b>Nuri Gökgöz</b><span>Site editörü</span></li><li><b>Muhammet Ak</b><span>Site yöneticisi</span></li><li><b>İsmail Yıldırım</b><span>Site yöneticisi</span></li><li><b>Mehmet Soysal</b><span>Radyo yöneticisi</span></li><li><b>Emin Okkaya</b><span>Haber editörü</span></li><li><b>Muhammet Dilek</b><span>Köşe yazarı</span></li><li><b>Ümran Songun</b><span>Köşe yazarı</span></li></ul></li><li class="ekip-kart"><p class="yol-yil">2006</p><button type="button" class="zoom" data-full="/img/eski/ekip-2006.webp" data-label="ACIPAYAM.com ekibi · 2006" aria-label="2006 ekibinin fotoğrafları: büyüt"><img src="/img/eski/ekip-2006.webp" alt="ACIPAYAM.com 2006 ekibinin fotoğrafları" width="756" height="168" loading="lazy"><span>2006</span></button><ul class="ekip-adlar"><li><b>Mustafa Ünal</b><span>Kurucu, imtiyaz sahibi</span></li><li><b>Nuri Gökgöz</b><span>Genel koordinatör</span></li><li><b>Emin Okkaya</b><span>Site editörü</span></li><li><b>Muhammet Ak</b><span>Medya direktörü</span></li><li><b>Müzeyyen Savaş</b><span>Haber editörü</span></li><li><b>Osman Can</b><span>Köşe yazarı</span></li><li><b>Baki Evkaralı</b><span>Köşe yazarı</span></li><li><b>Ümran Songun</b><span>Köşe yazarı</span></li><li><b>Ali Can</b><span>Köşe yazarı</span></li><li><b>İsmail Yıldırım</b><span>Teknik sorumlu</span></li></ul></li><li class="ekip-kart"><p class="yol-yil">2011</p><button type="button" class="zoom" data-full="/img/eski/ekip-2011.webp" data-label="ACIPAYAM.com ekibi · 2011" aria-label="2011 ekibinin fotoğrafları: büyüt"><img src="/img/eski/ekip-2011.webp" alt="ACIPAYAM.com 2011 ekibinin fotoğrafları" width="1036" height="112" loading="lazy"><span>2011</span></button><ul class="ekip-adlar"><li><b>Mustafa Ünal</b><span>Kurucu</span></li><li><b>Sabit Kızılhan</b><span>Halkla ilişkiler</span></li><li><b>İsmail Yıldırım</b><span>Teknik sorumlu</span></li><li><b>R. Alkan</b><span>Haber koordinatörü</span></li><li><b>Muharrem Karaoğlan</b><span>Genel sorumlu</span></li><li><b>Hüseyin Kaçmaz</b><span>Avrupa sorumlusu</span></li><li><b>Hüzün</b><span>Bayan sorumlusu</span></li><li><b>E. İlhan</b><span>Haber editörü</span></li><li><b>Can Acar</b><span>Haber editörü</span></li><li><b>H. Baki Çelen</b><span>Haber editörü</span></li></ul></li><li class="ekip-kart"><p class="yol-yil">2013</p><button type="button" class="zoom" data-full="/img/eski/ekip-2013.webp" data-label="ACIPAYAM.com ekibi · 2013" aria-label="2013 ekibinin fotoğrafları: büyüt"><img src="/img/eski/ekip-2013.webp" alt="ACIPAYAM.com 2013 ekibinin fotoğrafları" width="1218" height="108" loading="lazy"><span>2013</span></button><ul class="ekip-adlar"><li><b>Mustafa Ünal</b><span>İmtiyaz sahibi</span></li><li><b>Sabit Kızılhan</b><span>Halkla ilişkiler</span></li><li><b>Muharrem Karaoğlan</b><span>Genel sorumlu</span></li><li><b>Hüseyin Kaçmaz</b><span>Avrupa sorumlusu</span></li><li><b>Can Acar</b><span>Haber editörü</span></li><li><b>H. Baki Çelen</b><span>Radyo DJ</span></li></ul></li></ol>
  </details>
</section>

<section class="hikaye hikaye-yeni" id="yeniden">
  <div class="hikaye-in">
    <div class="hikaye-side">
      <p class="hikaye-k">Bugün · Yeniden yoldayız</p>
      <h2 class="slogan">Eskiyi Arşivliyoruz,<br><em>Yeniyi Eskitiyoruz.</em></h2>
      <p class="slogan-giris">ACIPAYAM.com’un hikâyesi 2014’te bitmedi. Aynı isimle ve aynı bağımsız ruhla yeniden yola çıktık. Bu kez yalnızca insanları buluşturmak için değil; hikâyelerini, eserlerini, seslerini ve yaşadıkları dönemin izlerini gelecek kuşaklara bırakmak için buradayız.</p>
    </div>
    <div class="hikaye-text">{story_new}<p class="imza">{E(story['signature'][0])}<small>ACIPAYAM.com kurucusu</small></p></div>
  </div>
</section>

<div class="afis-alt zaman-alt">
  <p class="z-giris">ACIPAYAM.com, Acıpayam’ın ortak hafızası.</p>
  <ol class="zaman">
    <li><span class="z-k">2004–2014</span><b>Bir araya geldik</b><span>39.000 üyeli memleket sitesi olarak Acıpayamlıları buluşturduk.</span></li>
    <li><span class="z-k">Bugün</span><b>Hafızamızı topluyoruz</b><span>Köy görüşmeleri, eski radyo yayınları, fotoğraflar ve kitaplarımız burada. Hepsi ücretsiz.</span></li>
    <li><span class="z-k">Yarın</span><b>Gelecek kuşaklara bırakıyoruz</b><span>Bugünün fotoğrafları, sesleri ve kitapları da yarının arşivi olacak.</span></li>
  </ol>
</div>

<section class="katki" id="katki" aria-labelledby="katki-b">
  <div class="katki-in">
    <div>
      <p class="hikaye-k">Siz de katkıda bulunun</p>
      <h2 id="katki-b">Sizin de anlatacak bir hikâyeniz var mı?</h2>
      <p>Eski bir fotoğraf, bir mektup, köyünüzün unutulmuş bir hatırası, bir şiir ya da bir ses kaydı… ACIPAYAM.com herkesin katkısına açık. Gönderdikleriniz incelenir; uygun görülenler gönderenin adıyla birlikte arşive eklenir.</p>
      <p class="actions">{wa_btn("WhatsApp’tan gönderin", "Katkı", "btn btn-gold btn-wa")}<a class="btn btn-ghost" href="mailto:acipayam.com@gmail.com?subject=ACIPAYAM.com%20i%C3%A7in%20katk%C4%B1">E-postayla</a><a class="btn btn-ghost" href="https://www.facebook.com/acipayamcom" rel="noopener">Facebook’tan yazın</a></p>
    </div>
    <ul class="katki-list">
      <li><b>Fotoğraf</b><span>Nerede, hangi yıl, kimin çektiği</span></li>
      <li><b>Hatıra</b><span>Bir yaşanmışlık, bir köy hikâyesi</span></li>
      <li><b>Belge ve mektup</b><span>Eski kâğıtların fotoğrafı yeter</span></li>
      <li><b>Ses ve video</b><span>Türkü, şiir, sohbet kayıtları</span></li>
    </ul>
  </div>
</section>

<script>if(location.hash==="#videolar")location.replace("/videolar/");</script>
<noscript><p class="blok-links" id="videolar"><a class="btn btn-line" href="/videolar/">Video arşivi →</a></p></noscript>

<section class="blok tek" aria-label="Acıpayam Dünü Bugünü söyleşileri">
  <a class="kart" href="/acipayam-dunu-bugunu/">
    <img src="{hist['image']}" alt="Hikmet Başaran" loading="lazy" width="800" height="800">
    <span class="kart-body"><span class="kart-k">Video söyleşi · {len(dunu['episodes'])} bölüm</span><b>{E(hist['title'])}</b>
      <span>{E(hist['by'])}: eski belediyecilik ve şehir hayatı, kaybolan değerler, Millî Mücadele yılları.</span></span>
  </a>
</section>

<section class="blok tek tek-son" aria-label="Şehit Bilgi Kapısı">
  <a class="kart kart-anma" href="/sehit-bilgi-kapisi/">
    <span class="anma-sayi">{E(mem['stat'])}</span>
    <span class="kart-body"><span class="kart-k">1853–1928 · Kalıcı anma arşivi</span><b>Denizli Şehit Bilgi Kapısı</b>
      <span>Denizli'nin bütün ilçelerinden {mem['stat']} kayıt; {ACP_SEHIT}'i Acıpayam'dan. İsim, köy ya da savaşa göre aranabilir.</span></span>
  </a>
</section>

<section class="radyo-serit" id="radyo-ana" aria-label="Radyo ACIPAYAM.com">
  <a class="rs-ana" href="/radyo-calar/" target="acipayam-radyo" data-radyo-popup>
    <img src="/img/radyo/radyo-guvercin.webp?v=2" alt="" width="553" height="304" loading="lazy">
    <span class="rs-y"><b>Radyo ACIPAYAM.com</b><span>{len(radyo["records"])} eski yayın kaydı · {radyo_sure(radyo)} · radyo gibi art arda çalar</span></span>
    <span class="rs-d" aria-hidden="true">► Dinle</span>
  </a>
  <a class="rs-liste" href="/radyo-arsivi/">Kayıt listesi</a>
</section>
<p class="ac-film-credit">Tanıtım filmi Müzik: <a href="https://www.scottbuckley.com.au/library/white-dawn/">Scott Buckley, “White Dawn”</a> (<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; film için kısaltıldı ve ses düzeyi ayarlandı).</p>
"""
    write("/", layout("/", "ACIPAYAM.com — Memleket Kokusu", body, cls="page-home"))


# ------------------------------------------------------------------ Bana Köyünü Anlat
def page_hero(kicker, title, lead="", img=""):
    pic = f'<img class="ph-img" src="{img}" alt="" width="400" height="400">' if img else ""
    return (f'<header class="page-hero"><div class="page-hero-in">{pic}<div><p class="kicker">{E(kicker)}</p>'
            f'<h1>{E(title)}</h1>{f"<p class=hero-intro>{E(lead)}</p>" if lead else ""}{share_mini()}</div></div></header>')



# Harita: HGM Denizli il haritasından (1:250.000) yeniden çizilmiş vektör (tools/harita/). Köy noktaları data/harita-koyler.json
# (SVG koordinatları); pinler isimle bu noktalara oturur.
MAP_IMG, MAP_W, MAP_H = "/img/acipayam-harita.svg?v=13", 2290, 2700
_MAP_CROP = (137, 107, 1376, 1600)
MAP_XY = J("harita-koyler.json")
_PIN_AD = {"Acıpayam Merkez": "Acıpayam", "Yeşilyuva (Gaysar)": "Yeşilyuva", "Ucarı": "Uçarı"}
_PIN_KAY = {}


def pin_pos(p):
    x0, y0, W, H = _MAP_CROP
    if True:
        xy = MAP_XY.get(_PIN_AD.get(p["name"], p["name"]))
        if xy:
            dx, dy = _PIN_KAY.get(p["href"] or "", (0, 0))
            x, y = xy[0] + dx, xy[1] + dy
        else:
            x = float(p["left"].rstrip("%")) / 100 * W - x0
            y = float(p["top"].rstrip("%")) / 100 * H - y0
        return f"left:{x / MAP_W * 100:.2f}%;top:{y / MAP_H * 100:.2f}%"


def map_pins():
    pos = pin_pos
    yok = "".join(
        f'<a class="pin pin-yok" href="/mahalle/{slugify(p["name"])}/" style="{pos(p)}" aria-label="{E(p["name"])}: görüşme yok, siz anlatın"><span>{E(p["name"])} · siz anlatın</span></a>'
        for p in SABIT["pins"] if not p["href"])
    _mh = {}
    for m in mahalleler():
        for i in m["ivs"]:
            _mh[f"/sabit/{i['slug']}/"] = f"/mahalle/{m['slug']}/"
    var = "".join(
        f'<a class="pin" href="{_mh.get(p["href"], p["href"])}" style="{pos(p)}"><span>{E(p["name"])}</span></a>'
        for p in SABIT["pins"] if p["href"])
    return yok + var


def _map_sayim():
    pins = SABIT["pins"]; ivs = SABIT["interviews"]
    yer = len({p["name"] for p in pins if p["href"]})
    from collections import Counter
    kok = Counter(re.sub(r"\s*\(.*\)", "", i["village"]).strip() for i in ivs)
    cift = [k for k, n in kok.items() if n > 1]
    return (f"İlçede 56 mahalle var: 4’ü merkezde, 52’si kırsalda. Haritada 52 kırsal mahalle ve tek nokta olarak merkez gösteriliyor. "
            f"{len(ivs)} görüşme {yer} yerde yapıldı; " + " ve ".join(cift) + " için ikişer görüşme var.")


MAP_SAYIM = _map_sayim()



def mahalle_bul():
    """Mahalleni bul: eski ve yeni adlarla bütün mahalle sayfaları."""
    secenek = {}
    for m in mahalleler():
        secenek[m["ad"]] = m["slug"]
        for i in m["ivs"]:
            for parca in re.split(r"[/()]", i["village"]):
                parca = parca.strip()
                if parca and parca not in secenek:
                    secenek[parca] = m["slug"]
    for p in SABIT["pins"]:
        if not p["href"]:
            secenek.setdefault(p["name"], slugify(p["name"]))
    for ek, hedef in {"Gaysar": "yesilyuva-gaysar", "Yeşilyuva": "yesilyuva-gaysar", "Dedebağ": "dedebagi", "Çakır": "cakirkoy",
                      "Ören": "orenkoy", "Güney": "guneykoy", "Ucarı": "ucari", "Karahöyük": "karahuyuk", "Dodurgalar": "dodurga",
                      "Aşağı": "acipayam-merkez", "Çamlık": "acipayam-merkez", "Yeni": "acipayam-merkez", "Yukarı": "acipayam-merkez",
                      "Karaağaç Baba": "kumafsari", "Kınteş": "eskikoy", "Çubukçular": "cubukcular"}.items():
        if (OUT / "mahalle" / hedef).exists() or hedef in {m["slug"] for m in mahalleler()} or hedef in {slugify(p["name"]) for p in SABIT["pins"]}:
            secenek.setdefault(ek, hedef)
    ops = "".join(f'<option value="{E(k)}"></option>' for k in sorted(secenek, key=lambda x: x.replace("Ç", "C").replace("Ş", "S").replace("Ö", "O").replace("Ü", "U").replace("İ", "I")))
    veri = json.dumps(secenek, ensure_ascii=False).replace("<", "\\u003c")
    return (f'<form class="mh-bul" role="search" data-mahalle=\'{E(veri)}\'><label for="mh-q">Mahalleni bul</label>'
            f'<div><input id="mh-q" list="mh-liste" placeholder="Ör. Gaysar, Kelekçi, Yeşilyuva" autocomplete="off" enterkeyhint="go">'
            f'<button type="submit" class="btn">Git</button></div><datalist id="mh-liste">{ops}</datalist><p class="mh-bul-not" hidden></p></form>')


def map_legend():
    n_var = len({p["name"] for p in SABIT["pins"] if p["href"]})
    n_yok = sum(1 for p in SABIT["pins"] if not p["href"])
    return (f'<p class="map-lejant"><span><i class="lj lj-var"></i>Görüşme yapılan mahalle ({n_var})</span>'
            f'<span><i class="lj lj-yok"></i>Görüşme yapılmayan mahalle ({n_yok}) · dokunun, siz anlatın</span></p>'
            f'<p class="map-sayim">{MAP_SAYIM}</p>')


def _kok(v):
    return re.sub(r"\s*\(.*\)", "", v).strip()


def mahalleler():
    """Görüşme yapılan her yer için: ad, adres, görüşmeler, harita konumu."""
    ivs = {i["slug"]: i for i in SABIT["interviews"]}
    out = []
    for v in SABIT["villages"]:
        if not v["href"]:
            continue
        ilk = ivs[v["href"].strip("/").split("/")[-1]]
        grup = [i for i in SABIT["interviews"] if _kok(i["village"]) == _kok(ilk["village"])]
        pin = next((p for p in SABIT["pins"] if p["href"] == v["href"]), None)
        out.append({"ad": v["name"], "slug": slugify(v["name"]), "ivs": grup, "pin": pin})
    return out



def _nk(x):
    return re.sub(r"[^a-z]", "", x.replace("İ", "i").replace("I", "ı").lower().translate(str.maketrans("çğıöşüâî", "cgiosuai")))


_SEH_ALIAS = {"kayser": "Yeşilyuva (Gaysar)", "yesilyuvakayser": "Yeşilyuva (Gaysar)", "yesilyuva": "Yeşilyuva (Gaysar)",
              "dodurgalar": "Dodurga", "karahoyuk": "Karahüyük", "ucari": "Ucarı"}


def _koy_sehitleri():
    d = J("sehitler.json"); h = d["h"]; K, I = h.index("MAHALLE - KÖY"), h.index("İLÇE")
    pn = {_nk(p["name"]): p["name"] for p in SABIT["pins"]}
    out = {}
    for r in d["r"]:
        if r[I] != "ACIPAYAM":
            continue
        v = re.sub(r"\s*B\.$", "", r[K]).strip()
        p = pn.get(_nk(v)) or _SEH_ALIAS.get(_nk(v))
        if p:
            out.setdefault(p, []).append({k: (r[h.index(k)] if r[h.index(k)] != "-" else "") for k in ("AD SOYAD", "BABA ADI", "HARP", "ŞEHADET TARİHİ", "ŞEHADET YERİ")} | {"koy": v})
    return out


def _koy_kitaplari():
    out = {}
    for p in SABIT["pins"]:
        if p["name"] in ("Gümüş", "Kurtlar"):
            continue
        ns = [re.sub(r"\s*\(.*\)", "", p["name"]).strip()] + (["Gaysar"] if "Gaysar" in p["name"] else []) + (["Uçarı"] if p["name"] == "Ucarı" else [])
        pat = re.compile(r"(?<![\wçğıöşüÇĞİÖŞÜ])(" + "|".join(map(re.escape, ns)) + r")(?=[’'\s,.;:)!?]|$)")
        for bk in BOOKS:
            if bk.get("soon") or not bk.get("data"):
                continue
            for i, c in enumerate(bk["data"]["chapters"]):
                if c.get("interview") and p["href"] and c["interview"]["slug"] in p["href"]:
                    continue
                t = " ".join(re.sub("<[^>]+>", " ", str(x.get("h", ""))) for x in c["blocks"])
                n = len(pat.findall(t))
                if n:
                    out.setdefault(p["name"], []).append((n, bk, i, c))
    for k in out:
        out[k].sort(key=lambda x: -x[0])
    return out


KOY_SEH = None
ED_KOY = json.loads((DATA / "eskidenizli-koyler.json").read_text(encoding="utf-8")) if (DATA / "eskidenizli-koyler.json").exists() else {}
KOY_KIT = None


def koy_ekleri(pin_ad):
    global KOY_SEH, KOY_KIT
    if KOY_SEH is None:
        KOY_SEH, KOY_KIT = _koy_sehitleri(), _koy_kitaplari()
    from urllib.parse import quote
    html_ = ""
    kit = KOY_KIT.get(pin_ad, [])
    if kit:
        li = "".join(f'<li><a href="{chapter_url(bk, i, c)}"><b>{E(tr_title(c["title"]))}</b><span>{E(bk["title"])}</span></a></li>' for n, bk, i, c in kit[:8])
        html_ += f'<section class="mh-ek"><h2>Kitaplarda {E(pin_ad)}</h2><p class="mh-ek-not">Bu köyün adının geçtiği bölümler.</p><ul class="mh-kit">{li}</ul></section>'
    ed = ED_KOY.get(pin_ad, [])
    if ed:
        li = "".join(f'<li><a href="https://eskidenizli.com/foto/{no}/" rel="noopener"><img src="https://eskidenizli.com/medya/k/{fid}.webp" alt="{E(a[:120])}" loading="lazy">'
                     f'<span>{E(a[:90] + ("…" if len(a) > 90 else ""))}</span></a></li>' for no, fid, a in ed[:8])
        html_ += (f'<section class="mh-ek"><h2>Eski Denizli arşivinde {E(pin_ad)} <small>({len(ed)})</small></h2>'
                  f'<p class="mh-ek-not">Eski Denizli fotoğraf arşivinde açıklamasında bu köyün adı geçen fotoğraflar.</p><ul class="mh-ed">{li}</ul>'
                  f'<p class="links-row"><a href="https://eskidenizli.com/ara/?q={quote(pin_ad)}" rel="noopener">eskidenizli.com’da ara →</a></p></section>')
    seh = KOY_SEH.get(pin_ad, [])
    if seh:
        li = "".join(f'<li><b>{E(x["AD SOYAD"].title())}</b><span>{("Baba adı: " + E(x["BABA ADI"].title()) + " · ") if x["BABA ADI"] else ""}{E(x["HARP"])}{(" · " + E(x["ŞEHADET TARİHİ"])) if x["ŞEHADET TARİHİ"] else ""}</span></li>' for x in seh[:24])
        q = seh[0]["koy"]
        html_ += (f'<section class="mh-ek"><h2>Bu köyden şehitlerimiz <small>({len(seh)})</small></h2><p class="mh-ek-not">1853–1928 savaşlarında şehit olan ve kaydında bu köyün adı geçen askerlerimiz. Kaynak: MSB Şehit Bilgi Kapısı.</p>'
                  f'<ul class="mh-seh">{li}</ul><p class="links-row"><a href="/sehit-bilgi-kapisi/?q={quote(q)}">Bütün kayıtlar ve ayrıntılar →</a></p></section>')
    return html_

def build_mahalleler():
    ms = mahalleler()
    b = bana
    vids = {"Alaattin": ["tkt3x3Ekrq0"], "Eskiköy": ["q4WJcFYq-Bo", "pJVlcCIfNic"]}
    hv = {v["id"]: v["title"] for v in HOME["videos"]}
    for n, m in enumerate(ms):
        harita = (f'<div class="mh-harita"><img src="{MAP_IMG}" alt="Acıpayam haritasında {E(m["ad"])}" width="{MAP_W}" height="{MAP_H}" loading="lazy">'
                  + (f'<span class="mh-pin" style="{pin_pos(m["pin"])}"></span>' if m["pin"] else "") + "</div>")
        gor = "".join(
            f'<li><a href="/sabit/{i["slug"]}/"><b>{E(i["title"])}</b><span>{E(i["people"])}</span>'
            f'<span class="mh-oku"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>Görüşmeyi oku ve izle</span></a></li>' for i in m["ivs"])
        vv = "".join(f"<li>{yt(x, hv.get(x, ''))}</li>" for x in vids.get(_kok(m["ivs"][0]["village"]).split(" /")[0], []) if x in hv)
        onceki, sonraki = ms[n - 1], ms[(n + 1) % len(ms)]
        body = page_hero(f"Bana Köyünü Anlat · Mahalle", m["ad"], f"Sabit Kızılhan’ın {m['ad']} için derlediği {len(m['ivs'])} görüşme" if len(m["ivs"]) > 1 else f"Sabit Kızılhan’ın {m['ad']} görüşmesi") + f"""<div class="page-body mh">
  <div class="mh-ust">{harita}
    <div><p class="mh-bas">Sabit Kızılhan’ın sözlü tarih görüşme{"leri" if len(m["ivs"]) > 1 else "si"}</p><ul class="mh-list">{gor}</ul>
    <div class="mh-cagri"><p><b>{E(m["ad"])} için anlatacaklarınız var mı?</b> Bir hatıra, eski bir fotoğraf, bir türkü… WhatsApp’tan gönderin, buraya ekleyelim.</p>
      <a class="btn btn-wa koy-wa" href="{WA_URL}" target="_blank" rel="noopener">{WA_IC}<span>WhatsApp’tan yazın</span></a></div></div>
  </div>
  {f'<h2>Videolar</h2><ul class="videos">{vv}</ul>' if vv else ""}
  {okurlardan(m["slug"])}
  {koy_ekleri(m["pin"]["name"]) if m["pin"] else ""}
  <nav class="pager" aria-label="Mahalleler arasında gezin"><a class="pager-prev" href="/mahalle/{onceki["slug"]}/"><small>Önceki mahalle</small>{E(onceki["ad"])}</a>
    <a class="pager-next" href="/mahalle/{sonraki["slug"]}/"><small>Sonraki mahalle</small>{E(sonraki["ad"])}</a></nav>
  <p class="links-row"><a href="/sabit/#koyler">Bütün mahalleler</a><a href="/#koyler">Köy haritası</a></p>
</div>"""
        write(f"/mahalle/{m['slug']}/", layout(f"/mahalle/{m['slug']}/", f"{m['ad']} · Bana Köyünü Anlat", body,
              desc=f"Acıpayam {m['ad']}: Sabit Kızılhan’ın sözlü tarih görüşmeleri, metin ve video.", style=f"--book:{b['color']}"))
    return len(ms)


def _xy(p):
    xy = MAP_XY.get(_PIN_AD.get(p["name"], p["name"]))
    return xy


def build_pasif_mahalleler():
    aktif = mahalleler()
    akt_xy = [(m, _xy(m["pin"])) for m in aktif if m["pin"] and _xy(m["pin"])]
    pasif = sorted([p for p in SABIT["pins"] if not p["href"]], key=lambda p: p["name"])
    for n, p in enumerate(pasif):
        ad = p["name"]; slug = slugify(ad); xy = _xy(p)
        yakin = sorted(akt_xy, key=lambda t: (t[1][0] - xy[0]) ** 2 + (t[1][1] - xy[1]) ** 2)[:3] if xy else []
        yk = "".join(f'<li><a href="/mahalle/{m["slug"]}/"><b>{E(m["ad"])}</b><span>{E(m["ivs"][0]["people"])}</span></a></li>' for m, _ in yakin)
        harita = (f'<div class="mh-harita"><img src="{MAP_IMG}" alt="Acıpayam haritasında {E(ad)}" width="{MAP_W}" height="{MAP_H}" loading="lazy">'
                  f'<span class="mh-pin mh-pin-yok" style="{pin_pos(p)}"></span></div>')
        onceki, sonraki = pasif[n - 1], pasif[(n + 1) % len(pasif)]
        body = page_hero("Bana Köyünü Anlat · Mahalle", ad, "Bu mahallede henüz sözlü tarih görüşmesi yapılmadı.") + f"""<div class="page-body mh">
  <div class="mh-ust">{harita}
    <div><div class="mh-cagri mh-cagri-buyuk"><p class="mh-bas">Bu sayfa sizi bekliyor</p>
      <h2>Köyünüzü siz anlatın</h2>
      <p>{E(ad)} için henüz bir görüşme yok. Köyünüzün hikâyesini, eski fotoğraflarını, türkülerini, büyüklerinizden dinlediklerinizi gönderin; bu sayfa sizin anlattıklarınızla dolsun.</p>
      <p class="koy-not">WhatsApp’tan yazarken mesajın başına “{E(ad)}” yazmanız yeterli.</p>
      <a class="btn btn-wa koy-wa" href="{WA_URL}" target="_blank" rel="noopener">{WA_IC}<span>WhatsApp’tan anlatın</span></a></div>
    {f'<p class="mh-bas" style="margin-top:1.6rem">Yakındaki görüşmeli mahalleler</p><ul class="mh-yakin">{yk}</ul>' if yk else ""}</div>
  </div>
  {okurlardan(slug)}
  {koy_ekleri(p["name"])}
  <nav class="pager" aria-label="Mahalleler arasında gezin"><a class="pager-prev" href="/mahalle/{slugify(onceki["name"])}/"><small>Önceki</small>{E(onceki["name"])}</a>
    <a class="pager-next" href="/mahalle/{slugify(sonraki["name"])}/"><small>Sonraki</small>{E(sonraki["name"])}</a></nav>
  <p class="links-row"><a href="/sabit/#koyler">Bütün mahalleler</a><a href="/#koyler">Köy haritası</a></p>
</div>"""
        write(f"/mahalle/{slug}/", layout(f"/mahalle/{slug}/", f"{ad} · Bana Köyünü Anlat", body,
              desc=f"Acıpayam {ad}: henüz sözlü tarih görüşmesi yok. Köyünüzü siz anlatın.", style=f"--book:{bana['color']}"))
    return len(pasif)

def build_sabit():
    b = bana
    ch = b["data"]["chapters"]
    pins = map_pins()
    chip = lambda v: (f'<li><a href="/mahalle/{slugify(v["name"])}/">{E(v["name"])}</a></li>' if v["href"] else f'<li class="todo"><a href="/mahalle/{slugify(v["name"])}/">{E(v["name"])}</a></li>')
    merkez_gor = [v for v in SABIT["villages"] if v["name"] == "Acıpayam Merkez"]
    MAH = J("mahalleler.json")
    villages = ('<li class="chips-baslik">Merkez mahalleler</li>' + "".join(f'<li><a href="/mahalle/acipayam-merkez/">{E(m)}</a></li>' for m in MAH["merkez"]) +
                "".join(f'<li><a href="/mahalle/{slugify(v["name"])}/">Merkezde yapılan görüşmeler</a></li>' for v in merkez_gor if v["href"]) +
                '<li class="chips-baslik">Kırsal mahalleler <small>(eski köyler)</small></li>' +
                "".join(chip(v) for v in SABIT["villages"] if v["name"] != "Acıpayam Merkez"))
    themes = "".join(f'<li><h3>{E(t["title"])}</h3><p>{E(t["text"])}</p></li>' for t in SABIT["themes"])
    body = f"""{book_hero(b, f'<div><dt>Görüşme</dt><dd>{len(INTERVIEWS)}</dd></div>')}
<section class="sheet"><div class="sheet-in">
  <header class="sec-head"><h2>{E(' '.join(SABIT['map_title']))}</h2><p>Görüşmesi yapılan köyler işaretli. Bir köye dokunun; anlatının metni ve videosu açılır.</p></header>
  {mahalle_bul()}
  <div class="map"><img src="{MAP_IMG}" alt="Acıpayam ve köylerinin haritası" width="{MAP_W}" height="{MAP_H}" loading="lazy">{pins}</div>{map_legend()}
</div></section>
<div class="book-body">
  <section class="contents" id="icindekiler"><h2>İçindekiler</h2>{toc(b)}</section>
  <aside class="book-side">
    <section class="panel"><h2>{E(SABIT['themes_title'])}</h2><ul class="themes">{themes}</ul></section>
    {listen_section(b)}
  </aside>
</div>
<section class="sheet"><div class="sheet-in" id="koyler">
  <header class="sec-head"><h2>{E(SABIT['villages_title'])}</h2><p>{E(SABIT['villages_lead'])}</p></header>
  <ul class="chips">{villages}</ul>
  <p class="links-row"><a href="/sabit/kizilhan/">Görüşmelerin tam dizini</a><a href="/sabit/sozluk/">Yerel ağız ve kültür sözlüğü</a></p>
</div></section>"""
    write("/sabit/", layout("/sabit/", b["title"], body, desc=SABIT["lead"], cls="page-book", style=f"--book:{b['color']}"))

    rows = "".join(
        f'<tr><td>{E(i["no"])}</td><td><a href="/sabit/{i["slug"]}/">{E(i["village"])}</a></td><td>{E(i["people"])}</td></tr>'
        for i in SABIT["interviews"])
    body = page_hero("Bana Köyünü Anlat", SABIT["index_title"], SABIT["index_lead"]) + \
        f'<div class="page-body"><div class="table-wrap"><table class="data"><thead><tr><th scope="col">No</th><th scope="col">Köy</th><th scope="col">Görüşülen</th></tr></thead><tbody>{rows}</tbody></table></div></div>'
    write("/sabit/kizilhan/", layout("/sabit/kizilhan/", "Görüşme dizini", body, style=f"--book:{b['color']}"))

    g = SABIT["glossary"]
    secs = ""
    for s in g["sections"]:
        rows = "".join("<tr>" + "".join(f"<td>{E(c)}</td>" for c in r) + "</tr>" for r in s["rows"])
        head = "".join(f'<th scope="col">{E(x)}</th>' for x in s["head"])
        secs += f'<h2>{E(s["title"])}</h2><div class="table-wrap"><table class="data" data-filterable><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
    body = page_hero("Bana Köyünü Anlat", g["title"], g["lead"]) + f"""<div class="page-body">
  <label class="search"><span>Sözlükte ara</span><input type="search" data-filter placeholder="Örneğin: camız, babıç"></label>{secs}</div>"""
    write("/sabit/sozluk/", layout("/sabit/sozluk/", g["title"], body, style=f"--book:{b['color']}"))

    in_book = {c["interview"]["no"] for c in ch if c.get("interview")}
    for iv in SABIT["interviews"]:
        if iv["no"] in in_book:
            continue
        vid = yt(iv["video"], iv["title"]) if iv.get("video") else ""
        body = f"""<div class="chap-band"><div class="chap-band-in"><a href="/sabit/"><img src="{b['cover']}" alt="" width="40" height="62">Bana Köyünü Anlat</a><span>Kitap dışı görüşme</span></div></div>
<article data-kaynak="acipayam.com" class="reader"><header class="chap-head"><h1>{E(iv['title'])}</h1><p class="chap-lead">{E(iv['subtitle'])}</p>{share_mini()}</header>{vid}
  <div class="text">{fix_yt(iv['html'])}</div>
  {('<section class="chap-extra">' + "".join(fix_yt(x) for x in iv['extra']) + '</section>') if iv['extra'] else ''}
  {ayni_koy(iv)}
  <nav class="pager"><a class="pager-prev" href="/sabit/kizilhan/"><small>Dizin</small>Tüm görüşmeler</a><a class="pager-next" href="/sabit/#koyler"><small>Harita</small>Köylere dön</a></nav>
</article>"""
        write(f"/sabit/{iv['slug']}/", layout(f"/sabit/{iv['slug']}/", iv["title"], body, cls="page-reader", style=f"--book:{b['color']}"))


# ------------------------------------------------------------------ diğer sayfalar

def build_kunye():
    n_iv = len(SABIT["interviews"])
    kit = [b for b in BOOKS if not b.get("soon")]
    body = page_hero("ACIPAYAM.com", "Künye ve kaynaklar", "Bu siteyi kim, neden ve hangi kaynaklarla hazırlıyor.") + f"""<div class="page-body narrow kunye">
  <h2>Yayımlayan</h2>
  <p><b>ACIPAYAM.com</b> · 3 Nisan 2004’te kuruldu. 2004–2014 arasında Acıpayamlıların buluştuğu bir memleket sitesiydi; bugün Acıpayam’ın kitaplarını, sözlü tarihini, fotoğraflarını ve seslerini bir arada tutan bağımsız bir kültür ve hafıza arşividir.</p>
  <p><b>Kurucu ve editör:</b> Mustafa Ünal · <a href="https://mustafaunal.tr">mustafaunal.tr</a></p>
  <p><b>Kardeş site:</b> <a href="https://eskidenizli.com">eskidenizli.com</a>, Denizli’nin 3.000’i aşkın eski fotoğrafıyla topluluk arşivi.</p>
  <p>Sitenin ticari bir amacı yoktur; reklam almaz, üyelik ve ücret istemez. Bütün kitaplar ve kayıtlar ücretsizdir.</p>

  <h2>İçerik ve kaynaklar</h2>
  <ul>
    <li><b>Kitaplar:</b> {len(kit)} kitap, Acıpayam Kültür Yayınları. Metinler yazarların izniyle ve yazarların gözden geçirdiği hâliyle yayımlanır. Sesli kitaplar yapay seslendirmedir.</li>
    <li><b>Bana Köyünü Anlat:</b> Sabit Kızılhan’ın Acıpayam köylerinde yaptığı {n_iv} sözlü tarih görüşmesi. Anlatılanlar anlatıcıların hatıralarıdır; görüşme videoları özgün kayıtlardır.</li>
    <li><b>Denizli şehitleri:</b> T.C. Millî Savunma Bakanlığı <a href="https://www.msb.gov.tr/SehitBilgileri" rel="noopener">Şehit Bilgi Kapısı</a> kayıtları. Adlar ve yer adları arşivdeki özgün yazımıyla korunmuştur.</li>
    <li><b>Köy haritası:</b> Harita Genel Müdürlüğü’nün Denizli il haritasından (1:250.000) yeniden çizilmiştir. Mahalle listesi 2014 büyükşehir düzenlemesine göredir.</li>
    <li><b>Fotoğraflar ve radyo kayıtları:</b> ACIPAYAM.com arşivinden ve okurlarımızın gönderdiklerinden. Gönderenin adı biliniyorsa fotoğrafın altında yazar.</li>
    <li><b>Söyleşiler ve videolar:</b> Memleket Kokusu YouTube kanalından.</li>
  </ul>

  <h2>Düzeltme ve katkı</h2>
  <p>Bir yanlış, eksik ya da tanıdığınız bir fotoğraf mı gördünüz? Köyünüzün hikâyesini mi anlatmak istiyorsunuz? Bize yazın; düzeltmeleri ve katkıları gönderenin adıyla ekliyoruz.</p>
  <p class="actions"><a class="btn btn-wa koy-wa" href="{WA_URL}" target="_blank" rel="noopener">{WA_IC}<span>WhatsApp’tan yazın</span></a><a class="btn btn-line" href="mailto:acipayam.com@gmail.com">acipayam.com@gmail.com</a></p>

  <h2>Kullanım</h2>
  <p>Metinlerden ve fotoğraflardan kısa alıntılar, kaynak olarak ACIPAYAM.com ve yazar adı belirtilerek paylaşılabilir. Kitapların tamamının çoğaltılması ve ticari kullanımı için izin alınız.</p>
</div>"""
    write("/kunye/", layout("/kunye/", "Künye ve kaynaklar · ACIPAYAM.com", body, desc="ACIPAYAM.com’u kim, neden ve hangi kaynaklarla hazırlıyor.", style="--book:#1f3557"))


def okurlardan(slug):
    """data/okurlar.json: {mahalle-slug: [{"ad": "...", "metin": "...", "tarih": "...", "foto": "/img/..."}]}"""
    xs = J("okurlar.json").get(slug, [])
    if not xs:
        return ""
    li = "".join(f'<li>{("<img src=" + chr(34) + E(x["foto"]) + chr(34) + " alt=" + chr(34) + chr(34) + " loading=lazy>") if x.get("foto") else ""}'
                 f'<blockquote>{E(x["metin"])}</blockquote><p class="ok-ad">{E(x["ad"])}{(" · " + E(x["tarih"])) if x.get("tarih") else ""}</p></li>' for x in xs)
    return f'<section class="mh-ek okurlar"><h2>Okurlardan</h2><ul>{li}</ul></section>'

def build_dunu():
    d = J("acipayam-dunu-bugunu.json")
    eps = ""
    for e in d["episodes"]:
        blocks = "".join(
            f'<div class="tc"><a class="tc-time" href="https://www.youtube.com/watch?v={e["video"]}&amp;t={b["t"]}s" rel="noopener" '
            f'aria-label="Videoda {E(b["label"])} anına git">{E(b["label"])}</a><p>{E(b["text"])}</p></div>'
            for b in e["blocks"])
        eps += f"""<section class="episode" id="{E(e['id'])}">
  <p class="chap-num" aria-hidden="true">{E(e['no']).zfill(2)}</p><h2>{E(e['title'])}</h2><p class="lead">{E(e['sub'])}</p>
  {yt(e['video'], e['title'])}
  <details class="transcript"><summary>Konuşmanın yazılı metni</summary><p class="muted">Saatler videonun ilgili anını yeni sekmede açar. Metin videonun sesinden çözümlenmiştir.</p>{blocks}</details>
</section>"""
    note = f'<p class="note-box">{E(d["editor_note"])}</p>' if d["editor_note"] else ""
    body = page_hero(f"Video söyleşi · {len(d['episodes'])} bölüm", d["title"], d["intro"][0] if d["intro"] else "", d["image"]) + \
        f'<div class="page-body narrow">{note}{eps}</div>'
    write("/acipayam-dunu-bugunu/", layout("/acipayam-dunu-bugunu/", d["title"], body, style="--book:#1f3557"))


def radyo_calar(r, pencere=False, otomatik=False):
    """Radyo gibi dinleme: önce cıngıl, sonra kayıtlar karışık sırayla art arda."""
    liste = [{"t": x["title"], "p": x["person"], "f": x["file"]} for x in r["records"]]
    cin = r.get("jingle", {}).get("file", "")
    dugme = ('<p class="rc-dugme"><button type="button" class="btn rc-yuv" data-rc="dur" aria-label="Durdur" title="Durdur"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg></button><button type="button" class="btn btn-line rc-yuv" data-rc="sonraki" aria-label="Sonraki kayıt" title="Sonraki kayıt"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5l8 7-8 7zM12 5l8 7-8 7z"/></svg></button></p></div>' if pencere else
             '<p class="rc-dugme"><button type="button" class="btn" data-rc="dur">❚❚ Durdur</button><button type="button" class="btn btn-line" data-rc="sonraki">Sonraki ►►</button></p></div>')
    return (f'<div class="radyo-canli"{" data-otomatik" if otomatik else ""} data-cingil="{E(cin)}" data-liste="{E(json.dumps(liste, ensure_ascii=False))}">'
            f'<button type="button" class="btn rc-ac" data-rc="ac">► Radyoyu aç</button>'
            f'<div class="rc-panel" hidden><p class="rc-durum"><span class="rc-k">Şimdi çalıyor</span><b class="rc-t"></b><span class="rc-p"></span></p>'
            f'{dugme}'
            f'<p class="rc-not">{len(liste)} kayıt, toplam {radyo_sure(r)}; karışık sırayla, art arda çalar.</p>{"" if pencere else radyo_paylas(len(liste))}</div>')


def radyo_sure(r):
    """Kayıtların toplam süresi: '9 saat 43 dakika'."""
    t = 0
    for x in r["records"]:
        p = [int(v) for v in x["duration"].split(":")]
        t += p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]
    sa, dk = t // 3600, (t % 3600) // 60
    return f"{sa} saat {dk} dakika" if sa else f"{dk} dakika"


def radyo_gorsel():
    """Radyo görseli: tıklayınca eski sitedeki gibi ayrı küçük pencerede (popup) radyo açılır."""
    return (f'<a class="radyo-afis" href="/radyo-calar/" target="acipayam-radyo" data-radyo-popup>'
            f'<img src="/img/radyo/radyo-guvercin.webp?v=2" alt="Radyo ACIPAYAM.com · Memleket Kokusu, 2004’ten beri · Nostalji arşivi" width="553" height="304" loading="lazy">'
            f'<span class="ra-dugme">► Radyoyu dinle</span></a>')


def radyo_afis(r, gorsel=True):
    return ((radyo_gorsel() if gorsel else "") +
            f'<p class="ra-not">{len(r["records"])} eski yayın kaydı ({radyo_sure(r)}) ayrı bir pencerede, radyo gibi art arda çalar. Siteyi gezerken de dinlemeye devam edebilirsiniz.</p>'
            f'{radyo_paylas(len(r["records"]))}')


def build_radyo_calar():
    """Popup pencere: görsel (çalarken güvercin kanat çırpar) ve çalar."""
    r = J("radyo.json")
    html = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Radyo ACIPAYAM.com</title><meta name="robots" content="noindex">
<link rel="icon" href="/img/favicon.svg?v=3" type="image/svg+xml">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Overpass:wght@400..800&family=Newsreader:ital,opsz,wght@0,6..72,400..600;1,6..72,400..500&display=swap">
<link rel="stylesheet" href="/assets/site.css?v={ASSET_V}"></head>
<body class="radyo-popup"><a class="rp-don" id="rp-don" href="/" target="acipayam-site"><span aria-hidden="true">‹</span> Siteye dön <small>radyo çalmaya devam eder</small></a><main class="rp-govde">
<div class="rp-oynat"><div class="rp-marka"><svg class="rpm-gok" viewBox="0 0 600 180" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><g fill="#fff"><circle cx="474" cy="99" r="1.1" opacity="0.3"/><circle cx="190" cy="5" r="1.1" opacity="0.8"/><circle cx="474" cy="24" r="1.1" opacity="0.8"/><circle cx="41" cy="101" r="0.8" opacity="0.8"/><circle cx="462" cy="112" r="0.8" opacity="0.3"/><circle cx="243" cy="17" r="0.8" opacity="0.3"/><circle cx="518" cy="20" r="1.5" opacity="0.5"/><circle cx="104" cy="78" r="0.8" opacity="0.8"/><circle cx="229" cy="111" r="0.8" opacity="0.5"/><circle cx="214" cy="105" r="1.1" opacity="0.5"/><circle cx="44" cy="55" r="1.5" opacity="0.3"/><circle cx="421" cy="18" r="1.1" opacity="0.5"/><circle cx="142" cy="10" r="0.8" opacity="0.5"/><circle cx="114" cy="4" r="0.8" opacity="0.8"/><circle cx="202" cy="55" r="1.1" opacity="0.3"/><circle cx="85" cy="38" r="1.5" opacity="0.3"/><circle cx="512" cy="25" r="1.5" opacity="0.5"/><circle cx="550" cy="54" r="1.1" opacity="0.3"/><circle cx="407" cy="53" r="1.5" opacity="0.3"/><circle cx="593" cy="41" r="0.8" opacity="0.8"/><circle cx="42" cy="17" r="1.1" opacity="0.8"/><circle cx="152" cy="72" r="1.5" opacity="0.8"/><circle cx="35" cy="35" r="1.5" opacity="0.5"/><circle cx="242" cy="45" r="1.5" opacity="0.8"/><circle cx="44" cy="97" r="1.5" opacity="0.8"/><circle cx="578" cy="26" r="1.1" opacity="0.3"/><circle cx="598" cy="97" r="1.1" opacity="0.3"/><circle cx="411" cy="54" r="1.5" opacity="0.8"/><circle cx="18" cy="101" r="1.5" opacity="0.5"/><circle cx="0" cy="114" r="0.8" opacity="0.3"/><circle cx="227" cy="117" r="1.1" opacity="0.5"/><circle cx="90" cy="82" r="1.5" opacity="0.5"/><circle cx="105" cy="136" r="0.8" opacity="0.3"/><circle cx="390" cy="147" r="1.1" opacity="0.5"/><circle cx="354" cy="67" r="1.5" opacity="0.8"/><circle cx="67" cy="112" r="1.5" opacity="0.3"/><circle cx="98" cy="106" r="1.5" opacity="0.5"/><circle cx="573" cy="98" r="0.8" opacity="0.8"/><circle cx="297" cy="47" r="1.5" opacity="0.5"/><circle cx="30" cy="16" r="0.8" opacity="0.5"/></g></svg><svg class="rpm-dag" viewBox="0 0 1200 160" preserveAspectRatio="none" aria-hidden="true"><path d="M0 160 L0 118 L60 108 L130 112 L210 92 L280 98 L350 74 L410 80 L470 52 L520 60 L560 38 L600 46 L640 30 L690 44 L740 40 L790 58 L850 54 L910 72 L980 68 L1050 88 L1120 84 L1200 100 L1200 160Z" fill="#1b2c42"/><path d="M520 60 L560 38 L600 46 L640 30 L690 44 L740 40 L760 47 L720 49 L690 52 L655 41 L630 46 L600 54 L570 47 L540 62Z" fill="rgba(232,238,245,.55)"/><path d="M0 160 L0 136 L140 124 L260 132 L380 116 L500 126 L620 112 L760 124 L880 110 L1010 126 L1120 118 L1200 128 L1200 160Z" fill="#1b2a3b"/></svg><div class="rpm-ic"><span class="rpm-cicek">{MARK_LOGO}</span><span class="rpm-y"><b>Radyo ACIPAYAM<span>.com</span></b><small>Memleketimin Kokusu · Nostalji arşivi</small></span></div></div>
{radyo_calar(r, pencere=True, otomatik=True)}</div>
<section class="rp-sohbet ms" aria-labelledby="rps-b">
<div class="ms-ust"><h2 id="rps-b">Mini Sohbet <small id="ms-sayi">Dinleyenlerden selamlar</small></h2>
<button type="button" class="ms-dur" id="ms-dur" aria-pressed="false" title="Kaymayı durdur / başlat"><svg viewBox="0 0 24 24" aria-hidden="true"><path class="i-dur" d="M8 5v14M16 5v14"/><path class="i-oy" d="M8 5l11 7-11 7z"/></svg><span>Durdur</span></button></div>
<div class="ms-akis" id="ms-akis" tabindex="0" aria-label="Mesajlar"><ul class="ms-liste" id="chat-list" aria-live="polite"><li class="ms-bilgi">Mesajlar getiriliyor…</li></ul></div>
<form class="ms-yaz" id="chat-form" autocomplete="off">
  <div class="ms-kim" id="ms-kim" hidden><span id="ms-kim-ad"></span><button type="button" id="ms-degis">Değiştir</button></div>
  <div class="ms-kimlik" id="ms-kimlik">
    <input name="name" maxlength="32" required autocomplete="nickname" placeholder="Adınız veya rumuz" aria-label="Adınız veya rumuz">
    <input name="hometown" maxlength="40" placeholder="Köy / memleket" aria-label="Köy veya memleket">
  </div>
  <div class="ms-satir">
    <textarea name="message" maxlength="250" required rows="1" placeholder="Bir selam yazın…" aria-label="Mesajınız"></textarea>
    <button class="ms-gonder" type="submit" aria-label="Gönder" title="Gönder"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12l16-8-6 16-2.5-6.5z"/><path d="M11.5 13.5L20 4"/></svg></button>
  </div>
  <input class="hp" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
  <p class="ms-alt"><span id="chat-status" role="status"></span><span class="ms-not">Herkese açık görünür; telefon ve kişisel bilgi yazmayın.</span></p>
</form></section>
</main><script src="/assets/site.js?v={ASSET_V}" defer></script></body></html>"""
    write("/radyo-calar/", html)


def radyo_paylas(n):
    """Radyo bölümünü paylaş: her zaman radyo arşivi adresini paylaşır."""
    from urllib.parse import quote
    url = ORIGIN + "/radyo-arsivi/"
    t = quote(f"Radyo ACIPAYAM.com: 2000’li yıllardan {n} eski radyo kaydı. Radyo gibi dinleyin:")
    u = quote(url, safe="")
    return (f'<p class="rc-paylas"><span>Radyoyu paylaşın:</span>'
            f'<a href="https://wa.me/?text={t}%20{u}" target="_blank" rel="noopener">WhatsApp</a>'
            f'<a href="https://www.facebook.com/sharer/sharer.php?u={u}" target="_blank" rel="noopener">Facebook</a>'
            f'<a href="https://x.com/intent/post?text={t}&url={u}" target="_blank" rel="noopener">X</a>'
            f'<button type="button" data-kopya="{url}">Bağlantıyı kopyala</button></p>')


def build_videolar():
    """Ana sayfadaki video arşivinin tamamını tek sayfada göster."""
    videos = HOME["videos"]
    items = "".join(f'<li id="video-{E(v["id"])}">{yt(v["id"], v["title"])}</li>' for v in videos)
    body = (page_hero(f"Görüntü arşivi · {len(videos)} video", "Videolar",
                      "ACIPAYAM.com arşivinden eski videolar, etkinlikler, müzik ve memleket görüntüleri.")
            + '<div class="page-body video-arsivi"><label class="search"><span>Videolarda ara</span>'
              '<input type="search" data-filter-list="#video-listesi" placeholder="Video başlığı, yer, yıl…"></label>'
            + f'<ul class="videos" id="video-listesi">{items}</ul>'
              '<p class="blok-links"><a class="btn btn-line" href="https://www.youtube.com/@memleketkokusu" rel="noopener">Memleket Kokusu YouTube kanalı</a></p>'
              '</div>')
    write("/videolar/", layout("/videolar/", "Videolar", body,
                              desc=f"ACIPAYAM.com görüntü arşivinden {len(videos)} video bir arada.", style="--book:#1f3557"))


def build_radyo():
    from urllib.parse import quote
    r = J("radyo.json")
    ids = set()
    def kimlik(t):
        b, k, i = slugify(t), slugify(t), 2
        while k in ids: k, i = f"{b}-{i}", i + 1
        ids.add(k)
        return k
    def kayit(i, x):
        k = kimlik(x["title"])
        kim = f'<p>{E(x["person"])}</p>' if x["person"] else ""
        return (f'<li class="rec" id="{k}"><span class="rec-n">{i + 1:02d}</span><div><h2>{E(x["title"])}</h2>{kim}'
                f'<audio controls preload="none" src="{E(x["file"])}"></audio>'
                f'<p class="rec-pay"><a href="https://wa.me/?text={quote(x["title"] + " · Radyo ACIPAYAM.com arşivi " + ORIGIN + "/radyo-arsivi/#" + k)}" target="_blank" rel="noopener">WhatsApp’ta paylaş</a>'
                f'<button type="button" data-kopya="{ORIGIN}/radyo-arsivi/#{k}">Bağlantıyı kopyala</button></p></div><time>{E(x["duration"])}</time></li>')
    items = "".join(kayit(i, x) for i, x in enumerate(r["records"]))
    cin = r.get("jingle")
    cingil = (f'<div class="cingil"><p><b>Radyonun cıngılı</b> · {E(cin["duration"])}</p>'
              f'<audio controls preload="none" src="{E(cin["file"])}"></audio></div>') if cin else ""
    ads = r.get("ads") or []
    reklam = (f'<section class="radyo-reklam" aria-labelledby="reklam-b"><h2 id="reklam-b">Yayın aralarından: reklamlar</h2>'
              f'<ol class="records">{"".join(kayit(i, x) for i, x in enumerate(ads))}</ol></section>') if ads else ""
    pk = r.get("plak")
    plak = (f'<section class="radyo-plak" aria-labelledby="plak-b"><h2 id="plak-b">{E(pk["baslik"])}</h2><p>{E(pk["giris"])}</p><ul>'
            + "".join(f'<li><b>{E(x["ad"])}</b><span>{E(x["kim"])}</span><small>{E(x["bilgi"])}'
                      + (f' <a href="{E(x["link"])}" rel="noopener" target="_blank">{E(x.get("linkyazi", "Arşivde dinleyin →"))}</a>' if x.get("link") else "") + '</small>'
                      + ((f'<details class="plak-parca"><summary>Parça listesi ({len(x["parcalar"])})</summary><ol>' + "".join(f'<li>{E(t)}</li>' for t in x["parcalar"]) + '</ol></details>') if x.get("parcalar") else "") + '</li>'
                      for x in pk["liste"]) + '</ul>'
            + ((f'<h3>Fransa’daki ses arşivinde dinlenebilecek kayıtlar</h3><ul class="plak-cnrs">' + "".join(
                f'<li><a href="{E(x["link"])}" rel="noopener" target="_blank">{E(x["ad"])}</a><small>{E(x["yil"])}</small></li>' for x in pk["cnrs"]) + '</ul>') if pk.get("cnrs") else "")
            + '</section>') if pk else ""
    intro = " ".join(r["intro"]).replace("{n}", str(len(r["records"]))).replace("ses kaydı", f"ses kaydı (toplam {radyo_sure(r)})", 1)
    body = page_hero(r["eyebrow"], r["title"], intro) + f"""<div class="page-body narrow">
  {radyo_afis(r)}
  <label class="search"><span>Kayıtlarda ara</span><input type="search" data-filter-list="#kayitlar" placeholder="Şiir, türkü, isim…"></label>
  <ol class="records" id="kayitlar">{items}</ol>
  {plak}
  {reklam}</div>"""
    write("/radyo-arsivi/", layout("/radyo-arsivi/", r["title"], body, desc=f"Radyo ACIPAYAM.com: 2000’li yıllardan {len(r['records'])} eski radyo kaydı. Şiirler, türküler, Toprağın Sesi. Radyo gibi art arda dinleyin.", style="--book:#172a45"))


def build_foto():
    """Four archive families; only album covers at each catalog level."""
    base = "/fotograflar/"
    f = J("fotograflar.json")
    ed = J("eskidenizli-acipayam.json") if (DATA / "eskidenizli-acipayam.json").exists() else None
    ED_URL = "https://eskidenizli.com"
    MU_URL = "https://mustafaunal.tr/objektifimden/"
    personal = [['acipayam-ve-cevresinden-fotograflar', 'Acıpayam ve çevresinden fotoğraflar', 530, 'https://mustafaunal.tr/objektifimden/buyuk/105005839558267.webp'], ['sanaldan-gercege-bulusmasi-2007', 'Sanaldan Gerçeğe Buluşması · 2007', 384, 'https://mustafaunal.tr/objektifimden/buyuk/845477412177769.jpg'], ['sanaldan-gercege-bulusmasi-2010', 'Sanaldan Gerçeğe Buluşması · 2010', 90, 'https://mustafaunal.tr/objektifimden/buyuk/104714069587444.webp'], ['31-mart-etkinligi-dodurga-acipayam', '31 Mart etkinliği Dodurga / Acıpayam', 84, 'https://mustafaunal.tr/objektifimden/buyuk/510342592357921.webp'], ['anadolu-direniyor-acipayam-sali-pazari', 'Anadolu Direniyor: Acıpayam Salı Pazarı', 35, 'https://mustafaunal.tr/objektifimden/buyuk/2256017037790459.jpg'], ['kelekci-deki-yagmur-duasindan-05-05-2013', "Kelekçi'deki yağmur duasından- 05.05.2013", 75, 'https://mustafaunal.tr/objektifimden/buyuk/524977597561087.webp'], ['kelekci-yagmur-ve-sukur-duasi-05-05-2019', 'Kelekçi yağmur ve şükür duası 05.05.2019', 44, 'https://mustafaunal.tr/objektifimden/buyuk/2326655090726653.jpg'], ['guney-koyu-ve-sogut-yaylasi-2018', 'Güney Köyü ve Söğüt Yaylası · 2018', 130, 'https://mustafaunal.tr/objektifimden/buyuk/1818670878191746.jpg'], ['acipayam-benlik-te-dugun', 'Acıpayam Benlik’te Düğün', 1, 'https://mustafaunal.tr/objektifimden/buyuk/955199341205575.webp'], ['dalaman-cayinin-izinde', 'Dalaman Çayı’nın İzinde', 153, 'https://mustafaunal.tr/objektifimden/buyuk/3325149144210571.jpg']]
    personal_path = base + "mustafa-unal/"
    ed_path = base + "eski-denizli/"
    today_path = base + "bugunun-acipayami/"
    member_path = base + "uye-arsivi/"

    # Scoped catalog styles reuse the website's existing theme variables and album card system.
    catalog_css = """<style>
    .arsiv-katalog .uye-kartlar{align-items:stretch}
    .arsiv-katalog .uye-kartlar>li{min-width:0;display:flex;scroll-margin-top:6rem}
    .arsiv-katalog .uye-kart{width:100%;display:flex;flex-direction:column}
    .arsiv-katalog .uye-kart-yazi{display:grid;gap:.35rem;flex:1;padding:.85rem}
    .arsiv-katalog .uye-kart-yazi strong{font-size:1.04rem;line-height:1.35}
    .arsiv-katalog .uye-kart-yazi>span{font-size:.86rem;white-space:normal}
    .arsiv-katalog .arsiv-ac{font-weight:700;color:var(--vurgu)}
    .arsiv-katalog .arsiv-sayi{font-weight:700;color:var(--murekkep)}
    .arsiv-katalog .arsiv-ust{display:flex;align-items:center;flex-wrap:wrap;gap:.45rem;margin:0 0 1.1rem}
    .arsiv-katalog .arsiv-ust a{text-decoration:underline;text-underline-offset:.2em}
    .arsiv-katalog .arsiv-kapaklar{grid-template-columns:repeat(4,minmax(0,1fr))}
    @media(max-width:900px){.arsiv-katalog .arsiv-kapaklar{grid-template-columns:repeat(2,minmax(0,1fr))}}
    @media(max-width:420px){.arsiv-katalog .uye-kart-yazi{padding:.65rem}.arsiv-katalog .uye-kart-yazi strong{font-size:.92rem}}
    </style>"""

    def number(n):
        return f"{n:,}".replace(",", ".")

    def card(title, href, cover, count, note="", key=""):
        idattr = f' id="{E(key)}"' if key else ""
        pic = f'<img src="{E(cover)}" alt="" loading="lazy" decoding="async">' if cover else ""
        return (f'<li{idattr}><a class="uye-kart" href="{E(href)}" rel="noopener">'
                f'<span class="uye-kapak">{pic}</span><span class="uye-kart-yazi">'
                f'<strong>{E(title)}</strong><span class="arsiv-sayi">{E(count)}</span>'
                + (f'<span>{E(note)}</span>' if note else "") +
                '<span class="arsiv-ac">Aç →</span></span></a></li>')

    def nav(parent=None):
        links = f'<a href="{base}">Tüm arşivler</a>'
        if parent:
            links += f'<span aria-hidden="true">›</span><a href="{E(parent[0])}">{E(parent[1])}</a>'
        return f'<nav class="arsiv-ust" aria-label="Arşiv gezinme">{links}</nav>'

    def page(path, kicker, title, lead, inner, parent=None):
        body = page_hero(kicker, title, lead) + catalog_css + '<div class="page-body arsiv-katalog">' + nav(parent) + inner + '</div>'
        write(path, layout(path, title, body, desc=lead, style="--book:#1f3557"))

    def grid(cards, root=False):
        return '<ul class="uye-kartlar' + (' arsiv-kapaklar' if root else '') + '">' + "".join(cards) + '</ul>'

    categories = []
    total_albums = 0

    # One catalog for the old member submissions, using the current visibility settings.
    if (DATA / "uye-arsivi.json").is_file():
        archive = J("uye-arsivi.json")
        state, source, _, _, _ = album_state(DATA, archive)
        active = [(a["group"], a["id"], [source[i] for i in a["ids"]]) for a in state if a["ids"] and not a.get("deleted") and a["id"]!=0]
        member_count = sum(len(rows) for _,_,rows in active)
        if active:
            first = active[0][2]
            cover = next((row for row in first if row[0] == 310), first[0])
            cover = "/img/uye-arsivi/onizleme/" + cover[2]
        else:
            cover = ""
        categories.append(card("Acıpayam.com Üye Fotoğraf Arşivi", member_path, cover,
                               f"{len(active)} albüm · {number(member_count)} fotoğraf",
                               "2004–2014 · Üye gönderileri", "uye-fotograf-arsivi"))
        total_albums += len(active)

    # The personal album links and cover photos come from Mustafa Ünal’s public album index.
    personal_cards = []
    for key,name,count,cover in personal:
        personal_cards.append(card(name, MU_URL+"#"+key, cover, f"{number(count)} fotoğraf", "mustafaunal.tr"))
    personal_count = sum(x[2] for x in personal)
    categories.append(card("Mustafa Ünal’ın Fotoğraf Arşivi", personal_path, personal[0][3],
                           f"{len(personal)} albüm · {number(personal_count)} fotoğraf",
                           "Köyler, doğa, insanlar ve etkinlikler", "mustafa-unal-arsivi"))
    total_albums += len(personal)
    page(personal_path, "Fotoğraf arşivleri", "Mustafa Ünal’ın arşivinden Acıpayam",
         f"{len(personal)} albüm · {number(personal_count)} fotoğraf · Albümler mustafaunal.tr’de açılır.",
         grid(personal_cards))

    def edcover(x):
        return f'{ED_URL}/medya/k/{x["id"]}.webp'

    def edli(x):
        acik = E(" ".join(x["a"].split())) if x["a"] else "<i>Açıklama bekleniyor</i>"
        return (f'<li><button type="button" class="zoom" data-full="{ED_URL}/medya/b/{x["id"]}.jpg" data-label="Eski Denizli No. {x["no"]}{(" · " + E(x["a"][:140])) if x["a"] else ""}" aria-label="Fotoğraf {x["no"]}: büyüt">'
                f'<img src="{edcover(x)}" alt="{E(x["a"][:140]) or "Eski Acıpayam fotoğrafı"}" loading="lazy"><span class="eski-no">No. {x["no"]}</span></button>'
                f'<p class="eski-acik">{acik}</p><p class="ed-git"><a href="{ED_URL}/foto/{x["no"]}/" rel="noopener">eskidenizli.com’da aç →</a></p></li>')

    if ed:
        member_captions = {
            1978: "Acıpayam’da bir ilkokul sınıfı",
            1979: "Çamların önünde okul fotoğrafı",
            1980: "Çayın üstündeki ahşap köprü",
            1981: "Salleri Köyü İlkokulu, 4. sınıf · 1985",
            1982: "Salleri Köyü İlkokulu · 1965",
            1983: "Açık havada yer sofrası",
            1984: "Kerpiç evin önünde toplu fotoğraf",
            1985: "Açık alanda toplanan kalabalık",
            1986: "Köy meydanında ağacın gölgesinde",
        }
        member_rows = [dict(x,a=member_captions[int(x["no"])]) for x in ed["album"] if int(x["no"]) in member_captions]
        album_rows = [x for x in ed["album"] if int(x["no"]) not in member_captions]
        subalbums = [
            ("acipayam-cameli","Acıpayam ve Çameli",album_rows,"fotoğraf"),
            ("uye-arsivi","Acıpayam.com üye arşivinden",member_rows,"fotoğraf"),
            ("diger-albumler","Diğer albümlerden Acıpayam",ed["ote"],"fotoğraf"),
            ("devlet-arsivi","Devlet arşivinden Acıpayam",ed["belge"],"belge")
        ]
        ed_cards = []
        for slug,title,rows,kind in subalbums:
            if not rows:
                continue
            path = ed_path + slug + "/"
            ed_cards.append(card(title,path,edcover(rows[0]),f"{len(rows)} {kind}"))
            if kind == "belge":
                content = '<ul class="ed-belge">' + "".join(
                    f'<li><a href="{ED_URL}/foto/{x["no"]}/" rel="noopener"><img src="{edcover(x)}" alt="" loading="lazy"><span>{E(x["a"])}</span></a></li>' for x in rows) + '</ul>'
            else:
                content = f'<ol class="eski-grid" data-zoom-group>{"".join(edli(x) for x in rows)}</ol>'
            page(path, "Eski Denizli arşivinden Acıpayam", title, f"{len(rows)} {kind} · Kaynak: eskidenizli.com",
                 content, (ed_path,"Eski Denizli arşivi"))
        ed_count = len(ed["album"])+len(ed["ote"])
        ed_docs = len(ed["belge"])
        ed_details = f"{number(ed_count)} fotoğraf · {ed_docs} belge"
        categories.append(card("Eski Denizli Arşivinden Acıpayam",ed_path,edcover(ed["album"][0]),
                               f"{len(ed_cards)} alt albüm",
                               ed_details, "eski-denizli"))
        total_albums += len(ed_cards)
        page(ed_path,"Fotoğraf arşivleri","Eski Denizli arşivinden Acıpayam",
             f"{len(ed_cards)} alt albüm · {ed_details} · Kaynak: eskidenizli.com",
             grid(ed_cards))

    # Contemporary gallery, retained as its own album.
    photos = f["photos"]
    today_name="Bugünün Acıpayam’ı"
    if (DATA / "uye-arsivi.json").is_file():
        today=next(a for a in state if a["id"]==0)
        today_name=today["name"]
        photos=[x for x in photos if local_photo_id(x["src"]) in today["ids"] and not today.get("deleted")]
    items = "".join(
        f'<li><button type="button" class="zoom" data-full="{x["src"]}" data-label="{E(x["title"])} · {E(x["place"])}" '
        f'aria-label="{E(x["title"])}: büyüt"><img src="{x["src"]}" alt="{E(x["title"])}, {E(x["place"])}" width="{x["w"]}" height="{x["h"]}" loading="lazy">'
        f'<span>{E(x["title"])}</span></button>'
        f'<p class="foto-meta">{E(x["place"])}{" · " + E(x["note"]) if x.get("note") else ""}{" · Fotoğraf: " + E(x["by"]) if x.get("by") else ""}</p></li>'
        for x in photos)
    if photos:
        categories.append(card(today_name,today_path,photos[0]["src"],
                               f"1 albüm · {len(photos)} fotoğraf","Gelenekler ve günümüz", "bugunun-acipayami"))
        total_albums += 1
        page(today_path, "Fotoğraf arşivleri", today_name, f"{len(photos)} fotoğraf",
             f'<ul class="foto-grid" data-zoom-group>{items}</ul>')

    cta = f'<div class="foto-cta"><h2>Albüme fotoğraf ekleyin</h2><p>Fotoğrafın nerede, hangi yıl ve kim tarafından çekildiğini de yazın.</p><p class="actions">{wa_btn("WhatsApp’tan gönderin", "Fotoğraf albümü")}</p></div>'
    body = (page_hero("Memleketten kareler","Fotoğraf Arşivleri",f"{len(categories)} arşiv türü · {total_albums} albüm ve koleksiyon")
            + catalog_css + '<div class="page-body arsiv-katalog">' + grid(categories, root=True) + cta + '</div>')
    write(base, layout(base, "Fotoğraf Arşivleri", body, desc=f["lead"], style="--book:#1f3557"))


def build_uye_arsivi():
    if not (DATA / "uye-arsivi.json").is_file():
        return
    archive = J("uye-arsivi.json")
    base = "/fotograflar/uye-arsivi/"
    media = "/img/uye-arsivi/"
    title = "Acıpayam.com Üye Fotoğraf Arşivi"
    lead = "2004–2014 döneminde Acıpayam.com’a üyelerin gönderdiği fotoğraflardan günümüze ulaşan arşiv."
    covers = (
        310, 647, 895, 1294, 1605, 2025, 2631, 2758,
        281, 559, 1170, 1666, 2098, 2431, 2649, 2877,
        124, 490, 819, 1199, 1749, 1981, 2361, 2534,
        199, 548, 1187, 1390, 1611, 1965, 2598, 2712,
    )
    state, source, hidden, _, _ = album_state(DATA, archive)
    write_album_panel(OUT, DATA, archive)
    albums, groups = [], {}
    for n in hidden:
        if n<0:continue
        _, full, small, _, _ = source[n]
        (OUT / "img/uye-arsivi/buyuk" / full).unlink(missing_ok=True)
        (OUT / "img/uye-arsivi/onizleme" / small).unlink(missing_ok=True)
    for entry in state:
        no, group = entry["id"], entry["group"]
        entries=[source[i] for i in entry["ids"]]
        if entry.get("deleted") or no==0:
            continue
        cover = next((r for r in entries if no <= len(covers) and r[0] == covers[no-1]), entries[0] if entries else None)
        a = dict(no=no, label=entry["name"], path=f"{base}album-{no:02d}/", rows=entries, cover=cover)
        assert len(entries) <= 100
        albums.append(a)
        groups.setdefault(group, []).append(a)
    headings = [(group, [a for a in section if a["rows"]]) for group,section in groups.items()]
    headings = [(group, section) for group, section in headings if section]
    def group_anchor(group):
        return re.sub(r"[\s]+", "-", str(group))

    def thumb(r, *, cover=False, eager=False):
        no, _, small, w, h = r
        dims = "" if cover else f' width="{w}" height="{h}"'
        lazy = "eager" if eager else "lazy"
        return f'<img src="{media}onizleme/{E(small)}" alt="{"" if cover else f"Üye arşivi fotoğrafı {no:04d}"}"{dims} loading="{lazy}" decoding="async">'

    def photo(r):
        n, full, _, _, _ = r
        name = f"Üye arşivi · {n:04d}"
        return (f'<li id="uye-foto-{n:04d}" data-uye-id="{n:04d}">'
                f'<button type="button" class="zoom" data-full="{media}buyuk/{E(full)}" data-label="{E(name)}" aria-label="{E(name)}: büyüt">'
                f'{thumb(r)}<span class="eski-no">{n:04d}</span></button></li>')

    def album_card(a):
        return (f'<li><a class="uye-kart" href="{a["path"]}">'
                f'<span class="uye-kapak">{thumb(a["cover"], cover=True, eager=a["no"] <= 4)}</span>'
                f'<span class="uye-kart-yazi"><strong>{E(a["label"])}</strong>'
                f'<span>{len(a["rows"])} fotoğraf</span></span></a></li>')

    def navigation(i):
        prev = f'<a class="btn btn-line uye-album-adim" rel="prev" href="{albums[i - 1]["path"]}">← Önceki albüm</a>' if i else ''
        nxt = f'<a class="btn btn-line uye-album-adim" rel="next" href="{albums[i + 1]["path"]}">Sonraki albüm →</a>' if i+1 < len(albums) else ''
        return f'<nav class="uye-gez blok-links" aria-label="Albüm gezinme"><a class="btn btn-line uye-album-adim" href="{base}">Tüm albümler</a>{prev}{nxt}</nav>'

    total = sum(len(a["rows"]) for a in albums)
    visible_album_count = sum(len(section) for _, section in headings)
    jump = '<nav class="uye-gez blok-links" aria-label="Arşiv bölümleri">' + "".join(
        f'<a class="btn btn-line" href="#bolum-{E(group_anchor(group))}">Bölüm {E(group)}</a>' for group, _ in headings) + '</nav>'
    body = page_hero("2004–2014", title, f"{visible_album_count} albüm · {total:,} fotoğraf".replace(",", "."))
    body += '<div class="page-body uye-arşiv" data-uye-catalog><p class="blok-links"><a class="btn btn-line" href="/fotograflar/">← Tüm fotoğraf arşivleri</a></p>' + jump
    body += '<script>if(new URLSearchParams(location.search).get("duzenle")==="1")location.replace("/album-yonetimi/");</script>'
    for group, section in headings:
        body += (f'<section class="uye-bolum" id="bolum-{E(group_anchor(group))}" aria-labelledby="uye-bolum-{E(group_anchor(group))}">'
                 f'<h2 id="uye-bolum-{E(group_anchor(group))}">Bölüm {E(group)} <small>{len(section)} albüm</small></h2>'
                 f'<ul class="uye-kartlar">{"".join(album_card(a) for a in section)}</ul></section>')
    body += '<p class="eski-lead">Albüm ve fotoğraf numaraları arşivde gezinmek içindir; çekim sırasını veya tarihini göstermez.</p>'
    body += '<p class="blok-links"><a class="btn btn-line" href="/fotograflar/">Fotoğraf arşivine dön</a></p></div>'
    write(base, layout(base, title, body, desc=lead, style="--book:#1f3557"))

    for i, a in enumerate(albums):
        path = a["path"]
        grid = ''.join(photo(r) for r in a["rows"])
        edit = f'<script>if(new URLSearchParams(location.search).get("duzenle")==="1")location.replace("/album-yonetimi/?album={a["no"]}");</script>'
        empty = '<p class="eski-lead">Bu albümde yayında fotoğraf bulunmuyor.</p>' if not a["rows"] else ''
        block = (page_hero("Acıpayam.com Üye Arşivi · 2004–2014", a["label"], f'{len(a["rows"])} fotoğraf')
                 + '<div class="page-body uye-arşiv">' + navigation(i) + edit + empty
                 + f'<ul class="eski-grid uye-fotolar" data-zoom-group>{grid}</ul>{navigation(i)}</div>')
        write(path, layout(path, f'{a["label"]} · Üye Fotoğraf Arşivi', block, desc=lead, style="--book:#1f3557"))

    for gone in state:
        if not gone.get("deleted") or gone["id"]==0:
            continue
        path=f'{base}album-{gone["id"]:02d}/'
        dest=OUT/path.lstrip("/")/"index.html"
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(f'<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url={base}"><title>Albüm yayından kaldırıldı</title><p><a href="{base}">Albüm arşivine dön</a></p>',encoding="utf-8")

    # The original four paginated entry points continue opening the appropriate part of the archive.
    indexed = {r[0]: a["path"] for a in albums for r in a["rows"]}
    for group, rows in archive.items():
        old_pages = math.ceil(len(rows) / 48)
        for pg in range(1, old_pages + 1):
            old = f"{base}{group}/" + (f"sayfa-{pg}/" if pg > 1 else "")
            n = rows[(pg - 1) * 48][0]
            target = f"{indexed[n]}#uye-foto-{n:04d}" if n in indexed else base
            dest = OUT / old.lstrip("/") / "index.html"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(f'<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="robots" content="noindex">'
                            f'<meta http-equiv="refresh" content="0;url={E(target)}"><title>Albüm taşındı</title>'
                            f'<p><a href="{E(target)}">Fotoğraf albümünü aç</a></p></html>', encoding="utf-8")


def build_sehit():
    m = J("sehitler-meta.json")
    shutil.copy(DATA / "sehitler.json", OUT / "veri" / "sehitler.json")
    body = f"""<header class="page-hero memorial-hero"><div class="page-hero-in"><div>
  <blockquote>{"<br>".join(E(s.strip(chr(34))) for s in m['slogan'][:2])}<cite>Mehmet Âkif Ersoy</cite></blockquote>
  <h1>{E(m['title'])}</h1><p class="hero-intro">{E(m['lead'])}</p>{share_mini()}</div></div></header>
<div class="page-body">
  <h2>{E(m['intro_title'])}</h2><p>{E(m['intro'])}</p>
  <div class="finder-tools">
    <label class="search"><span>İsim, baba adı, köy veya şehadet yeri</span><input type="search" id="q" autocomplete="off"></label>
    <label><span>Savaş</span><select id="war"><option value="">Tüm savaşlar</option></select></label>
    <label><span>İlçe</span><select id="ilce"><option value="">Tüm ilçeler</option></select></label>
  </div>
  <p class="finder-count" id="count" aria-live="polite">Kayıtlar yükleniyor…</p>
  <ol class="martyr-list" id="list"></ol>
  <button type="button" class="btn btn-line" id="more" hidden>Daha fazla göster</button>
  <p class="muted">Kaynak: <a href="{m['source']['href']}" rel="noopener">{E(m['source']['label'])}</a>. Tarihî kayıtlar özgün yazımıyla korunmuştur.</p>
</div>"""
    write("/sehit-bilgi-kapisi/", layout("/sehit-bilgi-kapisi/", "Denizli Şehit Bilgi Kapısı", body,
                                         desc=m["lead"], cls="page-martyrs", style="--book:#14243c"))


def build_soon():
    for b in SOONS:
        build_soon_one(b)


def build_soon_one(b):
    others = "".join(
        f'<li><a href="{o["base"]}" style="--book:{o["color"]}">{cover(o)}<span>{E(o["title"])}</span></a></li>' for o in BOOKS)
    body = f"""<header class="book-hero">
  <div class="book-hero-in">
    {cover_pair(b)}
    <div class="book-hero-copy">
      <p class="kicker">{E(b['kicker'])}</p>
      <h1>{E(b['title'])}</h1>
      <p class="hero-by">{E(b['author'])}</p>
      <p class="hero-intro">{E(b['summary'])}</p>
      <p class="hero-intro">{E(b['intro'])}</p>
      <div class="status-box"><b>Henüz yayında değil</b><span>{E(b['status'])}. Kitap yayımlandığında burada okunabilecek, PDF olarak indirilebilecek.</span></div>{share_mini()}
    </div>
  </div>
</header>
{series_strip(b)}
<section class="more-books" style="padding-top:4rem"><h2>Yayımlanan kitaplar</h2><ul class="mini-shelf">{others}</ul></section>"""
    write(b["base"], layout(b["base"], b["title"], body, desc=b["summary"], cls="page-book", style=f"--book:{b['color']}"))


def redirects():
    uslu = next(b for b in BOOKS if b["slug"] == "uslu-dusler")
    for src, dst in {"/uslu-dusler/dinle/": "/uslu-dusler/#dinle", "/uslu-dusler/giris/": first_url(uslu), "/denizlinin-iz-birakan-sahsiyetleri/": "/denizlinin-insan-hafizasi/"}.items():
        write(src, f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url={dst}">'
                   f'<link rel="canonical" href="{dst}"><title>Yönlendiriliyor</title><a href="{dst}">Devam etmek için tıklayın</a>')


def not_found():
    body = page_hero("Sayfa bulunamadı", "Bu sayfa burada değil.", "Adres değişmiş ya da yanlış yazılmış olabilir.") + \
        '<div class="page-body narrow"><div class="actions"><a class="btn btn-gold" href="/#kitaplar">Kitaplara git</a><a class="btn btn-line" href="/sabit/">Köy haritası</a></div></div>'
    (OUT / "404.html").write_text(layout("/404", "Sayfa bulunamadı", body), encoding="utf-8")




def _strip(h):
    h = re.sub(r"<(script|style|svg|nav|aside|button)\b.*?</\1>", " ", h, flags=re.S)
    h = re.sub(r"<[^>]+>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(h)).strip()


def write_search_index():
    """Site içi arama için hafif dizin: /veri/ara.json"""
    items = []
    for f in sorted(OUT.rglob("index.html")):
        rel = "/" + str(f.parent.relative_to(OUT)).replace("\\", "/")
        rel = "/" if rel == "/." else rel + "/"
        t = f.read_text(encoding="utf-8")
        if 'http-equiv="refresh"' in t or rel.endswith("/pdf/") or rel in ("/ara/", "/album-yonetimi/"):
            continue
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
        title = _strip(h1.group(1)) if h1 else ""
        band = re.search(r'class="chap-band-in">\s*<a [^>]*>.*?>([^<]+)</a>', t, re.S)
        book = band.group(1).strip() if band else ""
        art = re.search(r'<article data-kaynak="acipayam.com" class="reader".*?</article>', t, re.S)
        if art:
            body = art.group(0)
        else:
            m = re.search(r'<main id="icerik">(.*)</main>', t, re.S)
            body = m.group(1) if m else ""
        text = _strip(body)
        if rel == "/":
            title, kind = "ACIPAYAM.com ana sayfa", "Sayfa"
        elif "/bolum/" in rel:
            kind = "Kitap"
        elif rel.startswith("/sabit/") and rel.count("/") == 3 and book:
            kind = "Köy görüşmesi"
        elif book:
            kind = "Kitap"
        else:
            kind = "Sayfa"
        if title in text[:len(title) + 40]:
            text = text[text.index(title) + len(title):].strip()
        items.append({"u": rel, "t": title, "k": kind, "b": book, "x": text})
    (OUT / "veri").mkdir(exist_ok=True)
    (OUT / "veri" / "ara.json").write_text(json.dumps(items, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(items)


def build_ara():
    body = page_hero("Sitede ara", "Ne arıyorsunuz?", "Kitapların bütün bölümlerinde, köy görüşmelerinde, şehit kayıtlarında ve sitenin diğer sayfalarında arayın.") + """<div class="page-body narrow">
  <form class="ara-form" role="search" action="/ara/"><label class="sr-only" for="ara-q">Aranacak kelime</label>
    <input type="search" id="ara-q" name="q" placeholder="Bir isim, köy, kelime… (ör. Gireniz)" autocomplete="off" enterkeyhint="search">
    <button type="submit" class="btn">Ara</button></form>
  <p class="ara-durum" id="ara-durum" aria-live="polite">En az iki harf yazın.</p>
  <div id="ara-sonuc"></div>
</div>"""
    write("/ara/", layout("/ara/", "Sitede ara", body, desc="ACIPAYAM.com içinde arama", cls="page-ara"))

def write_sitemap():
    """Google için site haritası: yönlendirme sayfaları hariç bütün sayfalar."""
    from datetime import date
    today = date.today().isoformat()
    urls = []
    for f in sorted(OUT.rglob("index.html")):
        t = f.read_text(encoding="utf-8", errors="ignore")
        if 'http-equiv="refresh"' in t or 'name="robots" content="noindex"' in t:
            continue
        rel = "/" + str(f.parent.relative_to(OUT)).replace("\\", "/")
        rel = "/" if rel == "/." else rel + "/"
        pr = "1.0" if rel == "/" else ("0.5" if "/bolum/" in rel else "0.8")
        urls.append(f"  <url><loc>{ORIGIN}{rel}</loc><lastmod>{today}</lastmod><priority>{pr}</priority></url>")
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")
    if CANLI:
        with open(OUT / "robots.txt", "a") as r:
            r.write(f"Sitemap: {ORIGIN}/sitemap.xml\n")
    return len(urls)

def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / "veri").mkdir()
    shutil.copytree(ROOT / "static", OUT, dirs_exist_ok=True)
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    sw = (ROOT / "static" / "sw.tmpl.js").read_text().replace("__A__", ASSET_V).replace("__V__", "v" + ASSET_V)
    (OUT / "sw.js").write_text(sw)
    (OUT / "sw.tmpl.js").unlink(missing_ok=True)
    if not CANLI:
        (OUT / "CNAME").write_text("acipayam.gunerunal.com.tr\n")
    (OUT / ".nojekyll").write_text("")
    if CANLI and MEDIA_BASE.rstrip("/") != ORIGIN:
        # eski ses ve indirme bağlantıları, sesleri tutan eski sunucuya yönlensin
        base = MEDIA_BASE.rstrip("/")
        rules = [f"/{d}/* {base}/{d}/:splat 302" for d in (
            "icimde-kalan-cocuk/bolumler", "radyo-arsivi/media", "kelekcide-yasamak/downloads",
            "sabit/downloads", "uslu-dusler/assets")]
        rules += [f"{f} {base}{f} 302" for f in (
            "/icimde-kalan-cocuk/Icimde_Kalan_Cocuk_SESLI_KITAP_Onyx_Yuzde_10_Hizli.mp3",
            "/karanlik-odada-yedi-ay/Karanlik_Odada_Yedi_Ay_SESLI_KITAP_DUZELTILMIS_NIHAI.mp3")]
        (OUT / "_redirects").write_text("\n".join(rules) + "\n")
    (OUT / "robots.txt").write_text("User-agent: *\n" + ("Allow: /\n" if CANLI else "Disallow: /\n"))
    build_home()
    for b in BOOKS:
        build_pdf(b)
        if b["slug"] != "bana-koyunu-anlat":
            write(b["base"], build_book(b))
        for i in range(len(b["data"]["chapters"])):
            write(chapter_url(b, i, b["data"]["chapters"][i]), build_chapter(b, i))
    build_sabit()
    build_mahalleler()
    build_kunye()
    build_pasif_mahalleler()
    build_soon()
    build_ed_books()
    build_dunu()
    build_radyo()
    build_radyo_calar()
    build_videolar()
    build_foto()
    build_uye_arsivi()
    build_sehit()
    redirects()
    not_found()
    build_ara()
    print(f"{len(written)} sayfa yazıldı → {OUT} · arama dizini: {write_search_index()} sayfa · site haritası: {write_sitemap()} adres")


if __name__ == "__main__":
    main()
