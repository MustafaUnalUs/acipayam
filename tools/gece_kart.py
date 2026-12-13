"""Bozdağ / Gece görünümüyle: site simgesi (favicon, uygulama ikonları) ve paylaşım kartları.
Çalıştırma: python3 tools/gece_kart.py  (acipayam klasöründen). Playwright + Chromium gerekir."""
import random, re, json
from pathlib import Path
from playwright.sync_api import sync_playwright
ACP = Path(__file__).resolve().parents[1]
B = ACP / "build.py"
MARK = re.search(r"MARK_LOGO = \('(.*?)'\)", B.read_text(encoding="utf-8"), re.S).group(1)
CICEK = MARK.replace('class="mark-badem" ', '').replace(' aria-hidden="true"', '')
INTER = "file:///usr/share/fonts/opentype/inter/"
SERIF = "file:///usr/share/fonts/truetype/crosextra/"
FONTS = f"""@font-face{{font-family:I;src:url({INTER}Inter-ExtraBold.otf);font-weight:800}}
@font-face{{font-family:I;src:url({INTER}Inter-Bold.otf);font-weight:700}}
@font-face{{font-family:I;src:url({INTER}Inter-Medium.otf);font-weight:500}}
@font-face{{font-family:S;src:url({SERIF}Caladea-Italic.ttf);font-style:italic}}"""
random.seed(4)
YILD = "".join(f'<circle cx="{random.randint(0,1200)}" cy="{random.randint(6,300)}" r="{random.choice([1,1.4,1.9])}" opacity="{random.choice([.35,.55,.85])}"/>' for _ in range(70))
DAG = ('<svg class="dag" viewBox="0 0 1200 160" preserveAspectRatio="none"><path d="M0 160 L0 118 L60 108 L130 112 L210 92 L280 98 L350 74 L410 80 L470 52 L520 60 L560 38 L600 46 L640 30 L690 44 L740 40 L790 58 L850 54 L910 72 L980 68 L1050 88 L1120 84 L1200 100 L1200 160Z" fill="#1b2c42"/>'
       '<path d="M520 60 L560 38 L600 46 L640 30 L690 44 L740 40 L760 47 L720 49 L690 52 L655 41 L630 46 L600 54 L570 47 L540 62Z" fill="rgba(232,238,245,.6)"/>'
       '<path d="M0 160 L0 136 L140 124 L260 132 L380 116 L500 126 L620 112 L760 124 L880 110 L1010 126 L1120 118 L1200 128 L1200 160Z" fill="#14202e"/></svg>')
GECE_CSS = """*{margin:0;box-sizing:border-box}body{width:1200px;height:630px;overflow:hidden;position:relative;color:#fff;
background:linear-gradient(180deg,#070d16 0%,#0f1b2b 68%,#14202e 100%);font-family:I}
.gok{position:absolute;inset:0;width:1200px;height:630px}.dag{position:absolute;left:0;bottom:0;width:1200px;height:200px}
.ay{position:absolute;top:58px;right:120px;width:46px;height:46px;border-radius:50%;box-shadow:inset -13px 9px 0 0 #e8eef5;transform:rotate(-15deg);opacity:.9}"""

def ikon(N, pad, yuvarlak=True):
    r = 0.22 * N if yuvarlak else 0
    return f"""<html><head><style>*{{margin:0}}body{{width:{N}px;height:{N}px;background:transparent}}
div{{width:{N}px;height:{N}px;border-radius:{r}px;background:linear-gradient(180deg,#0f1b2b,#1f3557);display:grid;place-items:center}}
svg{{width:{N-2*pad}px;height:{N-2*pad}px}}</style></head><body><div>{CICEK}</div></body></html>"""

def genel():
    return f"""<html><head><style>{FONTS}{GECE_CSS}
.ic{{position:absolute;left:0;right:0;top:92px;text-align:center}}
.ic svg{{width:84px;height:84px;display:block;margin:0 auto 18px}}
h1{{font:800 92px/1 I;letter-spacing:.5px}}h1 span{{color:#9cc3e6}}
.mk{{font:italic 40px S;color:#c9d6e3;margin-top:14px}}
.sl{{font:700 34px I;margin-top:26px;color:#e8eef5}}.sl em{{font-style:normal;color:#9cc3e6}}
.alt{{position:absolute;left:0;right:0;bottom:26px;text-align:center;font:500 24px I;color:#a9b8c9}}</style></head><body>
<svg class="gok" viewBox="0 0 1200 630"><g fill="#fff">{YILD}</g></svg><span class="ay"></span>{DAG}
<div class="ic">{CICEK}<h1>ACIPAYAM<span>.com</span></h1><p class="mk">Memleketimin Kokusu · 2004’ten beri</p>
<p class="sl">Eskiyi Arşivliyoruz, <em>Yeniyi Eskitiyoruz.</em></p></div>
<p class="alt">Kitaplar · köyler · fotoğraflar · radyo · ücretsiz</p></body></html>"""

def radyo():
    img = (ACP / "static/img/radyo/radyo-guvercin.webp").as_uri()
    return f"""<html><head><style>{FONTS}{GECE_CSS}
.r{{position:absolute;left:50%;top:40px;transform:translateX(-50%);width:900px;height:495px;border-radius:18px;overflow:hidden;box-shadow:0 20px 50px rgba(0,0,0,.6)}}
.r img{{width:100%;height:100%;object-fit:cover}}
.alt{{position:absolute;left:0;right:0;bottom:30px;text-align:center;font:700 28px I;color:#e8eef5}}.alt span{{color:#9cc3e6}}</style></head><body>
<svg class="gok" viewBox="0 0 1200 630"><g fill="#fff">{YILD}</g></svg>{DAG}
<div class="r"><img src="{img}"></div><p class="alt">116 eski yayın kaydı · <span>radyo gibi art arda çalar</span> · ücretsiz</p></body></html>"""

BOOKS = [
    ("bana-koyunu-anlat", "Bana Köyünü Anlat", "Sabit Kızılhan · Editör: Mustafa Ünal", "Acıpayam köylerinden sözlü tarih", False),
    ("kelekcide-yasamak", "Kelekçi’de Yaşamak", "Dr. Oktar Öner · Yayına hazırlayan: Mustafa Ünal", "Bir ömrün son durağı", False),
    ("icimde-kalan-cocuk", "İçimde Kalan Çocuk", "Mustafa Ünal", "US’lu Anlatılar · Kitap I", False),
    ("karanlik-odada-yedi-ay", "Karanlık Odada Yedi Ay", "Mustafa Ünal", "US’lu Anlatılar · Kitap II", False),
    ("uslu-dusler", "US’lu Düşler", "Mustafa Ünal", "US’lu Anlatılar · Kitap III · Bonus", False),
    ("adi-konmamis-islere-don-bicen-adam", "Adı Konmamış İşlere Don Biçen Adam", "Mustafa Ünal", "US’lu Anlatılar · Kitap IV", True),
    ("gonul-dostu", "Gönül Dostu", "Mustafa Ünal", "US’lu Anlatılar · Kitap V", True),
    ("uslu-dimag", "US’lu Dimağ", "Mustafa Ünal", "US’lu Anlatılar · Kitap VI · Final", True),
]

def kitap(slug, ad, yazar, ust, yakinda):
    kap = (ACP / f"static/img/kapak/{slug}.webp").as_uri()
    pill = "Hazırlanıyor" if yakinda else "Ücretsiz oku · PDF · Sesli kitap"
    fs = 64 if len(ad) < 22 else 52
    return f"""<html><head><style>{FONTS}{GECE_CSS}
.k{{position:absolute;left:80px;top:50px;height:530px;box-shadow:0 24px 50px rgba(0,0,0,.65)}}
.t{{position:absolute;left:520px;right:70px;top:88px}}
.br{{display:flex;align-items:center;gap:12px;font:800 24px I;color:#9cc3e6;letter-spacing:1px}}.br svg{{width:34px;height:34px}}
.ust{{font:500 27px I;color:#c9d6e3;margin-top:26px}}
h1{{font:800 {fs}px/1.1 I;margin-top:16px}}
.yz{{font:500 27px I;color:#dbe4ee;margin-top:20px}}
.pl{{display:inline-block;margin-top:44px;padding:13px 24px;border-radius:16px;background:#9cc3e6;color:#14243c;font:700 25px I}}
.dag{{height:120px;opacity:.9}}</style></head><body>
<svg class="gok" viewBox="0 0 1200 630"><g fill="#fff">{YILD}</g></svg>{DAG}
<img class="k" src="{kap}"><div class="t"><div class="br">{CICEK}ACIPAYAM.com</div><p class="ust">{ust}</p><h1>{ad}</h1><p class="yz">{yazar}</p><span class="pl">{pill}</span></div></body></html>"""

if __name__ == "__main__":
    out = ACP / "static/img/paylas"; img = ACP / "static/img"
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--allow-file-access-from-files"])
        def foto(html, yol, w, h, saydam=False, jpg=False):
            t = Path("/tmp/kart/t.html"); t.write_text(html, encoding="utf-8")
            pg = b.new_page(viewport={"width": w, "height": h}); pg.goto(t.as_uri()); pg.wait_for_timeout(400)
            pg.screenshot(path=str(yol), omit_background=saydam, type="jpeg" if jpg else "png", **({"quality": 88} if jpg else {})); pg.close()
        foto(genel(), out / "acipayam-v4.jpg", 1200, 630, jpg=True)
        foto(radyo(), out / "radyo-v4.jpg", 1200, 630, jpg=True)
        for k in BOOKS:
            foto(kitap(*k), out / f"{k[0]}-v4.jpg", 1200, 630, jpg=True)
        for n, ad, pad, yuv in ((180, "uygulama3-180.png", 22, False), (192, "uygulama3-192.png", 24, True), (512, "uygulama3-512.png", 64, True), (512, "uygulama3-512m.png", 120, False)):
            foto(ikon(n, pad, yuv), img / ad, n, n, saydam=True)
        foto(ikon(64, 6), Path("/tmp/kart/fav64.png"), 64, 64, saydam=True)
        b.close()
    # favicon.svg: lacivert yuvarlak kare + tek badem çiçeği (vektör)
    ic = re.sub(r'^<svg[^>]*>|</svg>$', '', CICEK)
    (img / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0f1b2b"/><stop offset="1" stop-color="#1f3557"/></linearGradient></defs>'
        '<rect width="24" height="24" rx="5.3" fill="url(#g)"/><g transform="translate(2.2 2.2) scale(.817)">' + ic + '</g></svg>', encoding="utf-8")
    print("hazır")
