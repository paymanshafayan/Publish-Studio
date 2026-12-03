# -*- coding: utf-8 -*-
"""
BAZINO — GTA hile kodlari karuseli (v2 sablon, 1080x1351)
Her satir: ikon | kod adi | R1 R2 L1 L2 | D-pad sembolleri
28 kod / 5 kod yapragi -> 5 ic slayt + kapak + kapanis = 7 slayt
"""
import json, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1351
NAVY = (5, 8, 20)
YELLOW = (245, 208, 0)
CYAN = (0, 229, 255)
WHITE = (245, 248, 255)
MAGENTA = (177, 74, 255)
CARD = (9, 16, 33)
STRIPE = (13, 22, 44)
GREEN = (35, 200, 90)
RED = (232, 58, 62)
PURPLE = (140, 70, 210)
MUTED = (138, 160, 195)

F = "carousel-df4/fonts/"
f_title = F + "ArchivoBlack.ttf"
f_num = F + "BebasNeue.ttf"
f_bold = F + "Poppins-Bold.ttf"
f_xbold = F + "Poppins-XBold.ttf"
f_body = F + "Montserrat-Bold.ttf"

OUT = "carousel-df4/slides"
os.makedirs(OUT, exist_ok=True)

# ---------------- veri ----------------
# syms: U D L R T O X S  (T=yesil ucgen, O=kirmizi daire, X=mor kare, S=mavi X)
CODES = [
    (1,  "weapon",  "Silah Seti 1 – Serseri",      "R1 R2 L1 L2", "U U D D L R"),
    (2,  "weapon",  "Silah Seti 2 – Profesyonel",   "R1 R1 L1 L1", "L R L R U U"),
    (3,  "weapon",  "Silah Seti 3 – Deli",          "R2 R2 L1 L2", "L L U U R R"),
    (4,  "health",  "Can, Zırh ve 250.000 $",       "R2 L1 R2 R2", "T T O O"),
    (5,  "health",  "Tam Can ve Tam Zırh",          "L1 R1 L1 R2", "L L R R T"),
    (6,  "ammo",    "Sınırsız Mermi",               "L1 R1 O O",   "X U D D"),
    (7,  "raise",   "Aranma Seviyesini Yükselt",    "R1 R1 R2 R2", "O O O O"),
    (8,  "lower",   "Aranma Seviyesini Düşür",      "R1 R1 L1 L2", "O O X X"),
    (9,  "clear",   "Aranma Seviyesini Sıfırla",    "R2 R1 L1 L1", "R R L L"),
    (10, "clear",   "Aranma Seviyesini Sıfırla",    "R1 R2 L2 L1", "T T T T"),
    (11, "police",  "Polisi Yok Et",                "R1 L1 R1 L2", "O O R U"),
    (12, "buzzard", "Buzzard Helikopter Çağır",     "T T L1 L1",   "O O O O"),
    (13, "car",     "Comet Araba Çağır",            "R1 R2 L1 L2", "R R T T"),
    (14, "moto",    "PCJ-600 Motosiklet Çağır",     "R1 L1 R2 R2", "L L O O"),
    (15, "moto2",   "Sanchez Motosiklet Çağır",     "R2 L2 R1 R1", "U U R R"),
    (16, "tank",    "Tank Çağır",                   "L1 L2 R1 R2", "O O T T"),
    (17, "jetpack", "Jetpack Çağır",                "R1 L1 R2 L2", "U U U U"),
    (18, "heli",    "Helikopter Al",                "T R1 L1 L2",  "L R T O"),
    (19, "boat",    "Tekne Al",                     "R1 R1 L1 L2", "L L R R"),
    (20, "truck",   "Çöp Kamyonu Al",               "R2 L1 L2 R1", "T T L L"),
    (21, "limo",    "Limuzin Al",                   "L1 R2 R1 L1", "R R O O"),
    (22, "caddy",   "Golf Arabası Al",              "R2 L2 L1 R1", "U U T T"),
    (23, "weather", "Havayı Değiştir",              "R1 L1 R2 L2", "X X O O"),
    (24, "storm",   "Gök Gürültüsü",                "R2 R1 L2 L1", "U U X X"),
    (25, "slow",    "Ağır Çekim",                   "L2 R1 L1 L1", "O O R R"),
    (26, "swim",    "Hızlı Yüzme",                  "L1 L2 R1 R2", "R R O O"),
    (27, "jump",    "Süper Zıplama",                "T T R1 R2",   "U U O O"),
    (28, "nitro",   "Nitro Oksit",                  "L1 R1 R2 L2", "L L T T"),
]

PER_PAGE = 4
PAGES = [CODES[i:i + PER_PAGE] for i in range(0, len(CODES), PER_PAGE)]


def font(path, size):
    return ImageFont.truetype(path, size)


def tw(d, txt, f):
    b = d.textbbox((0, 0), txt, font=f)
    return b[2] - b[0], b[3] - b[1]


def center(d, txt, f, cy, fill, cx=W // 2):
    w, h = tw(d, txt, f)
    d.text((cx - w / 2, cy - h / 2), txt, font=f, fill=fill)


# ---------------- ikonlar (vektor) ----------------
def icon(d, kind, cx, cy, s=26, col=YELLOW):
    lw = max(2, int(s * 0.13))

    def P(pts, c=col, width=lw):
        d.line([(cx + x * s, cy + y * s) for x, y in pts], fill=c, width=width, joint="curve")

    def E(x0, y0, x1, y1, c=col, width=lw, fill=None):
        d.ellipse([cx + x0 * s, cy + y0 * s, cx + x1 * s, cy + y1 * s], outline=c, width=width, fill=fill)

    def R(x0, y0, x1, y1, c=col, width=lw, fill=None):
        d.rounded_rectangle([cx + x0 * s, cy + y0 * s, cx + x1 * s, cy + y1 * s], radius=s * 0.12,
                            outline=c, width=width, fill=fill)

    if kind == "weapon":
        P([(-0.9, -0.05), (0.55, -0.05)], width=lw + 1)          # namlu
        P([(0.15, -0.05), (0.15, 0.5)])                           # kabza
        P([(-0.55, -0.05), (-0.55, 0.25)])                        # dipcik
        P([(-0.15, -0.35), (0.35, -0.35), (0.35, -0.05)])         # ust gövde
        P([(-0.1, 0.2), (0.45, 0.2)])                             # şarjör
    elif kind == "health":
        E(-0.86, -0.62, -0.02, 0.22, fill=(235, 60, 80), c=(235, 60, 80), width=1)
        E(0.02, -0.62, 0.86, 0.22, fill=(235, 60, 80), c=(235, 60, 80), width=1)
        d.polygon([(cx - 0.86 * s, cy - 0.02 * s), (cx + 0.86 * s, cy - 0.02 * s),
                   (cx, cy + 0.88 * s)], fill=(235, 60, 80))
    elif kind == "ammo":
        for dx in (-0.42, 0.0, 0.42):
            P([(dx, -0.75), (dx, 0.6)], width=lw + 2)
            P([(dx, -0.75), (dx - 0.14, -0.4), (dx + 0.14, -0.4), (dx, -0.75)], width=1, c=col)
    elif kind == "raise":
        P([(-0.7, 0.1), (0, -0.75), (0.7, 0.1)], width=lw + 2)
        P([(-0.7, 0.7), (0, -0.15), (0.7, 0.7)], width=lw + 2)
    elif kind == "lower":
        P([(-0.7, -0.1), (0, 0.75), (0.7, -0.1)], width=lw + 2)
        P([(-0.7, -0.7), (0, 0.15), (0.7, -0.7)], width=lw + 2)
    elif kind == "clear":
        E(-0.85, -0.85, 0.85, 0.85, c=RED, width=lw + 1)
        P([(-0.45, -0.45), (0.45, 0.45)], c=RED, width=lw + 1)
        P([(0.45, -0.45), (-0.45, 0.45)], c=RED, width=lw + 1)
    elif kind == "police":
        d.polygon([(cx, cy - 0.95 * s), (cx + 0.82 * s, cy - 0.52 * s),
                   (cx + 0.66 * s, cy + 0.6 * s), (cx, cy + 0.95 * s),
                   (cx - 0.66 * s, cy + 0.6 * s), (cx - 0.82 * s, cy - 0.52 * s)],
                  outline=CYAN, width=lw + 1)
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + k * math.pi / 5
            rad = (0.46 if k % 2 == 0 else 0.19) * s
            pts.append((cx + rad * math.cos(ang), cy + 0.08 * s + rad * math.sin(ang)))
        d.polygon(pts, fill=CYAN)
    elif kind in ("buzzard", "heli"):
        P([(-0.95, -0.75), (0.95, -0.75)], width=lw + 2)
        P([(-0.28, -0.75), (0.28, -0.75)], width=lw + 4)
        P([(0.0, -0.75), (0.0, -0.36)], width=lw)
        d.polygon([(cx - 0.58 * s, cy - 0.36 * s), (cx + 0.42 * s, cy - 0.36 * s),
                   (cx + 0.6 * s, cy + 0.08 * s), (cx + 0.22 * s, cy + 0.36 * s),
                   (cx - 0.5 * s, cy + 0.36 * s), (cx - 0.62 * s, cy + 0.0 * s)],
                  outline=col, width=lw + 1)
        E(-0.24, -0.3, 0.18, 0.12, c=CYAN, width=2)
        P([(0.56, -0.22), (0.98, -0.22)], width=lw + 1)
        P([(0.9, -0.55), (0.9, 0.1)], width=lw)
        P([(-0.4, 0.36), (-0.4, 0.6)], width=2)
        P([(0.1, 0.36), (0.1, 0.6)], width=2)
        P([(-0.66, 0.6), (0.36, 0.6)], width=2)
    elif kind == "tank":
        R(-0.95, 0.0, 0.95, 0.42, width=lw + 1)
        R(-0.45, -0.52, 0.35, 0.0, width=lw + 1)
        P([(0.33, -0.26), (0.98, -0.26)], width=lw + 2)
        P([(-0.95, 0.0), (0.95, 0.0)], width=lw)
        for xx in (-0.64, -0.21, 0.21, 0.64):
            E(xx - 0.15, 0.42, xx + 0.15, 0.66, width=2, c=col)
    elif kind in ("car", "limo"):
        w_ = 0.9 if kind == "limo" else 0.72
        P([(-w_, 0.28), (-w_ * 0.62, -0.3), (w_ * 0.55, -0.3), (w_, 0.28)], width=lw + 1)
        P([(-w_, 0.28), (w_, 0.28)], width=lw + 1)
        P([(-w_ * 0.45, -0.28), (-w_ * 0.3, 0.02)], width=2)
        P([(w_ * 0.25, -0.28), (w_ * 0.4, 0.02)], width=2)
        E(-w_ * 0.92, 0.15, -w_ * 0.5, 0.57, fill=col, width=1)
        E(w_ * 0.5, 0.15, w_ * 0.92, 0.57, fill=col, width=1)
    elif kind == "truck":
        R(-0.9, -0.55, -0.05, 0.2, width=lw + 1)                # kasa
        P([(-0.05, 0.2), (0.85, 0.2), (0.85, -0.1), (0.45, -0.1), (0.4, -0.45), (-0.05, -0.45), (-0.05, 0.2)], width=lw + 1)
        E(0.15, -0.4, 0.6, -0.1, width=2)
        E(-0.65, 0.12, -0.3, 0.47, fill=col, width=1)
        E(0.45, 0.12, 0.8, 0.47, fill=col, width=1)
    elif kind == "caddy":
        P([(-0.85, 0.3), (0.85, 0.3)], width=lw + 1)
        P([(0.6, 0.3), (0.6, -0.62), (-0.05, -0.62)], width=lw + 1)
        R(-0.9, 0.0, 0.42, 0.3, width=lw)
        E(-0.74, 0.12, -0.38, 0.48, fill=col, width=1)
        E(0.24, 0.12, 0.6, 0.48, fill=col, width=1)
    elif kind in ("moto", "moto2"):
        E(-0.85, 0.15, -0.25, 0.75, width=lw + 1)
        E(0.25, 0.15, 0.85, 0.75, width=lw + 1)
        P([(-0.55, 0.45), (-0.1, -0.15), (0.5, -0.15), (0.55, 0.45)], width=lw + 1)
        P([(0.2, -0.15), (0.2, -0.6), (0.6, -0.6)])
    elif kind == "jetpack":
        R(-0.7, -0.25, -0.05, 0.85, c=CYAN)
        R(0.05, -0.25, 0.7, 0.85, c=CYAN)
        P([(-0.38, 0.85), (-0.38, 1.05)], c=YELLOW, width=3)
        P([(0.38, 0.85), (0.38, 1.05)], c=YELLOW, width=3)
    elif kind == "boat":
        d.polygon([(cx - 0.9 * s, cy + 0.1 * s), (cx + 0.9 * s, cy + 0.1 * s),
                   (cx + 0.5 * s, cy + 0.62 * s), (cx - 0.5 * s, cy + 0.62 * s)], outline=col, width=lw + 1)
        P([(0.0, 0.1), (0.0, -0.8)], width=lw + 1)
        d.polygon([(cx + 0.02 * s, cy - 0.78 * s), (cx + 0.62 * s, cy - 0.2 * s),
                   (cx + 0.02 * s, cy - 0.02 * s)], outline=col, width=lw)
        P([(-0.75, 0.78), (-0.45, 0.6), (-0.15, 0.78), (0.15, 0.6), (0.45, 0.78), (0.75, 0.6)], c=CYAN, width=2)
    elif kind == "weather":
        E(-0.75, -0.72, 0.25, 0.28, c=YELLOW, width=2)               # gunes
        for ang in range(0, 360, 45):
            import math as _m
            x0 = cx + 0.47 * s * _m.cos(_m.radians(ang))
            x1 = cx + 0.72 * s * _m.cos(_m.radians(ang))
            y0 = cy - 0.22 * s + 0.47 * s * _m.sin(_m.radians(ang))
            y1 = cy - 0.22 * s + 0.72 * s * _m.sin(_m.radians(ang))
            d.line([(x0, y0), (x1, y1)], fill=YELLOW, width=2)
        E(-0.2, 0.0, 0.9, 0.55, c=CYAN, width=3)                     # bulut
        E(-0.55, 0.12, 0.35, 0.55, c=CYAN, width=3)
    elif kind == "storm":
        E(-0.82, -0.72, 0.02, -0.02, width=lw + 1, c=CYAN)
        E(-0.28, -0.62, 0.56, 0.16, width=lw + 1, c=CYAN)
        E(0.04, -0.56, 0.82, 0.06, width=lw + 1, c=CYAN)
        P([(-0.78, -0.02), (0.78, -0.02)], width=lw + 1, c=CYAN)
        d.polygon([(cx + 0.1 * s, cy + 0.06 * s), (cx - 0.2 * s, cy + 0.6 * s),
                   (cx + 0.04 * s, cy + 0.58 * s), (cx - 0.1 * s, cy + 0.98 * s),
                   (cx + 0.28 * s, cy + 0.4 * s), (cx + 0.04 * s, cy + 0.42 * s)],
                  fill=YELLOW)
    elif kind == "slow":
        E(-0.8, -0.8, 0.8, 0.8, c=CYAN)
        P([(0.0, -0.8), (0.0, 0.0), (0.55, 0.4)], c=CYAN, width=lw + 1)
    elif kind == "swim":
        for dy in (-0.45, 0.0, 0.45):
            P([(-0.9, dy), (-0.45, dy - 0.25), (0.0, dy), (0.45, dy - 0.25), (0.9, dy)], c=CYAN, width=lw)
    elif kind == "jump":
        P([(-0.55, 0.6), (0.0, -0.75), (0.55, 0.6)], width=lw + 1)
        P([(-0.9, -0.6), (-0.35, -0.6)], width=lw)
        P([(0.35, -0.6), (0.9, -0.6)], width=lw)
    elif kind == "nitro":
        P([(-0.6, -0.7), (-0.6, 0.75)], width=lw + 2)
        P([(0.0, -0.7), (0.0, 0.75)], width=lw + 2)
        P([(0.6, -0.7), (0.6, 0.75)], width=lw + 2)
        P([(-0.6, -0.7), (-0.35, -0.95)], width=2)
        P([(0.6, -0.7), (0.85, -0.95)], width=2)
    else:
        E(-0.6, -0.6, 0.6, 0.6)


def sym(d, kind, cx, cy, r=17):
    """D-pad sembolu"""
    lw = 6
    if kind == "U":
        d.line([(cx, cy + r), (cx, cy - r)], fill=(15, 18, 26), width=lw)
        d.polygon([(cx, cy - r - 7), (cx - 11, cy - r + 6), (cx + 11, cy - r + 6)], fill=(15, 18, 26))
    elif kind == "D":
        d.line([(cx, cy - r), (cx, cy + r)], fill=(15, 18, 26), width=lw)
        d.polygon([(cx, cy + r + 7), (cx - 11, cy + r - 6), (cx + 11, cy + r - 6)], fill=(15, 18, 26))
    elif kind == "L":
        d.line([(cx + r, cy), (cx - r, cy)], fill=(15, 18, 26), width=lw)
        d.polygon([(cx - r - 7, cy), (cx - r + 6, cy - 11), (cx - r + 6, cy + 11)], fill=(15, 18, 26))
    elif kind == "R":
        d.line([(cx - r, cy), (cx + r, cy)], fill=(15, 18, 26), width=lw)
        d.polygon([(cx + r + 7, cy), (cx + r - 6, cy - 11), (cx + r - 6, cy + 11)], fill=(15, 18, 26))
    elif kind == "T":
        d.polygon([(cx, cy - r - 4), (cx - r, cy + r - 4), (cx + r, cy + r - 4)], outline=GREEN, width=0, fill=None)
        d.line([(cx, cy - r - 4), (cx - r, cy + r - 4), (cx + r, cy + r - 4), (cx, cy - r - 4)], fill=GREEN, width=6, joint="curve")
    elif kind == "O":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=RED, width=6)
    elif kind == "X":
        d.rounded_rectangle([cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2], radius=5, outline=PURPLE, width=6)
    elif kind == "S":
        d.line([(cx - r + 2, cy - r + 2), (cx + r - 2, cy + r - 2)], fill=CYAN, width=6)
        d.line([(cx + r - 2, cy - r + 2), (cx - r + 2, cy + r - 2)], fill=CYAN, width=6)


# ---------------- taban ----------------
def base():
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(5 + t * 8), int(8 + t * 13), int(20 + t * 26)))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse([-120, 300, 480, 980], fill=(177, 74, 255, 46))
    g.ellipse([600, 620, 1240, 1330], fill=(0, 229, 255, 42))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    return img


def lockup(img):
    p = "carousel-template-v2/bazino-lockup-top.png"
    if os.path.exists(p):
        lg = Image.open(p).convert("RGBA")
        rat = 300 / lg.width
        lg = lg.resize((300, int(lg.height * rat)), Image.LANCZOS)
        img.paste(lg, ((W - lg.width) // 2, 26), lg)
    return img


def diagonal(img):
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(-H, W, 54):
        d.polygon([(i, H), (i + 22, H), (i + 22 + H, 0), (i + H, 0)], fill=(255, 255, 255, 7))
    return img


def footer(img, page, total, label):
    d = ImageDraw.Draw(img)
    d.line([(60, H - 92), (W - 60, H - 92)], fill=(255, 255, 255, 34), width=2)
    center(d, "KAYDET  •  TAKİP ET  •  @bazinopro", font(f_bold, 27), H - 52, YELLOW)
    t = f"{page}/{total}"
    f = font(f_num, 30)
    w, _ = tw(d, t, f)
    d.text((W - 60 - w, H - 52 - 16), t, font=f, fill=MUTED)
    return img


# ---------------- slayt: kapak ----------------
def slide_cover(idx, total):
    img = diagonal(base())
    d = ImageDraw.Draw(img)
    center(d, "GTA İÇİN 28 HİLE KODU", font(f_title, 70), 230, YELLOW)
    center(d, "İKON  •  BUTON  •  YÖN  •  TEK REHBER", font(f_bold, 25), 300, CYAN)

    d.rounded_rectangle([70, 350, W - 70, 800], radius=30, fill=CARD, outline=CYAN, width=3)
    center(d, "HER KOD 4 PARÇADAN OLUŞUR", font(f_bold, 30), 400, WHITE)

    # ornek satir (referans gibi)
    ry = 450
    d.rounded_rectangle([100, ry, W - 100, ry + 150], radius=22, fill=STRIPE, outline=(0, 229, 255, 100), width=2)
    d.rounded_rectangle([118, ry + 16, 178, ry + 134], radius=14, fill=YELLOW)
    center(d, "4", font(f_num, 66), ry + 75, NAVY, cx=148)
    d.ellipse([198, ry + 34, 276, ry + 112], fill=(13, 24, 46), outline=CYAN, width=3)
    icon(d, "health", 237, ry + 73, 22)
    d.text((296, ry + 22), "Can, Zırh ve 250.000 $", font=font(f_bold, 32), fill=WHITE)
    bx = 296
    for b in ["R2", "L1", "R2", "R2"]:
        d.rounded_rectangle([bx, ry + 74, bx + 84, ry + 126], radius=14, fill=(238, 242, 250))
        w, h = tw(d, b, font(f_xbold, 26))
        d.text((bx + (84 - w) / 2, ry + 74 + (52 - h) / 2 - 3), b, font=font(f_xbold, 26), fill=(12, 14, 20))
        bx += 92
    for i, sm in enumerate(["T", "T", "O", "O"]):
        sym(d, sm, 730 + i * 54, ry + 100, 17)

    # 4 sutun aciklama
    labels = [("1", "SAYI"), ("2", "İKON"), ("3", "BUTONLAR"), ("4", "YÖNLER")]
    colors = [YELLOW, CYAN, WHITE, MAGENTA]
    for i, (n, t) in enumerate(labels):
        cx = 140 + i * 265
        d.ellipse([cx - 34, 620, cx + 34, 688], fill=NAVY, outline=colors[i], width=3)
        center(d, n, font(f_num, 40), 651, colors[i], cx=cx)
        center(d, t, font(f_bold, 22), 716, colors[i], cx=cx)

    d.rounded_rectangle([60, 770, W - 60, 918], radius=24, fill=CARD, outline=(245, 208, 0, 150), width=2)
    for i, b in enumerate(["R1", "R2", "L1", "L2"]):
        bx = 86 + i * 104
        d.rounded_rectangle([bx, 800, bx + 92, 858], radius=15, fill=(240, 243, 250))
        d.text((bx + 46, 829), b, font=font(f_xbold, 30), fill=(12, 14, 20), anchor="mm")
    for i, sm in enumerate(["U", "D", "L", "R", "T", "O", "X"]):
        bx = 512 + i * 68
        d.rounded_rectangle([bx, 800, bx + 58, 858], radius=14, fill=(240, 243, 250))
        sym(d, sm, bx + 29, 829, 16)
    center(d, "PlayStation kolunda aynen bas", font(f_body, 21), 887, MUTED)

    center(d, "KAYDIR", font(f_title, 46), 968, YELLOW, cx=W // 2 - 55)
    d.rounded_rectangle([W // 2 + 35, 944, W // 2 + 165, 992], radius=24, outline=YELLOW, width=3)
    sym(d, "R", W // 2 + 100, 968, 20, )
    d.rounded_rectangle([250, 1020, W - 250, 1100], radius=40, fill=YELLOW)
    center(d, "7 SAYFA • 28 KOD", font(f_xbold, 36), 1060, NAVY)
    footer(img, idx, total, "GTA HİLE REHBERİ")
    return lockup(img)


# ---------------- slayt: kod listesi ----------------
def slide_list(page_no, rows, idx, total):
    img = diagonal(base())
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([60, 130, W - 60, 232], radius=22, fill=CARD, outline=YELLOW, width=3)
    center(d, f"GTA HİLE KODLARI  •  {rows[0][0]}–{rows[-1][0]}", font(f_xbold, 40), 181, YELLOW)

    top = 258
    rh = 218
    gap = 16
    for i, (no, ic, name, btns, syms) in enumerate(rows):
        y = top + i * (rh + gap)
        d.rounded_rectangle([52, y, W - 52, y + rh], radius=22, fill=CARD if i % 2 == 0 else STRIPE,
                            outline=(0, 229, 255, 80), width=2)
        # 1) numara
        d.rounded_rectangle([66, y + 14, 162, y + rh - 14], radius=18, fill=YELLOW)
        center(d, str(no), font(f_num, 88), y + rh // 2 - 3, NAVY, cx=114)
        # 2) ikon
        d.ellipse([176, y + 12, 272, y + 108], fill=(13, 24, 46), outline=CYAN, width=3)
        icon(d, ic, 224, y + 60, 25)
        # ad
        fs = 36
        while tw(d, name, font(f_bold, fs))[0] > 720 and fs > 22:
            fs -= 1
        d.text((292, y + 26), name, font=font(f_bold, fs), fill=WHITE)
        # 3) butonlar (beyaz cipler)
        bx = 292
        by = y + 104
        bh = 58
        for b in btns.split():
            if b in ("R1", "R2", "L1", "L2"):
                d.rounded_rectangle([bx, by, bx + 84, by + bh], radius=15, fill=(240, 243, 250),
                                    outline=(205, 214, 232), width=2)
                d.text((bx + 42, by + bh / 2 + 1), b, font=font(f_xbold, 29), fill=(12, 14, 20), anchor="mm")
                bx += 92
            else:  # sekil butonu (O / X / T / S)
                d.rounded_rectangle([bx, by, bx + 66, by + bh], radius=15, fill=(240, 243, 250),
                                    outline=(205, 214, 232), width=2)
                sym(d, b, bx + 33, by + bh / 2, 18)
                bx += 74
        # 4) yon sembolleri — beyaz nbar uzerinde
        n_syms = len(syms.split())
        px0 = 690
        px1 = W - 70
        d.rounded_rectangle([px0, by - 2, px1, by + bh + 2], radius=16, fill=(240, 243, 250),
                            outline=(205, 214, 232), width=2)
        step = (px1 - px0 - 40) / max(n_syms, 1)
        for i, sm in enumerate(syms.split()):
            sym(d, sm, px0 + 20 + step * (i + 0.5), by + bh / 2, 17)

    footer(img, idx, total, "KAYDET • HER GÜN YENİ TÜYO")
    return lockup(img)


# ---------------- slayt: kapanis ----------------
def slide_end(idx, total):
    img = diagonal(base())
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([70, 170, W - 70, 560], radius=30, fill=CARD, outline=YELLOW, width=4)
    center(d, "BU LİSTEYİ", font(f_bold, 44), 240, CYAN)
    center(d, "KAYBETME", font(f_title, 104), 330, YELLOW)
    center(d, "Her gün yeni bir GTA tüyosu", font(f_bold, 32), 430, WHITE)
    center(d, "için @bazinopro'yu takip et", font(f_bold, 32), 478, WHITE)

    d.rounded_rectangle([150, 620, W - 150, 730], radius=55, fill=YELLOW)
    center(d, "TAKİP ET", font(f_xbold, 54), 675, NAVY)
    d.rounded_rectangle([150, 762, W - 150, 872], radius=55, outline=CYAN, width=4)
    center(d, "GÖNDERİYİ KAYDET", font(f_xbold, 44), 817, CYAN)

    demos = ["weapon", "health", "ammo", "car", "heli", "weather", "nitro"]
    x = 118
    for k in demos:
        d.ellipse([x - 40, 940, x + 40, 1020], fill=CARD, outline=(255, 255, 255, 60), width=2)
        icon(d, k, x, 980, 22)
        x += 132
    center(d, "28 KOD • 7 SAYFA • TEK GÖNDERİ", font(f_body, 24), 1085, MUTED)
    footer(img, idx, total, "BAZINO GAMING")
    return lockup(img)


def main():
    total = len(PAGES) + 2
    imgs = [("slide-01-cover", slide_cover(1, total))]
    for p, rows in enumerate(PAGES):
        imgs.append((f"slide-{p + 2:02d}-codes", slide_list(p + 1, rows, p + 2, total)))
    imgs.append((f"slide-{total:02d}-closing", slide_end(total, total)))

    manifest = []
    for name, im in imgs:
        p = f"{OUT}/{name}.jpg"
        im.convert("RGB").save(p, "JPEG", quality=92, optimize=True)
        manifest.append({"file": p, "w": W, "h": H})
        print("ok", p)
    json.dump({"slides": manifest, "total": total, "codes": len(CODES)},
              open("carousel-df4/slides-manifest-codes.json", "w"), indent=2)
    print("TOTAL", total)


if __name__ == "__main__":
    main()
