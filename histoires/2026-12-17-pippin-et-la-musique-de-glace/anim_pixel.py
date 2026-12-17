import math, random, sys
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
import speech
import story
from speech import talking, SPANS

W, H, S, FPS = 1280, 720, 0.25, 30
SCENE_S, TEXT_S = 0.25, 0.5
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


@lru_cache(None)
def _font(px):
    return ImageFont.truetype(FONT, max(6, px))


def font(sz):
    return _font(int(sz * S))


def P(v):
    return int(round(v * S))


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def back(x):
    x = clamp01(x)
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def lerp(a, b, u):
    return a + (b - a) * u


def lerpc(c1, c2, u):
    return tuple(int(lerp(a, b, u)) for a, b in zip(c1, c2))


def circ(d, x, y, r, fill):
    d.ellipse([P(x - r), P(y - r), P(x + r), P(y + r)], fill=fill)


def ell(d, x, y, rx, ry, fill):
    d.ellipse([P(x - rx), P(y - ry), P(x + rx), P(y + ry)], fill=fill)


# ---------------------------------------------------------------- helpers
ANCHORS = {}
GY = 650                                   # sol : les pieds des personnages



def path(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t < t1:
            return lerp(a, b, ease((t - t0) / (t1 - t0)))
    return keys[-1][1]


# ---------------------------------------------------------------- background
def star(d, x, y, r, rot, col):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = rot + i * math.pi / 5 - math.pi / 2
        pts.append((P(x + rr * math.cos(a)), P(y + rr * math.sin(a))))
    d.polygon(pts, fill=col)


def plain_cloud(d, x, y, k):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, (250, 252, 255))
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)],
                        radius=P(16 * k), fill=(250, 252, 255))


def sun(d, t):
    cx, cy = 130, 115
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 70 * math.cos(a)), P(cy + 70 * math.sin(a)),
                P(cx + 95 * math.cos(a)), P(cy + 95 * math.sin(a))],
               fill=(255, 205, 60), width=P(8))
    circ(d, cx, cy, 58, (255, 215, 70))
    circ(d, cx, cy, 50, (255, 228, 100))
    circ(d, cx - 17, cy - 8, 5, (90, 60, 40))
    circ(d, cx + 17, cy - 8, 5, (90, 60, 40))
    d.arc([P(cx - 18), P(cy - 2), P(cx + 18), P(cy + 22)], 20, 160,
          fill=(90, 60, 40), width=P(4))
    circ(d, cx - 30, cy + 10, 7, (255, 170, 120))
    circ(d, cx + 30, cy + 10, 7, (255, 170, 120))


# ---------------------------------------------------------------- characters
INK = (50, 35, 35)


def eyes(d, x, y, sp, r, mood, t, seed=0):
    blink = ((t + seed) % 3.4) < 0.12
    for sx in (-1, 1):
        ex = x + sx * sp
        if mood in ("closed", "happy", "strain", "puff") or blink:
            if mood == "strain":
                d.line([P(ex - r), P(y - r * 0.5 * sx), P(ex + r), P(y + r * 0.5 * sx)], fill=INK, width=P(4))
            else:
                d.arc([P(ex - r), P(y - r * 0.8), P(ex + r), P(y + r)], 200, 340, fill=INK, width=P(4))
        elif mood == "dizzy":
            d.line([P(ex - r), P(y - r), P(ex + r), P(y + r)], fill=INK, width=P(4))
            d.line([P(ex - r), P(y + r), P(ex + r), P(y - r)], fill=INK, width=P(4))
        elif mood == "sad":
            ell(d, ex, y + 2, r * 0.8, r * 0.9, INK)
            circ(d, ex + 2, y - 2, r * 0.3, (255, 255, 255))
            d.line([P(ex - sx * r * 1.1), P(y - r * 2.2), P(ex + sx * r * 0.9), P(y - r * 1.6)],
                   fill=INK, width=P(3))
        else:
            ell(d, ex, y, r * 0.8, r, INK)
            circ(d, ex + 2, y - 3, r * 0.32, (255, 255, 255))


def mouth(d, x, my, mood, talk, w=12):
    if talk > 0.02:
        ell(d, x, my, w * 0.85, 3 + 9 * talk, (140, 50, 60))
    elif mood == "puff":
        circ(d, x, my + 2, w * 0.45, (140, 50, 60))
    elif mood in ("happy", "closed"):
        d.pieslice([P(x - w * 1.2), P(my - 8), P(x + w * 1.2), P(my + 12)], 0, 180, fill=(140, 50, 60))
    elif mood in ("oops", "dizzy"):
        ell(d, x, my + 2, w * 0.6, 6, (140, 50, 60))
    elif mood == "sad":
        d.arc([P(x - w), P(my), P(x + w), P(my + 14)], 200, 340, fill=INK, width=P(4))
    elif mood == "strain":
        d.line([P(x - w), P(my + 2), P(x + w), P(my + 2)], fill=INK, width=P(4))
    else:
        d.arc([P(x - w), P(my - 8), P(x + w), P(my + 6)], 20, 160, fill=INK, width=P(4))


def splash_stars(d, cx, cy, g, n=8, rr0=50, col2=(255, 220, 60)):
    for i in range(n):
        a = i * 2 * math.pi / n + g * 2
        rr = rr0 + 60 * g
        sz = 12 * math.sin(math.pi * min(1, g))
        if sz > 1:
            star(d, cx + rr * math.cos(a), cy + rr * math.sin(a), sz, g * 4 + i,
                 col2 if i % 2 else (255, 255, 255))


def bounce(t, f=6.0, h=14):
    return abs(math.sin(t * f)) * h



# ---------------------------------------------------------------- personnages
GW, GWD, GBR = (252, 250, 244), (218, 212, 202), (195, 135, 85)
HORN = (205, 185, 150)


def goat(d, x, gy, t, mood="smile", talk=0.0, lean=0.0, wet=0.0, run=0.0):
    """Nuno la petite chèvre (de face). Renvoie le haut de la tête."""
    by = gy - 64
    for lx, k in ((-38, 1), (38, 1), (-15, 0), (15, 0)):
        ph = math.sin(run * 14 + lx) * 6 if run else 0
        top_y = by + 10 - 6 * k
        d.rectangle([P(x + lx - 8), P(top_y), P(x + lx + 8), P(gy - 10 - ph)], fill=GWD if k else GW)
        d.rectangle([P(x + lx - 9), P(gy - 13 - ph), P(x + lx + 9), P(gy - ph)], fill=(110, 80, 70))
    ell(d, x, by, 56, 46, GWD)
    ell(d, x, by - 3, 52, 42, GW)
    ell(d, x + 24, by - 10, 18, 14, GBR)
    ell(d, x - 30, by + 14, 10, 8, GBR)
    hx, hy = x + lean, by - 94
    # collier et clochette
    d.arc([P(hx - 30), P(by - 66), P(hx + 30), P(by - 26)], 30, 150, fill=(70, 140, 230), width=P(7))
    circ(d, hx, by - 26, 10, (255, 205, 50))
    circ(d, hx, by - 22, 3, (150, 110, 30))
    # cornes
    for sx in (-1, 1):
        for k in range(7):
            u = k / 6
            circ(d, hx + sx * (16 + 10 * u + 8 * u * u), hy - 34 - 26 * u + 6 * u * u, 8 - 3 * u, HORN)
    # oreilles
    for sx in (-1, 1):
        ell(d, hx + sx * 50, hy - 4 + (6 if mood == "sad" else 0), 22, 10, GWD)
        ell(d, hx + sx * 50, hy - 3 + (6 if mood == "sad" else 0), 14, 5, (255, 190, 190))
    circ(d, hx, hy, 44, GWD)
    circ(d, hx, hy - 2, 41, GW)
    ell(d, hx + 6, hy - 34, 18, 9, GBR)                     # mèche brune
    # barbichette
    d.polygon([(P(hx - 9), P(hy + 36)), (P(hx + 9), P(hy + 36)), (P(hx + 2), P(hy + 62))], fill=GWD)
    ell(d, hx, hy + 18, 23, 16, (255, 218, 208))
    circ(d, hx - 7, hy + 12, 3, (150, 90, 90))
    circ(d, hx + 7, hy + 12, 3, (150, 90, 90))
    mouth(d, hx, hy + 24, mood, talk, 9)
    eyes(d, hx, hy - 10, 18, 9, mood, t)
    circ(d, hx - 31, hy + 10, 7, (255, 170, 185))
    circ(d, hx + 31, hy + 10, 7, (255, 170, 185))
    if wet > 0.02:
        for i in range(6):
            u = (t * 1.8 + i * 0.37) % 1
            dx = [-50, -20, 10, 40, -36, 28][i]
            circ(d, x + dx, by - 20 + 70 * u, 5 * wet, (110, 190, 255))
        for sx in (-1, 1):
            circ(d, hx + sx * 22, hy - 44 + 4 * math.sin(t * 6), 4 * wet, (110, 190, 255))
    return hx, hy - 72


LW, LWD, LF, LD = (252, 252, 255), (222, 222, 236), (250, 228, 212), (95, 85, 100)


def lamb(d, x, gy, t, mood="smile", talk=0.0, tears=False, lift=0.0, walk=0.0, lean=0.0):
    """Lulu le petit agneau, tourné vers la droite. Renvoie le haut de la tête."""
    for i, lx in enumerate((-36, -14, 16, 36)):
        sw = math.sin(walk * 13 + i * 1.7) * 7 if walk else 0
        d.line([P(x + lx), P(gy - 55 - lift), P(x + lx + sw), P(gy - 6)], fill=LD, width=P(9))
        ell(d, x + lx + sw, gy - 5, 7, 5, (60, 50, 60))
    cy = gy - 80 - lift
    ell(d, x, cy + 6, 58, 38, LWD)
    for k in range(10):
        a = k * 2 * math.pi / 10
        circ(d, x + 46 * math.cos(a), cy + 28 * math.sin(a), 22, LWD)
    for k in range(10):
        a = k * 2 * math.pi / 10
        circ(d, x + 44 * math.cos(a), cy - 3 + 26 * math.sin(a), 20, LW)
    ell(d, x, cy - 2, 46, 28, LW)
    circ(d, x - 54, cy - 8, 12, LW)                          # petite queue
    hx, hy = x + 50 + lean, cy - 44
    droop = 8 if mood == "sad" else 0
    ell(d, hx - 30, hy - 2 + droop, 20, 9, LD)
    ell(d, hx + 30, hy - 2 + droop, 20, 9, LD)
    ell(d, hx - 30, hy - 1 + droop, 12, 4, (255, 180, 190))
    ell(d, hx + 30, hy - 1 + droop, 12, 4, (255, 180, 190))
    ell(d, hx, hy + 4, 27, 31, (225, 200, 185))
    ell(d, hx, hy + 3, 25, 29, LF)
    for dx, dy in [(-16, -26), (0, -32), (16, -26), (-8, -20), (8, -20)]:
        circ(d, hx + dx, hy + dy, 12, LW)
    # petite fleur violette dans la laine
    fx, fy = hx + 14, hy - 38
    for k in range(5):
        a = k * 2 * math.pi / 5
        circ(d, fx + 6 * math.cos(a), fy + 6 * math.sin(a), 5, (175, 110, 230))
    circ(d, fx, fy, 4, (255, 220, 70))
    eyes(d, hx, hy - 2, 11, 7, mood, t, 1.3)
    ell(d, hx, hy + 14, 5, 3, (200, 120, 130))
    mouth(d, hx, hy + 20, mood, talk, 7)
    circ(d, hx - 18, hy + 10, 5, (255, 165, 185))
    circ(d, hx + 18, hy + 10, 5, (255, 165, 185))
    if tears:
        for s in (-1, 1):
            u = (t * 1.6 + (0.5 if s > 0 else 0)) % 1
            circ(d, hx + s * 13, hy + 2 + 34 * u, 5, (110, 190, 255))
    return hx, hy - 46


def butterfly(d, x, y, t, k=1.0, col=(255, 150, 50), col2=(255, 215, 80), face=False, talk=0.0, sp=14):
    w = 0.25 + 0.75 * abs(math.cos(t * sp))
    for s in (-1, 1):
        ell(d, x + s * 19 * w * k, y - 9 * k, 19 * w * k + 2, 16 * k, col)
        ell(d, x + s * 13 * w * k, y + 10 * k, 12 * w * k + 2, 11 * k, col2)
        circ(d, x + s * 21 * w * k, y - 11 * k, 5 * k * w + 1, (255, 255, 255))
    ell(d, x, y + 2 * k, 5 * k, 17 * k, (80, 55, 70))
    circ(d, x, y - 18 * k, 8 * k, (80, 55, 70))
    for s in (-1, 1):
        d.line([P(x + s * 3 * k), P(y - 24 * k), P(x + s * 12 * k), P(y - 38 * k)], fill=(80, 55, 70),
               width=max(1, P(3 * k)))
        circ(d, x + s * 12 * k, y - 38 * k, 3 * k, (80, 55, 70))
    if face:
        circ(d, x - 3 * k, y - 19 * k, 2 * k, (255, 255, 255))
        circ(d, x + 3 * k, y - 19 * k, 2 * k, (255, 255, 255))
        if talk > 0.05:
            circ(d, x, y - 13 * k, 2 * k, (255, 150, 160))
    return x, y - 44 * k


def ball(d, x, y, rot=0.0):
    circ(d, x, y, 25, (200, 45, 55))
    circ(d, x, y, 23, (240, 70, 70))
    nx, ny = math.cos(rot), math.sin(rot)
    d.line([P(x - 23 * nx), P(y - 23 * ny), P(x + 23 * nx), P(y + 23 * ny)], fill=(255, 215, 60), width=P(9))
    circ(d, x - 8, y - 9, 6, (255, 170, 170))



# ---------------------------------------------------------------- monde : la cascade gelée, un matin d'hiver
from PIL import ImageChops

NT, LT = 650, 420                           # places habituelles de Nuno et Lulu
NB, LB = 660, 290                           # leurs places dans la fanfare
HOLE = (1075, 340)                          # le trou de Pippin dans le vieil arbre
ICX = [320, 350, 380, 410, 440]             # les glaçons sous le rebord de pierre
ICL = [120, 100, 80, 62, 46]
ICTOP = 418
SNOW, SNOWS, SNOWD = (248, 250, 255), (226, 234, 250), (196, 210, 238)
ICE, ICEL, ICED = (195, 228, 250), (240, 250, 255), (150, 200, 235)
ROCK, ROCKD = (150, 140, 188), (122, 112, 162)
BARK, BARKD = (128, 94, 70), (96, 70, 52)
RAINB = [(255, 110, 120), (255, 170, 70), (255, 225, 80), (120, 210, 110), (100, 170, 250)]
BAND = story.BAND


def pine(d, x, y, h, col=(55, 130, 85)):
    d.rectangle([P(x - 6), P(y - 14), P(x + 6), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (90, 170, 110), k * 0.25))
        d.polygon([(P(x - w * 0.22), P(y0 - h * 0.25)), (P(x + w * 0.22), P(y0 - h * 0.25)),
                   (P(x), P(y0 - h * 0.45))], fill=SNOW)


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def sun(d, t, big=0.0):
    cx, cy = 560, 100
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 64 * math.cos(a)), P(cy + 64 * math.sin(a)),
                P(cx + 86 * math.cos(a)), P(cy + 86 * math.sin(a))], fill=(255, 205, 60), width=P(8))
    circ(d, cx, cy, 52, (255, 215, 70))
    circ(d, cx, cy, 45, (255, 228, 100))
    if big > 0.5:
        for sx in (-1, 1):
            d.arc([P(cx + sx * 15 - 6), P(cy - 12), P(cx + sx * 15 + 6), P(cy - 2)], 200, 340,
                  fill=(90, 60, 40), width=P(4))
        d.pieslice([P(cx - 18), P(cy - 4), P(cx + 18), P(cy + 22)], 0, 180, fill=(170, 70, 60))
    else:
        circ(d, cx - 15, cy - 8, 5, (90, 60, 40))
        circ(d, cx + 15, cy - 8, 5, (90, 60, 40))
        d.arc([P(cx - 16), P(cy - 2), P(cx + 16), P(cy + 20)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 28, cy + 10, 7, (255, 170, 120))
    circ(d, cx + 28, cy + 10, 7, (255, 170, 120))


@lru_cache(None)
def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    top, bot = (105, 170, 240), (215, 235, 252)
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))
    d.rectangle([0, h, int(W * S), int(H * S)], fill=bot)
    return img


def snowline(d, a, b, w):
    """Neige posée sur une branche de a vers b."""
    for k in range(9):
        u = k / 8
        ell(d, lerp(a[0], b[0], u), lerp(a[1], b[1], u) - w * 0.5, w * 0.9, w * 0.45, SNOW)


@lru_cache(None)
def make_land():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, (col, base) in enumerate([((168, 162, 215), 575), ((192, 186, 230), 590)]):
        peaks = [(80, 360), (420, 330), (760, 350), (1010, 300), (1260, 350)] if row == 0 else \
                [(260, 440), (600, 420), (880, 430), (1180, 415)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.34
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
            for j in range(-2, 3):
                circ(d, px + j * wv * kk * 0.4, py + (base - py) * kk, wv * kk * 0.22, (250, 250, 255))
    for cx, cy, rx, ry, c in [(300, 606, 360, 40, SNOWS), (800, 604, 380, 44, (234, 240, 252)),
                              (1180, 606, 300, 40, SNOWS)]:
        ell(d, cx, cy, rx, ry, c)
    for x, hh in [(560, 100), (620, 130), (700, 95), (760, 120), (840, 105), (905, 85)]:
        pine(d, x, 600, hh)
    # le sol de neige
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOWS)
    for i in range(4):
        d.rectangle([0, P(616 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOWS, SNOW, (i + 1) / 4))
    rng = random.Random(20)
    for _ in range(60):
        x, y = rng.uniform(0, 1280), rng.uniform(622, 716)
        ell(d, x, y, rng.uniform(8, 18), 3, SNOWS)
    # la falaise et la cascade gelée (à gauche)
    cliff = [(0, 170), (90, 150), (200, 168), (280, 210), (318, 300), (332, 390), (322, 612), (0, 612)]
    d.polygon([(P(x), P(y)) for x, y in cliff], fill=ROCKD)
    d.polygon([(P(x - 10), P(y + 8)) for x, y in cliff], fill=ROCK)
    for x, y, r in [(40, 330, 26), (260, 470, 22), (60, 520, 30), (280, 330, 18)]:
        circ(d, x, y, r, ROCKD)
    for k in range(12):                                       # neige sur le haut de la falaise
        u = k / 11
        x = lerp(0, 300, u)
        y = path(x, [(0, 168), (90, 148), (200, 166), (300, 218)])
        circ(d, x, y, 20, SNOW)
    d.polygon([(P(118), P(160)), (P(214), P(166)), (P(232), P(612)), (P(100), P(612))], fill=ICED)
    d.polygon([(P(124), P(162)), (P(208), P(168)), (P(224), P(608)), (P(108), P(608))], fill=ICE)
    for x0, x1, c in [(140, 136, ICEL), (176, 182, ICEL), (198, 208, ICED), (158, 152, ICED)]:
        d.line([P(x0), P(180), P(x1), P(590)], fill=c, width=P(6))
    ell(d, 165, 616, 160, 22, ICED)
    ell(d, 165, 613, 150, 17, ICE)
    ell(d, 120, 610, 50, 5, ICEL)
    # le rebord de pierre où pendent les glaçons
    d.polygon([(P(300), P(376)), (P(478), P(386)), (P(470), P(422)), (P(300), P(426))], fill=ROCKD)
    d.polygon([(P(300), P(374)), (P(472), P(384)), (P(462), P(414)), (P(300), P(418))], fill=ROCK)
    for k in range(8):
        circ(d, lerp(300, 474, k / 7), lerp(372, 382, k / 7), 13, SNOW)
    # le vieil arbre de Pippin (à droite)
    d.polygon([(P(1002), P(652)), (P(1148), P(652)), (P(1112), P(100)), (P(1038), P(100))], fill=BARKD)
    d.polygon([(P(1010), P(650)), (P(1140), P(650)), (P(1104), P(100)), (P(1046), P(100))], fill=BARK)
    for a, b, w in [((1066, 268), (900, 240), 16), ((1090, 210), (1250, 168), 16), ((1070, 140), (990, 30), 14),
                    ((1085, 130), (1170, 20), 14), ((1078, 110), (1080, -10), 18), ((960, 246), (920, 210), 8),
                    ((1200, 178), (1230, 140), 8)]:
        d.line([P(a[0]), P(a[1]), P(b[0]), P(b[1])], fill=BARK, width=P(w))
        snowline(d, a, b, w)
    for y in (180, 440, 560):
        d.arc([P(1056), P(y), P(1086), P(y + 20)], 200, 340, fill=BARKD, width=P(3))
    ell(d, HOLE[0], HOLE[1], 46, 52, BARKD)
    ell(d, HOLE[0], HOLE[1], 41, 47, (58, 38, 32))
    ell(d, HOLE[0], HOLE[1] - 54, 36, 9, SNOW)
    ell(d, 1076, 650, 110, 14, SNOW)
    return img


def draw_icicles(d, t):
    rb = ease((t - 140.0) / 2.0) if t > 140 else 0.0
    for i, (x, L) in enumerate(zip(ICX, ICL)):
        g = 0.0
        for who, te, ins in BAND:
            if ins == i and 0 <= t - te < 0.6:
                g = max(g, 1 - (t - te) / 0.6)
        wob = 3 * g * math.sin(t * 40)
        base = lerpc(ICE, RAINB[i], rb)
        col = lerpc(base, (255, 252, 210), g)
        tip = (x + wob, ICTOP + L)
        d.polygon([(P(x - 11), P(ICTOP)), (P(x + 11), P(ICTOP)), (P(tip[0]), P(tip[1]))], fill=ICED)
        d.polygon([(P(x - 8), P(ICTOP)), (P(x + 8), P(ICTOP)), (P(tip[0]), P(tip[1] - 4))], fill=col)
        d.line([P(x - 3), P(ICTOP + 4), P(lerp(x, tip[0], 0.6) - 2), P(ICTOP + L * 0.6)], fill=ICEL, width=P(3))
        if g > 0.3:
            for k in range(4):
                a = k * math.pi / 2 + t * 6
                star(d, tip[0] + 16 * math.cos(a), tip[1] - 10 + 16 * math.sin(a), 5 * g, t * 5, (255, 255, 255))
    if rb > 0.5:                                              # petites étincelles arc-en-ciel
        for k in range(8):
            r = random.Random(k * 7 + 3)
            ph = (t * r.uniform(0.6, 1.1) + r.random()) % 1
            if ph < 0.5:
                x = r.uniform(300, 470)
                y = r.uniform(400, 560)
                star(d, x, y, 7 * math.sin(math.pi * ph * 2), t * 3 + k, RAINB[k % 5])


# ---------------------------------------------------------------- l'invité : Pippin le petit pic
PB, PBD, PR, PCR = (46, 46, 66), (28, 28, 42), (228, 56, 66), (246, 236, 214)
SCARF, SCARFD = (95, 200, 150), (60, 160, 115)
BEAK, BEAKD = (150, 140, 125), (110, 100, 92)


PK = 1.5                                    # taille de Pippin


def woodpecker(d, x, y, t, mood="smile", talk=0.0, flap=0.0, face=-1, bob=0.0, k=PK):
    """Pippin (de face, bec tourné vers `face`) : dos noir à points blancs, ventre crème, visage blanc,
    calotte rouge, petite écharpe verte. (x, y) = centre du corps. Renvoie le haut de la tête."""
    d.polygon([(P(x - 10 * k), P(y + 20 * k)), (P(x + 10 * k), P(y + 20 * k)), (P(x + 5 * k), P(y + 46 * k)),
               (P(x - 5 * k), P(y + 46 * k))], fill=PBD)
    for sx in (-1, 1):
        if flap:
            a = math.sin(t * flap)
            wx, wy = x + sx * 30 * k, y - (8 + 16 * a) * k
            ell(d, wx, wy, 22 * k, 11 * k, PB)
            for j in range(3):
                circ(d, wx + sx * (j * 8 - 4) * k, wy - k, 2.8 * k, (255, 255, 255))
        else:
            ell(d, x + sx * 21 * k, y + 4 * k, 10 * k, 22 * k, PB)
            for j in range(3):
                circ(d, x + sx * 22 * k, y + (-6 + j * 9) * k, 2.8 * k, (255, 255, 255))
    ell(d, x, y, 22 * k, 28 * k, PB)
    ell(d, x, y + 6 * k, 14 * k, 20 * k, PCR)
    for sx in (-1, 1):
        d.line([P(x + sx * 7 * k), P(y + 24 * k), P(x + sx * 10 * k), P(y + 34 * k)], fill=(150, 140, 130),
               width=P(4 * k))
    hx, hy = x + face * bob * 0.6, y - 36 * k + bob
    circ(d, hx, hy, 23 * k, PBD)
    circ(d, hx, hy, 21 * k, (252, 252, 252))
    d.chord([P(hx - 22 * k), P(hy - 22 * k), P(hx + 22 * k), P(hy + 22 * k)], 196, 344, fill=PR)
    circ(d, hx - face * 12 * k, hy - 14 * k, 6 * k, PR)        # petite huppe rouge
    ow = 2 + 7 * talk if talk > 0.02 else (5 if mood == "oops" else 0)
    b0 = hx + face * 13 * k
    d.polygon([(P(b0), P(hy - 2 * k)), (P(b0), P(hy + 6 * k)), (P(hx + face * 33 * k), P(hy + (3 - ow * 0.3) * k))],
              fill=BEAK)
    d.polygon([(P(b0), P(hy + (6 + ow * 0.5) * k)), (P(b0), P(hy + (11 + ow * 0.5) * k)),
               (P(hx + face * 28 * k), P(hy + (8 + ow * 0.6) * k))], fill=BEAKD)
    eyes(d, hx - face * 3 * k, hy + k, 8 * k, 4.5 * k, mood, t, 2.1)
    circ(d, hx + (-face * 3 - 14) * k, hy + 10 * k, 4 * k, (255, 170, 185))
    circ(d, hx + (-face * 3 + 14) * k, hy + 10 * k, 4 * k, (255, 170, 185))
    d.rounded_rectangle([P(hx - 19 * k), P(hy + 17 * k), P(hx + 19 * k), P(hy + 26 * k)], radius=P(4 * k), fill=SCARF)
    d.rectangle([P(hx + (-face * 8 - 4) * k), P(hy + 22 * k), P(hx + (-face * 8 + 4) * k), P(hy + 40 * k)],
                fill=SCARFD)
    return hx, hy - 26 * k


# ---------------------------------------------------------------- mouvements
def arc_pos(t, t0, t1, a, b, h):
    g = clamp01((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) - h * math.sin(math.pi * g)


def seg(t, t0, t1, a, b):
    return lerp(a, b, ease((t - t0) / (t1 - t0)))


def lin(t, t0, t1, a, b):
    return lerp(a, b, clamp01((t - t0) / (t1 - t0)))


def dance(t, ph=0.0, h=22):
    return abs(math.sin((t + ph) * 4.2)) * h


def hop(t, tc, dur, h):
    g = (t - tc) / dur + 0.5
    return h * math.sin(math.pi * g) if 0 < g < 1 else 0.0


def toward(t, t0, t1, a, b, wob=0.0):
    g = ease((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) + wob * math.sin(g * 9)


def pulse(who, t, ins=None, dur=0.35):
    """1 juste après un coup de `who` (sur l'instrument ins), puis 0."""
    v = 0.0
    for w, te, i in BAND:
        if w == who and (ins is None or i == ins) and 0 <= t - te < dur:
            v = max(v, 1 - (t - te) / dur)
    return v


def follow(who, t, posf, t_start, start):
    """Position qui va d'un coup au suivant (fanfare)."""
    ev = [(te, i) for w, te, i in BAND if w == who and i >= 0 and te >= t_start]
    if not ev or t < ev[0][0] - 0.9:
        return start
    if t < ev[0][0]:
        return toward(t, ev[0][0] - 0.9, ev[0][0] - 0.1, start, posf(ev[0][1]))
    for (ta, ia), (tb, ib) in zip(ev, ev[1:]):
        if ta <= t < tb:
            return toward(t, ta + 0.1, tb - 0.05, posf(ia), posf(ib))
    return posf(ev[-1][1])


SNOWT = (56.9, 57.5)                        # la neige de la branche tombe sur Nuno
BELL_ON = lambda t: pulse("nuno", t, -1, 0.5)


def nuno_state(t):
    """x, h, mood, lean, run, snowy"""
    x, h, mood, lean, run, snowy = NT, 0.0, "smile", 0.0, 0.0, 0.0
    if t < 9.0:
        mood, h = "happy", hop(t, 0.9, 0.6, 30) + hop(t, 2.6, 0.6, 30)
    elif t < 19.0:
        mood, h = "happy", hop(t, 11.8, 0.6, 52) + hop(t, 12.6, 0.6, 52)
    elif t < 30.4:
        mood = "happy" if (t < 19.4 or t > 20.3) else "smile"
    elif t < 50.4:
        mood = "happy" if 42.2 < t < 43.6 else "smile"
        h = hop(t, 42.7, 0.5, 40)
        if 49.0 < t < 50.4:
            mood = "sad"
    elif t < 52.4:
        mood = "happy"
    elif t < 54.0:
        x, run, mood = seg(t, 52.4, 54.0, NT, 930), t, "happy"
    elif t < SNOWT[0]:
        x, mood = 930, "happy"
        h = hop(t, 54.7, 0.8, 80) + hop(t, 55.7, 0.8, 80) + hop(t, 56.7, 0.8, 70)
    elif t < 66.0:
        x, snowy = 930, 1.0 if t >= SNOWT[1] else 0.0
        mood = "oops" if t < 59.0 else "happy" if t < 61.0 else "sad" if t < 65.0 else "oops"
    elif t < 66.8:
        x, mood, lean = 930, "closed", 14 * math.sin(t * 30)
        snowy = 1 - (t - 66.0) / 0.8
    elif t < 68.4:
        x, run, mood = seg(t, 66.8, 68.4, 930, NT), t, "happy"
    elif t < 88.4:
        mood = "happy" if 79.8 < t < 86.0 else "smile"
        if 75.8 < t < 77.0:
            mood = "oops"
    elif t < 92.0:
        mood, h = "happy", hop(t, 88.9, 0.7, 75)
    elif t < 99.0:
        mood = "oops" if t < 94.0 else "smile"
    elif t < 101.0:
        mood = "sad"
    elif t < 111.4:
        mood = "happy" if t > 104.0 else "smile"
    elif t < 113.0:
        x, run, mood = seg(t, 111.4, 113.0, NT, NB), t, "happy"
    elif t < 145.0:
        x, mood = NB, "happy"
        h = hop(t, 139.2, 0.5, 34) + hop(t, 139.8, 0.5, 34) + hop(t, 140.4, 0.5, 34)
    else:
        x, mood, h = NB, "happy", dance(t, 0.0, 24)
    b = BELL_ON(t)
    if b > 0:
        lean += 12 * math.sin(t * 34) * b
    return x, h, mood, lean, run, snowy


def lulu_pos(i):
    return (ICX[i] - LB - 50, 0)


def lulu_state(t):
    """x, mood, lift, lean, walk"""
    x, mood, lift, lean, walk = LT, "smile", 0.0, 0.0, 0.0
    if t < 13.0:
        mood, lift = "happy", 4 * abs(math.sin(t * 4.2 + 1.5))
    elif t < 21.8:
        mood, lift = "happy", hop(t, 13.9, 0.6, 34) + hop(t, 14.6, 0.6, 34)
    elif t < 49.0:
        mood = "happy" if (t < 31.0 or 36.8 < t < 43.6) else "smile"
        if 21.8 < t < 23.0:
            mood = "oops"
    elif t < 50.4:
        mood = "sad"
    elif t < 88.0:
        mood = "happy" if (58.6 < t < 61.0 or 79.8 < t < 88.0) else "smile"
        if 61.0 < t < 65.0:
            mood = "sad"
    elif t < 88.6:
        mood, lean = "happy", 18 * math.sin(math.pi * (t - 88.0) / 0.6)
    elif t < 92.2:
        mood = "happy"
    elif t < 94.6:
        mood = "dizzy"
    elif t < 111.4:
        mood = "smile"
        if 96.6 < t < 98.6 or t > 101.8:
            mood = "happy"
        elif 98.6 < t < 101.0:
            mood = "sad"
    elif t < 113.2:
        x, walk, mood = seg(t, 111.4, 113.2, LT, LB), t, "happy"
    else:
        x, mood = LB, "happy"
        lean = follow("lulu", t, lulu_pos, 118.0, (0, 0))[0]
        lift = 6 * pulse("lulu", t, None, 0.3)
        if t > 145.0:
            lift += dance(t, 0.4, 14)
        if 140.4 < t < 141.6:
            lift += hop(t, 140.9, 0.5, 20)
    return x, mood, lift, lean, walk


def pip_pos(i):
    return (460, 530) if i == 3 else (490, 514)


def pippin_state(t):
    """None (caché) ou dict(mode, peek, x, y, flap, face, mood, bob)"""
    mood, peek = "smile", 0.0
    keys = [(37.0, 37.4, 0, 1), (43.4, 43.7, 1, 0), (54.6, 54.9, 0, 0.6), (54.9, 55.2, 0.6, 0),
            (75.8, 75.95, 0, 1), (76.8, 77.1, 1, 0), (96.6, 97.0, 0, 0.6), (98.6, 98.9, 0.6, 0),
            (123.8, 124.3, 0, 1)]
    for a, b, p0, p1 in keys:
        if t >= a:
            peek = lerp(p0, p1, ease((t - a) / (b - a)))
    if t < 124.3:
        if peek < 0.05:
            return None
        if 75.8 < t < 77.1 or 54.6 < t < 55.2:
            mood = "oops"
        elif 96.6 < t < 99.0 or t > 123.0:
            mood = "happy"
        return dict(mode="hole", peek=peek, x=HOLE[0], y=HOLE[1] + 36 * PK, flap=0, face=-1, mood=mood, bob=0)
    if t < 130.2:
        bob = 8 * pulse("pippin", t, -2, 0.2)
        return dict(mode="out", peek=1, x=HOLE[0], y=HOLE[1] + 36 * PK, flap=0, face=-1, mood="happy", bob=bob)
    if t < 133.0:
        x, y = arc_pos(ease((t - 130.2) / 2.8) * 2.8 + 130.2, 130.2, 133.0, (HOLE[0], HOLE[1] + 36 * PK),
                       pip_pos(4), 120)
        return dict(mode="fly", peek=1, x=x, y=y, flap=18, face=-1, mood="happy", bob=0)
    x, y = follow("pippin", t, pip_pos, 134.0, pip_pos(4))
    p = pulse("pippin", t, None, 0.25)
    y += 3 * math.sin(t * 5)
    return dict(mode="fly", peek=1, x=x - 6 * p, y=y, flap=16, face=-1, mood="happy", bob=4 * p)


HOVER = lambda t: (780 + 40 * math.sin(t * 1.2), 255 + 12 * math.sin(t * 2.6))
NEARH = (930, 300)
BANDF1 = (520, 300)
TINK = (445, 505)
BANDF2 = lambda t: (330 + 50 * math.sin(t * 1.1), 260 + 20 * math.sin(t * 2.2))


def flutter_state(t, ltop):
    """(x, y, wing_speed)"""
    if t < 27.0:
        return None
    if t < 29.0:
        g = (t - 27.0) / 2.0
        a, b = (1340, 140), HOVER(29.0)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16
    if t < 35.0:
        return HOVER(t) + (14,)
    if t < 36.6:
        return toward(t, 35.0, 36.6, HOVER(35.0), NEARH) + (16,)
    if t < 44.0:
        return NEARH[0] + 6 * math.sin(t * 2), NEARH[1] + 8 * math.sin(t * 3), 12
    if t < 45.6:
        return toward(t, 44.0, 45.6, NEARH, HOVER(45.6)) + (14,)
    if t < 70.4:
        return HOVER(t) + (14,)
    if t < 72.0:
        return toward(t, 70.4, 72.0, HOVER(70.4), NEARH) + (8,)
    if t < 75.8:
        return NEARH[0] + 4 * math.sin(t * 2), NEARH[1] + 5 * math.sin(t * 3), 6
    if t < 76.8:
        return NEARH[0] + 10 + 6 * math.sin(t * 40), NEARH[1] - 10, 30
    seat = (ltop[0], ltop[1] + 16)
    if t < 79.4:
        g = (t - 76.8) / 2.6
        x, y = toward(t, 76.8, 79.4, (NEARH[0] + 10, NEARH[1] - 10), seat)
        a = g * 4 * math.pi
        return x + 50 * (1 - g) * math.sin(a), y - 50 * (1 - g) * (1 - math.cos(a)) * 0.6, 30
    if t < 86.0:
        return seat[0], seat[1], 5
    if t < 87.4:
        return toward(t, 86.0, 87.4, seat, HOVER(87.4)) + (14,)
    if t < 111.4:
        return HOVER(t) + (14,)
    if t < 113.0:
        return toward(t, 111.4, 113.0, HOVER(111.4), BANDF1) + (14,)
    if t < 121.4:
        return BANDF1[0] + 10 * math.sin(t * 1.5), BANDF1[1] + 8 * math.sin(t * 3), 14
    if t < 122.2:
        return toward(t, 121.4, 122.2, (BANDF1[0] + 10 * math.sin(121.4 * 1.5), BANDF1[1]), TINK) + (12,)
    if t < 123.8:
        return TINK[0], TINK[1] - 8 * pulse("flutter", t, 4, 0.3), 12
    if t < 125.4:
        return toward(t, 123.8, 125.4, TINK, BANDF2(125.4)) + (14,)
    if t < 145.0:
        return BANDF2(t) + (14,)
    if t < 146.4:
        return toward(t, 145.0, 146.4, BANDF2(145.0), (640, 230)) + (16,)
    a = (t - 146.4) * 1.3
    return 640 + 300 * math.sin(a), 230 + 40 * math.sin(a * 2), 17


def ball_state(t, ltop):
    """(x, y, rot)"""
    if t < 88.4:
        return 540, GY - 25, 0.3
    if t < 90.6:
        x = lin(t, 88.4, 90.6, 540, 980)
        return x, GY - 25, (x - 540) / 25
    if t < 92.2:
        x, y = arc_pos(t, 90.6, 92.2, (980, GY - 25), (ltop[0], ltop[1] - 18), 220)
        return x, y, -t * 6
    if t < 93.0:
        x, y = arc_pos(t, 92.2, 93.0, (ltop[0], ltop[1] - 18), (520, GY - 25), 60)
        return x, y, -t * 6
    return 520, GY - 25, 0.3


def snow_pile(d, cx, cy, k=1.0):
    blobs = [(-30, 6, 15), (-10, -6, 19), (14, -4, 17), (32, 8, 13), (0, 8, 16)]
    for dx, dy, r in blobs:
        circ(d, cx + dx * k, cy + dy * k, (r + 3) * k, SNOWD)
    for dx, dy, r in blobs:
        circ(d, cx + dx * k, cy + dy * k, r * k, SNOW)
    circ(d, cx - 12 * k, cy - 10 * k, 5 * k, (255, 255, 255))


def note_fx(d, t):
    """Petites notes de musique qui montent après chaque coup."""
    cols = [(255, 100, 150), (90, 150, 240), (255, 170, 40), (120, 190, 90), (170, 110, 230)]
    for n, (who, te, ins) in enumerate(BAND):
        a = t - te
        if not (0 <= a < 1.3) or ins == -3:
            continue
        if ins >= 0:
            sx, sy = ICX[ins] + 12, ICTOP + ICL[ins] - 20
        elif ins == -1:
            sx, sy = SRC["bell"]
        else:
            sx, sy = HOLE[0] - 50, HOLE[1] - 10
        x = sx + 18 * math.sin(a * 4 + n) + 14 * a
        y = sy - 80 * a
        d.text((P(x), P(y)), "♪" if n % 2 else "♫", font=font(int(34 + 8 * math.sin(math.pi * a / 1.3))),
               fill=cols[n % 5], anchor="mm", stroke_width=P(3), stroke_fill=(255, 255, 255))


def tap_fx(d, t):
    for who, te, ins in BAND:
        a = t - te
        if ins in (-2, -3) and 0 <= a < 0.6:
            x = HOLE[0] - 95 + (te * 37 % 30)
            y = HOLE[1] + 20 - 40 * a - (te * 53 % 40)
            d.text((P(x), P(y)), "tap!", font=font(28), fill=(255, 255, 255), anchor="mm",
                   stroke_width=P(5), stroke_fill=BARKD)


SRC = {}


def snowflakes(d, t, n=28):
    for i in range(n):
        r = random.Random(900 + i)
        x = (r.uniform(0, 1280) + 25 * math.sin(t * r.uniform(0.6, 1.2) + i)) % 1280
        y = (r.uniform(0, 760) + t * r.uniform(28, 50)) % 760 - 20
        circ(d, x, y, r.uniform(3, 5), (255, 255, 255))


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = make_back().copy()
    d = ImageDraw.Draw(img)
    sun(d, t, 1.0 if t > 140.0 else 0.0)
    for bx, y, kk, sp in [(300, 160, 0.7, 8), (900, 120, 0.6, 11)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk)
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    tops = {}

    nx, nh, nmood, nlean, nrun, nsnowy = nuno_state(t)
    lx, lmood, llift, llean, lwalk = lulu_state(t)
    ps = pippin_state(t)
    ngy = GY - nh
    nhx, nhy = nx + nlean, ngy - 158
    SRC["bell"] = (nhx, ngy - 90)
    ltop_est = (lx + 50 + llean, GY - 170 - llift)

    # la neige sur la branche, puis qui tombe
    if t < SNOWT[0]:
        snow_pile(d, 930, 228 + (2 * math.sin(t * 30) if t > 55.6 else 0), 1.0)
    elif t < SNOWT[1]:
        g = ((t - SNOWT[0]) / (SNOWT[1] - SNOWT[0])) ** 2
        snow_pile(d, 930, lerp(228, nhy - 50, g), 1.0)
    draw_icicles(d, t)

    # Pippin caché dans son trou (on ne voit que ce qui dépasse du trou)
    if ps and ps["mode"] == "hole":
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        top = woodpecker(dl, ps["x"], ps["y"] + (1 - ps["peek"]) * 95, t, ps["mood"], talking("pippin", t))
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).ellipse([P(HOLE[0] - 41), P(HOLE[1] - 47), P(HOLE[0] + 41), P(HOLE[1] + 47)],
                                     fill=255)
        img.paste(layer, (0, 0), ImageChops.multiply(layer.split()[3], mask))
        d = ImageDraw.Draw(img)
        if ps["peek"] > 0.3:
            tops["pippin"] = (HOLE[0], HOLE[1] - 60)

    tops["lulu"] = lamb(d, lx, GY, t, lmood, talking("lulu", t), False, llift, lwalk, llean)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if nsnowy > 0.02:                                         # Nuno, la chèvre de neige
        snow_pile(d, nhx, nhy - 50, nsnowy)
        snow_pile(d, nx - 4, ngy - 104, nsnowy * 1.1)
        tops["nuno"] = (tops["nuno"][0], tops["nuno"][1] - 10)

    if ps and ps["mode"] != "hole":
        tops["pippin"] = woodpecker(d, ps["x"], ps["y"], t, ps["mood"], talking("pippin", t), ps["flap"],
                                    ps["face"], ps["bob"])

    fp = flutter_state(t, tops["lulu"])
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])

    bp = ball_state(t, tops["lulu"])
    ball(d, bp[0], bp[1], bp[2])

    # ---------------- effets
    if 27.4 < t < 28.6 and fp:
        splash_stars(d, fp[0], fp[1], (t - 27.4) / 1.2, 6, 26)
    if 37.0 < t < 38.2:
        splash_stars(d, HOLE[0], HOLE[1], (t - 37.0) / 1.2, 8, 40)
    if 54.0 < t < SNOWT[1]:                                   # la neige qui tombe des branches
        for i in range(10):
            r = random.Random(i + 40)
            a = (t - 54.0 - r.uniform(0, 1.5))
            if a > 0:
                circ(d, r.uniform(880, 1060), 250 + a * r.uniform(150, 260), r.uniform(4, 7), SNOW)
    if SNOWT[1] < t < SNOWT[1] + 1.0:
        splash_stars(d, nhx, nhy - 40, (t - SNOWT[1]) / 1.0, 8, 50, (190, 220, 255))
    if 66.0 < t < 67.2:                                       # Nuno s'ébroue
        for i in range(10):
            a = i * 2 * math.pi / 10
            g = (t - 66.0) / 1.2
            circ(d, nx + (60 + 90 * g) * math.cos(a), ngy - 150 + (60 + 90 * g) * math.sin(a), 8 * (1 - g) + 1,
                 SNOW)
    if 75.8 < t < 76.6:
        splash_stars(d, NEARH[0] + 40, NEARH[1] - 10, (t - 75.8) / 0.8, 8, 30)
    if 79.4 < t < 80.4:
        splash_stars(d, tops["lulu"][0], tops["lulu"][1] + 10, (t - 79.4) / 1.0, 6, 30)
    if 90.6 < t < 91.4:
        splash_stars(d, 990, GY - 30, (t - 90.6) / 0.8, 6, 20)
    if 92.2 < t < 94.4:
        for i in range(3):
            a = t * 4 + i * 2.1
            star(d, tops["lulu"][0] + 36 * math.cos(a), tops["lulu"][1] + 8 + 12 * math.sin(a), 9, t * 3,
                 (255, 220, 60))
    if 104.0 < t < 105.4:
        splash_stars(d, tops["lulu"][0], tops["lulu"][1] - 10, (t - 104.0) / 1.4, 8, 30)
    if 124.0 < t < 125.2:
        splash_stars(d, HOLE[0], HOLE[1], (t - 124.0) / 1.2, 10, 50)
    if 141.0 < t < 142.6:
        splash_stars(d, 385, 470, (t - 141.0) / 1.6, 12, 90)
    note_fx(d, t)
    tap_fx(d, t)
    snowflakes(d, t, 22 if t < 145 else 34)
    if t > 146.0:                                             # étoiles de couleur pendant la fête
        for i in range(12):
            r = random.Random(i * 13 + 5)
            x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.5 + i)) % 1280
            y = (r.uniform(-100, 400) + (t - 146.0) * r.uniform(40, 70)) % 460 - 20
            star(d, x, y, r.uniform(5, 8), t * 2 + i, RAINB[i % 5])

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "pippin", "flutter"):
        if kk in tops:
            ANCHORS[kk] = tops[kk]
    return img, nx, GY, tops["lulu"]

def caption(d, text, t0, t1, t):
    if not (t0 <= t <= t1):
        return
    u = min(ease((t - t0) / 0.4), ease((t1 - t) / 0.3))
    off = (1 - u) * 130
    sz = 40
    while font(sz).getlength(text) / S > 1020:
        sz -= 1
    f = font(sz)
    tw = f.getlength(text) / S
    bw = tw + 70
    x0, y0 = 640 - bw / 2, 628 + off
    d.rounded_rectangle([P(x0 + 4), P(y0 + 6), P(x0 + bw + 4), P(y0 + 78)], radius=P(36),
                        fill=(40, 120, 175))
    d.rounded_rectangle([P(x0), P(y0), P(x0 + bw), P(y0 + 72)], radius=P(36),
                        fill=(255, 255, 255))
    d.text((P(640), P(y0 + 36)), text, font=f, fill=(90, 60, 140), anchor="mm")


def bubble(d, text, ax, ay, side, u):
    f = font(26)
    w = f.getlength(text) / S + 36
    off = (1 - u) * 18
    y0, y1 = ay - 72 + off, ay - 16 + off
    if side == "up":                                    # bulle centrée au-dessus de la tête
        y0, y1 = y0 - 22, y1 - 22
        x0 = min(max(ax - w / 2, 12), 1268 - w)
        tx = min(max(ax, x0 + 30), x0 + w - 30)
        tail = [(P(ax), P(ay + off * 0.3)), (P(tx - 15), P(y1 - 4)), (P(tx + 15), P(y1 - 4))]
    else:
        x0 = ax + 18 if side == "right" else ax - 18 - w
        x0 = min(max(x0, 12), 1268 - w)
        tail = [(P(ax), P(ay + off * 0.3)), (P(x0 + (22 if side == "right" else w - 52)), P(y1 - 4)),
                (P(x0 + (52 if side == "right" else w - 22)), P(y1 - 4))]
    ol = (90, 60, 140)
    d.rounded_rectangle([P(x0 - 3), P(y0 - 3), P(x0 + w + 3), P(y1 + 3)], radius=P(28), fill=ol)
    d.polygon([(a, b + P(3)) for a, b in tail], fill=ol)
    d.rounded_rectangle([P(x0), P(y0), P(x0 + w), P(y1)], radius=P(26), fill=(255, 255, 255))
    d.polygon(tail, fill=(255, 255, 255))
    d.text((P(x0 + w / 2), P((y0 + y1) / 2)), text, font=f, fill=ol, anchor="mm")


TITLE_COLS = [(255, 90, 120), (255, 150, 40), (240, 190, 20), (70, 180, 90),
              (60, 140, 250), (160, 100, 230)]


def title(d, t):
    if t > story.TITLE_OUT + 0.7:
        return
    series = getattr(story, "SERIES", "")
    if series:                                              # nom de la série, au-dessus du titre de l'épisode
        u = back((t + 0.1) / 0.4)
        out = ease((t - story.TITLE_OUT) / 0.6) * -320
        d.text((P(640), P(lerp(-60, 38, u) + out)), series, font=font(38), fill=(255, 255, 255), anchor="mm",
               stroke_width=P(6), stroke_fill=(90, 60, 140))
    text = story.TITLE
    tsz = 72
    while font(tsz).getlength(text) / S > 1150:
        tsz -= 2
    f = font(tsz)
    total = f.getlength(text) / S
    x = 640 - total / 2
    out = ease((t - story.TITLE_OUT) / 0.6) * -320
    ci = 0
    for i, ch in enumerate(text):
        wch = f.getlength(ch) / S
        u = back((t + 0.2 - i * 0.03) / 0.4)
        if ch != " " and u > 0:
            y = lerp(-140, 145 if getattr(story, "SERIES", "") else 115, u) + out + 6 * math.sin(t * 3 + i * 0.6)
            d.text((P(x), P(y)), ch, font=f, fill=TITLE_COLS[ci % 6], anchor="ls",
                   stroke_width=P(7), stroke_fill=(255, 255, 255))
        if ch != " ":
            ci += 1
        x += wch


def fin(d, t):
    if t < story.DURATION - 2.7:
        return
    u = back((t - story.DURATION + 2.7) / 0.7)
    sz = max(8, 95 * u)
    d.text((P(640), P(120 + 5 * math.sin(t * 4))), "The End!", font=font(sz),
           fill=(255, 100, 150), anchor="mm", stroke_width=P(8 * u), stroke_fill=(255, 255, 255))



def frame(t):
    global S
    img, x, y, head = scene(t)
    img = img.resize((int(W * TEXT_S), int(H * TEXT_S)), Image.NEAREST)
    S = TEXT_S
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    for who, t0, t1, text, side in SPANS:
        if t0 - 0.1 <= t <= t1 + 0.9 and who in ANCHORS:
            u = min(back((t - t0 + 0.1) / 0.3), ease((t1 + 0.9 - t) / 0.2))
            ax, ay = ANCHORS[who]
            bubble(d, text, ax, ay + 20, side, u)
    title(d, t)
    for text, c0, c1 in story.CAPTIONS:
        caption(d, text, c0, c1, t)
    fin(d, t)
    S = SCENE_S
    return img.resize((W, H), Image.NEAREST)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        for tt in sys.argv[2:]:
            frame(float(tt)).save(f"still_{tt}.png")
    else:
        f0, f1 = int(sys.argv[2]), int(sys.argv[3])
        out = sys.stdout.buffer
        for n in range(f0, f1):
            out.write(frame(n / FPS).tobytes())
