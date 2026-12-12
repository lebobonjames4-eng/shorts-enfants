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



# ---------------------------------------------------------------- monde : la colline du vent, un matin de printemps
G1, G2, G3 = (110, 190, 80), (125, 205, 90), (150, 220, 110)
HILL, HILLD = (140, 205, 100), (120, 188, 88)
BLOSSOM, BLOSSOMD, BLOSSOML = (255, 170, 200), (235, 130, 170), (255, 210, 225)
GREY, GREYD, GREYL, MASK = (150, 150, 160), (115, 115, 128), (215, 215, 222), (60, 58, 70)
CAP, CAPD = (255, 205, 50), (225, 160, 30)
BUSHX, BUSHY = 1160, 590                   # le buisson rose (où tombe le cerf-volant)
LX, NX, TX = 260, 600, 980                 # places de départ de Lulu, Nuno et Theo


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


def blossom_tree(d, x, y, k=1.0):
    d.polygon([(P(x - 8 * k), P(y)), (P(x + 8 * k), P(y)), (P(x + 5 * k), P(y - 70 * k)), (P(x - 5 * k), P(y - 70 * k))],
              fill=(130, 90, 60))
    d.line([P(x), P(y - 50 * k), P(x - 26 * k), P(y - 80 * k)], fill=(130, 90, 60), width=P(6 * k))
    d.line([P(x), P(y - 56 * k), P(x + 28 * k), P(y - 86 * k)], fill=(130, 90, 60), width=P(6 * k))
    for dx, dy, r in [(-40, -92, 30), (0, -110, 36), (40, -94, 30), (-20, -78, 26), (24, -76, 26)]:
        circ(d, x + dx * k, y + dy * k, r * k, BLOSSOMD)
    for dx, dy, r in [(-38, -96, 25), (0, -114, 31), (38, -98, 25), (-18, -82, 21), (22, -80, 21)]:
        circ(d, x + dx * k, y + dy * k, r * k, BLOSSOM)
    for dx, dy in [(-44, -102), (-8, -124), (30, -110), (10, -92), (-26, -86), (46, -92)]:
        circ(d, x + dx * k, y + dy * k, 5 * k, BLOSSOML)


def bush(d, front=False):
    x, y = BUSHX, BUSHY
    if not front:
        for dx, dy, r in [(-70, 30, 44), (-20, 0, 56), (40, 10, 52), (80, 36, 40), (0, 40, 50)]:
            circ(d, x + dx, y + dy, r, (80, 160, 75))
        for dx, dy, r in [(-66, 26, 38), (-18, -4, 50), (40, 6, 46), (78, 32, 34), (0, 36, 44)]:
            circ(d, x + dx, y + dy, r, (100, 180, 85))
    pts = [(-80, 50), (-60, 10), (-30, -30), (0, -40), (30, -20), (60, 0), (90, 40), (-10, 20), (40, 40)] if not front \
        else [(-90, 60), (-40, 56), (20, 64), (70, 58), (100, 60)]
    if front:
        for dx, dy in [(-70, 62), (-10, 66), (50, 64)]:
            circ(d, x + dx, y + dy, 26, (100, 180, 85))
    for dx, dy in pts:
        flower(d, x + dx, y + dy, 8, BLOSSOM)


def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    top, bot = (110, 185, 245), (215, 238, 252)
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))
    # montagnes violettes avec neige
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
    # collines au loin, sapins
    for cx, cy, rx, ry, c in [(150, 610, 330, 80, (150, 205, 115)), (640, 615, 360, 70, (140, 200, 105))]:
        ell(d, cx, cy, rx, ry, c)
    for x, hh in [(60, 120), (140, 150), (215, 110), (560, 120)]:
        pine(d, x, 600, hh)
    # la grande colline du vent à droite, avec son petit cerisier en fleurs
    ell(d, 1130, 660, 420, 190, HILLD)
    ell(d, 1130, 664, 410, 180, HILL)
    blossom_tree(d, 1100, 486, 0.9)
    for x, y in [(860, 560), (960, 520), (1240, 520), (1010, 560), (1180, 548)]:
        flower(d, x, y, 5, (255, 255, 255))
    # bande d'herbe
    d.rectangle([0, P(590), int(W * S), int(H * S)], fill=G1)
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)], fill=lerpc(G2, G3, i / 3))
    rng = random.Random(7)
    cols = [(255, 255, 255), (255, 150, 190), (190, 140, 240), (255, 220, 70), (120, 180, 255)]
    for i in range(30):
        x, y = rng.uniform(0, 1280), rng.uniform(676, 715)
        flower(d, x, y, rng.uniform(5, 8), cols[i % 5])
    bush(d)
    return img


BACK = make_back()


def grass_wind(d, t, gust):
    rng = random.Random(3)
    for _ in range(60):
        x, y = rng.uniform(0, 1280), rng.uniform(600, 690)
        sw = 3 + 3 * math.sin(t * 4 + x * 0.05) + 6 * gust
        d.line([P(x), P(y), P(x + sw), P(y - 10)], fill=(90, 165, 70), width=P(3))
        d.line([P(x + 5), P(y), P(x + 5 + sw * 1.2), P(y - 8)], fill=(90, 165, 70), width=P(3))


GUSTS = [(12.8, 14.8), (21.8, 25.0), (52.4, 56.0), (72.8, 75.0), (125.0, 128.0)]


def gust_k(t):
    k = 0.0
    for a, b in GUSTS:
        k = max(k, min(clamp01((t - a) / 0.4), clamp01((b - t) / 0.4)))
    return k


def wind_lines(d, t, gust):
    n = 4 + int(8 * gust)
    for i in range(n):
        r = random.Random(i * 31 + 2)
        sp = r.uniform(500, 800)
        x = (r.uniform(0, 1500) + t * sp) % 1500 - 150
        y = r.uniform(150, 560) + 10 * math.sin(t * 3 + i)
        ln = r.uniform(60, 120) * (0.6 + 0.6 * gust)
        d.line([P(x - ln), P(y), P(x), P(y)], fill=(255, 255, 255), width=P(4))
        d.arc([P(x - 14), P(y - 14), P(x + 14), P(y + 14)], 270, 90, fill=(255, 255, 255), width=P(4)) \
            if i % 3 == 0 else None


def petals(d, t, n, t0=-10.0, seed=1, big=False):
    for i in range(n):
        r = random.Random(i * 17 + seed)
        sp = r.uniform(120, 220) * (1.8 if big else 1.0)
        x = (r.uniform(0, 1500) + (t - t0) * sp) % 1500 - 110
        y = (r.uniform(120, 620) + 40 * math.sin(t * 2 + i) + (t - t0) * r.uniform(5, 25)) % 560 + 100
        c = [BLOSSOM, BLOSSOML, (255, 255, 255)][i % 3]
        a = t * 3 + i
        ell(d, x, y, 7 * abs(math.cos(a)) + 2, 5, c)


def cloud(d, x, y, k):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, (250, 252, 255))
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)],
                        radius=P(16 * k), fill=(250, 252, 255))


RAINBOW = [(240, 90, 90), (255, 160, 60), (255, 220, 70), (110, 200, 110), (90, 160, 240), (160, 110, 220)]


def rainbow(img, t):
    if t < 136.0:
        return img
    a = clamp01((t - 136.0) / 2.0) * 0.6
    lay = img.copy()
    d = ImageDraw.Draw(lay)
    cx, cy = 640, 600
    for i, c in enumerate(RAINBOW):
        r = 500 - i * 20
        d.arc([P(cx - r), P(cy - r), P(cx + r), P(cy + r)], 180, 360, fill=c, width=P(21))
    return Image.blend(img, lay, a)


# ---------------------------------------------------------------- l'invité : Theo le petit raton laveur
def raccoon(d, x, gy, t, mood="smile", talk=0.0, run=0.0, paw=0.0, lean=0.0, tail_sw=0.0):
    """Theo le petit raton laveur gris (de face), masque noir, casquette jaune, sac à dos rouge.
    paw : patte droite levée (0..1). Renvoie (haut de la tête, point de la patte droite)."""
    # la grande queue rayée (à gauche)
    sw = 8 * math.sin(t * 3) + tail_sw
    for k in range(9):
        u = k / 8
        cx = x - 46 - 30 * u + sw * u
        cy = gy - 30 - 70 * u + 14 * u * u
        circ(d, cx, cy, 17 - 3 * u, MASK if k % 2 else GREY)
    circ(d, x - 76 + sw, gy - 88, 10, MASK)
    for lx, k in ((-26, 1), (26, 1), (-11, 0), (11, 0)):
        ph = math.sin(run * 14 + lx) * 5 if run else 0
        d.rectangle([P(x + lx - 8), P(gy - 40), P(x + lx + 8), P(gy - 8 - ph)], fill=GREYD if k else GREY)
        d.rectangle([P(x + lx - 9), P(gy - 12 - ph), P(x + lx + 9), P(gy - ph)], fill=MASK)
    by = gy - 58
    ell(d, x, by, 44, 38, GREYD)
    ell(d, x, by - 2, 41, 35, GREY)
    ell(d, x, by + 6, 25, 22, GREYL)
    # bretelles du petit sac à dos rouge
    for sx in (-1, 1):
        d.line([P(x + sx * 26), P(by - 32), P(x + sx * 22), P(by + 18)], fill=(220, 60, 60), width=P(7))
    # pattes avant
    px, py = x + 40 + 10 * paw, by - 4 - 40 * paw
    d.line([P(x + 30), P(by - 14), P(px), P(py)], fill=GREYD, width=P(13))
    circ(d, px, py, 9, MASK)
    d.line([P(x - 30), P(by - 14), P(x - 38), P(by + 14)], fill=GREYD, width=P(13))
    circ(d, x - 38, by + 16, 9, MASK)
    hx, hy = x + lean, gy - 128
    for sx in (-1, 1):                                        # oreilles
        d.polygon([(P(hx + sx * 14), P(hy - 28)), (P(hx + sx * 38), P(hy - 52)), (P(hx + sx * 40), P(hy - 16))],
                  fill=GREYD)
        d.polygon([(P(hx + sx * 21), P(hy - 28)), (P(hx + sx * 35), P(hy - 44)), (P(hx + sx * 36), P(hy - 22))],
                  fill=(255, 205, 210))
    circ(d, hx, hy, 38, GREYD)
    circ(d, hx, hy - 1, 36, GREY)
    ell(d, hx, hy + 6, 34, 26, GREYL)                         # joues blanches
    ell(d, hx, hy - 8, 34, 13, MASK)                          # le masque
    for sx in (-1, 1):
        circ(d, hx + sx * 14, hy - 8, 9, (255, 255, 255))
    eyes(d, hx, hy - 8, 14, 6, mood, t, 0.7)
    ell(d, hx, hy + 12, 9, 6, MASK)                           # le nez
    circ(d, hx - 3, hy + 10, 2, (140, 140, 150))
    mouth(d, hx, hy + 24, mood, talk, 8)
    circ(d, hx - 26, hy + 12, 5, (255, 165, 185))
    circ(d, hx + 26, hy + 12, 5, (255, 165, 185))
    # casquette jaune
    d.pieslice([P(hx - 30), P(hy - 52), P(hx + 30), P(hy - 4)], 180, 360, fill=CAP)
    d.rounded_rectangle([P(hx - 6), P(hy - 34), P(hx + 46), P(hy - 25)], radius=P(4), fill=CAPD)
    circ(d, hx, hy - 52, 5, CAPD)
    return (hx, hy - 54), (px, py)


# ---------------------------------------------------------------- le cerf-volant
KC = [(255, 120, 160), (255, 215, 70), (90, 170, 240), (110, 200, 110)]
BOWS = [((255, 120, 170), 116.0), ((255, 215, 60), 117.0), ((90, 160, 245), 118.0), ((120, 205, 110), 119.0)]
OUTL = (90, 60, 140)


def rot(cx, cy, ang, px, py):
    c, s = math.cos(ang), math.sin(ang)
    return cx + px * c - py * s, cy + px * s + py * c


def kite(d, cx, cy, ang, t):
    pts = {k: rot(cx, cy, ang, *v) for k, v in
           {"t": (0, -58), "r": (42, -8), "b": (0, 72), "l": (-42, -8), "c": (0, -8)}.items()}
    big = [rot(cx, cy, ang, *v) for v in [(0, -64), (47, -8), (0, 79), (-47, -8)]]
    d.polygon([(P(a), P(b)) for a, b in big], fill=OUTL)
    quads = [("t", "r"), ("r", "b"), ("b", "l"), ("l", "t")]
    for (a, b), col in zip(quads, [KC[1], KC[2], KC[3], KC[0]]):
        d.polygon([(P(pts["c"][0]), P(pts["c"][1])), (P(pts[a][0]), P(pts[a][1])), (P(pts[b][0]), P(pts[b][1]))],
                  fill=col)
    for a, b in (("t", "b"), ("l", "r")):
        d.line([P(pts[a][0]), P(pts[a][1]), P(pts[b][0]), P(pts[b][1])], fill=(150, 100, 60), width=P(4))
    # petit visage souriant
    ex1, ey1 = rot(cx, cy, ang, -13, -22)
    ex2, ey2 = rot(cx, cy, ang, 13, -22)
    circ(d, ex1, ey1, 5, INK)
    circ(d, ex2, ey2, 5, INK)
    for k in range(5):
        mx, my = rot(cx, cy, ang, -12 + 6 * k, 10 + 5 * math.sin(math.pi * k / 4))
        circ(d, mx, my, 3, INK)
    return pts["b"], pts["c"]


BOWPTS = []


def bows_n(t):
    return sum(1 for _, t0 in BOWS if t >= t0)


def tail(d, base, dirx, diry, n, t, wave=10.0, ground=False):
    if n <= 0:
        return
    pts = [base]
    L = math.hypot(dirx, diry)
    dirx, diry = dirx / L, diry / L
    for k in range(1, n + 1):
        w = wave * math.sin(t * 6 - k * 1.2)
        x = base[0] + dirx * 40 * k - diry * w
        y = base[1] + diry * 40 * k + dirx * w
        if ground:
            y = min(y, GY - 8)
        pts.append((x, y))
    d.line([(P(a), P(b)) for a, b in pts], fill=(240, 240, 240), width=P(3))
    BOWPTS[:] = pts[1:]
    for k in range(1, n + 1):
        x, y = pts[k]
        col = BOWS[k - 1][0]
        d.polygon([(P(x), P(y)), (P(x - 14), P(y - 9)), (P(x - 14), P(y + 9))], fill=col)
        d.polygon([(P(x), P(y)), (P(x + 14), P(y - 9)), (P(x + 14), P(y + 9))], fill=col)
        circ(d, x, y, 4, (255, 255, 255))


def string(d, a, b, sag=30):
    pts = []
    for k in range(13):
        u = k / 12
        pts.append((lerp(a[0], b[0], u), lerp(a[1], b[1], u) + sag * math.sin(math.pi * u)))
    d.line([(P(x), P(y)) for x, y in pts], fill=(250, 250, 250), width=max(1, P(3)))


# ---------------------------------------------------------------- mouvements
def arc_pos(t, t0, t1, a, b, h):
    g = clamp01((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) - h * math.sin(math.pi * g)


def seg(t, t0, t1, a, b):
    return lerp(a, b, ease((t - t0) / (t1 - t0)))


def dance(t, ph=0.0, h=22):
    return abs(math.sin((t + ph) * 4.2)) * h


def hop(t, tc, dur, h):
    g = (t - tc) / dur + 0.5
    return h * math.sin(math.pi * g) if 0 < g < 1 else 0.0


def toward(t, t0, t1, a, b, wob=0.0):
    g = ease((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) + wob * math.sin(g * 9)


def nuno_state(t):
    """x, gy, mood, lean, run"""
    x, gy, mood, lean, run = NX, GY, "smile", 0.0, 0.0
    if t < 6.0:
        mood = "happy"
        gy -= hop(t, 0.9, 0.6, 40) + hop(t, 2.4, 0.6, 40)
    elif t < 9.4:
        mood = "happy"
    elif t < 12.8:
        mood, lean = ("strain" if t > 11.0 else "happy"), -10
    elif t < 14.4:
        x, mood = seg(t, 12.8, 14.4, NX, 860), "oops"
        lean = -10
    elif t < 19.6:
        x = 860
        mood = "oops" if t < 15.4 else "happy"
    elif t < 20.6:
        x, gy = arc_pos(t, 19.6, 20.6, (860, GY), (NX, GY), 120)
        mood, run = "happy", t
    elif t < 31.0:
        mood = "happy"
        if 22.0 < t < 25.0:
            mood = "oops"
    elif t < 51.0:
        if 42.0 < t < 49.4:
            mood = "sad" if t > 45.6 else "oops"
        elif 49.4 < t:
            mood = "happy"
    elif t < 52.0:
        x, run, mood = seg(t, 51.0, 52.0, NX, 860), t, "happy"
        gy -= hop(t, 51.4, 0.5, 30)
    elif t < 56.0:
        x, run, mood = seg(t, 52.4, 56.0, 860, 420) if t > 52.4 else 860, t, "happy"
    elif t < 64.6:
        x = 420
        mood = "oops" if t < 59.0 else ("happy" if t < 62.8 else "smile")
    elif t < 67.0:
        x, run, mood = seg(t, 64.6, 67.0, 420, 720), t, "smile"
        gy -= bounce(t, 7, 6)
    elif t < 104.6:
        x = 720
        if 73.0 < t < 76.0 or 91.0 < t < 93.4:
            mood = "oops"
        elif 76.0 < t < 84.0:
            mood = "happy"
        elif 93.4 < t < 101.0:
            mood = "sad"
    elif t < 105.8:
        x, run, mood = seg(t, 104.6, 105.8, 720, 1000), t, "smile"
    elif t < 121.6:
        x = 1000
        if 111.8 < t:
            mood = "happy"
        if t > 116.0:
            gy -= hop(t, 116.3, 0.5, 26)
    elif t < 122.4:
        x, mood = seg(t, 121.6, 122.4, 1000, 770), "happy"
    elif t < 122.8:
        x, mood = 770, "strain"
    elif t < 124.0:
        x, mood = seg(t, 122.8, 124.0, 770, 1000), "happy"
    elif t < 141.0:
        x, mood = 1000, "happy"
        gy -= hop(t, 125.0, 0.6, 50)
        if 134.6 < t < 136.6:
            gy -= abs(math.sin((t - 134.6) * math.pi / 0.7)) * 50
    else:
        x, mood = 1000, "happy"
        gy -= dance(t, 0.0, 26)
    return x, gy, mood, lean, run


def lulu_state(t):
    """x, gy, mood, lift, lean, walk"""
    x, gy, mood, lift, lean, walk = LX, GY, "smile", 0.0, 0.0, 0.0
    if t < 6.0:
        mood, lift = "happy", bounce(t + 0.5, 3, 8)
    elif t < 12.8:
        mood = "smile" if t < 11.0 else "oops"
    elif t < 15.0:
        mood = "oops"
    elif t < 25.0:
        mood = "happy"
        if 22.0 < t < 24.6:
            mood = "oops"
    elif t < 29.6:
        mood = "closed"
    elif t < 84.6:
        if 42.0 < t < 49.4:
            mood = "sad" if t > 45.6 else "oops"
        elif 56.6 < t < 64.0 or 49.4 < t < 52.0:
            mood = "happy"
        elif 73.0 < t < 76.4:
            mood = "oops"
    elif t < 87.4:
        x, walk = seg(t, 84.6, 87.4, LX, 440), t
    elif t < 88.6:
        x, mood, lean = 440, "strain", 10 * clamp01((t - 87.4) / 0.3)
    elif t < 91.0:
        x, mood = 440, "smile"
        lift = 6 * math.sin(t * 5) if t > 90.4 else 0
    elif t < 93.0:
        x, mood, lean = 440, "happy", 12 * (1 - clamp01((t - 91.4) / 0.6))
    elif t < 98.0:
        x, mood = 440, "oops" if t < 95.0 else "sad"
    elif t < 100.4:
        x, walk, mood = seg(t, 98.0, 100.4, 440, 300), t, "sad"
    elif t < 125.0:
        x = 300
        if t > 104.0:
            mood = "smile"
        if 108.0 < t:
            mood = "happy"
            if t > 117.0:
                lift = hop(t, 117.3, 0.5, 22)
    else:
        x, mood = 300, "happy"
        if t < 141.0:
            lift = bounce(t, 3, 12) if t > 128.0 else 0
        else:
            lift = dance(t, 0.4, 20)
    return x, gy, mood, lift, lean, walk


def theo_state(t):
    """x, gy, mood, run, paw, visible"""
    x, gy, mood, run, paw = TX, GY, "smile", 0.0, 0.3
    if t < 30.8:
        return 1450, GY, "sad", 0.0, 0.3, False
    if t < 34.0:
        x, run, mood = seg(t, 30.8, 34.0, 1450, TX), t, "sad"
    elif t < 51.0:
        mood = "sad"
        if 39.0 < t < 43.0:
            mood = "smile" if t < 40.8 else "sad"
        elif 43.0 < t < 44.4:
            mood, paw = "happy", 1.0 if t < 43.6 else 0.3
        elif 44.4 < t < 45.6:
            mood = "oops"
        elif 49.4 < t:
            mood = "smile"
    elif t < 67.0:
        mood = "happy" if t < 56.6 else ("oops" if t < 58.0 else "happy")
    elif t < 100.2:
        mood = "smile"
        if 69.0 < t < 73.0:
            mood, paw = "happy", 0.8
        elif 73.0 < t < 80.0:
            mood = "oops"
        elif 91.0 < t < 93.0:
            mood, paw = "happy", 0.8
        elif 93.0 < t:
            mood = "sad"
    elif t < 101.6:
        x, run, mood = seg(t, 100.2, 101.6, TX, 1090), t, "sad"
    elif t < 102.2:
        x, mood, paw = 1090, "smile", 1.0
    elif t < 104.8:
        x, run, mood, paw = seg(t, 102.2, 104.8, 1090, 600), t, "smile", 1.0
    elif t < 125.0:
        x, paw = 600, (1.0 if t < 122.4 else 0.6)
        mood = "smile" if t < 110.0 else "happy"
    elif t < 127.0:
        x, run, mood, paw = seg(t, 125.0, 127.0, 600, 430), t, "happy", 0.8
    elif t < 141.0:
        x, mood, paw = 430, "happy", 0.9
        gy -= hop(t, 131.0, 0.6, 30)
    else:
        x, mood, paw = 430, "happy", 0.9
        gy -= dance(t, 0.7, 16)
    return x, gy, mood, run, paw, True


SKY = lambda t: (880 + 40 * math.sin(t * 0.9), 200 + 25 * math.sin(t * 1.3))


def kite_state(t, ntop, ttop, lstate):
    """(cx, cy, ang, mode) ; mode: 'lie', 'stand', 'fly', 'hat', 'held' ; None = pas de cerf-volant"""
    tx = ttop[0]
    if t < 30.8:
        return None
    if t < 43.0:
        return tx + 120, GY - 42, math.pi / 2, "lie"
    if t < 43.6:
        g = ease((t - 43.0) / 0.6)
        return lerp(tx + 120, tx + 70, g), lerp(GY - 42, GY - 210, g), lerp(math.pi / 2, 0.1, g), "held"
    if t < 44.4:
        x, y = arc_pos(t, 43.6, 44.4, (tx + 70, GY - 210), (tx + 120, 330), 40)
        return x, y, 0.1 + 0.3 * math.sin(t * 9), "fly"
    if t < 45.0:
        g = (t - 44.4) / 0.6
        return lerp(tx + 120, tx + 150, g), lerp(330, GY - 42, g * g), lerp(0.4, math.pi * 2.5, g), "fly"
    if t < 52.4:
        return tx + 150, GY - 42, math.pi / 2, "lie"
    if t < 56.0:                                             # Nuno court, le cerf-volant zigzague derrière lui
        g = clamp01((t - 52.4) / 1.4)
        x = lerp(tx + 150, ntop[0] + 250 + 40 * math.sin(t * 4), g)
        y = lerp(GY - 42, 400 + 60 * math.sin(t * 5), g)
        return x, y, lerp(math.pi / 2, 0.7 * math.sin(t * 6), g), "fly"
    if t < 56.6:
        a = (ntop[0] + 250 + 40 * math.sin(56.0 * 4), 400 + 60 * math.sin(56.0 * 5))
        x, y = arc_pos(t, 56.0, 56.6, a, (ntop[0], ntop[1] - 20), 80)
        return x, y, lerp(0.7 * math.sin(56.0 * 6), math.pi * 2 + 0.3, (t - 56.0) / 0.6), "fly"
    if t < 67.0:
        return ntop[0], ntop[1] - 20 + (4 * math.sin(t * 8) if t < 58 else 0), 0.3 + 0.08 * math.sin(t * 2), "hat"
    if t < 67.6:
        x, y = arc_pos(t, 67.0, 67.6, (ntop[0], ntop[1] - 20), (860, GY - 42), 60)
        return x, y, lerp(0.3, math.pi / 2, (t - 67.0) / 0.6), "fly"
    if t < 69.0:
        return 860, GY - 42, math.pi / 2, "lie"
    if t < 69.8:                                             # Flutter le relève
        g = ease((t - 69.0) / 0.8)
        return 860, lerp(GY - 42, GY - 90, g), lerp(math.pi / 2, 0.0, g), "fly"
    if t < 73.0:
        g = ease((t - 69.8) / 3.2)
        return lerp(860, 820, g), lerp(GY - 90, 330, g), 0.15 * math.sin(t * 5), "fly"
    if t < 75.0:                                             # le vent le fait tourner en rond
        a = (t - 73.0) / 2.0 * 3 * math.pi
        return 760 + 70 * math.sin(a), 330 + 70 - 70 * math.cos(a), a * 1.3, "fly"
    if t < 75.8:
        g = (t - 75.0) / 0.8
        return lerp(760, 580, g), lerp(470, GY - 42, g * g), lerp(3 * math.pi * 1.3, math.pi * 6.5, g), "fly"
    if t < 87.4:
        return 580, GY - 42, math.pi / 2, "lie"
    if t < 91.0:                                             # Lulu le soulève sur sa tête
        lt = lstate
        g = ease((t - 87.6) / 0.8)
        tgt = (lt[0] - 70, lt[1] + 6)
        return lerp(580, tgt[0], g), lerp(GY - 42, tgt[1], g), lerp(math.pi / 2, -0.4, g), "held"
    if t < 93.0:
        lt = lstate
        x, y = arc_pos(t, 91.0, 93.0, (lt[0] - 70, lt[1] + 6), (BUSHX - 10, BUSHY - 20), 240)
        return x, y, (t - 91.0) * 3.5, "fly"
    if t < 101.6:
        return BUSHX - 10, BUSHY - 20, 7.0 + 0.04 * math.sin(t * 3), "bush"
    hold = (ttop[0] + 88, GY - 200)
    if t < 102.2:
        g = ease((t - 101.6) / 0.6)
        return lerp(BUSHX - 10, hold[0], g), lerp(BUSHY - 20, hold[1], g), lerp(7.0, 2 * math.pi + 0.1, g), "held"
    if t < 122.4:
        return hold[0], hold[1] + 3 * math.sin(t * 2), 0.1 + 0.05 * math.sin(t * 2.3), "held"
    if t < 125.0:                                           # Nuno le tient au-dessus de sa tête
        g = ease((t - 122.4) / 0.4)
        return lerp(688, ntop[0], g), lerp(GY - 200, ntop[1] - 70, g), 0.05 * math.sin(t * 6), "held"
    if t < 128.5:
        g = ease((t - 125.0) / 3.5)
        sx, sy = SKY(128.5)
        return lerp(1000, sx, g), lerp(350, sy, g), 0.3 * math.sin(t * 4) * (1 - g) + 0.15 * math.sin(t * 1.7) * g, "sky"
    sx, sy = SKY(t)
    return sx, sy, 0.15 * math.sin(t * 1.7), "sky"


HOVER = lambda t: (420 + 30 * math.sin(t * 1.2), 250 + 14 * math.sin(t * 2.6))


def flutter_state(t, k):
    """(x, y, wing_speed, behind_kite) ou None"""
    if t < 21.8:
        return None
    perch = (LX + 40, GY - 80 - 44 - 46 + 4)
    if t < 25.0:
        g = (t - 21.8) / 3.2
        x = lerp(-60, perch[0], ease(g))
        y = lerp(260, perch[1], ease(g)) + 70 * math.sin(g * math.pi * 3) * (1 - g)
        return x + 40 * math.sin(g * 14) * (1 - g), y + 40 * math.cos(g * 14) * (1 - g), 26, False
    if t < 29.6:
        return perch + (4, False)
    if t < 30.4:
        return toward(t, 29.6, 30.4, perch, HOVER(30.4)) + (18, False)
    if t < 68.6:
        return HOVER(t) + (14, False)
    if 68.6 <= t < 75.0 and k:
        top = rot(k[0], k[1], k[2], 0, -70)
        if t < 69.0:
            return toward(t, 68.6, 69.0, HOVER(68.6), (860 - 60, GY - 42)) + (20, False)
        if t < 73.0:
            return top[0], top[1] - 8, 22, False
        return top[0], top[1], 30, False
    if t < 76.2:
        return None                                          # sous le cerf-volant !
    if t < 77.2:
        return toward(t, 76.2, 77.2, (580, GY - 60), HOVER(77.2)) + (16, False)
    if t < 117.0:
        return HOVER(t) + (14, False)
    if t < 118.0:
        return toward(t, 117.0, 118.0, HOVER(117.0), (800, 520)) + (18, False)
    if t < 119.0:
        return (800, 520 - 6 * math.sin(t * 8), 12, False)
    if t < 120.0:
        return toward(t, 119.0, 120.0, (800, 520), HOVER(120.0)) + (16, False)
    if t < 132.0:
        return HOVER(t) + (14, False)
    if t < 133.0 and k:
        top = rot(k[0], k[1], k[2], 0, -66)
        return toward(t, 132.0, 133.0, HOVER(132.0), top) + (16, False)
    if t < 141.0 and k:
        top = rot(k[0], k[1], k[2], 0, -66)
        return top[0], top[1], 8, False
    a = (t - 141.0) * 1.3
    return 640 + 260 * math.sin(a), 300 + 50 * math.sin(a * 2), 17, False


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = BACK.copy()
    d = ImageDraw.Draw(img)
    gk = gust_k(t)
    sun(d, t)
    for bx, y, kk, sp in [(300, 150, 0.8, 40), (900, 90, 0.7, 55), (600, 230, 0.6, 48)]:
        cloud(d, (bx + t * sp * (1 + gk)) % 1600 - 160, y, kk)
    img = rainbow(img, t)
    d = ImageDraw.Draw(img)
    grass_wind(d, t, gk)

    tops = {}
    nx, ngy, nmood, nlean, nrun = nuno_state(t)
    lx, lgy, lmood, llift, llean, lwalk = lulu_state(t)
    tx, tgy, tmood, trun, tpaw, tvis = theo_state(t)

    tops["lulu"] = lamb(d, lx, lgy, t, lmood, talking("lulu", t), False, llift, lwalk, llean)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    paw = None
    if tvis:
        tops["theo"], paw = raccoon(d, tx, tgy, t, tmood, talking("theo", t), trun, tpaw,
                                    0.0, 6 * gk * math.sin(t * 9))
    if 12.8 < t < 14.4 or 51.0 < t < 56.0:                   # traits de vitesse
        for k in range(3):
            y = 560 + k * 30
            sgn = 1 if 51.0 < t < 52.0 or 12.8 < t < 14.4 else -1
            x0 = nx - sgn * (70 + 40 * k)
            d.line([P(x0), P(y), P(x0 - sgn * 60), P(y)], fill=(255, 255, 255), width=P(4))

    # ---------------- le cerf-volant
    k = kite_state(t, tops["nuno"], tops.get("theo", (1450, 500)), tops["lulu"])
    fp = flutter_state(t, k)
    if k:
        cx, cy, ang, mode = k
        bot = rot(cx, cy, ang, 0, 72)
        holder = None
        if 52.4 <= t < 64.6:
            holder = (tops["nuno"][0], tops["nuno"][1] + 96)
        elif paw is not None and not (64.6 <= t < 67.6):
            holder = paw
        n = bows_n(t)
        if mode == "held" and n:
            tail(d, bot, 1, 0.45, n, t, 6)
        elif n:
            tail(d, bot, 0.6 + 0.3 * math.sin(t), 1.0, n, t, 12)
        if holder:
            string(d, holder, rot(cx, cy, ang, 0, 20), 30 if mode in ("sky", "fly") else 10)
        kite(d, cx, cy, ang, t)
        if mode == "bush":
            bush(d, True)
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
    elif 76.0 < t < 76.2:
        pass

    # ---------------- vent, pétales, effets
    wind_lines(d, t, gk)
    petals(d, t, 8 + int(10 * gk), seed=1)
    if 75.6 < t < 76.8:
        splash_stars(d, 580, GY - 50, (t - 75.6) / 1.2, 8, 40)
    if 77.0 < t < 82.0 and fp:                                # Flutter a le tournis
        for i in range(3):
            a = t * 5 + i * 2.1
            star(d, fp[0] + 30 * math.cos(a), fp[1] - 50 + 10 * math.sin(a), 7, t * 3, (255, 220, 60))
    if 56.6 < t < 57.6:
        splash_stars(d, tops["nuno"][0], tops["nuno"][1] - 20, (t - 56.6) / 1.0, 8, 40)
    if 93.0 < t < 94.0:
        splash_stars(d, BUSHX, BUSHY - 20, (t - 93.0) / 1.0, 8, 40, (255, 170, 200))
    if 29.8 < t < 31.0 and fp:
        splash_stars(d, fp[0], fp[1], (t - 29.8) / 1.2, 6, 26)
    if 112.4 < t < 113.6:
        splash_stars(d, tops["lulu"][0], tops["lulu"][1] - 10, (t - 112.4) / 1.2, 8, 30)
    for i, (_, t0) in enumerate(BOWS):
        if t0 < t < t0 + 0.9 and i < len(BOWPTS):
            splash_stars(d, BOWPTS[i][0], BOWPTS[i][1], (t - t0) / 0.9, 6, 20)
    if 127.0 < t < 128.6 and k:
        splash_stars(d, k[0], k[1], (t - 127.0) / 1.6, 12, 70)
    if t > 136.4:
        petals(d, t, 26, 136.4, seed=9, big=True)
    if t > 141.0:
        for i in range(16):
            r = random.Random(i * 13 + 5)
            x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.5 + i)) % 1280
            y = (r.uniform(-100, 600) + (t - 141.0) * r.uniform(60, 110)) % 700 - 40
            star(d, x, y, r.uniform(6, 9), t * 2 + i,
                 [(255, 120, 170), (255, 220, 60), (120, 190, 255), (170, 230, 140)][i % 4])

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "theo", "flutter"):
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
