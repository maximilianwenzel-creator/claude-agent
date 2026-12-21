"""Pixel-Art Weihnachtsvideo fuer Emma: Babykatzen, Babydackel und Hase mit Weihnachtsmuetzen.
Rendert auf 180x320, skaliert pixelgenau auf 1080x1920 (9:16), Chiptune "Jingle Bells" (gemeinfrei).
Aufruf: python3 make_video.py [ausgabe.mp4]
"""
import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, S, FPS = 180, 320, 6, 12
BPM = 150
Q = 60 / BPM                      # Viertel in Sekunden
DUR = 70 * Q                      # 1 Takt Intro, 16 Takte Melodie, kurzer Ausklang
OUT = sys.argv[1] if len(sys.argv) > 1 else "merry_christmas_emma.mp4"
rng = random.Random(7)

K = (45, 28, 48)                  # Konturfarbe
WHITE, PINK, EYE = (252, 250, 255), (255, 150, 175), (25, 20, 35)
RED, DRED = (222, 40, 55), (150, 20, 40)

# ---------- Hintergrund (statisch) ----------
def make_background():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    top, bot = np.array((14, 16, 52)), np.array((88, 56, 128))
    for y in range(H):
        band = min(7, int(y / 245 * 8)) / 7          # gestufter Verlauf statt glatt: Pixel-Look
        d.line([(0, y), (W, y)], fill=tuple(int(v) for v in top + (bot - top) * band))
    # Mond
    d.ellipse([140, 92, 164, 116], fill=(250, 240, 200), outline=(220, 200, 150))
    for x, y in [(147, 100), (155, 106), (150, 110)]:
        d.rectangle([x, y, x + 1, y + 1], fill=(225, 212, 165))
    # Schneeboden mit sanften Huegeln
    for x in range(W):
        g = 242 + round(3 * math.sin(x / 19) + 2 * math.sin(x / 7 + 1))
        d.line([(x, g), (x, H)], fill=(238, 244, 255))
        d.point((x, g), fill=(200, 214, 242))
    for y in range(262, H, 9):                       # leichte Schneeschattierung
        for x in range(rng.randrange(0, 12), W, 23):
            d.line([(x, y), (x + 5, y)], fill=(214, 226, 248))
    return img

STARS = [(rng.randrange(W), rng.randrange(88, 236), rng.random() * 6) for _ in range(38)]
FLAKES = [[rng.uniform(0, W), rng.uniform(0, H), rng.uniform(8, 22), rng.choice((1, 1, 2)), rng.random() * 6]
          for _ in range(80)]

# ---------- Baum ----------
TIERS = [(160, 232, 46), (128, 192, 35), (106, 152, 23)]   # (Spitze y, Basis y, halbe Breite)
def in_tree(x, y):
    return any(t < y < b - 1 and abs(x - 90) < (y - t) / (b - t) * hw - 3 for t, b, hw in TIERS)
LIGHTS = []
while len(LIGHTS) < 34:
    x, y = rng.randrange(46, 134), rng.randrange(112, 228)
    if in_tree(x, y) and all(abs(x - a) + abs(y - b) > 9 for a, b, _ in LIGHTS):
        LIGHTS.append((x, y, rng.randrange(4)))
BALLS = [(78, 142), (101, 148), (90, 172), (70, 180), (110, 184), (60, 214), (84, 206), (118, 216), (100, 224)]
LIGHT_COLS = [(255, 80, 90), (255, 220, 80), (110, 190, 255), (255, 140, 220)]
BALL_COLS = [(230, 50, 70), (250, 200, 60), (90, 150, 240)]

def tree(d, t):
    d.rectangle([84, 228, 96, 245], fill=(120, 70, 40), outline=K)
    for top, base, hw in TIERS:
        d.polygon([(90, top), (90 - hw, base), (90 + hw, base)], fill=(42, 140, 72), outline=(18, 78, 44))
        d.polygon([(90, top + 3), (90 + hw - 5, base - 1), (90, base - 1)], fill=(32, 118, 62))
        for x in range(90 - hw + 2, 90 + hw - 1):     # Schnee auf den Zweigen
            if (x // 3) % 2 == 0:
                d.point((x, base - 1), fill=WHITE)
    for i, (x, y) in enumerate(BALLS):
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=BALL_COLS[i % 3], outline=K)
        d.point((x - 1, y - 1), fill=WHITE)
    step = int(t * 3)
    for x, y, c in LIGHTS:
        col = LIGHT_COLS[(c + step) % 4]
        d.rectangle([x, y, x + 1, y + 1], fill=col)
    # Stern mit Funkeln
    pts = [(90 + (8 if i % 2 == 0 else 3.5) * math.sin(i * math.pi / 5),
            102 - (8 if i % 2 == 0 else 3.5) * math.cos(i * math.pi / 5)) for i in range(10)]
    d.polygon(pts, fill=(255, 220, 70) if int(t * 4) % 2 else (255, 245, 170), outline=(200, 140, 20))
    if int(t * 2) % 3 == 0:
        for dx, dy in [(0, -12), (0, 9), (-12, 0), (12, 0)]:
            d.point((90 + dx, 102 + dy), fill=(255, 250, 200))

def gift(d, x, y, w, h, col, rib):
    d.rectangle([x, y, x + w, y + h], fill=col, outline=K)
    d.rectangle([x + w // 2 - 1, y, x + w // 2 + 1, y + h], fill=rib)
    d.line([(x + 1, y + 3), (x + w - 1, y + 3)], fill=rib)
    d.ellipse([x + w // 2 - 5, y - 4, x + w // 2 - 1, y], outline=rib)
    d.ellipse([x + w // 2 + 1, y - 4, x + w // 2 + 5, y], outline=rib)

# ---------- Muetze ----------
def hat(d, x0, x1, by, t, phase):
    sway = round(math.sin(t * 2.2 + phase) * 1.2)
    mid = x0 + (x1 - x0) * 0.55
    tip = (x1 + 4 + sway, by - 7)
    d.polygon([(x0 + 1, by - 2), (mid, by - 12), tip, (x1 - 1, by - 2)], fill=RED, outline=K)
    d.line([(mid + 1, by - 10), (x1 - 2, by - 3)], fill=DRED)
    d.ellipse([tip[0] - 2, tip[1] - 2, tip[0] + 2, tip[1] + 2], fill=WHITE, outline=K)
    d.rounded_rectangle([x0 - 1, by - 3, x1 + 1, by + 1], radius=1, fill=WHITE, outline=K)

def eyes(d, pts, t, phase):
    blink = (t + phase) % 3.7 < 0.14
    for x, y in pts:
        if blink:
            d.line([(x, y + 1), (x + 1, y + 1)], fill=EYE)
        else:
            d.rectangle([x, y, x + 1, y + 2], fill=EYE)
            d.point((x, y), fill=WHITE)

def shadow(d, cx, fy, rx):
    d.ellipse([cx - rx, fy - 2, cx + rx, fy + 2], fill=(200, 212, 240))

# ---------- Tiere ----------
def kitten(d, cx, fy, col, dark, belly, t, phase):
    shadow(d, cx, fy, 10)
    fy -= 1 if math.sin(t * 2.5 + phase) > 0.5 else 0
    for i in range(11):                               # Schwanz, wedelnd
        x = cx + 6 + i * 0.9
        y = fy - 3 - i * 1.1 + math.sin(t * 3 + phase + i * 0.35) * i * 0.3
        d.rectangle([x - 1, y - 1, x + 2, y + 2], fill=K)
    for i in range(11):
        x = cx + 6 + i * 0.9
        y = fy - 3 - i * 1.1 + math.sin(t * 3 + phase + i * 0.35) * i * 0.3
        d.rectangle([x, y, x + 1, y + 1], fill=col if i < 9 else belly)
    d.ellipse([cx - 7, fy - 13, cx + 7, fy], fill=col, outline=K)
    d.ellipse([cx - 3, fy - 10, cx + 3, fy - 1], fill=belly)
    for px in (cx - 6, cx + 2):
        d.ellipse([px, fy - 3, px + 4, fy], fill=belly, outline=K)
    for s in (-1, 1):                                 # Ohren
        d.polygon([(cx + s * 9, fy - 18), (cx + s * 8, fy - 30), (cx + s * 2, fy - 24)], fill=col, outline=K)
        d.polygon([(cx + s * 7, fy - 21), (cx + s * 7, fy - 27), (cx + s * 4, fy - 24)], fill=PINK)
    d.ellipse([cx - 9, fy - 26, cx + 9, fy - 11], fill=col, outline=K)
    d.line([(cx - 1, fy - 25), (cx - 1, fy - 22)], fill=dark)   # Stirnstreifen
    d.line([(cx + 1, fy - 25), (cx + 1, fy - 23)], fill=dark)
    eyes(d, [(cx - 5, fy - 20), (cx + 4, fy - 20)], t, phase)
    d.point((cx, fy - 16), fill=PINK)
    d.point((cx, fy - 15), fill=K)
    d.point((cx - 1, fy - 14), fill=K)
    d.point((cx + 1, fy - 14), fill=K)
    for x in (cx - 7, cx - 6, cx + 6, cx + 7):
        d.point((x, fy - 16), fill=PINK)
    for s in (-1, 1):                                 # Schnurrhaare
        d.line([(cx + s * 10, fy - 17), (cx + s * 13, fy - 18)], fill=WHITE)
        d.line([(cx + s * 10, fy - 15), (cx + s * 13, fy - 14)], fill=WHITE)
    hat(d, cx - 5, cx + 5, fy - 24, t, phase)

def dachshund(d, cx, fy, t, phase):
    col, dark, tan = (168, 92, 48), (112, 58, 32), (214, 150, 96)
    shadow(d, cx - 4, fy, 18)
    fy -= 1 if math.sin(t * 2.5 + phase) > 0.5 else 0
    a = math.sin(t * 14) * 0.7                        # Schwanz wedelt schnell
    tx, ty = cx + 12 + 7 * math.cos(-0.9 + a), fy - 9 + 7 * math.sin(-0.9 + a)
    d.line([(cx + 11, fy - 9), (tx, ty)], fill=K, width=3)
    d.line([(cx + 11, fy - 9), (tx, ty)], fill=col, width=1)
    for lx in (cx - 11, cx - 6, cx + 3, cx + 8):
        d.rectangle([lx, fy - 5, lx + 3, fy], fill=dark, outline=K)
    d.ellipse([cx - 15, fy - 13, cx + 13, fy - 3], fill=col, outline=K)
    d.ellipse([cx - 9, fy - 8, cx + 7, fy - 4], fill=tan)
    d.ellipse([cx - 23, fy - 23, cx - 8, fy - 9], fill=col, outline=K)
    d.ellipse([cx - 29, fy - 16, cx - 17, fy - 9], fill=tan, outline=K)
    d.rectangle([cx - 29, fy - 15, cx - 28, fy - 14], fill=K)        # Nase
    d.line([(cx - 25, fy - 11), (cx - 21, fy - 11)], fill=K)          # Maul
    d.point((cx - 23, fy - 10), fill=PINK)                            # Zunge
    eyes(d, [(cx - 19, fy - 19)], t, phase)
    d.point((cx - 16, fy - 14), fill=PINK)
    ear = round(math.sin(t * 3 + phase))
    d.ellipse([cx - 15 + ear, fy - 20, cx - 9 + ear, fy - 8], fill=dark, outline=K)
    hat(d, cx - 21, cx - 11, fy - 21, t, phase)

def bunny(d, cx, fy, t, phase):
    grey = (214, 214, 230)
    shadow(d, cx, fy, 9)
    c = (t + phase) % 3.2                             # regelmaessiges Hoppeln
    if c < 0.5:
        fy -= round(math.sin(c / 0.5 * math.pi) * 9)
    for s in (-1, 1):
        ex = cx + s * 6
        d.ellipse([ex - 3, fy - 38, ex + 2, fy - 20], fill=WHITE, outline=K)
        d.ellipse([ex - 1, fy - 34, ex, fy - 23], fill=PINK)
    d.ellipse([cx - 7, fy - 13, cx + 7, fy], fill=WHITE, outline=K)
    d.ellipse([cx - 4, fy - 9, cx + 4, fy - 1], fill=grey)
    for px in (cx - 7, cx + 2):
        d.ellipse([px, fy - 3, px + 5, fy], fill=WHITE, outline=K)
    d.ellipse([cx - 8, fy - 24, cx + 8, fy - 10], fill=WHITE, outline=K)
    eyes(d, [(cx - 4, fy - 19), (cx + 3, fy - 19)], t, phase)
    d.point((cx, fy - 15), fill=PINK)
    d.point((cx - 1, fy - 14), fill=K)
    d.point((cx + 1, fy - 14), fill=K)
    for x in (cx - 6, cx - 5, cx + 5, cx + 6):
        d.point((x, fy - 15), fill=PINK)
    d.rectangle([cx - 7, fy - 12, cx + 7, fy - 10], fill=(60, 160, 90), outline=K)   # Schal
    hat(d, cx - 4, cx + 4, fy - 23, t, phase)

# ---------- Herzen ----------
HEART = [".1.1.", "11111", "11111", ".111.", "..1.."]
HEARTS = [(1.2 + i * 0.9, [56, 86, 126, 158][i % 4] + rng.randrange(-4, 5)) for i in range(int(DUR / 0.9))]
def hearts(d, t):
    for st, x0 in HEARTS:
        age = t - st
        if 0 <= age < 2.6:
            x, y = x0 + round(3 * math.sin(age * 4)), 262 - age * 30
            for j, row in enumerate(HEART):
                for i, ch in enumerate(row):
                    if ch == "1":
                        d.point((x + i, y + j), fill=(255, 95, 140) if j else (255, 170, 200))

# ---------- Schrift ----------
FONT = {
    "M": ["1...1", "11.11", "1.1.1", "1.1.1", "1...1", "1...1", "1...1"],
    "E": ["11111", "1....", "1....", "1111.", "1....", "1....", "11111"],
    "R": ["1111.", "1...1", "1...1", "1111.", "1.1..", "1..1.", "1...1"],
    "Y": ["1...1", "1...1", ".1.1.", "..1..", "..1..", "..1..", "..1.."],
    "C": [".111.", "1...1", "1....", "1....", "1....", "1...1", ".111."],
    "H": ["1...1", "1...1", "1...1", "11111", "1...1", "1...1", "1...1"],
    "I": [".111.", "..1..", "..1..", "..1..", "..1..", "..1..", ".111."],
    "S": [".1111", "1....", "1....", ".111.", "....1", "....1", "1111."],
    "T": ["11111", "..1..", "..1..", "..1..", "..1..", "..1..", "..1.."],
    "A": [".111.", "1...1", "1...1", "11111", "1...1", "1...1", "1...1"],
    "<": [".11.11.", "1111111", "1111111", ".11111.", "..111..", "...1..."],  # Herz
}

def gradient(y0, h, c0, c1):
    img = Image.new("RGB", (W, H), c1)
    d = ImageDraw.Draw(img)
    for y in range(h):
        k = y / max(1, h - 1)
        d.line([(0, y0 + y), (W, y0 + y)], fill=tuple(int(a + (b - a) * k) for a, b in zip(c0, c1)))
    return img

def text_line(img, txt, y0, s, t, start, fill_img, outline, grow, wave_amp):
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    widths = [len(FONT[ch][0]) * s if ch != " " else 3 * s for ch in txt]
    x = (W - (sum(widths) + s * (len(txt) - 1))) // 2
    for i, ch in enumerate(txt):
        age = t - (start + i * 0.08)
        if ch != " " and age >= 0:
            drop = -60 * (1 - age / 0.35) ** 2 if age < 0.35 else -3 * math.exp(-(age - 0.35) * 6) * abs(math.sin((age - 0.35) * 14))
            dy = round(drop + wave_amp * math.sin(t * 3 + i * 0.6))
            for r, row in enumerate(FONT[ch]):
                for c, v in enumerate(row):
                    if v == "1":
                        md.rectangle([x + c * s, y0 + dy + r * s, x + c * s + s - 1, y0 + dy + r * s + s - 1], fill=255)
        x += widths[i] + s
    edge = mask.filter(ImageFilter.MaxFilter(grow))
    img.paste((30, 14, 40), (0, 2), edge)            # Schlagschatten
    img.paste(outline, (0, 0), edge)
    img.paste(fill_img, (0, 0), mask)

GOLD = gradient(14, 16, (255, 246, 170), (240, 160, 40))
GOLD2 = gradient(32, 16, (255, 246, 170), (240, 160, 40))
PINKG = gradient(54, 30, (255, 200, 220), (240, 60, 110))

# ---------- Frame ----------
BG = make_background()
def frame(t):
    img = BG.copy()
    d = ImageDraw.Draw(img)
    for x, y, p in STARS:
        if math.sin(t * 2 + p * 3) > -0.3:
            d.point((x, y), fill=(255, 255, 220) if math.sin(t * 2 + p * 3) > 0.7 else (170, 170, 210))
    tree(d, t)
    gift(d, 52, 234, 14, 10, (220, 50, 70), (255, 220, 90))
    gift(d, 68, 238, 10, 7, (70, 140, 230), WHITE)
    gift(d, 108, 236, 12, 9, (250, 200, 60), RED)
    bunny(d, 152, 284, t, 0.7)
    dachshund(d, 48, 300, t, 1.9)
    kitten(d, 92, 304, (246, 158, 70), (206, 110, 40), (255, 236, 210), t, 0.0)
    kitten(d, 128, 296, (170, 170, 186), (120, 120, 140), WHITE, t, 2.6)
    hearts(d, t)
    for fx, fy, sp, sz, ph in FLAKES:
        y = (fy + sp * t) % (H + 4) - 2
        x = (fx + 4 * math.sin(t * 1.3 + ph)) % W
        x, y = int(x), int(y)
        d.rectangle([x, y, x + sz - 1, y + sz - 1], fill=WHITE)
    text_line(img, "MERRY", 14, 2, t, 0.3, GOLD, (150, 24, 40), 3, 1.2)
    text_line(img, "CHRISTMAS", 32, 2, t, 0.7, GOLD2, (150, 24, 40), 3, 1.2)
    text_line(img, "<EMMA<", 54, 4, t, 1.6, PINKG, WHITE, 5, 1.6)
    return img

# ---------- Musik: Jingle Bells (gemeinfrei) als Chiptune ----------
SR = 44100
NOTE = {"C3": 130.81, "D3": 146.83, "G2": 98.0, "A2": 110.0, "F2": 87.31,
        "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99}
A = [("E5", 1), ("E5", 1), ("E5", 2)] * 2 + [("E5", 1), ("G5", 1), ("C5", 1.5), ("D5", .5), ("E5", 4),
     ("F5", 1), ("F5", 1), ("F5", 1.5), ("F5", .5), ("F5", 1), ("E5", 1), ("E5", 1), ("E5", .5), ("E5", .5)]
MELODY = A + [("E5", 1), ("D5", 1), ("D5", 1), ("E5", 1), ("D5", 2), ("G5", 2)] + \
         A + [("G5", 1), ("G5", 1), ("F5", 1), ("D5", 1), ("C5", 4)]
CHORDS = "C C C C F C D G C C C C F C G C".split()
BASS = {"C": ("C3", "G2"), "F": ("F2", "C3"), "D": ("D3", "A2"), "G": ("G2", "D3")}

def tone(f, dur, kind, vol, decay):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    ph = (tt * f) % 1
    w = np.where(ph < 0.25, 1.0, -1.0) if kind == "pulse" else (4 * np.abs(ph - 0.5) - 1 if kind == "tri" else np.sin(2 * np.pi * ph))
    env = np.minimum(1, tt / 0.005) * np.exp(-tt * decay) * np.minimum(1, (dur - tt) / 0.02)
    return w * env * vol

def music():
    out = np.zeros(int((DUR + 1) * SR))
    def add(sig, at):
        i = int(at * SR); out[i:i + len(sig)] += sig[:len(out) - i]
    t = 4 * Q
    for name, q in MELODY:
        add(tone(NOTE[name], q * Q * 0.92, "pulse", 0.16, 2.5), t)
        add(tone(NOTE[name] * 2, q * Q * 1.5, "sine", 0.06, 4), t)       # Glockenspiel
        t += q * Q
    for bar, ch in enumerate(CHORDS):
        for half, note in enumerate(BASS[ch]):
            add(tone(NOTE[note], 2 * Q * 0.9, "tri", 0.28, 1.5), (bar + 1) * 4 * Q + half * 2 * Q)
    noise = np.diff(np.random.default_rng(1).standard_normal(int(0.05 * SR) + 1))  # hochpassiges Rauschen = Schellen
    jingle = noise * np.exp(-np.arange(len(noise)) / SR * 60) * 0.05
    for k in range(int((DUR - Q) / (Q / 2))):
        add(jingle * (1.4 if k % 2 == 0 else 0.8), k * Q / 2)
    out[-int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR))
    return (out / np.abs(out).max() * 0.89 * 32767).astype(np.int16)

if __name__ == "__main__":
    pcm = music()
    with wave.open("music.wav", "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
    n = int(DUR * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W*S}x{H*S}", "-framerate", str(FPS), "-i", "-", "-i", "music.wav",
                           "-r", "30", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT],
                          stdin=subprocess.PIPE)
    for i in range(n):
        im = frame(i / FPS)
        if i == int(6 * FPS):
            im.resize((W * S, H * S), Image.NEAREST).save("preview.png")
        ff.stdin.write(im.resize((W * S, H * S), Image.NEAREST).tobytes())
    ff.stdin.close()
    assert ff.wait() == 0, "ffmpeg fehlgeschlagen"
    print("fertig:", OUT, f"{DUR:.1f}s")
