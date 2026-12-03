#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bazino carousel v2 — GTA kod listesi (Df4FlsNMKVr) — 1080x1351, 6 slides.
All slide copy is Turkish (İ Ş Ğ Ü Ö Ç supported)."""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

W, H = 1080, 1351
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "slides")
os.makedirs(OUT, exist_ok=True)

NAVY    = (5, 8, 20)
YELLOW  = (245, 208, 0)
CYAN    = (0, 229, 255)
WHITE   = (245, 248, 255)
MAGENTA = (177, 74, 255)

FONTS = os.path.join(HERE, "fonts")
F_TITLE = os.path.join(FONTS, "ArchivoBlack.ttf")
F_COND  = os.path.join(FONTS, "BebasNeue.ttf")
F_MED   = os.path.join(FONTS, "Poppins-Bold.ttf")
F_BOLD  = os.path.join(FONTS, "Poppins-XBold.ttf")
F_ALT   = os.path.join(FONTS, "Montserrat-Bold.ttf")
LOCKUP  = os.path.join(HERE, "..", "carousel-template-v2", "bazino-lockup-top.png")
ART     = os.path.join(HERE, "art", "vice-hero.jpg")


def F(path, size):
    return ImageFont.truetype(path, size)


def text_w(draw, txt, font):
    b = draw.textbbox((0, 0), txt, font=font)
    return b[2] - b[0]


def fit_font(draw, txt, path, size, maxw, minimum=40):
    f = F(path, size)
    while size > minimum and text_w(draw, txt, f) > maxw:
        size -= 2
        f = F(path, size)
    return f


def center_text(img, txt, y, font, fill, alpha=255):
    """Draw text centered horizontally; returns the bottom y."""
    d = ImageDraw.Draw(img)
    w = text_w(d, txt, font)
    bb = d.textbbox((0, 0), txt, font=font)
    d.text(((W - w) // 2 - bb[0], y - bb[1]), txt, font=font, fill=fill + ((alpha,) if len(fill) == 3 else ()))
    return y + (bb[3] - bb[1])


def base_canvas():
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img, "RGBA")
    glow = Image.new("RGB", (W, H), NAVY)
    gd = ImageDraw.Draw(glow)
    for r in range(900, 0, -30):
        a = int(4 + (900 - r) / 900 * 10)
        gd.ellipse([W // 2 - r, H + 120 - r * 0.55, W // 2 + r, H + 120 + r * 0.55],
                   fill=(NAVY[0] + a, NAVY[1] + a * 2, NAVY[2] + a * 3))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    img = Image.blend(img, glow, 0.9)
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 6))
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 6))
    v = Image.new("L", (W, H), 0)
    ImageDraw.Draw(v).ellipse([-W * 0.35, -H * 0.25, W * 1.35, H * 1.25], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(180))
    return Image.composite(img, Image.new("RGB", (W, H), (0, 0, 0)), v)


def add_art(img, box, radius=28, opacity=1.0, crop_bias=0.30):
    art = Image.open(ART).convert("RGB")
    bw, bh = box[2] - box[0], box[3] - box[1]
    ar_b = bw / bh
    if art.width / art.height > ar_b:
        nh = art.height
        nw = int(nh * ar_b)
        art = art.crop(((art.width - nw) // 2, 0, (art.width + nw) // 2, nh))
    else:
        nw = art.width
        nh = int(nw / ar_b)
        top = int((art.height - nh) * crop_bias)
        art = art.crop((0, top, nw, top + nh))
    art = art.resize((bw, bh), Image.LANCZOS)
    art = ImageEnhance.Color(art).enhance(1.05)
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=radius, fill=255)
    if opacity < 1.0:
        mask = mask.point(lambda v: int(v * opacity))
    img.paste(art, (box[0], box[1]), mask)
    return img


def frame(img, box, color=CYAN, width=4, radius=28):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(box, radius=radius, outline=color + (255,), width=width)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(box, radius=radius, outline=color + (150,), width=width + 8)
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    img.paste(glow, (0, 0), glow)
    img.paste(ov, (0, 0), ov)
    return img


def stamp(img):
    """Mandatory brand lockup: identical size/position, top-center, every slide."""
    lk = Image.open(LOCKUP).convert("RGBA")
    tw = 300
    lk = lk.resize((tw, int(lk.height * tw / lk.width)), Image.LANCZOS)
    x = (W - lk.width) // 2
    plate = Image.new("RGBA", (W, 132), (0, 0, 0, 0))
    ImageDraw.Draw(plate).rounded_rectangle([x - 26, 12, x + lk.width + 26, 118], radius=24,
                                            fill=(5, 8, 20, 110))
    img.paste(plate, (0, 0), plate)
    img.paste(lk, (x, 26), lk)
    return img


def kicker(img, txt, y=150, color=CYAN):
    d = ImageDraw.Draw(img)
    f = fit_font(d, txt.upper(), F_MED, 40, W - 200)
    center_text(img, txt.upper(), y, f, color)
    return img


def pill(img, txt, cy, color=MAGENTA, size=44, pad=34):
    d = ImageDraw.Draw(img)
    f = fit_font(d, txt, F_BOLD, size, W - 260)
    w = text_w(d, txt, f)
    bb = d.textbbox((0, 0), txt, font=f)
    bw, bh = w + pad * 2 + 8, bb[3] - bb[1] + 40
    box = [(W - bw) // 2, cy - bh // 2, (W + bw) // 2, cy + bh // 2]
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(box, radius=bh // 2, fill=color + (255,))
    glow = ov.filter(ImageFilter.GaussianBlur(18))
    img.paste(glow, (0, 0), glow)
    img.paste(ov, (0, 0), ov)
    d = ImageDraw.Draw(img)
    d.text(((W - bw) // 2 + pad - bb[0], cy - (bb[3] + bb[1]) // 2), txt, font=f, fill=WHITE)
    return img


def yellow_title(img, txt, y, size=96, maxw=960, path=F_TITLE):
    d = ImageDraw.Draw(img)
    f = fit_font(d, txt, path, size, maxw, minimum=48)
    w = text_w(d, txt, f)
    bb = d.textbbox((0, 0), txt, font=f)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text(((W - w) // 2 - bb[0], y - bb[1]), txt, font=f, fill=YELLOW + (255,))
    sh = lay.filter(ImageFilter.GaussianBlur(18))
    img.paste(sh, (0, 8), sh)
    img.paste(lay, (0, 0), lay)
    return img


def cyan_line(img, y, w=220, color=CYAN):
    d = ImageDraw.Draw(img)
    x = (W - w) // 2
    d.rounded_rectangle([x, y, x + w, y + 8], radius=4, fill=color)
    return img


def small_line(img, txt, y, color=WHITE, size=40, font=None):
    d = ImageDraw.Draw(img)
    f = fit_font(d, txt, font or F_MED, size, W - 150)
    center_text(img, txt, y, f, color)
    return img


def outline_badge(img, txt, cx, cy, color=CYAN, size=52):
    d = ImageDraw.Draw(img)
    f = fit_font(d, txt, F_COND, size, 300)
    w = text_w(d, txt, f)
    bh = f.size + 34
    bw = max(w + 56, bh + 40)
    box = [cx - bw // 2, cy - bh // 2, cx + bw // 2, cy + bh // 2]
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(box, radius=bh // 2, outline=color + (255,), width=5)
    glow = ov.filter(ImageFilter.GaussianBlur(14))
    img.paste(glow, (0, 0), glow)
    img.paste(ov, (0, 0), ov)
    d = ImageDraw.Draw(img)
    bb = d.textbbox((0, 0), txt, font=f)
    d.text((cx - w // 2 - bb[0], cy - (bb[3] + bb[1]) // 2), txt, font=f, fill=color)
    return img


def save(img, name):
    p = os.path.join(OUT, name)
    img.save(p, quality=95, subsampling=0)
    print("wrote", p, img.size)
    return p


# ---------------------------------------------------------------- content
# (no, code, Turkish meaning)
ROWS = [
    (1,  "Weapon Set 1 — Melee",        "Yakın dövüş silahları"),
    (2,  "Weapon Set 2 — Professional", "Profesyonel silah seti"),
    (3,  "Weapon Set 3 — Nutter",       "Çılgın silah seti"),
    (4,  "Health, Armor & $250K",       "Can, zırh ve 250 bin dolar"),
    (5,  "Full Health & Armor",         "Tam can ve zırh"),
    (6,  "Infinite Ammo",               "Sonsuz mermi"),
    (7,  "Raise Wanted Level",          "Aranma seviyesini yükselt"),
    (8,  "Lower Wanted Level",          "Aranma seviyesini düşür"),
    (9,  "Clear Wanted Level",          "Aranmayı sıfırla"),
    (10, "Clear Wanted Level",          "Aranmayı sıfırla"),
    (11, "Police Disappear",            "Polisleri yok et"),
    (12, "Spawn Buzzard",               "Buzzard helikopter çağır"),
    (13, "Spawn Comet",                 "Comet araba çağır"),
    (14, "Spawn PCJ-600",               "PCJ-600 motor çağır"),
    (15, "Spawn Sanchez",               "Sanchez motor çağır"),
    (16, "Spawn Tank",                  "Tank çağır"),
    (17, "Spawn Jetpack",               "Jetpack çağır"),
    (18, "Get a Helicopter",            "Helikopter al"),
    (19, "Get a Boat",                  "Tekne al"),
    (20, "Get a Garbage Truck",         "Çöp kamyonu al"),
    (21, "Get a Stretch Limo",          "Limuzin al"),
    (22, "Get a Caddy",                 "Golf arabası al"),
    (23, "Change Weather",              "Havayı değiştir"),
    (24, "Thunderstorm",                "Fırtına"),
    (25, "Slow Motion",                 "Ağır çekim"),
    (26, "Fast Swim",                   "Hızlı yüzme"),
    (27, "Super Jump",                  "Süper zıplama"),
    (28, "Nitrous Oxide",               "Nitro"),
]


def row_block(img, y, num, latin, turkish, alt=False):
    d = ImageDraw.Draw(img)
    x0, x1 = 56, W - 56
    bh = 100
    if alt:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ov).rounded_rectangle([x0, y, x1, y + bh], radius=18, fill=(255, 255, 255, 12))
        img.paste(ov, (0, 0), ov)
        d = ImageDraw.Draw(img)
    chip = [x0 + 14, y + 22, x0 + 14 + 68, y + 22 + 56]
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(chip, radius=14, fill=YELLOW + (255,))
    img.paste(ov, (0, 0), ov)
    d = ImageDraw.Draw(img)
    fnum = F(F_BOLD, 34)
    n = str(num)
    w = text_w(d, n, fnum)
    bb = d.textbbox((0, 0), n, font=fnum)
    d.text(((chip[0] + chip[2]) // 2 - w // 2 - bb[0],
            (chip[1] + chip[3]) // 2 - (bb[3] + bb[1]) // 2), n, font=fnum, fill=(5, 8, 20))
    tx = x0 + 104
    tw = x1 - tx - 12
    fl = fit_font(d, latin, F_ALT, 45, tw, minimum=28)
    d.text((tx, y + 8), latin, font=fl, fill=WHITE)
    fp = fit_font(d, turkish, F_MED, 37, tw, minimum=28)
    d.text((tx, y + 58), turkish, font=fp, fill=CYAN)
    return img


# ---------------------------------------------------------------- slides
def slide_cover():
    img = base_canvas()
    box = [48, 214, W - 48, 1010]
    img = add_art(img, box, radius=34, crop_bias=0.22)
    mask = Image.new("L", (W - 96, 796), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 97, 795], radius=34, fill=255)
    img.paste(Image.new("RGB", (W - 96, 796), (5, 8, 20)),
              (48, 214), mask.point(lambda v: int(v * 0.60)))
    img = frame(img, box, CYAN, 4, 34)
    img = stamp(img)

    img = pill(img, "TÜM KODLAR", 300, MAGENTA, 44, 34)

    d = ImageDraw.Draw(img)
    f_big = F(F_TITLE, 190)
    if text_w(d, "GTA", f_big) > 940:
        f_big = F(F_TITLE, 160)
    w = text_w(d, "GTA", f_big)
    bb = d.textbbox((0, 0), "GTA", font=f_big)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text(((W - w) // 2 - bb[0], 402 - bb[1]), "GTA", font=f_big, fill=WHITE + (255,))
    sh = lay.filter(ImageFilter.GaussianBlur(26))
    img.paste(sh, (0, 0), sh)
    img.paste(lay, (0, 0), lay)

    img = outline_badge(img, "VI", W // 2, 648, CYAN, 92)
    img = yellow_title(img, "28 HİLE KODU", 700, 92, 940)
    img = cyan_line(img, 818, 240)
    img = small_line(img, "Hepsi tek listede, Türkçe açıklamalı", 848, WHITE, 38)

    # swipe hint (arrow on the left of the label)
    d = ImageDraw.Draw(img)
    f = F(F_MED, 36)
    t = "KAYDIR"
    tw_ = text_w(d, t, f)
    total = tw_ + 74
    x0 = (W - total) // 2
    d.text((x0 + 66, 1120), t, font=f, fill=CYAN)
    ax, ay = x0 + 8, 1140
    d.line([(ax, ay), (ax + 34, ay)], fill=CYAN, width=6)
    d.line([(ax + 34, ay), (ax + 22, ay - 12)], fill=CYAN, width=6)
    d.line([(ax + 34, ay), (ax + 22, ay + 12)], fill=CYAN, width=6)

    for i in range(6):
        cx = W // 2 - (6 * 34) // 2 + i * 34 + 12
        if i == 0:
            d.rounded_rectangle([cx - 18, 1204, cx + 18, 1214], radius=5, fill=YELLOW)
        else:
            d.ellipse([cx - 5, 1205, cx + 5, 1215], fill=(245, 248, 255, 90))
    return save(img, "slide-01-cover.jpg")


def slide_list(idx, items, kicker_txt, heading):
    img = base_canvas()
    img = add_art(img, [0, 150, W, 470], radius=0, opacity=0.55, crop_bias=0.10)
    sc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sc)
    for y in range(150, 470):
        sd.line([(0, y), (W, y)], fill=(5, 8, 20, max(70, min(220, int(214 - (y - 150) * 0.30)))))
    img.paste(sc, (0, 0), sc)
    img = stamp(img)
    img = kicker(img, kicker_txt, 152)
    img = yellow_title(img, heading, 196, 84, 955)
    img = cyan_line(img, 306, 200)

    y, gap = 344, 118
    for i, (num, latin, tr) in enumerate(items):
        row_block(img, y + i * gap, num, latin, tr, alt=(i % 2 == 1))

    d = ImageDraw.Draw(img)
    f = F(F_COND, 42)
    t = f"{idx}/6"
    d.text((W - 60 - text_w(d, t, f), 1252), t, font=f, fill=(245, 248, 255, 190))
    d.text((60, 1252), "BAZINO", font=F(F_COND, 42), fill=(245, 248, 255, 110))
    return save(img, f"slide-0{idx}-codes.jpg")


def slide_closing():
    img = base_canvas()
    img = add_art(img, [0, 620, W, H], radius=0, opacity=0.6, crop_bias=0.55)
    sc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sc)
    for y in range(620, H):
        sd.line([(0, y), (W, y)], fill=(5, 8, 20, max(70, min(190, int(60 + (y - 620) * 0.22)))))
    img.paste(sc, (0, 0), sc)
    img = stamp(img)
    img = pill(img, "KAYDET", 300, MAGENTA, 46, 36)
    img = yellow_title(img, "BU LİSTEYİ", 382, 96, 940)
    img = yellow_title(img, "KAYBETME", 494, 96, 940)
    img = cyan_line(img, 620, 220)
    img = small_line(img, "28 kodun tamamı açıklamada", 654, WHITE, 40)
    img = small_line(img, "Kaydet, arkadaşına gönder", 712, CYAN, 40)

    box = [72, 800, W - 72, 1044]
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(box, radius=30, fill=(5, 8, 20, 150),
                                        outline=YELLOW + (255,), width=4)
    img.paste(ov, (0, 0), ov)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(box, radius=30, outline=YELLOW + (120,), width=14)
    glow = glow.filter(ImageFilter.GaussianBlur(18))
    img.paste(glow, (0, 0), glow)

    d = ImageDraw.Draw(img)
    f1 = F(F_TITLE, 58)
    center_text(img, "@bazinopro", 826, f1, YELLOW)
    for txt, yy, col, size, fnt in (("Her hafta yeni GTA hileleri", 918, WHITE, 42, F_MED),
                                    ("Takip et, hiçbir kodu kaçırma", 980, CYAN, 38, F_MED)):
        f = fit_font(d, txt, fnt, size, W - 240)
        center_text(img, txt, yy, f, col)

    bt = [140, 1114, W - 140, 1222]
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(bt, radius=54, fill=YELLOW + (255,))
    glow = ov.filter(ImageFilter.GaussianBlur(24))
    img.paste(glow, (0, 0), glow)
    img.paste(ov, (0, 0), ov)
    d = ImageDraw.Draw(img)
    t4 = "KAYDET + TAKİP ET"
    f4 = fit_font(d, t4, F_TITLE, 46, W - 360)
    w4 = text_w(d, t4, f4)
    bb = d.textbbox((0, 0), t4, font=f4)
    d.text(((W - w4) // 2 - bb[0], 1168 - (bb[3] + bb[1]) // 2), t4, font=f4, fill=(5, 8, 20))
    return save(img, "slide-06-closing.jpg")


if __name__ == "__main__":
    slide_cover()
    slide_list(2, ROWS[0:7],  "BÖLÜM 1 — SİLAH VE CAN",   "KOD 1–7")
    slide_list(3, ROWS[7:14], "BÖLÜM 2 — POLİS VE ARAÇ",  "KOD 8–14")
    slide_list(4, ROWS[14:21],"BÖLÜM 3 — ARAÇLAR",        "KOD 15–21")
    slide_list(5, ROWS[21:28],"BÖLÜM 4 — DÜNYA VE HAREKET","KOD 22–28")
    slide_closing()
