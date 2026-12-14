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




# ---------------------------------------------------------------- monde : la longue clôture, un matin d'été
G1, G2, G3 = (120, 190, 80), (135, 200, 90), (150, 212, 102)
FX0, FX1 = 220, 760                         # la clôture (de gauche à droite)
POSTS = [220, 400, 580, 760]
RED, YEL, GRN, BLU = (235, 80, 85), (255, 205, 55), (110, 200, 90), (80, 150, 235)
PLANKS = [(380, 408, RED), (438, 466, YEL), (496, 524, GRN), (554, 582, BLU)]
POTX = {"red": 45, "yellow": 95, "green": 145, "blue": 195}
POTC = {"red": RED, "yellow": YEL, "green": GRN, "blue": BLU}
BUSHX = 1010
NX0, LX0 = 330, 600                         # début : Nuno, Lulu
LT, NT, QT = 300, 560, 820                  # pendant l'histoire : Lulu, Nuno, Bramble
LWAIT, NWAIT, QWAIT = 1000, 860, 1215       # pendant la peinture (à droite de la clôture)
BD, BDD, BW, BK = (140, 140, 152), (105, 105, 118), (250, 250, 250), (48, 48, 58)
BERET = (215, 60, 70)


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


def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    top, bot = (100, 180, 245), (210, 240, 255)
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))
    for row, (col, base) in enumerate([((160, 150, 210), 560), ((185, 175, 225), 575)]):
        peaks = [(80, 300), (390, 275), (720, 310), (1010, 265), (1260, 320)] if row == 0 else \
                [(230, 390), (560, 380), (870, 395), (1150, 385)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            k = 0.28
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=(250, 250, 255))
            for j in range(-2, 3):
                circ(d, px + j * wv * k * 0.4, py + (base - py) * k, wv * k * 0.22, (250, 250, 255))
    for cx, cy, rx, ry, c in [(150, 610, 330, 80, (140, 200, 95)), (640, 615, 360, 70, (130, 195, 88)),
                              (1120, 610, 330, 85, (140, 200, 95))]:
        ell(d, cx, cy, rx, ry, c)
    # la grange rouge de Lulu, au loin à droite
    bx, by = 1150, 575
    d.rectangle([P(bx - 48), P(by - 52), P(bx + 48), P(by)], fill=(200, 60, 55))
    d.polygon([(P(bx - 56), P(by - 50)), (P(bx + 56), P(by - 50)), (P(bx), P(by - 92))], fill=(110, 60, 55))
    d.rectangle([P(bx - 16), P(by - 30), P(bx + 16), P(by)], fill=(250, 245, 235))
    d.line([P(bx - 16), P(by - 30), P(bx + 16), P(by)], fill=(200, 60, 55), width=P(3))
    d.line([P(bx + 16), P(by - 30), P(bx - 16), P(by)], fill=(200, 60, 55), width=P(3))
    for x, hh, c in [(40, 130, None), (120, 105, (90, 170, 80)), (300, 95, None), (480, 115, (110, 185, 85)),
                     (860, 105, None), (960, 120, (95, 175, 80)), (1250, 120, None)]:
        if c:
            round_tree(d, x, 600, hh, c)
        else:
            pine(d, x, 600, hh)
    d.rectangle([0, P(590), int(W * S), int(H * S)], fill=G1)
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)], fill=lerpc(G2, G3, i / 3))
    rng = random.Random(7)
    for _ in range(80):
        x, y = rng.uniform(0, 1280), rng.uniform(600, 718)
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(85, 150, 60), width=P(3))
        d.line([P(x), P(y), P(x + 4), P(y - 8)], fill=(85, 150, 60), width=P(3))
    for i in range(24):
        x, y = rng.uniform(0, 1280), rng.uniform(672, 714)
        flower(d, x, y, 5, [(255, 255, 255), (255, 150, 190), (190, 140, 240)][i % 3])
    return img


def make_fence():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    wood, woodd, woodl = (172, 165, 158), (125, 118, 112), (196, 190, 182)
    for x in POSTS:                                           # poteaux
        d.polygon([(P(x - 15), P(612)), (P(x + 15), P(612)), (P(x + 15), P(372)), (P(x), P(352)),
                   (P(x - 15), P(372))], fill=woodd)
        d.polygon([(P(x - 11), P(610)), (P(x + 11), P(610)), (P(x + 11), P(373)), (P(x), P(358)),
                   (P(x - 11), P(373))], fill=wood)
    for y0, y1, _ in PLANKS:                                 # planches grises
        d.rectangle([P(FX0 - 8), P(y0 - 2), P(FX1 + 8), P(y1 + 2)], fill=woodd)
        d.rectangle([P(FX0 - 6), P(y0), P(FX1 + 6), P(y1)], fill=wood)
        d.line([P(FX0 - 6), P(y0 + 3), P(FX1 + 6), P(y0 + 3)], fill=woodl, width=P(3))
        rng = random.Random(y0)
        for _ in range(7):
            gx = rng.uniform(FX0, FX1 - 60)
            gy = rng.uniform(y0 + 9, y1 - 6)
            d.line([P(gx), P(gy), P(gx + rng.uniform(30, 70)), P(gy)], fill=woodd, width=P(2))
        for x in POSTS:                                       # clous
            circ(d, x, (y0 + y1) / 2, 3, (95, 90, 90))
    return img


BACK = make_back()
FENCE = make_fence()


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def rainbow(d, t, t0):
    g = ease((t - t0) / 2.0)
    if g <= 0:
        return
    cols = [RED, (255, 150, 60), YEL, GRN, BLU, (165, 110, 230)]
    for i, c in enumerate(cols):
        r = 520 - i * 20
        d.arc([P(640 - r), P(600 - r), P(640 + r), P(600 + r)], 180, 180 + 180 * g, fill=c, width=P(20))


def bush(d, front=False):
    x, b = BUSHX, 652
    rng = random.Random(31 if front else 30)
    if not front:
        for dx, dy, r in [(-70, -30, 46), (0, -52, 60), (70, -30, 46), (-35, -10, 40), (35, -10, 40)]:
            circ(d, x + dx, b + dy, r + 4, (60, 135, 60))
            circ(d, x + dx, b + dy, r, (85, 165, 75))
        for _ in range(16):
            a = rng.uniform(math.pi, 2 * math.pi)
            rr = rng.uniform(0.3, 1)
            flower(d, x + 100 * rr * math.cos(a), b - 18 + 80 * rr * math.sin(a), 7, (255, 255, 255))
    else:
        for dx, dy, r in [(-75, -12, 34), (-25, -4, 34), (25, -4, 34), (75, -12, 34)]:
            circ(d, x + dx, b + dy, r + 4, (60, 135, 60))
            circ(d, x + dx, b + dy, r, (95, 175, 80))
        for _ in range(9):
            flower(d, x + rng.uniform(-95, 95), b - rng.uniform(0, 34), 7, (255, 255, 255))


def petal_burst(d, cx, cy, g, n=12):
    for i in range(n):
        r = random.Random(i * 5 + 3)
        a = math.pi + (i + 0.5) * math.pi / n
        sp = r.uniform(100, 200)
        x = cx + sp * g * math.cos(a) * 1.3
        y = cy + sp * g * math.sin(a) + 240 * g * g
        ell(d, x, y, 6, 4, (255, 255, 255))
        circ(d, x, y, 2, (255, 215, 60))


def drops(d, cx, cy, g, col, n=10, spread=160, seed=1):
    for i in range(n):
        r = random.Random(i * 7 + seed)
        a = -math.pi * r.uniform(0.15, 0.85)
        sp = r.uniform(0.5, 1.0) * spread
        x = cx + sp * g * math.cos(a)
        y = cy + sp * g * math.sin(a) + 300 * g * g
        circ(d, x, y, r.uniform(4, 7) * (1 - 0.4 * g), col)


def rot(px, py, cx, cy, a):
    c, s = math.cos(a), math.sin(a)
    return cx + (px - cx) * c - (py - cy) * s, cy + (px - cx) * s + (py - cy) * c


# ---------------------------------------------------------------- objets
def brush(d, p, q, col=(245, 235, 215)):
    """Pinceau : manche de p vers q, poils (couleur col) au bout q."""
    mx, my = lerp(p[0], q[0], 0.72), lerp(p[1], q[1], 0.72)
    d.line([P(p[0]), P(p[1]), P(mx), P(my)], fill=(150, 95, 55), width=P(6))
    d.line([P(mx), P(my), P(lerp(p[0], q[0], 0.82)), P(lerp(p[1], q[1], 0.82))], fill=(175, 180, 195), width=P(9))
    circ(d, lerp(p[0], q[0], 0.92), lerp(p[1], q[1], 0.92), 8, col)
    circ(d, q[0], q[1], 6, col)


def pot(d, x, gy, col, tilt=0.0, with_brush=True):
    """Pot de peinture posé au sol (gy = fond du pot), penché de tilt (radians)."""
    pts = [(x - 15, gy), (x + 15, gy), (x + 19, gy - 34), (x - 19, gy - 34)]
    pts = [rot(a, b, x, gy, tilt) for a, b in pts]
    if with_brush:
        a, b = rot(x + 4, gy - 30, x, gy, tilt)
        a2, b2 = rot(x + 18, gy - 70, x, gy, tilt)
        d.line([P(a), P(b), P(a2), P(b2)], fill=(150, 95, 55), width=P(6))
    d.polygon([(P(a), P(b)) for a, b in pts], fill=(165, 172, 190))
    cx, cy = rot(x, gy - 34, x, gy, tilt)
    ell(d, cx, cy, 19, 6, (130, 138, 158))
    ell(d, cx, cy, 15, 4, col)
    for k in (0.35, 0.7):                                     # coulure
        a, b = rot(x - 19 + 4 * k, gy - 34, x, gy, tilt)
        circ(d, a + 3, b + 6 + 10 * k, 3, col)
    hx1, hy1 = rot(x - 17, gy - 30, x, gy, tilt)
    hx2, hy2 = rot(x + 17, gy - 30, x, gy, tilt)
    d.line([P(hx1), P(hy1), P(lerp(hx1, hx2, 0.5)), P(min(hy1, hy2) - 14), P(hx2), P(hy2)],
           fill=(110, 115, 130), width=P(3))


# ---------------------------------------------------------------- l'invité : Bramble le petit blaireau
def badger(d, x, gy, t, mood="smile", talk=0.0, paw=0.0, run=0.0, granny=False, br=None, brcol=None):
    """Bramble (de face) : gris, tête blanche à deux bandes noires, béret rouge, gros pinceau.
    granny=True : Mamie Blaireau (plus claire, lunettes rondes, châle violet). Renvoie (haut de tête, patte)."""
    body, bodyd = ((178, 178, 186), (135, 135, 146)) if granny else (BD, BDD)
    ell(d, x + 30, gy - 24, 16, 10, bodyd)                    # petite queue
    for sx in (-1, 1):
        ph = math.sin(run * 16 + sx) * 4 if run else 0
        ell(d, x + sx * 16, gy - 6 - max(0, ph), 14, 8, BK)
    by = gy - 44
    ell(d, x, by, 36, 38, bodyd)
    ell(d, x, by - 1, 34, 36, body)
    ell(d, x, by + 6, 20, 24, (205, 205, 212) if not granny else (215, 215, 220))
    if granny:                                                # châle violet
        d.pieslice([P(x - 40), P(by - 40), P(x + 40), P(by + 20)], 0, 180, fill=(165, 110, 210))
        d.polygon([(P(x - 8), P(by + 18)), (P(x + 8), P(by + 18)), (P(x), P(by + 34))], fill=(165, 110, 210))
        for k in range(5):
            circ(d, x - 30 + k * 15, by + 8 + 6 * math.sin(k * 1.3), 3, (230, 200, 255))
    lp = (x - 36, by + 14)
    rp = (x + 32 + 12 * paw, by + 12 - 52 * paw)
    d.line([P(x - 26), P(by - 16), P(lp[0]), P(lp[1])], fill=BK, width=P(12))
    d.line([P(x + 26), P(by - 16), P(rp[0]), P(rp[1])], fill=BK, width=P(12))
    circ(d, lp[0], lp[1], 8, BK)
    if br is not None:
        brush(d, rp, (rp[0] + br[0], rp[1] + br[1]), brcol or (245, 235, 215))
    circ(d, rp[0], rp[1], 8, BK)
    hx, hy = x, gy - 104
    for sx in (-1, 1):                                        # oreilles rondes
        circ(d, hx + sx * 30, hy - 22, 11, BK)
        circ(d, hx + sx * 30, hy - 22, 6, (235, 235, 240))
    ell(d, hx, hy, 37, 33, (200, 200, 205))
    ell(d, hx, hy - 1, 35, 31, BW)
    for sx in (-1, 1):                                        # les deux bandes noires
        d.polygon([(P(hx + sx * 5), P(hy - 31)), (P(hx + sx * 17), P(hy - 31)), (P(hx + sx * 21), P(hy + 2)),
                   (P(hx + sx * 15), P(hy + 9)), (P(hx + sx * 8), P(hy + 2))], fill=BK)
        circ(d, hx + sx * 14, hy - 4, 8, BK)
        circ(d, hx + sx * 14, hy - 5, 6, (255, 255, 255))
    eyes(d, hx, hy - 5, 14, 5, mood, t, 0.7)
    if granny:
        for sx in (-1, 1):
            d.ellipse([P(hx + sx * 14 - 10), P(hy - 15), P(hx + sx * 14 + 10), P(hy + 5)], outline=(150, 110, 70),
                      width=P(3))
        d.line([P(hx - 4), P(hy - 6), P(hx + 4), P(hy - 6)], fill=(150, 110, 70), width=P(3))
        flower(d, hx + 30, hy - 30, 6, (255, 150, 190))
    ell(d, hx, hy + 12, 8, 6, BK)
    circ(d, hx - 2, hy + 10, 2, (140, 140, 150))
    mouth(d, hx, hy + 21, mood, talk, 6)
    circ(d, hx - 25, hy + 11, 5, (255, 170, 180))
    circ(d, hx + 25, hy + 11, 5, (255, 170, 180))
    if not granny:                                            # béret rouge de peintre
        ell(d, hx - 6, hy - 31, 32, 11, (175, 45, 55))
        ell(d, hx - 6, hy - 33, 30, 9, BERET)
        circ(d, hx - 4, hy - 43, 4, (175, 45, 55))
        return (hx, hy - 48), rp
    return (hx, hy - 40), rp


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


NPAINT = (120.2, 123.0)                     # Nuno peint en jaune (x de 250 à 790, pinceau à x - 30)
LPAINT = (125.2, 128.2)                     # Lulu peint en vert (x de 130 à 670, pinceau à x + 90)
QPAINT = (130.4, 133.4)                     # Bramble peint en bleu (x de 174 à 714, pinceau à x + 46)
FPAINT = (115.8, 118.4)                     # Flutter peint en rouge


def nuno_state(t):
    """x, gy, mood, lean, run, brush ('try', 'paint' ou None)"""
    x, gy, mood, lean, run, br = NT, GY, "smile", 0.0, 0.0, None
    if t < 11.8:
        x, mood = NX0, "happy"
        gy -= hop(t, 0.9, 0.6, 40) + hop(t, 2.4, 0.6, 40)
    elif t < 12.6:
        x, run, mood = seg(t, 11.8, 12.6, NX0, 420), t, "happy"
    elif t < 13.8:
        x, gy = arc_pos(t, 12.6, 13.8, (420, GY), (BUSHX, GY + 40), 240)
        mood = "happy" if t < 13.3 else "oops"
    elif t < 17.6:
        x, gy, mood = BUSHX, GY + 40, ("oops" if t < 15.6 else "happy")
    elif t < 18.0:
        x, gy = arc_pos(t, 17.6, 18.0, (BUSHX, GY + 40), (BUSHX, GY), 60)
        mood = "happy"
    elif t < 22.0:
        x, mood = BUSHX, "happy"
    elif t < 24.2:
        x, run, mood = seg(t, 22.0, 24.2, BUSHX, NT), t, "happy"
    elif t < 51.7:
        mood = "happy" if t < 31.0 else "smile"
        if 24.8 < t < 26.3:
            mood, lean = "closed", -8 * clamp01((t - 24.8) / 1.2)
        elif 26.3 <= t < 27.3:
            mood, lean = "closed", 10
            x += 6 * math.sin(t * 45)
        if 41.0 < t < 48.6:
            mood = "sad"
        if 49.4 < t:
            mood = "happy"
    elif t < 52.6:
        x, run, mood = seg(t, 51.7, 52.6, NT, 100), t, "happy"
    elif t < 53.0:
        x, mood, br = 100, "happy", "try"
        gy += 6 * math.sin(math.pi * (t - 52.6) / 0.4)
    elif t < 55.6:
        x, run, mood, br = lin(t, 53.0, 55.6, 100, 980), t * 1.4, "happy", "try"
    elif t < 64.6:
        x, br = 980, ("try" if t < 57.4 else None)
        mood = "oops" if t < 57.4 else ("dizzy" if t < 59.6 else "happy")
    elif t < 66.0:
        x, run, mood = seg(t, 64.6, 66.0, 980, NT), t, "happy"
    elif t < 112.0:
        mood = "smile"
        if 69.0 < t < 83.0:
            mood = "happy"
        if 90.0 < t < 91.0:
            mood = "oops"
        elif 91.0 <= t < 97.0:
            mood = "happy"
        elif 98.8 < t < 101.6:
            mood = "sad"
        elif 101.6 <= t:
            mood = "happy"
            gy -= hop(t, 101.9, 0.5, 30) + hop(t, 109.2, 0.5, 26)
    elif t < 114.2:
        x, run, mood = seg(t, 112.0, 114.2, NT, NWAIT), t, "happy"
    elif t < 118.6:
        x, mood = NWAIT, "happy"
    elif t < 119.8:
        x, run, mood = seg(t, 118.6, 119.8, NWAIT, 100), t, "happy"
    elif t < NPAINT[0]:
        x, mood, br = 100, "happy", "paint"
        gy += 6 * math.sin(math.pi * (t - 119.8) / 0.4)
    elif t < NPAINT[1]:
        x, run, mood, br = lin(t, NPAINT[0], NPAINT[1], 250, 790), t, "happy", "paint"
        for tc in (120.7, 121.6, 122.5):
            gy -= hop(t, tc, 0.45, 18)
    elif t < 123.8:
        x, run, mood = seg(t, 123.0, 123.8, 790, NWAIT), t, "happy"
    elif t < 149.4:
        x, mood = NWAIT, "happy"
        if 134.6 < t < 136.4:
            gy -= hop(t, 135.0, 0.5, 26) + hop(t, 135.9, 0.5, 26)
    else:
        x, mood = NWAIT, "happy"
        gy -= dance(t, 0.0, 26)
    return x, gy, mood, lean, run, br


def lulu_state(t):
    """x, gy, mood, lift, lean, walk, pot_tilt (None = pas de pot sur le dos), brush"""
    x, gy, mood, lift, lean, walk, pt, br = LT, GY, "smile", 0.0, 0.0, 0.0, None, False
    if t < 9.0:
        x, mood, lift = LX0, "happy", bounce(t + 0.5, 3, 8)
    elif t < 13.8:
        x, mood = LX0, "smile"
        if t > 11.0:
            lift = -12 * clamp01((t - 11.0) / 0.4)
            mood = "closed" if 12.4 < t < 13.4 else "happy"
    elif t < 22.0:
        x, mood = LX0, ("oops" if t < 15.6 else "happy")
    elif t < 24.2:
        x, walk, mood = seg(t, 22.0, 24.2, LX0, LT), t, "happy"
    elif t < 84.0:
        mood = "smile"
        if t < 27.4:
            mood = "happy" if t < 26.3 else "oops"
        elif 41.0 < t < 48.6:
            mood = "sad"
        elif 55.6 < t < 57.4:
            mood = "oops"
        elif 57.4 <= t < 65.0:
            mood = "happy"
        elif 76.0 < t < 84.0:
            mood = "happy"
    elif t < 85.6:
        x, walk, mood = seg(t, 84.0, 85.6, LT, 95), t, "happy"
    elif t < 86.0:
        x, mood, pt = 95, "happy", 0.0
    elif t < 90.0:
        g = (t - 86.0) / 4.0
        x, walk, mood = lerp(95, 420, g), t * 0.6, "strain"
        pt = (0.08 + 0.4 * g * g) * math.sin(t * 5.5)
    elif t < 96.0:
        x, pt = 420, 0.0
        mood = "oops" if t < 91.8 else "happy"
    elif t < 97.2:
        x, walk, mood, pt = seg(t, 96.0, 97.2, 420, 95), t, "happy", 0.0
    elif t < 97.6:
        x, mood = 95, "happy"
    elif t < 99.0:
        x, walk, mood = seg(t, 97.6, 99.0, 95, LT), t, "smile"
    elif t < 112.4:
        mood = "sad" if 98.8 < t < 101.6 else ("happy" if t >= 101.6 else "smile")
        if 112.4 > t > 111.8:
            lift = hop(t, 112.1, 0.5, 14)
    elif t < 114.6:
        x, walk, mood = seg(t, 112.4, 114.6, LT, LWAIT), t, "happy"
    elif t < 123.2:
        x, mood = LWAIT, "happy"
    elif t < 124.8:
        x, walk, mood = seg(t, 123.2, 124.8, LWAIT, 95), t, "happy"
    elif t < LPAINT[0]:
        x, mood, br, lift = 95, "happy", True, -8 * math.sin(math.pi * (t - 124.8) / 0.4)
    elif t < LPAINT[1]:
        x, walk, mood, br = lin(t, LPAINT[0], LPAINT[1], 130, 670), t * 0.7, "happy", True
    elif t < 129.4:
        x, walk, mood = seg(t, 128.2, 129.4, 670, LWAIT), t, "happy"
    elif t < 149.4:
        x, mood = LWAIT, "happy"
        if 134.6 < t < 136.4:
            lift = hop(t, 135.4, 0.5, 16)
    else:
        x, mood, lift = LWAIT, "happy", dance(t, 0.4, 20)
    return x, gy, mood, lift, lean, walk, pt, br


def socks(t):
    return t >= 90.15


def bramble_state(t):
    """x, gy, mood, paw, run, visible, brush vector, brush colour"""
    x, gy, mood, paw, run = QT, GY, "smile", 0.0, 0.0
    brv, brc = (16, -44), None
    if t < 30.0:
        return 1450, GY, "sad", 0, 0, False, brv, brc
    if t < 32.4:
        x, run, mood = seg(t, 30.0, 32.4, 1400, QT), t, "sad"
    elif t < 51.7:
        mood = "sad"
        if 37.2 < t < 40.6:
            mood = "smile"
        elif 40.6 < t < 43.4:
            paw = clamp01((t - 40.6) / 0.3) * 0.6
            mood = "smile"
        if 49.6 < t:
            mood = "smile"
    elif t < 112.4:
        mood = "smile"
        if 53.0 < t < 55.6:
            mood = "happy"
        elif 55.6 <= t < 57.4:
            mood = "oops"
        elif 57.4 <= t < 64.6:
            mood = "happy"
        elif 68.8 < t < 83.0:
            mood = "happy"
        elif 90.0 < t < 91.0:
            mood = "oops"
        elif 91.0 <= t < 97.0:
            mood = "happy"
        elif 98.8 < t < 101.6:
            mood = "sad"
        elif 101.6 <= t:
            mood = "happy"
            if t < 104.4:
                paw = clamp01((t - 101.6) / 0.3)
            if 110.6 < t < 112.2:
                paw = 0.8
    elif t < 114.4:
        x, run, mood = seg(t, 112.4, 114.4, QT, QWAIT), t, "happy"
    elif t < 128.6:
        x, mood = QWAIT, "happy"
        paw = 0.4 + 0.4 * abs(math.sin(t * 3)) if 118.4 < t < 119.4 or 123.0 < t < 124.0 else 0.0
    elif t < 130.0:
        x, run, mood = seg(t, 128.6, 130.0, QWAIT, 149), t, "happy"
    elif t < QPAINT[0]:
        x, mood = 149, "happy"
        brv = (16, -44 + 70 * math.sin(math.pi * (t - 130.0) / 0.4))
        brc = BLU if t > 130.2 else None
    elif t < QPAINT[1]:
        x, run, mood, brc = lin(t, QPAINT[0], QPAINT[1], 174, 714), t, "happy", BLU
        paw = 0.15
    elif t < 134.6:
        x, run, mood, brc = seg(t, 133.4, 134.6, 714, QWAIT), t, "happy", BLU
    elif t < 142.4:
        x, mood, brc = QWAIT, "happy", BLU
        paw = 0.6 + 0.3 * math.sin(t * 7) if t < 136.4 else 0.0
    elif t < 143.8:
        x, run, mood, brc = seg(t, 142.4, 143.8, QWAIT, 330), t, "happy", BLU
    elif t < 149.4:
        x, mood, brc = 330, "happy", BLU
        if 146.2 < t < 147.8:
            paw = 0.9
    else:
        x, mood, brc = 330, "happy", BLU
        gy -= dance(t, 0.7, 16)
        paw = 0.8
    if t >= QPAINT[0] and brc is None:
        brc = BLU
    return x, gy, mood, paw, run, True, brv, brc


def grandma_state(t):
    if t < 139.0:
        return None
    if t < 142.0:
        return seg(t, 139.0, 142.0, -120, 140), GY, "happy", 0.0, t
    gy = GY - (dance(t, 0.2, 10) if t > 149.4 else 0)
    paw = 0.7 if 144.6 < t < 146.0 else 0.0
    return 140, gy, "happy", paw, 0.0


HOVER = lambda t: (440 + 30 * math.sin(t * 1.2), 260 + 14 * math.sin(t * 2.6))
HOVER_R = lambda t: (1110 + 25 * math.sin(t * 1.2), 240 + 12 * math.sin(t * 2.6))
FLY = 22                                                     # Flutter se pose : pattes à y + 22
DOTS = [(69.2 + k * 0.45, 234 + k * 15) for k in range(12)]  # les petits points rouges de Flutter


def flutter_state(t):
    """(x, y, wing_speed, pattes rouges)"""
    if t < 24.5:
        return None
    if t < 27.0:
        g = (t - 24.5) / 2.5
        a, b = (-60, 200), HOVER(27.0)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16, False
    if t < 29.2:
        return HOVER(t) + (14, False)
    if t < 30.0:
        return toward(t, 29.2, 30.0, HOVER(29.2), (760, 140)) + (18, False)
    if t < 31.8:
        return (760 + 20 * math.sin(t * 2), 140 + 6 * math.sin(t * 4), 14, False)
    if t < 33.0:
        return toward(t, 31.8, 33.0, (760, 140), HOVER(33.0)) + (16, False)
    if t < 66.6:
        return HOVER(t) + (14, False)
    pot_top = (POTX["red"], 646 - 34 - FLY)
    if t < 67.4:
        return toward(t, 66.6, 67.4, HOVER(66.6), pot_top) + (18, False)
    if t < 68.2:
        return pot_top[0], pot_top[1] + 4 * abs(math.sin((t - 67.4) * 8)), 30, True
    y0 = 394 - FLY
    if t < 68.8:
        return toward(t, 68.2, 68.8, pot_top, (DOTS[0][1], y0 - 14)) + (20, True)
    if t < 74.6:
        k = min(11, max(0, int((t - 68.95) / 0.45)))
        tk = DOTS[k][0]
        dx = DOTS[k][1]
        if k < 11 and t > tk + 0.1:
            dx = lerp(DOTS[k][1], DOTS[k + 1][1], clamp01((t - tk - 0.1) / 0.3))
        bob = 14 * (1 - abs(math.sin(math.pi * (t - 69.2 + 0.225) / 0.45)))
        return dx, y0 - bob, 24, True
    if t < 76.0:
        return toward(t, 74.6, 76.0, (DOTS[-1][1], y0 - 14), HOVER(76.0)) + (18, True)
    if t < 114.0:
        return HOVER(t) + (14, False)
    if t < 114.8:
        return toward(t, 114.0, 114.8, HOVER(114.0), pot_top) + (18, False)
    if t < 115.2:
        return pot_top[0], pot_top[1] + 4 * abs(math.sin((t - 114.8) * 8)), 30, True
    if t < FPAINT[0]:
        return toward(t, 115.2, FPAINT[0], pot_top, (FX0, y0)) + (24, True)
    if t < FPAINT[1]:
        return lin(t, FPAINT[0], FPAINT[1], FX0, FX1), y0 + 3 * math.sin(t * 9), 30, True
    if t < 119.4:
        return toward(t, FPAINT[1], 119.4, (FX1, y0), HOVER_R(119.4)) + (18, True)
    if t < 149.4:
        return HOVER_R(t) + (14, False)
    a = (t - 149.4) * 1.3
    return 640 + 260 * math.sin(a), 250 + 50 * math.sin(a * 2), 17, False


# ---------------------------------------------------------------- la peinture
def nuno_tip(t):
    x = nuno_state(t)[0]
    return x - 30


def progress(t):
    """x atteint par la peinture sur chaque planche (rouge, jaune, vert, bleu)."""
    out = []
    for (t0, t1), fn in [(FPAINT, lambda u: flutter_state(u)[0]), (NPAINT, nuno_tip),
                         (LPAINT, lambda u: lulu_state(u)[0] + 90), (QPAINT, lambda u: bramble_state(u)[0] + 46)]:
        if t < t0:
            out.append(FX0 - 10)
        else:
            out.append(min(FX1 + 6, max(FX0 - 6, fn(min(t, t1 - 1e-3)) + (0 if t < t1 else 100))))
    return out


SPLATS = [(260, 452, 9), (330, 470, 7), (410, 505, 10), (470, 444, 8), (545, 560, 9), (610, 455, 11),
          (680, 520, 8), (735, 446, 7)]
GSPLATS = [(180, 672, 10), (300, 690, 8), (520, 676, 12), (690, 700, 9), (850, 682, 10)]
NSPOTS = [("b", -22, -8), ("b", 14, 18), ("b", 38, 0), ("b", -42, 6), ("h", -26, -20), ("h", 25, -26),
          ("b", 0, -24), ("l", -38, 40)]


def splat(d, x, y, r, col):
    circ(d, x, y, r, col)
    for k in range(5):
        a = k * 1.3 + r
        circ(d, x + r * 1.2 * math.cos(a), y + r * 1.1 * math.sin(a), r * 0.35, col)


def paint_layer(d, t):
    # éclaboussures jaunes de Nuno (sous la peinture finale)
    for sx, sy, r in SPLATS:
        ts = 53.0 + 2.6 * (sx - 100) / 880
        if t >= ts:
            splat(d, sx, sy, r * min(1, (t - ts) / 0.15 + 0.3), YEL)
    # les petits points rouges de Flutter
    for tk, xk in DOTS:
        if t >= tk + 0.2:
            circ(d, xk, 394, 4, RED)
    for (y0, y1, col), px in zip(PLANKS, progress(t)):
        if px > FX0 - 6:
            d.rectangle([P(FX0 - 6), P(y0), P(px), P(y1)], fill=col)
            d.line([P(FX0 - 6), P(y0 + 3), P(px), P(y0 + 3)], fill=lerpc(col, (255, 255, 255), 0.35), width=P(3))
            if px < FX1 + 6:
                circ(d, px, (y0 + y1) / 2, (y1 - y0) / 2, col)
    for x in POSTS:                                           # les clous restent visibles
        for y0, y1, _ in PLANKS:
            circ(d, x, (y0 + y1) / 2, 3, (95, 90, 90))


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = BACK.copy()
    d = ImageDraw.Draw(img)
    if t > 149.0:
        rainbow(d, t, 149.0)
    sun(d, t)
    for bx, y, kk, sp in [(300, 150, 0.8, 10), (800, 95, 0.7, 14), (560, 230, 0.6, 12)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk)
    img.paste(FENCE, (0, 0), FENCE)
    d = ImageDraw.Draw(img)
    paint_layer(d, t)

    tops = {}
    nx, ngy, nmood, nlean, nrun, nbr = nuno_state(t)
    lx, lgy, lmood, llift, llean, lwalk, lpt, lbr = lulu_state(t)
    qx, qgy, qmood, qpaw, qrun, qvis, qbrv, qbrc = bramble_state(t)
    gm = grandma_state(t)
    fp = flutter_state(t)

    # ---------------- au sol : pots, flaque verte, éclaboussures, buisson
    for i, (gx, gyy, r) in enumerate(GSPLATS):
        ts = 53.0 + 2.6 * (gx - 100) / 880
        if t >= ts:
            splat(d, gx, gyy, r, YEL)
    if t >= 90.0:
        g = clamp01((t - 90.2) / 0.4)
        if t >= 90.2:
            ell(d, 470, 672, 60 * g, 14 * g, GRN)
            circ(d, 420 - 10 * g, 676, 8 * g, GRN)
            circ(d, 528, 668, 6 * g, GRN)
    green_on_back = lpt is not None
    for name, px in POTX.items():
        if name == "green" and (green_on_back or 85.6 <= t < 97.4):
            continue
        holding = (name == "yellow" and nbr is not None) or (name == "green" and lbr)
        pot(d, px, 646, POTC[name], 0.0, not holding)
    if 97.2 <= t < 97.4:
        pot(d, POTX["green"], 646 - 30 * (1 - (t - 97.2) / 0.2), GRN, 0.0, True)
    bush(d)

    # ---------------- les personnages
    tops["lulu"] = lamb(d, lx, lgy, t, lmood, talking("lulu", t), False, llift, lwalk, llean)
    if socks(t):                                              # chaussettes vertes !
        for i, ox in enumerate((-36, -14, 16, 36)):
            sw = math.sin(lwalk * 13 + i * 1.7) * 7 if lwalk else 0
            ell(d, lx + ox + sw, lgy - 6, 8, 7, GRN)
            ell(d, lx + ox + sw, lgy - 12, 6, 3, (150, 225, 130))
    if lpt is not None:                                       # le pot vert sur le dos de Lulu
        base = (lx - 6, lgy - 80 - llift - 26)
        if t < 86.0:
            g = ease((t - 85.6) / 0.4)
            base = (lerp(POTX["green"], base[0], g), lerp(646, base[1], g))
        pot(d, base[0], base[1], GRN, lpt, True)
    if 89.9 < t < 91.0:
        drops(d, lx + 10, lgy - 140, (t - 89.9) / 1.1, GRN, 12, 160, 4)
    if lbr:
        hx, hy = tops["lulu"]
        hy += 46
        tip = (hx + 40, 512 + 4 * math.sin(t * 10) if t >= LPAINT[0] else 600)
        if t < LPAINT[0]:
            tip = (hx + 40, lerp(520, 600, math.sin(math.pi * clamp01((t - 124.8) / 0.4))))
        brush(d, (hx + 4, hy + 20), tip, GRN if t > 125.0 else (245, 235, 215))

    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    hx, hy = tops["nuno"]
    if 13.8 <= t < 17.6:                                      # Nuno dans le buisson
        bush(d, True)
    if 17.6 <= t < 26.4:                                      # chapeau de pâquerettes
        for i, (dx, dy) in enumerate([(-24, 34), (0, 24), (24, 34), (-12, 44), (12, 46)]):
            flower(d, hx + dx, hy + dy, 7, (255, 255, 255))
    if 26.3 < t < 27.6:
        petal_burst(d, hx, hy + 30, (t - 26.3) / 1.3, 12)
    nsp = 0
    if t >= 53.0:
        nsp = len(NSPOTS) if t >= 55.6 else int(len(NSPOTS) * (t - 53.0) / 2.6)
    if t >= 123.0:
        nsp = len(NSPOTS)
    by = ngy - 64
    nhx, nhy = hx, hy + 72
    for kind, dx, dy in NSPOTS[:nsp]:
        if kind == "h":
            circ(d, nhx + dx, nhy + dy, 6, YEL)
        else:
            circ(d, nx + dx, by + dy, 7, YEL)
    if nbr:
        m = (nhx - 4, nhy + 26)
        if nbr == "try":
            brush(d, m, (nhx - 52, nhy + 6), YEL if t > 52.8 else (245, 235, 215))
        else:
            ty = 452 + 3 * math.sin(t * 12) if t >= NPAINT[0] else nhy + 70
            brush(d, m, (nhx - 30, ty), YEL if t > 120.0 else (245, 235, 215))
    if 53.0 < t < 55.8:                                       # gouttes de peinture qui volent
        for i in range(6):
            u = ((t - 53.0) * 3 + i * 0.17) % 1
            circ(d, nhx - 52 - 90 * u, nhy + 6 - 60 * math.sin(math.pi * u) + 80 * u * u, 6 * (1 - u) + 2, YEL)

    if qvis:
        tops["bramble"], qp = badger(d, qx, qgy, t, qmood, talking("bramble", t), qpaw, qrun, False, qbrv, qbrc)
    if gm:
        gx_, ggy, gmood, gpaw, grun = gm
        tops["grandma"], _ = badger(d, gx_, ggy, t, gmood, talking("grandma", t), gpaw, grun, True)

    # ---------------- Flutter
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
        if fp[3]:
            for sx in (-1, 1):
                circ(d, fp[0] + sx * 5, fp[1] + 22, 4, RED)

    # ---------------- effets
    if 13.8 < t < 15.0:
        petal_burst(d, BUSHX, 600, (t - 13.8) / 1.2, 14)
    if 29.2 < t < 30.4 and fp:
        splash_stars(d, fp[0], fp[1], (t - 29.2) / 1.2, 6, 26)
    if 56.0 < t < 59.6:                                       # Nuno a le tournis
        for i in range(3):
            aa = t * 5 + i * 2.1
            star(d, hx + 40 * math.cos(aa), hy + 6 + 10 * math.sin(aa), 8, t * 3, (255, 220, 60))
    if 101.6 < t < 102.8 and "bramble" in tops:
        splash_stars(d, tops["bramble"][0], tops["bramble"][1] - 6, (t - 101.6) / 1.2, 8, 30)
    for tf, y in ((118.4, 394), (123.0, 452), (128.2, 510), (133.4, 568)):
        if tf < t < tf + 1.0:
            splash_stars(d, FX1, y, (t - tf) / 1.0, 6, 20)
    if 134.6 < t < 136.2:
        for i, x in enumerate((300, 490, 680)):
            splash_stars(d, x, 480, (t - 134.6 - i * 0.15) / 1.4, 8, 40,
                         [RED, YEL, BLU][i])
    if t > 149.4:
        for i in range(18):
            r = random.Random(i * 13 + 5)
            x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.5 + i)) % 1280
            y = (r.uniform(-100, 600) + (t - 149.4) * r.uniform(60, 110)) % 700 - 40
            star(d, x, y, r.uniform(6, 9), t * 2 + i,
                 [(255, 120, 170), (255, 220, 60), (120, 190, 255), (170, 230, 140)][i % 4])

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "bramble", "grandma", "flutter"):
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
