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



# ---------------------------------------------------------------- monde : le chemin de Mamie Pingouin, un après-midi de Noël
SNOW, SNOWD, SNOWL = (240, 245, 252), (222, 230, 246), (252, 253, 255)
OUT = (150, 166, 208)
NH, LH = 380, 200                            # places de Nuno et Lulu
TREEX, TREEH = 95, 300                       # le petit sapin (le ballon rouge finit tout en haut)
HX = 1150                                    # la maison de Mamie Pingouin
BOX0, BOXW, BOXH = 700, 150, 130             # le grand cadeau
DS0, DS1, DEPTH = 680, 1010, 46              # la neige profonde
BALL = (310, GY - 25)
TREETOP = (TREEX, GY - TREEH - 22)


def night(t):
    return ease((t - 138.0) / 6.0)


def pine(d, x, y, h, col=(55, 130, 85)):
    d.rectangle([P(x - 6), P(y - 14), P(x + 6), P(y)], fill=(120, 85, 55))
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
    cx, cy = 300, lerp(-130, 120, ease((t - 4.2) / 1.6))
    if t > 128.0:
        cy = lerp(120, 470, ease((t - 128.0) / 12.0))
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 60 * math.cos(a)), P(cy + 60 * math.sin(a)),
                P(cx + 80 * math.cos(a)), P(cy + 80 * math.sin(a))], fill=(255, 210, 90), width=P(8))
    circ(d, cx, cy, 50, (255, 215, 90))
    circ(d, cx, cy, 43, (255, 232, 130))
    sleepy = t > 128.0
    for sx in (-1, 1):
        if sleepy:
            d.arc([P(cx + sx * 15 - 6), P(cy - 10), P(cx + sx * 15 + 6), P(cy - 2)], 0, 180, fill=(90, 60, 40), width=P(3))
        else:
            circ(d, cx + sx * 15, cy - 7, 5, (90, 60, 40))
    d.arc([P(cx - 16), P(cy - 2), P(cx + 16), P(cy + 20)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 27, cy + 9, 7, (255, 170, 120))
    circ(d, cx + 27, cy + 9, 7, (255, 170, 120))


def sky(d, t):
    nf = night(t)
    top = lerpc((125, 170, 230), (12, 20, 62), nf)
    bot = lerpc((235, 215, 235), (60, 60, 130), nf)
    if 132.0 < t < 146.0:                                    # coucher du soleil rose et orange
        bot = lerpc(bot, (250, 170, 150), 0.7 * math.sin(math.pi * clamp01((t - 132.0) / 14.0)))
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
    gx, gy = 560, 590
    d.rectangle([P(gx - 34), P(gy - 40), P(gx + 34), P(gy)], fill=(200, 70, 70))
    d.polygon([(P(gx - 42), P(gy - 38)), (P(gx + 42), P(gy - 38)), (P(gx), P(gy - 70))], fill=(250, 252, 255))
    d.rectangle([P(gx - 10), P(gy - 24), P(gx + 10), P(gy)], fill=(250, 245, 240))
    for x, hh in [(260, 90), (330, 70), (760, 85), (820, 65), (980, 80)]:
        pine(d, x, 604, hh)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOW)
    for i in range(4):
        d.rectangle([0, P(618 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOW, SNOWD, (i + 1) / 5))
    rng = random.Random(24)
    for _ in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(616, 716)
        ell(d, x, y, rng.uniform(12, 26), 4, (205, 215, 238))
    for _ in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(612, 716)
        circ(d, x, y, 2.5, (255, 255, 255))
    return img


# ---------------------------------------------------------------- la neige profonde
HOLES = [(930, 68.5, 44), (865, 69.1, 36), (795, 69.7, 36), (775, 102.8, 36), (815, 102.8, 34)]


def xf(t):
    return lin(t, 121.0, 129.0, DS0 + 20, DS1 + 20)


def base_dep(x):
    if x <= DS0 or x >= DS1:
        return 0.0
    return DEPTH * ease(min(1.0, min(x - DS0, DS1 - x) / 40.0))


def dep(x, t):
    b = base_dep(x)
    if b <= 0:
        return 0.0
    fl = 0.0
    for hx, ht, w in HOLES:
        if t >= ht:
            fl = max(fl, ease((t - ht) / 0.25) * clamp01(1.3 - abs(x - hx) / w))
    if t >= 121.0:
        fl = max(fl, clamp01((xf(t) - x) / 40.0))
    return b * (1 - 0.9 * fl)


def draw_deep(img, d, t):
    top = [(P(x), P(GY - dep(x, t))) for x in range(DS0 - 2, DS1 + 4, 4)]
    d.polygon(top + [(P(DS1 + 2), P(GY + 14)), (P(DS0 - 2), P(GY + 14))], fill=SNOWL)
    d.line(top, fill=OUT, width=P(3))
    sh = [(P(x), P(GY - dep(x, t) * 0.45 + 4)) for x in range(DS0 + 20, DS1 - 16, 4)]
    d.line(sh, fill=(228, 234, 248), width=P(6))
    for i in range(10):                                      # la neige qui scintille
        x = DS0 + 30 + i * 31
        if 0.5 + 0.5 * math.sin(t * 3 + i * 1.7) > 0.6:
            circ(d, x, GY - dep(x, t) + 10, 2.5, (255, 255, 255))
    land = make_land()
    box = (P(600), P(GY + 14), P(1040), int(H * S))
    img.paste(land.crop(box), box[:2], land.crop(box))


# ---------------------------------------------------------------- décor : le petit sapin et la maison de Mamie
LIGHTC = [(255, 90, 90), (255, 215, 60), (90, 200, 255), (120, 230, 120), (240, 130, 230)]


def tree_lights(t):
    pts = []
    y = GY + 4
    for k in range(3):
        w = (0.55 - k * 0.12) * TREEH
        y0 = y - 10 - k * TREEH * 0.27
        n = 5 - k
        for i in range(n):
            pts.append((TREEX + (-0.38 + 0.76 * i / (n - 1)) * w, y0 - 8 - 6 * math.sin(i * 1.3)))
    return pts


def roof_lights():
    pts = []
    for i in range(8):
        u = (i + 0.5) / 8
        pts.append((lerp(1030, HX, u), lerp(GY - 165, GY - 265, u) + 6))
        pts.append((lerp(1270, HX, u), lerp(GY - 165, GY - 265, u) + 6))
    return pts


def bulbs(d, pts, t, on):
    for i, (x, y) in enumerate(pts):
        if on <= 0:
            circ(d, x, y, 6, (120, 120, 140))
            continue
        tw = 0.6 + 0.4 * math.sin(t * 5 + i * 1.9)
        col = LIGHTC[i % 5]
        g = clamp01(on * 3 - (i % 5) * 0.3)
        circ(d, x, y, 6 + 5 * g * tw, lerpc((120, 120, 140), lerpc(col, (255, 255, 255), 0.3), g * 0.5))
        circ(d, x, y, 6, lerpc((120, 120, 140), col, g))


def house(d, t, open_=0.0):
    x0, x1, wt = HX - 105, HX + 105, GY - 170
    d.rectangle([P(x0 - 3), P(wt - 3), P(x1 + 3), P(GY)], fill=(150, 100, 70))
    d.rectangle([P(x0), P(wt), P(x1), P(GY)], fill=(235, 190, 120))
    for k in range(1, 6):                                    # les rondins
        d.line([P(x0), P(wt + k * 28), P(x1), P(wt + k * 28)], fill=(205, 155, 95), width=P(3))
    # cheminée et fumée
    d.rectangle([P(HX + 50), P(GY - 255), P(HX + 76), P(GY - 205)], fill=(170, 90, 80))
    d.rectangle([P(HX + 46), P(GY - 262), P(HX + 80), P(GY - 250)], fill=SNOWL)
    for k in range(4):
        u = (t * 0.35 + k / 4) % 1
        circ(d, HX + 63 + 25 * math.sin(u * 5 + k), GY - 275 - 120 * u, 10 + 14 * u, lerpc((245, 245, 250), (225, 225, 240), u))
    # toit rouge couvert de neige
    d.polygon([(P(1028), P(GY - 162)), (P(1272), P(GY - 162)), (P(HX), P(GY - 268))], fill=(200, 70, 70))
    d.polygon([(P(1050), P(GY - 174)), (P(1250), P(GY - 174)), (P(HX), P(GY - 262))], fill=SNOWL)
    for k in range(7):
        circ(d, 1050 + k * 33, GY - 172, 9, SNOWL)
    # fenêtre ronde
    nf = night(t)
    wc = lerpc((150, 200, 240), (255, 210, 120), max(nf, open_))
    circ(d, HX - 62, GY - 105, 25, (150, 100, 70))
    circ(d, HX - 62, GY - 105, 21, wc)
    d.line([P(HX - 83), P(GY - 105), P(HX - 41), P(GY - 105)], fill=(150, 100, 70), width=P(3))
    d.line([P(HX - 62), P(GY - 126), P(HX - 62), P(GY - 84)], fill=(150, 100, 70), width=P(3))
    # couronne au-dessus de la porte
    d.ellipse([P(HX - 18), P(GY - 156), P(HX + 18), P(GY - 120)], outline=(60, 140, 80), width=P(8))
    for a in range(0, 360, 60):
        circ(d, HX + 14 * math.cos(math.radians(a)), GY - 138 + 14 * math.sin(math.radians(a)), 3, (230, 60, 60))
    bow(d, HX, GY - 122, 0.6, (230, 60, 60))
    # porte
    dx0, dx1, dy0 = HX - 32, HX + 32, GY - 110
    d.rounded_rectangle([P(dx0 - 4), P(dy0 - 4), P(dx1 + 4), P(GY)], radius=P(30), fill=(150, 100, 70))
    if open_ > 0:
        d.rounded_rectangle([P(dx0), P(dy0), P(dx1), P(GY)], radius=P(28), fill=(255, 205, 120))
        dw = (dx1 - dx0) * (1 - 0.8 * open_)
        d.rounded_rectangle([P(dx0), P(dy0), P(dx0 + dw), P(GY)], radius=P(10), fill=(60, 130, 80))
    else:
        d.rounded_rectangle([P(dx0), P(dy0), P(dx1), P(GY)], radius=P(28), fill=(70, 150, 90))
        circ(d, dx1 - 12, GY - 50, 5, (255, 210, 70))
    d.rectangle([P(x0 - 10), P(GY - 6), P(x1 + 10), P(GY + 4)], fill=SNOWL)


# ---------------------------------------------------------------- le cadeau
BLUE, BLUED, RIB = (85, 140, 230), (45, 80, 160), (255, 205, 60)


def bow(d, x, y, k=1.0, col=RIB):
    dark = lerpc(col, (120, 80, 30), 0.35)
    for sx in (-1, 1):
        d.polygon([(P(x + sx * 4 * k), P(y + 4 * k)), (P(x + sx * 12 * k), P(y + 24 * k)), (P(x + sx * 20 * k), P(y + 20 * k))],
                  fill=dark)
        ell(d, x + sx * 19 * k, y - 4 * k, 19 * k, 12 * k, dark)
        ell(d, x + sx * 18 * k, y - 5 * k, 15 * k, 9 * k, col)
        ell(d, x + sx * 18 * k, y - 5 * k, 6 * k, 3 * k, dark)
    circ(d, x, y - 2 * k, 8 * k, dark)
    circ(d, x, y - 2 * k, 6 * k, col)


def rrect(d, cx, cy, w, h, rot, col):
    c, s = math.cos(rot), math.sin(rot)
    pts = []
    for px, py in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        pts.append((P(cx + px * c - py * s), P(cy + px * s + py * c)))
    d.polygon(pts, fill=col)


def gift(d, cx, t, rib=True, lid_up=0.0, lid_rot=0.0):
    w, h = BOXW, BOXH
    x0, top = cx - w / 2, GY - h + 20
    d.rectangle([P(x0 - 3), P(top), P(x0 + w + 3), P(GY)], fill=BLUED)
    d.rectangle([P(x0), P(top), P(x0 + w), P(GY)], fill=BLUE)
    for i in range(4):                                       # papier à étoiles
        for j in range(3):
            sx, sy = x0 + 20 + i * 37 + (j % 2) * 16, top + 22 + j * 32
            star(d, sx, sy, 7, 0.3, (190, 215, 255))
    if rib:
        d.rectangle([P(cx - 11), P(top), P(cx + 11), P(GY)], fill=RIB)
        d.rectangle([P(x0), P(top + 46), P(x0 + w), P(top + 66)], fill=RIB)
    if lid_up > 2:
        d.rectangle([P(x0 + 4), P(top), P(x0 + w - 4), P(top + 10)], fill=(40, 50, 90))
    ly = top - 10 - lid_up
    rrect(d, cx, ly, w + 20, 28, lid_rot, BLUED)
    rrect(d, cx, ly, w + 14, 22, lid_rot, (105, 160, 245))
    if rib:
        d.rectangle([P(cx - 11), P(ly - 12), P(cx + 11), P(ly + 12)], fill=RIB)
        bow(d, cx, ly - 24, 1.2)
    return top - 24                                         # dessus du couvercle


def box_state(t):
    """(x, ruban ?, couvercle levé, rotation du couvercle)"""
    x = BOX0
    if 30.8 < t < 31.4 or 33.0 < t < 33.6:
        x += 5 * math.sin(t * 45)
    if 49.8 < t < 52.0:
        x += 2 * math.sin(t * 40)
    if 58.4 <= t < 59.2:
        x = seg(t, 58.4, 59.2, BOX0, 820)
    elif 59.2 <= t < 133.6:
        x = 820
    elif t >= 133.6:
        x = seg(t, 133.6, 139.0, 820, 975)
    lid, rot = 0.0, 0.0
    if 147.6 <= t < 151.0:
        lid = 50 * back((t - 147.6) / 0.4) * (1 - ease((t - 150.6) / 0.4))
        rot = 0.25 * ease((t - 147.6) / 0.4) * (1 - ease((t - 150.6) / 0.4))
    return x, t < 80.6, lid, rot


# ---------------------------------------------------------------- l'invitée : Poppy la petite pingouine
PBODY, PBELLY, PORANGE = (45, 52, 85), (252, 250, 244), (255, 160, 50)
HATR = (225, 60, 70)


def penguin_hat(d, hx, hy, s):
    d.pieslice([P(hx - 31 * s), P(hy - 44 * s), P(hx + 31 * s), P(hy + 14 * s)], 180, 360, fill=HATR)
    d.rectangle([P(hx - 32 * s), P(hy - 18 * s), P(hx + 32 * s), P(hy - 7 * s)], fill=(250, 250, 255))
    for k in range(4):
        d.line([P(hx - 18 * s + k * 12 * s), P(hy - 40 * s + abs(k - 1.5) * 4 * s), P(hx - 18 * s + k * 12 * s),
                P(hy - 20 * s)], fill=(200, 45, 60), width=P(2))
    circ(d, hx, hy - 46 * s, 10 * s, (250, 250, 255))


def penguin(d, x, gy, t, k=0.8, f=1, mood="smile", talk=0.0, lift=0.0, hat=True, flap=0.0, push=0.0,
            waddle=0.0, granny=False, scarf=True):
    """Poppy (ou Mamie Pingouin) : petit corps bleu nuit, ventre blanc, bec et pattes orange.
    Renvoie le haut de la tête."""
    s = k
    body = (78, 86, 118) if granny else PBODY
    wob = math.sin(waddle * 11) * 5 * s if waddle else 0.0
    by = gy - 52 * s - lift
    ell(d, x, gy + 2, 44 * s, 6, SNOWD)
    for sx in (-1, 1):                                       # pattes orange
        fl = max(0.0, math.sin(waddle * 11 + (0 if sx < 0 else math.pi))) * 6 * s if waddle else 0
        ell(d, x + sx * 17 * s, gy - 5 * s - lift - fl, 15 * s, 6 * s, PORANGE)
    ell(d, x + wob * 0.3, by, 42 * s, 52 * s, (30, 32, 55))
    ell(d, x + wob * 0.3, by, 39 * s, 49 * s, body)
    ell(d, x + wob * 0.4 + f * 3 * s, by + 8 * s, 29 * s, 39 * s, PBELLY)
    for sx in (-1, 1):                                       # nageoires
        up = flap * (0.6 + 0.4 * math.sin(t * 14 + sx)) if flap else 0.0
        if push and sx == f:
            pts = [(x + sx * 30 * s, by - 26 * s), (x + sx * 62 * s, by - 10 * s), (x + sx * 34 * s, by + 4 * s)]
        else:
            pts = [(x + sx * 33 * s, by - 26 * s), (x + sx * (50 + 14 * up) * s, by + (20 - 50 * up) * s),
                   (x + sx * 36 * s, by + 10 * s)]
        d.polygon([(P(a), P(b)) for a, b in pts], fill=body)
    hx, hy = x + wob + f * 3 * s, by - 58 * s
    circ(d, hx, hy, 32 * s, (30, 32, 55))
    circ(d, hx, hy, 30 * s, body)
    ell(d, hx + f * 3 * s, hy + 6 * s, 22 * s, 18 * s, PBELLY)       # visage blanc
    circ(d, hx + f * 3 * s - 11 * s, hy - 4 * s, 11 * s, PBELLY)
    circ(d, hx + f * 3 * s + 11 * s, hy - 4 * s, 11 * s, PBELLY)
    eyes(d, hx + f * 3 * s, hy - 4 * s, 10 * s, 6 * s, mood, t, 2.1 if granny else 4.4)
    if granny:                                               # lunettes rondes
        for sx in (-1, 1):
            ex = hx + f * 3 * s + sx * 10 * s
            d.ellipse([P(ex - 9 * s), P(hy - 13 * s), P(ex + 9 * s), P(hy + 5 * s)], outline=(150, 100, 60), width=P(3))
    # bec
    bx_, byk = hx + f * 4 * s, hy + 9 * s
    op = 7 * s * talk
    d.polygon([(P(bx_ - 7 * s), P(byk - 4 * s)), (P(bx_ + 7 * s), P(byk - 4 * s)), (P(bx_), P(byk + 4 * s))], fill=PORANGE)
    if op > 0.5:
        d.polygon([(P(bx_ - 6 * s), P(byk + 2 * s + op * 0.3)), (P(bx_ + 6 * s), P(byk + 2 * s + op * 0.3)),
                   (P(bx_), P(byk + 8 * s + op))], fill=(230, 120, 40))
    if mood in ("happy", "closed") and op <= 0.5:
        d.arc([P(bx_ - 9 * s), P(byk + 1 * s), P(bx_ + 9 * s), P(byk + 11 * s)], 20, 160, fill=INK, width=P(3))
    elif mood == "sad" and op <= 0.5:
        d.arc([P(bx_ - 8 * s), P(byk + 8 * s), P(bx_ + 8 * s), P(byk + 16 * s)], 200, 340, fill=INK, width=P(3))
    for sx in (-1, 1):
        circ(d, hx + f * 3 * s + sx * 19 * s, hy + 8 * s, 5 * s, (255, 160, 180))
    if granny:                                               # châle lilas
        d.pieslice([P(x - 42 * s), P(by - 50 * s), P(x + 42 * s), P(by + 10 * s)], 0, 180, fill=(185, 150, 225))
        for i in range(5):
            circ(d, x - 30 * s + i * 15 * s, by - 18 * s + 12 * s * math.sin(math.pi * i / 4), 3 * s, (240, 225, 255))
    elif scarf:                                              # écharpe verte
        ell(d, x + wob * 0.6, by - 32 * s, 30 * s, 9 * s, (70, 170, 110))
        d.rectangle([P(x - f * 14 * s - 6 * s), P(by - 32 * s), P(x - f * 14 * s + 6 * s), P(by - 6 * s)], fill=(70, 170, 110))
        d.rectangle([P(x - f * 14 * s - 6 * s), P(by - 14 * s), P(x - f * 14 * s + 6 * s), P(by - 10 * s)],
                    fill=(250, 250, 255))
    if hat:
        penguin_hat(d, hx, hy, s)
        return hx, hy - 58 * s
    return hx, hy - 36 * s


# ---------------------------------------------------------------- états des personnages
def bx_now(t):
    return box_state(t)[0]


def nuno_state(t):
    """x, gy, mood, lean, run"""
    x, gy, mood, lean, run = NH, GY, "happy", 0.0, 0.0
    if t < 9.6:
        gy = GY - hop(t, 0.9, 0.6, 30) - hop(t, 2.7, 0.6, 30)
        if t > 4.6:
            mood = "smile"
    elif t < 15.6:
        gy = GY - hop(t, 10.55, 0.5, 40)
        mood = "oops" if 10.8 < t < 12.6 else "happy"
    elif t < 57.4:
        mood = "happy"
        if 30.8 < t < 37.0:
            mood = "oops"
        elif 37.0 <= t < 45.6 or 50.0 <= t < 55.8:
            mood = "smile"
        elif 45.6 <= t < 50.0:
            mood = "sad"
    elif t < 58.4:
        x, run = seg(t, 57.4, 58.4, NH, 570), t
    elif t < 59.2:
        x, lean, mood, run = seg(t, 58.4, 59.2, 570, 690), 20, "strain", t
    elif t < 60.2:
        x, gy = arc_pos(t, 59.2, 60.2, (690, GY), (930, GY + 130), 150)
        mood, lean = "oops", 10 * math.sin(t * 20)
    elif t < 65.6:
        x, gy, mood = 930, GY + 130, "oops"
        if 64.4 < t:
            x += 6 * math.sin(t * 30)
    elif t < 66.2:
        x, gy, mood = 930, lerp(GY + 130, GY + 60, ease((t - 65.6) / 0.6)), "dizzy"
    elif t < 68.4:
        x, gy, mood = 930, GY + 60, ("dizzy" if t < 66.4 else "happy")
    elif t < 70.2:
        x, gy = hops(t, [(930, GY + 60), (865, GY), (795, GY), (640, GY)], 68.4, 0.6, 60)
        mood = "happy"
    elif t < 71.8:
        x, mood = 640, "happy"
        if t > 70.6:
            lean, mood = 14 * math.sin(t * 30), "closed"
    elif t < 73.0:
        x, run = seg(t, 71.8, 73.0, 640, NH), t
    elif t < 100.4:
        mood = "smile"
        if 80.6 < t < 82.6 or 96.4 < t < 100.4:
            mood = "oops"
        elif 82.6 <= t < 88.0:
            mood = "happy"
    elif t < 101.0:
        x, run = seg(t, 100.4, 101.0, NH, 690), t
    elif t < 102.6:
        x, lean, mood = 690, -12 + 6 * math.sin(t * 20), "strain"
    elif t < 103.6:
        x, gy = arc_pos(t, 102.6, 103.6, (690, GY), (NH, GY), 90)
        mood = "oops"
    elif t < 117.0:
        mood = "happy"
        if 107.2 < t < 109.2:
            mood = "sad"
        elif 109.2 <= t < 113.0:
            mood = "smile"
    elif t < 118.6:
        x, run = seg(t, 117.0, 118.6, NH, 740), t
    elif t < 121.0:
        x = 740
    elif t < 129.0:
        x = xf(t) + 40
        gy = GY - abs(math.sin(math.pi * (t - 121.0) / 0.5)) * 36
    elif t < 129.4:
        x = xf(129.0) + 40
    elif t < 131.4:
        x, run = seg(t, 129.4, 131.4, xf(129.0) + 40, 690), t
    elif t < 133.6:
        x = 690
    elif t < 139.0:
        x, lean, run, mood = bx_now(t) - 130, 16, t, "strain"
        if t > 135.4:
            mood = "happy"
    else:
        x = seg(t, 139.4, 140.6, 845, 790)
        if 139.8 < t < 143.6:
            mood = "smile"
        if t > 160.6:
            gy = GY - dance(t, 0.0, 18)
        elif 150.0 < t < 151.0:
            gy = GY - hop(t, 150.5, 0.6, 26)
    return x, gy, mood, lean, run


def snowy_nuno(t):
    return 65.6 <= t < 70.9


def lulu_state(t):
    """x, mood, lift, walk"""
    x, mood, lift, walk = LH, "happy", 0.0, 0.0
    if t < 91.0:
        if t < 9.4:
            lift = 4 * abs(math.sin(t * 4.2 + 1.5))
        elif t < 9.8:
            x = seg(t, 9.4, 9.6, LH, LH + 14) if t < 9.6 else seg(t, 9.6, 9.8, LH + 14, LH)
        if 30.8 < t < 37.0 or 60.2 < t < 66.2:
            mood = "oops"
        elif 45.6 <= t < 50.0:
            mood = "sad"
        elif 37.0 <= t < 45.6 or 73.0 < t < 80.6:
            mood = "smile"
        elif 80.6 <= t < 82.6:
            mood = "oops"
    elif t < 93.4:
        x, walk, mood = seg(t, 91.0, 93.4, LH, 700), t, "smile"
    elif t < 96.4:
        x, walk, mood = lin(t, 93.4, 96.4, 700, 790), t * 0.6, "strain"
        lift = -60 * ease((x - 720) / 70)
    elif t < 101.0:
        x, lift = 790, -60 + 3 * math.sin(t * 6)
        mood = "oops" if t < 98.2 else "sad"
    elif t < 102.6:
        x, lift, mood = 790, -60 + 10 * (t - 101.0) / 1.6 + 3 * math.sin(t * 20), "strain"
    elif t < 103.6:
        x, y = arc_pos(t, 102.6, 103.6, (790, GY + 50), (600, GY), 120)
        lift, mood = GY - y, "happy"
    elif t < 121.0:
        x = 600
        mood = "happy"
        if 107.2 < t < 109.2:
            mood = "sad"
        elif 109.2 <= t < 115.0:
            mood = "smile"
    elif t < 129.4:
        tx = max(600, xf(t) - 200)
        x = tx
        if tx > 600:
            walk = t
            lift = hop(t, 0.25 + 0.5 * int(t / 0.5), 0.3, 6)
    elif t < 131.4:
        x, walk = seg(t, 129.4, 131.4, max(600, xf(129.0) - 200), 580), t
    elif t < 133.6:
        x = 580
    elif t < 139.0:
        x, walk, mood = bx_now(t) - 240, t, "strain"
        if t > 135.4:
            mood = "happy"
    else:
        x, walk = seg(t, 139.4, 140.6, 735, 590), (t if t < 140.6 else 0.0)
        if t > 160.6:
            lift = dance(t, 0.4, 16)
        elif 150.0 < t < 151.0:
            lift = hop(t, 150.6, 0.6, 22)
    return x, mood, lift, walk


def poppy_state(t):
    """dict : x, gy, f, mood, lift, flap, push, waddle, hidden"""
    st = dict(x=BOX0, gy=GY, f=-1, mood="smile", lift=0.0, flap=0.0, push=0.0, waddle=0.0, hidden=False)
    TOP = GY - BOXH - 4
    if t < 36.6:
        st["hidden"] = True
    elif t < 38.0:
        st.update(x=seg(t, 36.6, 38.0, BOX0, 600), waddle=t, mood="happy")
    elif t < 49.8:
        st.update(x=600, mood="sad" if 45.6 <= t else "happy")
        if 41.6 < t < 43.2:
            st["flap"] = 0.7
    elif t < 52.0:
        st.update(x=605, f=1, push=1.0, mood="strain")
    elif t < 56.4:
        st.update(x=600, f=1 if t < 54.0 else -1, mood="smile" if t < 54.0 else "happy")
        if t < 54.0:
            st["flap"] = 0.0
            st["push"] = 1.0
    elif t < 57.2:
        x, y = arc_pos(t, 56.4, 57.2, (600, GY), (BOX0, TOP), 70)
        st.update(x=x, gy=y, mood="happy")
    elif t < 59.2:
        st.update(x=bx_now(t), gy=TOP, f=1, mood="happy", flap=0.8 if t > 58.4 else 0.0)
    elif t < 72.4:
        st.update(x=820, gy=TOP, f=1, mood="oops" if t < 66.2 else "smile")
        if t < 59.8:
            st["gy"] = TOP - hop(t, 59.5, 0.5, 30)
    elif t < 73.0:
        x, y = arc_pos(t, 72.4, 73.0, (820, TOP), (690, GY), 60)
        st.update(x=x, gy=y, mood="sad")
    elif t < 99.6:
        st.update(x=690, mood="smile")
        if 80.6 < t < 82.6 or 96.4 < t:
            st["mood"] = "oops"
        elif 82.6 <= t < 88.0:
            st["mood"] = "happy"
        if t > 93.0:
            st["f"] = 1
    elif t < 100.4:
        st.update(x=seg(t, 99.6, 100.4, 690, 610), waddle=t, mood="oops")
    elif t < 101.0:
        st.update(x=610, f=1, mood="smile")
    elif t < 102.6:
        st.update(x=610, f=1, push=1.0, mood="strain")
    elif t < 103.6:
        x, y = arc_pos(t, 102.6, 103.6, (610, GY), (470, GY), 70)
        st.update(x=x, gy=y, f=1, mood="oops")
    elif t < 108.6:
        st.update(x=470, f=1, mood="sad" if t > 107.0 else "happy")
    elif t < 109.8:
        st.update(x=seg(t, 108.6, 109.8, 470, 690), f=1, waddle=t, mood="smile")
    elif t < 121.0:
        st.update(x=690, f=1 if t < 112.8 else -1, mood="happy")
        if 109.8 <= t < 112.6:
            st.update(push=1.0)
    elif t < 129.4:
        tx = max(690, xf(t) - 70)
        st.update(x=tx, f=1, mood="happy")
        if tx > 690:
            st.update(waddle=t, flap=0.6)
    elif t < 131.4:
        st.update(x=seg(t, 129.4, 131.4, max(690, xf(129.0) - 70), 730), f=-1, waddle=t, mood="happy")
    elif t < 133.6:
        st.update(x=730, f=1, mood="happy")
    elif t < 139.2:
        st.update(x=bx_now(t) - 90, f=1, push=1.0, waddle=t * 0.5, mood="strain" if t < 135.4 else "happy")
    elif t < 140.2:
        st.update(x=seg(t, 139.2, 140.2, 885, 1060), f=1, waddle=t, mood="happy")
    else:
        st.update(x=1060, f=1, mood="happy")
        if 140.2 < t < 141.2:
            st["push"] = 1.0
        if 145.6 < t < 148.0:
            st["flap"] = 0.8
        if t > 160.6:
            st["lift"] = dance(t, 0.8, 16)
        elif 150.0 < t < 151.0:
            st["lift"] = hop(t, 150.4, 0.6, 22)
    return st


def grandma_state(t):
    if t < 141.8:
        return None
    st = dict(x=HX, gy=GY, f=-1, mood="happy", flap=0.0, hat=t >= 149.8, lift=0.0)
    if 143.8 < t < 145.4 or 150.0 < t < 152.2:
        st["flap"] = 0.8
    if t > 160.6:
        st["flap"], st["lift"] = 0.6, dance(t, 1.2, 10)
    return st


def HOVER(t):
    return 640 + 40 * math.sin(t * 1.2), 290 + 12 * math.sin(t * 2.6)


BOWP = (820, GY - BOXH - 24)


def flutter_state(t):
    """(x, y, wing_speed)"""
    if t < 25.6:
        return None
    if t < 28.0:
        g = (t - 25.6) / 2.4
        a, b = (1340, 150), HOVER(28.0)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16
    if t < 76.0:
        return HOVER(t) + (14,)
    if t < 77.2:
        return toward(t, 76.0, 77.2, HOVER(76.0), (BOWP[0], BOWP[1] - 34)) + (16,)
    if t < 80.6:
        g = (t - 77.2) / 3.4
        return BOWP[0] + 6 * math.sin(t * 20), BOWP[1] - 34 - 26 * ease(g), 28
    if t < 82.6:
        g = (t - 80.6) / 2.0
        x0, y0 = BOWP[0], BOWP[1] - 60
        x1, y1 = LH + 50, GY - 170 - 26
        return (lerp(x0, x1, ease(g)) + 50 * math.sin(g * 4 * math.pi),
                lerp(y0, y1, ease(g)) - 80 * math.sin(math.pi * g) + 40 * math.cos(g * 4 * math.pi) - 40 * (1 - g), 22)
    if t < 83.6:
        return LH + 50, GY - 196, 4
    if t < 84.8:
        return toward(t, 83.6, 84.8, (LH + 50, GY - 196), HOVER(84.8)) + (14,)
    if t < 120.6:
        return HOVER(t) + (14,)
    ahead = lambda tt: (min(1180, xf(tt) + 180), 330 + 10 * math.sin(tt * 3))
    if t < 121.6:
        return toward(t, 120.6, 121.6, HOVER(120.6), ahead(121.6)) + (16,)
    if t < 129.4:
        return ahead(t) + (14,)
    perch = (820, GY - BOXH - 30)
    if t < 131.4:
        return toward(t, 129.4, 131.4, ahead(129.4), perch) + (14,)
    if t < 139.0:
        return bx_now(t), perch[1] + 2 * math.sin(t * 3), 5
    if t < 141.0:
        return toward(t, 139.0, 141.0, (975, perch[1]), HOVER(141.0)) + (14,)
    if t < 160.6:
        return HOVER(t) + (14,)
    return 640 + 160 * math.sin((t - 160.6) * 1.4), 300 + 40 * math.sin((t - 160.6) * 2.8), 18


def ball_state(t):
    """(x, y, rotation)"""
    if t < 9.6:
        return BALL[0], BALL[1], 0.0
    if t < 10.6:
        x, y = arc_pos(t, 9.6, 10.6, BALL, (NH, GY - 250), 80)
        return x, y, t * 6
    if t < 12.4:
        x, y = arc_pos(t, 10.6, 12.4, (NH, GY - 290), TREETOP, 200)
        return x, y, t * 7
    w = 4 * math.sin((t - 12.4) * 14) * max(0.0, 1 - (t - 12.4)) if t < 13.4 else 0.0
    return TREETOP[0] + w, TREETOP[1], 0.4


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


def stars_sky(d, t, a):
    if a <= 0:
        return
    rng = random.Random(9)
    for i in range(38):
        x, y = rng.uniform(20, 1260), rng.uniform(20, 290)
        tw = 0.6 + 0.4 * math.sin(t * 3 + i)
        if rng.random() < a:
            circ(d, x, y, 2.5 * tw + 1, (255, 250, 210))


def snowfall(d, t, a):
    if a <= 0:
        return
    for i in range(50):
        r = random.Random(500 + i)
        x = (r.uniform(0, 1280) + 20 * math.sin(t * 0.8 + i)) % 1280
        y = (r.uniform(0, 720) + t * r.uniform(30, 60)) % 740 - 10
        if r.random() < a:
            circ(d, x, y, r.uniform(2.5, 4.5), (255, 255, 255))


def hat_flight(t):
    if t < 148.0 or t >= 149.8:
        return None
    if t < 148.6:
        return 975, lerp(GY - 110, GY - 240, ease((t - 148.0) / 0.6))
    return arc_pos(t, 148.6, 149.8, (975, GY - 240), (HX, GY - 110), 80)


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    nf = night(t)
    sky(d, t)
    if t < 141.0:
        sun(d, t)
    if nf < 0.6:
        for bx, y, kk, sp in [(380, 150, 0.7, 7), (900, 95, 0.6, 10), (1200, 190, 0.5, 6)]:
            cloud(d, (bx + t * sp) % 1600 - 160, y, kk, lerpc((250, 252, 255), (230, 180, 200), nf))
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    tops = {}

    nx, ngy, nmood, nlean, nrun = nuno_state(t)
    lx, lmood, llift, lwalk = lulu_state(t)
    ps = poppy_state(t)
    gs = grandma_state(t)
    fp = flutter_state(t)
    nhx, nhy = nx + nlean, ngy - 158
    bxx, rib, lid, lrot = box_state(t)
    lights = ease((t - 154.4) / 1.0)

    # le petit sapin et la maison de Mamie
    pine(d, TREEX, GY + 4, TREEH)
    house(d, t, ease((t - 141.4) / 0.4))

    if gs:
        tops["grandma"] = penguin(d, gs["x"], gs["gy"], t, 1.0, gs["f"], gs["mood"], talking("grandma", t),
                                  gs["lift"], gs["hat"], gs["flap"], 0.0, 0.0, True, False)
    if ps["hidden"]:
        penguin(d, ps["x"], ps["gy"], t, 0.8, ps["f"], ps["mood"], 0.0)
    gtop = gift(d, bxx, t, rib, lid, lrot)

    # le ballon de Lulu
    bx_, by_, brot = ball_state(t)
    ball(d, bx_, by_, brot)

    lgy = GY - max(0.0, llift)
    tops["lulu"] = lamb(d, lx, lgy, t, lmood, talking("lulu", t), False, min(0.0, llift), lwalk, 0.0)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if snowy_nuno(t):
        snow_on_goat(d, nx, ngy, nlean)
    if not ps["hidden"]:
        tops["poppy"] = penguin(d, ps["x"], ps["gy"], t, 0.8, ps["f"], ps["mood"], talking("poppy", t),
                                ps["lift"], True, ps["flap"], ps["push"], ps["waddle"])
    draw_deep(img, d, t)
    if t >= 82.6:                                            # le nœud jaune sur la tête de Lulu
        lt = tops["lulu"]
        g = ease((t - 82.6) / 0.2)
        bow(d, lt[0] - 4, lt[1] + 14 - (1 - g) * 30, 0.9)
        tops["lulu"] = (lt[0], lt[1] - 10)
    hf = hat_flight(t)
    if hf:
        penguin_hat(d, hf[0], hf[1], 1.0)

    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
        fx, fy = fp[0], fp[1]
        d.rounded_rectangle([P(fx - 10), P(fy - 13), P(fx + 10), P(fy - 7)], radius=P(3), fill=(70, 140, 230))
        d.line([P(fx + 6), P(fy - 9), P(fx + 12), P(fy + 6)], fill=(70, 140, 230), width=P(4))
        if 80.6 <= t < 83.6:                                 # Flutter emmêlée dans le ruban
            for k in range(3):
                a = t * 3 + k * 2.1
                d.arc([P(fx - 30), P(fy - 22 + k * 8), P(fx + 30), P(fy + 2 + k * 8)], math.degrees(a) % 360,
                      math.degrees(a) % 360 + 200, fill=RIB, width=P(6))
            if t < 82.6:
                bow(d, fx, fy + 20, 0.9)

    # ---------------- effets
    if 9.6 < t < 10.4:
        splash_stars(d, BALL[0], BALL[1], (t - 9.6) / 0.8, 6, 26)
    if 10.5 < t < 11.3:
        splash_stars(d, NH, GY - 260, (t - 10.5) / 0.8, 6, 30)
    if 12.4 < t < 13.6:
        splash_stars(d, TREETOP[0], TREETOP[1], (t - 12.4) / 1.2, 8, 40)
    if 25.6 < t < 26.8 and fp:
        splash_stars(d, fp[0], fp[1], (t - 25.6) / 1.2, 6, 26)
    if 36.6 < t < 37.8:
        splash_stars(d, 640, GY - 110, (t - 36.6) / 1.2, 8, 40)
    if 60.2 < t < 61.4:
        puff_cloud(d, 930, GY - 60, (t - 60.2) / 1.2, 14, 120)
        splash_stars(d, 930, GY - 150, (t - 60.2) / 1.2, 8, 60)
    if 65.6 < t < 66.6:
        flakes_out(d, 930, GY - 130, (t - 65.6) / 1.0, 10, 80)
    if 70.7 < t < 71.7:
        flakes_out(d, nhx, nhy - 10, (t - 70.7) / 1.0)
    if 80.6 < t < 81.6:
        splash_stars(d, BOWP[0], BOWP[1], (t - 80.6) / 1.0, 8, 40)
    if 82.6 < t < 83.6:
        splash_stars(d, LH + 50, GY - 190, (t - 82.6) / 1.0, 8, 40)
    if 94.0 < t < 96.4:
        for k in range(3):
            u = ((t - 94.0) * 1.5 + k / 3) % 1
            circ(d, lx + 40 - 50 * u + 30 * k, GY - 50 - 40 * math.sin(math.pi * u), 7, (255, 255, 255))
    if 102.6 < t < 103.8:
        puff_cloud(d, 790, GY - 40, (t - 102.6) / 1.2, 14, 110)
    if 109.0 < t < 110.4:
        for hx_, _, _ in HOLES[:3]:
            splash_stars(d, hx_, GY - 20, (t - 109.0) / 1.4, 5, 18)
    if 115.0 < t < 116.4:
        splash_stars(d, 640, 400, (t - 115.0) / 1.4, 10, 80)
    for tt in story.PATH_HOPS:
        if tt + 0.2 < t < tt + 0.8:
            puff_cloud(d, xf(tt + 0.25) + 40, GY - 10, (t - tt - 0.2) / 0.6, 8, 40)
    if 139.0 < t < 140.2:
        splash_stars(d, 975, GY - 120, (t - 139.0) / 1.2, 8, 60)
    if 141.6 < t < 142.8:
        splash_stars(d, HX, GY - 80, (t - 141.6) / 1.2, 8, 60)
    if 147.6 < t < 148.8:
        splash_stars(d, 975, GY - 150, (t - 147.6) / 1.2, 10, 60)
    if 149.8 < t < 151.2:
        splash_stars(d, HX, GY - 150, (t - 149.8) / 1.4, 8, 50)
        hearts(d, HX, GY - 210, (t - 149.8) / 1.4)

    # ---------------- la nuit
    if nf > 0:
        img = Image.blend(img, Image.new("RGB", img.size, (25, 35, 90)), 0.22 * nf)
        d = ImageDraw.Draw(img)
        stars_sky(d, t, clamp01((nf - 0.4) / 0.6))
    bulbs(d, tree_lights(t), t, lights)
    bulbs(d, roof_lights(), t, lights)
    if lights > 0:                                           # l'étoile du sapin : le ballon rouge brille
        circ(d, TREETOP[0], TREETOP[1], 30 + 6 * math.sin(t * 4), lerpc((60, 60, 120), (255, 150, 150), 0.5 * lights))
        ball(d, TREETOP[0], TREETOP[1], 0.4)
    fs = ease((t - 155.2) / 1.0)
    if fs > 0:                                               # la première étoile
        for r, c in [(46, (90, 90, 150)), (34, (160, 150, 150))]:
            circ(d, 760, 95, r * fs * (0.9 + 0.1 * math.sin(t * 3)), lerpc((35, 45, 100), c, 0.6))
        star(d, 760, 95, 30 * fs, 0.2 * math.sin(t * 2), (255, 225, 90))
    if 155.2 < t < 156.6:
        splash_stars(d, 760, 95, (t - 155.2) / 1.4, 8, 40)
    if 154.4 < t < 155.6:
        splash_stars(d, TREEX, GY - 150, (t - 154.4) / 1.2, 8, 70)
    snowfall(d, t, 0.35 + 0.35 * nf)

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "poppy", "grandma", "flutter"):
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
