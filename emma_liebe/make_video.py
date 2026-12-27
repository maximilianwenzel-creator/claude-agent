"""Romantischer Pixel-Art Liebesgruss fuer Emma: sechs Gruende in einem goldenen Medaillon,
Nachthimmel, Gluehwuermchen, Rosenblaetter. Ton: vom Nutzer gelieferter Clip (src/sound.wav), zweimal geblendet.
Aufruf: python3 make_video.py [ausgabe.mp4]
"""
import importlib.util, math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("xm", os.path.join(HERE, "..", "emma_xmas", "make_video.py"))
xm = importlib.util.module_from_spec(spec); spec.loader.exec_module(xm)   # Tiere, Herz, Schriftstil wiederverwenden
xm.hat = lambda *a, **k: None                                           # keine Weihnachtsmuetzen
xm.shadow = lambda d, cx, fy, rx: d.ellipse([cx - rx, fy - 2, cx + rx, fy + 2], fill=(20, 8, 30, 170))

W, H, TW, TH, FPS = 180, 320, 540, 960, 12
OUT = sys.argv[1] if len(sys.argv) > 1 else "liebesgruss_emma.mp4"
SR, CLIP, CF = 44100, 22.9, 2.0      # nutzbarer Teil des Clips (danach TikTok-Abspann), Ueberblendung
DUR = 2 * CLIP - CF
CX, CY, RX, RY = 90, 152, 62, 58      # Medaillon
rng = random.Random(14)
K = (40, 12, 40, 255)
HEARTC, HEARTL = (230, 40, 90, 255), (255, 170, 200, 255)
SKIN, SKIN_D = (242, 204, 178, 255), (150, 90, 80, 255)
HAIR, HAIR_L, HAIR_D = (112, 64, 40, 255), (160, 100, 62, 255), (70, 38, 26, 255)

def clamp(v): return max(0.0, min(1.0, v))
def ease(v): v = clamp(v); return 1 - (1 - v) ** 3

# ---------- Hintergrund, Medaillon ----------
def make_bg():
    img = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(img)
    top, bot = np.array((8, 6, 26)), np.array((74, 22, 64))
    for y in range(H):
        band = min(7, int(y / 290 * 8)) / 7
        d.line([(0, y), (W, y)], fill=tuple(int(v) for v in top + (bot - top) * band) + (255,))
    d.ellipse([146, 14, 170, 38], fill=(246, 232, 214), outline=(210, 180, 170))
    d.ellipse([140, 10, 162, 32], fill=(8, 6, 26))          # Sichelmond
    for x in range(W):
        y = 294 + round(4 * math.sin(x / 23 + 1) + 3 * math.sin(x / 9))
        d.line([(x, y), (x, H)], fill=(22, 8, 28))
    return img

def make_frame():
    inner = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(inner)
    for r in range(RX, 0, -2):                                # dunkler Innenverlauf
        k = r / RX
        d.ellipse([CX - r, CY - r * RY / RX, CX + r, CY + r * RY / RX],
                  fill=(int(46 - 30 * k), int(16 - 10 * k), int(54 - 30 * k), 255))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse([CX - RX + 3, CY - RY + 3, CX + RX - 3, CY + RY - 3], fill=255)
    border = Image.new("RGBA", (W, H), (0, 0, 0, 0)); b = ImageDraw.Draw(border)
    b.ellipse([CX - RX, CY - RY, CX + RX, CY + RY], outline=(150, 100, 40, 255), width=3)
    b.ellipse([CX - RX + 1, CY - RY + 1, CX + RX - 1, CY + RY - 1], outline=(255, 214, 120, 255), width=1)
    for x, y in [(CX, CY - RY), (CX, CY + RY), (CX - RX, CY), (CX + RX, CY)]:
        b.polygon([(x, y - 4), (x + 4, y), (x, y + 4), (x - 4, y)], fill=(255, 214, 120, 255), outline=(150, 100, 40, 255))
    xm.heart(b, CX - 3, CY - RY - 12, 1, HEARTC)
    return inner, mask, border

BG = make_bg()
INNER, MASK, BORDER = make_frame()
STARS = [(rng.randrange(W), rng.randrange(0, 290), rng.random() * 6) for _ in range(60)]
FLIES = [(rng.uniform(0, W), rng.uniform(200, 310), rng.random() * 6, rng.uniform(0.3, 0.8)) for _ in range(22)]
PETALS = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(10, 18), rng.random() * 6) for _ in range(28)]

def mini_sparkle(d, x, y, r, col=(255, 250, 220, 255)):
    x, y = int(x), int(y)
    d.line([(x - r, y), (x + r, y)], fill=col); d.line([(x, y - r), (x, y + r)], fill=col)

def heartbeat(t):
    p = t % 1.2
    return p < 0.12 or 0.25 < p < 0.37

def big_heart(d, s, dx=0, cols=range(7), x0=None, y0=None):
    x0 = CX - 3.5 * s if x0 is None else x0
    y0 = CY - 3 * s if y0 is None else y0
    for j, row in enumerate(xm.HEART):
        for i, ch in enumerate(row):
            if ch == "1" and i in cols:
                c = HEARTL if (j == 1 and i in (1, 2)) else HEARTC
                d.rectangle([x0 + dx + i * s, y0 + j * s, x0 + dx + i * s + s - 1, y0 + j * s + s - 1], fill=c)

# ---------- Vignetten im Medaillon (t = Zeit seit Beginn des Abschnitts) ----------
def v_heart(lay, d, t):
    s = 6 if heartbeat(t) else 5
    d.ellipse([CX - 40, CY - 34, CX + 40, CY + 34], fill=(120, 20, 60, 70))
    big_heart(d, s)

def v_stars(lay, d, t):
    pts = []
    for k in range(16):
        u = 2 * math.pi * k / 16
        pts.append((CX + 2.4 * 16 * math.sin(u) ** 3,
                    CY - 4 - 2.4 * (13 * math.cos(u) - 5 * math.cos(2 * u) - 2 * math.cos(3 * u) - math.cos(4 * u))))
    n = min(16, int(t / 0.17) + 1)
    for i in range(1, n + (1 if n == 16 else 0)):
        d.line([pts[i - 1], pts[i % 16]], fill=(210, 170, 90, 170))
    for i in range(n):
        x, y = pts[i]
        tw = math.sin(t * 5 + i) > 0
        mini_sparkle(d, x, y, 2 if tw else 1)
    if n == 16:
        xm.heart(d, CX - 3, CY - 6, 1, HEARTC)

def v_eyes(lay, d, t):
    shine = t > 1.5                                   # nach dem Kompliment funkeln die Augen
    for s in (-1, 1):
        x, y = CX + s * 23, CY
        d.arc([x - 14, y - 22, x + 14, y - 8], 200, 340, fill=HAIR_D, width=2)   # Augenbraue
        if 0.9 < t < 1.05:
            d.arc([x - 15, y - 6, x + 15, y + 6], 0, 180, fill=K, width=2)
            continue
        d.ellipse([x - 15, y - 9, x + 15, y + 9], fill=(250, 244, 240, 255), outline=K)
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(40, 130, 70, 255))
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(90, 196, 108, 255) if shine else (64, 160, 88, 255))
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(20, 16, 24, 255))
        d.rectangle([x - 4, y - 5, x - 2, y - 3], fill=(255, 255, 255, 255))
        d.point((x + 3, y + 2), fill=(255, 255, 255, 255))
        d.arc([x - 15, y - 9, x + 15, y + 9], 190, 350, fill=K, width=2)       # Oberlid
        for lx in (-12, -6, 0):
            d.line([(x + s * lx, y - 9), (x + s * lx - s * 2, y - 13)], fill=K)
        d.line([(x - 8, y + 13), (x - 4, y + 13)], fill=(240, 120, 150, 255))   # Roeten
        d.line([(x + 4, y + 13), (x + 8, y + 13)], fill=(240, 120, 150, 255))
    if shine:
        for i in range(8):
            a = i * math.pi / 4 + t
            r = 30 + 6 * math.sin(t * 4 + i)
            if math.sin(t * 6 + i * 1.7) > -0.2:
                mini_sparkle(d, CX + r * 1.5 * math.cos(a), CY + r * math.sin(a) * 0.9, 2)

def curl(d, x, y, r=3):
    d.ellipse([x - r, y - r, x + r, y + r], fill=HAIR, outline=HAIR_D)
    d.point((x - 1, y - 1), fill=HAIR_L)

def v_wind(lay, d, t):
    hx, hy = CX + 10, CY - 2
    for k in range(5):                                # wehende Locken hinter dem Kopf
        sx, sy = hx - 10 + k * 2, hy - 8 + k * 5
        for i in range(6):
            wind = (2 + i * 1.6) * math.sin(t * 3.2 + k + i * 0.5) + i * 3.5
            curl(d, sx - wind, sy + i * 5, 3)
    d.ellipse([hx - 15, hy - 15, hx + 15, hy + 15], fill=SKIN, outline=SKIN_D)
    for a in range(150, 330, 22):                     # Lockenkappe
        r = math.radians(a)
        curl(d, hx + 14 * math.cos(r), hy + 14 * math.sin(r), 5)
    d.arc([hx + 4, hy - 3, hx + 10, hy + 1], 200, 340, fill=K, width=1)      # geschlossenes, laechelndes Auge
    d.line([(hx + 5, hy + 4), (hx + 9, hy + 4)], fill=(240, 120, 150, 255))
    d.arc([hx + 6, hy + 4, hx + 13, hy + 10], 20, 140, fill=K)
    for i in range(6):                                # Windlinien
        y = CY - 40 + i * 15
        x = (CX + 60 - (t * 70 + i * 37) % 130)
        d.line([(x, y), (x + 10 + (i % 3) * 4, y)], fill=(200, 190, 230, 150))
    for i in range(5):
        x = (CX + 60 - (t * 50 + i * 29) % 125)
        y = CY - 30 + i * 13 + 4 * math.sin(t * 3 + i)
        d.rectangle([x, y, x + 1, y + (i % 2)], fill=(240, 90, 120, 255))

def v_pets(lay, d, t):
    d.ellipse([CX - 50, CY + 30, CX + 50, CY + 46], fill=(56, 24, 60, 255))
    cols = ((168, 92, 48, 255), (112, 58, 32, 255), (214, 150, 96, 255))
    spr = xm.dachshund_sprite(cols, t, 0.5, False, t % 2.0).transpose(Image.FLIP_LEFT_RIGHT)
    fx, fy = CX - 22, CY + 38
    xm.shadow(d, fx, fy, 16)
    lay.alpha_composite(spr, (fx - (xm.SPR_W - 1 - xm.SPR_CX), fy - xm.SPR_FY))
    xm.kitten(d, CX + 30, CY + 38, (200, 200, 210, 255), (150, 150, 165, 255), (255, 255, 255, 255), t, 1.3, (t + 1) % 2.0)
    for i in range(4):
        a = (t * 0.7 + i / 4) % 1
        xm.heart(d, CX + 2 + round(4 * math.sin(a * 9 + i)), int(CY + 10 - a * 50), 1, HEARTC)

def v_listen(lay, d, t):
    lx = CX - 42
    d.ellipse([lx - 14, CY - 44, lx + 14, CY - 16], fill=(255, 210, 120, 60))
    d.line([(lx, CY - 30), (lx, CY + 40)], fill=(20, 10, 24, 255), width=2)
    d.rectangle([lx - 3, CY - 34, lx + 3, CY - 28], fill=(255, 220, 140, 255), outline=(20, 10, 24, 255))
    sil = (26, 12, 34, 255)
    d.rectangle([CX - 30, CY + 6, CX + 36, CY + 9], fill=sil)                 # Lehne
    d.rectangle([CX - 32, CY + 22, CX + 38, CY + 25], fill=sil)               # Sitz
    for x in (CX - 28, CX + 33):
        d.line([(x, CY + 25), (x, CY + 38)], fill=sil, width=2)
    d.rounded_rectangle([CX - 18, CY + 2, CX - 2, CY + 24], radius=5, fill=sil)   # er
    d.ellipse([CX - 17, CY - 12, CX - 3, CY + 2], fill=sil)
    d.rounded_rectangle([CX + 4, CY + 4, CX + 20, CY + 24], radius=5, fill=sil)   # sie, Kopf geneigt
    d.ellipse([CX + 3, CY - 9, CX + 17, CY + 5], fill=sil)
    for a in range(180, 380, 30):
        r = math.radians(a)
        d.ellipse([CX + 10 + 8 * math.cos(r) - 3, CY - 2 + 8 * math.sin(r) - 3,
                   CX + 10 + 8 * math.cos(r) + 3, CY - 2 + 8 * math.sin(r) + 3], fill=sil)
    d.arc([CX - 18, CY - 13, CX - 2, CY + 3], 200, 280, fill=(120, 80, 70, 255))  # Licht von der Laterne
    p = t % 2.4
    if p < 1.4:                                       # Sorgenknaeuel ...
        r = 3 + p * 4
        pts = [(CX - 10 + r * math.cos(k * 2.3 + t * 3), CY - 28 + r * 0.8 * math.sin(k * 2.3 + t * 3)) for k in range(9)]
        d.line(pts, fill=(170, 160, 180, 255))
    else:                                             # ... wird zum Herz
        y = CY - 28 - (p - 1.4) * 16
        xm.heart(d, CX - 17, int(y), 2, HEARTC)

def v_rose(lay, d, t):
    off = round(24 * (1 - ease(t / 1.0)))
    sway = round(math.sin(t * 2) * 1.5)
    d.line([(CX, CY + 48), (CX + sway, CY + off)], fill=(40, 120, 60, 255), width=2)
    d.ellipse([CX - 12, CY + 20 + off // 2, CX, CY + 26 + off // 2], fill=(50, 140, 70, 255), outline=(20, 70, 36, 255))
    d.ellipse([CX + 2, CY + 30 + off // 2, CX + 14, CY + 36 + off // 2], fill=(50, 140, 70, 255), outline=(20, 70, 36, 255))
    bx, by = CX + sway, CY - 8 + off
    d.ellipse([bx - 11, by - 9, bx + 11, by + 9], fill=(196, 26, 58, 255), outline=(110, 10, 34, 255))
    d.ellipse([bx - 7, by - 7, bx + 7, by + 5], fill=(224, 46, 80, 255))
    d.arc([bx - 5, by - 5, bx + 5, by + 3], 180, 420, fill=(140, 14, 44, 255))
    d.arc([bx - 3, by - 3, bx + 3, by + 1], 0, 270, fill=(140, 14, 44, 255))
    d.point((bx - 6, by - 5), fill=(255, 150, 170, 255))
    if t > 1.1:                                       # die kleine Geste loest viel aus
        p = ((t - 1.1) % 1.3) / 1.3
        for i in range(8):
            a = i * math.pi / 4
            xm.heart(d, int(bx - 3 + p * 44 * math.cos(a)), int(by - 3 + p * 40 * math.sin(a)), 1, HEARTC)
        mini_sparkle(d, bx + 13, by - 11, 2 if p < 0.5 else 1)

def v_twirl(lay, d, t):
    for gy in range(CY - 6, CY + 60, 9):              # Lockenmeer
        for gx in range(CX - 66 + (gy // 9 % 2) * 5, CX + 66, 10):
            d.arc([gx - 5, gy - 5, gx + 5, gy + 5], 0, 300, fill=HAIR, width=2)
            d.arc([gx - 2, gy - 2, gx + 2, gy + 2], 90, 360, fill=HAIR_L)
    ax, ay = CX + 4, CY - 34
    tau = t % 2.4                                     # Finger zieht eine Locke lang, sie federt zurueck
    s = tau / 0.8 * 18 if tau < 0.8 else 18 * math.exp(-4 * (tau - 0.8)) * math.cos(14 * (tau - 0.8))
    L = 18 + s
    pts = [(ax + 4 * math.sin(2 * math.pi * 4 * u), ay + L * u) for u in np.linspace(0, 1, 60)]
    d.line(pts, fill=HAIR_D, width=3); d.line(pts, fill=HAIR_L, width=1)
    ex, ey = pts[-1]
    fo = 0 if tau < 0.8 else (tau - 0.8) * 70
    d.rounded_rectangle([ex + 1 + fo, ey - 3, ex + 26 + fo, ey + 3], radius=3, fill=SKIN, outline=SKIN_D)
    d.rectangle([ex + 2 + fo, ey - 2, ex + 5 + fo, ey + 2], fill=(250, 214, 210, 255))       # Fingernagel
    if 0.8 < tau < 1.8:
        k = (tau - 0.8)
        xm.heart(d, int(ax + 10), int(ay + 8 - k * 20), 1, HEARTC)
        xm.heart(d, int(ax - 16), int(ay + 14 - k * 16), 1, HEARTC)

def v_halves(lay, d, t):
    dx = round(32 * (1 - ease(t / 1.6)))
    s = 6 if (t > 1.9 and heartbeat(t)) else 5
    if t > 1.6:
        k = clamp(1 - (t - 1.6) / 0.8)
        if k > 0:
            d.ellipse([CX - 50, CY - 44, CX + 50, CY + 44], fill=(255, 200, 220, int(140 * k)))
        for i in range(6):
            a = i * math.pi / 3 + t
            mini_sparkle(d, CX + 44 * math.cos(a), CY + 38 * math.sin(a), 2 if math.sin(t * 6 + i) > 0 else 1)
    big_heart(d, s, -dx, range(0, 4))
    big_heart(d, s, dx, range(3, 7))

def v_end(lay, d, t):
    d.ellipse([CX - 44, CY - 38, CX + 44, CY + 38], fill=(150, 20, 70, 80))
    big_heart(d, 7 if heartbeat(t) else 6)
    for i in range(8):
        a = i * math.pi / 4 + t * 0.6
        mini_sparkle(d, CX + 48 * math.cos(a), CY + 42 * math.sin(a), 2 if math.sin(t * 5 + i) > 0 else 1)

# ---------- echte Fotos, verpixelt im Medaillon ----------
from PIL import ImageEnhance, ImageOps
PHOTO_SPEC = {  # Bildmitte (Anteile) und Ausschnittbreite (Anteil der Fotobreite)
    "bowl": (0.64, 0.47, 0.74), "meer_wind": (0.42, 0.52, 0.88), "meer_locken": (0.55, 0.52, 0.62),
    "zug_locken": (0.50, 0.42, 0.90), "kuss": (0.56, 0.45, 0.95)}

# Animation je Foto, Koordinaten als Anteile des Ausschnitts:
# hair = Haarflaechen (Ellipsen), face = Gesichter (bleiben ruhig), sea = Wasserflaeche (Rechteck),
# wind = Staerke des Haarwehens, zoom = Ziel der langsamen Kamerafahrt, light = vorbeiziehendes Zuglicht
ANIM = {
    "bowl": dict(hair=[(0.72, 0.16, 0.32, 0.2), (0.07, 0.62, 0.12, 0.4), (0.52, 0.8, 0.07, 0.25)],
                 face=[(0.35, 0.64, 0.17, 0.22), (0.75, 0.55, 0.19, 0.25)], wind=0.6, zoom=(0.55, 0.55), bob=True),
    "meer_wind": dict(hair=[(0.68, 0.18, 0.33, 0.18), (0.12, 0.6, 0.15, 0.38), (0.22, 0.38, 0.17, 0.08)],
                      face=[(0.27, 0.55, 0.12, 0.16), (0.7, 0.5, 0.17, 0.26)], sea=(0.84, 0.48, 1.0, 0.9),
                      wind=2.6, zoom=(0.5, 0.5)),
    "meer_locken": dict(hair=[(0.5, 0.2, 0.36, 0.2)], face=[(0.5, 0.56, 0.2, 0.3)], sea=(0.0, 0.05, 1.0, 0.36),
                        wind=2.2, zoom=(0.5, 0.5)),
    "zug_locken": dict(hair=[(0.5, 0.5, 0.7, 0.7)], face=[(0.5, 0.45, 0.2, 0.2)], wind=0.9, zoom=(0.5, 0.45),
                       light=True),
    "kuss": dict(hair=[(0.35, 0.65, 0.4, 0.5), (0.75, 0.15, 0.35, 0.2)], face=[(0.6, 0.6, 0.2, 0.26)],
                 sea=(0.0, 0.0, 0.42, 0.33), wind=0.7, zoom=(0.6, 0.58), light=True),
}
PS = 3                                       # Arbeitsaufloesung: dreifache Medaillongroesse

def ell_mask(w, h, ells):
    yy, xx = np.mgrid[0:h, 0:w]
    m = np.zeros((h, w))
    for ex, ey, rx, ry in ells:
        r = ((xx / w - ex) / rx) ** 2 + ((yy / h - ey) / ry) ** 2
        m = np.maximum(m, np.clip(1.3 - r, 0, 1))
    return m

def load_photo(name):
    im = ImageOps.exif_transpose(Image.open(os.path.join(HERE, "src", "photos", name + ".jpg"))).convert("RGB")
    fx, fy, fw = PHOTO_SPEC[name]
    w = fw * im.width; h = w * (2 * RY) / (2 * RX)
    x0 = min(max(fx * im.width - w / 2, 0), im.width - w); y0 = min(max(fy * im.height - h / 2, 0), im.height - h)
    W2, H2 = 2 * RX * PS, 2 * RY * PS
    im = im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W2, H2), Image.LANCZOS)
    im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.15)).enhance(1.1)
    pal = im.resize((2 * RX, 2 * RY), Image.LANCZOS).quantize(40, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    cfg = ANIM[name]
    hair = ell_mask(W2, H2, cfg["hair"]) * (1 - ell_mask(W2, H2, cfg["face"]))
    sea = np.zeros((H2, W2))
    if "sea" in cfg:
        sx0, sy0, sx1, sy1 = cfg["sea"]
        sea[int(sy0 * H2):int(sy1 * H2), int(sx0 * W2):int(sx1 * W2)] = 1
        sea *= 1 - np.clip(hair * 2, 0, 1) - ell_mask(W2, H2, cfg["face"])
        sea = np.clip(sea, 0, 1)
    return dict(arr=np.asarray(im), pal=pal, hair=hair, sea=sea, cfg=cfg)

PHOTOS = {k: load_photo(k) for k in PHOTO_SPEC}

def photo_frame(name, t):
    """Ein Bild des animierten Fotos: Haare wehen, Wasser wogt, Kamera faehrt langsam heran."""
    P = PHOTOS[name]; cfg = P["cfg"]; src = P["arr"]
    H2, W2 = src.shape[:2]
    yy, xx = np.mgrid[0:H2, 0:W2].astype(float)
    gust = 0.55 + 0.45 * math.sin(t * 1.4) ** 2
    A = cfg["wind"] * PS * gust
    dx = P["hair"] * A * (np.sin(yy / (7 * PS) + t * 6.0) + 0.5 * np.sin(yy / (3 * PS) - t * 9.0 + xx / (9 * PS)))
    dy = P["hair"] * A * 0.5 * np.cos(xx / (6 * PS) + t * 5.0)
    dx += P["sea"] * PS * 1.6 * np.sin(xx / (5 * PS) - t * 3.0 + yy / (2 * PS))
    dy += P["sea"] * PS * 0.9 * np.sin(yy / (1.5 * PS) + t * 4.0)
    if cfg.get("bob"):                        # Koepfe lehnen sich sanft aneinander
        dy += (1 - P["hair"]) * PS * 0.8 * math.sin(t * 2.2) * np.exp(-((yy / H2 - 0.6) / 0.35) ** 2)
    z = 1 + 0.12 * ease(t / 5)                  # langsame Kamerafahrt
    zx, zy = cfg["zoom"]
    sx = zx * W2 + (xx - zx * W2) / z - dx
    sy = zy * H2 + (yy - zy * H2) / z - dy
    out = src[np.clip(sy, 0, H2 - 1).astype(int), np.clip(sx, 0, W2 - 1).astype(int)].astype(float)
    if cfg.get("light"):                        # Licht der Zugfenster zieht ueber das Bild
        band = np.exp(-(((xx + yy * 0.6) / W2 - ((t * 0.45) % 2.2 - 0.4)) / 0.12) ** 2)
        out += band[..., None] * np.array([60, 48, 30])
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((2 * RX, 2 * RY), Image.BOX)
    im = im.quantize(palette=P["pal"], dither=Image.Dither.NONE).convert("RGBA")
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); o.paste(im, (CX - RX, CY - RY))
    return o

def with_photo(fn, name, start):
    """Erst die Pixelszene, dann blendet das echte Foto grob verpixelt ein, wird scharf und bewegt sich."""
    def g(lay, d, t):
        if t < start + 0.7:
            fn(lay, d, t)
        if t < start:
            return
        k = (t - start) / 1.1
        block = max(1, round(10 * (1 - ease(k))))
        ph = photo_frame(name, t - start)
        if block > 1:
            ph = ph.resize((W // block, H // block), Image.NEAREST).resize((W, H), Image.NEAREST)
        a = clamp((t - start) / 0.6)
        if a < 1:
            ph.putalpha(ph.getchannel("A").point(lambda v: int(v * a)))
        lay.alpha_composite(ph)
        if k >= 1:
            d2 = ImageDraw.Draw(lay)
            for i in range(5):
                q = (t * 0.45 + i / 5) % 1
                xm.heart(d2, int(CX - 50 + i * 24 + 3 * math.sin(t * 2 + i)), int(CY + 52 - q * 100), 1, HEARTC)
            for i in range(4):
                if math.sin(t * 5 + i * 2.1) > 0.3:
                    mini_sparkle(d2, CX - 44 + (i * 37) % 90, CY - 40 + (i * 23) % 70, 2)
    return g

# ---------- Texte ----------
REASONS = [
    (v_eyes, "Ich liebe es, wie deine grünen Augen auffunkeln, wenn ich dir ein Kompliment mache."),
    (with_photo(v_wind, "meer_wind", 1.8), "Ich liebe es, wenn deine Löckchen im Wind wehen."),
    (v_pets, "Ich liebe es, wie du auf meinen Hund und meine neue Babykatze reagierst."),
    (v_listen, "Ich liebe es, wie du mir bei all meinen belanglosen Problemen zuhörst."),
    (v_rose, "Ich liebe es, wie du dich auch über die kleinen Gesten von mir freust."),
    (with_photo(v_twirl, "meer_locken", 1.8), "Ich liebe es, wie du in meinen Locken rumspielst."),
]
SEGS = [(0.0, 3.0, v_heart, None),
        (3.0, 7.5, with_photo(v_stars, "bowl", 2.4), "Man sagt, Liebe macht blind. Seit dir sehe ich klarer als je zuvor.")]
t0 = 7.5
for fn, txt in REASONS:
    SEGS.append((t0, t0 + 4.4, fn, txt)); t0 += 4.4
SEGS.append((t0, t0 + 4.6, with_photo(v_halves, "zug_locken", 2.2), "Platon sagt, wir suchen ein Leben lang unsere andere Hälfte. Ich habe aufgehört zu suchen."))
SEGS.append((t0 + 4.6, DUR, with_photo(v_end, "kuss", 1.6), "Ich würde töten, um dich weiter lieben zu dürfen."))

def font(size):
    f = ImageFont.truetype(os.path.join(HERE, "CormorantGaramond-Italic.ttf"), size)
    f.set_variation_by_axes([640])
    return f

def word_img(word, f, fill):
    l, _, r, _ = f.getbbox(word)
    _, tp, _, b = f.getbbox("ÄHgjy")          # feste Zeilenmetrik, damit alle Woerter auf einer Grundlinie sitzen
    m = Image.new("L", (r - l + 12, b - tp + 14), 0)
    ImageDraw.Draw(m).text((6 - l, 6 - tp), word, font=f, fill=255)
    m = m.point(lambda v: 255 if v > 105 else 0)
    from PIL import ImageFilter
    e = m.filter(ImageFilter.MaxFilter(5))
    img = Image.new("RGBA", m.size, (0, 0, 0, 0))
    img.paste((20, 4, 20, 255), (0, 3), e)
    img.paste((44, 10, 44, 255), (0, 0), e)
    img.paste(fill, (0, 0), m)
    return img

def layout(text, last):
    f = font(50 if last else 42)
    words, lines, cur = text.split(), [], []
    for w in words:
        if cur and f.getlength(" ".join(cur + [w])) > 490:
            lines.append(cur); cur = []
        cur.append(w)
    lines.append(cur)
    lh = 62 if last else 52
    y = 790 - len(lines) * lh // 2
    out, idx, pink = [], 0, last
    for line in lines:
        x = (TW - f.getlength(" ".join(line))) / 2
        for w in line:
            hot = pink or (text.startswith("Ich liebe es") and idx < 3)
            out.append((word_img(w, f, (255, 150, 186, 255) if hot else (255, 238, 226, 255)), int(x) - 6, y - 6))
            x += f.getlength(w + " "); idx += 1
        y += lh
    return out

WORDS = [layout(s[3], i == len(SEGS) - 1) if s[3] else [] for i, s in enumerate(SEGS)]
TITLE = xm.styled_line("Für Emma", "GreatVibes-Regular.ttf", 120, 110,
                       (255, 214, 230), (222, 34, 92), (255, 255, 255), 3, (130, 16, 56), 2)

def text_layer(t):
    lay = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    img, m, bbox, sparks = TITLE
    p = (t - 0.4) / 1.6
    if p > 0:
        rx = int(bbox[0] + (bbox[2] - bbox[0] + 20) * min(1, p))
        bob = round(3 * math.sin(t * 1.6))
        lay.alpha_composite(img.crop((0, 0, rx, TH)), (0, bob))
        d = ImageDraw.Draw(lay)
        if p < 1:
            xm.sparkle(d, rx, (bbox[1] + bbox[3]) // 2 + bob, 9, 255)
        else:
            for i, (sx, sy) in enumerate(sparks):
                k = (t * 0.8 + i * 0.41) % 2.4
                if k < 0.5:
                    xm.sparkle(d, sx, sy + bob, round(2 + 5 * math.sin(math.pi * k / 0.5)), 220)
    for i, (s, e, _, _) in enumerate(SEGS):
        if not (s <= t < e) or not WORDS[i]:
            continue
        out = 1.0 if i == len(SEGS) - 1 else clamp((e - t) / 0.4)
        for j, (wi, x, y) in enumerate(WORDS[i]):
            a = clamp((t - (s + 0.35 + j * 0.09)) / 0.25) * out
            if a <= 0:
                continue
            if a < 1:
                wi = wi.copy()
                wi.putalpha(wi.getchannel("A").point(lambda v: int(v * a)))
            lay.alpha_composite(wi, (x, y + round(6 * (1 - a))))
    return lay

# ---------- Frame ----------
def frame(t):
    img = BG.copy()
    d = ImageDraw.Draw(img)
    for x, y, p in STARS:
        s = math.sin(t * 1.5 + p * 3)
        if s > -0.4:
            d.point((x, y), fill=(255, 240, 230, 255) if s > 0.75 else (150, 130, 180, 255))
    seg = next(s for s in SEGS if s[0] <= t < s[1]) if t < DUR else SEGS[-1]
    s0, e0, fn, _ = seg
    a = clamp((t - s0) / 0.5) * (1.0 if seg is SEGS[-1] else clamp((e0 - t) / 0.5))
    vig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fn(vig, ImageDraw.Draw(vig), t - s0)
    if a < 1:
        vig.putalpha(vig.getchannel("A").point(lambda v: int(v * a)))
    med = INNER.copy()
    med.alpha_composite(vig)
    clip = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    clip.paste(med, (0, 0), MASK)
    img.alpha_composite(clip)
    img.alpha_composite(BORDER)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for x0, y0, p, sp in FLIES:                       # Gluehwuermchen
        x = (x0 + 14 * math.sin(t * sp + p)) % W
        y = y0 + 8 * math.sin(t * sp * 1.3 + p * 2)
        if math.sin(t * 2 * sp + p * 4) > -0.2:
            gd.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(220, 255, 120, 70))
            gd.point((x, y), fill=(240, 255, 170, 255))
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img)
    for x0, y0, sp, p in PETALS:                      # Rosenblaetter
        y = (y0 + sp * t) % (H + 6) - 3
        x = (x0 + 10 * math.sin(t * 0.9 + p) + t * 4) % W
        w, h = (2, 1) if math.sin(t * 3 + p) > 0 else (1, 2)
        x, y = int(x), int(y)
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=(222, 54, 92, 255) if p > 3 else (250, 140, 168, 255))
    big = img.resize((TW, TH), Image.NEAREST)
    big.alpha_composite(text_layer(t))
    return big.convert("RGB").resize((TW * 2, TH * 2), Image.NEAREST)

# ---------- Ton: Clip zweimal, weich ueberblendet ----------
def audio():
    with wave.open(os.path.join(HERE, "src", "sound.wav")) as w:
        assert w.getframerate() == SR and w.getnchannels() == 2
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2) / 32768
    a = x[:int(CLIP * SR)].copy()
    n, c = len(a), int(CF * SR)
    out = np.zeros((2 * n - c, 2))
    fo = np.ones((n, 1)); fo[-c:, 0] = np.linspace(1, 0, c)
    fi = np.ones((n, 1)); fi[:c, 0] = np.linspace(0, 1, c)
    out[:n] += a * fo
    out[n - c:] += a * fi
    f = int(2.5 * SR); out[-f:] *= np.linspace(1, 0, f)[:, None]
    assert abs(len(out) / SR - DUR) < 0.01
    return (out / np.abs(out).max() * 0.89 * 32767).astype(np.int16)

if __name__ == "__main__":
    wav = os.path.join(HERE, "mix.wav")
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(audio().tobytes())
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{TW*2}x{TH*2}", "-framerate", str(FPS), "-i", "-", "-i", wav,
                           "-r", "30", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT],
                          stdin=subprocess.PIPE)
    previews = {int((s + min(3.5, (e - s) * 0.8)) * FPS) for s, e, _, _ in SEGS}
    for i in range(int(DUR * FPS)):
        im = frame(i / FPS)
        if i in previews and "--previews" in sys.argv:
            im.resize((540, 960), Image.NEAREST).save(f"preview_{i:03d}.png")
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    assert ff.wait() == 0, "ffmpeg fehlgeschlagen"
    os.remove(wav)
    print("fertig:", OUT, f"{DUR:.1f}s")
