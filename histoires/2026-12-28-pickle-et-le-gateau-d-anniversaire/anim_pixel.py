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


# ---------------------------------------------------------------- monde : la grande mare et la petite île, un après-midi d'été
SHORE = 610                                    # bord de la mare (à droite, c'est l'eau)
WATERY = 598                                   # surface de l'eau (au fond)
PAD1, PAD2 = (760, 652), (990, 640)            # les nénuphars
BOAT0, BOAT1 = (690, 702), (975, 662)          # le nénuphar géant (le « bateau »)
ISLX, ISLY = 1130, 632                         # la petite île de Papi Grenouille
GPX = 1185                                     # Papi Grenouille sur l'île
NUNOX, LULUX, PICKX = 420, 200, 560
STICK0 = (470, GY + 40)                         # le long bâton posé dans l'herbe
WATER, WATERD, WATERL = (95, 175, 230), (70, 145, 210), (160, 215, 250)
GRASS, GRASSD = (120, 200, 95), (95, 175, 80)
PADC, PADD = (90, 170, 85), (60, 135, 65)
NOTEC = [(255, 110, 150), (90, 170, 255), (255, 200, 50), (130, 210, 110), (190, 120, 235)]


def sunset(t):
    return ease((t - 136.0) / 22.0)


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def sky(d, t):
    g = sunset(t)
    top = lerpc((100, 175, 245), (150, 120, 200), g)
    bot = lerpc((200, 235, 255), (255, 200, 140), g)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


def sun(d, t):
    g = ease((t - 136.0) / 24.0)
    cx, cy = lerp(1110, 1060, g), lerp(110, 330, g)
    col = lerpc((255, 215, 70), (255, 165, 80), g)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 62 * math.cos(a)), P(cy + 62 * math.sin(a)),
                P(cx + 84 * math.cos(a)), P(cy + 84 * math.sin(a))], fill=lerpc((255, 205, 60), (255, 140, 70), g),
               width=P(8))
    circ(d, cx, cy, 52, col)
    circ(d, cx, cy, 45, lerpc((255, 228, 100), (255, 185, 100), g))
    for sx in (-1, 1):
        circ(d, cx + sx * 15, cy - 7, 5, (90, 60, 40))
    d.arc([P(cx - 16), P(cy - 2), P(cx + 16), P(cy + 20)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 27, cy + 9, 7, (255, 170, 120))
    circ(d, cx + 27, cy + 9, 7, (255, 170, 120))


def flower(d, x, y, col, r=7):
    for k in range(5):
        a = k * 2 * math.pi / 5
        circ(d, x + r * math.cos(a), y + r * math.sin(a), r * 0.75, col)
    circ(d, x, y, r * 0.6, (255, 220, 70))


def tree(d, x, y, h):
    d.rectangle([P(x - 8), P(y - h * 0.45), P(x + 8), P(y)], fill=(120, 85, 55))
    for dx, dy, r in [(-22, -0.55, 28), (22, -0.55, 28), (0, -0.8, 34)]:
        circ(d, x + dx, y + dy * h, r, (70, 150, 85))
    circ(d, x - 8, y - 0.85 * h, 12, (100, 180, 100))


def reeds(d, x, y, n=5, seed=1, h=70):
    r = random.Random(seed)
    for i in range(n):
        xx = x + (i - n / 2) * 11 + r.uniform(-3, 3)
        hh = h * r.uniform(0.75, 1.15)
        tilt = r.uniform(-8, 8)
        d.line([P(xx), P(y), P(xx + tilt), P(y - hh)], fill=(80, 150, 70), width=P(4))
        if i % 2 == 0:
            d.rounded_rectangle([P(xx + tilt - 5), P(y - hh - 4), P(xx + tilt + 5), P(y - hh + 22)], radius=P(4),
                                fill=(150, 95, 55))
        else:
            d.polygon([(P(xx), P(y - 10)), (P(xx + tilt * 2.2 + 14), P(y - hh * 0.8)), (P(xx + 5), P(y - 14))],
                      fill=(100, 175, 85))


def shore_x(y):
    return SHORE - 0.32 * (y - WATERY) + 8 * math.sin(y * 0.05)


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
            kk = 0.35
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
    for cx, cy, rx, ry, c in [(250, 606, 380, 46, (140, 205, 110)), (820, 600, 420, 52, (150, 212, 118)),
                              (1200, 606, 300, 44, (140, 205, 110))]:
        ell(d, cx, cy, rx, ry, c)
    for x, hh in [(60, 120), (880, 100), (960, 120), (1250, 110)]:
        tree(d, x, 604, hh)
    # la grange rouge de Lulu, au loin
    gx, gy = 700, 592
    d.rectangle([P(gx - 30), P(gy - 36), P(gx + 30), P(gy)], fill=(200, 70, 70))
    d.polygon([(P(gx - 38), P(gy - 34)), (P(gx + 38), P(gy - 34)), (P(gx), P(gy - 62))], fill=(120, 60, 60))
    d.rectangle([P(gx - 9), P(gy - 22), P(gx + 9), P(gy)], fill=(250, 245, 240))
    d.rectangle([0, P(600), int(W * S), int(H * S)], fill=GRASS)
    for i in range(4):
        d.rectangle([0, P(616 + i * 26), int(W * S), int(H * S)], fill=lerpc(GRASS, GRASSD, (i + 1) / 6))
    # la mare
    pts = [(P(shore_x(y)), P(y)) for y in range(WATERY, 724, 6)]
    pts += [(P(1290), P(724)), (P(1290), P(WATERY))]
    d.polygon(pts, fill=WATER)
    for i in range(3):
        y0 = WATERY + 14 + i * 34
        pts = [(P(shore_x(y) + 6), P(y)) for y in range(y0, 724, 6)] + [(P(1290), P(724)), (P(1290), P(y0))]
        d.polygon(pts, fill=lerpc(WATER, WATERD, (i + 1) / 4))
    d.line([(P(shore_x(y)), P(y)) for y in range(WATERY, 724, 6)], fill=(150, 120, 80), width=P(5))
    # la petite île
    ell(d, ISLX, ISLY + 10, 135, 30, (150, 120, 80))
    ell(d, ISLX, ISLY, 128, 26, GRASS)
    ell(d, ISLX - 10, ISLY - 6, 110, 18, (135, 210, 105))
    for dx, c in [(-90, (255, 255, 255)), (-40, (255, 140, 180)), (60, (255, 230, 80)), (100, (190, 140, 240))]:
        flower(d, ISLX + dx, ISLY - 4, c, 6)
    reeds(d, ISLX + 115, ISLY + 6, 4, 9, 60)
    # fleurs dans l'herbe
    rng = random.Random(11)
    for _ in range(26):
        x, y = rng.uniform(10, 590), rng.uniform(612, 715)
        if x > shore_x(y) - 20:
            continue
        flower(d, x, y, rng.choice([(255, 255, 255), (255, 150, 190), (255, 225, 80), (190, 140, 240)]), 5)
    for _ in range(40):
        x, y = rng.uniform(0, 600), rng.uniform(612, 716)
        if x > shore_x(y) - 10:
            continue
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(85, 160, 70), width=P(3))
    # les roseaux au bord (derrière)
    reeds(d, SHORE + 10, WATERY + 14, 6, 3, 80)
    return img


def front_reeds(d, t):
    """Les roseaux du premier plan, devant le nénuphar géant."""
    sw = 3 * math.sin(t * 1.4)
    r = random.Random(4)
    for i in range(7):
        x = 588 + i * 12 + r.uniform(-4, 4)
        hh = r.uniform(55, 85)
        d.line([P(x), P(724), P(x + sw + r.uniform(-6, 6)), P(724 - hh)], fill=(70, 140, 60), width=P(5))
        if i % 2 == 0:
            d.rounded_rectangle([P(x + sw - 6), P(724 - hh - 6), P(x + sw + 6), P(724 - hh + 24)], radius=P(5),
                                fill=(150, 95, 55))
        else:
            d.polygon([(P(x), P(720)), (P(x + 28 + sw), P(724 - hh * 0.8)), (P(x + 6), P(714))], fill=(95, 170, 80))


def pad(d, x, y, rx=50, ry=14, bloom=0.0, rot=0.0):
    ell(d, x, y + 3, rx + 2, ry + 2, PADD)
    ell(d, x, y, rx, ry, PADC)
    a = rot + 0.3
    d.polygon([(P(x), P(y)), (P(x + rx * 1.1 * math.cos(a)), P(y + ry * 1.1 * math.sin(a))),
               (P(x + rx * 1.1 * math.cos(a + 0.45)), P(y + ry * 1.1 * math.sin(a + 0.45)))], fill=WATER)
    for k in range(3):
        aa = rot + 1.6 + k * 1.3
        d.line([P(x), P(y), P(x + rx * 0.7 * math.cos(aa)), P(y + ry * 0.7 * math.sin(aa))], fill=(120, 195, 110),
               width=P(2))
    if bloom > 0.02:                                          # une fleur de nénuphar rose
        fx, fy = x - rx * 0.35, y - 6
        for k in range(6):
            aa = -math.pi / 2 + (k - 2.5) * 0.45
            L = 18 * bloom
            d.polygon([(P(fx), P(fy)), (P(fx + L * math.cos(aa - 0.2)), P(fy + L * math.sin(aa - 0.2))),
                       (P(fx + L * 1.2 * math.cos(aa)), P(fy + L * 1.2 * math.sin(aa))),
                       (P(fx + L * math.cos(aa + 0.2)), P(fy + L * math.sin(aa + 0.2)))],
                      fill=(255, 150, 190) if k % 2 else (255, 185, 210))
        circ(d, fx, fy - 3, 4 * bloom, (255, 220, 70))


def ripples(d, t, x, y, rx, n=2, ph=0.0):
    for i in range(n):
        u = ((t * 0.5 + ph + i / n) % 1)
        r = rx * (1.0 + 0.6 * u)
        d.arc([P(x - r), P(y - r * 0.28), P(x + r), P(y + r * 0.28)], 20, 160, fill=WATERL, width=P(3))


def water_sparkles(d, t):
    for i in range(14):
        r = random.Random(300 + i)
        y = r.uniform(612, 715)
        x = r.uniform(shore_x(y) + 30, 1270)
        tw = math.sin(t * 3 + i * 2.1)
        if tw > 0.6 and not (ISLX - 140 < x < ISLX + 140 and y < ISLY + 30):
            d.line([P(x - 9 * tw), P(y), P(x + 9 * tw), P(y)], fill=(235, 248, 255), width=P(3))


def water_front(d, x, y0, w=110):
    """De l'eau devant quelqu'un qui est dans la mare."""
    d.rectangle([P(x - w), P(y0), P(x + w), P(724)], fill=WATERD)
    d.rectangle([P(x - w), P(y0), P(x + w), P(y0 + 5)], fill=WATER)
    for k in range(5):
        xx = x - w + 20 + k * (2 * w - 40) / 4
        d.arc([P(xx - 18), P(y0 - 4), P(xx + 18), P(y0 + 8)], 20, 160, fill=WATERL, width=P(3))


def splash(d, cx, cy, g, n=12, rr=30):
    if not 0 < g < 1:
        return
    for i in range(n):
        a = math.pi + (i + 0.5) * math.pi / n
        rad = rr + 110 * g
        circ(d, cx + rad * math.cos(a), cy + rad * 0.9 * math.sin(a) + 160 * g * g, 9 * (1 - g) + 2,
             WATERL if i % 2 else (255, 255, 255))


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


def notes(d, t, x, y, t0, n=4):
    for i in range(n):
        u = ((t - t0) * 0.5 + i / n) % 1
        if t < t0 + i * 0.4:
            continue
        nx, ny = x + 30 * math.sin(u * 6 + i) + (i - n / 2) * 18, y - 110 * u
        c = NOTEC[i % 5]
        circ(d, nx, ny, 7, c)
        d.line([P(nx + 6), P(ny), P(nx + 6), P(ny - 24)], fill=c, width=P(3))
        d.line([P(nx + 6), P(ny - 24), P(nx + 16), P(ny - 16)], fill=c, width=P(3))


def confetti(d, t, a):
    if a <= 0:
        return
    for i in range(40):
        r = random.Random(700 + i)
        x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.1 + i)) % 1280
        y = (r.uniform(0, 720) + t * r.uniform(35, 60)) % 740 - 10
        if r.random() < a:
            if i % 2:
                star(d, x, y, 8, t * 2 + i, NOTEC[i % 5])
            else:
                flower(d, x, y, NOTEC[i % 5], 5)


def blow_wind(d, t, x, y, a, n=4):
    """Petits traits de souffle qui partent vers la droite."""
    if a <= 0:
        return
    for i in range(n):
        u = (t * 1.6 + i / n) % 1
        xx = x + 30 + 220 * u
        yy = y + (i - n / 2) * 14 + 6 * math.sin(t * 5 + i)
        ln = 40 * a * (1 - u * 0.5)
        d.line([P(xx), P(yy), P(xx + ln), P(yy)], fill=(255, 255, 255), width=P(4))


# ---------------------------------------------------------------- le cupcake
def cupcake(d, x, y, k=1.0, candle=True, t=0.0):
    """y = le bas du cupcake."""
    Q = lambda v: v * k
    d.polygon([(P(x - Q(17)), P(y - Q(20))), (P(x + Q(17)), P(y - Q(20))), (P(x + Q(12)), P(y)),
               (P(x - Q(12)), P(y))], fill=(110, 185, 240))
    for j in (-8, 0, 8):
        d.line([P(x + Q(j)), P(y - Q(19)), P(x + Q(j * 0.75)), P(y - Q(1))], fill=(70, 150, 215),
               width=max(1, P(Q(3))))
    for dx, dy, r in [(-11, -24, 9), (11, -24, 9), (0, -30, 11)]:
        circ(d, x + Q(dx), y + Q(dy), Q(r), (255, 160, 195))
    circ(d, x - Q(5), y - Q(33), Q(3), (255, 220, 235))
    for dx, dy, c in [(-10, -24, (255, 230, 80)), (8, -26, (130, 210, 255)), (-2, -30, (255, 255, 255))]:
        circ(d, x + Q(dx), y + Q(dy), max(1, Q(2)), c)
    if candle:
        d.rectangle([P(x - Q(3)), P(y - Q(52)), P(x + Q(3)), P(y - Q(38))], fill=(255, 240, 140))
        d.line([P(x - Q(3)), P(y - Q(44)), P(x + Q(3)), P(y - Q(47))], fill=(255, 120, 150), width=max(1, P(Q(2))))
        fl = 1 + 0.15 * math.sin(t * 18)
        ell(d, x, y - Q(57), Q(4), Q(6) * fl, (255, 170, 50))
        ell(d, x, y - Q(56), Q(2), Q(3.5) * fl, (255, 240, 150))
    else:
        circ(d, x, y - Q(40), Q(6), (230, 50, 70))
        circ(d, x - Q(2), y - Q(42), Q(2), (255, 160, 170))


# ---------------------------------------------------------------- l'invitée : Pickle la petite grenouille
FR, FRD, FRB = (110, 195, 80), (75, 155, 60), (240, 240, 170)
BOOT, BOOTL = (255, 115, 165), (255, 175, 205)


def frog(d, x, gy, t, mood="smile", talk=0.0, k=1.0, col=FR, cold=FRD, boots=BOOT, bootl=BOOTL,
         bow=(255, 120, 170), grandpa=False, hold=False, wave=0.0, air=0.0):
    """Une grenouille de face. Renvoie le haut de la tête."""
    Q = lambda v: v * k
    # pattes arrière
    for sx in (-1, 1):
        if air > 0.3:
            d.line([P(x + sx * Q(20)), P(gy - Q(30)), P(x + sx * Q(26)), P(gy - Q(4))], fill=cold, width=max(1, P(Q(12))))
        else:
            ell(d, x + sx * Q(32), gy - Q(16), Q(17), Q(13), cold)
    # bottes de pluie
    if boots:
        for sx in (-1, 1):
            bx = x + sx * Q(24 if air <= 0.3 else 27)
            d.rounded_rectangle([P(bx - Q(11)), P(gy - Q(20)), P(bx + Q(11)), P(gy)], radius=P(Q(5)), fill=boots)
            d.rectangle([P(bx - Q(11)), P(gy - Q(20)), P(bx + Q(11)), P(gy - Q(15))], fill=bootl)
    else:
        for sx in (-1, 1):
            ell(d, x + sx * Q(24), gy - Q(3), Q(14), Q(5), cold)
    # corps et ventre
    ell(d, x, gy - Q(36), Q(37), Q(31), cold)
    ell(d, x, gy - Q(37), Q(35), Q(29), col)
    ell(d, x, gy - Q(31), Q(24), Q(21), FRB)
    # tête
    hy = gy - Q(76)
    ell(d, x, hy, Q(44), Q(27), cold)
    ell(d, x, hy - Q(1), Q(42), Q(25), col)
    for sx in (-1, 1):
        circ(d, x + sx * Q(22), hy - Q(23), Q(16), cold)
        circ(d, x + sx * Q(22), hy - Q(24), Q(15), col)
        circ(d, x + sx * Q(22), hy - Q(24), Q(11), (255, 255, 255))
    eyes(d, x, hy - Q(24), Q(22), Q(7), mood, t, 2.1 if not grandpa else 0.4)
    if grandpa:                                             # lunettes rondes et sourcils blancs
        for sx in (-1, 1):
            d.ellipse([P(x + sx * Q(22) - Q(13)), P(hy - Q(37)), P(x + sx * Q(22) + Q(13)), P(hy - Q(11))],
                      outline=(90, 70, 60), width=max(1, P(Q(3))))
            ell(d, x + sx * Q(24), hy - Q(42), Q(11), Q(4), (255, 255, 255))
        d.line([P(x - Q(9)), P(hy - Q(24)), P(x + Q(9)), P(hy - Q(24))], fill=(90, 70, 60), width=max(1, P(Q(3))))
    # bouche
    if talk > 0.02:
        ell(d, x, hy + Q(10), Q(14), Q(3) + Q(9) * talk, (150, 55, 70))
    elif mood == "puff":
        circ(d, x, hy + Q(10), Q(6), (150, 55, 70))
    elif mood in ("happy", "closed"):
        d.pieslice([P(x - Q(20)), P(hy - Q(2)), P(x + Q(20)), P(hy + Q(16))], 0, 180, fill=(150, 55, 70))
    elif mood in ("oops", "dizzy"):
        ell(d, x, hy + Q(10), Q(8), Q(6), (150, 55, 70))
    elif mood == "sad":
        d.arc([P(x - Q(16)), P(hy + Q(6)), P(x + Q(16)), P(hy + Q(20))], 200, 340, fill=INK, width=max(1, P(Q(4))))
    elif mood == "strain":
        d.line([P(x - Q(14)), P(hy + Q(10)), P(x + Q(14)), P(hy + Q(10))], fill=INK, width=max(1, P(Q(4))))
    else:
        d.arc([P(x - Q(24)), P(hy - Q(8)), P(x + Q(24)), P(hy + Q(12))], 25, 155, fill=INK, width=max(1, P(Q(4))))
    for sx in (-1, 1):
        circ(d, x + sx * Q(33), hy + Q(6), Q(6), (255, 160, 170))
        circ(d, x + sx * Q(5), hy - Q(6), max(1, Q(2)), cold)
    # bras
    for sx in (-1, 1):
        if hold:
            d.line([P(x + sx * Q(30)), P(gy - Q(48)), P(x + sx * Q(15)), P(gy - Q(26))], fill=cold,
                   width=max(1, P(Q(8))))
            circ(d, x + sx * Q(15), gy - Q(25), Q(6), col)
        elif sx == 1 and wave > 0:
            a = math.radians(-60 - 30 * math.sin(t * 10)) * wave
            ex, ey = x + Q(32) + Q(28) * math.cos(a), gy - Q(50) + Q(28) * math.sin(a)
            d.line([P(x + Q(30)), P(gy - Q(48)), P(ex), P(ey)], fill=cold, width=max(1, P(Q(8))))
            circ(d, ex, ey, Q(6), col)
        else:
            d.line([P(x + sx * Q(31)), P(gy - Q(48)), P(x + sx * Q(38)), P(gy - Q(22))], fill=cold,
                   width=max(1, P(Q(8))))
            circ(d, x + sx * Q(38), gy - Q(21), Q(6), col)
    top = hy - Q(40)
    if grandpa:                                             # chapeau de fête rayé
        hx0, hb = x, hy - Q(22)
        d.polygon([(P(hx0 - Q(14)), P(hb)), (P(hx0 + Q(14)), P(hb)), (P(hx0), P(hb - Q(40)))], fill=(90, 150, 240))
        for j in range(3):
            yy = hb - Q(8) - j * Q(11)
            ww = Q(14) * (1 - (hb - yy) / Q(40))
            d.line([P(hx0 - ww), P(yy), P(hx0 + ww), P(yy)], fill=(255, 220, 70), width=max(1, P(Q(3))))
        circ(d, hx0, hb - Q(41), Q(6), (255, 120, 150))
        top = hb - Q(48)
    elif bow:                                               # petit nœud entre les yeux
        bx, by = x, hy - Q(36)
        d.polygon([(P(bx), P(by)), (P(bx - Q(12)), P(by - Q(7))), (P(bx - Q(12)), P(by + Q(7)))], fill=bow)
        d.polygon([(P(bx), P(by)), (P(bx + Q(12)), P(by - Q(7))), (P(bx + Q(12)), P(by + Q(7)))], fill=bow)
        circ(d, bx, by, Q(4), lerpc(bow, (255, 255, 255), 0.3))
    return x, top


# ---------------------------------------------------------------- états des personnages
def nuno_state(t):
    """x, gy, mood, lean, run, inwater, wet"""
    x, gy, mood, lean, run, inw, wet = NUNOX, GY, "happy", 0.0, 0.0, False, 0.0
    if t < 7.4:
        gy = GY - hop(t, 0.9, 0.6, 30)
    elif t < 8.6:
        gy = GY - hop(t, 8.1, 0.9, 40)
        lean = -6 * ease((t - 7.4) / 0.7)
    elif t < 9.2:
        lean = -6 + 12 * ease((t - 8.6) / 0.2)
        if t > 8.8:
            lean = 6 * (1 - ease((t - 8.8) / 0.4))
    elif t < 13.0:
        mood = "oops"
    elif 40.0 < t < 45.2:
        mood = "smile"
    elif 48.6 <= t < 53.2:
        mood = "sad"
    elif 57.4 <= t < 58.6:
        x, run = seg(t, 57.4, 58.6, NUNOX, 480), t
    elif 58.6 <= t < 59.6:
        x, gy = arc_pos(t, 58.6, 59.6, (480, GY), (PAD1[0], PAD1[1] - 4), 150)
        mood = "happy"
    elif 59.6 <= t < 60.4:
        g = ease((t - 59.6) / 0.8)
        x, gy, mood = PAD1[0], lerp(PAD1[1] - 4, 706, g), "oops"
        inw = g > 0.3
    elif 60.4 <= t < 64.6:
        x, gy, inw = PAD1[0], 706 + 3 * math.sin(t * 3), True
        mood = "oops" if t < 62.0 else "smile"
        wet = 1.0
    elif 64.6 <= t < 65.4:
        x, gy = arc_pos(t, 64.6, 65.4, (PAD1[0], 706), (500, GY), 120)
        inw, wet = (t < 64.9), 1.0
    elif 65.4 <= t < 66.6:
        x, run, wet = seg(t, 65.4, 66.6, 500, NUNOX), t, 1.0
    elif 66.6 <= t < 76.0:
        wet = 1.0 - ease((t - 70.0) / 6.0)
        mood = "happy" if t < 70 else "smile"
    elif 85.4 <= t < 89.0:
        mood = "oops"
    elif 111.0 < t < 113.4:
        mood = "oops"
    elif 113.6 < t < 116.0:
        mood = "sad"
    elif 132.8 <= t < 140.8:
        mood = "puff"
        lean = 4 * math.sin(t * 2)
    elif t >= 153.0:
        gy = GY - dance(t, 0.0, 20)
    return x, gy, mood, lean, run, inw, wet


def lulu_state(t):
    """x, mood, lift, walk, stick (tip) ou None"""
    x, mood, lift, walk, stick = LULUX, "happy", 0.0, 0.0, None
    if t < 6.0:
        lift = 4 * abs(math.sin(t * 4.2 + 1.5))
    elif t < 6.8:
        lift = hop(t, 6.2, 0.6, 22)
    elif t < 13.0:
        mood = "oops" if t > 10.0 else "happy"
    elif 48.6 <= t < 53.2:
        mood = "sad"
    elif 59.6 < t < 64.0 or 85.4 < t < 89.0:
        mood = "oops"
    elif 101.6 <= t < 104.0:
        x, walk = seg(t, 101.6, 104.0, LULUX, 545), t
    elif t >= 104.0:
        x = 545
        if t < 110.4:
            mood = "strain" if t > 105.0 else "smile"
            g = ease((t - 105.0) / 5.0)
            stick = (lerp(PAD1[0] - 46, 810, g), PAD1[1] - 4)
        elif t < 111.2:
            g = (t - 110.4) / 0.8
            mood = "oops"
            stick = (810 - 30 * g, PAD1[1] - 4 - 70 * math.sin(math.pi * g) + 20 * math.sin(t * 40) * (1 - g))
            lift = -8 * math.sin(math.pi * g)
        elif t < 113.4:
            mood = "oops"
        elif t < 116.0:
            mood = "sad"
        elif 132.8 <= t < 140.8:
            mood = "puff"
        elif t >= 153.0:
            lift = dance(t, 0.4, 16)
    return x, mood, lift, walk, stick


def pads(t):
    """Positions des deux nénuphars (Lulu les pousse)."""
    g = ease((t - 105.0) / 5.0) if t < 112.0 else 1 - ease((t - 112.0) / 12.0)
    b1 = 2 * math.sin(t * 1.3)
    b2 = 2 * math.sin(t * 1.1 + 1)
    p1 = (lerp(PAD1[0], 856, g), PAD1[1] + b1)
    p2 = (lerp(PAD2[0], 1050, ease((t - 106.0) / 4.5)) if t < 112.0 else lerp(1050, PAD2[0], ease((t - 112.0) / 12.0)),
          PAD2[1] + b2)
    sink = 0.0
    if 59.6 <= t < 65.0:
        sink = ease((t - 59.6) / 0.6)
    elif 65.0 <= t < 66.0:
        sink = 1 - ease((t - 65.0) / 1.0)
    return p1, p2, sink


def boat_pos(t):
    if t < 133.4:
        return BOAT0[0], BOAT0[1] + 2 * math.sin(t * 1.2)
    g = ease((t - 133.4) / 7.2)
    return lerp(BOAT0[0], BOAT1[0], g), lerp(BOAT0[1], BOAT1[1], g) + 3 * math.sin(t * 2)


def pickle_state(t):
    """dict x, gy, mood, hold, wave, air"""
    s = dict(x=PICKX, gy=GY, mood="happy", hold=True, wave=0.0, air=0.0, hidden=False)
    p1, p2, _ = pads(t)
    if t < 16.4:
        s["x"], s["gy"], s["hidden"] = 640, GY + 60, True
    elif t < 17.0:
        g = (t - 16.4) / 0.6
        s["x"], s["gy"] = arc_pos(t, 16.4, 17.0, (640, WATERY + 30), (p1[0] + 18, p1[1] - 4), 100)
        s["air"] = 1.0
    elif t < 21.4:
        s["x"], s["gy"] = p1[0] + 18, p1[1] - 4
        if 17.9 < t < 18.4:
            s["gy"] -= hop(t, 18.15, 0.5, 16)
    elif t < 22.4:
        s["x"], s["gy"] = arc_pos(t, 21.4, 22.4, (p1[0] + 18, p1[1] - 4), (PICKX, GY), 110)
        s["air"] = 1.0
    elif t < 46.0:
        if 30.9 < t < 33.0 or 48.6 < t:
            s["mood"] = "smile"
        if 37.0 < t < 40.6:
            s["hold"] = False
            s["wave"] = 1.0
    elif t < 46.8:
        s["x"], s["gy"] = arc_pos(t, 46.0, 46.8, (PICKX, GY), (p1[0] + 10, p1[1] - 4), 90)
        s["air"] = 1.0
    elif t < 51.8:
        s["x"], s["gy"] = p1[0] + 10 + (6 * math.sin(t * 14) if 47.4 < t < 48.4 else 0), p1[1] - 4
        s["mood"] = "strain" if t < 48.6 else "sad"
    elif t < 52.6:
        s["x"], s["gy"] = arc_pos(t, 51.8, 52.6, (p1[0] + 10, p1[1] - 4), (PICKX, GY), 90)
        s["air"], s["mood"] = 1.0, "sad"
    elif t < 91.0:
        s["mood"] = "sad" if t < 53.4 else ("oops" if 59.6 < t < 62.0 else "happy")
        if t >= 79.4:
            s["hold"] = False
            s["mood"] = "oops" if 84.0 < t < 89.4 else "smile"
    elif t < 92.4:
        mid = (450, GY)
        s["x"], s["gy"] = (arc_pos(t, 91.0, 91.7, (PICKX, GY), mid, 60) if t < 91.7 else
                           arc_pos(t, 91.7, 92.4, mid, (312, GY), 60))
        s["air"], s["hold"] = 0.6, False
    elif t < 127.4:
        s["x"] = 312
        s["hold"] = t >= 99.4
        if t < 99.4:
            s["mood"] = "smile"
        elif 111.0 < t < 113.4:
            s["mood"] = "oops"
        elif 113.4 < t < 118.0:
            s["mood"] = "sad"
    elif t < 128.4:
        bx, by = boat_pos(t)
        s["x"], s["gy"] = arc_pos(t, 127.4, 128.4, (312, GY), (bx, by - 4), 230)
        s["air"] = 1.0
    elif t < 140.8:
        bx, by = boat_pos(t)
        s["x"], s["gy"] = bx, by - 4
        if 132.8 < t < 137.4:
            s["mood"] = "smile"
    elif t < 141.6:
        bx, by = boat_pos(t)
        s["x"], s["gy"] = arc_pos(t, 140.8, 141.6, (bx, by - 4), (1075, ISLY + 2), 90)
        s["air"] = 1.0
    else:
        s["x"], s["gy"] = 1075, ISLY + 2
        s["hold"] = t < 142.6
        if t >= 153.0:
            s["gy"] -= dance(t, 0.7, 18)
        elif 149.0 < t < 153.0:
            s["wave"] = 1.0
    return s


def cupcake_pos(t, ps, fp, lulu_top):
    """(x, bas, k, candle) du cupcake, ou None."""
    hold = lambda s: (s["x"], s["gy"] - 22, 0.9)
    if t < 79.4:
        return hold(ps)
    if t < 88.4:
        return fp[0], fp[1] + 64, 0.9
    if t < 89.0:
        g = ease((t - 88.4) / 0.6)
        return fp[0], lerp(fp[1] + 64, lulu_top[1] + 14, g), 0.9
    if t < 98.4:
        return lulu_top[0] + 2, lulu_top[1] + 14, 0.9
    if t < 99.4:
        x, y = arc_pos(t, 98.4, 99.4, (lulu_top[0] + 2, lulu_top[1] + 14), (312, GY - 22), 40)
        return x, y, 0.9
    gb = ISLY + 2 - 26 - (dance(t, 0.2, 10) if t > 153.0 else 0)
    if t < 142.6:
        return hold(ps)
    if t < 143.4:
        x, y = arc_pos(t, 142.6, 143.4, (ps["x"], ps["gy"] - 22), (GPX, gb), 40)
        return x, y, lerp(0.9, 1.1, (t - 142.6) / 0.8)
    return GPX, gb, 1.1


def HOVER(t):
    return 470 + 40 * math.sin(t * 1.2), 320 + 12 * math.sin(t * 2.6)


def flutter_state(t, ps):
    """(x, y, wing_speed)"""
    above_p = lambda tt: (PICKX, GY - 220 + 6 * math.sin(tt * 3))
    if t < 76.8:
        return HOVER(t) + (14,)
    if t < 79.4:
        return toward(t, 76.8, 79.4, HOVER(76.8), above_p(79.4)) + (16,)
    # le cupcake est lourd : elle part vers l'île en descendant, puis fait demi-tour
    K = [(79.4, (PICKX, GY - 220)), (82.6, (760, 470)), (85.4, (880, 520)), (88.4, (250, 330))]
    if t < 88.4:
        for (t0, a), (t1, b) in zip(K, K[1:]):
            if t0 <= t < t1:
                x, y = toward(t, t0, t1, a, b)
        return x, y + 10 * math.sin(t * 9), 34
    above_l = lambda tt: (250 + 30 * math.sin(tt * 1.4), 330 + 10 * math.sin(tt * 2.6))
    if t < 99.0:
        return above_l(t) + (14,)
    if t < 100.4:
        return toward(t, 99.0, 100.4, above_l(99.0), HOVER(100.4)) + (16,)
    high = lambda tt: (720 + 30 * math.sin(tt * 1.2), 180 + 10 * math.sin(tt * 2.4))
    if t < 115.0:
        return HOVER(t) + (14,)
    if t < 117.6:
        return toward(t, 115.0, 117.6, HOVER(115.0), high(117.6)) + (16,)
    if t < 126.0:
        return high(t) + (14,)
    behind = lambda tt: (boat_pos(tt)[0] - 90, boat_pos(tt)[1] - 120 + 8 * math.sin(tt * 4))
    if t < 129.0:
        return toward(t, 126.0, 129.0, high(126.0), behind(129.0)) + (16,)
    if t < 141.0:
        return behind(t) + ((36,) if t > 132.8 else (14,))
    mid = lambda tt: (900 + 40 * math.sin(tt * 1.2), 360 + 12 * math.sin(tt * 2.6))
    if t < 143.0:
        return toward(t, 141.0, 143.0, behind(141.0), mid(143.0)) + (16,)
    if t < 153.0:
        return mid(t) + (14,)
    u = t - 153.0
    return 760 + 220 * math.sin(u * 1.3), 330 + 50 * math.sin(u * 2.6), 18


def ball_pos(t):
    """(x, y, rotation) du ballon de Lulu."""
    by = GY - 25
    b0 = 300
    p1, _, _ = pads(t)
    if t < 6.2:
        return b0, by, 0.0
    if t < 7.6:
        x, y = arc_pos(t, 6.2, 7.6, (b0, by), (NUNOX, 445), 120)
        return x, y, t * 6
    if t < 8.6:                                              # le ballon rebondit sur la tête de Nuno
        x, y = arc_pos(t, 7.6, 8.6, (NUNOX, 445), (NUNOX + 4, 436), 70)
        return x, y, t * 6
    if t < 10.6:
        x, y = arc_pos(t, 8.6, 10.6, (NUNOX + 4, 436), (p1[0] - 10, p1[1] - 22), 200)
        return x, y, t * 8
    if t < 18.15:
        return p1[0] - 10, p1[1] - 22, 0.3
    if t < 20.0:
        x, y = arc_pos(t, 18.15, 20.0, (p1[0] - 10, p1[1] - 22), (b0, by), 220)
        return x, y, -t * 8
    return b0, by, 0.0


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    sun(d, t)
    for bx, y, kk, sp in [(420, 140, 0.7, 12), (820, 90, 0.6, 16), (1200, 210, 0.5, 10)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk, lerpc((250, 252, 255), (255, 215, 205), sunset(t)))
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    tops = {}
    water_sparkles(d, t)

    p1, p2, sink = pads(t)
    bloom = ease((t - 151.0) / 1.5)
    ripples(d, t, p2[0], p2[1] + 4, 52, 2, 0.3)
    pad(d, p2[0], p2[1], 52, 14, bloom, 0.8)
    if sink < 0.95:
        ripples(d, t, p1[0], p1[1] + 4, 50, 2, 0.0)
        pad(d, p1[0], p1[1] + 20 * sink, 50, 14 * (1 - sink * 0.5), bloom, 0.0)
    bx0, by0 = boat_pos(t)
    ripples(d, t, bx0, by0 + 6, 84, 2, 0.6)
    pad(d, bx0, by0, 84, 22, bloom, 2.2)

    # Papi Grenouille sur son île
    gmood = "smile"
    if 141.0 < t:
        gmood = "happy"
    gwave = 1.0 if 37.0 < t < 40.6 or 141.0 < t < 142.6 else 0.0
    ggy = ISLY + 2 - (dance(t, 0.2, 10) if t > 153.0 else 0)
    tops["grandpa"] = frog(d, GPX, ggy, t, gmood, talking("grandpa", t), 1.12, (130, 185, 95), (95, 145, 70),
                           None, None, None, True, t >= 143.4, gwave)
    # les petits cousins qui sortent de l'eau pour chanter
    for i, (cx0, c, tc) in enumerate([(p2[0], (90, 170, 255), 149.4), (PAD1[0], (255, 210, 60), 149.9)]):
        if t > tc:
            g = ease((t - tc) / 0.6)
            cy = (p2[1] if i == 0 else p1[1]) - 4
            cxx = p2[0] if i == 0 else p1[0]
            yy = lerp(cy + 40, cy, g) - hop(t, tc + 0.3, 0.6, 40) - (dance(t, i * 0.5, 12) if t > 153 else 0)
            frog(d, cxx, yy, t, "happy" if t < 150.6 else ("smile" if int(t * 2) % 2 else "happy"),
                 0.6 * abs(math.sin(t * 6)) if 150.0 < t < 153.0 else 0.0, 0.6, (120, 200, 90), (85, 160, 65),
                 None, None, c)
            if g < 1:
                water_front(d, cxx, cy - 2, 34)
            if 150.0 < t < 160.0:
                notes(d, t, cxx, cy - 80, 150.0 + i * 0.3, 3)

    # le long bâton dans l'herbe
    lx, lmood, llift, lwalk, stick = lulu_state(t)
    if t < 104.0 or t >= 111.2:
        sx0, sy0 = STICK0 if t < 104.0 else (640, GY + 14)
        d.line([P(sx0 - 60), P(sy0), P(sx0 + 120), P(sy0 - 6)], fill=(150, 105, 60), width=P(7))

    nx, ngy, nmood, nlean, nrun, ninw, nwet = nuno_state(t)
    ps = pickle_state(t)
    fp = flutter_state(t, ps)

    bx, byy, brot = ball_pos(t)
    ball_back = t < 6.2 or 10.6 <= t < 18.15 or t >= 20.0
    if ball_back:
        ball(d, bx, byy, brot)

    if not ps["hidden"]:
        tops["pickle"] = frog(d, ps["x"], ps["gy"], t, ps["mood"], talking("pickle", t), 1.0, hold=ps["hold"],
                              wave=ps["wave"], air=ps["air"])
    else:
        tops["pickle"] = (ps["x"], ps["gy"] - 116)

    def draw_lulu():
        tops["lulu"] = lamb(d, lx, GY - max(0.0, llift), t, lmood, talking("lulu", t), False, min(0.0, llift),
                            lwalk, 0.0)
    lulu_front = 100.0 < t < 160.0
    if not lulu_front:
        draw_lulu()
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, nwet, nrun)
    if ninw:
        water_front(d, nx, PAD1[1] + 2, 100)
    if lulu_front:
        draw_lulu()
    if stick:
        mx, my = tops["lulu"][0] + 14, tops["lulu"][1] + 66
        d.line([P(mx), P(my), P(stick[0]), P(stick[1])], fill=(150, 105, 60), width=P(7))
    front_reeds(d, t)

    if not ball_back:
        ball(d, bx, byy, brot)

    cp = cupcake_pos(t, ps, fp, tops["lulu"])
    if cp and not ps["hidden"]:
        cupcake(d, cp[0], cp[1], cp[2], True, t)
    if cp and ps["hidden"]:
        pass

    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])

    # ---------------- effets
    if 59.8 < t < 61.0:
        splash(d, PAD1[0], PAD1[1], (t - 59.8) / 1.2, 12, 40)
    if 64.6 < t < 65.4:
        splash(d, PAD1[0], PAD1[1], (t - 64.6) / 0.8, 8, 30)
    if 16.3 < t < 17.0:
        splash(d, 650, WATERY + 30, (t - 16.3) / 0.7, 6, 20)
    if 7.5 < t < 8.2:
        splash_stars(d, NUNOX, 440, (t - 7.5) / 0.7, 6, 30)
    if 8.6 < t < 9.3:
        splash_stars(d, NUNOX, 436, (t - 8.6) / 0.7, 6, 30)
    if 88.9 < t < 89.7:
        splash_stars(d, tops["lulu"][0], tops["lulu"][1], (t - 88.9) / 0.8, 6, 30)
    if 121.5 < t < 125.0:                                    # le nénuphar géant scintille
        for i in range(6):
            a = t * 2 + i * 1.05
            star(d, BOAT0[0] + 100 * math.cos(a), BOAT0[1] - 10 + 26 * math.sin(a), 8 * (0.6 + 0.4 * math.sin(t * 6 + i)),
                 a, (255, 240, 120))
    if 125.4 < t < 126.8:
        splash_stars(d, 640, 380, (t - 125.4) / 1.4, 10, 80)
    if 132.8 < t < 140.8:
        a = ease((t - 132.8) / 0.4) * (1 - ease((t - 140.2) / 0.6))
        blow_wind(d, t, tops["nuno"][0] + 20, tops["nuno"][1] + 100, a, 3)
        blow_wind(d, t, tops["lulu"][0] + 20, tops["lulu"][1] + 70, a, 3)
        blow_wind(d, t + 0.3, fp[0] + 10, fp[1], a, 3)
    if 141.0 < t < 142.4:
        splash_stars(d, 1075, ISLY - 60, (t - 141.0) / 1.4, 8, 40)
    if 143.6 < t < 145.2:
        hearts(d, tops["grandpa"][0], tops["grandpa"][1] - 6, (t - 143.6) / 1.6)
    if 151.6 < t < 153.2:
        hearts(d, tops["pickle"][0], tops["pickle"][1] - 6, (t - 151.6) / 1.6)
    if 149.4 < t:
        notes(d, t, GPX, tops["grandpa"][1] + 10, 149.4, 3)
    confetti(d, t, ease((t - 153.0) / 1.5))

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "pickle", "grandpa", "flutter"):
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

