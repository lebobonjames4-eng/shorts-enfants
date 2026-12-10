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




# ---------------------------------------------------------------- monde : la grange rouge, un soir d'été
GRASS, GRASSD, GRASSL = (120, 200, 90), (95, 175, 75), (150, 215, 105)
BARN, BARND, TRIM = (205, 62, 58), (170, 45, 45), (250, 246, 236)
ROOF = (105, 75, 90)
HAY, HAYD, HAYL = (238, 198, 98), (200, 155, 62), (252, 226, 140)
PILEX, PILETOP = 1120, 478
BALEX, BALETOP = 690, 548
WIN = (150, 228, 250, 330)                  # fenêtre du grenier (x0, y0, x1, y1)
SILL = 330
PEAK = (200, 150)
BUCKET0 = (1085, 652)


def kdark(t):
    """0 = soir doré, 0.5 = coucher du soleil, 1 = nuit étoilée."""
    if t < 20:
        return 0.0
    if t < 112:
        return lerp(0.0, 0.5, (t - 20) / 92)
    if t < 128:
        return lerp(0.5, 0.62, (t - 112) / 16)
    if t < 134:
        return 0.62
    return lerp(0.62, 1.0, ease((t - 134) / 7))


def keyc(k, keys):
    for (k0, c0), (k1, c1) in zip(keys, keys[1:]):
        if k <= k1:
            return lerpc(c0, c1, (k - k0) / (k1 - k0))
    return keys[-1][1]


SKY_TOP = [(0, (110, 175, 240)), (0.5, (125, 105, 195)), (1, (24, 32, 84))]
SKY_BOT = [(0, (255, 214, 150)), (0.5, (255, 150, 125)), (1, (62, 62, 132))]
TINT = [(0, (1.0, 1.0, 1.0)), (0.5, (1.0, 0.9, 0.88)), (1, (0.72, 0.77, 0.96))]


def sky_col(y, k):
    u = int(clamp01(y / 600) * 9) / 8
    return lerpc(keyc(k, SKY_TOP), keyc(k, SKY_BOT), u)


_SKY = {}


def sky_img(k):
    q = round(k * 40)
    if q not in _SKY:
        img = Image.new("RGB", (int(W * S), int(H * S)))
        d = ImageDraw.Draw(img)
        h = int(H * S)
        for y in range(h):
            d.line([(0, y), (int(W * S), y)], fill=sky_col(y / S, q / 40))
        _SKY[q] = img
    return _SKY[q].copy()


def pine(d, x, y, h, col=(60, 135, 95)):
    d.rectangle([P(x - 7), P(y - 16), P(x + 7), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.6 - k * 0.13) * h
        y0 = y - 12 - k * h * 0.26
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.42))],
                  fill=lerpc(col, (95, 170, 115), k * 0.25))


def mountains(d):
    for row, (col, base) in enumerate([((165, 150, 200), 560), ((188, 176, 218), 575)]):
        peaks = [(560, 300), (840, 270), (1120, 310), (1300, 290)] if row == 0 else \
                [(470, 390), (760, 380), (1000, 395), (1250, 385)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            k = 0.32
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=(250, 248, 255))


def barn(d):
    x0, x1, yw, yb = 40, 360, 372, 614
    d.rectangle([P(x0), P(yw), P(x1), P(yb)], fill=BARN)
    d.polygon([(P(x0), P(yw)), (P(x1), P(yw)), (P(PEAK[0]), P(PEAK[1] + 14))], fill=BARN)
    for x in range(x0 + 22, x1, 24):                        # planches
        top = yw if abs(x - PEAK[0]) > 160 else PEAK[1] + 14 + abs(x - PEAK[0]) * (yw - PEAK[1] - 14) / 160
        d.line([P(x), P(top + 6), P(x), P(yb)], fill=BARND, width=max(1, P(3)))
    for sx in (-1, 1):                                      # le toit
        ex = PEAK[0] + sx * 196
        d.polygon([(P(PEAK[0]), P(PEAK[1] - 6)), (P(PEAK[0]), P(PEAK[1] + 22)),
                   (P(ex), P(yw + 22)), (P(ex), P(yw - 6))], fill=ROOF)
    d.rectangle([P(x0), P(yw - 2), P(x1), P(yw + 6)], fill=TRIM)
    # fenêtre du grenier
    wx0, wy0, wx1, wy1 = WIN
    d.rectangle([P(wx0 - 8), P(wy0 - 8), P(wx1 + 8), P(wy1 + 8)], fill=TRIM)
    d.rectangle([P(wx0), P(wy0), P(wx1), P(wy1)], fill=(70, 42, 45))
    for k in range(4):                                       # un peu de foin dans le grenier
        circ(d, wx0 + 14 + k * 24, wy1 - 4, 16, (170, 130, 60))
    # grande porte
    d.rectangle([P(132), P(466), P(268), P(yb)], fill=TRIM)
    d.rectangle([P(140), P(474), P(260), P(yb)], fill=BARND)
    d.line([P(140), P(474), P(260), P(yb)], fill=TRIM, width=P(8))
    d.line([P(260), P(474), P(140), P(yb)], fill=TRIM, width=P(8))
    d.line([P(200), P(474), P(200), P(yb)], fill=TRIM, width=P(6))
    for wx in (90, 310):                                      # petites fenêtres
        d.rectangle([P(wx - 24), P(410), P(wx + 24), P(458)], fill=TRIM)
        d.rectangle([P(wx - 18), P(416), P(wx + 18), P(452)], fill=(90, 120, 170))
        d.line([P(wx), P(416), P(wx), P(452)], fill=TRIM, width=P(4))
        d.line([P(wx - 18), P(434), P(wx + 18), P(434)], fill=TRIM, width=P(4))


def fence(d):
    for x in range(880, 1300, 70):
        d.rectangle([P(x - 7), P(548), P(x + 7), P(620)], fill=(150, 105, 70))
        d.polygon([(P(x - 7), P(548)), (P(x + 7), P(548)), (P(x), P(538))], fill=(150, 105, 70))
    for y in (566, 596):
        d.rectangle([P(870), P(y), P(1280), P(y + 9)], fill=(175, 125, 85))


def bale(d):
    x0, x1, y0, y1 = BALEX - 66, BALEX + 66, BALETOP, 632
    ell(d, BALEX, y1, 80, 8, (85, 155, 70))
    d.rectangle([P(x0), P(y0), P(x1), P(y1)], fill=HAYD)
    d.rectangle([P(x0 + 3), P(y0 + 3), P(x1 - 3), P(y1 - 3)], fill=HAY)
    d.rectangle([P(x0 + 3), P(y0 + 3), P(x1 - 3), P(y0 + 14)], fill=HAYL)
    rng = random.Random(2)
    for _ in range(16):
        x, y = rng.uniform(x0 + 8, x1 - 20), rng.uniform(y0 + 18, y1 - 8)
        d.line([P(x), P(y), P(x + 16), P(y + rng.uniform(-3, 3))], fill=HAYD, width=max(1, P(3)))
    for x in (BALEX - 30, BALEX + 30):
        d.rectangle([P(x - 4), P(y0), P(x + 4), P(y1)], fill=(150, 95, 55))


def flower(d, x, y, col):
    for k in range(5):
        a = k * 2 * math.pi / 5
        circ(d, x + 6 * math.cos(a), y + 6 * math.sin(a), 5, col)
    circ(d, x, y, 4, (255, 210, 60))


def make_land():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    mountains(d)
    for cx, cy, rx, ry, col in [(520, 612, 460, 80, (135, 200, 110)), (1100, 608, 330, 70, (120, 190, 100))]:
        ell(d, cx, cy, rx, ry, col)
    for x, hh in [(450, 120), (530, 95), (960, 130), (1040, 100), (1230, 120)]:
        pine(d, x, 598, hh)
    d.rectangle([0, P(592), int(W * S), int(H * S)], fill=GRASSD)
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)], fill=lerpc(GRASS, GRASSL, i / 3))
    barn(d)
    fence(d)
    bale(d)
    rng = random.Random(9)
    for _ in range(30):
        x, y = rng.uniform(0, 1280), rng.uniform(660, 712)
        if 420 < x < 1000 and y < 690:
            continue
        flower(d, x, y, [(255, 255, 255), (255, 170, 200), (190, 150, 240)][rng.randrange(3)])
    for _ in range(30):
        x, y = rng.uniform(0, 1280), rng.uniform(640, 715)
        d.line([P(x), P(y), P(x - 4), P(y - 12)], fill=(80, 160, 70), width=max(1, P(3)))
        d.line([P(x + 6), P(y), P(x + 9), P(y - 10)], fill=(80, 160, 70), width=max(1, P(3)))
    return img


LAND = make_land()


def tint_layer(lay, k):
    for (k0, c0), (k1, c1) in zip(TINT, TINT[1:]):
        if k <= k1:
            u = clamp01((k - k0) / (k1 - k0))
            f = [lerp(a, b, u) for a, b in zip(c0, c1)]
            break
    r, g, b, a = lay.split()
    r = r.point(lambda v: int(v * f[0]))
    g = g.point(lambda v: int(v * f[1]))
    b = b.point(lambda v: int(min(255, v * f[2])))
    return Image.merge("RGBA", (r, g, b, a))


def sun(d, t):
    u = clamp01(t / 116)
    cx, cy = 1150, lerp(130, 600, u)
    c1 = lerpc((255, 205, 60), (255, 130, 70), u)
    c2 = lerpc((255, 228, 100), (255, 165, 90), u)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 70 * math.cos(a)), P(cy + 70 * math.sin(a)),
                P(cx + 95 * math.cos(a)), P(cy + 95 * math.sin(a))], fill=c1, width=P(8))
    circ(d, cx, cy, 58, c1)
    circ(d, cx, cy, 50, c2)
    if u > 0.65:                                             # le soleil a sommeil
        for sx in (-1, 1):
            d.arc([P(cx + sx * 17 - 7), P(cy - 12), P(cx + sx * 17 + 7), P(cy - 2)], 200, 340,
                  fill=(90, 60, 40), width=P(4))
    else:
        circ(d, cx - 17, cy - 8, 5, (90, 60, 40))
        circ(d, cx + 17, cy - 8, 5, (90, 60, 40))
    d.arc([P(cx - 18), P(cy - 2), P(cx + 18), P(cy + 22)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 30, cy + 10, 7, (255, 150, 120))
    circ(d, cx + 30, cy + 10, 7, (255, 150, 120))


def cloud(d, x, y, k, col):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def moon(d, t, kk):
    g = ease((t - 136.0) / 5.0)
    if g <= 0:
        return
    cx, cy = 1090, lerp(480, 120, g)
    circ(d, cx, cy, 46, (255, 240, 170))
    circ(d, cx + 24, cy - 14, 40, sky_col(cy - 14, kk))
    d.arc([P(cx - 30), P(cy - 8), P(cx - 14), P(cy + 4)], 200, 340, fill=(150, 120, 60), width=max(1, P(3)))
    circ(d, cx - 30, cy + 12, 5, (255, 190, 150))


STARS = [(140, 70), (330, 110), (480, 50), (610, 140), (760, 60), (900, 120), (560, 250), (420, 200),
         (980, 230), (1200, 60), (1230, 230), (700, 300), (60, 200), (850, 330), (1160, 380), (300, 260)]


def stars(d, t):
    for i, (x, y) in enumerate(STARS):
        t0 = 136.4 + i * 0.36
        if t < t0:
            continue
        g = back((t - t0) / 0.5)
        tw = 0.75 + 0.25 * math.sin(t * 3 + i * 1.7)
        star(d, x, y, 11 * g * tw, 0.2 * math.sin(t + i), (255, 236, 130))
        if t - t0 < 0.6:
            star(d, x, y, 22 * math.sin(math.pi * (t - t0) / 0.6), t, (255, 255, 220))


def hay_pile(d):
    bb = [P(PILEX - 126), P(PILETOP), P(PILEX + 126), P(2 * 652 - PILETOP)]
    d.pieslice(bb, 180, 360, fill=HAYD)
    d.pieslice([P(PILEX - 122), P(PILETOP + 4), P(PILEX + 122), P(2 * 652 - PILETOP - 4)], 180, 360, fill=HAY)
    rng = random.Random(5)
    for _ in range(26):
        a = rng.uniform(0.15, 0.85) * math.pi
        rr = rng.uniform(0.2, 0.95)
        x = PILEX - 118 * rr * math.cos(a)
        y = 652 - 170 * rr * math.sin(a)
        d.line([P(x), P(y), P(x + rng.uniform(-14, 14)), P(y + 12)], fill=HAYD if rng.random() < 0.6 else HAYL,
               width=max(1, P(3)))
    ell(d, PILEX - 30, PILETOP + 24, 40, 10, HAYL)
    for dx in (-150, -135, 140, 160):
        d.line([P(PILEX + dx), P(648), P(PILEX + dx + 18), P(642)], fill=HAY, width=max(1, P(3)))


def hay_front(d):
    ell(d, PILEX, 716, 134, 104, HAYD)
    ell(d, PILEX, 718, 130, 100, HAY)
    rng = random.Random(8)
    for _ in range(12):
        x, y = PILEX + rng.uniform(-100, 100), rng.uniform(630, 700)
        d.line([P(x), P(y), P(x + rng.uniform(-14, 14)), P(y + 12)], fill=HAYD, width=max(1, P(3)))


def straw_hat(d, top):
    hx, hy = top
    for dx, a in [(-34, -0.5), (-16, 0.3), (0, -0.2), (18, 0.6), (32, -0.1), (10, 1.2)]:
        x, y = hx + dx, hy + 22 + abs(dx) * 0.3
        d.line([P(x - 16 * math.cos(a)), P(y - 16 * math.sin(a)), P(x + 16 * math.cos(a)), P(y + 16 * math.sin(a))],
               fill=HAY, width=max(1, P(4)))


def bucket(d, x, yb):
    """Petit seau bleu ; yb = fond du seau."""
    d.arc([P(x - 22), P(yb - 66), P(x + 22), P(yb - 26)], 180, 360, fill=(120, 120, 130), width=max(1, P(4)))
    d.polygon([(P(x - 22), P(yb - 42)), (P(x + 22), P(yb - 42)), (P(x + 17), P(yb)), (P(x - 17), P(yb))],
              fill=(70, 130, 210))
    d.rectangle([P(x - 22), P(yb - 42), P(x + 22), P(yb - 36)], fill=(110, 170, 240))
    ell(d, x, yb - 42, 20, 5, (150, 210, 255))
    d.rectangle([P(x - 19), P(yb - 18), P(x + 19), P(yb - 14)], fill=(110, 170, 240))


def drop(d, x, y, r=6):
    circ(d, x, y, r, (90, 175, 245))
    d.polygon([(P(x - r * 0.8), P(y - r * 0.4)), (P(x + r * 0.8), P(y - r * 0.4)), (P(x), P(y - r * 2))],
              fill=(90, 175, 245))


def shadow(d, x, gy, rx=46):
    ell(d, x, gy - 1, rx, 7, (85, 160, 70))


def music_note(d, x, y, col):
    ell(d, x, y, 9, 7, col)
    d.line([P(x + 8), P(y), P(x + 8), P(y - 30)], fill=col, width=max(1, P(4)))
    d.line([P(x + 8), P(y - 30), P(x + 20), P(y - 20)], fill=col, width=max(1, P(4)))


def rell(d, cx, cy, rx, ry, ang, fill):
    a = math.radians(ang)
    pts = []
    for i in range(20):
        u = i * 2 * math.pi / 20
        px, py = rx * math.cos(u), ry * math.sin(u)
        pts.append((P(cx + px * math.cos(a) - py * math.sin(a)), P(cy + px * math.sin(a) + py * math.cos(a))))
    d.polygon(pts, fill=fill)


# ---------------------------------------------------------------- l'invitée : Olive la petite chouette
OB, OBD, OC, OFACE = (182, 132, 90), (142, 100, 68), (250, 234, 204), (246, 228, 200)


def owl(d, x, yb, t, mood="smile", talk=0.0, puff=1.0, flap=0.0, lean=0.0, dip=0.0):
    """Olive la petite chouette (de face) ; yb = sous ses pattes. Renvoie le haut de la tête."""
    cy = yb - 38 * puff
    for sx in (-1, 1):                                       # ailes
        if flap:
            ang = sx * (-35 + 40 * math.sin(t * 22))
            rell(d, x + sx * 42 * puff, cy - 10, 30, 13, ang, OBD)
        else:
            ell(d, x + sx * 31 * puff, cy + 2, 13, 27 * puff, OBD)
    ell(d, x, cy, 35 * puff, 39 * puff, OBD)
    ell(d, x, cy - 1, 33 * puff, 37 * puff, OB)
    ell(d, x, cy + 8, 23 * puff, 25 * puff, OC)
    for dx, dy in [(-9, 0), (9, 0), (0, 12), (-12, 16), (12, 16)]:   # petites plumes en V sur le ventre
        px, py = x + dx * puff, cy + dy * puff
        d.line([P(px - 4), P(py - 3), P(px), P(py + 1), P(px + 4), P(py - 3)], fill=(205, 165, 120),
               width=max(1, P(3)))
    for sx in (-1, 1):                                       # pattes
        ell(d, x + sx * 11, yb - 3, 8, 4, (250, 165, 50))
    hx, hy = x + lean, yb - 38 * puff - 52 + dip
    for sx in (-1, 1):                                       # aigrettes
        d.polygon([(P(hx + sx * 12), P(hy - 26)), (P(hx + sx * 30), P(hy - 18)), (P(hx + sx * 30), P(hy - 46))],
                  fill=OBD)
    circ(d, hx, hy, 35, OBD)
    circ(d, hx, hy - 1, 33, OB)
    for sx in (-1, 1):
        circ(d, hx + sx * 14, hy - 2, 15, OFACE)
    eyes(d, hx, hy - 3, 14, 8, mood, t, 0.7)
    op = 5 * talk
    d.polygon([(P(hx - 6), P(hy + 9)), (P(hx + 6), P(hy + 9)), (P(hx), P(hy + 18))], fill=(250, 165, 50))
    if op > 0.5:
        d.polygon([(P(hx - 5), P(hy + 12 + op)), (P(hx + 5), P(hy + 12 + op)), (P(hx), P(hy + 18 + op))],
                  fill=(220, 125, 40))
    rc = 9 if mood == "puff" else 5
    circ(d, hx - 25, hy + 12, rc, (255, 160, 170))
    circ(d, hx + 25, hy + 12, rc, (255, 160, 170))
    bx, by = hx - 14, hy - 30                                # petit nœud rose
    d.polygon([(P(bx), P(by)), (P(bx - 13), P(by - 8)), (P(bx - 13), P(by + 8))], fill=(255, 110, 165))
    d.polygon([(P(bx), P(by)), (P(bx + 13), P(by - 8)), (P(bx + 13), P(by + 8))], fill=(255, 110, 165))
    circ(d, bx, by, 4, (255, 160, 200))
    return hx, hy - 48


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


def breath(t):
    """(b, inspire) pendant les grandes respirations, sinon None. b = 0..1 (poumons pleins)."""
    if not 114.8 < t < 125.8:
        return None
    if t < 118.2:
        return ease((t - 114.8) / 3.0), True
    if t < 118.8:
        return 1.0, True
    if t < 121.4:
        return 1 - ease((t - 118.8) / 2.4), False
    if t < 123.6:
        return ease((t - 121.4) / 2.0), True
    return 1 - ease((t - 123.6) / 2.0), False


def hic_off(t):
    off, big_now = 0.0, False
    for th, big in story.HICS:
        g = (t - th) / (0.45 if big else 0.32)
        if 0 <= g <= 1:
            off += math.sin(math.pi * g) * (60 if big else 24)
            big_now = big_now or big
    return off, big_now


NX0, LX0, LX1 = 520, 860, 860
BUCKET_BALE = (BALEX + 46, BALETOP + 2)


def nuno_state(t):
    """nx, gy, mood, lean, run, sunk, straw, behind"""
    nx, gy, mood, lean, run, sunk, straw, behind = NX0, GY, "smile", 0.0, 0.0, False, False, False
    b = breath(t)
    if t < 4.6:
        mood = "happy"
        if 0.6 < t < 3.6:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.5)) * 40
    elif t < 14.2:
        mood = "happy"
        gy -= hop(t, 7.4, 0.5, 24) + hop(t, 10.2, 0.5, 24) + hop(t, 13.4, 1.0, 100)
    elif t < 21.0:
        mood = "oops" if t < 16.0 else ("sad" if t > 19.4 else "smile")
    elif t < 24.0:
        mood = "oops"
        if 22.6 < t < 23.0:
            mood, lean = "dizzy", 10 * math.sin(t * 30)
        elif t > 23.0:
            mood = "happy"
    elif t < 55.2:
        if 44.0 < t < 50.6:
            mood = "sad"
        elif 50.6 < t:
            mood = "happy"
            gy -= hop(t, 53.6, 0.4, 14)
    elif t < 56.6:
        nx, run, mood = lin(t, 55.2, 56.6, NX0, PILEX), t, "happy"
    elif t < 60.8:
        nx, mood, behind = PILEX, "happy", True
        lean = 6 * math.sin(t * 2)
    elif t < 61.4:
        nx, gy, mood, behind = PILEX, lerp(GY, PILETOP + 8, back((t - 60.8) / 0.6)), "happy", t < 61.1
    elif t < 62.9:
        nx, gy, mood = PILEX, PILETOP + 8, "happy"
    elif t < 63.9:
        g = (t - 62.9) / 1.0
        nx, gy, mood = PILEX, lerp(PILETOP + 8, GY + 70, g * g) - 40 * math.sin(math.pi * g), "oops"
        lean = 14 * math.sin(t * 25)
        sunk = g > 0.55
    elif t < 70.8:
        nx, gy, sunk, straw = PILEX, GY + 70, True, True
        mood = "dizzy" if t < 65.2 else ("smile" if t < 68.0 else "happy")
    elif t < 71.4:
        nx, gy = arc_pos(t, 70.8, 71.4, (PILEX, GY + 70), (1040, GY), 70)
        straw, mood, sunk = True, "happy", t < 71.0
    elif t < 73.6:
        nx, run, straw, mood = seg(t, 71.4, 73.6, 1040, NX0), t, True, "happy"
    elif t < 114.8:
        straw = t < 75.0
        if 82.0 < t < 83.4:
            mood = "oops"
        elif 83.4 < t < 87.0:
            mood = "happy"
        elif 98.8 < t < 100.6:
            mood = "oops" if t < 99.4 else "happy"
        elif 104.8 < t < 110.8:
            mood = "sad"
        elif 110.8 < t:
            mood = "smile"
    elif b:
        mood = "puff" if b[1] else "closed"
        gy -= 10 * b[0]
    else:
        mood = "happy"
        if t < 126.8:
            mood = "smile"
        elif t < 129.2:
            gy -= bounce(t, 7, 24)
        elif t > 138.4:
            gy -= dance(t, 0.0, 30)
            lean = 8 * math.sin(t * 4.2)
    return nx, gy, mood, lean, run, sunk, straw, behind


def lulu_state(t):
    """lx, gy, mood, lift, lean, walk, flip, wet, carry"""
    lx, gy, mood, lift, lean, walk, flip, wet, carry = LX0, GY, "smile", 0.0, 0.0, 0.0, True, False, False
    b = breath(t)
    if t < 6.0:
        mood, lift = "happy", bounce(t + 0.5, 3, 8)
    elif t < 14.0:
        mood = "happy"
        lean = 12 * (math.exp(-((t - 6.0) / 0.25) ** 2) + math.exp(-((t - 8.8) / 0.25) ** 2) +
                     math.exp(-((t - 11.6) / 0.25) ** 2))
    elif t < 88.0:
        if 14.0 < t < 19.4:
            mood = "oops" if t < 16.0 else "smile"
        elif 19.4 < t < 21.0:
            mood = "sad"
        elif 21.0 < t < 22.6:
            mood = "oops"
        elif 22.6 < t < 26.0:
            mood = "happy"
        elif 44.0 < t < 50.6:
            mood = "sad"
        elif 62.9 < t < 64.0 or 82.0 < t < 83.4:
            mood = "oops"
        elif 64.0 < t < 69.0 or 83.4 < t < 87.0:
            mood = "happy"
    elif t < 89.4:
        mood = "happy"
    elif t < 91.6:
        lx, walk, flip = seg(t, 89.4, 91.6, LX0, BUCKET0[0] - 50), t, False
    elif t < 92.2:
        lx, flip, mood = BUCKET0[0] - 50, False, "happy"
        lean = 8 * math.sin(math.pi * (t - 91.6) / 0.6)
        carry = t > 91.9
    elif t < 94.6:
        lx, walk, flip, carry = seg(t, 92.2, 94.6, BUCKET0[0] - 50, LX1), t, t > 92.5, True
    elif t < 101.6:
        lx, mood = LX1, "smile"
        if t < 95.2:
            lean = 12 * math.sin(math.pi * (t - 94.6) / 0.6)
            carry = t < 94.9
        if 98.8 < t < 99.6:
            mood = "oops"
        elif t > 99.6:
            mood = "happy"
        wet = t > 99.3
    else:
        lx, wet = LX1, t < 106.0
        if t < 104.8:
            mood = "happy"
        elif t < 110.8:
            mood = "sad"
        elif b:
            mood = "puff" if b[1] else "closed"
            lift = 9 * b[0]
        elif t < 126.8:
            mood = "smile" if t > 125.8 else "happy"
        else:
            mood = "happy"
            if t < 129.2:
                lift = bounce(t + 0.2, 7, 20)
            elif t > 138.4:
                lift = dance(t, 0.4, 24)
    return lx, gy, mood, lift, lean, walk, flip, wet, carry


def nuno_top(t):
    nx, gy, mood, lean, *_ = nuno_state(t)
    return nx + lean, gy - 230


def lulu_head(t):
    lx, gy, mood, lift, lean, walk, flip, *_ = lulu_state(t)
    hx = lx - 50 - lean if flip else lx + 50 + lean
    return hx, gy - 80 - lift - 44


SEAT = (BALEX, BALETOP + 4)
WSEAT = (200, SILL)


def olive_state(t):
    """x, yb, mood, puff, flap, lean, where  ('win', 'seat', 'head', 'fly')  ou None"""
    if t < 28.0:
        return None
    mood, puff, flap, lean, dip = "smile", 1.0, 0.0, 0.0, 0.0
    off, big = hic_off(t)
    b = breath(t)
    if t < 33.4:
        x, yb, where = WSEAT[0], SILL + 110 * (1 - back((t - 28.0) / 0.7)), "win"
        mood = "happy" if t > 31.0 else "smile"
    elif t < 35.6:
        x, yb = arc_pos(t, 33.4, 35.6, WSEAT, SEAT, 90)
        flap, where, mood = 1.0, "fly", "happy"
    elif t < 82.0:
        x, yb, where = SEAT[0], SEAT[1], "seat"
        if 44.0 < t < 50.6:
            mood = "sad"
        elif 61.4 < t < 62.2:
            mood = "oops"
        elif 62.2 < t < 64.6:
            mood = "happy"
        elif 74.6 < t:
            g = ease((t - 74.6) / 1.6) * (1 - ease((t - 81.9) / 0.15))
            puff, mood = 1 + 0.32 * g, "puff" if g > 0.2 else "smile"
    elif t < 83.4:
        tgt = nuno_top(83.4)
        x, yb = arc_pos(t, 82.0, 83.4, SEAT, (tgt[0], tgt[1] + 6), 140)
        flap, where, mood = 1.0, "fly", "oops"
    elif t < 87.0:
        tp = nuno_top(t)
        x, yb, where, mood = tp[0], tp[1] + 6, "head", "happy"
    elif t < 88.4:
        tgt = nuno_top(87.0)
        x, yb = arc_pos(t, 87.0, 88.4, (tgt[0], tgt[1] + 6), SEAT, 80)
        flap, where = 1.0, "fly"
    elif t < 132.6:
        x, yb, where = SEAT[0], SEAT[1], "seat"
        if 97.4 < t < 98.8:
            dip = 26 * ease((t - 97.4) / 0.4)
            lean = 12 * ease((t - 97.4) / 0.4)
            mood = "closed"
        elif 98.8 < t < 104.8:
            mood = "oops" if t < 99.6 else "happy"
        elif 104.8 < t < 114.8:
            mood = "sad"
        elif b:
            mood = "puff" if b[1] else "closed"
            puff = 1 + 0.18 * b[0]
        elif 125.8 < t < 126.9:
            mood = "smile"
        elif t > 126.9:
            mood = "happy"
            yb -= bounce(t, 7, 26) if t < 131.0 else 0
    elif t < 135.2:
        x, yb = arc_pos(t, 132.6, 135.2, SEAT, WSEAT, 120)
        flap, where, mood = 1.0, "fly", "happy"
    else:
        x, yb, where, mood = WSEAT[0], WSEAT[1], "win", "happy"
        lean = 6 * math.sin(t * 2.6)
    if big and where != "win":
        mood = "oops"
    return x, yb - off, mood, puff, flap, lean, where, dip


H1 = lambda t: (1010 + 30 * math.sin(t * 1.2), 300 + 14 * math.sin(t * 2.6))
COUNT = (790, 395)


def toward(t, t0, t1, a, b, wob=0.0):
    g = ease((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) + wob * math.sin(g * 9)


def flutter_state(t):
    """(x, y, wing_speed) ou None"""
    if t < 23.4:
        return None
    if t < 24.6:
        return toward(t, 23.4, 24.6, (1360, 220), H1(24.6), 30) + (16,)
    if t < 72.0:
        return H1(t) + (14,)
    if t < 73.6:
        return toward(t, 72.0, 73.6, H1(72.0), COUNT) + (16,)
    if t < 82.0:
        return COUNT[0] + 8 * math.sin(t * 2), COUNT[1] + 6 * math.sin(t * 3), 14
    if t < 84.4:                                             # le gros « hic » envoie Flutter en loopings
        g = ease((t - 82.0) / 2.4)
        a = (t - 82.0) * 7
        return lerp(COUNT[0], 1040, g) + 40 * math.sin(a), lerp(COUNT[1], 260, g) - 40 * math.cos(a) + 40, 24
    if t < 85.8:
        return toward(t, 84.4, 85.8, (1040, 260), H1(85.8)) + (14,)
    if t < 114.8:
        return H1(t) + (14,)
    b = breath(t)
    if b:
        return H1(t)[0], 300 - 18 * b[0], 5
    if t < 127.0:
        return H1(t) + (14,)
    if t < 132.0:
        a = (t - 127.0) * 2.4
        return 1010 + 80 * math.sin(a), 300 - 80 * math.sin(a) * math.cos(a) - 20, 18
    g = ease((t - 132.0) / 1.5)
    tx, ty = 700 + 280 * math.sin((t - 132.0) * 0.9), 240 + 40 * math.sin(t * 2.2)
    return lerp(1010, tx, g), lerp(280, ty, g), 16


def ball_state(t):
    """(x, y, en_l_air) ou None"""
    def nh(tt):
        x, y = nuno_top(tt)
        return x, y - 14

    def lh(tt):
        x, y = lulu_head(tt)
        return x, y - 22

    if t < 6.0:
        return lh(t) + (True,)
    hops_ = [(6.0, 7.4, lh, nh, 130), (7.4, 8.8, nh, lh, 130), (8.8, 10.2, lh, nh, 130),
             (10.2, 11.6, nh, lh, 130), (11.6, 13.4, lh, nh, 200)]
    for t0, t1, fa, fb, h in hops_:
        if t0 <= t < t1:
            return arc_pos(t, t0, t1, fa(t0), fb(t1), h) + (True,)
    if t < 15.2:
        return arc_pos(t, 13.4, 15.2, nh(13.4), (200, 290), 170) + (True,)
    if t < 21.0:
        return None
    if t < 22.6:
        return arc_pos(t, 21.0, 22.6, (200, 300), nh(22.6), 150) + (True,)
    if t < 24.0:
        return arc_pos(t, 22.6, 24.0, nh(22.6), (600, 626), 120) + (True,)
    if t < 24.6:
        return arc_pos(t, 24.0, 24.6, (600, 626), (612, 626), 26) + (False,)
    return 612, 626, False


def lamb_draw(img, d, x, gy, t, mood, talk, lift, walk, lean, flip):
    if not flip:
        return lamb(d, x, gy, t, mood, talk, False, lift, walk, lean)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    top = lamb(dl, W - x, gy, t, mood, talk, False, lift, walk, lean)
    lay = lay.transpose(Image.FLIP_LEFT_RIGHT)
    img.paste(lay, (0, 0), lay)
    return (W - top[0], top[1])


HIC_POPS = []


def scene(t, with_sun=True):
    kk = kdark(t)
    base = sky_img(kk)
    ds = ImageDraw.Draw(base)
    if t < 118:
        sun(ds, t)
    stars(ds, t)
    ccol = keyc(kk, [(0, (255, 250, 245)), (0.5, (255, 200, 200)), (1, (90, 95, 150))])
    for bx, y, k, sp in [(380, 120, 0.9, 6), (760, 70, 0.7, 9), (1180, 170, 0.8, 7)]:
        cloud(ds, (bx + t * sp) % 1600 - 160, y, k, ccol)
    moon(ds, t, kk)

    img = LAND.copy()
    d = ImageDraw.Draw(img)
    nx, ngy, nmood, nlean, nrun, nsunk, nstraw, nbehind = nuno_state(t)
    lx, lgy, lmood, llift, llean, lwalk, lflip, lwet, lcarry = lulu_state(t)
    os_ = olive_state(t)
    bs = ball_state(t)
    tops = {}

    if bs and not bs[2]:
        ball(d, bs[0], bs[1], 0.4)
    if not lcarry and t < 91.9:
        bucket(d, BUCKET0[0], BUCKET0[1])
    elif not lcarry and t > 94.8:
        bucket(d, *BUCKET_BALE)

    def draw_olive():
        ox, oyb, omood, opuff, oflap, olean, owhere, odip = os_
        tops["olive"] = owl(d, ox, oyb, t, omood, talking("olive", t), opuff, oflap, olean, odip)
        if owhere == "win":                                   # le rebord de la fenêtre devant elle
            box = (P(WIN[0] - 8), P(SILL), P(WIN[2] + 8), P(SILL + 110))
            img.paste(LAND.crop(box), box[:2])

    if os_ and os_[6] in ("win", "seat"):
        draw_olive()

    def draw_nuno():
        if not nsunk and not nbehind and ngy > GY - 60:
            shadow(d, nx, GY, 54)
        top = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
        if nsunk:
            hay_front(d)
        if nstraw:
            straw_hat(d, top)
        tops["nuno"] = top

    if not nbehind:
        hay_pile(d)
    draw_nuno()
    if nbehind:
        hay_pile(d)

    shadow(d, lx + (-10 if lflip else 10), lgy, 62)
    tops["lulu"] = lamb_draw(img, d, lx, lgy, t, lmood, talking("lulu", t), llift, lwalk, llean, lflip)
    lhx, lhy = tops["lulu"][0], tops["lulu"][1] + 46
    if lcarry:
        bucket(d, lhx + (-6 if lflip else 6), lhy + 74)
    if lwet:
        for i in range(5):
            u = (t * 1.6 + i * 0.21) % 1
            drop(d, lhx + [-26, -10, 8, 24, -2][i], lhy - 10 + 60 * u, 5)

    if os_ and os_[6] in ("head", "fly"):
        draw_olive()
    if bs and bs[2]:
        ball(d, bs[0], bs[1], t * 6)

    # ---------------- effets
    if 13.4 < t < 14.4:
        splash_stars(d, nuno_top(13.4)[0], nuno_top(13.4)[1], (t - 13.4) / 1.0, 8, 30)
    if 15.1 < t < 16.1:
        splash_stars(d, 200, 280, (t - 15.1) / 1.0, 6, 30)
    if 20.9 < t < 21.9:
        splash_stars(d, 200, 280, (t - 20.9) / 1.0, 8, 40)
    if 22.5 < t < 23.5:
        splash_stars(d, nuno_top(22.6)[0], nuno_top(22.6)[1], (t - 22.5) / 1.0, 8, 30)
    if 55.2 < t < 56.6:
        for k in range(3):
            y = 560 + k * 30
            d.line([P(nx - 70 - 40 * k), P(y), P(nx - 130 - 40 * k), P(y)], fill=(255, 255, 255), width=P(4))
    if 61.0 < t < 62.0:
        splash_stars(d, PILEX, PILETOP - 40, (t - 61.0) / 1.0, 10, 60)
    if 63.5 < t < 65.0:                                       # le foin vole
        g = (t - 63.5) / 1.5
        for k in range(12):
            a = k * 2 * math.pi / 12 + 0.3
            rr = 40 + 160 * g
            x, y = PILEX + rr * math.cos(a), 560 + rr * math.sin(a) * 0.5 + 120 * g * g
            d.line([P(x - 10), P(y), P(x + 10), P(y + 4)], fill=HAY, width=max(1, P(4)))
    if 75.0 < t < 76.0:                                       # la paille tombe de la tête de Nuno
        g = (t - 75.0) / 1.0
        tp = nuno_top(t)
        for k in range(4):
            d.line([P(tp[0] - 30 + 20 * k), P(tp[1] + 20 + 220 * g * g), P(tp[0] - 16 + 20 * k),
                    P(tp[1] + 28 + 220 * g * g)], fill=HAY, width=max(1, P(4)))
    if 98.8 < t < 100.2:                                      # plouf ! l'eau gicle sur Lulu
        bx, by = BUCKET_BALE[0], BUCKET_BALE[1] - 46
        for k in range(10):
            g = clamp01((t - 98.8 - k * 0.04) / 0.8)
            if 0 < g < 1:
                x, y = arc_pos(g, 0, 1, (bx, by), (lhx - 40 + 9 * k, lhy - 10 + 4 * (k % 3)), 120 + 10 * (k % 4))
                drop(d, x, y, 7)
    if 83.3 < t < 84.3:
        tp = nuno_top(t)
        splash_stars(d, tp[0], tp[1] - 20, (t - 83.3) / 1.0, 8, 40)
    b = breath(t)
    if b and not b[1]:                                       # on souffle : petits nuages doux
        g = (t * 0.9) % 1
        for mx, my in [(tops["nuno"][0], tops["nuno"][1] + 96), (lhx - 26, lhy + 20),
                       (tops["olive"][0], tops["olive"][1] + 62)]:
            for j in range(2):
                gg = (g + j * 0.5) % 1
                circ(d, mx - 10 - 40 * gg, my - 30 * gg, 6 + 10 * gg, (240, 245, 255))
    if os_:
        off, big = hic_off(t)
        for th, bg in story.HICS:
            if th - 0.05 < t < th + 0.7 and bg:
                splash_stars(d, tops["olive"][0], tops["olive"][1] + 40, (t - th) / 0.75, 8, 40)

    # ---------------- Flutter
    fp = flutter_state(t)
    ftop = None
    if fp:
        ftop = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True, talking("flutter", t), fp[2])

    img = tint_layer(img, kk)
    base.paste(img, (0, 0), img)
    d = ImageDraw.Draw(base)
    if kk > 0.7:                                              # les fenêtres de la grange s'allument
        a = clamp01((kk - 0.7) / 0.2)
        for wx in (90, 310):
            for qx, qy in ((-9, 425), (9, 425), (-9, 443), (9, 443)):
                d.rectangle([P(wx + qx - 7), P(qy - 7), P(wx + qx + 7), P(qy + 7)],
                            fill=lerpc((70, 90, 140), (255, 215, 110), a))
    if t > 135.4:                                             # Olive chante : notes de musique
        for i in range(6):
            g = ((t - 135.4) * 0.5 + i / 6) % 1
            music_note(d, 230 + 40 * i * g + 20 * math.sin(g * 6 + i), 220 - 180 * g,
                       [(255, 120, 170), (120, 180, 255), (255, 200, 60), (190, 140, 250)][i % 4])
    if 127.0 < t < 129.0:
        splash_stars(d, tops["olive"][0], tops["olive"][1] + 20, (t - 127.0) / 2.0, 10, 40)
    if t > 139.0:
        for i in range(20):                                   # étoiles filantes de fête
            r = random.Random(i * 17 + 3)
            x = (r.uniform(0, 1280) + 20 * math.sin(t + i)) % 1280
            y = (r.uniform(0, 600) + (t - 139.0) * r.uniform(40, 80)) % 620
            star(d, x, y, r.uniform(5, 8), t * 2 + i, [(255, 255, 255), (255, 220, 60), (170, 220, 255)][i % 3])

    HIC_POPS.clear()
    for th, bg in story.HICS:
        if th < t < th + 0.9:
            g = (t - th) / 0.9
            if os_:
                hx, hy = tops["olive"]
            else:
                hx, hy = 200, 250
            HIC_POPS.append((hx + (64 if bg else 54), hy + 34 - 40 * g, g, bg))

    ANCHORS.clear()
    ANCHORS["nuno"] = tops["olive"] if os_ and os_[6] == "head" else tops["nuno"]
    ANCHORS["lulu"] = tops["lulu"]
    if "olive" in tops:
        ANCHORS["olive"] = tops["olive"]
    if ftop:
        ANCHORS["flutter"] = ftop
    return base, nx, GY, tops["lulu"]


def hic_text(d, x, y, g, big):
    sz = 46 if big else 30
    u = back(g / 0.25) if g < 0.25 else 1.0
    f = font(max(8, sz * u))
    d.text((P(x), P(y)), "hic!", font=f, fill=(255, 225, 60), anchor="mm",
           stroke_width=P(5), stroke_fill=(120, 70, 150))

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
    for hx, hy, g, big in HIC_POPS:
        hic_text(d, hx, hy, g, big)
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
