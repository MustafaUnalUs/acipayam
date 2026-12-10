#!/usr/bin/env python3
"""Radyo ACIPAYAM.com arşivinden günün kaydını Acipayam.com Facebook sayfasında video olarak paylaşır.

- Kayıt: data/radyo.json'daki kayıtlar her gün sırayla döner (2026-01-01'den bu yana geçen gün, kayıt sayısına göre).
- Video: kaydın ilk 75 saniyesi, kapak resmi ve ses dalgasıyla (1080x1350). Kaydın tamamı açıklamadaki bağlantıda.
- Anahtar: FB_SAYFA_ANAHTARI (GitHub deposunun gizli anahtarı). Bu dosya anahtar içermez.
- Deneme: DENE=1 ise gönderilmez; radyo.mp4, radyo-kapak.png ve radyo.txt kaydedilir.
"""
import datetime, html, json, os, re, subprocess, sys, urllib.error, urllib.request, uuid
from PIL import Image, ImageDraw, ImageFont

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAYFA = os.environ.get("FB_SAYFA_NO", "151833041511606")
ORIGIN = "https://acipayam.com"
DENE = os.environ.get("DENE") == "1"
FONT = os.environ.get("FONT_DIZIN", os.path.join(KOK, ".fontlar"))
SURE = 75
DALGA_Y = 900
W, H = 1080, 1350
GOK, TABELA, BUGDAY, KAGIT = (43, 18, 64), (79, 31, 117), (207, 166, 240), (245, 241, 249)
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def slugify(s):  # build.py ile aynı (kaydın sayfadaki çapası)
    s = re.sub(r"<[^>]+>", "", html.unescape(s or ""))
    tr = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiuCGIOSUAIU")
    return re.sub(r"[^a-z0-9]+", "-", s.translate(tr).lower()).strip("-")[:60]


def gunun_kaydi(bugun):
    L = json.load(open(os.path.join(KOK, "data", "radyo.json"), encoding="utf-8"))["records"]
    ids, kim = set(), []
    for x in L:  # çapaları build.py'deki sırayla üret
        b = k = slugify(x["title"]); i = 2
        while k in ids: k, i = f"{b}-{i}", i + 1
        ids.add(k); kim.append(k)
    adaylar = [(x, k, n) for n, (x, k) in enumerate(zip(L, kim)) if os.path.exists(os.path.join(KOK, "static", x["file"].lstrip("/")))]
    x, k, n = adaylar[(bugun - datetime.date(2026, 1, 1)).days % len(adaylar)]
    return x, k, n + 1, len(L)


def font(ad, boy, agirlik=None):
    f = ImageFont.truetype(os.path.join(FONT, ad), boy)
    if agirlik:
        try:
            eks = f.get_variation_axes()
            f.set_variation_by_axes([agirlik if str(a.get("name", b"")).lower().find("weight") >= 0 or a.get("name") in (b"Weight", "Weight") else min(max(boy, a["minimum"]), a["maximum"]) for a in eks])
        except Exception as e:
            print("yazı tipi ağırlığı ayarlanamadı:", e)
    return f


def sar(c, t, f, gen, en_cok):
    k, satir, l = t.split(), [], ""
    for w in k:
        d = (l + " " + w).strip()
        if c.textlength(d, font=f) > gen and l: satir.append(l); l = w
        else: l = d
    if l: satir.append(l)
    if len(satir) > en_cok:
        satir = satir[:en_cok]; s = satir[-1]
        while c.textlength(s + "…", font=f) > gen: s = s[:-1]
        satir[-1] = s.rstrip() + "…"
    return satir


def kapak(x, no, toplam, bugun, yol):
    im = Image.new("RGB", (W, H), GOK); c = ImageDraw.Draw(im)
    c.rectangle([0, 0, W, 14], fill=BUGDAY)
    try:  # sitenin simgesi (favicon.svg içindeki PNG)
        import base64, io
        svg = open(os.path.join(KOK, "static", "img", "favicon.svg"), encoding="utf-8").read()
        png = base64.b64decode(re.search(r"base64,([A-Za-z0-9+/=]+)", svg).group(1))
        logo = Image.open(io.BytesIO(png)).convert("RGBA").resize((96, 96))
        im.paste(logo, (80, 92), logo)
    except Exception: pass
    c.text((196, 98), "RADYO ACIPAYAM.com", font=font("Overpass[wght].ttf", 34, 800), fill=KAGIT)
    c.text((196, 146), "Günün kaydı  ·  " + f"{bugun.day} {AYLAR[bugun.month - 1]} {bugun.year}", font=font("Overpass[wght].ttf", 28, 500), fill=BUGDAY)
    c.rectangle([80, 236, W - 80, 238], fill=TABELA)
    fb = font("Newsreader[opsz,wght].ttf", 88, 600); fk = font("Newsreader-Italic[opsz,wght].ttf", 42, 400)
    bs = sar(c, x["title"], fb, W - 160, 3); ks = sar(c, x["person"], fk, W - 160, 2) if x.get("person") else []
    blok = len(bs) * 104 + (len(ks) * 54 + 20 if ks else 0) + 60 + 240
    y = 260 + max(40, (1110 - 260 - blok) // 2)
    for t in bs: c.text((80, y), t, font=fb, fill=KAGIT); y += 104
    if ks:
        y += 20
        for t in ks: c.text((80, y), t, font=fk, fill=BUGDAY); y += 54
    y += 60
    c.rounded_rectangle([80, y, W - 80, y + 240], radius=18, fill=(54, 25, 80))
    global DALGA_Y; DALGA_Y = y + 30
    fo = font("Overpass[wght].ttf", 30, 600)
    c.text((80, 1150), f"Kayıt {no:02d} / {toplam}  ·  Tamamı {x['duration']}", font=fo, fill=BUGDAY)
    c.text((80, 1200), "Kaydın tamamı: acipayam.com/radyo-arsivi", font=font("Overpass[wght].ttf", 34, 700), fill=KAGIT)
    c.rectangle([0, H - 14, W, H], fill=BUGDAY)
    im.save(yol)


def video(x, kapak_yol, cikti):
    ses = os.path.join(KOK, "static", x["file"].lstrip("/"))
    sure = min(SURE, max(10, sum(int(a) * b for a, b in zip(reversed(x["duration"].split(":")), (1, 60, 3600)))))
    f = (f"[1:a]atrim=0:{sure},afade=t=in:d=1,afade=t=out:st={sure - 3}:d=3,asplit[a][d];"
         f"[d]dynaudnorm,volume=2.5,showwaves=s=880x180:mode=cline:rate=25:scale=sqrt:draw=full:colors=white,format=rgba,colorchannelmixer=rr=0.81:gg=0.65:bb=0.94[w];[0:v][w]overlay=100:{DALGA_Y}[v]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "25", "-i", kapak_yol, "-i", ses,
                    "-filter_complex", f, "-map", "[v]", "-map", "[a]", "-t", str(sure), "-c:v", "libx264", "-preset", "veryfast",
                    "-tune", "stillimage", "-crf", "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", cikti], check=True)


def metin(x, k, bugun):
    kim = f"\n{x['person']}" if x.get("person") else ""
    return (f"Radyo ACIPAYAM.com · Günün kaydı · {bugun.day} {AYLAR[bugun.month - 1]} {bugun.year}\n\n"
            f"{x['title']}{kim}\n\n"
            f"Kaydın tamamı ({x['duration']}): {ORIGIN}/radyo-arsivi/#{k}\n"
            f"2000'li yıllardan sesli hatıralar: {ORIGIN}/radyo-arsivi/")


def gonder(mp4, x, yazi):
    anahtar = os.environ.get("FB_SAYFA_ANAHTARI", "").strip()
    if not anahtar:
        print("FB_SAYFA_ANAHTARI tanımlı değil; paylaşılmadı."); return
    sinir = uuid.uuid4().hex
    alan = {"access_token": anahtar, "description": yazi, "title": "Günün kaydı: " + x["title"]}
    parca = [f'--{sinir}\r\nContent-Disposition: form-data; name="{a}"\r\n\r\n{d}\r\n'.encode() for a, d in alan.items()]
    parca.append(f'--{sinir}\r\nContent-Disposition: form-data; name="source"; filename="radyo.mp4"\r\nContent-Type: video/mp4\r\n\r\n'.encode()
                 + open(mp4, "rb").read() + b"\r\n")
    parca.append(f"--{sinir}--\r\n".encode())
    istek = urllib.request.Request(f"https://graph-video.facebook.com/v21.0/{SAYFA}/videos", data=b"".join(parca),
                                   headers={"Content-Type": f"multipart/form-data; boundary={sinir}"}, method="POST")
    try:
        print("Paylaşıldı:", json.load(urllib.request.urlopen(istek, timeout=300)))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Facebook reddetti ({e.code}): {e.read()[:400].decode('utf-8', 'replace')}")


def main():
    bugun = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).date()
    if os.environ.get("TARIH"): bugun = datetime.date.fromisoformat(os.environ["TARIH"])
    x, k, no, toplam = gunun_kaydi(bugun)
    kapak(x, no, toplam, bugun, "radyo-kapak.png")
    video(x, "radyo-kapak.png", "radyo.mp4")
    yazi = metin(x, k, bugun); print(yazi)
    if DENE:
        open("radyo.txt", "w", encoding="utf-8").write(yazi); print("Deneme: Facebook'a gönderilmedi."); return
    gonder("radyo.mp4", x, yazi)


if __name__ == "__main__":
    sys.exit(main())
