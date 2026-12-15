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



# ---------------------------------------------------------------- monde : la colline du soir, au printemps
HX0, HX1, HTOP = 440, 860, 470              # la pente : pieds au sol de GY (x <= HX0) à HTOP (x >= HX1)


def ground(x):
    return GY - (GY - HTOP) * ease((x - HX0) / (HX1 - HX0))


def edge(x):
    """Bord supérieur (herbe) de la colline."""
    return 590 - 140 * ease((x - 380) / (HX1 - 380))


def darkness(t):
    if t < 55:
        return 0.0
    if t < 96:
        return 0.5 * (t - 55) / 41
    if t < 128:
        return 0.5 + 0.5 * (t - 96) / 32
    return 1.0


SKY = [(0.0, (110, 170, 240), (255, 220, 160)), (0.5, (140, 110, 200), (255, 150, 110)),
       (1.0, (25, 30, 80), (60, 55, 125))]


def sky_pair(k):
    for (k0, a0, b0), (k1, a1, b1) in zip(SKY, SKY[1:]):
        if k <= k1:
            u = (k - k0) / (k1 - k0)
            return lerpc(a0, a1, u), lerpc(b0, b1, u)
    return SKY[-1][1], SKY[-1][2]


def sky_at(k, y):
    top, bot = sky_pair(k)
    u = int(clamp01(y / 600) * 7) / 6
    return lerpc(top, bot, min(1, u))


def pine(d, x, y, h, col=(55, 130, 85)):
    d.rectangle([P(x - 6), P(y - 14), P(x + 6), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (90, 170, 110), k * 0.25))


def flower(d, x, y, r, col):
    for k in range(5):
        a = k * 2 * math.pi / 5
        circ(d, x + r * math.cos(a), y + r * math.sin(a), r * 0.75, col)
    circ(d, x, y, r * 0.6, (255, 215, 60))


def round_tree(d, x, y, h, col):
    d.rectangle([P(x - 6), P(y - h * 0.45), P(x + 6), P(y)], fill=(120, 85, 55))
    dark = lerpc(col, (30, 70, 30), 0.25)
    for dx, dy, r in [(-0.22, -0.62, 0.26), (0.22, -0.62, 0.26), (0, -0.8, 0.3)]:
        circ(d, x + dx * h, y + dy * h, r * h, dark)
    for dx, dy, r in [(-0.2, -0.64, 0.22), (0.2, -0.64, 0.22), (0, -0.82, 0.26)]:
        circ(d, x + dx * h, y + dy * h, r * h, col)


LEVELS = 40


@lru_cache(None)
def make_sky(level):
    k = level / LEVELS
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    top, bot = sky_pair(k)
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))
    d.rectangle([0, h, int(W * S), int(H * S)], fill=bot)
    return img


@lru_cache(None)
def land_day():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, (col, base) in enumerate([((160, 150, 210), 575), ((185, 175, 225), 592)]):
        peaks = [(80, 420), (380, 385), (720, 330), (1010, 300), (1260, 340)] if row == 0 else \
                [(230, 452), (560, 425), (870, 420), (1150, 410)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.28
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
            for j in range(-2, 3):
                circ(d, px + j * wv * kk * 0.4, py + (base - py) * kk, wv * kk * 0.22, (250, 250, 255))
    for x, hh, c in [(30, 130, None), (165, 100, (110, 185, 85)), (330, 95, None), (430, 80, (95, 175, 80))]:
        if c:
            round_tree(d, x, 600, hh, c)
        else:
            pine(d, x, 600, hh)
    G1, G2, G3 = (120, 190, 80), (135, 200, 90), (150, 212, 102)
    d.rectangle([0, P(590), int(W * S), int(H * S)], fill=G1)
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)], fill=lerpc(G2, G3, i / 3))
    # la colline
    pts = [(P(x), P(edge(x))) for x in range(380, 1290, 10)]
    d.polygon(pts + [(P(1280), P(720)), (P(380), P(720))], fill=(105, 175, 75))
    pts2 = [(P(x), P(edge(x) + 8)) for x in range(380, 1290, 10)]
    d.polygon(pts2 + [(P(1280), P(720)), (P(380), P(720))], fill=(130, 198, 88))
    for i, yy in enumerate((60, 120, 180)):
        pts3 = [(P(x), P(edge(x) + yy)) for x in range(380, 1290, 10)]
        d.polygon(pts3 + [(P(1280), P(720)), (P(380), P(720))], fill=lerpc((140, 205, 95), (155, 215, 108), i / 2))
    # le petit chemin qui monte
    path_pts = [(P(x), P(ground(x) + 6)) for x in range(0, 1290, 10)]
    d.line(path_pts, fill=(205, 178, 125), width=P(30))
    d.line(path_pts, fill=(228, 205, 150), width=P(18))
    rng = random.Random(11)
    for _ in range(90):
        x = rng.uniform(0, 1280)
        y = rng.uniform(edge(x) + 14 if x > 380 else 600, 718)
        if abs(y - ground(x) - 6) < 24:
            continue
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(85, 150, 60), width=P(3))
        d.line([P(x), P(y), P(x + 4), P(y - 8)], fill=(85, 150, 60), width=P(3))
    for i in range(40):
        x = rng.uniform(0, 1280)
        y = rng.uniform(edge(x) + 16 if x > 380 else 606, 716)
        if abs(y - ground(x) - 6) < 26:
            continue
        flower(d, x, y, 5, [(255, 255, 255), (255, 150, 190), (190, 140, 240), (255, 220, 90)][i % 4])
    # en haut : petit buisson aux fleurs blanches et touffes de lavande
    for dx, dy, r in [(-50, -20, 36), (0, -40, 46), (50, -20, 36)]:
        circ(d, 1268 + dx, 470 + dy, r + 4, (60, 135, 60))
        circ(d, 1268 + dx, 470 + dy, r, (85, 165, 75))
    for i in range(8):
        flower(d, 1225 + (i * 37) % 90, 420 + (i * 23) % 60, 6, (255, 255, 255))
    for lx in (880, 940, 1215):
        for j in range(4):
            d.line([P(lx + j * 6 - 9), P(edge(lx) + 30), P(lx + j * 8 - 14), P(edge(lx) + 4)],
                   fill=(80, 140, 70), width=P(3))
            circ(d, lx + j * 8 - 14, edge(lx) + 4, 4, (160, 120, 220))
    return img


@lru_cache(None)
def make_land(level):
    k = level / LEVELS
    base = land_day()
    n = clamp01((k - 0.2) / 0.8) * 0.62
    warm = math.sin(math.pi * clamp01(k / 0.75)) * 0.18
    rgb = base.convert("RGB")
    if warm > 0.01:
        rgb = Image.blend(rgb, Image.new("RGB", rgb.size, (255, 150, 110)), warm)
    if n > 0.005:
        rgb = Image.blend(rgb, Image.new("RGB", rgb.size, (30, 32, 85)), n)
    rgb.putalpha(base.getchannel("A"))
    return rgb


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def sun_pos(t):
    return path(t, [(0, 150), (97, 250)]), path(t, [(0, 170), (80, 330), (88, 385), (97, 640)])


def evening_sun(d, t):
    if t > 97:
        return
    cx, cy = sun_pos(t)
    g = clamp01(t / 95)
    c1 = lerpc((255, 205, 60), (255, 140, 70), g)
    c2 = lerpc((255, 228, 100), (255, 175, 90), g)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.3
        d.line([P(cx + 68 * math.cos(a)), P(cy + 68 * math.sin(a)),
                P(cx + 90 * math.cos(a)), P(cy + 90 * math.sin(a))], fill=c1, width=P(8))
    circ(d, cx, cy, 58, c1)
    circ(d, cx, cy, 50, c2)
    sleepy = t > 84.0
    yawn = clamp01(math.sin(math.pi * (t - 88.2) / 2.2)) if 88.2 < t < 90.4 else 0.0
    for sx in (-1, 1):
        if sleepy:
            d.arc([P(cx + sx * 17 - 7), P(cy - 14), P(cx + sx * 17 + 7), P(cy - 2)], 200, 340,
                  fill=(90, 60, 40), width=P(4))
        else:
            circ(d, cx + sx * 17, cy - 8, 5, (90, 60, 40))
    if yawn > 0.05:
        ell(d, cx, cy + 14, 10 + 4 * yawn, 4 + 14 * yawn, (140, 50, 60))
    else:
        d.arc([P(cx - 18), P(cy - 2), P(cx + 18), P(cy + 22)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 30, cy + 10, 7, (255, 140, 120))
    circ(d, cx + 30, cy + 10, 7, (255, 140, 120))


# ---------------------------------------------------------------- étoiles
SHELL_PTS = [(240, 172), (270, 128), (330, 128), (360, 172), (330, 216), (270, 216)]
HEAD_STAR = (418, 172)
LEG_PTS = [(256, 100), (344, 100), (256, 244), (344, 244)]
TAIL_PT = (206, 180)
TURTLE = SHELL_PTS + LEG_PTS + [TAIL_PT, (300, 172)]
EDGES = [(SHELL_PTS[i], SHELL_PTS[(i + 1) % 6]) for i in range(6)] + \
        [(SHELL_PTS[3], HEAD_STAR), (LEG_PTS[0], SHELL_PTS[1]), (LEG_PTS[1], SHELL_PTS[2]),
         (LEG_PTS[2], SHELL_PTS[5]), (LEG_PTS[3], SHELL_PTS[4]), (TAIL_PT, SHELL_PTS[0])]
FIRST_T = 130.8
LINES_T = (139.0, 140.8)
MOON = (965, 95)


def field_stars():
    rng = random.Random(42)
    out = []
    while len(out) < 34:
        x, y = rng.uniform(20, 1260), rng.uniform(20, 330)
        if 180 < x < 450 and 80 < y < 270:
            continue
        if abs(x - MOON[0]) < 70 and abs(y - MOON[1]) < 70:
            continue
        out.append((x, y, rng.uniform(3, 5.5), rng.uniform(0, 6)))
    return out


FIELD = field_stars()


def twinkle(d, x, y, r, t, ph, col=(255, 245, 190)):
    rr = r * (0.8 + 0.25 * math.sin(t * 3 + ph))
    star(d, x, y, rr, 0.0, col)
    circ(d, x, y, rr * 0.35, (255, 255, 255))


def sky_stuff(d, t):
    if t > 122:                                               # la lune en croissant
        g = ease((t - 122) / 3)
        k = darkness(t)
        circ(d, MOON[0], MOON[1], 38 * g, (255, 245, 200))
        circ(d, MOON[0] + 16, MOON[1] - 8, 34 * g, sky_at(k, MOON[1]))
    for i, (x, y, r, ph) in enumerate(FIELD):
        ts = 135.2 + i * 0.12
        if t > ts:
            twinkle(d, x, y, r * ease((t - ts) / 0.4), t, ph)
    if t > LINES_T[0]:                                        # les lignes de la tortue d'étoiles
        g = clamp01((t - LINES_T[0]) / (LINES_T[1] - LINES_T[0]))
        for i, (a, b) in enumerate(EDGES):
            u = clamp01(g * len(EDGES) - i)
            if u > 0:
                d.line([P(a[0]), P(a[1]), P(lerp(a[0], b[0], u)), P(lerp(a[1], b[1], u))],
                       fill=(255, 225, 120), width=P(4))
    for i, (x, y) in enumerate(TURTLE):
        ts = 135.0 + i * 0.3
        if t > ts:
            twinkle(d, x, y, 9 * ease((t - ts) / 0.4), t, i, (255, 235, 140))
    if t > FIRST_T:                                           # la première étoile (la tête)
        g = ease((t - FIRST_T) / 0.8)
        twinkle(d, HEAD_STAR[0], HEAD_STAR[1], 15 * g, t, 0.5, (255, 240, 120))


# ---------------------------------------------------------------- l'invitée : Tula la petite tortue
TS, TSD, TSL = (95, 165, 85), (60, 118, 62), (150, 205, 105)
TSKIN, TSKIND = (170, 218, 130), (125, 178, 98)
SCARF, SCARFL = (185, 140, 230), (235, 215, 255)
STAR_Y = (255, 215, 60)


def tortoise(d, x, gy, t, mood="smile", talk=0.0, walk=0.0, hide=False, lift=0.0, spin=0.0, peek=False,
             scarf_end=None):
    """Tula (de profil, tournée vers la droite) : carapace verte à motifs, étoile jaune peinte dessus,
    écharpe lilas à rayures blanches. Renvoie le haut de la tête (ancre de bulle)."""
    gy = gy - lift
    if not hide:
        for i, (lx, bk) in enumerate(((-34, 1), (-12, 0), (16, 1), (36, 0))):
            sw = math.sin(walk * 9 + i * 1.6) * 6 if walk else 0
            d.rounded_rectangle([P(x + lx - 9 + sw), P(gy - 28), P(x + lx + 9 + sw), P(gy)], radius=P(6),
                                fill=TSKIND if bk else TSKIN)
        d.polygon([(P(x - 50), P(gy - 24)), (P(x - 72), P(gy - 16)), (P(x - 50), P(gy - 12))], fill=TSKIN)
    # carapace
    sp = math.sin(spin) * 14 if spin else 0
    d.chord([P(x - 56), P(gy - 96), P(x + 56), P(gy - 4)], 180, 360, fill=TSD)
    d.chord([P(x - 52), P(gy - 92), P(x + 52), P(gy - 8)], 180, 360, fill=TS)
    for dx, dy in [(-30, -58), (30, -58), (-40, -38), (-12, -38), (14, -38), (40, -38)]:
        px = x + dx + sp
        if abs(px - x) < 46:
            circ(d, px, gy + dy, 9, TSL)
    star(d, x + sp * 0.6, gy - 66, 15, 0.0, STAR_Y)
    d.rounded_rectangle([P(x - 60), P(gy - 34), P(x + 60), P(gy - 20)], radius=P(7), fill=TSD)
    for k in range(6):
        circ(d, x - 48 + k * 19 + (sp * 0.5) % 19, gy - 27, 3, TSL)
    if hide:
        if peek:
            for sx in (0, 12):
                circ(d, x + 44 + sx, gy - 24, 4, (255, 255, 255))
                circ(d, x + 45 + sx, gy - 24, 2, INK)
        return x, gy - 96
    # cou, tête
    hx, hy = x + 68, gy - 54 + 2 * math.sin(t * 2)
    d.line([P(x + 40), P(gy - 26), P(hx - 8), P(hy + 8)], fill=TSKIN, width=P(22))
    circ(d, hx, hy, 23, TSKIND)
    circ(d, hx, hy - 1, 21, TSKIN)
    eyes(d, hx + 4, hy - 5, 9, 5, mood, t, 2.1)
    mouth(d, hx + 5, hy + 9, mood, talk, 6)
    circ(d, hx - 12, hy + 7, 4, (255, 160, 170))
    circ(d, hx + 18, hy + 6, 3, (255, 160, 170))
    # écharpe lilas
    ell(d, x + 50, gy - 32, 13, 15, SCARF)
    d.line([P(x + 40), P(gy - 40), P(x + 60), P(gy - 24)], fill=SCARFL, width=P(3))
    tail0 = (x + 42, gy - 30)
    tail1 = scarf_end or (x + 24 + 4 * math.sin(t * 3), gy - 12)
    d.line([P(tail0[0]), P(tail0[1]), P(tail1[0]), P(tail1[1])], fill=SCARF, width=P(10))
    circ(d, tail1[0], tail1[1], 5, SCARFL)
    return hx, hy - 30


def goat_shadow(d, x, h):
    sx = x + 50 + h * 0.8
    col = (92, 158, 64)
    ell(d, sx + 90, GY + 4, 115, 11, col)
    ell(d, sx + 225, GY, 42, 12, col)
    for k in (0, 1):
        d.line([P(sx + 250), P(GY - 4 - 6 * k), P(sx + 290), P(GY - 12 - 10 * k)], fill=col, width=P(6))


def lamb_shadow(d, x, h):
    col = (92, 158, 64)
    ell(d, x + 120, GY + 4, 100, 11, col)
    ell(d, x + 240, GY, 34, 11, col)


def music_note(d, x, y, col):
    ell(d, x, y, 8, 6, col)
    d.line([P(x + 7), P(y), P(x + 7), P(y - 26)], fill=col, width=P(4))
    d.line([P(x + 7), P(y - 26), P(x + 18), P(y - 18)], fill=col, width=P(4))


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


NT, TT, LT = 470, 330, 110
NTOP, TTOP, LTOP = 1150, 1010, 870
CLIMB = (110.0, 126.0)
PUSH = (47.8, 52.6)
SLIDE = (52.6, 54.3)


def climb(t, a, b):
    g = clamp01((t - CLIMB[0]) / (CLIMB[1] - CLIMB[0]))
    steps = 16 * g                                            # pas à pas : petites pauses
    g2 = (int(steps) + ease(steps - int(steps))) / 16
    return lerp(a, b, g2), steps


def nuno_state(t):
    """x, h (hauteur de saut), mood, lean, run, yawn"""
    x, h, mood, lean, run, yawn = NT, 0.0, "smile", 0.0, 0.0, 0.0
    if t < 9.0:
        x, mood = 260, "happy"
        h = hop(t, 0.9, 0.6, 40) + hop(t, 2.4, 0.6, 40)
    elif t < 12.6:
        x, mood = 260, ("smile" if t < 10.6 else "happy")
        lean = 10 * clamp01((t - 9.6) / 0.6)
    elif t < 13.6:
        x, h, mood = lerp(260, 360, t - 12.6), 90 * math.sin(math.pi * (t - 12.6)), "happy"
    elif t < 14.6:
        x, mood = 360, "oops"
    elif t < 15.6:
        x, h, mood = lerp(360, 460, t - 14.6), 90 * math.sin(math.pi * (t - 14.6)), "happy"
    elif t < 18.4:
        x = 460 + 24 * math.sin((t - 15.6) * 9)
        run, mood, lean = t * 1.5, "happy", 14 * math.sin((t - 15.6) * 9)
        h = hop(t, 16.6, 0.4, 20) + hop(t, 17.5, 0.4, 20)
    elif t < 22.0:
        x, mood = 460, "dizzy"
    elif t < 22.8:
        x, mood = seg(t, 22.0, 22.8, 460, NT), "happy"
    elif t < 47.2:
        mood = "happy" if t < 31.0 else "smile"
        if 38.8 < t < 44.8:
            mood = "sad"
        elif t >= 44.8:
            mood = "happy"
    elif t < PUSH[0]:
        x, h = arc_pos(t, 47.2, PUSH[0], (NT, 0), (250, 0), 130)
        h, mood = -h, "happy"
    elif t < PUSH[1]:
        x, mood, lean, run = lin(t, PUSH[0], PUSH[1], 250, 580), "strain", 12, t * 0.9
    elif t < 54.6:
        x, mood, lean = seg(t, PUSH[1], 54.6, 580, NT), "oops", -8
    elif t < 58.6:
        x, mood = NT, "dizzy"
    elif t < 79.4:
        mood = "smile"
        if 61.6 < t < 63.2:
            mood = "oops"
        elif 70.8 < t < 73.0 or 77.2 < t < 79.0:
            mood = "happy"
    elif t < 98.2:
        mood = "smile"
        if 82.0 < t < 88.0:
            mood, lean = "closed", 8 * math.sin(t * 2.5)
        if 90.2 < t < 91.8:
            mood, yawn = "closed", math.sin(math.pi * (t - 90.2) / 1.6)
        if 93.4 < t < 98.2:
            mood = "sad"
        elif t >= 98.2:
            mood = "happy"
    elif t < CLIMB[0]:
        mood = "happy"
        h = hop(t, 98.5, 0.5, 30) + hop(t, 107.6, 0.5, 24)
    elif t < CLIMB[1]:
        x, steps = climb(t, NT, NTOP)
        mood, run = "happy", (t * 0.5)
        h = 8 * abs(math.sin(math.pi * steps))
        if 112.0 < t < 117.0:
            mood = "closed"
    elif t < 149.4:
        x, mood = NTOP, "happy"
        h = hop(t, 126.3, 0.5, 34) + hop(t, 127.1, 0.5, 34) + hop(t, 133.2, 0.5, 26)
    else:
        x, mood = NTOP, "happy"
        h = dance(t, 0.0, 26)
    return x, h, mood, lean, run, yawn


def lulu_state(t):
    """x, h, mood, lift, lean, walk, yawn"""
    x, h, mood, lift, lean, walk, yawn = LT, 0.0, "smile", 0.0, 0.0, 0.0, 0.0
    if t < 9.0:
        mood, lift = "happy", bounce(t + 0.5, 3, 8)
    elif t < CLIMB[0]:
        mood = "smile"
        if 19.2 < t < 22.0 or 24.0 < t < 30.0:
            mood = "happy"
        elif 38.8 < t < 44.8:
            mood = "sad"
        elif 52.6 < t < 54.6:
            mood = "oops"
        elif 54.6 <= t < 62.0 or 70.8 < t < 79.0:
            mood = "happy"
        elif 81.6 < t < 88.2:
            mood, lift = "closed", 4 * abs(math.sin(t * 3))
            lean = 4 * math.sin(t * 2)
        elif 91.0 < t < 92.6:
            mood, yawn = "closed", math.sin(math.pi * (t - 91.0) / 1.6)
        elif 93.0 < t < 98.2:
            mood = "sad"
        elif t >= 98.2:
            mood = "happy"
            if 107.2 < t < 108.2:
                lift = hop(t, 107.7, 0.5, 16)
    elif t < CLIMB[1]:
        x, steps = climb(t, LT, LTOP)
        mood, walk = "happy", t * 0.5
        lift = 5 * abs(math.sin(math.pi * steps))
    elif t < 149.4:
        x, mood = LTOP, "happy"
        lift = hop(t, 126.5, 0.5, 18) + hop(t, 139.6, 0.5, 14)
    else:
        x, mood, lift = LTOP, "happy", dance(t, 0.4, 20)
    return x, h, mood, lift, lean, walk, yawn


def tula_state(t):
    """None, ou (x, mood, walk, hide, lift, spin, peek, yawn)"""
    if t < 26.0:
        return None
    x, mood, walk, hide, lift, spin, peek, yawn = TT, "smile", 0.0, False, 0.0, 0.0, False, 0.0
    if t < 34.0:
        x, walk = lin(t, 26.0, 34.0, -90, TT), t
    elif t < PUSH[0]:
        if 38.8 < t < 44.8:
            mood = "sad"
        elif t >= 44.8:
            mood = "happy"
    elif t < PUSH[1]:
        x, mood, walk = TT + nuno_state(t)[0] - 250, "happy", t * 0.6
    elif t < SLIDE[1]:
        x, hide, spin = seg(t, SLIDE[0], SLIDE[1], 660, TT), True, (t - SLIDE[0]) * 10
    elif t < 56.4:
        x, hide = TT + 6 * math.sin(t * 14) * (56.4 - t) / 2.1, True
        spin = (t - SLIDE[0]) * 10 * (56.4 - t) / 2.1 + 17
    elif t < 58.8:
        hide, peek = True, t > 57.2
    elif t < CLIMB[0]:
        mood = "happy"
        if 63.0 < t < 66.2:
            mood = "smile"
        elif 66.2 < t < 70.8:
            mood, lift = "happy", 3 * abs(math.sin(t * 11))
        elif 81.6 < t < 88.2:
            mood = "closed"
        elif 88.2 <= t < 91.8:
            mood = "smile"
        elif 91.8 <= t < 93.4:
            mood, yawn = "closed", math.sin(math.pi * (t - 91.8) / 1.6)
        elif 93.4 <= t < 98.2:
            mood = "sad"
    elif t < CLIMB[1]:
        x, steps = climb(t, TT, TTOP)
        mood, walk = "happy", t * 0.5
    elif t < 149.4:
        x, mood = TTOP, "happy"
        lift = hop(t, 126.6, 0.5, 14) + hop(t, 133.0, 0.5, 22) + hop(t, 133.7, 0.5, 22)
    else:
        x, mood, lift = TTOP, "happy", dance(t, 0.9, 14)
    return x, mood, walk, hide, lift, spin, peek, yawn


HOVER = lambda t: (610 + 30 * math.sin(t * 1.2), 300 + 14 * math.sin(t * 2.6))
HOVER_TOP = lambda t: (720 + 25 * math.sin(t * 1.2), 250 + 12 * math.sin(t * 2.6))
FLY = 22


def flutter_state(t):
    """(x, y, wing_speed, asleep)"""
    if t < 22.4:
        return None
    if t < 24.4:
        g = (t - 22.4) / 2.0
        a, b = (-60, 180), HOVER(24.4)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16, False
    if t < 26.0:
        return HOVER(t) + (14, False)
    if t < 27.2:
        return toward(t, 26.0, 27.2, HOVER(26.0), (230, 360)) + (18, False)
    if t < 30.2:
        return (230 + 20 * math.sin(t * 2), 360 + 6 * math.sin(t * 4), 14, False)
    if t < 31.6:
        return toward(t, 30.2, 31.6, (230, 360), HOVER(31.6)) + (16, False)
    if t < 64.4:
        return HOVER(t) + (14, False)
    pull = (352, 512)
    if t < 66.0:
        return toward(t, 64.4, 66.0, HOVER(64.4), pull) + (18, False)
    if t < 70.8:
        return pull[0] + 6 * math.sin(t * 5), pull[1] + 8 * math.sin(t * 9), 48, False
    if t < 72.2:
        return pull[0], pull[1] + 14 * (t - 70.8), 7, False
    top = (TT - 4, GY - 96 - FLY + 4)
    if t < 72.8:
        return toward(t, 72.2, 72.8, (pull[0], pull[1] + 20), top) + (5, False)
    if t < 78.6:
        return top[0], top[1], 1.5, True
    if t < 79.8:
        return toward(t, 78.6, 79.8, top, HOVER(79.8)) + (18, False)
    if t < CLIMB[0]:
        return HOVER(t) + (14, False)
    if t < CLIMB[1]:
        return toward(t, CLIMB[0], CLIMB[1], HOVER(CLIMB[0]), HOVER_TOP(CLIMB[1])) + (12, False)
    if t < 149.4:
        return HOVER_TOP(t) + (14, False)
    a = (t - 149.4) * 1.3
    return 700 + 240 * math.sin(a), 230 + 40 * math.sin(a * 2), 17, False


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    k = darkness(t)
    lv = int(round(k * LEVELS))
    img = make_sky(lv).copy()
    d = ImageDraw.Draw(img)
    sky_stuff(d, t)
    evening_sun(d, t)
    cc = lerpc((255, 235, 225), (255, 190, 200), clamp01(k * 2)) if k < 0.5 else \
        lerpc((255, 190, 200), (85, 80, 140), clamp01((k - 0.5) * 2))
    for bx, y, kk, sp in [(380, 150, 0.8, 6), (900, 115, 0.7, 8), (640, 235, 0.6, 7)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk, cc)
    land = make_land(lv)
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)

    tops = {}
    nx, nh, nmood, nlean, nrun, nyawn = nuno_state(t)
    lx, lh, lmood, llift, llean, lwalk, lyawn = lulu_state(t)
    ts_ = tula_state(t)
    fp = flutter_state(t)

    if t < 22.4:                                              # les grandes ombres du soir
        lamb_shadow(d, lx, llift)
        goat_shadow(d, nx, nh)

    tops["lulu"] = lamb(d, lx, ground(lx) - lh, t, lmood, max(talking("lulu", t), lyawn), False, llift,
                        lwalk, llean)
    tops["nuno"] = goat(d, nx, ground(nx) - nh, t, nmood, max(talking("nuno", t), nyawn), nlean, 0.0, nrun)
    if ts_:
        tx, tmood, twalk, thide, tlift, tspin, tpeek, tyawn = ts_
        scarf_end = None
        if fp and 65.6 < t < 72.2:
            scarf_end = (fp[0], fp[1] + FLY)
        tops["tula"] = tortoise(d, tx, ground(tx), t, tmood, max(talking("tula", t), tyawn), twalk, thide,
                                tlift, tspin, tpeek, scarf_end)

    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), not fp[3],
                                    talking("flutter", t), fp[2])
        if fp[3]:                                             # Flutter fait la sieste : zzz
            for i in range(3):
                u = ((t - 73.0) * 0.5 + i / 3) % 1
                d.text((P(fp[0] + 20 + 40 * u), P(fp[1] - 40 - 70 * u)), "z", font=font(22 + 14 * u),
                       fill=(255, 255, 255), anchor="mm", stroke_width=P(3), stroke_fill=(90, 60, 140))

    # ---------------- effets
    hx, hy = tops["nuno"]
    if 18.4 < t < 22.0 or 54.4 < t < 58.6:                     # Nuno a le tournis
        for i in range(3):
            aa = t * 5 + i * 2.1
            star(d, hx + 40 * math.cos(aa), hy + 6 + 10 * math.sin(aa), 8, t * 3, (255, 220, 60))
    if 22.4 < t < 23.6 and fp:
        splash_stars(d, fp[0], fp[1], (t - 22.4) / 1.2, 6, 26)
    if 52.6 < t < 54.4 and ts_:                               # traits de vitesse de la glissade
        tx = ts_[0]
        for i in range(4):
            yy = ground(tx) - 20 - i * 18
            d.line([P(tx + 70), P(yy), P(tx + 120 + 20 * i), P(yy - 10)], fill=(255, 255, 255), width=P(4))
    if 54.3 < t < 55.5 and ts_:
        splash_stars(d, ts_[0], ground(ts_[0]) - 50, (t - 54.3) / 1.2, 8, 40)
    if 66.2 < t < 70.8 and fp:                                # petits traits de vent sous Flutter
        for i in range(3):
            u = ((t - 66.2) * 2.5 + i / 3) % 1
            d.line([P(fp[0] - 30 + 30 * i), P(fp[1] + 30 + 40 * u), P(fp[0] - 30 + 30 * i), P(fp[1] + 44 + 40 * u)],
                   fill=(255, 255, 255), width=P(3))
    if 81.8 < t < 88.4:                                       # la chanson de Lulu monte vers le soleil
        lhx, lhy = tops["lulu"]
        sx, sy = sun_pos(t)
        for i in range(9):
            t0 = 81.8 + i * 0.7
            u = (t - t0) / 2.4
            if 0 < u < 1:
                x = lerp(lhx + 20, sx + 40, u) + 14 * math.sin(u * 9 + i)
                y = lerp(lhy + 10, sy + 30, u)
                music_note(d, x, y, [(255, 120, 170), (160, 110, 230), (80, 150, 235)][i % 3])
    if 88.4 < t < 90.6:                                       # « Yawn ! » du soleil
        sx, sy = sun_pos(t)
        d.text((P(sx + 95), P(sy - 60)), "Yawn!", font=font(30), fill=(255, 255, 255), anchor="mm",
               stroke_width=P(4), stroke_fill=(160, 90, 60))
    if 98.2 < t < 99.4:
        splash_stars(d, hx, hy - 6, (t - 98.2) / 1.2, 8, 30)
    if 126.0 < t < 127.6:
        for i, x in enumerate((LTOP + 50, TTOP + 60, NTOP)):
            splash_stars(d, x, 300, (t - 126.0 - i * 0.15) / 1.4, 8, 40)
    if FIRST_T < t < FIRST_T + 1.4:
        splash_stars(d, HEAD_STAR[0], HEAD_STAR[1], (t - FIRST_T) / 1.4, 8, 24, (255, 240, 120))
    if LINES_T[1] < t < LINES_T[1] + 1.6:
        splash_stars(d, 300, 172, (t - LINES_T[1]) / 1.6, 10, 80, (255, 240, 120))
    if t > 149.4:                                             # petites étoiles qui pétillent partout
        for i in range(16):
            r = random.Random(i * 13 + 5)
            x = (r.uniform(500, 1280) + 30 * math.sin(t * 1.5 + i)) % 1280
            y = (r.uniform(-100, 400) + (t - 149.4) * r.uniform(50, 90)) % 460 - 20
            star(d, x, y, r.uniform(5, 8), t * 2 + i,
                 [(255, 120, 170), (255, 220, 60), (120, 190, 255), (170, 230, 140)][i % 4])

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "tula", "flutter"):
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
