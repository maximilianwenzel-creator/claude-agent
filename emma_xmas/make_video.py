"""Pixel-Art Weihnachtsvideo fuer Emma: drei Babydackel, zwei Babykatzen und ein Hase mit Muetzen
bellen, miauen und quietschen "Jingle Bells" (gemeinfrei). Szene 180x320, Schrift 540x960, Ausgabe 1080x1920.
Aufruf: python3 make_video.py [ausgabe.mp4]
"""
import bisect, math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 180, 320, 12
AW, AH = 120, 214                  # Tierebene, wird 9fach statt 6fach vergroessert
TW, TH = W * 3, H * 3              # Schriftebene: dreifache Aufloesung, sonst wird Fraktur unlesbar
BPM = 150
Q = 60 / BPM
DUR = 70 * Q
OUT = sys.argv[1] if len(sys.argv) > 1 else "merry_christmas_emma.mp4"
rng = random.Random(7)

K = (45, 28, 48, 255)
WHITE, PINK, EYE = (252, 250, 255, 255), (255, 150, 175, 255), (25, 20, 35, 255)
RED, DRED = (222, 40, 55, 255), (150, 20, 40, 255)

# ---------- Melodie und wer welchen Ton singt ----------
NOTE = {"C3": 130.81, "D3": 146.83, "G2": 98.0, "A2": 110.0, "F2": 87.31,
        "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99}
A = [("E5", 1), ("E5", 1), ("E5", 2)] * 2 + [("E5", 1), ("G5", 1), ("C5", 1.5), ("D5", .5), ("E5", 4),
     ("F5", 1), ("F5", 1), ("F5", 1.5), ("F5", .5), ("F5", 1), ("E5", 1), ("E5", 1), ("E5", .5), ("E5", .5)]
MELODY = A + [("E5", 1), ("D5", 1), ("D5", 1), ("E5", 1), ("D5", 2), ("G5", 2)] + \
         A + [("G5", 1), ("G5", 1), ("F5", 1), ("D5", 1), ("C5", 4)]
SINGERS = ("d0 d1 d2 d0 d1 d2 c0 c1 c0 c1 CA b b b b d0 c0 d1 c1 d2 d0 d1 d2 d0 DA ALL "
           "c0 c1 c0 c1 c0 c1 d0 d1 d2 d0 DA b b b b c0 d0 c1 d1 d2 d0 c0 d1 c1 ALL").split()
assert len(SINGERS) == len(MELODY)
GROUPS = {"DA": ["d0", "d1", "d2"], "CA": ["c0", "c1"], "ALL": ["d0", "d1", "d2", "c0", "c1", "b"]}
CHORD = {"c0": 5 / 4, "c1": 3 / 2}   # beim Tutti singen die Katzen Terz und Quinte

def build_events():
    ev = [(2 * Q, "d0", NOTE["C5"], Q), (3 * Q, "c0", NOTE["G5"], Q)]   # Einzaehler
    t = 4 * Q
    for (name, q), who in zip(MELODY, SINGERS):
        dur, f = q * Q, NOTE[name]
        for a in GROUPS.get(who, [who]):
            g = f * CHORD.get(a, 1) if who == "ALL" else f
            ev.append((t, a, g, dur))
            if dur >= 1.5 * Q and a[0] in "db":          # lange Noten: zweimal bellen
                ev.append((t + dur / 2, a, g, dur / 2))
            if dur >= 4 * Q and a[0] == "c":
                ev.append((t + dur / 2, a, g, dur / 2))
        t += dur
    return sorted(ev)
EVENTS = build_events()
EV_TIMES = {a: [e[0] for e in EVENTS if e[1] == a] for a in ("d0", "d1", "d2", "c0", "c1", "b")}

def sing_age(a, t):
    i = bisect.bisect_right(EV_TIMES[a], t) - 1
    return t - EV_TIMES[a][i] if i >= 0 else 99

# ---------- Hintergrund ----------
def make_background():
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    top, bot = np.array((12, 14, 48)), np.array((92, 58, 132))
    for y in range(H):
        band = min(7, int(y / 235 * 8)) / 7
        d.line([(0, y), (W, y)], fill=tuple(int(v) for v in top + (bot - top) * band) + (255,))
    d.ellipse([16, 106, 40, 130], fill=(250, 240, 200), outline=(220, 200, 150))
    for x, y in [(23, 114), (31, 120), (26, 124)]:
        d.rectangle([x, y, x + 1, y + 1], fill=(225, 212, 165))
    for x in range(W):
        g = 232 + round(3 * math.sin(x / 19) + 2 * math.sin(x / 7 + 1))
        d.line([(x, g), (x, H)], fill=(238, 244, 255))
        d.point((x, g), fill=(200, 214, 242))
    for y in range(250, H, 9):
        for x in range(rng.randrange(0, 12), W, 23):
            d.line([(x, y), (x + 5, y)], fill=(214, 226, 248))
    return img

STARS = [(rng.randrange(W), rng.randrange(92, 226), rng.random() * 6) for _ in range(40)]
FLAKES = [[rng.uniform(0, W), rng.uniform(0, H), rng.uniform(8, 22), rng.choice((1, 1, 2)), rng.random() * 6]
          for _ in range(80)]

# ---------- Tannenbaum ----------
TIERS = [(168, 224, 52), (144, 198, 42), (124, 172, 32), (108, 146, 21)]   # (Spitze, Basis, halbe Breite)

def tier_poly(top, base, hw):
    pts, n = [(90, top), (90 - hw, base - 2)], max(3, hw // 6)
    bw = 2 * hw / n
    for j in range(n):                                # Zweigspitzen als Bogenkante
        xc = 90 - hw + bw * (j + .5)
        pts += [(xc + bw / 2 * math.cos(a), base - 2 + 3.5 * math.sin(a)) for a in np.linspace(math.pi, 0, 6)]
    return pts + [(90 + hw, base - 2)], n, bw

def build_tree():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([84, 218, 96, 236], fill=(122, 72, 40), outline=K)
    d.line([(88, 220), (88, 234)], fill=(96, 54, 30))
    mask = Image.new("L", (W, H), 0)
    for top, base, hw in TIERS:
        pts, n, bw = tier_poly(top, base, hw)
        d.polygon(pts, fill=(40, 138, 72), outline=(16, 70, 40))
        d.polygon([(90, top + 4), (90 + hw - 4, base - 1), (90 + 2, base - 1)], fill=(28, 110, 60))   # Schattenseite
        d.line([(89, top + 3), (90 - hw + 5, base - 3)], fill=(92, 186, 104))                      # Lichtkante
        ImageDraw.Draw(mask).polygon(pts, fill=255)
        for j in range(n):                            # Schnee auf den Zweigspitzen
            xc = int(90 - hw + bw * (j + .5))
            d.line([(xc - int(bw / 2) + 2, base - 2), (xc + int(bw / 2) - 2, base - 2)], fill=WHITE)
            d.point((xc, base - 1), fill=(200, 214, 242))
        y0, y1 = top + (base - top) * .45, top + (base - top) * .75   # goldene Girlande, schraeg mit Durchhang
        for i in range(-hw + 4, hw - 3):
            y = y0 + (y1 - y0) * (i + hw) / (2 * hw) + 3 * math.sin(math.pi * (i + hw) / (2 * hw))
            if mask.getpixel((90 + i, int(y))):
                d.point((90 + i, int(y)), fill=(255, 238, 140) if i % 2 else (232, 176, 52))
    arr = np.array(lay)                               # Nadeltextur
    noise = np.random.default_rng(3).random((H, W))
    m = (np.array(mask) > 0) & (arr[..., 1] > 100) & (arr[..., 0] < 100)
    arr[m & (noise < .07), :3] = (24, 96, 52)
    arr[m & (noise > .95), :3] = (76, 168, 92)
    lay = Image.fromarray(arr)
    d = ImageDraw.Draw(lay)
    balls = [(80, 128), (99, 136), (72, 156), (106, 160), (88, 168), (63, 184), (116, 186), (82, 192),
             (52, 212), (100, 208), (126, 214), (74, 218)]
    for i, (x, y) in enumerate(balls):
        c = [(228, 48, 70), (250, 200, 60), (80, 150, 240), (190, 90, 220)][i % 4]
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=c + (255,), outline=K)
        d.point((x - 1, y - 1), fill=WHITE)
        d.point((x - 2, y), fill=WHITE)
        d.line([(x, y - 4), (x, y - 3)], fill=(200, 200, 210))
    for x, y in [(92, 150), (60, 200), (118, 198)]:  # Zuckerstangen
        for k, (dx, dy) in enumerate([(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (0, -1), (1, -2), (2, -1)]):
            d.point((x + dx, y + dy), fill=RED if k % 2 else WHITE)
    return lay, mask

TREE, TREE_MASK = build_tree()
LIGHTS = []
while len(LIGHTS) < 40:
    x, y = rng.randrange(42, 138), rng.randrange(114, 220)
    if TREE_MASK.getpixel((x, y)) and TREE_MASK.getpixel((x, y + 3)) and \
            all(abs(x - a) + abs(y - b) > 8 for a, b, _ in LIGHTS):
        LIGHTS.append((x, y, rng.randrange(4)))
LIGHT_COLS = [(255, 80, 90), (255, 220, 80), (110, 190, 255), (255, 140, 220)]

def tree_lights(glow, d, t):
    gd = ImageDraw.Draw(glow)
    step = int(t * 3)
    for x, y, c in LIGHTS:
        on = (c + step) % 4 != 0
        col = LIGHT_COLS[(c + step // 2) % 4]
        if on:
            gd.ellipse([x - 2, y - 2, x + 3, y + 3], fill=col + (90,))
            d.rectangle([x, y, x + 1, y + 1], fill=col + (255,))
            d.point((x, y), fill=(255, 255, 240, 255))
        else:
            d.rectangle([x, y, x + 1, y + 1], fill=tuple(v // 2 for v in col) + (255,))
    # Stern: Halo, rotierende Strahlen, zweifarbig
    r = 16 + 2 * math.sin(t * 3)
    for k in range(8):
        a, ln = t * 0.8 + k * math.pi / 4, (15 if k % 2 == 0 else 10) + 2 * math.sin(t * 4 + k)
        for s in range(12, int(ln)):
            d.point((90 + s * math.cos(a), 102 + s * math.sin(a)), fill=(255, 245, 190, 255 - s * 12))
    def star(rr, ri, dx, dy):
        return [(90 + dx + (rr if i % 2 == 0 else ri) * math.sin(i * math.pi / 5),
                 102 + dy - (rr if i % 2 == 0 else ri) * math.cos(i * math.pi / 5)) for i in range(10)]
    d.polygon(star(11, 4.6, 0, 0), fill=(255, 200, 50, 255), outline=(176, 110, 16, 255))
    d.polygon(star(6, 2.6, -1, -1), fill=(255, 238, 140, 255))
    d.point((88, 99), fill=WHITE)

def gift(d, x, y, w, h, col, rib):
    d.rectangle([x, y, x + w, y + h], fill=col, outline=K)
    d.line([(x + 1, y + 2), (x + w - 1, y + 2)], fill=tuple(min(255, v + 40) for v in col[:3]) + (255,))
    d.rectangle([x + w // 2 - 1, y, x + w // 2 + 1, y + h], fill=rib)
    d.ellipse([x + w // 2 - 5, y - 4, x + w // 2 - 1, y], outline=rib)
    d.ellipse([x + w // 2 + 1, y - 4, x + w // 2 + 5, y], outline=rib)

def garland(d, t):
    """Tannengirlande mit Gluehbirnen oben, wie am Marktstand."""
    for x in range(W):
        y = 2 + round(6 * abs(math.sin(math.pi * x / 60)))
        for dy in range(-2, 2):
            d.point((x, y + dy), fill=(30, 110, 60, 255) if (x + dy) % 3 else (60, 150, 80, 255))
        if x % 10 == 5:
            col = LIGHT_COLS[(x // 10 + int(t * 3)) % 4]
            d.rectangle([x, y + 2, x + 1, y + 4], fill=col + (255,))
            d.point((x, y + 1), fill=(90, 90, 90, 255))
    for x in (0, 60, 120, 179):                      # rote Schleifen an den Aufhaengungen
        d.polygon([(x, 2), (x - 5, -1), (x - 5, 6)], fill=RED, outline=K)
        d.polygon([(x, 2), (x + 5, -1), (x + 5, 6)], fill=RED, outline=K)
        d.rectangle([x - 1, 1, x + 1, 4], fill=DRED)

# ---------- Figurenteile ----------
def hat(d, x0, x1, by, t, phase):
    sway = round(math.sin(t * 2.2 + phase) * 1.2)
    mid = x0 + (x1 - x0) * 0.55
    tip = (x1 + 4 + sway, by - 7)
    d.polygon([(x0 + 1, by - 2), (mid, by - 12), tip, (x1 - 1, by - 2)], fill=RED, outline=K)
    d.line([(mid + 1, by - 10), (x1 - 2, by - 3)], fill=DRED)
    d.ellipse([tip[0] - 2, tip[1] - 2, tip[0] + 2, tip[1] + 2], fill=WHITE, outline=K)
    d.rounded_rectangle([x0 - 1, by - 3, x1 + 1, by + 1], radius=1, fill=WHITE, outline=K)

def eyes(d, pts, t, phase, happy=False):
    blink = (t + phase) % 3.7 < 0.14
    for x, y in pts:
        if happy:                                     # beim Singen: froehliche ^^-Augen
            d.point((x, y + 1), fill=EYE); d.point((x + 1, y), fill=EYE); d.point((x + 2, y + 1), fill=EYE)
        elif blink:
            d.line([(x, y + 1), (x + 1, y + 1)], fill=EYE)
        else:
            d.rectangle([x, y, x + 1, y + 2], fill=EYE)
            d.point((x, y), fill=WHITE)

def shadow(d, cx, fy, rx):
    d.ellipse([cx - rx, fy - 2, cx + rx, fy + 2], fill=(200, 212, 240, 255))

def jump_of(age, h=4):
    return round(h * math.sin(math.pi * age / 0.3)) if age < 0.3 else 0

# ---------- Katzen ----------
def kitten(d, cx, fy, col, dark, belly, t, phase, age):
    shadow(d, cx, fy, 10)
    c = (t + phase) % 5.3                             # ab und zu ein Luftsprung
    fy -= jump_of(age, 4) + (round(12 * math.sin(math.pi * c / 0.6)) if c < 0.6 else 0)
    fy -= 1 if math.sin(t * 2.5 + phase) > 0.5 else 0
    sing = age < 0.32
    for pas in (0, 1):
        for i in range(11):
            x = cx + 6 + i * 0.9
            y = fy - 3 - i * 1.1 + math.sin(t * 3 + phase + i * 0.35) * i * 0.3
            if pas == 0:
                d.rectangle([x - 1, y - 1, x + 2, y + 2], fill=K)
            else:
                d.rectangle([x, y, x + 1, y + 1], fill=col if i < 9 else belly)
    d.ellipse([cx - 7, fy - 13, cx + 7, fy], fill=col, outline=K)
    d.ellipse([cx - 3, fy - 10, cx + 3, fy - 1], fill=belly)
    for px in (cx - 6, cx + 2):
        d.ellipse([px, fy - 3, px + 4, fy], fill=belly, outline=K)
    for s in (-1, 1):
        d.polygon([(cx + s * 9, fy - 18), (cx + s * 8, fy - 30), (cx + s * 2, fy - 24)], fill=col, outline=K)
        d.polygon([(cx + s * 7, fy - 21), (cx + s * 7, fy - 27), (cx + s * 4, fy - 24)], fill=PINK)
    d.ellipse([cx - 9, fy - 26, cx + 9, fy - 11], fill=col, outline=K)
    d.line([(cx - 1, fy - 25), (cx - 1, fy - 22)], fill=dark)
    d.line([(cx + 1, fy - 25), (cx + 1, fy - 23)], fill=dark)
    eyes(d, [(cx - 5, fy - 20), (cx + 3, fy - 20)], t, phase, sing)
    d.point((cx, fy - 16), fill=PINK)
    if sing:                                          # Maul offen: Miau!
        d.rectangle([cx - 1, fy - 15, cx + 1, fy - 13], fill=K)
        d.point((cx, fy - 13), fill=(240, 90, 110, 255))
    else:
        d.point((cx, fy - 15), fill=K); d.point((cx - 1, fy - 14), fill=K); d.point((cx + 1, fy - 14), fill=K)
    for x in (cx - 7, cx - 6, cx + 6, cx + 7):
        d.point((x, fy - 16), fill=PINK)
    for s in (-1, 1):
        d.line([(cx + s * 10, fy - 17), (cx + s * 13, fy - 18)], fill=(120, 110, 130, 255))
        d.line([(cx + s * 10, fy - 15), (cx + s * 13, fy - 14)], fill=(120, 110, 130, 255))
    hat(d, cx - 5, cx + 5, fy - 24, t, phase)
    return cx, fy - 36

# ---------- Dackel (als Sprite, damit er in beide Richtungen laufen kann) ----------
SPR_W, SPR_CX, SPR_FY = 72, 40, 50
def dachshund_sprite(cols, t, phase, moving, age):
    col, dark, tan = cols
    spr = Image.new("RGBA", (SPR_W, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    cx, fy = SPR_CX, SPR_FY - jump_of(age, 3)
    a = math.sin(t * 14 + phase) * 0.7
    tx, ty = cx + 12 + 7 * math.cos(-0.9 + a), fy - 9 + 7 * math.sin(-0.9 + a)
    d.line([(cx + 11, fy - 9), (tx, ty)], fill=K, width=3)
    d.line([(cx + 11, fy - 9), (tx, ty)], fill=col, width=1)
    step = int(t * 10) % 2
    for i, lx in enumerate((cx - 11, cx - 6, cx + 3, cx + 8)):
        lift = 2 if moving and (i % 2) == step else 0
        d.rectangle([lx + (1 if moving and lift else 0), fy - 5, lx + 3, fy - lift], fill=dark, outline=K)
    d.ellipse([cx - 15, fy - 13, cx + 13, fy - 3], fill=col, outline=K)
    d.ellipse([cx - 9, fy - 8, cx + 7, fy - 4], fill=tan)
    d.ellipse([cx - 23, fy - 23, cx - 8, fy - 9], fill=col, outline=K)
    sing = age < 0.32
    if sing:                                          # Maul auf: Ruff!
        d.polygon([(cx - 28, fy - 11), (cx - 18, fy - 11), (cx - 26, fy - 6)], fill=K)
        d.point((cx - 24, fy - 8), fill=(240, 90, 110, 255))
    d.ellipse([cx - 29, fy - 16, cx - 17, fy - 10 if sing else fy - 9], fill=tan, outline=K)
    d.rectangle([cx - 29, fy - 15, cx - 28, fy - 14], fill=K)
    if not sing:
        d.line([(cx - 25, fy - 11), (cx - 21, fy - 11)], fill=K)
        d.point((cx - 23, fy - 10), fill=PINK)
    eyes(d, [(cx - 19, fy - 19)], t, phase, sing)
    d.point((cx - 16, fy - 14), fill=PINK)
    ear = round(math.sin(t * (9 if moving else 3) + phase))
    d.ellipse([cx - 15 + ear, fy - 20, cx - 9 + ear, fy - 8 + (2 if sing else 0)], fill=dark, outline=K)
    hat(d, cx - 21, cx - 11, fy - 21, t, phase)
    return spr

# ---------- Hase ----------
def bunny(d, cx, fy, t, phase, age):
    shadow(d, cx, fy, 9)
    hop = abs(math.sin(math.pi * 2 * t + phase))
    fy -= round(hop * 8) + jump_of(age, 3)
    sing = age < 0.32
    grey = (214, 214, 230, 255)
    tilt = round(hop * 2)
    for s in (-1, 1):
        ex = cx + s * 6
        d.ellipse([ex - 3 + s * tilt, fy - 38 + tilt, ex + 2 + s * tilt, fy - 20], fill=WHITE, outline=K)
        d.ellipse([ex - 1 + s * tilt, fy - 34 + tilt, ex + s * tilt, fy - 23], fill=PINK)
    d.ellipse([cx - 7, fy - 13, cx + 7, fy], fill=WHITE, outline=K)
    d.ellipse([cx - 4, fy - 9, cx + 4, fy - 1], fill=grey)
    for px in (cx - 7, cx + 2):
        d.ellipse([px, fy - 3 + (1 if hop > .5 else 0), px + 5, fy + (1 if hop > .5 else 0)], fill=WHITE, outline=K)
    d.ellipse([cx - 8, fy - 24, cx + 8, fy - 10], fill=WHITE, outline=K)
    eyes(d, [(cx - 4, fy - 19), (cx + 3, fy - 19)], t, phase, sing)
    d.point((cx, fy - 15), fill=PINK)
    if sing:
        d.rectangle([cx - 1, fy - 14, cx + 1, fy - 13], fill=K)
    else:
        d.point((cx - 1, fy - 14), fill=K); d.point((cx + 1, fy - 14), fill=K)
    for x in (cx - 6, cx - 5, cx + 5, cx + 6):
        d.point((x, fy - 15), fill=PINK)
    d.rectangle([cx - 7, fy - 12, cx + 7, fy - 10], fill=(60, 160, 90, 255), outline=K)
    hat(d, cx - 4, cx + 4, fy - 23, t, phase)
    return cx, fy - 42

# ---------- Sprechblasen ----------
MINI = {"W": ["10001", "10001", "10101", "11011", "10001"], "R": ["110", "101", "110", "101", "101"], "U": ["101", "101", "101", "101", "111"],
        "F": ["111", "100", "110", "100", "100"], "!": ["1", "1", "1", "0", "1"],
        "M": ["10001", "11011", "10101", "10001", "10001"], "I": ["111", "010", "010", "010", "111"],
        "A": ["010", "101", "111", "101", "101"], "P": ["110", "101", "110", "100", "100"],
        "E": ["111", "100", "110", "100", "111"]}
WORD = {"d": ("WUFF!", (150, 80, 30, 255)), "c": ("MIAU!", (230, 70, 120, 255)), "b": ("PIEP!", (40, 140, 80, 255))}

def bubble(d, x, y, kind, age, width):
    word, col = WORD[kind]
    w = sum(len(MINI[c][0]) + 1 for c in word) + 3
    x = max(w // 2 + 1, min(width - w // 2 - 2, x))
    y -= round(2 * (1 - age / 0.12)) if age < 0.12 else 0          # kleiner Hupfer beim Erscheinen
    x0, y0 = x - w // 2, y - 9
    d.polygon([(x - 2, y0 + 8), (x + 2, y0 + 8), (x, y0 + 11)], fill=WHITE, outline=K)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + 8], radius=2, fill=WHITE, outline=K)
    d.line([(x - 1, y0 + 8), (x + 1, y0 + 8)], fill=WHITE)
    cx = x0 + 2
    for ch in word:
        for r, row in enumerate(MINI[ch]):
            for c, v in enumerate(row):
                if v == "1":
                    d.point((cx + c, y0 + 2 + r), fill=col)
        cx += len(MINI[ch][0]) + 1

# ---------- Herzen ----------
HEART = [".11.11.", "1111111", "1111111", ".11111.", "..111..", "...1..."]
def heart(d, x, y, s, col):
    for j, row in enumerate(HEART):
        for i, ch in enumerate(row):
            if ch == "1":
                d.rectangle([x + i * s, y + j * s, x + i * s + s - 1, y + j * s + s - 1],
                            fill=(255, 200, 220, 255) if j == 1 and i in (1, 2) else col)

# ---------- Schrift (Weihnachtsmarkt: Fraktur in Gold, Emma in Schwungschrift) ----------
def styled_line(text, font_file, size, cy, fill_top, fill_bot, inner, iw, outer, ow):
    m = Image.new("L", (TW, TH), 0)
    ImageDraw.Draw(m).text((TW // 2, cy), text, font=ImageFont.truetype(os.path.join(HERE, font_file), size),
                            fill=255, anchor="mm")
    m = m.point(lambda v: 255 if v > 110 else 0)  # harte Kanten = Pixellook
    bbox = m.getbbox()
    grad = Image.new("RGBA", (TW, TH))
    gd = ImageDraw.Draw(grad)
    for y in range(bbox[1], bbox[3] + 1):
        k = (y - bbox[1]) / max(1, bbox[3] - bbox[1])
        band = min(3, int(k * 4)) / 3                 # vier Farbstufen statt glattem Verlauf
        gd.line([(0, y), (TW, y)], fill=tuple(int(a + (b - a) * band) for a, b in zip(fill_top, fill_bot)) + (255,))
    e1 = m.filter(ImageFilter.MaxFilter(2 * iw + 1))
    e2 = e1.filter(ImageFilter.MaxFilter(2 * ow + 1))
    img = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    img.paste((30, 8, 28, 255), (0, 6), e2)
    img.paste(outer + (255,), (0, 0), e2)
    img.paste(inner + (255,), (0, 0), e1)
    img.paste(grad, (0, 0), m)
    pts = np.argwhere(np.array(m) > 0)
    sparks = [tuple(pts[i][::-1]) for i in np.random.default_rng(len(text)).choice(len(pts), 14, replace=False)]
    return img, m, bbox, sparks

TITLE = styled_line("Merry Christmas", "UnifrakturMaguntia-Book.ttf", 68, 74,
                    (255, 246, 180), (214, 128, 24), (110, 16, 32), 3, (255, 214, 110), 2)
NAME = styled_line("Emma", "GreatVibes-Regular.ttf", 150, 203,
                   (255, 214, 230), (222, 34, 92), (255, 255, 255), 3, (130, 16, 56), 2)

def sparkle(d, x, y, r, a):
    c = (255, 255, 240, a)
    d.line([(x - r, y), (x + r, y)], fill=c, width=2)
    d.line([(x, y - r), (x, y + r)], fill=c, width=2)
    d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=(255, 255, 255, 255))

def text_layer(t):
    lay = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for (img, m, bbox, sparks), start, dur, ph in ((TITLE, 0.2, 1.4, 0), (NAME, 1.5, 1.2, 1.3)):
        p = (t - start) / dur
        if p <= 0:
            continue
        rx = int(bbox[0] + (bbox[2] - bbox[0] + 20) * min(1, p))   # Schrift wird von links "geschrieben"
        bob = round(3 * math.sin(t * 2 + ph))
        part = img.crop((0, 0, rx, TH))
        lay.alpha_composite(part, (0, bob))
        if p < 1:
            sparkle(d, rx, (bbox[1] + bbox[3]) // 2 + bob + round(10 * math.sin(t * 20)), 9, 255)
        sh = ((t - start - dur) % 3.5) / 1.0          # Glanzstreifen alle 3,5 s
        if p >= 1 and sh < 1:
            band = Image.new("L", (TW, TH), 0)
            x = bbox[0] - 60 + (bbox[2] - bbox[0] + 120) * sh
            ImageDraw.Draw(band).polygon([(x, bbox[1]), (x + 24, bbox[1]), (x - 16, bbox[3]), (x - 40, bbox[3])], fill=170)
            shine = ImageChops.multiply(band, m)
            lay.paste((255, 255, 255, 255), (0, bob), shine)
        if p >= 1:
            for i, (sx, sy) in enumerate(sparks):
                k = (t * 0.9 + i * 0.37) % 2.2
                if k < 0.5:
                    sparkle(d, sx, sy + bob, round(2 + 6 * math.sin(math.pi * k / 0.5)), 230)
    return lay

# ---------- Szene ----------
BG = make_background()
DOGS = [("d0", ((168, 92, 48, 255), (112, 58, 32, 255), (214, 150, 96, 255)), 50, 8, 0.55, 0.0, 196),
        ("d1", ((70, 52, 58, 255), (44, 32, 38, 255), (200, 132, 72, 255)), 92, 10, 0.47, 2.0, 204),
        ("d2", ((226, 164, 98, 255), (184, 116, 62, 255), (250, 218, 168, 255)), 60, 26, 0.33, 4.1, 213)]
HEARTS = [(1.2 + i * 0.8, rng.randrange(30, 150)) for i in range(int(DUR / 0.8))]

def frame(t):
    img = BG.copy()
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for x, y, p in STARS:
        s = math.sin(t * 2 + p * 3)
        if s > -0.3:
            d.point((x, y), fill=(255, 255, 220, 255) if s > 0.7 else (170, 170, 210, 255))
    img.alpha_composite(TREE)
    tree_lights(glow, d, t)
    gift(d, 50, 224, 15, 10, (220, 50, 70, 255), (255, 220, 90, 255))
    gift(d, 68, 228, 10, 7, (70, 140, 230, 255), WHITE)
    gift(d, 106, 225, 13, 10, (250, 200, 60, 255), RED)
    gift(d, 122, 229, 9, 6, (150, 80, 200, 255), (255, 220, 90, 255))
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img)

    for st, x0 in HEARTS:
        age = t - st
        if 0 <= age < 2.4:
            heart(d, x0 + round(3 * math.sin(age * 4)), int(262 - age * 34), 1, (255, 95, 140, 255))

    # Tiere auf eigener Ebene mit 1,5facher Pixelgroesse (9 statt 6 Bildpixel je Spritepixel)
    lay = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
    ad = ImageDraw.Draw(lay)
    actors, bubbles = [], []
    for aid, cols, home, amp, w, ph, fy in DOGS:
        x = home + amp * math.sin(w * t + ph)
        v = amp * w * math.cos(w * t + ph)
        actors.append((fy, ("dog", aid, cols, round(x), fy, v, ph)))
    bx = 58 + 32 * (2 / math.pi) * math.asin(math.sin(t * 2 * math.pi / 13))   # Hase hoppelt hin und her
    actors.append((182, ("bunny", "b", round(bx), 182)))
    actors.append((166, ("cat", "c0", 18, 166, (246, 158, 70, 255), (206, 110, 40, 255), (255, 236, 210, 255), 0.0)))
    actors.append((164, ("cat", "c1", 102, 164, (170, 170, 186, 255), (120, 120, 140, 255), WHITE, 2.6)))
    for _, a in sorted(actors, key=lambda e: e[0]):
        age = sing_age(a[1], t)
        if a[0] == "dog":
            _, aid, cols, x, fy, v, ph = a
            spr = dachshund_sprite(cols, t, ph, abs(v) > 3, age)
            shadow(ad, x + (4 if v > 0 else -4), fy, 18)
            if v > 0:
                lay.alpha_composite(spr.transpose(Image.FLIP_LEFT_RIGHT), (x - (SPR_W - 1 - SPR_CX), fy - SPR_FY))
                hx = x + 15
            else:
                lay.alpha_composite(spr, (x - SPR_CX, fy - SPR_FY))
                hx = x - 15
            head = (hx, fy - 34)
        elif a[0] == "bunny":
            head = bunny(ad, a[2], a[3], t, 0.3, age)
        else:
            _, aid, x, fy, col, dark, belly, ph = a
            head = kitten(ad, x, fy, col, dark, belly, t, ph, age)
        if age < 0.45:
            bubbles.append((head, a[1][0], age))
    for (hx, hy), kind, age in bubbles:
        bubble(ad, hx, hy, kind, age, AW)

    top = Image.new("RGBA", (W, H), (0, 0, 0, 0))   # Schnee, Girlande und Herzen vor den Tieren
    td = ImageDraw.Draw(top)
    for fx, fy, sp, sz, ph in FLAKES:
        y = int((fy + sp * t) % (H + 4) - 2)
        x = int((fx + 4 * math.sin(t * 1.3 + ph)) % W)
        td.rectangle([x, y, x + sz - 1, y + sz - 1], fill=WHITE)
    garland(td, t)
    beat = (t / Q) % 1 < 0.2                          # Herzen pochen im Takt
    if t > 2.6:
        for x in (14, 152):
            heart(td, x - (1 if beat else 0), 62 - (1 if beat else 0), 2, (240, 50, 100, 255))

    FW, FH = TW * 2, TH * 2
    big = img.resize((FW, FH), Image.NEAREST)
    big.alpha_composite(lay.resize((AW * 9, AH * 9), Image.NEAREST).crop((0, 0, FW, FH)))
    big.alpha_composite(top.resize((FW, FH), Image.NEAREST))
    big.alpha_composite(text_layer(t).resize((FW, FH), Image.NEAREST))
    return big.convert("RGB")

# ---------- Ton ----------
SR = 44100
CHORDS = "C C C C F C D G C C C C F C G C".split()
BASS = {"C": ("C3", "G2"), "F": ("F2", "C3"), "D": ("D3", "A2"), "G": ("G2", "D3")}

def tone(f, dur, kind, vol, decay):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    ph = (tt * f) % 1
    w = np.where(ph < 0.25, 1.0, -1.0) if kind == "pulse" else (4 * np.abs(ph - 0.5) - 1 if kind == "tri" else np.sin(2 * np.pi * ph))
    env = np.minimum(1, tt / 0.005) * np.exp(-tt * decay) * np.minimum(1, (dur - tt) / 0.02)
    return w * env * vol

def load(name):
    with wave.open(os.path.join(HERE, "sfx", name + ".wav")) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    env = np.convolve(np.abs(x), np.ones(441) / 441, "same")
    on = np.where(env > env.max() * 0.08)[0]
    x = x[max(0, on[0] - 100):on[-1] + 400]
    seg = x[np.argmax(np.convolve(np.abs(x), np.ones(3528), "valid")):][:3528]
    ac = np.correlate(seg, seg, "full")[len(seg) - 1:]
    lag = 29 + np.argmax(ac[29:294])                # Grundton zwischen 150 und 1500 Hz
    return x / np.abs(x).max(), SR / lag

VOICE = {"d0": "bark1", "d1": "bark2", "d2": "bark4", "c0": "meow1", "c1": "meow2", "b": "squeak1"}
REG = {"d": 1.5, "c": 1.0, "b": 2.0}               # Lage relativ zur Melodie, nah an der echten Stimme
GAIN = {"d": 1.0, "c": 0.9, "b": 0.6}

def music():
    out = np.zeros(int((DUR + 1) * SR))
    def add(sig, at):
        i = int(at * SR); out[i:i + len(sig)] += sig[:len(out) - i]
    t = 4 * Q
    for name, q in MELODY:                            # leise Chiptune-Melodie als Stuetze unter den Tieren
        add(tone(NOTE[name], q * Q * 0.92, "pulse", 0.03, 2.5), t)
        add(tone(NOTE[name] * 2, q * Q * 1.5, "sine", 0.02, 4), t)
        t += q * Q
    for bar, ch in enumerate(CHORDS):
        for half, note in enumerate(BASS[ch]):
            add(tone(NOTE[note], 2 * Q * 0.9, "tri", 0.12, 1.5), (bar + 1) * 4 * Q + half * 2 * Q)
    noise = np.diff(np.random.default_rng(1).standard_normal(int(0.05 * SR) + 1))
    jingle = noise * np.exp(-np.arange(len(noise)) / SR * 60) * 0.025
    for k in range(int((DUR - Q) / (Q / 2))):
        add(jingle * (1.4 if k % 2 == 0 else 0.8), k * Q / 2)
    voices = {a: load(v) for a, v in VOICE.items()}
    for at, a, f, dur in EVENTS:
        x, f0 = voices[a]
        r = f * REG[a[0]] / f0
        y = np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x)   # Tonhoehe per Resampling
        n = min(len(y), int(max(dur * 1.05, 0.25) * SR))
        y = y[:n] * np.minimum(1, (n - np.arange(n)) / (0.03 * SR))
        add(y * GAIN[a[0]], at)
    out[-int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR))
    return (out / np.abs(out).max() * 0.89 * 32767).astype(np.int16)

if __name__ == "__main__":
    pcm = music()
    wav = os.path.join(HERE, "music.wav")
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{TW*2}x{TH*2}", "-framerate", str(FPS), "-i", "-", "-i", wav,
                           "-r", "30", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT],
                          stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        im = frame(i / FPS)
        if i in (int(4.3 * FPS), int(25.7 * FPS)):
            im.save(f"preview_{i}.png")
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    assert ff.wait() == 0, "ffmpeg fehlgeschlagen"
    os.remove(wav)
    print("fertig:", OUT, f"{DUR:.1f}s,", len(EVENTS), "Tierlaute")
