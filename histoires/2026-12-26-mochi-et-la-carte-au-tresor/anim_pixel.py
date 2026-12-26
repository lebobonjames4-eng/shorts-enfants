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


# ---------------------------------------------------------------- monde : Hat Rock et le petit arbre tordu, un matin de printemps après la pluie
ROCKX = 430                                  # Hat Rock (le rocher qui porte un chapeau)
TREEX = 1185                                 # le petit arbre tordu
FLOWERX = 1105                               # la fleur rouge
H1, H2, H3 = 800, 720, 1050                  # trous : Nuno (patate), Mochi (rien), le trésor
PUD1, PUD2 = (480, GY + 20, 82, 17), (185, GY + 22, 105, 20)   # flaques de boue
GRASS, GRASSD = (120, 200, 95), (95, 175, 80)
MUD, MUDD = (150, 105, 70), (120, 80, 55)
NOTEC = [(255, 110, 150), (90, 170, 255), (255, 200, 50), (130, 210, 110), (190, 120, 235)]


def pine(d, x, y, h, col=(55, 140, 85)):
    d.rectangle([P(x - 7), P(y - 16), P(x + 7), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (90, 180, 110), k * 0.25))


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def sky(d, t):
    top, bot = (110, 175, 245), (205, 235, 255)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


def flower(d, x, y, col, r=7):
    for k in range(5):
        a = k * 2 * math.pi / 5
        circ(d, x + r * math.cos(a), y + r * math.sin(a), r * 0.75, col)
    circ(d, x, y, r * 0.6, (255, 220, 70))


@lru_cache(None)
def make_land():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, (col, base) in enumerate([((160, 150, 215), 560), ((182, 172, 228), 585)]):
        peaks = [(150, 330), (500, 300), (820, 340), (1100, 300), (1300, 340)] if row == 0 else \
                [(330, 430), (660, 410), (960, 425), (1230, 410)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.3
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
    for cx, cy, rx, ry, c in [(250, 606, 380, 46, (150, 215, 115)), (820, 600, 420, 52, (140, 208, 108)),
                              (1200, 606, 300, 44, (150, 215, 115))]:
        ell(d, cx, cy, rx, ry, c)
    # la grange rouge de Lulu, au loin
    gx, gy = 700, 590
    d.rectangle([P(gx - 34), P(gy - 40), P(gx + 34), P(gy)], fill=(200, 70, 70))
    d.polygon([(P(gx - 42), P(gy - 38)), (P(gx + 42), P(gy - 38)), (P(gx), P(gy - 70))], fill=(120, 60, 60))
    d.rectangle([P(gx - 10), P(gy - 24), P(gx + 10), P(gy)], fill=(250, 245, 240))
    for x, hh in [(60, 78), (840, 70), (900, 84), (960, 66)]:
        pine(d, x, 604, hh)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=GRASS)
    for i in range(4):
        d.rectangle([0, P(620 + i * 24), int(W * S), int(H * S)], fill=lerpc(GRASS, GRASSD, (i + 1) / 5))
    rng = random.Random(26)
    for _ in range(70):
        x, y = rng.uniform(0, 1280), rng.uniform(612, 716)
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(80, 160, 70), width=P(3))
        d.line([P(x + 4), P(y), P(x + 6), P(y - 8)], fill=(80, 160, 70), width=P(3))
    for _ in range(26):
        x, y = rng.uniform(0, 1280), rng.uniform(616, 712)
        if abs(x - PUD1[0]) < 110 or abs(x - PUD2[0]) < 130 or abs(x - FLOWERX) < 40:
            continue
        flower(d, x, y, rng.choice([(255, 255, 255), (255, 200, 230), (200, 170, 255), (255, 240, 120)]), 5)
    # le petit arbre tordu (tronc qui penche, feuilles de printemps, fleurs roses)
    pts = [(TREEX + 10, GY + 6), (TREEX - 6, GY - 80), (TREEX - 40, GY - 160), (TREEX - 30, GY - 230),
           (TREEX + 5, GY - 290)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d.line([P(x0), P(y0), P(x1), P(y1)], fill=(120, 80, 50), width=P(30))
        circ(d, x1, y1, 14, (120, 80, 50))
    d.line([P(TREEX - 36), P(GY - 190), P(TREEX - 110), P(GY - 250)], fill=(120, 80, 50), width=P(14))
    for dx, dy, r in [(-110, -270, 55), (-40, -300, 70), (40, -310, 66), (100, -270, 52), (-10, -360, 60),
                      (60, -370, 48), (-80, -340, 46)]:
        circ(d, TREEX + dx, GY + dy, r + 4, (70, 150, 70))
    for dx, dy, r in [(-110, -274, 50), (-40, -304, 64), (40, -314, 60), (100, -274, 46), (-10, -364, 54),
                      (60, -374, 42), (-80, -344, 40)]:
        circ(d, TREEX + dx, GY + dy, r, (110, 195, 95))
    rng = random.Random(7)
    for _ in range(26):
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(10, 100)
        flower(d, TREEX - 10 + rr * 1.4 * math.cos(a), GY - 320 + rr * 0.7 * math.sin(a), (255, 170, 200), 6)
    # Hat Rock : un gros rocher gris qui porte un chapeau de pierre
    ell(d, ROCKX, GY - 50, 98, 64, (110, 110, 135))
    ell(d, ROCKX - 4, GY - 54, 92, 58, (150, 150, 172))
    ell(d, ROCKX - 30, GY - 74, 34, 18, (175, 175, 195))
    ell(d, ROCKX + 6, GY - 110, 78, 16, (110, 110, 135))
    ell(d, ROCKX + 6, GY - 113, 74, 13, (140, 140, 165))
    ell(d, ROCKX + 10, GY - 136, 44, 30, (110, 110, 135))
    ell(d, ROCKX + 8, GY - 139, 40, 27, (150, 150, 172))
    d.rectangle([P(ROCKX - 30), P(GY - 126), P(ROCKX + 50), P(GY - 117)], fill=(230, 90, 90))   # ruban du chapeau
    for dx, dy in [(-60, -20), (40, -30), (70, -60), (-80, -50)]:
        ell(d, ROCKX + dx, GY + dy, 14, 7, (110, 170, 90))                                # mousse
    # la fleur rouge du trésor
    d.line([P(FLOWERX), P(GY + 10), P(FLOWERX + 4), P(GY - 50)], fill=(60, 140, 60), width=P(6))
    ell(d, FLOWERX - 14, GY - 18, 14, 6, (70, 160, 70))
    ell(d, FLOWERX + 18, GY - 30, 14, 6, (70, 160, 70))
    flower(d, FLOWERX + 4, GY - 62, (235, 50, 60), 15)
    return img


def sun(d, t):
    cx, cy = 130, 110
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 62 * math.cos(a)), P(cy + 62 * math.sin(a)),
                P(cx + 84 * math.cos(a)), P(cy + 84 * math.sin(a))], fill=(255, 205, 60), width=P(8))
    circ(d, cx, cy, 52, (255, 215, 70))
    circ(d, cx, cy, 45, (255, 228, 100))
    for sx in (-1, 1):
        circ(d, cx + sx * 15, cy - 7, 5, (90, 60, 40))
    d.arc([P(cx - 16), P(cy - 2), P(cx + 16), P(cy + 20)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 27, cy + 9, 7, (255, 170, 120))
    circ(d, cx + 27, cy + 9, 7, (255, 170, 120))


def puddle(d, p, t):
    x, y, rx, ry = p
    ell(d, x, y, rx + 4, ry + 3, MUDD)
    ell(d, x, y, rx, ry, MUD)
    ell(d, x - rx * 0.3, y - ry * 0.25, rx * 0.35, ry * 0.25, (185, 140, 100))
    u = (t * 0.5) % 1
    d.ellipse([P(x - rx * 0.6 * u), P(y - ry * 0.6 * u), P(x + rx * 0.6 * u), P(y + ry * 0.6 * u)],
              outline=(175, 130, 95), width=P(3))


def hole(d, x, g):
    if g <= 0:
        return
    ell(d, x + 44, GY + 8, 26 * g, 13 * g, MUDD)                 # petit tas de terre
    ell(d, x + 42, GY + 5, 22 * g, 10 * g, MUD)
    ell(d, x, GY + 16, 32 * g, 10 * g, MUDD)
    ell(d, x, GY + 17, 26 * g, 7 * g, (75, 50, 35))


def dirt(d, x, t, a=1.0):
    """Mottes de terre qui volent pendant qu'on creuse."""
    for i in range(6):
        u = (t * 2.4 + i / 6) % 1
        sx = -1 if i % 2 else 1
        circ(d, x + sx * (20 + 90 * u), GY + 10 - 130 * math.sin(math.pi * u) * (0.7 + 0.1 * (i % 3)),
             7 * a, MUD if i % 3 else MUDD)


def potato(d, x, y):
    ell(d, x, y, 26, 16, (150, 105, 60))
    ell(d, x, y - 1, 24, 14, (200, 155, 95))
    for dx, dy in [(-10, -3), (6, 4), (12, -5)]:
        circ(d, x + dx, y + dy, 2.5, (150, 105, 60))


def mud_splash(d, cx, cy, g, n=10, rr=40):
    if not 0 < g < 1:
        return
    for i in range(n):
        a = math.pi + i * math.pi / (n - 1)
        rad = rr + 90 * g
        circ(d, cx + rad * math.cos(a), cy + rad * 0.9 * math.sin(a) + 120 * g * g, 9 * (1 - g) + 2,
             MUD if i % 2 else (180, 135, 95))


def chest(d, x, by, opn, t):
    """Le coffre de grand-père, bas posé sur by. opn = 0 fermé, 1 ouvert."""
    x0, x1, y0 = x - 46, x + 46, by - 50
    if opn > 0:                                              # le couvercle s'ouvre vers l'arrière
        lh = 34 * (1 - 0.6 * opn)
        d.rounded_rectangle([P(x0 - 2), P(y0 - lh - 6), P(x1 + 2), P(y0 + 2)], radius=P(10), fill=(110, 70, 40))
        d.rounded_rectangle([P(x0 + 2), P(y0 - lh - 2), P(x1 - 2), P(y0)], radius=P(8), fill=(165, 110, 60))
        g = 0.7 + 0.3 * math.sin(t * 6)
        ell(d, x, y0 + 2, 40, 10, lerpc((255, 220, 120), (255, 245, 200), g * opn))
    d.rectangle([P(x0 - 3), P(y0 - 3), P(x1 + 3), P(by)], fill=(110, 70, 40))
    d.rectangle([P(x0), P(y0), P(x1), P(by - 3)], fill=(180, 120, 65))
    for k in range(2):
        d.line([P(x0), P(y0 + 16 + k * 16), P(x1), P(y0 + 16 + k * 16)], fill=(150, 98, 52), width=P(3))
    for sx in (x0 + 12, x1 - 12):
        d.rectangle([P(sx - 5), P(y0), P(sx + 5), P(by - 3)], fill=(240, 195, 70))
    if opn <= 0:
        d.rounded_rectangle([P(x0 - 3), P(y0 - 30), P(x1 + 3), P(y0 + 2)], radius=P(14), fill=(110, 70, 40))
        d.rounded_rectangle([P(x0), P(y0 - 27), P(x1), P(y0)], radius=P(12), fill=(165, 110, 60))
        d.rectangle([P(x0 + 7), P(y0 - 27), P(x0 + 17), P(y0)], fill=(240, 195, 70))
        d.rectangle([P(x1 - 17), P(y0 - 27), P(x1 - 7), P(y0)], fill=(240, 195, 70))
    d.rectangle([P(x - 8), P(y0 - 6), P(x + 8), P(y0 + 12)], fill=(255, 210, 70))
    circ(d, x, y0 + 4, 3, (110, 70, 40))


def music_note(d, x, y, k, col):
    ell(d, x, y, 10 * k, 8 * k, col)
    d.line([P(x + 8 * k), P(y), P(x + 8 * k), P(y - 32 * k)], fill=col, width=P(5 * k))
    d.line([P(x + 8 * k), P(y - 32 * k), P(x + 20 * k), P(y - 22 * k)], fill=col, width=P(5 * k))


def small_map(d, x, y, flipped):
    d.rectangle([P(x - 36), P(y - 26), P(x + 36), P(y + 26)], fill=(150, 110, 60))
    d.rectangle([P(x - 33), P(y - 23), P(x + 33), P(y + 23)], fill=(245, 225, 175))
    s = -1 if flipped else 1
    circ(d, x - 20 * s, y + 6 * s, 8, (150, 150, 172))                 # le rocher
    circ(d, x + 20 * s, y - 8 * s, 9, (110, 195, 95))                  # l'arbre
    for k in range(4):
        circ(d, x + (-10 + 7 * k) * s, y + (6 - 3 * k) * s, 2.5, (150, 110, 60))
    d.line([P(x + 14 * s - 5), P(y + 8 * s - 5), P(x + 14 * s + 5), P(y + 8 * s + 5)], fill=(230, 50, 60), width=P(4))
    d.line([P(x + 14 * s - 5), P(y + 8 * s + 5), P(x + 14 * s + 5), P(y + 8 * s - 5)], fill=(230, 50, 60), width=P(4))


def map_inset(d, t):
    """La grande carte au trésor, montrée en haut de l'écran (dessinée en haute résolution)."""
    t0, t1 = 41.6, 52.0
    if not t0 <= t <= t1 + 0.4:
        return
    u = back((t - t0) / 0.5) if t < t1 else 1 - ease((t - t1) / 0.4)
    if u <= 0.02:
        return
    cx, cy = 640, 255
    w, h = 460 * u, 250 * u
    d.rounded_rectangle([P(cx - w / 2 - 6), P(cy - h / 2 - 6), P(cx + w / 2 + 6), P(cy + h / 2 + 6)],
                        radius=P(14), fill=(150, 105, 55))
    d.rounded_rectangle([P(cx - w / 2), P(cy - h / 2), P(cx + w / 2), P(cy + h / 2)], radius=P(10),
                        fill=(248, 232, 188))
    if u < 0.8:
        return
    # le rocher au chapeau
    rx, ry = cx - 150, cy + 50
    ell(d, rx, ry, 46, 30, (130, 130, 155))
    ell(d, rx, ry - 2, 42, 26, (165, 165, 185))
    ell(d, rx + 4, ry - 30, 34, 8, (130, 130, 155))
    ell(d, rx + 5, ry - 42, 20, 14, (150, 150, 172))
    d.rectangle([P(rx - 12), P(ry - 37), P(rx + 22), P(ry - 33)], fill=(230, 90, 90))
    # l'arbre tordu et la fleur rouge
    tx, ty = cx + 165, cy - 5
    d.line([P(tx), P(ty + 80), P(tx - 10), P(ty + 20)], fill=(120, 80, 50), width=P(10))
    circ(d, tx - 6, ty, 40, (110, 195, 95))
    for dx, dy in [(-20, -12), (10, -20), (16, 8), (-12, 14)]:
        circ(d, tx - 6 + dx, ty + dy, 5, (255, 170, 200))
    fx, fy = cx + 120, cy + 80
    flower(d, fx, fy - 6, (235, 50, 60), 9)
    # le chemin : dix grands pas, puis la croix
    for k in range(10):
        g = (k + 1) / 11
        px, py = lerp(rx + 50, fx - 20, g), lerp(ry + 18, fy + 4, g) - 30 * math.sin(math.pi * g)
        ell(d, px, py, 7, 5, (150, 105, 55))
    for a in (1, -1):
        d.line([P(fx + 22 - 12), P(fy + 2 - 12 * a), P(fx + 22 + 12), P(fy + 2 + 12 * a)],
               fill=(230, 50, 60), width=P(7))
    d.text((P(cx), P(cy - h / 2 + 30)), "10 BIG STEPS", font=font(30), fill=(150, 105, 55), anchor="mm")


# ---------------------------------------------------------------- l'invitée : Mochi la petite hamster
HB, HBD, HCR = (238, 170, 90), (200, 130, 65), (255, 242, 220)
HAT, HATD = (215, 185, 120), (175, 145, 85)


def hamster(d, x, gy, t, mood="smile", talk=0.0, lean=0.0, lift=0.0, walk=0.0, holding=True):
    """Mochi la petite hamster (de face) : chapeau d'exploratrice à ruban rouge. Renvoie le haut de la tête."""
    by = gy - 46 - lift
    for sx in (-1, 1):                                        # petits pieds roses
        ph = max(0.0, math.sin(walk * 13 + sx)) * 8 if walk else 0
        ell(d, x + sx * 20, gy - 6 - ph - lift, 13, 7, (240, 160, 165))
    ell(d, x, by, 46, 43, HBD)
    ell(d, x, by - 1, 43, 40, HB)
    ell(d, x, by + 6, 29, 29, HCR)                            # ventre crème
    hx, hy = x + lean, by - 62
    for sx in (-1, 1):                                        # oreilles rondes
        circ(d, hx + sx * 28, hy - 26 + (5 if mood == "sad" else 0), 12, HBD)
        circ(d, hx + sx * 28, hy - 26 + (5 if mood == "sad" else 0), 7, (255, 175, 180))
    circ(d, hx, hy, 38, HBD)
    circ(d, hx, hy - 1, 36, HB)
    for sx in (-1, 1):                                        # grosses joues
        circ(d, hx + sx * 22, hy + 14, 17, HCR)
    ell(d, hx, hy + 22, 16, 11, HCR)
    eyes(d, hx, hy - 4, 14, 6.5, mood, t, 2.1)
    ell(d, hx, hy + 9, 5, 3.5, (240, 120, 140))
    mouth(d, hx, hy + 19, mood, talk, 7)
    circ(d, hx - 27, hy + 8, 6, (255, 155, 165))
    circ(d, hx + 27, hy + 8, 6, (255, 155, 165))
    # chapeau d'exploratrice
    ell(d, hx, hy - 30, 50, 10, HATD)
    d.pieslice([P(hx - 30), P(hy - 64), P(hx + 30), P(hy - 4)], 180, 360, fill=HAT)
    d.rectangle([P(hx - 30), P(hy - 40), P(hx + 30), P(hy - 33)], fill=(225, 70, 70))
    # petites pattes, et la carte roulée
    if holding:
        d.rectangle([P(x - 30), P(by - 22), P(x + 30), P(by - 8)], fill=(245, 225, 175))
        for sx in (-1, 1):
            circ(d, x + sx * 31, by - 15, 8, (150, 110, 60))
            circ(d, x + sx * 16, by - 12, 7, HBD)
    else:
        for sx in (-1, 1):
            circ(d, x + sx * 18, by - 12, 7, HBD)
    return hx, hy - 66


# ---------------------------------------------------------------- états des personnages
def jumps(t):
    """Les dix grands sauts de Nuno, de Hat Rock vers la fleur rouge."""
    k = int((t - story.JUMPS[0]) // 0.8)
    k = max(0, min(9, k))
    return arc_pos(t, story.JUMPS[k], story.JUMPS[k] + 0.8, (ROCKX + 60 * k, GY), (ROCKX + 60 * (k + 1), GY), 75)


def nuno_state(t):
    """x, gy, mood, lean, run, wet"""
    x, gy, mood, lean, run, wet = 620, GY, "happy", 0.0, 0.0, 0.0
    if t < 10.4:
        gy = GY - hop(t, 0.9, 0.6, 30)
        if 4.6 < t < 9.0:
            mood = "smile"
    elif t < 11.2:
        x, gy = arc_pos(t, 10.4, 11.2, (620, GY), (480, GY), 130)
    elif t < 21.4:
        x, mood = 480, ("oops" if t < 12.4 else "happy")
    elif t < 22.2:
        x, gy = arc_pos(t, 21.4, 22.2, (480, GY), (620, GY), 60)
    elif t < 58.2:
        mood = "happy"
        if 42.0 < t < 47.0:
            mood = "smile"
        elif 49.2 <= t < 55.0:
            mood = "sad"
    elif t < 59.0:
        x, run = seg(t, 58.2, 59.0, 620, H1), t
    elif t < 62.4:
        x, mood, lean = H1, "strain", 6 * math.sin(t * 25)
        gy = GY - abs(math.sin(t * 9)) * 8
    elif t < 70.0:
        x = H1
        mood = "oops" if 63.6 < t < 65.8 else "happy"
        if 69.4 < t < 70.0:
            lean = 12 * math.sin(t * 30)
    elif t < 83.4:
        x, mood = H1, "smile"
    elif t < 85.4:
        x, run, mood = seg(t, 83.4, 85.4, H1, 190), t, "happy"
    elif t < 94.0:
        x, mood, wet = 190, ("oops" if t < 88.0 else "smile"), 1.0 - ease((t - 90.0) / 2.0)
    elif t < 96.0:
        x, run = seg(t, 94.0, 96.0, 190, 860), t
    elif t < 121.6:
        x = 860
        mood = "sad" if 113.0 < t < 117.0 else "happy"
    elif t < 122.8:
        x, run = seg(t, 121.6, 122.8, 860, ROCKX), t
    elif t < story.JUMPS[0]:
        x = ROCKX
    elif t < story.JUMPS[-1] + 0.8:
        x, gy = jumps(t)
        gy = min(gy, GY)
    elif t < 135.4:
        x = ROCKX + 600
    elif t < 136.2:
        x, gy = arc_pos(t, 135.4, 136.2, (ROCKX + 600, GY), (1170, GY), 50)
    elif t < 137.8:
        x = 1170
    elif t < 140.6:
        x, mood, lean = 1170, "strain", -8 + 5 * math.sin(t * 25)
        gy = GY - abs(math.sin(t * 9)) * 8
    else:
        x = 1170
        if t > 150.6:
            gy = GY - dance(t, 0.0, 20)
    return x, gy, mood, lean, run, wet


def lulu_state(t):
    """x, mood, lift, walk"""
    x, mood, lift, walk = 300, "happy", 0.0, 0.0
    if t < 96.0:
        if t < 9.0:
            lift = 4 * abs(math.sin(t * 4.2 + 1.5))
        elif 11.2 < t < 16.4:
            mood = "oops"
        elif 49.2 <= t < 55.0:
            mood = "sad"
        elif 85.4 < t < 88.0:
            mood = "oops"
        elif 59.4 < t < 63.4 or 77.6 < t < 83.4:
            mood = "smile"
    elif t < 98.0:
        x = 300
    elif t < 99.0:
        x, walk = seg(t, 98.0, 99.0, 300, ROCKX - 30), t
    elif t < 127.0:
        st, base = story.STEPS, ROCKX - 30
        k = sum(1 for s_ in st if t >= s_)
        if k == 0:
            x = base
        else:
            g = (t - st[k - 1]) / 0.5
            x = base + 18 * (k - 1) + 18 * ease(g)
            if g < 1:
                walk = t * 0.6
        mood = "sad" if 112.0 < t < 117.0 else ("strain" if 99.6 < t < 106.6 else "happy")
    elif t < 135.0:
        x, walk = lin(t, 127.0, 135.0, ROCKX + 150, 800), t * 0.6
    else:
        x = 800
        if 137.8 < t < 140.6:
            lift, mood = abs(math.sin(t * 7)) * 12, "happy"
        if t > 150.6:
            lift = dance(t, 0.4, 16)
    return x, mood, lift, walk


def mochi_state(t):
    """x, mood, lean, lift, walk, holding ou None"""
    if t < 29.6:
        return None
    x, mood, lean, lift, walk = 900, "happy", 0.0, 0.0, 0.0
    holding = not (77.0 <= t < 95.4)
    if t < 31.8:
        x, walk = seg(t, 29.6, 31.8, 1360, 900), t
    elif t < 83.4:
        if 49.2 <= t < 55.0:
            mood = "sad"
        elif 63.6 < t < 66.0:
            mood = "oops"
    elif t < 86.4:
        x, walk = seg(t, 83.4, 86.4, 900, 700), t
    elif t < 108.2:
        x = 700
        if t < 88.0:
            mood = "oops"
        elif t > 107.2:
            x = seg(t, 107.4, 108.2, 700, H2)
    elif t < 110.6:
        x, mood, lean = H2, "strain", 6 * math.sin(t * 25)
        lift = abs(math.sin(t * 9)) * 8
    elif t < 127.0:
        x = H2
        mood = "sad" if t < 117.0 else "happy"
    elif t < 135.0:
        x, walk = lin(t, 127.0, 135.0, H2, 960), t * 0.6
    else:
        x = 960
        if 137.8 < t < 140.6:
            mood, lean = "strain", 5 * math.sin(t * 25)
            lift = abs(math.sin(t * 9)) * 8
        if t > 150.6:
            lift = dance(t, 0.8, 18)
    return x, mood, lean, lift, walk, holding


def HOVER(t):
    return 640 + 40 * math.sin(t * 1.2), 285 + 12 * math.sin(t * 2.6)


def flutter_state(t, nx):
    """(x, y, wing_speed, map) ; map = None, 'flip' ou 'ok'"""
    if t < 23.4:
        return None
    if t < 25.8:
        g = (t - 23.4) / 2.4
        a, b = (1340, 150), HOVER(25.8)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16, None
    side = lambda tt: (1080 + 20 * math.sin(tt * 1.4), 330 + 10 * math.sin(tt * 2.6))
    if t < 41.0:
        return HOVER(t) + (14, None)
    if t < 42.0:
        return toward(t, 41.0, 42.0, HOVER(41.0), side(42.0)) + (16, None)
    if t < 52.4:
        return side(t) + (14, None)
    if t < 53.4:
        return toward(t, 52.4, 53.4, side(52.4), HOVER(53.4)) + (16, None)
    if t < 76.0:
        return HOVER(t) + (14, None)
    grab = (900, GY - 120)
    if t < 77.0:
        return toward(t, 76.0, 77.0, HOVER(76.0), grab) + (16, None)
    high = lambda tt: (760 + 20 * math.sin(tt * 1.3), 220 + 10 * math.sin(tt * 2.4))
    if t < 78.4:
        return toward(t, 77.0, 78.4, grab, high(78.4)) + (22, "flip")
    if t < 83.0:
        return high(t) + (18, "flip")
    left = lambda tt: (240 + 20 * math.sin(tt * 1.3), 250 + 10 * math.sin(tt * 2.4))
    if t < 85.0:
        return toward(t, 83.0, 85.0, high(83.0), left(85.0)) + (20, "flip")
    if t < 94.0:
        return left(t) + (16, "flip" if t < 93.0 else "ok")
    give = (700, GY - 120)
    if t < 95.4:
        return toward(t, 94.0, 95.4, left(94.0), give) + (20, "ok")
    if t < 96.4:
        return toward(t, 95.4, 96.4, give, HOVER(96.4)) + (16, None)
    if t < 121.6:
        return HOVER(t) + (14, None)
    ahead = lambda tt, xx: (min(1090, xx + 170), 300 + 10 * math.sin(tt * 3))
    if t < 122.4:
        return toward(t, 121.6, 122.4, HOVER(121.6), ahead(122.4, nx)) + (16, None)
    if t < 135.0:
        return ahead(t, nx) + (14, None)
    top = lambda tt: (1020 + 20 * math.sin(tt * 1.4), 300 + 10 * math.sin(tt * 2.6))
    if t < 150.6:
        if t < 135.6:
            return toward(t, 135.0, 135.6, ahead(135.0, ROCKX + 600), top(135.6)) + (16, None)
        return top(t) + (14, None)
    u = t - 150.6
    return 900 + 170 * math.sin(u * 1.4), 290 + 40 * math.sin(u * 2.8), 18, None


def mud_spots(d, lt):
    hx, hy = lt[0], lt[1] + 46
    bx, cy = hx - 50, hy + 44
    for dx, dy, r in [(-28, -12, 6), (14, 10, 7), (30, -20, 5)]:
        circ(d, bx + dx, cy + dy, r, (165, 115, 75))
    circ(d, hx - 14, hy + 2, 4, (165, 115, 75))


def petals(d, t, a):
    if a <= 0:
        return
    for i in range(40):
        r = random.Random(700 + i)
        x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.1 + i)) % 1280
        y = (r.uniform(0, 720) + t * r.uniform(35, 60)) % 740 - 10
        if r.random() < a:
            flower(d, x, y, NOTEC[i % 5], 5)


def drops(d, t):
    """Gouttes de pluie qui brillent sur l'herbe, le matin."""
    for i in range(16):
        r = random.Random(300 + i)
        x, y = r.uniform(20, 1260), r.uniform(612, 712)
        tw = math.sin(t * 3 + i * 2.1)
        if tw > 0.6:
            star(d, x, y, 7 * tw, i, (255, 255, 255))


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
    for bx, y, kk, sp in [(420, 140, 0.7, 7), (820, 90, 0.6, 10), (1200, 210, 0.5, 6)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk)
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    tops = {}

    puddle(d, PUD1, t)
    puddle(d, PUD2, t)
    drops(d, t)
    hole(d, H1, ease((t - 59.2) / 3.0))
    hole(d, H2, ease((t - 108.2) / 2.4))
    hole(d, H3, ease((t - 137.8) / 2.6))
    if t >= 70.6:
        potato(d, H1 + 70, GY + 22)

    nx, ngy, nmood, nlean, nrun, nwet = nuno_state(t)
    lx, lmood, llift, lwalk = lulu_state(t)
    ms = mochi_state(t)
    fp = flutter_state(t, nx)

    # le coffre au trésor
    if t >= 141.0:
        g = ease((t - 141.0) / 0.8)
        by = lerp(GY + 20, GY - 28, g) - 70 * math.sin(math.pi * g)
        chest(d, H3, by, ease((t - 143.6) / 0.6), t)

    if ms:
        tops["mochi"] = hamster(d, ms[0], GY, t, ms[1], talking("mochi", t), ms[2], ms[3], ms[4], ms[5])
    tops["lulu"] = lamb(d, lx, GY - max(0.0, llift), t, lmood, talking("lulu", t), False, min(0.0, llift), lwalk, 0.0)
    if t >= 11.3:
        mud_spots(d, tops["lulu"])
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, nwet, nrun)
    nhx, nhy = nx + nlean, ngy - 158
    if 63.6 <= t < 70.6:                                     # la patate
        if t < 64.2:
            px, py = arc_pos(t, 63.6, 64.2, (H1, GY), (nhx, nhy - 52), 140)
        elif t < 70.0:
            px, py = nhx, nhy - 52
        else:
            px, py = arc_pos(t, 70.0, 70.6, (nhx, nhy - 52), (H1 + 70, GY + 22), 40)
        potato(d, px, py)

    if fp:
        fx, fy = fp[0], fp[1]
        tops["flutter"] = butterfly(d, fx, fy, t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
        if fp[3]:
            small_map(d, fx, fy + 58, fp[3] == "flip")

    # ---------------- effets
    if 11.2 < t < 12.2:
        mud_splash(d, 480, GY - 10, (t - 11.2) / 1.0, 12, 50)
    if 85.4 < t < 86.4:
        mud_splash(d, 190, GY - 10, (t - 85.4) / 1.0, 12, 50)
    if 23.4 < t < 24.6 and fp:
        splash_stars(d, fp[0], fp[1], (t - 23.4) / 1.2, 6, 26)
    if 59.2 < t < 62.4:
        dirt(d, H1, t)
    if 108.2 < t < 110.6:
        dirt(d, H2, t)
    if 137.8 < t < 140.6:
        dirt(d, H3, t)
    if 63.6 < t < 64.6:
        splash_stars(d, nhx, nhy - 52, (t - 63.6) / 1.0, 6, 30)
    if 93.0 < t < 94.2 and fp:
        splash_stars(d, fp[0], fp[1] + 58, (t - 93.0) / 1.2, 6, 30)
    if 121.0 < t < 122.4:
        splash_stars(d, 640, 380, (t - 121.0) / 1.4, 10, 80)
    for j in story.JUMPS:
        if j + 0.8 < t < j + 1.4:
            g = (t - j - 0.8) / 0.6
            for sx in (-1, 1):
                circ(d, nx + sx * (50 + 40 * g), GY - 6 - 10 * g, 6 * (1 - g) + 1, (255, 255, 255))
    if 135.0 < t < 136.4:
        splash_stars(d, FLOWERX + 4, GY - 62, (t - 135.0) / 1.4, 8, 40)
    if 141.0 < t < 142.4:
        splash_stars(d, H3, GY - 40, (t - 141.0) / 1.4, 10, 70)
    if t > 143.8:                                            # les notes de la boîte à musique
        for i in range(6):
            u = ((t - 143.8) * 0.35 + i / 6) % 1
            if t - 143.8 < i * 0.5:
                continue
            x = H3 + 40 * math.sin(u * 7 + i) + (i - 2.5) * 14
            music_note(d, x, GY - 70 - 300 * u, 1.0 - 0.3 * u, NOTEC[i % 5])
    if 148.4 < t < 150.0 and ms:
        hearts(d, tops["mochi"][0], tops["mochi"][1] - 10, (t - 148.4) / 1.6)
    petals(d, t, ease((t - 150.6) / 1.5))

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "mochi", "flutter"):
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
    map_inset(d, t)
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

