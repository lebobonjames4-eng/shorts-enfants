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


# ---------------------------------------------------------------- monde : la cabane-boulangerie de Juniper, un matin de Noël
SNOW, SNOWD, SNOWL = (240, 245, 252), (222, 230, 246), (252, 253, 255)
OUT = (150, 166, 208)
CX = 150                                     # la cabane de Juniper
PINEX, PINEH = 860, 300                      # le sapin enneigé (Nuno s'y cogne)
TX0, TX1, TTOP = 980, 1150, GY - 104         # la table du petit-déjeuner
TABLEC = ((TX0 + TX1) / 2, TTOP - 8)
CR = 70                                      # rayon du biscuit géant
LIGHTC = [(255, 90, 90), (255, 215, 60), (90, 200, 255), (120, 230, 120), (240, 130, 230)]


def pine(d, x, y, h, col=(55, 130, 85)):
    d.rectangle([P(x - 7), P(y - 16), P(x + 7), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (90, 170, 110), k * 0.25))
        d.polygon([(P(x - w / 4), P(y0 - h * 0.22)), (P(x + w / 4), P(y0 - h * 0.22)), (P(x), P(y0 - h * 0.45))],
                  fill=(250, 252, 255))


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def sun(d, t):
    cx, cy = 1150, lerp(-130, 110, ease((t - 4.2) / 1.6))
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 60 * math.cos(a)), P(cy + 60 * math.sin(a)),
                P(cx + 80 * math.cos(a)), P(cy + 80 * math.sin(a))], fill=(255, 210, 90), width=P(8))
    circ(d, cx, cy, 50, (255, 215, 90))
    circ(d, cx, cy, 43, (255, 232, 130))
    for sx in (-1, 1):
        circ(d, cx + sx * 15, cy - 7, 5, (90, 60, 40))
    d.arc([P(cx - 16), P(cy - 2), P(cx + 16), P(cy + 20)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 27, cy + 9, 7, (255, 170, 120))
    circ(d, cx + 27, cy + 9, 7, (255, 170, 120))


def sky(d, t):
    m = ease((t - 2.0) / 14.0)                       # l'aube rose devient un grand ciel bleu
    top = lerpc((150, 150, 220), (110, 170, 240), m)
    bot = lerpc((255, 200, 210), (215, 235, 255), m)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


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
            kk = 0.4
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
    for cx, cy, rx, ry, c in [(250, 606, 380, 46, (228, 234, 248)), (820, 600, 420, 52, (220, 228, 246)),
                              (1200, 606, 300, 44, (228, 234, 248))]:
        ell(d, cx, cy, rx, ry, c)
    # la grange rouge de Lulu, au loin
    gx, gy = 700, 590
    d.rectangle([P(gx - 34), P(gy - 40), P(gx + 34), P(gy)], fill=(200, 70, 70))
    d.polygon([(P(gx - 42), P(gy - 38)), (P(gx + 42), P(gy - 38)), (P(gx), P(gy - 70))], fill=(250, 252, 255))
    d.rectangle([P(gx - 10), P(gy - 24), P(gx + 10), P(gy)], fill=(250, 245, 240))
    for x, hh in [(380, 80), (450, 64), (820, 85), (880, 66), (1220, 80)]:
        pine(d, x, 604, hh)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOW)
    for i in range(4):
        d.rectangle([0, P(618 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOW, SNOWD, (i + 1) / 5))
    rng = random.Random(25)
    for _ in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(616, 716)
        ell(d, x, y, rng.uniform(12, 26), 4, (205, 215, 238))
    for _ in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(612, 716)
        circ(d, x, y, 2.5, (255, 255, 255))
    return img


# ---------------------------------------------------------------- la cabane de Juniper
def roof_lights():
    pts = []
    for i in range(7):
        u = (i + 0.5) / 7
        pts.append((lerp(CX - 128, CX, u), lerp(GY - 172, GY - 270, u) + 8))
        pts.append((lerp(CX + 128, CX, u), lerp(GY - 172, GY - 270, u) + 8))
    return pts


def pine_lights():
    pts = []
    y = GY + 4
    for k in range(3):
        w = (0.55 - k * 0.12) * PINEH
        y0 = y - 10 - k * PINEH * 0.27
        n = 5 - k
        for i in range(n):
            pts.append((PINEX + (-0.38 + 0.76 * i / (n - 1)) * w, y0 - 8 - 6 * math.sin(i * 1.3)))
    return pts


def bulbs(d, pts, t, on):
    for i, (x, y) in enumerate(pts):
        if on <= 0:
            circ(d, x, y, 6, (150, 150, 170))
            continue
        tw = 0.6 + 0.4 * math.sin(t * 5 + i * 1.9)
        col = LIGHTC[i % 5]
        g = clamp01(on * 3 - (i % 5) * 0.3)
        circ(d, x, y, 6 + 5 * g * tw, lerpc((150, 150, 170), lerpc(col, (255, 255, 255), 0.4), g * 0.5))
        circ(d, x, y, 6, lerpc((150, 150, 170), col, g))


def cabin(d, t, open_=0.0):
    x0, x1, wt = CX - 110, CX + 110, GY - 175
    d.rectangle([P(x0 - 3), P(wt - 3), P(x1 + 3), P(GY)], fill=(140, 85, 50))
    d.rectangle([P(x0), P(wt), P(x1), P(GY)], fill=(200, 130, 75))          # murs couleur pain d'épice
    for k in range(1, 6):
        d.line([P(x0), P(wt + k * 29), P(x1), P(wt + k * 29)], fill=(180, 112, 62), width=P(3))
    # cheminée et fumée
    d.rectangle([P(CX + 52), P(GY - 262), P(CX + 78), P(GY - 210)], fill=(170, 90, 80))
    d.rectangle([P(CX + 48), P(GY - 269), P(CX + 82), P(GY - 257)], fill=SNOWL)
    for k in range(4):
        u = (t * 0.35 + k / 4) % 1
        circ(d, CX + 65 + 25 * math.sin(u * 5 + k), GY - 282 - 120 * u, 10 + 14 * u,
             lerpc((245, 245, 250), (225, 225, 240), u))
    # toit rouge couvert de neige, bordure blanche comme un glaçage
    d.polygon([(P(CX - 128), P(GY - 166)), (P(CX + 128), P(GY - 166)), (P(CX), P(GY - 276))], fill=(205, 70, 75))
    d.polygon([(P(CX - 104), P(GY - 180)), (P(CX + 104), P(GY - 180)), (P(CX), P(GY - 268))], fill=SNOWL)
    for k in range(8):
        circ(d, CX - 112 + k * 32, GY - 175, 10, SNOWL)
    # fenêtre ronde (toujours un peu dorée : le four est allumé)
    circ(d, CX - 66, GY - 108, 25, (140, 85, 50))
    circ(d, CX - 66, GY - 108, 21, (255, 215, 140))
    d.line([P(CX - 87), P(GY - 108), P(CX - 45), P(GY - 108)], fill=(140, 85, 50), width=P(3))
    d.line([P(CX - 66), P(GY - 129), P(CX - 66), P(GY - 87)], fill=(140, 85, 50), width=P(3))
    # petite enseigne : un biscuit
    d.rectangle([P(CX + 52), P(GY - 140), P(CX + 102), P(GY - 96)], fill=(245, 235, 215))
    d.rectangle([P(CX + 52), P(GY - 140), P(CX + 102), P(GY - 96)], outline=(140, 85, 50), width=P(3))
    circ(d, CX + 77, GY - 118, 15, (215, 150, 80))
    star(d, CX + 77, GY - 118, 8, 0, (255, 255, 255))
    # porte ronde rouge et blanche
    dx0, dx1, dy0 = CX - 32, CX + 32, GY - 112
    d.rounded_rectangle([P(dx0 - 4), P(dy0 - 4), P(dx1 + 4), P(GY)], radius=P(30), fill=(140, 85, 50))
    if open_ > 0:
        d.rounded_rectangle([P(dx0), P(dy0), P(dx1), P(GY)], radius=P(28), fill=(255, 205, 120))
        dw = (dx1 - dx0) * (1 - 0.8 * open_)
        d.rounded_rectangle([P(dx0), P(dy0), P(dx0 + dw), P(GY)], radius=P(10), fill=(200, 60, 70))
    else:
        d.rounded_rectangle([P(dx0), P(dy0), P(dx1), P(GY)], radius=P(28), fill=(215, 65, 75))
        for k in range(3):
            d.line([P(dx0 + 4), P(GY - 90 + k * 30), P(dx1 - 4), P(GY - 100 + k * 30)], fill=(250, 245, 245), width=P(5))
        circ(d, dx1 - 12, GY - 50, 5, (255, 210, 70))
    d.rectangle([P(x0 - 10), P(GY - 6), P(x1 + 10), P(GY + 4)], fill=SNOWL)


def table(d, t):
    for lx in (TX0 + 18, TX1 - 18):
        d.rectangle([P(lx - 7), P(TTOP), P(lx + 7), P(GY)], fill=(130, 85, 55))
    d.rectangle([P(TX0 - 3), P(TTOP - 3), P(TX1 + 3), P(TTOP + 15)], fill=(130, 85, 55))
    d.rectangle([P(TX0), P(TTOP), P(TX1), P(TTOP + 12)], fill=(185, 125, 80))
    d.rectangle([P(TX0 + 10), P(TTOP - 6), P(TX1 - 10), P(TTOP)], fill=(230, 80, 80))     # nappe rouge
    for i in range(6):
        circ(d, TX0 + 22 + i * 30, TTOP - 3, 3, (255, 255, 255))
    for mx, col in ((TX0 + 6, (90, 150, 230)), (TX1 - 6, (120, 200, 120))):            # deux tasses de chocolat
        d.rectangle([P(mx - 11), P(TTOP - 30), P(mx + 11), P(TTOP - 6)], fill=col)
        d.ellipse([P(mx + 7), P(TTOP - 26), P(mx + 19), P(TTOP - 12)], outline=col, width=P(4))
        for k in range(2):
            u = (t * 0.6 + k / 2) % 1
            circ(d, mx + 5 * math.sin(u * 6 + k), TTOP - 38 - 30 * u, 4 * (1 - u) + 1, (255, 255, 255))


# ---------------------------------------------------------------- le biscuit géant
CK, CKD, ICE = (220, 155, 85), (175, 110, 55), (255, 255, 255)
SPR = [(255, 90, 110), (90, 180, 255), (120, 210, 110), (255, 210, 60), (200, 120, 230)]


def cookie(d, cx, cy, k, rot):
    """k = 1 : debout (un rond) ; k ≈ 0.25 : posé à plat."""
    ry = CR * k
    th = 12 * (1 - k)                                        # épaisseur visible quand il est à plat
    if th > 1:
        ell(d, cx, cy + th, CR + 2, ry + 2, (140, 85, 40))
        d.rectangle([P(cx - CR - 2), P(cy), P(cx + CR + 2), P(cy + th)], fill=(140, 85, 40))
    ell(d, cx, cy, CR + 2, ry + 2, (140, 85, 40))
    ell(d, cx, cy, CR, ry, CKD)
    ell(d, cx, cy, CR - 7, ry - 7 * k, CK)
    # étoile de glaçage
    pts = []
    for i in range(10):
        rr = 34 if i % 2 == 0 else 15
        a = rot + i * math.pi / 5 - math.pi / 2
        pts.append((P(cx + rr * math.cos(a)), P(cy + rr * math.sin(a) * k)))
    d.polygon(pts, fill=ICE)
    for i in range(10):                                      # vermicelles de couleur
        a = rot + i * 2 * math.pi / 10 + 0.3
        rr = 50 if i % 2 else 44
        circ(d, cx + rr * math.cos(a), cy + rr * math.sin(a) * k, 4.5, SPR[i % 5])


def cookie_state(t, lx):
    """(visible, cx, cy, k, rot)"""
    FLAT, UP = 0.25, 1.0
    gyf, gyu = GY - 12, GY - CR
    if t < 33.6:
        return None
    if t < 35.0:
        return seg(t, 33.6, 35.0, 300, 420), gyf, FLAT, 0.0
    if t < 90.6:
        x = 420
        if 58.8 < t < 60.8:
            x += 3 * math.sin(t * 40)
        y = gyf
        if 75.0 < t < 80.4:
            y -= 2 + 2 * math.sin(t * 30)
        return x, y, FLAT, 0.0
    back_y = GY - 124
    if t < 91.6:
        x, y = arc_pos(t, 90.6, 91.6, (420, gyf), (560, back_y), 120)
        return x, y, FLAT, 0.0
    if t < 97.2:
        return lx, back_y - 3 * abs(math.sin(t * 5)), FLAT, 0.0
    if t < 98.0:
        x, y = arc_pos(t, 97.2, 98.0, (lx, back_y), (470, gyu), 50)
        g = ease((t - 97.2) / 0.8)
        return x, y, lerp(FLAT, UP, g), -2.0 * g
    if t < 99.0:
        x = seg(t, 98.0, 99.0, 470, 400)
        return x, gyu, UP, -2.0 - (470 - x) / CR
    if t < 99.8:
        g = ease((t - 99.0) / 0.8)
        r0 = -2.0 - 70 / CR
        return 400 + 4 * math.sin(t * 30) * (1 - g), lerp(gyu, gyf, g), lerp(UP, FLAT, g), r0
    if t < 113.6:
        return 400, gyf, FLAT, -3.0
    if t < 115.4:
        g = ease((t - 113.6) / 1.8)
        return 400, lerp(gyf, gyu, g), lerp(FLAT, UP, g), -3.0
    if t < 119.4:
        return 400, gyu, UP, -3.0
    if t < 129.4:
        x = seg(t, 119.4, 129.4, 400, 900)
        return x, gyu, UP, -3.0 + (x - 400) / CR
    if t < 130.0:
        return 900, gyu, UP, -3.0 + 500 / CR
    if t < 131.4:
        x, y = arc_pos(t, 130.0, 131.4, (900, gyu), TABLEC, 110)
        g = ease((t - 130.0) / 1.4)
        return x, y, lerp(UP, FLAT, g), -3.0 + 500 / CR
    if t < 138.0:
        return TABLEC[0], TABLEC[1], FLAT, -3.0 + 500 / CR
    return None


# ---------------------------------------------------------------- l'invitée : Juniper la petite élan
MB, MBD, MBL, MMZ = (150, 100, 65), (110, 70, 45), (185, 135, 95), (210, 165, 125)
NUB = (235, 210, 160)


def moose(d, x, gy, t, mood="smile", talk=0.0, lean=0.0, lift=0.0, walk=0.0, s=0.85):
    """Juniper la petite élan (de face) : toque blanche de pâtissière, tablier blanc à cœur rouge.
    Renvoie le haut de la tête."""
    by = gy - 86 * s - lift
    for lx, k in ((-30, 1), (30, 1), (-12, 0), (12, 0)):     # longues pattes
        ph = math.sin(walk * 13 + lx) * 6 * s if walk else 0
        d.rectangle([P(x + lx * s - 6 * s), P(by + 14 * s), P(x + lx * s + 6 * s), P(gy - 10 * s - ph - lift)],
                    fill=MBD if k else MB)
        d.rectangle([P(x + lx * s - 7 * s), P(gy - 13 * s - ph - lift), P(x + lx * s + 7 * s), P(gy - ph - lift)],
                    fill=(70, 45, 35))
    ell(d, x, by, 46 * s, 36 * s, MBD)
    ell(d, x, by - 2 * s, 43 * s, 33 * s, MB)
    # tablier blanc avec un cœur rouge
    d.rounded_rectangle([P(x - 25 * s), P(by - 26 * s), P(x + 25 * s), P(by + 30 * s)], radius=P(8 * s),
                        fill=(250, 250, 252))
    for sx in (-1, 1):
        circ(d, x + sx * 6 * s, by + 2 * s, 7 * s, (230, 70, 80))
    d.polygon([(P(x - 13 * s), P(by + 4 * s)), (P(x + 13 * s), P(by + 4 * s)), (P(x), P(by + 18 * s))],
              fill=(230, 70, 80))
    hx, hy = x + lean, by - 80 * s
    d.rectangle([P(hx - 15 * s), P(hy + 10 * s), P(hx + 15 * s), P(by - 24 * s)], fill=MB)        # cou
    # oreilles
    for sx in (-1, 1):
        ell(d, hx + sx * 42 * s, hy - 10 * s + (6 * s if mood == "sad" else 0), 21 * s, 9 * s, MB)
        ell(d, hx + sx * 42 * s, hy - 9 * s + (6 * s if mood == "sad" else 0), 13 * s, 4 * s, (255, 185, 185))
    # petites bosses de bois (bébé élan)
    for sx in (-1, 1):
        ell(d, hx + sx * 27 * s, hy - 36 * s, 11 * s, 8 * s, NUB)
        circ(d, hx + sx * 36 * s, hy - 42 * s, 5 * s, NUB)
    circ(d, hx, hy, 33 * s, MBD)
    circ(d, hx, hy - 1 * s, 31 * s, MB)
    # grand museau d'élan
    ell(d, hx, hy + 30 * s, 27 * s, 23 * s, MBD)
    ell(d, hx, hy + 29 * s, 25 * s, 21 * s, MMZ)
    ell(d, hx - 9 * s, hy + 26 * s, 4 * s, 5 * s, (110, 70, 60))
    ell(d, hx + 9 * s, hy + 26 * s, 4 * s, 5 * s, (110, 70, 60))
    mouth(d, hx, hy + 40 * s, mood, talk, 9 * s)
    eyes(d, hx, hy - 6 * s, 14 * s, 7 * s, mood, t, 3.3)
    circ(d, hx - 24 * s, hy + 8 * s, 6 * s, (255, 160, 170))
    circ(d, hx + 24 * s, hy + 8 * s, 6 * s, (255, 160, 170))
    # toque de pâtissière
    d.rectangle([P(hx - 21 * s), P(hy - 44 * s), P(hx + 21 * s), P(hy - 30 * s)], fill=(235, 235, 242))
    for dx, dy, r in ((-15, -56, 14), (15, -56, 14), (0, -64, 17)):
        circ(d, hx + dx * s, hy + dy * s, r * s, (250, 250, 255))
    return hx, hy - 84 * s


# ---------------------------------------------------------------- états des personnages
NH, LH, JH = 740, 560, 270


def nuno_state(t, cks):
    """x, gy, mood, lean, run"""
    x, gy, mood, lean, run = NH, GY, "happy", 0.0, 0.0
    if t < 12.8:
        x = 600
        gy = GY - hop(t, 0.9, 0.6, 30) - hop(t, 2.7, 0.6, 30)
        mood = "happy" if t < 4.6 or t > 9.0 else "smile"
    elif t < 16.8:
        x, run, mood = lin(t, 12.8, 16.8, 600, 765), t * 0.5, "closed"
    elif t < 17.2:
        x, mood = seg(t, 16.8, 17.2, 765, 745), "dizzy"
    elif t < 31.0:
        x, mood = 745, "oops"
        if 19.0 < t < 21.8:
            mood = "happy"
        elif 21.8 <= t < 22.6:
            lean, mood = 14 * math.sin(t * 30), "closed"
        elif t >= 22.6:
            mood = "smile"
    elif t < 33.0:
        x, run = seg(t, 31.0, 33.0, 745, NH), t
    elif t < 57.8:
        mood = "happy"
        if 45.4 <= t < 49.8:
            mood = "smile"
        elif 49.8 <= t < 54.6:
            mood = "sad"
    elif t < 58.8:
        x, run = seg(t, 57.8, 58.8, NH, 300), t
    elif t < 60.8:
        x, lean, mood, run = 300, 14, "strain", t * 0.3
    elif t < 61.8:
        x, gy = arc_pos(t, 60.8, 61.8, (300, GY), (420, GY - 24), 120)
        mood, lean = "oops", 10 * math.sin(t * 20)
    elif t < 67.0:
        x, gy, mood = 420, GY - 24, ("oops" if t < 63.4 else "happy")
    elif t < 67.8:
        x, gy = arc_pos(t, 67.0, 67.8, (420, GY - 24), (NH, GY), 80)
    elif t < 89.4:
        mood = "smile"
        if 80.4 < t < 82.0:
            mood = "oops"
    elif t < 90.4:
        x, run = seg(t, 89.4, 90.4, NH, 300), t
    elif t < 91.4:
        x, lean, mood = 300, 12, "strain"
        gy = GY - hop(t, 90.9, 0.5, 26)
    elif t < 92.0:
        x = 300
    elif t < 93.4:
        x, run = seg(t, 92.0, 93.4, 300, 880), t
    elif t < 101.0:
        x, mood = 880, "smile"
        if 97.2 < t < 100.0:
            mood = "oops"
    elif t < 102.6:
        x, run = seg(t, 101.0, 102.6, 880, 820), t * 0.5
    elif t < 112.4:
        x, mood = 820, ("sad" if 104.4 <= t < 106.0 else "happy")
    elif t < 113.4:
        x, run = seg(t, 112.4, 113.4, 820, 530), t
    elif t < 118.0:
        x = 530
        if 113.6 < t < 115.4:
            lean, mood = -10, "strain"
    elif t < 118.8:
        x, gy = arc_pos(t, 118.0, 118.8, (530, GY), (270, GY), 210)
    elif t < 119.4:
        x = 270
    elif t < 129.4:
        x, run, lean = cks[0] - 130, t * 0.6, 10
    elif t < 131.4:
        x = 770
        gy = GY - hop(t, 130.4, 0.6, 26)
    else:
        x = 770
        if t > 152.8:
            gy = GY - dance(t, 0.0, 18)
    return x, gy, mood, lean, run


def snowy_nuno(t):
    return 17.4 <= t < 22.3


def lulu_state(t, cks):
    """x, mood, lift, walk"""
    x, mood, lift, walk = LH, "happy", 0.0, 0.0
    if t < 31.0:
        x = 420
        if t < 9.0:
            lift = 4 * abs(math.sin(t * 4.2 + 1.5))
        elif t < 17.0:
            mood = "smile"
        elif t < 19.0:
            mood = "oops"
    elif t < 33.0:
        x, walk = seg(t, 31.0, 33.0, 420, LH), t
    elif t < 92.2:
        if 49.8 <= t < 54.6:
            mood = "sad"
        elif 58.8 < t < 63.4 or 80.4 < t < 82.0:
            mood = "oops"
        elif 75.0 < t < 80.4:
            mood = "smile"
    elif t < 97.0:
        x, walk, mood = lin(t, 92.2, 97.0, LH, 660), t * 0.5, "strain"
    elif t < 113.0:
        x, mood = 660, "oops"
        if t > 100.0:
            mood = "sad" if t < 106.0 else "happy"
    elif t < 119.4:
        x = 660
    elif t < 129.4:
        tx = min(1200, max(660, cks[0] + 300))
        x, walk = tx, t
    else:
        x = 1200
        if t > 152.8:
            lift = dance(t, 0.4, 16)
        elif 130.6 < t < 131.4:
            lift = hop(t, 131.0, 0.6, 20)
    return x, mood, lift, walk


def juniper_state(t):
    """x, mood, lean, lift, walk ou None"""
    if t < 33.6:
        return None
    x, mood, lean, lift, walk = JH, "happy", 0.0, 0.0, 0.0
    if t < 35.0:
        x, walk = seg(t, 33.6, 35.0, CX, JH), t
    elif t < 55.0:
        if 45.4 <= t < 49.8:
            mood = "smile"
        elif 49.8 <= t < 51.2:
            mood = "sad"
        elif 51.2 <= t < 52.6:
            mood, lean = "strain", 10 + 3 * math.sin(t * 30)
        elif 52.6 <= t < 54.6:
            mood = "sad"
    elif t < 56.0:
        x, walk = seg(t, 55.0, 56.0, JH, CX), t
    elif t < 100.0:
        x = CX
        if 58.8 < t < 63.4 or 80.4 < t < 82.0 or 97.2 < t < 100.0:
            mood = "oops"
        if 90.4 < t < 91.4:
            lift = hop(t, 90.9, 0.5, 20)
    elif t < 101.6:
        x, walk, mood = seg(t, 100.0, 101.6, CX, 250), t, "sad"
    elif t < 117.8:
        x = 250
        mood = "sad" if t < 106.0 else "happy"
        if 113.6 < t < 115.4:
            mood, lean = "strain", 8
    elif t < 118.8:
        x, walk = seg(t, 117.8, 118.8, 250, 150), t
    elif t < 129.4:
        cx = seg(t, 119.4, 129.4, 400, 900) if t >= 119.4 else 400
        x, walk, lean = cx - 250, (t if t >= 119.4 else 0.0), 8
    else:
        x = 650
        if 130.0 < t < 131.4:
            lift = hop(t, 130.4, 0.6, 24)
        if t > 152.8:
            lift = dance(t, 0.8, 16)
    return x, mood, lean, lift, walk


def HOVER(t):
    return 640 + 40 * math.sin(t * 1.2), 290 + 12 * math.sin(t * 2.6)


def flutter_state(t, cks):
    """(x, y, wing_speed, asleep)"""
    if t < 25.0:
        return None
    if t < 27.4:
        g = (t - 25.0) / 2.4
        a, b = (1340, 150), HOVER(27.4)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16, False
    if t < 73.8:
        return HOVER(t) + (14, False)
    edge = (500, GY - 46)
    if t < 75.0:
        return toward(t, 73.8, 75.0, HOVER(73.8), edge) + (16, False)
    if t < 80.4:
        return edge[0] + 3 * math.sin(t * 20), edge[1] - 8 - 6 * abs(math.sin(t * 3)), 32, False
    perch = (430, GY - 40)
    if t < 81.0:
        x, y = arc_pos(t, 80.4, 81.0, (edge[0], edge[1] - 10), perch, 40)
        return x, y, 6, False
    if t < 88.4:
        return perch[0], perch[1], 1.2 if t > 86.6 else 4, t > 86.6
    if t < 89.8:
        return toward(t, 88.4, 89.8, perch, HOVER(89.8)) + (16, False)
    if t < 119.4:
        return HOVER(t) + (14, False)
    ahead = lambda tt: (min(1060, cks[0] + 200 if cks else 1060), 320 + 10 * math.sin(tt * 3))
    if t < 129.4:
        return ahead(t) + (14, False)
    if t < 152.8:
        x, y = 900 + 30 * math.sin(t * 1.2), 300 + 12 * math.sin(t * 2.6)
        if t < 130.4:
            return toward(t, 129.4, 130.4, ahead(129.4), (x, y)) + (14, False)
        return x, y, 14, False
    return 640 + 200 * math.sin((t - 152.8) * 1.4), 290 + 40 * math.sin((t - 152.8) * 2.8), 18, False


def snow_on_goat(d, nx, ngy, lean):
    hx, hy = nx + lean, ngy - 158
    for dx, dy, r in [(-22, -40, 17), (14, -46, 19), (-2, -58, 13), (34, -26, 11), (-36, -22, 11)]:
        circ(d, hx + dx, hy + dy, r + 2, OUT)
        circ(d, hx + dx, hy + dy, r, SNOWL)
    for dx in (-10, 8):
        circ(d, hx + dx, hy + 46, 9, SNOWL)


def flakes_out(d, cx, cy, g, n=12, rr=110):
    if not 0 < g < 1:
        return
    for i in range(n):
        a = i * 2 * math.pi / n + 0.3
        rad = 30 + rr * g
        circ(d, cx + rad * math.cos(a), cy + rad * 0.8 * math.sin(a) + 40 * g * g, 7 * (1 - g) + 2, (255, 255, 255))


def puff_cloud(d, cx, cy, g, n=12, rr=90):
    if not 0 < g < 1:
        return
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


def snowfall(d, t, a):
    if a <= 0:
        return
    for i in range(50):
        r = random.Random(500 + i)
        x = (r.uniform(0, 1280) + 20 * math.sin(t * 0.8 + i)) % 1280
        y = (r.uniform(0, 720) + t * r.uniform(30, 60)) % 740 - 10
        if r.random() < a:
            circ(d, x, y, r.uniform(2.5, 4.5), (255, 255, 255))


def sparkles(d, t, a):
    if a <= 0:
        return
    for i in range(26):
        r = random.Random(900 + i)
        x, y = r.uniform(30, 1250), r.uniform(60, 600)
        tw = math.sin(t * 4 + i * 1.7)
        if tw > 0.2 and r.random() < a:
            star(d, x, y, 9 * tw, t + i, (255, 245, 170) if i % 2 else (255, 255, 255))


def smell(d, t, a):
    """Les petites vagues de bonne odeur qui sortent de la fenêtre de la cabane."""
    if a <= 0:
        return
    for k in range(3):
        pts = []
        for i in range(30):
            u = i / 29
            if u > a:
                break
            x = CX - 40 + 520 * u
            y = 400 + k * 34 - 60 * u + 12 * math.sin(u * 12 - t * 4 + k)
            pts.append((P(x), P(y)))
        if len(pts) > 1:
            d.line(pts, fill=(245, 160, 200), width=P(5))


def piece(d, x, y, r):
    if r < 1:
        return
    circ(d, x, y, r + 2, (140, 85, 40))
    circ(d, x, y, r, CK)
    circ(d, x - r * 0.3, y - r * 0.2, max(1.5, r * 0.22), SPR[0])
    circ(d, x + r * 0.35, y + r * 0.25, max(1.5, r * 0.22), SPR[1])
    star(d, x + r * 0.1, y - r * 0.05, r * 0.35, 0, ICE) if r > 8 else None


def bites(t, starts):
    return sum(1 for s in starts if t >= s)


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    sun(d, t)
    for bx, y, kk, sp in [(380, 150, 0.7, 7), (820, 95, 0.6, 10), (1200, 220, 0.5, 6)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk)
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    tops = {}

    lights = ease((t - 148.4) / 1.0)
    pine(d, PINEX, GY + 4, PINEH)
    if 16.8 < t < 17.6:                                      # le sapin tremble
        pass
    bulbs(d, pine_lights(), t, lights)
    cabin(d, t, ease((t - 33.2) / 0.4) * (1 - ease((t - 36.0) / 0.4)))
    bulbs(d, roof_lights(), t, lights)
    smell(d, t, ease((t - 6.0) / 3.0) * (1 - ease((t - 34.0) / 2.0)))
    table(d, t)

    lx0 = lulu_state(t, (400,))[0]
    cks = cookie_state(t, lx0)
    ref = cks if cks else (900,)
    nx, ngy, nmood, nlean, nrun = nuno_state(t, ref)
    lx, lmood, llift, lwalk = lulu_state(t, ref)
    js = juniper_state(t)
    fp = flutter_state(t, cks)

    on_back = cks and 91.6 <= t < 98.0
    if cks and not on_back and not (61.8 <= t < 67.0):
        cookie(d, *cks)
    if js:
        tops["juniper"] = moose(d, js[0], GY, t, js[1], talking("juniper", t), js[2], js[3], js[4])
    if cks and 61.8 <= t < 67.0:                             # Nuno assis sur le biscuit
        cookie(d, *cks)
    lgy = GY - max(0.0, llift)
    tops["lulu"] = lamb(d, lx, lgy, t, lmood, talking("lulu", t), False, min(0.0, llift), lwalk, 0.0)
    if on_back:
        cookie(d, *cks)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if snowy_nuno(t):
        snow_on_goat(d, nx, ngy, nlean)
    if 17.0 <= t < 17.4:                                     # le paquet de neige tombe du sapin
        g = (t - 17.0) / 0.4
        circ(d, lerp(830, nx, g), lerp(GY - 300, GY - 220, g * g), 24, SNOWL)

    # les morceaux de biscuit partagés
    if t >= 138.0:
        targets = []
        nhx, nhy = nx + nlean, ngy - 158
        targets.append(((nhx + 40, nhy + 30), 20, [142.2, 144.6]))
        lt = tops["lulu"]
        targets.append(((lt[0] + 34, lt[1] + 66), 20, [140.6, 143.8]))
        if js:
            jt = tops["juniper"]
            targets.append(((jt[0] + 36, jt[1] + 112), 20, [146.2, 148.6]))
    if fp:
        fx, fy = fp[0], fp[1]
        tops["flutter"] = butterfly(d, fx, fy, t, 1.3, (255, 140, 40), (255, 210, 70), not fp[3],
                                    talking("flutter", t), fp[2])
        d.rounded_rectangle([P(fx - 10), P(fy - 13), P(fx + 10), P(fy - 7)], radius=P(3), fill=(70, 140, 230))
        d.line([P(fx + 6), P(fy - 9), P(fx + 12), P(fy + 6)], fill=(70, 140, 230), width=P(4))
        if fp[3]:                                            # Flutter fait la sieste
            for k in range(3):
                u = ((t - 86.6) * 0.7 + k / 3) % 1
                d.text((P(fx + 20 + 30 * u), P(fy - 30 - 50 * u)), "z", font=font(20 + 10 * u),
                       fill=(90, 60, 140), anchor="mm")
    if t >= 138.0:
        if fp:
            targets.append(((fp[0] + 2, fp[1] + 14), 6, [145.8]))
        for i, ((tx, ty), r, bs) in enumerate(targets):
            g = ease((t - 138.0 - 0.15 * i) / 1.4)
            x, y = arc_pos(g, 0, 1, TABLEC, (tx, ty), 120)
            rr = r * (1 - 0.35 * bites(t, bs)) if g >= 1 else r
            if t > 149.0:
                rr = 0
            piece(d, x, y, rr)

    # ---------------- effets
    if 16.8 < t < 17.8:
        splash_stars(d, 800, GY - 200, (t - 16.8) / 1.0, 6, 30)
    if 17.4 < t < 18.2:
        flakes_out(d, nx, ngy - 240, (t - 17.4) / 0.8, 10, 70)
    if 21.8 < t < 22.8:
        flakes_out(d, nx, ngy - 200, (t - 21.8) / 1.0)
    if 25.0 < t < 26.2 and fp:
        splash_stars(d, fp[0], fp[1], (t - 25.0) / 1.2, 6, 26)
    if 33.4 < t < 34.6:
        splash_stars(d, CX, GY - 70, (t - 33.4) / 1.2, 8, 50)
    if 35.0 < t < 36.4:
        splash_stars(d, 420, GY - 40, (t - 35.0) / 1.4, 8, 70)
    if 61.8 < t < 62.8:
        splash_stars(d, 420, GY - 150, (t - 61.8) / 1.0, 8, 60)
    if 67.6 < t < 68.6:
        puff_cloud(d, NH, GY - 10, (t - 67.6) / 1.0, 8, 50)
    if 80.6 < t < 81.6:
        splash_stars(d, 430, GY - 50, (t - 80.6) / 1.0, 6, 30)
    if 91.4 < t < 92.4:
        splash_stars(d, 560, GY - 130, (t - 91.4) / 1.0, 8, 60)
    if 97.9 < t < 98.9:
        puff_cloud(d, 470, GY - 10, (t - 97.9) / 1.0, 10, 60)
    if 99.7 < t < 100.7:
        puff_cloud(d, 400, GY - 10, (t - 99.7) / 1.0, 12, 80)
    if 106.2 < t < 107.4:
        splash_stars(d, 400, GY - 40, (t - 106.2) / 1.2, 8, 70)
    if 111.6 < t < 113.0:
        splash_stars(d, 640, 380, (t - 111.6) / 1.4, 10, 80)
    if 115.4 < t < 116.6:
        splash_stars(d, 400, GY - 70, (t - 115.4) / 1.2, 8, 80)
    if 119.4 < t < 129.4 and cks:
        for k in range(3):
            u = ((t - 119.4) * 1.5 + k / 3) % 1
            circ(d, cks[0] - 60 - 60 * u, GY - 6 - 24 * math.sin(math.pi * u), 5, (255, 255, 255))
    if 131.4 < t < 132.8:
        splash_stars(d, TABLEC[0], TABLEC[1] - 20, (t - 131.4) / 1.4, 10, 70)
    if 138.0 < t < 139.2:
        splash_stars(d, TABLEC[0], TABLEC[1], (t - 138.0) / 1.2, 8, 60)
    if 146.8 < t < 148.4 and js:
        hearts(d, tops["juniper"][0], tops["juniper"][1] - 10, (t - 146.8) / 1.6)
    if 153.0 < t < 154.4:
        splash_stars(d, nx, ngy - 130, (t - 153.0) / 1.4, 8, 50)

    sparkles(d, t, ease((t - 148.4) / 1.5))
    snowfall(d, t, 0.25 + 0.3 * ease((t - 148.0) / 2.0))

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "juniper", "flutter"):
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
