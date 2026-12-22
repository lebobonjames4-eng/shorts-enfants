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


# ---------------------------------------------------------------- monde : le champ de pissenlits de Clover, un matin d'été
GRASS, GRASSD, GRASSL = (120, 200, 95), (95, 170, 75), (150, 215, 115)
POSTX, POSTY = 1090, 528                    # le poteau de la clôture (là où on attache la corde)
SHEDX = 150                                 # la petite étable de Clover
COIL = (745, GY + 2)                        # la corde enroulée par terre
FLUFFS = [(205, 668), (470, 676), (660, 666), (985, 678), (1222, 664)]   # pissenlits dans l'herbe
FLUTTER_FALL = (660, 640)
RED, REDD, HANDLE = (230, 70, 75), (165, 40, 50), (245, 200, 80)


def pine(d, x, y, h, col=(55, 130, 85)):
    d.rectangle([P(x - 6), P(y - 14), P(x + 6), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (90, 170, 110), k * 0.25))


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def sun(d, t):
    cx, cy = 1150, lerp(-130, 120, ease((t - 4.2) / 1.6))
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 64 * math.cos(a)), P(cy + 64 * math.sin(a)),
                P(cx + 86 * math.cos(a)), P(cy + 86 * math.sin(a))], fill=(255, 205, 60), width=P(8))
    circ(d, cx, cy, 52, (255, 215, 70))
    circ(d, cx, cy, 45, (255, 228, 100))
    circ(d, cx - 15, cy - 7, 5, (90, 60, 40))
    circ(d, cx + 15, cy - 7, 5, (90, 60, 40))
    d.arc([P(cx - 16), P(cy - 2), P(cx + 16), P(cy + 20)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 27, cy + 9, 7, (255, 170, 120))
    circ(d, cx + 27, cy + 9, 7, (255, 170, 120))


def sky(d, t):
    top, bot = (105, 178, 245), (205, 232, 255)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


def daisy(d, x, y, r=7, col=(255, 255, 255)):
    for k in range(6):
        a = k * math.pi / 3
        circ(d, x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), r * 0.5, col)
    circ(d, x, y, r * 0.45, (255, 205, 50))


def clover_leaf(d, x, y, r=6):
    for a in (-math.pi / 2, math.pi / 6, 5 * math.pi / 6):
        circ(d, x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), r * 0.62, (70, 160, 70))


@lru_cache(None)
def make_land():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, (col, base) in enumerate([((160, 150, 215), 575), ((182, 172, 228), 590)]):
        peaks = [(120, 340), (470, 320), (780, 350), (1060, 310), (1290, 350)] if row == 0 else \
                [(300, 440), (640, 420), (930, 430), (1200, 415)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.3
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
    for cx, cy, rx, ry, c in [(250, 606, 380, 46, (140, 205, 105)), (820, 600, 420, 52, (132, 198, 100)),
                              (1200, 606, 300, 44, (140, 205, 105))]:
        ell(d, cx, cy, rx, ry, c)
    # la grange rouge de Lulu, au loin
    bx, by = 965, 590
    d.rectangle([P(bx - 40), P(by - 48), P(bx + 40), P(by)], fill=(200, 70, 65))
    d.polygon([(P(bx - 48), P(by - 44)), (P(bx + 48), P(by - 44)), (P(bx), P(by - 82))], fill=(120, 60, 70))
    d.rectangle([P(bx - 14), P(by - 30), P(bx + 14), P(by)], fill=(250, 245, 235))
    d.line([P(bx - 14), P(by - 30), P(bx + 14), P(by)], fill=(200, 70, 65), width=P(3))
    d.line([P(bx + 14), P(by - 30), P(bx - 14), P(by)], fill=(200, 70, 65), width=P(3))
    # le vieux mur de pierres, au loin à droite
    rng = random.Random(4)
    for row in range(2):
        x = 820 + row * 18
        while x < 1290:
            w = rng.uniform(34, 50)
            d.rounded_rectangle([P(x), P(570 + row * 20), P(x + w - 3), P(590 + row * 20)], radius=P(7),
                                fill=lerpc((165, 160, 175), (195, 190, 205), rng.random()))
            x += w
    for x, hh in [(30, 100), (340, 85), (380, 110), (730, 80), (1240, 95)]:
        pine(d, x, 600, hh)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=GRASS)
    for i in range(4):
        d.rectangle([0, P(616 + i * 24), int(W * S), int(H * S)], fill=lerpc(GRASS, GRASSD, (i + 1) / 5))
    rng = random.Random(22)
    for _ in range(70):
        x, y = rng.uniform(0, 1280), rng.uniform(614, 716)
        d.line([P(x), P(y), P(x - 4), P(y - 12)], fill=GRASSL, width=P(3))
        d.line([P(x), P(y), P(x + 5), P(y - 11)], fill=GRASSL, width=P(3))
    for _ in range(26):
        clover_leaf(d, rng.uniform(10, 1270), rng.uniform(620, 712), rng.uniform(5, 7))
    for _ in range(22):
        x, y = rng.uniform(10, 1270), rng.uniform(616, 712)
        if rng.random() < 0.6:
            daisy(d, x, y, 6)
        else:
            daisy(d, x, y, 5, (255, 225, 70))
    # la petite étable de Clover (murs blancs, toit bleu, porte verte, fenêtre à foin)
    x0 = SHEDX
    ell(d, x0, GY - 2, 130, 12, GRASSD)
    d.rectangle([P(x0 - 104), P(GY - 150), P(x0 + 104), P(GY - 2)], fill=(232, 226, 214))
    d.rectangle([P(x0 - 100), P(GY - 146), P(x0 + 100), P(GY - 6)], fill=(248, 244, 234))
    for k in range(1, 6):
        d.line([P(x0 - 100), P(GY - 6 - k * 24), P(x0 + 100), P(GY - 6 - k * 24)], fill=(232, 226, 214),
               width=P(2))
    d.polygon([(P(x0 - 128), P(GY - 142)), (P(x0 + 128), P(GY - 142)), (P(x0), P(GY - 236))], fill=(60, 95, 170))
    d.polygon([(P(x0 - 118), P(GY - 146)), (P(x0 + 118), P(GY - 146)), (P(x0), P(GY - 228))], fill=(90, 135, 210))
    # fenêtre à foin
    d.rounded_rectangle([P(x0 - 26), P(GY - 208), P(x0 + 26), P(GY - 164)], radius=P(6), fill=(110, 80, 60))
    d.rectangle([P(x0 - 20), P(GY - 186), P(x0 + 20), P(GY - 168)], fill=(240, 205, 90))
    for k in range(5):
        d.line([P(x0 - 18 + k * 9), P(GY - 186), P(x0 - 22 + k * 9), P(GY - 176)], fill=(220, 180, 60), width=P(3))
    # porte verte (porte d'étable en deux parties)
    d.rectangle([P(x0 - 40), P(GY - 112), P(x0 + 40), P(GY - 4)], fill=(60, 140, 90))
    d.rectangle([P(x0 - 34), P(GY - 106), P(x0 + 34), P(GY - 62)], fill=(80, 170, 110))
    d.rectangle([P(x0 - 34), P(GY - 56), P(x0 + 34), P(GY - 10)], fill=(80, 170, 110))
    d.line([P(x0 - 34), P(GY - 56), P(x0 + 34), P(GY - 10)], fill=(60, 140, 90), width=P(4))
    circ(d, x0 + 24, GY - 60, 4, (245, 200, 80))
    # petite pancarte avec un trèfle
    d.rounded_rectangle([P(x0 + 52), P(GY - 128), P(x0 + 92), P(GY - 92)], radius=P(5), fill=(170, 120, 80))
    clover_leaf(d, x0 + 72, GY - 110, 11)
    # la clôture et son poteau (à droite)
    for yy in (GY - 62, GY - 108):
        d.rectangle([P(POSTX), P(yy - 7), P(1290), P(yy + 7)], fill=(175, 125, 85))
        d.line([P(POSTX), P(yy - 6), P(1290), P(yy - 6)], fill=(205, 155, 110), width=P(2))
    for px in (1200,):
        d.rectangle([P(px - 9), P(GY - 136), P(px + 9), P(GY - 2)], fill=(150, 105, 70))
    d.rectangle([P(POSTX - 13), P(GY - 150), P(POSTX + 13), P(GY - 2)], fill=(150, 105, 70))
    d.rectangle([P(POSTX - 9), P(GY - 146), P(POSTX + 5), P(GY - 2)], fill=(175, 125, 85))
    d.polygon([(P(POSTX - 13), P(GY - 150)), (P(POSTX + 13), P(GY - 150)), (P(POSTX), P(GY - 164))],
              fill=(150, 105, 70))
    return img


def dandelion(d, x, y, r, stem_to=None):
    """Une boule de pissenlit (aigrettes blanches)."""
    if stem_to:
        d.line([P(stem_to[0]), P(stem_to[1]), P(x), P(y)], fill=(90, 160, 70), width=P(4))
    circ(d, x, y, r + 2, (225, 230, 240))
    circ(d, x, y, r, (250, 252, 255))
    for k in range(10):
        a = k * 2 * math.pi / 10
        circ(d, x + r * 0.62 * math.cos(a), y + r * 0.62 * math.sin(a), r * 0.16, (230, 235, 245))
    circ(d, x, y, r * 0.22, (200, 200, 170))


def bare_stem(d, x, y, stem_to):
    d.line([P(stem_to[0]), P(stem_to[1]), P(x), P(y)], fill=(90, 160, 70), width=P(4))
    circ(d, x, y, 5, (150, 170, 90))


def seedling(d, x, y, k=1.0):
    """Une petite aigrette qui vole."""
    d.line([P(x), P(y), P(x), P(y + 10 * k)], fill=(170, 160, 130), width=max(1, P(2 * k)))
    for a in (-0.9, -0.45, 0, 0.45, 0.9):
        d.line([P(x), P(y), P(x + 8 * k * math.sin(a)), P(y - 8 * k * math.cos(a))], fill=(255, 255, 255),
               width=max(1, P(2.4 * k)))


def seeds_burst(d, t, t0, ox, oy, n, seed, dur=7.0, vx=(40, 120), vy=(20, 70), spread=20):
    if not (t0 <= t < t0 + dur):
        return
    dt = t - t0
    for i in range(n):
        r = random.Random(seed + i)
        x = ox + r.uniform(-spread, spread) + r.uniform(*vx) * dt + 14 * math.sin(dt * 2 + i)
        y = oy + r.uniform(-spread, spread) - r.uniform(*vy) * dt + 8 * math.sin(dt * 3 + i * 1.7)
        if -20 < x < 1300 and y > -20:
            seedling(d, x, y, r.uniform(0.9, 1.3))


def wind_seeds(d, t):
    if t < 151.0:
        return
    for i in range(46):
        r = random.Random(700 + i)
        t1 = 151.0 + r.uniform(0, 3)
        if t < t1:
            continue
        src = FLUFFS[i % len(FLUFFS)]
        dt = t - t1
        x = src[0] - 30 + r.uniform(80, 200) * dt + 20 * math.sin(dt * 2 + i)
        y = src[1] - 20 - r.uniform(30, 90) * dt + 10 * math.sin(dt * 3 + i)
        if x < 1300 and y > -20:
            seedling(d, x, y, r.uniform(0.9, 1.4))


# ---------------------------------------------------------------- l'invité : Clover la petite génisse
CB, CBD, CW = (210, 150, 100), (175, 118, 78), (252, 248, 240)
CMUZ = (255, 200, 200)
HOOF = (95, 65, 55)


def calf(d, x, gy, t, mood="smile", talk=0.0, lift=0.0, run=0.0, flap=0.0, crown=True):
    """Clover, une petite génisse caramel (taches blanches, gros museau rose, couronne de pâquerettes),
    tournée vers la droite. Renvoie le haut de la tête."""
    by = gy - 56 - lift
    # queue avec sa touffe
    sw = math.sin(t * 5) * 8
    d.line([P(x - 44), P(by - 8), P(x - 60 + sw), P(by + 26)], fill=CBD, width=P(6))
    circ(d, x - 60 + sw, by + 30, 8, (120, 80, 60))
    # pattes (celles du fond plus foncées)
    for i, (lx, bk) in enumerate([(-30, 1), (22, 1), (-18, 0), (34, 0)]):
        ph = max(0, math.sin(run * 14 + i * 1.7) * 8) if run else 0
        d.rectangle([P(x + lx - 8), P(by + 6), P(x + lx + 8), P(gy - 10 - lift - ph)], fill=CBD if bk else CB)
        d.rectangle([P(x + lx - 9), P(gy - 14 - lift - ph), P(x + lx + 9), P(gy - lift - ph)], fill=HOOF)
    ell(d, x, by, 52, 32, CBD)
    ell(d, x, by - 2, 49, 29, CB)
    ell(d, x - 14, by - 6, 18, 14, CW)                          # taches blanches
    ell(d, x + 20, by + 10, 13, 10, CW)
    circ(d, x - 36, by + 8, 8, CW)
    hx, hy = x + 50, by - 40
    # oreilles sur les côtés (elles battent au vent)
    for sx, col in ((-1, CBD), (1, CB)):
        ey = hy - 12 - flap * 8 * math.sin(t * 30 + sx)
        ell(d, hx + sx * 34, ey, 18, 9, col)
        ell(d, hx + sx * 34, ey + 1, 11, 5, (255, 185, 190))
    circ(d, hx, hy, 32, CBD)
    circ(d, hx, hy - 1, 30, CB)
    ell(d, hx - 6, hy - 20, 14, 10, CW)                         # tache blanche sur le front
    for k in range(3):                                          # petite houppette
        circ(d, hx - 6 + k * 7, hy - 30, 6, CBD)
    ell(d, hx + 14, hy + 16, 22, 15, CMUZ)                      # gros museau rose
    circ(d, hx + 6, hy + 13, 3, (190, 110, 120))
    circ(d, hx + 22, hy + 13, 3, (190, 110, 120))
    eyes(d, hx + 2, hy - 6, 11, 6, mood, t, 2.1)
    mouth(d, hx + 14, hy + 24, mood, talk, 7)
    circ(d, hx - 18, hy + 8, 6, (255, 160, 175))
    if crown:                                                   # couronne de pâquerettes
        for k in range(5):
            a = math.pi + 0.35 + k * (math.pi - 0.7) / 4
            daisy(d, hx + 30 * math.cos(a), hy - 4 + 28 * math.sin(a), 7)
    return hx, hy - 40


# ---------------------------------------------------------------- la corde à sauter
def rope_line(d, pts, col=RED, dark=REDD, w=7):
    pp = [(P(x), P(y)) for x, y in pts]
    d.line(pp, fill=dark, width=P(w + 3), joint="curve")
    d.line(pp, fill=col, width=P(w), joint="curve")


def handle(d, x, y):
    d.rounded_rectangle([P(x - 6), P(y - 13), P(x + 6), P(y + 13)], radius=P(5), fill=(200, 150, 50))
    d.rounded_rectangle([P(x - 4), P(y - 11), P(x + 4), P(y + 11)], radius=P(4), fill=HANDLE)


def turn_pts(A, B, phi):
    R = (GY - 8) - (A[1] + B[1]) / 2
    pts = []
    for k in range(17):
        u = k / 16
        pts.append((lerp(A[0], B[0], u), lerp(A[1], B[1], u) - R * math.sin(math.pi * u) * math.cos(phi)))
    return pts


def sag_pts(A, B, sag):
    pts = []
    for k in range(17):
        u = k / 16
        pts.append((lerp(A[0], B[0], u), min(GY - 2, lerp(A[1], B[1], u) + sag * math.sin(math.pi * u))))
    return pts


def coil(d, x, y, k=1.0):
    for j in range(3):
        d.ellipse([P(x - (30 - j * 5) * k), P(y - (10 - j) * k - j * 4 * k), P(x + (30 - j * 5) * k),
                   P(y + (10 - j) * k - j * 4 * k)], outline=REDD, width=P(8 * k))
        d.ellipse([P(x - (30 - j * 5) * k), P(y - (10 - j) * k - j * 4 * k), P(x + (30 - j * 5) * k),
                   P(y + (10 - j) * k - j * 4 * k)], outline=RED, width=P(5 * k))
    handle(d, x + 34 * k, y - 4)
    handle(d, x - 34 * k, y - 2)


# phases de rotation : (début, fin, phi0, vitesse rad/s)
SPIN_FAST = (66.2, 69.4, math.pi, 13.0)
SPIN_SLOW = (99.6, 104.6, math.pi, (2.5 * math.pi) / 5.0)
SPIN_GOOD = (128.4, 138.0, math.pi, 2 * math.pi / 1.2)


def spin_phase(t):
    for t0, t1, p0, w in (SPIN_FAST, SPIN_SLOW, SPIN_GOOD):
        if t0 <= t < t1:
            return p0 + w * (t - t0), w
    return None, 0


# ---------------------------------------------------------------- états des personnages
NH = 620


def nuno_state(t):
    """x, gy, mood, lean, run"""
    x, gy, mood, lean, run = NH, GY, "happy", 0.0, 0.0
    if t < 19.0:
        gy = GY - hop(t, 0.9, 0.6, 30) - hop(t, 2.6, 0.6, 30)
        if 4.0 < t < 9.4:
            mood = "smile"
    elif t < 29.6:
        if 22.4 < t < 23.2:
            mood = "puff"
        elif 23.2 <= t < 23.8:
            mood = "closed"
        elif 23.8 <= t < 25.2:
            mood = "oops"
    elif t < 30.6:
        lean = 12 * math.sin(t * 30)
        mood = "closed"
    elif t < 59.8:
        if 43.6 < t < 46.0:
            mood = "oops"
        elif 52.6 < t < 54.6:
            mood = "sad"
        elif 46.0 <= t < 52.6:
            mood = "smile"
    elif t < 60.6:
        x, run = seg(t, 59.8, 60.6, NH, 740), t
    elif t < 61.8:
        x, run = seg(t, 60.6, 61.8, 740, 1010), t
    elif t < 62.8:
        x, lean = 1010, 8 * math.sin(t * 20)
        mood = "strain"
    elif t < 63.4:
        x, run = seg(t, 62.8, 63.4, 1010, 760), t
    elif t < 64.6:
        x, run = seg(t, 63.4, 64.6, 760, 600), t
    elif t < 66.2:
        x = 600
    elif t < 69.4:
        x = 600
        ph, _ = spin_phase(t)
        lean = 10 * math.sin(ph)
        mood = "happy" if t < 68.4 else "oops"
    elif t < 77.8:
        x = 600
        lean = 12 * math.sin(t * 3)
        mood = "dizzy" if t < 74.4 else ("oops" if t < 77.0 else "smile")
    elif t < 79.6:
        x, run = seg(t, 77.8, 79.6, 600, 250), t
    elif t < 115.2:
        x = 250
        mood = "smile"
        if 87.2 < t < 89.6 or 105.0 < t < 107.0:
            mood = "happy"
        elif 107.0 <= t < 109.0:
            mood = "oops"
        elif 113.4 < t < 115.0:
            mood = "sad"
    elif t < 117.0:
        x, g = hops(t, [(250, GY), (307, GY), (363, GY), (420, GY)], 115.2, 0.6, 28)
        gy = g if isinstance(g, float) else GY
    elif t < 125.4:
        x = 420
    elif t < 127.4:
        x, run = seg(t, 125.4, 127.4, 420, 1040), t
    elif t < 138.0:
        x = 1040
        ph, _ = spin_phase(t)
        if ph is not None:
            lean = 6 * math.sin(ph)
    elif t < 151.0:
        x = 1040
        if 138.4 < t < 139.4:
            gy = GY - hop(t, 138.9, 0.6, 30)
    else:
        x = 1040
        gy = GY - dance(t, 0.0, 24)
        if t > 156.0:
            x = seg(t, 156.0, 157.0, 1040, 1000)
    return x, gy, mood, lean, run


LH = 380


def lulu_state(t):
    """x, mood, lift, walk"""
    x, mood, lift, walk = LH, "happy", 0.0, 0.0
    if t < 96.4:
        if t < 9.0:
            lift = 4 * abs(math.sin(t * 4.2 + 1.5))
        if 13.8 < t < 14.6:
            mood = "puff"
        elif 14.6 <= t < 15.2:
            mood = "closed"
        elif 22.6 < t < 25.2:
            mood = "oops"
        elif 43.6 < t < 46.0 or 69.4 < t < 72.0:
            mood = "oops"
        elif 52.6 < t < 54.6:
            mood = "sad"
        elif 46.0 <= t < 52.6 or 72.0 <= t < 76.0:
            mood = "smile"
    elif t < 98.4:
        x, walk = seg(t, 96.4, 98.4, LH, 560), t
    else:
        x = 560
        mood = "smile"
        if 104.8 < t < 106.8 or t >= 119.0:
            mood = "happy"
        elif 106.8 <= t < 109.0 or 113.4 < t < 115.0:
            mood = "sad"
        if t >= 151.0:
            lift = dance(t, 0.4, 20)
    return x, mood, lift, walk


CX = 830


def clover_state(t):
    """x, gy, mood, lift, run, flap"""
    if t < 38.0:
        return None
    mood, lift, run, flap, x = "happy", 0.0, 0.0, 0.0, CX
    if t < 41.6:
        x = lin(t, 38.0, 41.6, 1380, CX)
        lift = abs(math.sin(t * 6.5)) * 16
        run = t
    elif t < 50.6:
        if 43.2 < t < 43.7:
            lift = hop(t, 43.45, 0.5, 30)
        if 43.7 <= t < 46.0:
            mood = "oops"
        elif 46.0 <= t < 50.6:
            mood = "smile"
    elif t < 66.2:
        if t < 51.0:
            x = CX + 8 * math.sin(t * 40)
        mood = "smile"
        if 52.6 < t < 54.6:
            mood = "sad"
        elif 54.6 <= t:
            mood = "happy"
    elif t < 74.4:
        mood = "oops"
        flap = 1.0 if t < 69.4 else 0.0
        lift = hop(t, 67.4, 0.4, 22) + hop(t, 68.4, 0.4, 22)
    elif t < 99.6:
        mood = "smile"
        if 87.2 < t < 89.6:
            mood = "happy"
    elif t < 110.0:
        mood = "smile" if t < 104.6 else ("oops" if t < 105.2 else "happy")
        lift = hop(t, 103.4, 0.5, 34)
        if 106.8 < t:
            mood = "smile"
    elif t < 126.0:
        mood = "smile"
        if 113.4 < t < 117.0:
            mood = "sad"
        elif 119.0 < t:
            mood = "happy"
    elif t < 138.4:
        x = seg(t, 126.0, 127.4, CX, 810)
        mood = "happy"
        for tc in story.SWING:
            lift += hop(t, tc, 0.55, 42)
    elif t < 151.0:
        x = 810
        mood = "happy"
        lift = hop(t, 139.0, 0.6, 30)
    else:
        x = 810
        mood = "happy"
        lift = dance(t, 0.8, 22)
    return x, GY, mood, lift, run, flap


def HOVER(t):
    return 720 + 40 * math.sin(t * 1.2), 285 + 12 * math.sin(t * 2.6)


def flutter_state(t):
    """(x, y, wing_speed, mood_hold)"""
    if t < 30.4:
        return None
    if t < 32.6:
        g = (t - 30.4) / 2.2
        a, b = (1340, 150), HOVER(32.6)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16
    if t < 79.4:
        return HOVER(t) + (14,)
    if t < 80.6:
        return toward(t, 79.4, 80.6, HOVER(79.4), (660, 600)) + (16,)
    if t < 86.4:
        g = ease((t - 80.6) / 5.8)
        return 660 + 4 * math.sin(t * 9), 600 - 70 * g + 6 * math.sin(t * 11), 32
    if t < 87.2:
        return toward(t, 86.4, 87.2, (660, 530), FLUTTER_FALL) + (24,)
    if t < 90.2:
        return FLUTTER_FALL[0], FLUTTER_FALL[1], 3
    if t < 91.6:
        return toward(t, 90.2, 91.6, FLUTTER_FALL, HOVER(91.6)) + (16,)
    if t < 151.0:
        return HOVER(t) + (14,)
    return 640 + 260 * math.sin((t - 151) * 1.1), 260 + 40 * math.sin(t * 2.6), 16


def mouth_nuno(nx, ngy, lean):
    return nx + lean, ngy - 158 + 30


def mouth_lulu(top):
    return top[0] + 8, top[1] + 46 + 24


def rope_state(t, nm, lm, fp, ctop):
    """Renvoie (mode, données)."""
    if t < 38.0:
        return None
    if t < 43.4:
        return ("carry", None)
    if t < 50.6:
        return ("tangled", None)
    if t < 59.8:
        return ("coil", None)
    if t < 61.8:
        return ("sag", (nm, COIL, 60))
    if t < 62.4:
        g = ease((t - 61.8) / 0.6)
        return ("sag", ((lerp(nm[0], POSTX, g), lerp(nm[1], POSTY, g)), COIL, 60))
    if t < 63.4:
        return ("sag", ((POSTX, POSTY), COIL, 60))
    if t < 66.2:
        return ("sag", ((POSTX, POSTY), nm, 160))
    if t < 69.4:
        return ("turn", ((POSTX, POSTY), nm))
    if t < 77.8:
        return ("sag", ((POSTX, POSTY), nm, 160))
    if t < 80.6:
        return ("sag", ((POSTX, POSTY), (612, GY - 6), 160))
    if t < 86.4:
        return ("sag", ((POSTX, POSTY), (fp[0], fp[1] + 26), 170))
    if t < 87.2:
        return ("sag", ((POSTX, POSTY), (fp[0], min(GY - 6, fp[1] + 26)), 170))
    if t < 98.4:
        return ("sag", ((POSTX, POSTY), (650, GY - 6), 170))
    if t < 99.6:
        return ("sag", ((POSTX, POSTY), lm, 160))
    if t < 104.6:
        return ("turn", ((POSTX, POSTY), lm))
    if t < 110.0:
        return ("drape", ((POSTX, POSTY), lm, ctop))
    if t < 127.4:
        return ("sag", ((POSTX, POSTY), lm, 160))
    if t < 128.4:
        return ("sag", (nm, lm, 140))
    if t < 138.0:
        return ("turn", (nm, lm))
    if t < 141.0:
        return ("sag", (nm, lm, 140))
    return ("sag", ((1000, GY - 6), (650, GY - 6), 40))


def draw_rope(d, t, st, layer, cl):
    """layer = "back" (derrière Clover) ou "front"."""
    if st is None:
        return
    mode, data = st
    if mode == "turn":
        A, B = data
        ph, w = spin_phase(t)
        front = math.sin(ph) >= 0
        if w > 8:                                           # trop vite : la corde est floue
            for k in (2, 1):
                pp = ph - 0.45 * k
                if (math.sin(pp) >= 0) == (layer == "front"):
                    rope_line(d, turn_pts(A, B, pp), (250, 170, 170), (230, 130, 140), 5)
        if front == (layer == "front"):
            rope_line(d, turn_pts(A, B, ph))
        if layer == "front":
            handle(d, A[0], A[1])
            handle(d, B[0], B[1])
        return
    if layer != "front":
        return
    if mode == "carry":
        hx, hy = cl
        coil(d, hx + 22, hy + 66, 0.6)
    elif mode == "tangled":
        hx, hy = cl                                        # haut de la tête de Clover
        bx, byy = hx - 50, hy + 92
        for j, (dx, dy, rx, ry) in enumerate([(0, 0, 58, 20), (20, -30, 44, 16), (50, -64, 34, 22)]):
            d.ellipse([P(bx + dx - rx), P(byy + dy - ry), P(bx + dx + rx), P(byy + dy + ry)], outline=REDD,
                      width=P(9))
            d.ellipse([P(bx + dx - rx), P(byy + dy - ry), P(bx + dx + rx), P(byy + dy + ry)], outline=RED,
                      width=P(6))
        handle(d, hx + 40, hy + 10)
        handle(d, bx - 62, byy + 24)
    elif mode == "coil":
        coil(d, COIL[0], COIL[1])
    elif mode == "sag":
        A, B, sag = data
        rope_line(d, sag_pts(A, B, sag))
        handle(d, A[0], A[1])
        handle(d, B[0], B[1])
    elif mode == "drape":
        A, B, H = data
        H = (H[0] - 4, H[1] + 6)
        rope_line(d, sag_pts(A, H, 14))
        rope_line(d, sag_pts(H, B, 14))
        handle(d, A[0], A[1])
        handle(d, B[0], B[1])


def crown_ring(d, x, y, rx, n=5, r=6):
    for k in range(n):
        a = math.pi + 0.25 + k * (math.pi - 0.5) / (n - 1)
        daisy(d, x + rx * math.cos(a), y + rx * 0.35 * math.sin(a), r)


def fluff_beard(d, hx, hy):
    for dx, dy, r in [(-10, 46, 12), (6, 50, 13), (0, 62, 11), (-16, 58, 9), (14, 60, 9), (2, 74, 8)]:
        circ(d, hx + dx, hy + dy, r + 2, (225, 230, 240))
        circ(d, hx + dx, hy + dy, r, (255, 255, 255))
    for dx, dy in [(-24, -38), (20, -44), (-4, -50), (36, -20), (-38, -14)]:
        seedling(d, hx + dx, hy + dy, 1.1)


def dizzy_stars(d, x, y, t):
    for k in range(3):
        a = t * 5 + k * 2.1
        star(d, x + 46 * math.cos(a), y + 12 * math.sin(a), 9, t * 4, (255, 220, 60))


def puff_cloud(d, cx, cy, g, n=12, rr=90):
    for i in range(n):
        a = i * 2 * math.pi / n
        rad = 30 + rr * g
        circ(d, cx + rad * math.cos(a), cy + rad * 0.7 * math.sin(a), 22 * (1 - g) + 2, (255, 255, 255))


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


def ding_notes(d, x, y, g):
    """Petites notes de musique qui montent de la clochette."""
    if not 0 < g < 1:
        return
    for i in range(2):
        nx, ny = x + 26 + 20 * i + 10 * math.sin(g * 6), y - 20 - 60 * g - 14 * i
        circ(d, nx, ny, 7, (90, 60, 140))
        d.line([P(nx + 6), P(ny), P(nx + 6), P(ny - 24)], fill=(90, 60, 140), width=P(3))


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    sun(d, t)
    for bx, y, kk, sp in [(380, 150, 0.7, 7), (900, 95, 0.6, 10), (1200, 190, 0.5, 6)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk)
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    tops = {}

    # les pissenlits dans l'herbe (soufflés par le vent à la fin)
    for i, (fx, fy) in enumerate(FLUFFS):
        blown = (t >= 151.0 + (i * 0.5)) or (i == 2 and 87.2 <= t)
        if blown:
            bare_stem(d, fx, fy - 30, (fx, fy))
        else:
            dandelion(d, fx, fy - 32, 13, (fx, fy))

    nx, ngy, nmood, nlean, nrun = nuno_state(t)
    lx, lmood, llift, lwalk = lulu_state(t)
    cs = clover_state(t)
    fp = flutter_state(t)
    nm = mouth_nuno(nx, ngy, nlean)
    # haut de la tête de Lulu (pour la corde) : même calcul que lamb()
    ltop_pre = (lx + 50, GY - 80 - llift - 44 - 46)
    lm = mouth_lulu(ltop_pre)
    ctop_pre = None
    if cs:
        ctop_pre = (cs[0] + 50, cs[1] - 56 - cs[3] - 40 - 40)
    rs = rope_state(t, nm, lm, fp, (ctop_pre[0], ctop_pre[1] + 4) if ctop_pre else None)

    draw_rope(d, t, rs, "back", ctop_pre)
    if cs:
        cx, cgy, cmood, clift, crun, cflap = cs
        tops["clover"] = calf(d, cx, cgy, t, cmood, talking("clover", t), clift, crun, cflap)
    tops["lulu"] = lamb(d, lx, GY, t, lmood, talking("lulu", t), False, llift, lwalk, 0.0)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    nhx, nhy = nx + nlean, ngy - 158
    lt = tops["lulu"]
    lhx, lhy = lt[0], lt[1] + 46

    # les couronnes de pâquerettes
    if t >= 146.0:
        crown_ring(d, nhx, nhy - 36, 34, 5, 7)
    if t >= 146.8:
        crown_ring(d, lhx, lhy - 30, 26, 5, 6)

    # les pissenlits qu'on souffle
    if 11.0 <= t < 14.6:
        dandelion(d, lhx + 34, lhy + 2, 16, (lhx + 8, lhy + 22))
    elif 14.6 <= t < 17.0:
        bare_stem(d, lhx + 30, lhy + 2, (lhx + 8, lhy + 22))
    if 19.6 <= t < 23.2:
        dandelion(d, nhx + 54, nhy - 6, 30, (nhx + 6, nhy + 28))
    elif 23.2 <= t < 25.4:
        bare_stem(d, nhx + 46, nhy - 4, (nhx + 6, nhy + 28))
    if 23.6 <= t < 29.8:
        fluff_beard(d, nhx, nhy)

    draw_rope(d, t, rs, "front", ctop_pre)

    seeds_burst(d, t, 14.6, lhx + 50, lhy, 14, 100, 8.0, (60, 140), (20, 60), 12)
    seeds_burst(d, t, 23.2, nhx + 54, nhy - 6, 34, 200, 9.0, (-120, 160), (30, 90), 26)
    seeds_burst(d, t, 29.8, nhx, nhy + 40, 12, 300, 6.0, (-80, 80), (40, 90), 20)
    seeds_burst(d, t, 87.2, FLUFFS[2][0], FLUFFS[2][1] - 32, 14, 400, 6.0, (-60, 80), (30, 80), 10)
    wind_seeds(d, t)

    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
        if t >= 147.6:
            daisy(d, fp[0], fp[1] - 30, 6)

    # ---------------- effets
    if 9.6 < t < 10.8:
        splash_stars(d, 470, 560, (t - 9.6) / 1.2, 6, 30)
    if 11.0 < t < 12.0:
        splash_stars(d, lhx + 34, lhy + 2, (t - 11.0) / 1.0, 6, 20)
    if 19.6 < t < 20.6:
        splash_stars(d, nhx + 54, nhy - 6, (t - 19.6) / 1.0, 6, 34)
    if 23.2 < t < 24.4:
        puff_cloud(d, nhx + 20, nhy + 10, (t - 23.2) / 1.2, 14, 110)
    if 30.4 < t < 31.6 and fp:
        splash_stars(d, fp[0], fp[1], (t - 30.4) / 1.2, 6, 26)
    if 43.6 < t < 44.6 and "clover" in tops:
        splash_stars(d, tops["clover"][0], tops["clover"][1] + 30, (t - 43.6) / 1.0, 6, 40)
    if 62.6 < t < 63.6:
        splash_stars(d, POSTX, POSTY, (t - 62.6) / 1.0, 6, 24)
    if 66.2 < t < 69.4 and "clover" in tops:                # le vent de la corde
        px, py = tops["clover"]
        for k in range(3):
            u = (t * 3 + k / 3) % 1
            d.line([P(px - 80 - 50 * u), P(py + 40 + k * 22), P(px - 54 - 50 * u), P(py + 40 + k * 22)],
                   fill=(255, 255, 255), width=P(4))
    if 69.6 < t < 74.4:
        dizzy_stars(d, nhx, nhy - 70, t)
    if 80.4 < t < 81.4 and fp:
        splash_stars(d, fp[0], fp[1] + 20, (t - 80.4) / 1.0, 6, 22)
    if 82.0 < t < 86.4 and fp:                               # Flutter fait des efforts
        for k in range(2):
            u = ((t - 82) * 1.5 + k / 2) % 1
            circ(d, fp[0] + 34 + 10 * k, fp[1] - 30 - 30 * u, 5 * (1 - u) + 1, (120, 190, 255))
    if 87.2 < t < 88.4:
        splash_stars(d, FLUTTER_FALL[0], FLUTTER_FALL[1] - 10, (t - 87.2) / 1.2, 6, 30)
    if 104.6 < t < 105.6 and "clover" in tops:
        splash_stars(d, tops["clover"][0], tops["clover"][1] + 10, (t - 104.6) / 1.0, 6, 30)
    for tc in (115.8, 116.4, 117.0, 117.9, 118.5, 119.1):
        if tc < t < tc + 1.0:
            ding_notes(d, nhx, nhy + 130, (t - tc) / 1.0)
    for tc in story.SWING:
        if tc < t < tc + 0.9:
            ding_notes(d, nhx, nhy + 130, (t - tc) / 0.9)
    if 119.6 < t < 121.0:
        splash_stars(d, nhx, nhy - 80, (t - 119.6) / 1.4, 8, 40)
    if 127.2 < t < 128.4:
        splash_stars(d, 825, 420, (t - 127.2) / 1.2, 8, 60)
    if 138.4 < t < 139.8:
        splash_stars(d, 860, GY - 180, (t - 138.4) / 1.4, 12, 90)
    if 146.0 < t < 147.0:
        splash_stars(d, nhx, nhy - 36, (t - 146.0) / 1.0, 6, 40)
    if 146.8 < t < 147.8:
        splash_stars(d, lhx, lhy - 30, (t - 146.8) / 1.0, 6, 34)
    if 147.6 < t < 148.6 and fp:
        splash_stars(d, fp[0], fp[1] - 30, (t - 147.6) / 1.0, 6, 22)
    if 152.0 < t:
        hearts(d, 820, GY - 300, ((t - 152.0) % 2.4) / 1.6)

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "clover", "flutter"):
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
