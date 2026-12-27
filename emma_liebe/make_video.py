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

BQ_RNG = random.Random(3)
BQ = [(BQ_RNG.uniform(-13, 13), BQ_RNG.uniform(-11, 9), BQ_RNG.choice("rrggccaa"), BQ_RNG.uniform(0, 6)) for _ in range(14)]
BREATH = [(BQ_RNG.uniform(-14, 14), BQ_RNG.uniform(-13, 10)) for _ in range(40)]

def bouquet(d, x, y, t, sway=1.0):
    """Strauss wie auf dem Foto: rosa Rosen, Gerbera, lila Chrysanthemen, Alstroemerien, Schleierkraut, Eukalyptus."""
    o = sway * math.sin(t * 2.4)
    d.polygon([(x - 6, y + 8), (x + 6, y + 8), (x + 2, y + 24), (x - 2, y + 24)], fill=(60, 110, 60, 255))  # Stiele
    for i, (lx, ly) in enumerate([(-15, 2), (14, 0), (-10, 9), (11, 9), (0, -14), (-16, -6), (16, -8)]):     # Blaetter
        d.ellipse([x + lx + o - 4, y + ly - 3, x + lx + o + 4, y + ly + 3],
                  fill=(118, 150, 132, 255) if i % 2 else (48, 104, 60, 255), outline=(30, 70, 40, 255))
    for fx, fy, kind, ph in BQ:
        px, py = x + fx + o * (1 - fy / 20), y + fy
        if kind == "r":                                            # Rose
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(222, 112, 142, 255), outline=(150, 50, 80, 255))
            d.arc([px - 2, py - 2, px + 2, py + 2], 0, 270, fill=(170, 60, 92, 255))
        elif kind == "g":                                          # Gerbera
            for k in range(10):
                a_ = k * math.pi / 5 + ph
                d.line([(px, py), (px + 5 * math.cos(a_), py + 5 * math.sin(a_))], fill=(248, 176, 166, 255), width=2)
            d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(110, 36, 50, 255))
        elif kind == "c":                                          # Chrysantheme
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(140, 70, 122, 255), outline=(90, 40, 80, 255))
            d.point((px - 1, py - 1), fill=(180, 110, 160, 255)); d.point((px + 1, py + 1), fill=(90, 40, 80, 255))
        else:                                                      # Alstroemerie
            d.polygon([(px, py - 4), (px + 4, py + 2), (px - 4, py + 2)], fill=(240, 150, 128, 255), outline=(190, 90, 80, 255))
    for bx, by in BREATH:                                          # Schleierkraut
        d.point((x + bx + o, y + by), fill=(255, 240, 244, 255))

def s_bouquet(lay, d, t):
    """Du bringst Emma den Strauss, sie nimmt ihn, drueckt ihn an sich und huepft vor Freude."""
    d.rectangle([20, 90, 160, 215], fill=(96, 92, 90, 255))                           # Boden
    for i in range(6):
        d.line([(20, 96 + i * 20), (160, 90 + i * 20)], fill=(84, 80, 78, 255))
    d.polygon([(20, 150), (160, 128), (160, 215), (20, 215)], fill=(214, 210, 204, 255))   # Teppich mit Zickzack
    zz = [(20 + i * 14, 160 - i * 2 + (8 if i % 2 else 0)) for i in range(11)]
    d.line(zz, fill=(150, 146, 142, 255), width=3)
    d.rectangle([20, 186, 160, 215], fill=(198, 150, 98, 255))                        # Holztisch
    for i in range(4):
        d.line([(20, 190 + i * 6), (160, 188 + i * 6)], fill=(170, 124, 78, 255))
    walk = ease(t / 1.2)
    mx = int(CX + 70 - 48 * walk)
    step = round(abs(math.sin(t * 9)) * 2) if t < 1.2 else 0
    hand_over = ease((t - 1.2) / 0.8) if t > 1.2 else 0
    got = t > 2.0
    hop = round(3 * abs(math.sin((t - 2.0) * 6))) if got and t < 3.4 else 0
    ex, ey = CX - 24, CY - 6 - hop
    emma(d, ex, ey, t, 0.2, "happy" if got else "open", "grin" if got else "open")
    me(d, mx, CY - 10 - step, t, 0.3, "happy", "grin")
    if not got:
        bx = mx - 14 - (mx - 14 - (ex + 12)) * hand_over
        by = CY + 16 - 8 * hand_over
        arm(d, mx - 12, CY + 10, bx + 4, by + 12, 14, 14, bend=-1, sleeve=(WAX, WAX_D))
        if hand_over > 0.6:
            arm(d, ex + 12, ey + 22, bx - 2, by + 14, 12, 12, bend=1)
        bouquet(d, bx, by, t)
    else:
        bx, by = ex + 2, ey + 31
        bouquet(d, bx, by, t, 0.5)
        for s_ in (-1, 1):                                          # Emma drueckt ihn an sich
            d.ellipse([bx + s_ * 10 - 4, by + 14, bx + s_ * 10 + 4, by + 20], fill=FACE, outline=FACE_D)
        heart_pop(d, t - 2.0, ex + 8, ey - 14, 6)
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

# ---------- Pixelfiguren nach euren Fotos: Emma und du ----------
EM_H, EM_HL, EM_HD = (200, 150, 84, 255), (236, 196, 124, 255), (120, 78, 40, 255)       # Emmas goldbraune Locken
ME_H, ME_HL, ME_HD = (146, 98, 56, 255), (192, 142, 90, 255), (84, 52, 28, 255)          # deine braunen Locken
FACE, FACE_D, BLUSH = (248, 212, 190, 255), (190, 132, 112, 255), (240, 140, 150, 255)
BAND, BAND_D = (248, 244, 232, 255), (206, 198, 184, 255)                               # weisses Strickstirnband
PUFFER, PUFFER_D = (96, 76, 56, 255), (62, 48, 34, 255)                                 # Emmas Daunenjacke
WAX, WAX_D, CORD = (80, 76, 54, 255), (52, 50, 34, 255), (74, 42, 32, 255)             # Wachsjacke, Cordkragen
SWEAT, COLLAR = (28, 92, 58, 255), (250, 250, 250, 255)
EYE_GREEN, EYE_BLUE, INK = (60, 160, 90, 255), (120, 160, 196, 255), (40, 24, 30, 255)
crng = random.Random(7)

def curl_set(n, rx, ry, oy=0.0, spread=1.0):
    """Lockenpunkte in einer Ellipse um den Kopf: (dx, dy, radius, phase, hebel)."""
    pts = []
    for _ in range(n):
        a = crng.uniform(0, 2 * math.pi); r = math.sqrt(crng.random()) * spread
        pts.append((rx * r * math.cos(a), oy + ry * r * math.sin(a), crng.choice((2, 2, 3)), crng.uniform(0, 6), crng.random()))
    return pts

EM_TOP = curl_set(26, 15, 8, -8)
EM_LONG = [(s * crng.uniform(10, 17), crng.uniform(-2, 30), crng.choice((2, 3)), crng.uniform(0, 6), 0)
           for s in (-1, 1) for _ in range(26)]
ME_TOP = curl_set(44, 18, 10, -11)

def hair(d, x, y, pts, cols, t, wind, long=False):
    """Locken mit dunkler Kontur, Grundfarbe und Glanzpunkt; Wind biegt sie, die Spitzen am staerksten."""
    c, cl, cd = cols
    pos = []
    for dx, dy, r, ph, lev in pts:
        k = (0.4 + dy / 30) if long else (0.5 + lev + max(0, -dy) / 12)
        wx = wind * k * (1 + 0.45 * math.sin(t * 7 + ph))
        wy = 0.7 * math.sin(t * 5 + ph) * min(1, abs(wind)) * k
        pos.append((x + dx + wx, y + dy + wy, r))
    for px, py, r in pos:
        d.ellipse([px - r - 1, py - r - 1, px + r + 1, py + r + 1], fill=cd)
    for px, py, r in pos:
        d.ellipse([px - r, py - r, px + r, py + r], fill=c)
        d.arc([px - r + 1, py - r + 1, px + r - 1, py + r - 1], 200, 300, fill=cl)

def face(d, x, y, r, eyes="open", mouth="smile", iris=EYE_BLUE):
    d.ellipse([x - r, y - r * 1.1, x + r, y + r * 1.1], fill=FACE, outline=FACE_D)
    ex = round(r * 0.42)
    for s in (-1, 1):
        cx, cy = x + s * ex, y
        if eyes == "happy" or (eyes == "wink" and s == -1):
            d.arc([cx - 3, cy - 1, cx + 3, cy + 3], 200, 340, fill=INK)
        elif eyes == "wide":
            d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(255, 255, 255, 255), outline=INK)
            d.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=iris); d.point((cx, cy), fill=INK)
        else:
            d.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=iris)
            d.point((cx, cy), fill=INK); d.point((cx - 1, cy - 1), fill=(255, 255, 255, 255))
            d.line([(cx - 2, cy - 2), (cx + 2, cy - 2)], fill=INK)
        d.rectangle([cx - 2, cy + 4, cx, cy + 4], fill=BLUSH)
    my = y + round(r * 0.55)
    if mouth == "tongue":
        d.rounded_rectangle([x - 4, my - 2, x + 4, my + 3], radius=2, fill=(110, 30, 44, 255), outline=INK)
        d.line([(x - 3, my - 2), (x + 3, my - 2)], fill=(255, 255, 255, 255))
        d.rounded_rectangle([x - 2, my + 1, x + 2, my + 6], radius=2, fill=(236, 110, 130, 255), outline=(170, 60, 80, 255))
    elif mouth == "open":
        d.ellipse([x - 3, my - 2, x + 3, my + 4], fill=(110, 30, 44, 255), outline=INK)
    elif mouth == "grin":
        d.chord([x - 4, my - 3, x + 4, my + 3], 0, 180, fill=(255, 255, 255, 255), outline=INK)
    else:
        d.arc([x - 4, my - 3, x + 4, my + 2], 20, 160, fill=INK)

def headband(d, x, y, r):
    d.rounded_rectangle([x - r - 1, y - r - 3, x + r + 1, y - r + 5], radius=4, fill=BAND, outline=BAND_D)
    for i in range(x - r + 1, x + r, 3):
        d.line([(i, y - r - 1), (i + 1, y - r + 3)], fill=BAND_D)

def emma(d, x, y, t, wind=0.0, eyes="open", mouth="smile", band=True):
    hair(d, x, y, EM_LONG, (EM_H, EM_HL, EM_HD), t, wind, long=True)
    d.rounded_rectangle([x - 16, y + 14, x + 16, y + 60], radius=8, fill=PUFFER, outline=PUFFER_D)
    for yy in range(y + 22, y + 60, 7):
        d.line([(x - 14, yy), (x + 14, yy)], fill=PUFFER_D)
    hair(d, x, y, EM_TOP, (EM_H, EM_HL, EM_HD), t, wind)
    face(d, x, y + 2, 11, eyes, mouth, EYE_GREEN)
    if band:
        headband(d, x, y + 2, 11)

def me(d, x, y, t, wind=0.0, eyes="wide", mouth="tongue", jacket="wax"):
    if jacket == "wax":
        d.rounded_rectangle([x - 18, y + 14, x + 18, y + 62], radius=7, fill=WAX, outline=WAX_D)
        d.polygon([(x - 8, y + 13), (x, y + 24), (x + 8, y + 13)], fill=SWEAT)
        d.polygon([(x - 5, y + 13), (x, y + 19), (x + 5, y + 13)], fill=COLLAR)
        d.line([(x - 10, y + 12), (x - 2, y + 24)], fill=CORD, width=2); d.line([(x + 10, y + 12), (x + 2, y + 24)], fill=CORD, width=2)
        for by in (y + 32, y + 44):
            d.ellipse([x + 7, by, x + 10, by + 3], fill=(200, 200, 190, 255))
    else:
        d.rounded_rectangle([x - 18, y + 14, x + 18, y + 62], radius=7, fill=SWEAT, outline=(16, 56, 34, 255))
        d.polygon([(x - 6, y + 13), (x, y + 20), (x + 6, y + 13)], fill=COLLAR)
    face(d, x, y + 2, 12, eyes, mouth)
    hair(d, x, y - 2, ME_TOP, (ME_H, ME_HL, ME_HD), t, wind)

def profile(d, x, y, s, hair_pts, hcols, t):
    """Kopf im Profil, Blick in Richtung s (+1 rechts, -1 links), Augen zu. Locken hinten, Pony oben."""
    hair(d, x - s * 8, y, hair_pts, hcols, t, 0.4)
    d.ellipse([x - 12, y - 13, x + 12, y + 13], fill=FACE, outline=FACE_D)
    d.polygon([(x + s * 11, y - 2), (x + s * 15, y + 3), (x + s * 11, y + 4)], fill=FACE, outline=FACE_D)   # Nase
    d.line([(x + s * 11, y + 7), (x + s * 13, y + 7)], fill=(200, 80, 100, 255), width=2)                 # Lippen
    d.arc([x + s * 4 - 3, y - 3, x + s * 4 + 3, y + 2], 20, 160, fill=INK)                              # geschlossenes Auge
    d.line([(x + s * 3, y + 4), (x + s * 6, y + 4)], fill=BLUSH)
    hair(d, x - s * 3, y - 12, CAP, hcols, t, 0.4)

CAP = curl_set(14, 10, 3)
EM_SIDE = curl_set(40, 12, 20, 6)
ME_SIDE = curl_set(36, 15, 11, -6)

# ---------- Kulissen ----------
MARBLE = [(crng.uniform(28, 152), crng.uniform(94, 210), crng.uniform(6, 18), crng.random()) for _ in range(26)]
VEINS = [[(x0 + i * 5, y0 + 6 * math.sin(i * 0.9 + x0)) for i in range(9)]
         for x0, y0 in [(crng.uniform(20, 120), crng.uniform(90, 200)) for _ in range(10)]]
TREES = [(crng.uniform(0, 160), crng.uniform(6, 12), crng.choice(((50, 110, 60), (70, 130, 70), (110, 120, 70)))) for _ in range(14)]

def marble_wall(d):
    d.rectangle([20, 90, 160, 215], fill=(226, 236, 228, 255))
    for x, y, r, k in MARBLE:
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=(118, 190, 170, 255) if k > 0.4 else (62, 134, 116, 255))
    for v in VEINS:
        d.line(v, fill=(200, 150, 64, 255))

def train_window(d, t, top=98, bot=150):
    d.rectangle([20, 90, 160, 215], fill=(34, 42, 66, 255))                              # Abteil
    d.rounded_rectangle([34, top, 146, bot], radius=6, fill=(190, 206, 214, 255), outline=(120, 130, 140, 255), width=2)
    for x0, r, c in TREES:                                                                # Baeume ziehen vorbei
        x = 150 - ((x0 + t * 70) % 160)
        d.line([(x, bot - 2), (x, top + 18)], fill=(90, 70, 50, 255), width=2)
        d.ellipse([x - r, top + 8, x + r, top + 8 + 2 * r], fill=c + (255,))
    d.line([(34, (top + bot) // 2), (146, (top + bot) // 2)], fill=(150, 160, 170, 255))
    band = 34 + ((t * 60) % 140)                                                          # Lichtreflex
    d.polygon([(band, top + 2), (band + 6, top + 2), (band - 10, bot - 2), (band - 16, bot - 2)], fill=(255, 255, 255, 90))
    d.rectangle([20, bot + 4, 160, 215], fill=(30, 50, 96, 255))                          # Sitzlehnen
    d.rounded_rectangle([24, bot - 6, 70, bot + 30], radius=6, fill=(36, 62, 120, 255))

def heart_pop(d, t, x, y, n=6):
    p = (t % 1.4) / 1.4
    for i in range(n):
        a = i * 2 * math.pi / n - math.pi / 2
        xm.heart(d, int(x - 3 + p * 30 * math.cos(a)), int(y - 3 + p * 24 * math.sin(a) - p * 10), 1, HEARTC)

# ---------- Szenen ----------
def s_bowl(lay, d, t):
    """Bowl-Bar: du streckst die Zunge raus, Emma lehnt sich laechelnd an dich."""
    marble_wall(d)
    d.rectangle([116, 94, 156, 146], fill=(22, 48, 36, 255), outline=(30, 20, 20, 255), width=2)   # Wandbild
    for i in range(6):                                                                              # Wasserfall
        yy = 100 + ((t * 30 + i * 8) % 44)
        d.line([(130, yy), (130, yy + 3)], fill=(220, 240, 255, 255))
    d.arc([118, 112, 150, 136], 200, 340, fill=(230, 180, 70, 255), width=2)                         # goldene Schrift
    d.line([(122, 104), (128, 100), (126, 110)], fill=(230, 180, 70, 255))
    lean = ease(min(1, t / 1.2)) * 4 + math.sin(t * 2.2)
    silly = (t % 2.0) < 1.2
    emma(d, int(CX - 20 + lean), CY - 4, t, 0.3, "happy" if lean > 3 else "open", "smile")
    me(d, CX + 22, CY - 10, t, 0.3, "wide" if silly else "happy", "tongue" if silly else "grin", jacket="sweat")
    gx, gy = CX - 44, CY + 24                                                                       # Acai Bowl
    d.polygon([(gx, gy), (gx + 26, gy), (gx + 22, gy + 34), (gx + 4, gy + 34)], fill=(92, 52, 32, 255), outline=(220, 230, 235, 255))
    d.ellipse([gx - 2, gy - 9, gx + 28, gy + 5], fill=(78, 32, 76, 255))
    for sx, sy in [(gx + 3, gy - 10), (gx + 10, gy - 13), (gx + 18, gy - 11)]:                       # Erdbeeren
        d.polygon([(sx, sy + 7), (sx + 4, sy), (sx + 8, sy + 7)], fill=(222, 40, 52, 255))
        d.point((sx + 4, sy + 4), fill=(255, 220, 120, 255))
    for bx in (gx + 1, gx + 21):                                                                    # Banane
        d.ellipse([bx, gy - 6, bx + 6, gy], fill=(246, 230, 170, 255), outline=(200, 180, 120, 255))
    d.line([(gx + 14, gy - 12), (gx + 17, gy - 15)], fill=(255, 255, 255, 255), width=2)            # Kokos
    if lean > 3:
        heart_pop(d, t, CX, CY - 30, 5)

def s_dike(lay, d, t):
    """Am Deich: Sturm in euren Locken, Emma kneift ein Auge zu, du streckst die Zunge raus."""
    for y in range(90, 160):
        k = (y - 90) / 70
        d.line([(20, y), (160, y)], fill=(int(150 + 60 * k), int(170 + 40 * k), int(214 + 12 * k), 255))
    for i in range(4):                                                                               # Wolken
        x = 170 - ((t * 14 + i * 47) % 180)
        d.ellipse([x, 100 + i * 9, x + 30, 110 + i * 9], fill=(236, 238, 246, 255))
    d.rectangle([20, 150, 160, 186], fill=(98, 110, 126, 255))                                       # Meer
    for i in range(14):
        x = 160 - ((t * 26 + i * 23) % 150); y = 154 + (i * 7) % 30
        d.line([(x, y), (x + 6, y)], fill=(236, 242, 246, 255))
    for i in range(12):                                                                              # Steine
        d.ellipse([20 + i * 12, 182 + (i % 2) * 2, 34 + i * 12, 192], fill=(120, 110, 90, 255), outline=(80, 70, 56, 255))
    d.rectangle([20, 190, 160, 215], fill=(150, 140, 120, 255))
    gust = -(2.5 + 2.5 * math.sin(t * 1.6) ** 2)
    emma(d, CX - 22, CY - 6, t, gust, "wink", "grin")
    me(d, CX + 18, CY - 10, t, gust * 1.2, "wide", "tongue")
    for i in range(5):                                                                               # Windstriche
        x = 160 - ((t * 120 + i * 37) % 160)
        d.line([(x, 104 + i * 18), (x + 14, 104 + i * 18)], fill=(255, 255, 255, 170))

def arm(d, sx, sy, tx, ty, L1=24, L2=24, bend=1, sleeve=(PUFFER, PUFFER_D)):
    """Arm mit Schulter, Ellbogen und Hand per zweigliedriger Kinematik; gibt die Handposition zurueck."""
    dx, dy = tx - sx, ty - sy
    dist = max(4.0, min(math.hypot(dx, dy), L1 + L2 - 0.5))
    a = math.atan2(dy, dx)
    c = math.acos(max(-1, min(1, (L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist))))
    if bend == 0:                                                  # Ellbogen haengt nach unten
        bend = 1 if math.sin(a + c) > math.sin(a - c) else -1
    elx, ely = sx + L1 * math.cos(a + bend * c), sy + L1 * math.sin(a + bend * c)
    hx, hy = sx + dist * math.cos(a), sy + dist * math.sin(a)
    seg = [(sx, sy), (elx, ely), (hx, hy)]
    d.line(seg, fill=sleeve[1], width=8, joint="curve")
    d.line(seg, fill=sleeve[0], width=6, joint="curve")
    d.ellipse([hx - 4, hy - 3, hx + 4, hy + 3], fill=FACE, outline=FACE_D)
    fa = math.atan2(hy - ely, hx - elx)
    d.line([(hx, hy), (hx + 4 * math.cos(fa), hy + 4 * math.sin(fa))], fill=FACE_D, width=2)   # Zeigefinger
    return hx, hy

def s_train_curls(lay, d, t):
    """Im Zug: Emma greift nach einer deiner Locken, zwirbelt sie um den Finger, laesst los, sie federt zurueck."""
    train_window(d, t)
    hx, hy = CX + 14, CY - 6
    emma(d, CX - 40, CY + 4, t, 0.2, "happy", "smile", band=False)
    me(d, hx, hy, t, 0.4, "happy", "grin", jacket="sweat")
    sx, sy = CX - 27, CY + 22                                     # Emmas Schulter
    rx, ry = hx - 11, hy - 13                                     # Wurzel der Locke
    rest_tip = (rx - 4, ry - 3)
    rest_hand = (CX - 18, CY + 34)                                # Hand ruht im Schoss
    tau = t % 2.6
    if tau < 0.5:                                                  # hinlangen
        k = ease(tau / 0.5)
        tgt = (rest_hand[0] + (rest_tip[0] - rest_hand[0]) * k, rest_hand[1] + (rest_tip[1] - rest_hand[1]) * k)
        tip, coils = rest_tip, 0.0
    elif tau < 1.9:                                                # zwirbeln und sanft ziehen
        ang = (tau - 0.5) * 9
        pull = ease((tau - 0.5) / 1.4) * 10
        tgt = (rest_tip[0] - pull + 3 * math.cos(ang), rest_tip[1] - pull * 0.4 + 3 * math.sin(ang))
        tip, coils = tgt, 1 + ang / 3
    else:                                                          # loslassen, Locke federt zurueck
        s_ = tau - 1.9
        rel = (rest_tip[0] - 10, rest_tip[1] - 4)
        k = ease(s_ / 0.6)
        tgt = (rel[0] + (rest_hand[0] - rel[0]) * k, rel[1] + (rest_hand[1] - rel[1]) * k)
        spring = math.exp(-5 * s_) * math.cos(14 * s_)
        tip = (rest_tip[0] + (rel[0] - rest_tip[0]) * spring, rest_tip[1] + (rel[1] - rest_tip[1]) * spring)
        coils = 2 + 3 * max(0.0, spring)
    vx, vy = tip[0] - rx, tip[1] - ry
    ln = math.hypot(vx, vy) or 1
    nx, ny = -vy / ln, vx / ln
    pts = []
    for u in np.linspace(0, 1, 40):                                # Locke als Spirale zwischen Wurzel und Spitze
        w = 2.5 * math.sin(2 * math.pi * (coils + 1.5) * u)
        pts.append((rx + vx * u + nx * w, ry + vy * u + ny * w))
    d.line(pts, fill=ME_HD, width=3); d.line(pts, fill=ME_HL, width=1)
    arm(d, sx, sy, tgt[0], tgt[1], 22, 22, bend=0)
    if tau > 1.9:
        k = tau - 1.9
        xm.heart(d, int(hx + 10), int(hy - 20 - k * 22), 1, HEARTC)
        xm.heart(d, int(CX - 44), int(CY - 16 - k * 18), 1, HEARTC)

def s_kiss(lay, d, t):
    """Der Kuss im Zug: ihr kommt euch naeher, die Locken verschmelzen, Herzen."""
    train_window(d, t * 0.6, 96, 140)
    gap = round(12 * (1 - ease(t / 1.3)))
    bob = round(math.sin(t * 1.8)) if t > 1.3 else 0
    d.rounded_rectangle([CX - 44 - gap, CY + 12, CX - 4 - gap, CY + 62], radius=8, fill=PUFFER, outline=PUFFER_D)
    d.rounded_rectangle([CX + 4 + gap, CY + 12, CX + 44 + gap, CY + 62], radius=8, fill=SWEAT, outline=(16, 56, 34, 255))
    profile(d, CX - 13 - gap, CY + bob, 1, EM_SIDE, (EM_H, EM_HL, EM_HD), t)
    profile(d, CX + 13 + gap, CY + bob, -1, ME_SIDE, (ME_H, ME_HL, ME_HD), t)
    if t > 1.3:
        heart_pop(d, t - 1.3, CX, CY - 16, 7)
        xm.heart(d, CX - 3, CY - 26 - round(2 * math.sin(t * 3)), 1, HEARTC)

# ---------- Texte ----------
REASONS = [
    (v_eyes, "Ich liebe es, wie deine grünen Augen auffunkeln, wenn ich dir ein Kompliment mache."),
    (s_dike, "Ich liebe es, wenn deine Löckchen im Wind wehen."),
    (v_pets, "Ich liebe es, wie du auf meinen Hund und meine neue Babykatze reagierst."),
    (v_listen, "Ich liebe es, wie du mir bei all meinen belanglosen Problemen zuhörst."),
    (s_bouquet, "Ich liebe es, wie du dich auch über die kleinen Gesten von mir freust."),
    (s_train_curls, "Ich liebe es, wie du in meinen Locken rumspielst."),
]
SEGS = [(0.0, 3.0, v_heart, None),
        (3.0, 7.5, s_bowl, "Man sagt, Liebe macht blind. Seit dir sehe ich klarer als je zuvor.")]
t0 = 7.5
for fn, txt in REASONS:
    SEGS.append((t0, t0 + 4.4, fn, txt)); t0 += 4.4
SEGS.append((t0, t0 + 4.6, v_halves, "Platon sagt, wir suchen ein Leben lang unsere andere Hälfte. Ich habe aufgehört zu suchen."))
SEGS.append((t0 + 4.6, DUR, s_kiss, "Ich würde töten, um dich weiter lieben zu dürfen."))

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
