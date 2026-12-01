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
        if mood in ("closed", "happy", "strain") or blink:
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


# ---------------------------------------------------------------- monde : la mare aux nénuphars, matin de pluie
LX0, NX0, BX0 = 200, 430, 640              # places de Lulu, Nuno et Bo
PCX, PCY, PRX, PRY = 960, 598, 320, 44     # la mare (derrière les personnages)
BOATX, BOATY = 1010, 590                   # le petit bateau coincé sur le nénuphar
G1, G2, G3 = (110, 190, 80), (125, 205, 90), (150, 220, 110)
WATER, WATERD, WATERL = (90, 175, 235), (70, 150, 215), (170, 220, 250)
STICK_L = 200


def sky(d, top, bot):
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))


def mountains(d, rainy):
    cols = [((150, 130, 200), 560), ((170, 150, 215), 575)]
    if rainy:
        cols = [((130, 125, 160), 560), ((150, 145, 175), 575)]
    for row, (col, base) in enumerate(cols):
        peaks = [(80, 300), (390, 275), (720, 310), (1010, 265), (1260, 320)] if row == 0 else \
                [(230, 390), (560, 380), (870, 395), (1150, 385)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            k = 0.38
            snow = (235, 235, 248) if not rainy else (210, 212, 225)
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=snow)
            for j in range(-2, 3):
                circ(d, px + j * wv * k * 0.4, py + (base - py) * k, wv * k * 0.22, snow)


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


def lily(d, x, y, rx, ry, flowerc=None):
    ell(d, x, y + 2, rx, ry, (50, 130, 70))
    ell(d, x, y, rx, ry, (80, 170, 90))
    d.polygon([(P(x), P(y)), (P(x + rx), P(y - ry * 0.35)), (P(x + rx), P(y + ry * 0.35))], fill=WATER)
    if flowerc:
        for k in range(6):
            a = k * math.pi / 3
            ell(d, x - rx * 0.35 + 9 * math.cos(a), y - 6 + 5 * math.sin(a), 7, 5, flowerc)
        circ(d, x - rx * 0.35, y - 7, 4, (255, 215, 60))


def cattail(d, x, y, h):
    d.line([P(x), P(y), P(x + 4), P(y - h)], fill=(70, 140, 70), width=P(4))
    ell(d, x + 4, y - h + 18, 7, 18, (130, 85, 50))
    d.line([P(x - 2), P(y), P(x - 22), P(y - h * 0.6)], fill=(90, 160, 80), width=P(5))
    d.line([P(x + 2), P(y), P(x + 20), P(y - h * 0.55)], fill=(90, 160, 80), width=P(5))


def make_back(rainy):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    if rainy:
        sky(d, (125, 140, 165), (190, 200, 215))
    else:
        sky(d, (110, 185, 245), (215, 238, 252))
    mountains(d, rainy)
    gc = (lambda c: lerpc(c, (110, 125, 120), 0.35)) if rainy else (lambda c: c)
    for x, hh in [(40, 120), (300, 140), (365, 110), (560, 125), (1230, 135)]:
        pine(d, x, 556, hh, gc((55, 130, 85)))
    d.rectangle([0, P(548), int(W * S), int(H * S)], fill=gc(G1))
    for i in range(5):
        d.rectangle([0, P(560 + i * 34), int(W * S), int(H * S)], fill=gc(lerpc(G2, G3, i / 4)))
    # la mare
    ell(d, PCX, PCY + 3, PRX + 8, PRY + 6, gc((95, 150, 85)))
    ell(d, PCX, PCY, PRX, PRY, gc(WATERD))
    ell(d, PCX, PCY - 2, PRX - 8, PRY - 5, gc(WATER))
    for x, y, w in [(760, 590, 50), (870, 612, 70), (1150, 604, 60), (1060, 576, 40)]:
        d.line([P(x), P(y), P(x + w), P(y)], fill=gc(WATERL), width=P(3))
    for x, y, rx, ry, fc in [(800, 616, 30, 10, None), (1160, 582, 34, 11, (255, 180, 210)),
                             (900, 574, 24, 8, None), (1230, 612, 28, 9, None)]:
        lily(d, x, y, rx, ry, fc)
    lily(d, BOATX, BOATY + 6, 46, 13)            # le grand nénuphar sous le bateau
    for x, h in [(655, 90), (690, 120), (1255, 110)]:
        cattail(d, x, 596, h)
    rng = random.Random(4)
    for _ in range(22):
        x, y = rng.uniform(0, 1280), rng.uniform(650, 715)
        flower(d, x, y, rng.uniform(5, 8), gc(rng.choice([(255, 255, 255), (255, 170, 200), (200, 160, 245)])))
    for _ in range(26):
        x, y = rng.uniform(0, 1280), rng.uniform(648, 716)
        d.line([P(x), P(y), P(x - 4), P(y - 12)], fill=gc((80, 160, 70)), width=P(3))
        d.line([P(x), P(y), P(x + 5), P(y - 10)], fill=gc((80, 160, 70)), width=P(3))
    for x, y in [(315, 668), (570, 690)]:        # les flaques
        ell(d, x, y, 70, 14, gc(WATERD))
        ell(d, x, y - 1, 64, 11, gc(WATER))
        d.line([P(x - 30), P(y - 3), P(x), P(y - 3)], fill=gc(WATERL), width=P(3))
    return img


BACK = make_back(False)
BACK_RAIN = make_back(True)


def rain_amount(t):
    return 1 - ease((t - 17.6) / 2.6)


def rain(d, t, a):
    n = int(80 * a)
    for i in range(n):
        r = random.Random(i * 17 + 3)
        x = (r.uniform(0, 1400) + t * 70) % 1400 - 60
        y = (r.uniform(0, 760) + t * r.uniform(800, 1000)) % 760 - 40
        d.line([P(x), P(y), P(x + 5), P(y + 26)], fill=(200, 215, 245), width=P(3))
    for i in range(int(10 * a)):                 # petits ronds dans l'eau
        r = random.Random(i * 5 + 1)
        u = (t * 1.3 + r.uniform(0, 1)) % 1
        if r.random() < 0.6:
            x, y = PCX + r.uniform(-250, 250), PCY + r.uniform(-25, 25)
        else:
            x, y = r.choice([(315, 668), (570, 690)])
            x += r.uniform(-40, 40)
        d.ellipse([P(x - 14 * u - 2), P(y - 4 * u - 1), P(x + 14 * u + 2), P(y + 4 * u + 1)],
                  outline=WATERL, width=P(2))


def grey_cloud(d, x, y, k, col):
    for dx, dy, r in [(-60, 8, 38), (-15, -18, 50), (40, -8, 44), (80, 12, 32)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 95 * k), P(y), P(x + 110 * k), P(y + 42 * k)], radius=P(20 * k), fill=col)


def rain_clouds(d, t):
    go = ease((t - 17.6) / 4.0)
    col = lerpc((150, 155, 175), (240, 245, 252), go)
    for x, y, k in [(120, 110, 1.4), (470, 80, 1.2), (820, 120, 1.3), (1150, 85, 1.2)]:
        grey_cloud(d, x + 1500 * go + 12 * math.sin(t * 0.5 + x), y, k, col)


def rainbow(d, t, t0):
    g = ease((t - t0) / 2.2)
    if g <= 0:
        return
    cols = [(255, 90, 90), (255, 160, 60), (255, 225, 70), (110, 200, 100), (90, 160, 240), (150, 110, 220)]
    for i, c in enumerate(cols):
        r = 410 - i * 16
        d.arc([P(1010 - r), P(PCY - r), P(1010 + r), P(PCY + r)], 180, 180 + 180 * g, fill=c, width=P(17))


def splash(d, cx, cy, g, n=10, seed=1, size=1.0):
    if not (0 <= g <= 1):
        return
    for i in range(n):
        r = random.Random(i + seed * 40)
        a = r.uniform(math.pi * 1.1, math.pi * 1.9)
        sp = r.uniform(80, 180) * size
        x = cx + sp * g * math.cos(a)
        y = cy + sp * g * math.sin(a) + 220 * g * g
        circ(d, x, y, 7 * (1 - 0.5 * g), (130, 200, 255) if i % 2 else (210, 235, 255))


def shake_drops(d, cx, cy, g):
    if not (0 <= g <= 1):
        return
    for i in range(16):
        a = i * 2 * math.pi / 16 + 0.2
        rr = 60 + 260 * g
        circ(d, cx + rr * math.cos(a), cy + rr * 0.6 * math.sin(a) + 120 * g * g, 6, (130, 200, 255))


def wind_puffs(d, x0, y0, x1, t, t0, n=4, big=1.0):
    for j in range(n):
        u = ((t - t0) * 1.4 + j / n) % 1
        x = lerp(x0, x1, u)
        y = y0 + 22 * math.sin(u * 6 + j) + (j - n / 2) * 10 * big
        w = 40 * big
        d.arc([P(x - w), P(y - 10), P(x + w), P(y + 10)], 200, 340, fill=(255, 255, 255), width=P(4))
        d.line([P(x - w - 30), P(y - 2), P(x - w + 10), P(y - 2)], fill=(235, 245, 255), width=P(3))


def boat(d, x, y, k=1.0, sail=(110, 190, 80), spin=0.0, tilt=0.0):
    """Petit bateau en écorce avec une voile-feuille. (x, y) = ligne de flottaison."""
    w = math.cos(spin)
    aw = max(0.35, abs(w))
    d.polygon([(P(x - 44 * k * aw), P(y - 18 * k)), (P(x + 44 * k * aw), P(y - 18 * k)),
               (P(x + 30 * k * aw), P(y + 4 * k)), (P(x - 30 * k * aw), P(y + 4 * k))], fill=(130, 85, 50))
    d.line([P(x - 40 * k * aw), P(y - 16 * k), P(x + 40 * k * aw), P(y - 16 * k)], fill=(170, 120, 75),
           width=max(1, P(4 * k)))
    d.line([P(x - 26 * k * aw), P(y - 6 * k), P(x + 26 * k * aw), P(y - 6 * k)], fill=(105, 68, 40),
           width=max(1, P(2 * k)))
    mx = x + tilt * 0.3
    top = (mx + tilt, y - 78 * k)
    d.line([P(mx), P(y - 16 * k), P(top[0]), P(top[1])], fill=(105, 68, 40), width=max(1, P(4 * k)))
    sw = 40 * k * w
    darker = tuple(max(0, c - 40) for c in sail)
    d.polygon([(P(top[0] + 2 * (1 if w >= 0 else -1)), P(top[1] + 4 * k)),
               (P(top[0] + sw), P(y - 26 * k)), (P(mx + 2), P(y - 22 * k))], fill=sail)
    d.line([P(top[0] + 2), P(top[1] + 6 * k), P(mx + sw * 0.6), P(y - 26 * k)], fill=darker,
           width=max(1, P(2 * k)))
    circ(d, top[0], top[1], 4 * k, (255, 90, 90))           # petit fanion rond
    return top


def stick(d, x0, y0, x1, y1):
    d.line([P(x0), P(y0), P(x1), P(y1)], fill=(120, 80, 45), width=P(8))
    mx, my = lerp(x0, x1, 0.55), lerp(y0, y1, 0.55)
    d.line([P(mx), P(my), P(mx + 10), P(my - 22)], fill=(120, 80, 45), width=P(4))
    ell(d, mx + 12, my - 26, 9, 6, (110, 190, 80))


def water_front(d, x, y):
    ell(d, x, y, 100, 26, WATERD)
    ell(d, x, y - 2, 94, 22, WATER)
    d.line([P(x - 50), P(y - 4), P(x - 10), P(y - 4)], fill=WATERL, width=P(3))
    d.line([P(x + 20), P(y + 4), P(x + 55), P(y + 4)], fill=WATERL, width=P(3))


def dizzy_stars(d, x, y, t):
    for k in range(3):
        a = t * 5 + k * 2.1
        star(d, x + 40 * math.cos(a), y + 10 * math.sin(a), 9, a, (255, 220, 60))


def confetti(d, t, t0, n=40):
    cols = [(255, 120, 170), (255, 200, 60), (120, 200, 255), (170, 130, 240), (120, 220, 150), (255, 255, 255)]
    for i in range(n):
        r = random.Random(i * 31 + 7)
        ts = t0 + r.uniform(0, 3)
        if t < ts:
            continue
        a = t - ts
        ang = r.uniform(0, 2 * math.pi) + a * 0.8
        rad = 120 + r.uniform(0, 380) + 20 * math.sin(a * 2 + i)
        x = 640 + rad * math.cos(ang) * 1.3
        y = 330 + rad * 0.5 * math.sin(ang) - 60
        if i % 3 == 0:
            star(d, x, y, 9, a * 3 + i, cols[i % 6])
        else:
            ell(d, x, y, 7 * abs(math.cos(a * 4 + i)) + 2, 5, cols[i % 6])


# ---------------------------------------------------------------- l'invité : Bo le petit castor
BV, BVD, BBELLY = (165, 105, 60), (125, 78, 45), (240, 210, 165)
TAIL, TAILD = (100, 72, 62), (78, 55, 48)
HAT, HATD = (255, 205, 60), (220, 165, 35)


def beaver(d, x, gy, t, mood="smile", talk=0.0, hop=0.0, lean=0.0, walk=0.0, hold=False):
    """Bo le petit castor (de face), chapeau de pluie jaune. Renvoie le haut de la tête."""
    gy = gy - hop
    # grosse queue plate (derrière, vers la droite)
    tw = 6 * math.sin(t * 3)
    ell(d, x + 52, gy - 22 + tw * 0.3, 42, 17, TAILD)
    ell(d, x + 52, gy - 24 + tw * 0.3, 39, 14, TAIL)
    for j in (-20, -4, 12, 28):
        d.line([P(x + 52 + j), P(gy - 34), P(x + 52 + j + 8), P(gy - 13)], fill=TAILD, width=P(2))
    for sx in (-1, 1):                                       # pieds
        st = math.sin(walk * 12 + sx) * 5 if walk else 0
        ell(d, x + sx * 22, gy - 7 - max(0, st * sx), 17, 8, BVD)
    ell(d, x, gy - 50, 44, 46, BVD)
    ell(d, x, gy - 52, 41, 43, BV)
    ell(d, x, gy - 44, 27, 30, BBELLY)
    hx, hy = x + lean, gy - 122
    for sx in (-1, 1):                                       # oreilles rondes
        circ(d, hx + sx * 34, hy - 14, 10, BVD)
        circ(d, hx + sx * 34, hy - 14, 5, (215, 150, 120))
    circ(d, hx, hy, 38, BVD)
    circ(d, hx, hy, 35, BV)
    ell(d, hx, hy + 13, 23, 16, BBELLY)
    eyes(d, hx, hy - 6, 14, 6, mood, t, 0.4)
    ell(d, hx, hy + 5, 9, 6, (70, 45, 35))
    circ(d, hx - 3, hy + 3, 2, (150, 120, 110))
    mouth(d, hx, hy + 18, mood, talk, 7)
    d.rectangle([P(hx - 6), P(hy + 21 + 6 * talk), P(hx + 6), P(hy + 31 + 6 * talk)], fill=(255, 255, 255))
    d.line([P(hx), P(hy + 21 + 6 * talk), P(hx), P(hy + 31 + 6 * talk)], fill=(200, 190, 190), width=P(2))
    circ(d, hx - 24, hy + 9, 5, (235, 140, 140))
    circ(d, hx + 24, hy + 9, 5, (235, 140, 140))
    # chapeau de pluie jaune
    ell(d, hx, hy - 32, 28, 20, HATD)
    ell(d, hx - 2, hy - 34, 25, 17, HAT)
    ell(d, hx, hy - 23, 46, 9, HATD)
    ell(d, hx, hy - 25, 44, 7, HAT)
    if hold:
        boat(d, x, gy - 20, 0.6)
    for sx in (-1, 1):                                       # petites pattes
        sw = math.sin(walk * 12 + sx * 1.5) * 6 if walk else 0
        if hold:
            ell(d, x + sx * 26, gy - 56, 11, 10, BVD)
        else:
            ell(d, x + sx * 42, gy - 58 + sw, 12, 15, BVD)
    return hx, hy - 54


# ---------------------------------------------------------------- états des personnages
def nuno_state(t):
    """nx, gy, mood, lean, run, wet, stick ('mouth' / 'reach' / None), inwater"""
    nx, gy, mood, lean, run, wet, stk, inw = NX0, GY, "smile", 0.0, 0.0, 0.0, None, False
    if t < 9.4:                                          # petits sauts sous la pluie
        mood = "happy"
        if 0.6 < t < 4.0:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.2)) * 40
        elif t > 4.0:
            gy -= bounce(t, 3, 6)
    elif t < 13.6:
        mood = "happy"
    elif t < 14.4:                                       # hop ! dans la flaque
        g = (t - 13.6) / 0.8
        nx = lerp(NX0, 340, g)
        gy = GY + 6 - 110 * math.sin(math.pi * g)
        mood, run = "happy", t
    elif t < 16.0:
        nx, mood = 340, "happy"
    elif t < 16.8:
        g = (t - 16.0) / 0.8
        nx, mood, run = lerp(340, NX0, ease(g)), "happy", t
    elif t < 18.2:
        mood = "happy"
    elif t < 20.0:
        mood, wet = "oops" if t < 18.4 else "happy", 1.0
    elif t < 27.6:
        mood = "happy"
        wet = 1 - clamp01((t - 20.0) / 2.0)
    elif t < 34.6:
        mood = "smile"
    elif t < 39.0:
        mood = "smile"
    elif t < 48.2:
        mood = "sad" if t > 42 else "smile"
    elif t < 49.8:
        mood = "happy"
        gy -= bounce(t, 7, 12)
    elif t < 50.8:                                       # il va chercher le bâton
        nx, mood, run = lerp(NX0, 560, ease((t - 49.8) / 1.0)), "happy", t
    elif t < 53.2:                                       # il l'apporte au bord de la mare
        nx, mood, run, stk = lerp(560, 780, ease((t - 50.8) / 2.4)), "happy", t, "mouth"
    elif t < 57.0:                                       # il tend le bâton
        nx, mood, stk = 780, "strain", "reach"
        lean = 15 + 6 * math.sin(t * 3)
    elif t < 57.8:                                       # ça vacille...
        nx, mood, stk = 780, "oops", "reach"
        lean = 15 + 18 * math.sin(t * 20)
    elif t < 58.6:                                       # ... plouf dans la mare
        g = (t - 57.8) / 0.8
        nx = lerp(780, 880, g)
        gy = lerp(GY, 626, g) - 80 * math.sin(math.pi * g)
        mood, stk = "oops", "mouth"
        inw = g > 0.7
    elif t < 63.4:
        nx, gy, inw, wet, stk = 880, 626, True, 1.0, "mouth"
        mood = "oops" if t < 60.0 else "smile" if t < 62.0 else "happy"
    elif t < 64.4:                                       # il sort de l'eau
        g = (t - 63.4) / 1.0
        nx = lerp(880, 720, g)
        gy = lerp(626, GY, g) - 90 * math.sin(math.pi * g)
        mood, wet = "happy", 1.0
    elif t < 66.4:
        nx, mood, run, wet = lerp(720, 330, ease((t - 64.4) / 2.0)), "happy", t, 1.0
    elif t < 67.8:                                       # il se secoue
        nx, mood = 330 + 7 * math.sin(t * 45), "closed"
        wet = 1 - clamp01((t - 66.6) / 1.0)
    elif t < 102.8:
        nx = 330
        mood = "happy" if t < 70 else "smile"
        if 79 < t < 83:
            mood = "happy"
        if 92.4 < t < 99.0:
            mood = "sad" if t > 95.8 else "smile"
        if 99.0 < t:
            mood = "happy"
    elif t < 106.4:                                      # il va reprendre le bâton
        g = (t - 102.8) / 3.6
        nx, mood, run = lerp(330, 800, ease(g)), "happy", t
        stk = "mouth" if nx > 700 else None
    elif t < 108.2:
        nx, mood, stk = 800, "happy", "mouth"
    elif t < 111.4:                                      # il se penche loin, loin
        nx, mood, stk = 800, "strain", "reach"
        lean = lerp(10, 48, ease((t - 108.2) / 2.6))
    elif t < 112.0:
        nx, mood, stk, lean = 800, "happy", "hook", 48
    elif t < 116.4:                                      # on tire !
        g = ease((t - 112.0) / 4.4)
        nx, mood, stk, lean = lerp(800, 750, g), "strain", "hook", lerp(48, 20, g)
    elif t < 117.0:
        nx, mood = 750, "happy"
    elif t < 119.0:
        nx, mood, run = lerp(750, 530, ease((t - 117.0) / 2.0)), "happy", t
    elif t < 136.6:
        nx, mood = 530, "happy"
    else:
        nx, mood = 530, "happy"
        gy -= bounce(t, 6, 22)
        lean = 12 * math.sin(t * 4)
    return nx, gy, mood, lean, run, wet, stk, inw


def lulu_state(t):
    """lx, gy, mood, lift, walk, blowing"""
    lx, gy, mood, lift, walk, blow = LX0, GY, "happy", 0.0, 0.0, False
    if t < 9.4:
        lift = bounce(t + 0.5, 3, 8)
    elif t < 14.4:
        mood = "happy"
    elif t < 15.4:
        mood = "oops"
    elif t < 17.4:
        mood = "happy"
    elif t < 18.2:                                       # à elle de sauter dans la flaque
        g = (t - 17.4) / 0.8
        lx = lerp(LX0, 262, g)
        gy = GY - 90 * math.sin(math.pi * g)
    elif t < 20.0:
        lx = 262
    elif t < 21.0:
        lx = lerp(262, LX0, ease(t - 20.0))
        walk = t
    elif t < 31.0:
        mood = "happy" if t < 28 else "smile"
    elif t < 46.8:
        mood = "smile" if t < 42 else "sad"
    elif t < 57.8:
        mood = "smile" if t > 48 else "happy"
    elif t < 62.0:
        mood = "oops"
    elif t < 67.6:
        mood = "happy"
    elif t < 69.0:
        mood = "oops"
    elif t < 76.4:
        mood = "smile"
    elif t < 83.0:
        mood = "oops" if t < 80.4 else "happy"
    elif t < 84.0:
        mood = "happy"
    elif t < 87.4:                                       # elle s'avance au bord de la mare
        lx, walk, mood = lerp(LX0, 770, ease((t - 84.0) / 3.4)), t, "happy"
    elif t < 89.3:
        lx, mood = 770, "smile"
    elif t < 91.8:                                       # Fooo !
        lx, mood, blow = 770, "smile", True
        lift = 4
    elif t < 99.0:
        lx = 770
        mood = "oops" if t < 93.6 else "smile" if t < 96.0 else "sad"
    elif t < 102.8:
        lx, mood = 770, "happy"
    elif t < 106.0:
        lx, walk, mood = lerp(770, 530, ease((t - 102.8) / 3.2)), t, "happy"
    elif t < 112.0:
        lx, mood = 530, "happy" if t < 108.2 else "strain"
    elif t < 116.4:
        lx, mood = lerp(530, 480, ease((t - 112.0) / 4.4)), "strain"
    elif t < 117.0:
        lx, mood = 480, "happy"
    elif t < 119.0:
        lx, walk, mood = lerp(480, 300, ease((t - 117.0) / 2.0)), t, "happy"
    else:
        lx, mood = 300, "happy"
        if t > 137.6:
            lift = bounce(t + 0.3, 6, 16)
    return lx, gy, mood, lift, walk, blow


def bo_state(t):
    """x, gy, mood, hop, lean, walk, hold"""
    if t < 26.8:
        return None
    bx, gy, mood, hop, lean, walk, hold = BX0, GY, "sad", 0.0, 0.0, 0.0, False
    if t < 31.4:                                         # il arrive le long de la mare, tout triste
        bx, walk = lerp(1400, BX0, ease((t - 26.8) / 4.6) * 0.4 + 0.6 * clamp01((t - 26.8) / 4.6)), t * 0.6
    elif t < 34.4:
        mood = "sad"
    elif t < 40.6:
        mood = "smile"
    elif t < 46.6:
        mood = "smile" if t < 42.6 else "sad"
    elif t < 49.6:
        mood = "sad" if t < 48.4 else "happy"
    elif t < 57.8:
        mood = "smile"
    elif t < 63.0:
        mood = "oops"
    elif t < 66.0:
        mood = "happy"
        hop = bounce(t, 8, 8) if t < 65.6 else 0
    elif t < 76.4:
        mood = "smile" if t < 72 else "happy"
    elif t < 83.4:
        mood = "oops" if t < 80.0 else "happy"
        hop = bounce(t, 8, 8) if 81.8 < t < 82.8 else 0
    elif t < 92.4:
        mood = "happy" if t > 90.6 else "smile"
    elif t < 99.0:
        mood = "oops" if t < 95.8 else "sad"
    elif t < 102.8:
        mood = "happy"
        hop = bounce(t, 7, 10) if t < 100.4 else 0
    elif t < 106.0:
        bx, walk, mood = lerp(BX0, 690, ease((t - 102.8) / 3.2)), t, "happy"
    elif t < 112.0:
        bx, mood = 690, "happy" if t < 108.2 else "strain"
    elif t < 116.4:
        bx, mood = lerp(690, 640, ease((t - 112.0) / 4.4)), "strain"
    elif t < 117.4:
        bx, mood = 640, "happy"
        hop = bounce(t, 8, 10)
    elif t < 119.4:
        bx, walk, mood = lerp(640, 870, ease((t - 117.4) / 2.0)), t, "happy"
    else:
        bx, mood, hold = 870, "happy" if t < 119.6 or t > 121.6 else "closed", True
        if 121.8 < t < 122.0:
            pass
        if t > 137.6:
            hop = bounce(t, 6, 14)
        lean = 6 * math.sin(t * 2) if t > 140 else 0
    return bx, gy, mood, hop, lean, walk, hold


def boat_state(t):
    """x, y, spin, tilt — ou None quand Bo le tient."""
    x, y, spin, tilt = BOATX, BOATY, 0.0, 0.0
    bob = 2 * math.sin(t * 2.2)
    if t < 72.5:
        tilt = 4 * math.sin(t * 1.5)
    elif t < 79.0:                                       # Flutter tire : il tourne, tourne
        spin = 2 * math.pi * 3 * ease((t - 72.5) / 6.5)
    elif t < 89.4:
        tilt = 4 * math.sin(t * 1.5)
    elif t < 92.4:                                       # le souffle de Lulu : il bouge à peine
        tilt = 12 * math.sin((t - 89.4) * 7) * min(1, (92.4 - t))
        x += 6 * math.sin((t - 89.4) * 5)
    elif t < 112.0:
        tilt = 4 * math.sin(t * 1.5)
    elif t < 116.4:                                      # on tire le bateau vers le bord
        g = ease((t - 112.0) / 4.4)
        x, y = lerp(BOATX, 880, g), lerp(BOATY, 626, g)
        tilt = -8 * math.sin(math.pi * g)
    elif t < 119.4:
        x, y = 880, 626
        tilt = 5 * math.sin(t * 3)
    else:
        return None
    return x, y + bob, spin, tilt


def gift_boats(d, t):
    if t < 128.0:
        return
    for i, (x0, y0, c) in enumerate([(1010, 586, (70, 140, 230)), (1120, 612, (175, 110, 230)),
                                     (1205, 582, (255, 150, 50))]):
        g = back((t - 128.0 - i * 0.25) / 0.5)
        if g <= 0:
            continue
        x = x0 - 60 * clamp01((t - 134.0) / 12.0) * (1 + i * 0.3) + 8 * math.sin(t * 1.3 + i)
        boat(d, x, y0 + 2 * math.sin(t * 2 + i), 0.65 * g, c, 0, 4 * math.sin(t * 1.6 + i))
    if t < 129.0:
        for i, x0 in enumerate([1010, 1120, 1205]):
            splash_stars(d, x0, 560, (t - 128.0 - i * 0.2) / 1.0, 6, 20)


def flutter_pos(t, ntop, mast):
    """Position de Flutter (ou None), vitesse des ailes."""
    hover = (560 + 40 * math.sin(t * 1.2), 300 + 15 * math.sin(t * 2.6))
    sp = 14
    if t < 22.4:
        return None, sp
    if t < 25.0:
        g = ease((t - 22.4) / 2.6)
        p = (lerp(-60, hover[0], g), lerp(200, hover[1], g) + 30 * math.sin(g * 7))
    elif t < 70.0:
        p = hover
    elif t < 72.5:                                       # elle vole jusqu'au bateau
        g = ease((t - 70.0) / 2.5)
        tgt = (mast[0] + 4, mast[1] - 20)
        p = (lerp(hover[0], tgt[0], g), lerp(hover[1], tgt[1], g) - 80 * math.sin(math.pi * g))
    elif t < 79.0:                                       # elle tire (le bateau tourne)
        p = (mast[0] + 4, mast[1] - 20 - 6 * abs(math.sin(t * 6)))
        sp = 22
    elif t < 80.6:                                       # étourdie
        g = (t - 79.0) / 1.6
        p = (mast[0] + 50 * math.sin(g * 9), mast[1] - 60 - 60 * g + 10 * math.cos(g * 9))
    elif t < 83.0:
        g = ease((t - 80.6) / 2.4)
        p = (lerp(mast[0], hover[0], g), lerp(mast[1] - 120, hover[1], g))
    elif t < 103.0:
        p = hover
    elif t < 105.0:                                      # elle va guider au-dessus du bateau
        g = ease((t - 103.0) / 2.0)
        p = (lerp(hover[0], 1010, g), lerp(hover[1], 380, g))
    elif t < 112.0:
        p = (1010 + 20 * math.sin(t * 2), 380 + 10 * math.sin(t * 3))
    elif t < 116.4:
        p = (mast[0] + 30 * math.sin(t * 2), mast[1] - 120 + 10 * math.sin(t * 3))
    elif t < 129.0:
        p = (960 + 30 * math.sin(t * 1.4), 330 + 12 * math.sin(t * 2.6))
    else:                                                # danse en huit sous l'arc-en-ciel
        a = (t - 129.0) * 1.3
        g = ease((t - 129.0) / 1.5)
        p = (lerp(960, 820 + 200 * math.sin(a), g), lerp(330, 300 + 50 * math.sin(2 * a), g))
    return p, sp


def scene(t, with_sun=True):
    ra = rain_amount(t)
    if ra >= 0.999:
        img = BACK_RAIN.copy()
    elif ra <= 0.001:
        img = BACK.copy()
    else:
        img = Image.blend(BACK, BACK_RAIN, ra)
    d = ImageDraw.Draw(img)
    if t > 17.0:
        sun(d, t)
    if t > 132.6:
        rainbow(d, t, 132.6)
    for base, y, k, sp in [(300, 150, 0.8, 10), (900, 210, 0.7, 14)]:
        if t > 19.0:
            plain_cloud(d, (base + t * sp) % 1580 - 150, y, k)
    if t < 22.0:
        rain_clouds(d, t)

    # ---------------- le petit bateau et la flottille cadeau
    bs = boat_state(t)
    mast = (BOATX, BOATY - 78)
    if bs:
        mast = boat(d, bs[0], bs[1], 1.0, (110, 190, 80), bs[2], bs[3])
    gift_boats(d, t)

    # ---------------- le bâton posé dans l'herbe
    if t < 50.8:
        stick(d, 470, 660, 650, 652)
    elif 64.0 <= t < 105.6:
        stick(d, 640, 664, 820, 656)

    # ---------------- Lulu
    lx, lgy, lmood, llift, lwalk, lblow = lulu_state(t)
    ltop = lamb(d, lx, lgy - (bounce(t, 9, 5) if lwalk else 0), t, lmood, talking("lulu", t), False, llift,
                lwalk, 0.0)
    if lblow:
        wind_puffs(d, ltop[0] + 40, ltop[1] + 60, BOATX - 40, t, 89.4, 3, 0.8)

    # ---------------- Bo
    bst = bo_state(t)
    btop = None
    if bst:
        bx, bgy, bmood, bhop, blean, bwalk, bhold = bst
        btop = beaver(d, bx, bgy - (bounce(t, 8, 4) if bwalk else 0), t, bmood, talking("bo", t), bhop, blean,
                      bwalk, bhold)

    # ---------------- Nuno
    nx, ngy, nmood, nlean, nrun, nwet, nstk, ninw = nuno_state(t)
    ntop = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, nwet, nrun)
    if ninw:
        water_front(d, nx, 620)
    if nstk:
        mx, my = ntop[0], ntop[1] + 96                       # la bouche de Nuno
        if nstk == "mouth":
            stick(d, mx - 70, my + 4, mx + 110, my - 4)
        else:
            tx, ty = mast[0] - 4, mast[1] + 30
            a = math.atan2(ty - my, tx - mx)
            dist = math.hypot(tx - mx, ty - my)
            L = STICK_L if nstk == "reach" else dist
            L = min(L, dist) if nstk == "hook" else L
            stick(d, mx - 30 * math.cos(a), my - 30 * math.sin(a), mx + L * math.cos(a), my + L * math.sin(a))
    if 14.4 <= t < 15.4:
        splash(d, 340, 668, (t - 14.4) / 1.0, 12, 1, 1.2)
    if 18.2 <= t < 19.2:
        splash(d, 300, 668, (t - 18.2) / 1.0, 12, 2, 1.2)
    if 58.4 <= t < 59.6:
        splash(d, 880, 610, (t - 58.4) / 1.2, 16, 3, 1.6)
    if 66.6 <= t < 67.8:
        shake_drops(d, nx, ntop[1] + 110, (t - 66.6) / 1.2)
    if 79.0 <= t < 80.6:
        pass

    # ---------------- Flutter
    fp, fsp = flutter_pos(t, ntop, mast)
    ftop = None
    if fp:
        ftop = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True, talking("flutter", t), fsp)
        if 79.0 <= t < 82.0:
            dizzy_stars(d, ftop[0], ftop[1] + 10, t)

    # ---------------- pluie et effets
    if ra > 0.01:
        rain(d, t, ra)
    if 99.2 < t < 100.8 and btop:                        # la bonne idée de Bo
        splash_stars(d, btop[0], btop[1] - 10, (t - 99.2) / 1.6, 8, 30)
    if 106.9 < t < 108.4:
        splash_stars(d, ltop[0], ltop[1] - 10, (t - 106.9) / 1.5, 8, 30)
    if 119.4 < t < 121.0 and btop:
        splash_stars(d, btop[0], btop[1] + 60, (t - 119.4) / 1.6, 10, 50)
    if t > 139.0:
        confetti(d, t, 139.0, 34)

    ANCHORS["nuno"] = ntop
    ANCHORS["lulu"] = ltop
    if btop:
        ANCHORS["bo"] = btop
    if ftop:
        ANCHORS["flutter"] = ftop
    elif "flutter" in ANCHORS:
        del ANCHORS["flutter"]
    return img, nx, GY, ltop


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
    f = font(72)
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
