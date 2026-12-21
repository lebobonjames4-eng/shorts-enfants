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





# ---------------------------------------------------------------- monde : le tas de bois de Pepper, un après-midi d'hiver (le jour le plus court)
SNOW, SNOWS, SNOWD = (248, 250, 255), (226, 234, 250), (196, 210, 238)
WOOD, WOODD = (150, 105, 72), (112, 78, 55)
RAINB = [(255, 110, 120), (255, 170, 70), (255, 225, 80), (120, 210, 110), (100, 170, 250)]
DOGX = 165                                  # la niche de Pepper
PILEX = 1010                                # le tas de bûches
LOGR = 28
ROWS = 4
TOPGY = GY - 3 * 48 - 28 - 26               # le dessus du tas (là où se tient Pepper)
HEAPX = 1225                                # le gros tas de neige
STEPX = 852                                 # la marche de neige de Lulu
LAMPX = 292                                 # la petite lanterne près de la niche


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


def dusk(t):
    """0 = après-midi, 1 = coucher du soleil, 2 = nuit tombée."""
    if t < 118:
        return 0.0
    if t < 146:
        return (t - 118) / 28
    return 1 + clamp01((t - 146) / 7)


def sky(d, t):
    k = dusk(t)
    day = ((125, 175, 238), (222, 232, 250))
    sunset = ((150, 120, 200), (255, 175, 150))
    night = ((40, 45, 100), (120, 90, 160))
    if k <= 1:
        top, bot = lerpc(day[0], sunset[0], k), lerpc(day[1], sunset[1], k)
    else:
        top, bot = lerpc(sunset[0], night[0], k - 1), lerpc(sunset[1], night[1], k - 1)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))
    if k > 1.2:                                               # les premières étoiles
        for i in range(22):
            r = random.Random(900 + i)
            if (k - 1.2) * 30 > i:
                x, y = r.uniform(30, 1250), r.uniform(30, 380)
                tw = 4 + 2 * math.sin(t * 3 + i)
                star(d, x, y, tw, 0.2, (255, 245, 190))


def sun_pos(t):
    cx = 1120
    cy = 150 + 50 * clamp01(t / 140)
    if t > 146:
        cy = lerp(cy, 640, ease((t - 146) / 5.0))
    return cx, cy


def sun(d, t):
    cx, cy = sun_pos(t)
    if cy > 660:
        return
    k = min(dusk(t), 1.0)
    ray = lerpc((255, 205, 60), (255, 150, 80), k)
    for j in range(10):
        a = j * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 60 * math.cos(a)), P(cy + 60 * math.sin(a)),
                P(cx + 80 * math.cos(a)), P(cy + 80 * math.sin(a))], fill=ray, width=P(8))
    circ(d, cx, cy, 48, lerpc((255, 215, 70), (255, 160, 80), k))
    circ(d, cx, cy, 42, lerpc((255, 228, 100), (255, 185, 100), k))
    yawn = 143.0 < t < 147.4
    sleepy = 141.0 < t
    for sx in (-1, 1):
        if sleepy:
            d.arc([P(cx + sx * 14 - 6), P(cy - 11), P(cx + sx * 14 + 6), P(cy - 1)], 200, 340,
                  fill=(90, 60, 40), width=P(4))
        else:
            circ(d, cx + sx * 14, cy - 7, 5, (90, 60, 40))
    if yawn:
        g = math.sin(math.pi * clamp01((t - 143.0) / 4.4))
        ell(d, cx, cy + 12, 9, 4 + 9 * g, (150, 70, 60))
    else:
        d.arc([P(cx - 15), P(cy - 2), P(cx + 15), P(cy + 18)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 26, cy + 9, 7, (255, 160, 120))
    circ(d, cx + 26, cy + 9, 7, (255, 160, 120))


def log_end(d, x, y):
    circ(d, x, y, LOGR, (120, 80, 55))
    circ(d, x, y, LOGR - 4, (220, 175, 125))
    d.arc([P(x - 15), P(y - 15), P(x + 15), P(y + 15)], 0, 360, fill=(185, 135, 90), width=P(3))
    circ(d, x, y, 4, (170, 120, 80))


@lru_cache(None)
def make_land():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, (col, base) in enumerate([((168, 162, 215), 575), ((192, 186, 230), 590)]):
        peaks = [(120, 340), (470, 320), (780, 350), (1060, 310), (1290, 350)] if row == 0 else \
                [(300, 440), (640, 420), (930, 430), (1200, 415)]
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
    # la grange rouge de Lulu, au loin
    bx, by = 700, 596
    d.rectangle([P(bx - 46), P(by - 56), P(bx + 46), P(by)], fill=(200, 70, 65))
    d.polygon([(P(bx - 56), P(by - 52)), (P(bx + 56), P(by - 52)), (P(bx), P(by - 96))], fill=(120, 60, 70))
    d.polygon([(P(bx - 60), P(by - 50)), (P(bx + 60), P(by - 50)), (P(bx + 52), P(by - 60)), (P(bx), P(by - 100)),
               (P(bx - 52), P(by - 60))], fill=SNOW)
    d.rectangle([P(bx - 16), P(by - 34), P(bx + 16), P(by)], fill=(250, 245, 235))
    d.line([P(bx - 16), P(by - 34), P(bx + 16), P(by)], fill=(200, 70, 65), width=P(3))
    d.line([P(bx + 16), P(by - 34), P(bx - 16), P(by)], fill=(200, 70, 65), width=P(3))
    for x, hh in [(40, 110), (450, 90), (500, 120), (800, 85), (845, 115), (1250, 100)]:
        pine(d, x, 600, hh)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOWS)
    for i in range(4):
        d.rectangle([0, P(616 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOWS, SNOW, (i + 1) / 4))
    rng = random.Random(21)
    for _ in range(50):
        x, y = rng.uniform(0, 1280), rng.uniform(622, 716)
        ell(d, x, y, rng.uniform(8, 18), 3, SNOWS)
    # le gros tas de neige (à droite)
    for dx, dy, r in [(-50, 20, 48), (0, -6, 66), (60, 10, 60), (110, 30, 50)]:
        circ(d, HEAPX + dx, GY - 20 + dy, r + 4, SNOWD)
    for dx, dy, r in [(-50, 20, 48), (0, -6, 66), (60, 10, 60), (110, 30, 50)]:
        circ(d, HEAPX + dx, GY - 20 + dy, r, SNOW)
    circ(d, HEAPX - 20, GY - 66, 14, (255, 255, 255))
    # le tas de bûches (4 rangées : 5, 4, 3, 2)
    ell(d, PILEX, GY - 2, 160, 12, SNOWD)
    for k in range(ROWS):
        n = 5 - k
        for i in range(n):
            log_end(d, PILEX + (i - (n - 1) / 2) * 56, GY - 28 - 48 * k)
    for k in range(ROWS):                                     # neige sur les bûches
        n = 5 - k
        y = GY - 28 - 48 * k - LOGR + 2
        if k == ROWS - 1:
            ell(d, PILEX, y, 60, 9, SNOW)
            circ(d, PILEX - 30, y - 2, 8, SNOW)
            circ(d, PILEX + 24, y - 3, 9, SNOW)
        else:
            for sx in (-1, 1):
                ell(d, PILEX + sx * (n - 1) / 2 * 56, y + 2, 20, 6, SNOW)
    # la niche de Pepper
    x0 = DOGX
    ell(d, x0, GY - 2, 110, 12, SNOWD)
    d.rectangle([P(x0 - 82), P(GY - 132), P(x0 + 82), P(GY - 2)], fill=(222, 168, 92))
    d.rectangle([P(x0 - 78), P(GY - 128), P(x0 + 78), P(GY - 6)], fill=(250, 200, 110))
    for k in range(1, 5):
        d.line([P(x0 - 78), P(GY - 6 - k * 25), P(x0 + 78), P(GY - 6 - k * 25)], fill=(230, 178, 95), width=P(3))
    d.polygon([(P(x0 - 104), P(GY - 124)), (P(x0 + 104), P(GY - 124)), (P(x0), P(GY - 214))], fill=(170, 50, 55))
    d.polygon([(P(x0 - 96), P(GY - 128)), (P(x0 + 96), P(GY - 128)), (P(x0), P(GY - 206))], fill=(210, 70, 70))
    d.polygon([(P(x0 - 108), P(GY - 122)), (P(x0 - 92), P(GY - 136)), (P(x0), P(GY - 212)),
               (P(x0 + 92), P(GY - 136)), (P(x0 + 108), P(GY - 122)), (P(x0 + 60), P(GY - 140)),
               (P(x0), P(GY - 190)), (P(x0 - 60), P(GY - 140))], fill=SNOW)
    d.rectangle([P(x0 - 34), P(GY - 74), P(x0 + 34), P(GY - 4)], fill=(80, 55, 60))
    circ(d, x0, GY - 74, 34, (80, 55, 60))
    # la petite plaque avec un os
    d.rounded_rectangle([P(x0 - 38), P(GY - 172), P(x0 + 38), P(GY - 140)], radius=P(6), fill=(150, 105, 72))
    d.line([P(x0 - 18), P(GY - 156), P(x0 + 18), P(GY - 156)], fill=(255, 255, 255), width=P(7))
    for sx in (-1, 1):
        for sy in (-1, 1):
            circ(d, x0 + sx * 20, GY - 156 + sy * 5, 5, (255, 255, 255))
    # le poteau de la lanterne
    d.rectangle([P(LAMPX - 4), P(GY - 150), P(LAMPX + 4), P(GY - 2)], fill=WOODD)
    d.line([P(LAMPX), P(GY - 150), P(LAMPX - 26), P(GY - 150)], fill=WOODD, width=P(6))
    return img


def lantern(d, t):
    k = clamp01((t - 141) / 4)
    x, y = LAMPX - 26, GY - 126
    d.line([P(x), P(y - 24), P(x), P(y - 14)], fill=(80, 70, 70), width=P(3))
    if k > 0:
        circ(d, x, y, 24 + 10 * k + 2 * math.sin(t * 5), lerpc((250, 200, 140), (255, 225, 140), k))
    d.rounded_rectangle([P(x - 12), P(y - 16), P(x + 12), P(y + 16)], radius=P(4), fill=(60, 60, 80))
    d.rectangle([P(x - 8), P(y - 11), P(x + 8), P(y + 11)], fill=lerpc((200, 210, 230), (255, 220, 90), k))


def snowflake(d, x, y, r, rot=0.0, col=(255, 255, 255)):
    for j in range(3):
        a = rot + j * math.pi / 3
        d.line([P(x - r * math.cos(a)), P(y - r * math.sin(a)), P(x + r * math.cos(a)), P(y + r * math.sin(a))],
               fill=col, width=max(1, P(r * 0.28)))
    circ(d, x, y, r * 0.3, col)


def snowfall(d, t, n=36):
    for i in range(n):
        r = random.Random(300 + i)
        sp = r.uniform(25, 45)
        x = (r.uniform(0, 1280) + 24 * math.sin(t * 0.7 + i)) % 1280
        y = (r.uniform(0, 700) + t * sp) % 680 - 20
        circ(d, x, y, r.uniform(2.5, 4.5), (255, 255, 255))


def flipped(img, x, fn):
    """Dessine fn(d) en miroir autour de la verticale x (personnage tourné vers la gauche)."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    top = fn(ImageDraw.Draw(layer))
    layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
    off = int(round(2 * x * S)) - img.size[0]
    img.paste(layer, (off, 0), layer)
    return 2 * x - top[0], top[1]


# ---------------------------------------------------------------- l'invité : Pepper le petit chiot
PG, PGD, PGL = (204, 206, 220), (165, 167, 188), (240, 240, 248)
EAR, EARF = (96, 90, 112), (118, 112, 136)
SW, SWD = (90, 185, 120), (60, 145, 95)


def ear(d, ax, ay, ang, col):
    ca, sa = math.cos(ang), math.sin(ang)
    for k in range(6):
        u = k / 5
        circ(d, ax + 30 * u * ca, ay + 30 * u * sa, 7 + 5 * u, col)


def pup(d, x, gy, t, mood="smile", talk=0.0, run=0.0, lift=0.0, flap=0.0, wag=True):
    """Pepper, petit chiot gris (grandes oreilles tombantes gris foncé, tache autour de l'œil,
    pull vert à rayures blanches), tourné vers la droite. Renvoie le haut de la tête."""
    by = gy - 50 - lift
    # queue qui remue
    sw = math.sin(t * (16 if wag else 3)) * 12
    d.line([P(x - 40), P(by - 6), P(x - 52 + sw), P(by - 40)], fill=PGD, width=P(11))
    circ(d, x - 52 + sw, by - 40, 7, PGL)
    # pattes (celles du fond plus foncées)
    for i, (lx, bk) in enumerate([(-30, 1), (20, 1), (-18, 0), (32, 0)]):
        ph = max(0, math.sin(run * 14 + i * 1.7) * 7) if run else 0
        d.rectangle([P(x + lx - 7), P(by + 6), P(x + lx + 7), P(gy - 6 - lift - ph)], fill=PGD if bk else PG)
        ell(d, x + lx + 2, gy - 5 - lift - ph, 10, 6, PGL)
    ell(d, x, by, 48, 28, PGD)
    ell(d, x, by - 2, 45, 25, PG)
    # le pull vert à rayures
    ell(d, x + 8, by - 1, 36, 26, SWD)
    ell(d, x + 8, by - 2, 34, 24, SW)
    for yy in (-9, 5):
        d.line([P(x - 22), P(by + yy), P(x + 38), P(by + yy)], fill=(245, 250, 245), width=P(5))
    hx, hy = x + 44, by - 38
    ell(d, x + 30, by - 18, 15, 10, SWD)                      # le col roulé
    # oreille du fond
    base = math.pi / 2 + 0.35
    ear(d, hx - 16, hy - 18, base - flap * 1.9, EAR)
    circ(d, hx, hy, 30, PGD)
    circ(d, hx, hy - 1, 28, PG)
    ell(d, hx + 18, hy + 10, 18, 13, PGL)                     # museau
    ell(d, hx + 8, hy - 7, 13, 12, (150, 150, 176))           # la tache autour de l'œil
    eyes(d, hx + 8, hy - 6, 0, 6, mood, t, 3.3)
    ell(d, hx + 32, hy + 4, 7, 5, (60, 45, 55))               # truffe
    circ(d, hx + 30, hy + 2, 2, (200, 200, 220))
    circ(d, hx - 6, hy + 12, 6, (255, 165, 185))
    mouth(d, hx + 18, hy + 20, mood, talk, 7)
    if mood == "happy" and talk < 0.05:                       # petite langue
        ell(d, hx + 20, hy + 27, 5, 7, (255, 130, 150))
    # oreille de devant
    ear(d, hx - 8, hy - 20, base - 0.2 - flap * 2.1, EARF)
    return hx, hy - 44


def blanket_folded(d, x, y):
    d.rounded_rectangle([P(x - 30), P(y - 16), P(x + 30), P(y + 16)], radius=P(6), fill=(70, 110, 200))
    d.rounded_rectangle([P(x - 27), P(y - 13), P(x + 27), P(y + 13)], radius=P(5), fill=(110, 150, 235))
    star(d, x, y, 8, 0, (255, 255, 255))


BLUE, BLUED = (110, 150, 235), (70, 110, 200)


def blanket_held(d, a, b, sag, depth=26):
    top, bot = [], []
    for k in range(13):
        u = k / 12
        x = lerp(a[0], b[0], u)
        y = lerp(a[1], b[1], u) + sag * math.sin(math.pi * u)
        top.append((x, y))
        bot.append((x, y + depth))
    poly = [(P(x), P(y)) for x, y in top] + [(P(x), P(y)) for x, y in reversed(bot)]
    d.polygon(poly, fill=BLUE, outline=BLUED)
    d.line([(P(x), P(y)) for x, y in bot], fill=BLUED, width=P(5))
    for k in (2, 5, 8, 11):
        x, y = top[k]
        star(d, x - 6, y + depth * 0.5, 6, 0.3, (255, 255, 255))


def blanket_ground(d, cx, w=150):
    ell(d, cx, GY + 10, w, 20, BLUED)
    ell(d, cx, GY + 7, w - 4, 17, BLUE)
    for k in range(-2, 3):
        star(d, cx + k * 52, GY + 8, 6, 0.3, (255, 255, 255))


def blanket_snuggle(d, x0, x1, top, t):
    pts = [(P(x0), P(GY + 30)), (P(x0), P(top + 20))]
    for k in range(21):
        u = k / 20
        pts.append((P(lerp(x0, x1, u)), P(top + 6 * math.sin(u * 14 + t * 2))))
    pts += [(P(x1), P(top + 20)), (P(x1), P(GY + 30))]
    d.polygon(pts, fill=BLUED)
    d.polygon([(a, b + P(4)) for a, b in pts], fill=BLUE)
    for k in range(6):
        star(d, lerp(x0 + 40, x1 - 40, k / 5), top + 40 + 18 * (k % 2), 8, 0.3, (255, 255, 255))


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


def hops(t, pts, t0, dt, h):
    """Petits sauts successifs d'un point à l'autre (x, gy)."""
    k = int((t - t0) // dt)
    if t < t0:
        return pts[0]
    if k >= len(pts) - 1:
        return pts[-1]
    return arc_pos(t, t0 + k * dt, t0 + (k + 1) * dt, pts[k], pts[k + 1], h)


def step_gy(k):
    return GY - 48 * k - 26 - LOGR + 28 if k >= 0 else GY


PCLIMB = [(1150, GY), (1122, GY - 54), (1094, GY - 102), (1066, GY - 150), (1010, TOPGY)]
NCLIMB = [(1160, GY), (1122, GY - 54), (1094, GY - 102), (1080, GY - 150), (1068, TOPGY)]
LULU_HOLD = 520                             # Lulu tient la couverture (sa tête vers la droite)
NUNO_HOLD = 862                             # Nuno tient l'autre bout
BL_MID = 716


# ---- Pepper
def pepper_state(t):
    """x, gy, flip, mood, run, flap, lift"""
    mood, flip, run, flap, lift = "happy", False, 0.0, 0.0, 0.0
    if t < 42.4:
        return None
    if t < 45.4:
        x = lin(t, 42.4, 45.4, DOGX + 10, 1150)
        return x, GY - abs(math.sin(t * 9)) * 5, False, "happy", t, 0.0, 0.0
    if t < 47.4:
        x, gy = hops(t, PCLIMB, 45.4, 0.5, 34)
        return x, gy, False, "happy", 0.0, 0.0, 0.0
    x, gy = 1010, TOPGY
    if t < 66.4:
        if 49.8 < t < 51.2:
            mood = "oops"
        elif 51.2 <= t:
            mood = "sad" if 54.0 < t < 57.8 else "smile"
        if t < 49.8:
            lift = hop(t, 48.4, 0.4, 10)
        flip = 49.6 < t < 51.4
    elif t < 109.0:
        x = seg(t, 66.4, 67.2, 1010, 958) if t < 74.0 else seg(t, 74.0, 75.0, 958, 984)
        mood = "smile"
        if 72.0 < t < 74.0:
            mood = "oops"
        elif 77.6 < t < 79.6:
            mood = "sad"
        elif 88.8 < t < 95.0:
            mood = "happy"
        elif 95.0 < t < 97.0:
            mood = "oops"
        elif 97.0 < t < 99.0:
            mood = "happy"
        if 90.6 < t < 94.4:
            flap = 0.5 + 0.5 * math.sin((t - 90.6) * 14)
            lift = 3 + 3 * math.sin((t - 90.6) * 14)
            x += 4 * math.sin(t * 7)
        if 94.4 < t < 94.8:
            lift = 0
        flip = 101.0 < t
    elif t < 133.6:
        flip = True
        x = 984
        if t < 109.8:
            x = seg(t, 109.0, 109.6, 984, 962)
            mood = "oops"
        elif t < 110.6:
            x = 962 + 22 * ease((t - 109.8) / 0.8)
            lift = hop(t, 110.2, 0.6, 24)
            mood = "oops"
        elif t < 116.6:
            mood = "oops" if t < 112 else "smile"
        elif t < 119.2:
            mood = "sad"
        else:
            mood = "smile" if t < 126.0 else "happy"
    elif t < 137.6:
        flip = True
        land = (BL_MID, GY - 92)
        if t < 134.6:
            x, gy = 984, TOPGY
            mood = "happy"
            lift = 4 * abs(math.sin(t * 8))
        elif t < 135.4:
            x, gy = arc_pos(t, 134.6, 135.4, (984, TOPGY), land, 60)
            mood = "happy"
        elif t < 136.6:
            x, gy = arc_pos(t, 135.4, 136.6, land, land, 170)
            gy += 0
            mood = "happy"
        elif t < 137.0:
            x, gy = land
        else:
            x, gy = arc_pos(t, 137.0, 137.6, land, (690, GY), 50)
        return x, gy, flip, mood, 0.0, 0.0, lift
    elif t < 150.0:
        x, gy = 690, GY
        mood = "happy"
        flip = t < 141.6
        if 141.6 < t < 143.6:
            x = seg(t, 141.6, 142.6, 690, 760)
            gy = GY - hop(t, 142.8, 0.6, 60)
        elif 143.6 <= t:
            x = seg(t, 143.6, 144.4, 760, 690)
        lift = dance(t, 0.2, 8) if 138.0 < t < 141.4 else 0.0
    else:
        x = seg(t, 150.0, 150.8, 690, 668)
        gy = GY
        mood = "happy" if t < 153 else "closed"
        if t > 155 and talking("pepper", t) > 0.02:
            mood = "happy"
    return x, gy, flip, mood, run, flap, lift


# ---- Nuno
NH = 600


def nuno_state(t):
    """x, gy, mood, lean, run, snowcap"""
    x, gy, mood, lean, run, cap = NH, GY, "happy", 0.0, 0.0, False
    if t < 13.0:
        gy = GY - hop(t, 0.9, 0.6, 30) - hop(t, 2.6, 0.6, 30)
        if 3.4 < t < 9.4:
            mood = "smile"
    elif t < 21.0:
        mood = "tongue" if 13.4 < t < 17.2 or 18.6 < t < 19.0 else "happy"
        x = NH + 30 * math.sin((t - 13) * 0.9)
    elif t < 24.2:
        x = NH + 30 * math.sin(8 * 0.9)
        gy = GY - hop(t, 21.4, 0.6, 50) - hop(t, 22.6, 0.7, 70)
        mood = "tongue" if t < 23.2 else "oops"
    elif t < 42.0:
        x = NH + 30 * math.sin(8 * 0.9)
        mood = "oops" if t < 29.2 else "happy"
        if 30.0 < t < 42.0:
            x = seg(t, 30.0, 31.0, x, NH)
    elif t < 62.4:
        mood = "happy" if t < 49.8 else ("oops" if t < 51.2 else "smile")
        if 54.0 < t < 57.6:
            mood = "sad"
    elif t < 64.4:
        x, run = seg(t, 62.4, 64.4, NH, NCLIMB[0][0]), t
    elif t < 66.8:
        x, gy = hops(t, NCLIMB, 64.4, 0.6, 44)
        mood = "happy"
    elif t < 72.0:
        x, gy = NCLIMB[-1]
        mood = "happy"
    elif t < 73.0:
        x, gy = arc_pos(t, 72.0, 73.0, NCLIMB[-1], (1200, GY - 34), 120)
        mood = "happy"
    elif t < 80.6:
        x, gy = 1200, GY - 34
        cap = True
        mood = "dizzy" if t < 75.4 else ("oops" if t < 79.6 else "smile")
    elif t < 82.6:
        x, run = seg(t, 80.6, 82.6, 1200, 560), t
        gy = GY - (34 * (1 - clamp01((t - 80.6) / 0.4)))
        cap = t < 81.4
        if 81.0 < t < 81.6:
            lean = 14 * math.sin(t * 30)
    elif t < 121.0:
        x = 560
        mood = "smile"
        if 88.8 < t < 99.0:
            mood = "happy"
        elif 109.8 < t < 112.0:
            mood = "oops"
        elif 115.0 < t < 119.0:
            mood = "sad"
        elif 119.0 <= t:
            mood = "happy"
    elif t < 123.0:
        x, run = seg(t, 121.0, 123.0, 560, DOGX + 70), t
    elif t < 123.6:
        x, lean = DOGX + 70, -10 * math.sin(math.pi * (t - 123.0) / 0.6)
    elif t < 126.0:
        x, run = seg(t, 123.6, 126.0, DOGX + 70, NUNO_HOLD), t
    elif t < 140.6:
        x = NUNO_HOLD
        mood = "strain" if 135.2 < t < 135.8 else "happy"
    elif t < 150.0:
        x = NUNO_HOLD
        if 140.6 < t < 141.4:
            gy = GY - hop(t, 141.0, 0.6, 30)
        if 142.4 < t < 145.4:
            mood = "closed"
            lean = 6 * math.sin(t * 12)
        if t > 146:
            x = seg(t, 146.0, 150.0, NUNO_HOLD, 800)
    else:
        x = seg(t, 150.0, 150.8, 800, 800)
        mood = "happy" if t < 153 else "closed"
        if talking("nuno", t) > 0.02:
            mood = "happy"
    return x, gy, mood, lean, run, cap


# ---- Lulu
LH = 390


def lulu_state(t):
    """x, flip, mood, lift, walk"""
    x, flip, mood, lift, walk = LH, False, "happy", 0.0, 0.0
    if t < 30.0:
        lift = 4 * abs(math.sin(t * 4.2 + 1.5)) if t < 9.0 else 0.0
        if 13.2 < t < 17.0 or 19.6 < t < 24.6:
            mood = "tongue"
        if 9.4 < t < 11.2:
            mood = "smile"
        if 25.4 < t < 25.9:
            lift = -5 * math.sin(math.pi * (t - 25.4) / 0.5)
    elif t < 99.6:
        mood = "happy"
        if 49.8 < t < 51.2 or 72.6 < t < 74.0:
            mood = "oops"
        elif 54.0 < t < 57.6 or 77.6 < t < 79.6:
            mood = "sad"
        elif 51.2 <= t < 59.6 or 79.6 <= t < 82.0:
            mood = "smile"
    elif t < 116.0:
        if t < 101.4:
            x, walk = seg(t, 99.6, 101.4, LH, 690), t
        else:
            x = 690
            if t < 107.0:
                x += 10 * math.sin((t - 101.4) * 5)
                walk = t
        mood = "strain" if 101.6 < t < 107.0 else "happy"
        if 109.8 < t < 112.0:
            mood = "oops"
        elif 112.0 <= t:
            mood = "sad"
    elif t < 120.0:
        x, walk, flip = seg(t, 116.0, 118.6, 690, LULU_HOLD), (t if t < 118.6 else 0.0), t < 118.6
        mood = "sad" if t < 119.0 else "smile"
    elif t < 146.0:
        x = LULU_HOLD
        mood = "happy"
        if 135.2 < t < 135.8:
            mood = "strain"
        if 138.0 < t < 141.0:
            lift = hop(t, 139.0, 0.6, 26)
    else:
        x = seg(t, 146.0, 150.0, LULU_HOLD, 470)
        walk = t if t < 150.0 else 0.0
        mood = "happy" if t < 153 else "closed"
        if talking("lulu", t) > 0.02:
            mood = "happy"
    return x, flip, mood, lift, walk


# ---- Flutter
def HOVER(t):
    return 760 + 40 * math.sin(t * 1.2), 250 + 12 * math.sin(t * 2.6)


FLYP = (900, 300)


def flutter_state(t, ptop, ltop):
    """(x, y, wing_speed)"""
    if t < 34.0:
        return None
    if t < 35.4:
        g = (t - 34.0) / 1.4
        a, b = (1340, 140), HOVER(35.4)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16
    if t < 83.6:
        return HOVER(t) + (14,)
    if t < 84.6:
        return toward(t, 83.6, 84.6, HOVER(83.6), FLYP) + (16,)
    if t < 98.0:
        return FLYP[0] + 30 * math.sin(t * 2), FLYP[1] + 30 * math.sin(t * 4), 18
    if t < 99.0:
        return toward(t, 98.0, 99.0, (FLYP[0] + 30 * math.sin(196), FLYP[1]), HOVER(99.0)) + (14,)
    if t < 146.0:
        return HOVER(t) + (14,)
    seat = (836, GY - 232)
    if t < 150.6:
        return toward(t, 146.0, 148.0, HOVER(146.0), (1000, 330)) + (14,) if t < 149.0 else \
            (1000 + 10 * math.sin(t * 3), 330, 14)
    if t < 152.0:
        return toward(t, 150.6, 152.0, (1000, 330), seat) + (14,)
    return seat[0], seat[1], 4


# ---- les flocons spéciaux
BIGF0 = (700, 120)


def big_flake(t, ltop):
    """Le gros flocon que Nuno veut attraper (il atterrit sur Lulu)."""
    if t < 17.0 or t > 38.0:
        return None
    land = (ltop[0] + 14, ltop[1] + 8)
    if t < 25.4:
        g = (t - 17.0) / 8.4
        x = lerp(BIGF0[0], land[0], g) + 50 * math.sin(g * 9)
        y = lerp(BIGF0[1], land[1], g)
        return x, y, 18, t * 1.5
    k = 1 - clamp01((t - 36.0) / 2.0)
    return land[0], land[1], 15 * k + 0.1, 0.3


def pep_flake(t, ptop):
    """Le petit flocon que poursuit Pepper."""
    if t < 42.4 or t > 48.6:
        return None
    if t < 47.6:
        g = (t - 42.4) / 5.2
        x = lerp(320, 1060, g)
        y = lerp(500, ptop[1] + 60, g) - 40 * math.sin(g * 10)
        return x, y, 9
    return ptop[0] + 30, ptop[1] + 66, 9 * (1 - clamp01((t - 47.6) / 1.0)) + 0.1


def step_height(t):
    if t < 101.6:
        return 0.0
    if t < 107.0:
        return 84 * ease((t - 101.6) / 5.4)
    if t < 109.8:
        return 84.0
    if t < 110.6:
        return lerp(84, 14, ease((t - 109.8) / 0.8))
    return 14.0


def snow_step(d, h):
    if h < 1:
        return
    k = h / 84
    for dx, dy, r in [(-40, 0, 40), (0, -1, 56), (40, 0, 40)]:
        rr = r * k
        circ(d, STEPX + dx * k, GY - rr * 1.1 + dy, rr + 5, SNOWD)
    for dx, dy, r in [(-40, 0, 40), (0, -1, 56), (40, 0, 40)]:
        rr = r * k
        circ(d, STEPX + dx * k, GY - rr * 1.1 + dy, rr, SNOW)
        circ(d, STEPX + dx * k - rr * 0.3, GY - rr * 1.5 + dy, rr * 0.3, (255, 255, 255))


def sparkles(d, t, n=18):
    """Le givre qui scintille sur la neige."""
    for i in range(n):
        r = random.Random(500 + i)
        x, y = r.uniform(20, 1260), r.uniform(612, 712)
        ph = (t * r.uniform(0.3, 0.6) + r.random()) % 1
        if ph < 0.25:
            star(d, x, y, 7 * math.sin(math.pi * ph / 0.25), 0.3, (255, 255, 255))


def dizzy_stars(d, x, y, t):
    for k in range(3):
        a = t * 5 + k * 2.1
        star(d, x + 46 * math.cos(a), y + 12 * math.sin(a), 9, t * 4, (255, 220, 60))


def snow_puff(d, cx, cy, g, n=12, rr=110):
    for i in range(n):
        a = math.pi + i * math.pi / (n - 1)
        circ(d, cx + (40 + rr * g) * math.cos(a), cy + (30 + rr * 0.8 * g) * math.sin(a), 10 * (1 - g) + 1, SNOW)


def hearts(d, x, y, g):
    for i in range(3):
        u = clamp01(g * 1.3 - i * 0.15)
        if 0 < u < 1:
            hx, hy = x + (i - 1) * 30, y - 60 * u
            r = 7
            circ(d, hx - r * 0.6, hy, r, (255, 110, 140))
            circ(d, hx + r * 0.6, hy, r, (255, 110, 140))
            d.polygon([(P(hx - r * 1.5), P(hy + 2)), (P(hx + r * 1.5), P(hy + 2)), (P(hx), P(hy + r * 2))],
                      fill=(255, 110, 140))


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    sun(d, t)
    if dusk(t) < 1.4:
        for bx, y, kk, sp in [(380, 150, 0.7, 7), (900, 95, 0.6, 10)]:
            cloud(d, (bx + t * sp) % 1600 - 160, y, kk, lerpc((250, 252, 255), (255, 215, 220), min(1, dusk(t))))
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    lantern(d, t)
    sparkles(d, t, 18)
    tops = {}

    snow_step(d, step_height(t))

    nx, ngy, nmood, nlean, nrun, ncap = nuno_state(t)
    lx, lflip, lmood, llift, lwalk = lulu_state(t)
    ps = pepper_state(t)

    # la couverture posée par terre
    if 140.6 <= t < 150.6:
        blanket_ground(d, BL_MID)

    def draw_lulu():
        if lflip:
            tops["lulu"] = flipped(img, lx, lambda dl: lamb(dl, lx, GY, t, lmood, talking("lulu", t), False, llift,
                                                            lwalk, 0.0))
        else:
            tops["lulu"] = lamb(d, lx, GY, t, lmood, talking("lulu", t), False, llift, lwalk, 0.0)

    def draw_pepper():
        if ps is None:
            return
        px, pgy, pflip, pmood, prun, pflap, plift = ps
        if pflip:
            tops["pepper"] = flipped(img, px, lambda dl: pup(dl, px, pgy, t, pmood, talking("pepper", t), prun, plift,
                                                             pflap))
        else:
            tops["pepper"] = pup(d, px, pgy, t, pmood, talking("pepper", t), prun, plift, pflap)

    # Pepper derrière quand il est sur le tas de bois, devant sinon
    pepper_front = ps is not None and ((ps[1] >= GY - 4 and not (45.4 <= t < 47.4)) or 134.6 <= t < 138.0)
    if not pepper_front:
        draw_pepper()
        d = ImageDraw.Draw(img)
    draw_lulu()
    d = ImageDraw.Draw(img)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    nhx, nhy = nx + nlean, ngy - 158
    if nmood == "tongue":
        ell(d, nhx, nhy + 32, 6, 8, (255, 130, 150))
    lt = tops["lulu"]
    lhx, lhy = (lt[0], lt[1] + 46)
    if lmood == "tongue":
        ell(d, lhx, lhy + 26, 4, 6, (255, 130, 150))
    if ncap:                                                  # Nuno dans le tas de neige
        for dx, dy, r in [(-60, 6, 30), (-20, 12, 34), (24, 10, 34), (64, 6, 30)]:
            circ(d, nx + dx, GY - 4 + dy, r + 3, SNOWD)
            circ(d, nx + dx, GY - 4 + dy, r, SNOW)
        ell(d, nhx, nhy - 44, 42, 18, SNOWD)
        ell(d, nhx, nhy - 46, 39, 16, SNOW)
        circ(d, nhx - 14, nhy - 58, 12, SNOW)
        circ(d, nhx + 12, nhy - 60, 10, SNOW)
        tops["nuno"] = (tops["nuno"][0], tops["nuno"][1] - 16)
    if pepper_front:
        draw_pepper()
        d = ImageDraw.Draw(img)

    # la couverture : pliée dans la bouche de Nuno, puis tendue entre Nuno et Lulu
    a = (lhx + 2, lhy + 22)
    b = (nhx, nhy + 26)
    if 123.0 <= t < 126.0:
        blanket_folded(d, nhx, nhy + 34)
    elif 126.0 <= t < 140.6:
        g = ease((t - 126.0) / 1.2)
        if g < 1:
            a2 = (lerp(b[0] - 40, a[0], g), lerp(b[1], a[1], g))
            blanket_held(d, a2, b, 10 * g)
        else:
            sag = 14
            if 135.0 <= t < 136.0:
                sag += 50 * math.sin(math.pi * (t - 135.0) / 1.0)
            if 136.4 <= t < 137.2:
                sag += 24 * math.sin(math.pi * (t - 136.4) / 0.8)
            if t >= 139.6:
                sag -= 0
            blanket_held(d, a, b, sag)
            # Pepper sur la couverture : redessiné par-dessus pendant l'atterrissage
            if ps is not None and 135.2 <= t < 137.2:
                draw_pepper()
                d = ImageDraw.Draw(img)

    # les flocons spéciaux
    bf = big_flake(t, tops["lulu"])
    if bf:
        snowflake(d, bf[0], bf[1], bf[2] + 3, bf[3], (150, 190, 240))
        snowflake(d, bf[0], bf[1], bf[2], bf[3])
    if ps is not None:
        pf = pep_flake(t, tops.get("pepper", (1010, TOPGY - 114)))
        if pf:
            snowflake(d, pf[0], pf[1], pf[2] + 3, t * 2, (150, 190, 240))
            snowflake(d, pf[0], pf[1], pf[2], t * 2)

    fp = flutter_state(t, tops.get("pepper", (0, 0)), tops["lulu"])
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])

    # câlin final dans la couverture
    if t >= 150.6:
        g = ease((t - 150.6) / 0.8)
        top = lerp(GY + 20, GY - 44, g)
        blanket_snuggle(d, 380, 900, top, t)
        if fp and t > 152:
            tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                        talking("flutter", t), fp[2])

    snowfall(d, t, 36 if t < 150 else 18)

    # ---------------- effets
    if 9.0 < t < 10.2:
        splash_stars(d, 640, 300, (t - 9.0) / 1.2, 6, 40, (210, 230, 255))
    if 23.2 < t < 24.2:
        splash_stars(d, nhx, nhy - 70, (t - 23.2) / 1.0, 6, 30, (210, 230, 255))
    if 25.4 < t < 26.4:
        splash_stars(d, lt[0] + 14, lt[1], (t - 25.4) / 1.0, 6, 26)
    if 34.4 < t < 35.6 and fp:
        splash_stars(d, fp[0], fp[1], (t - 34.4) / 1.2, 6, 26)
    if 47.6 < t < 48.6 and "pepper" in tops:
        splash_stars(d, tops["pepper"][0] + 30, tops["pepper"][1] + 60, (t - 47.6) / 1.0, 6, 26)
    if 73.0 < t < 74.4:
        snow_puff(d, 1200, GY - 60, (t - 73.0) / 1.4, 14, 130)
    if 73.4 < t < 75.4:
        dizzy_stars(d, nhx, nhy - 70, t)
    if 81.0 < t < 82.0:
        snow_puff(d, nhx, nhy - 50, (t - 81.0) / 1.0, 10, 70)
    if 90.6 < t < 94.4 and "pepper" in tops:                 # petits traits de vent des oreilles
        px, py = tops["pepper"]
        for k in range(3):
            u = (t * 2 + k / 3) % 1
            d.line([P(px - 70 - 40 * u), P(py + 20 + k * 18), P(px - 50 - 40 * u), P(py + 20 + k * 18)],
                   fill=(255, 255, 255), width=P(4))
    if 101.8 < t < 107.0:                                     # la neige que pousse Lulu
        for k in range(3):
            u = (t * 1.5 + k / 3) % 1
            circ(d, lerp(STEPX - 40, STEPX, u), GY - 20 - 30 * math.sin(math.pi * u), 6, SNOW)
    if 109.8 < t < 111.0:
        snow_puff(d, STEPX, GY - 30, (t - 109.8) / 1.2, 12, 90)
    if 119.4 < t < 120.8:
        splash_stars(d, nhx, nhy - 80, (t - 119.4) / 1.4, 8, 40)
    if 123.0 < t < 124.0:
        splash_stars(d, nhx, nhy + 30, (t - 123.0) / 1.0, 6, 30)
    if 127.0 < t < 128.2:
        splash_stars(d, BL_MID, GY - 110, (t - 127.0) / 1.2, 8, 60)
    if 135.2 < t < 136.4:
        splash_stars(d, BL_MID, GY - 90, (t - 135.2) / 1.2, 10, 70)
    if 137.6 < t < 139.0:
        splash_stars(d, 690, GY - 160, (t - 137.6) / 1.4, 12, 90)
    if 142.8 < t < 144.4:
        hearts(d, 820, GY - 260, (t - 142.8) / 1.6)
    if 150.6 < t < 152.0:
        splash_stars(d, 640, GY - 200, (t - 150.6) / 1.4, 12, 120, (255, 240, 170))
    if 152.0 < t:
        hearts(d, 640, GY - 250, ((t - 152.0) % 2.4) / 1.6)

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "pepper", "flutter"):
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
