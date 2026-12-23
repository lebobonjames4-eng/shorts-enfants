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



# ---------------------------------------------------------------- monde : la colline enneigée de Snowdrop, un après-midi d'hiver
SNOW, SNOWD, SNOWL = (240, 245, 252), (222, 230, 246), (252, 253, 255)
OUT = (150, 166, 208)
NH, LH, SDX = 480, 280, 1120                 # places de Nuno, Lulu et Snowdrop
TX, TR = 650, 46                             # la toute petite maison de Flutter
BX, BR = 900, 150                            # la maison de neige de Snowdrop
TWX = 890                                    # la tour de Nuno
PILEX = 95                                   # le gros tas de neige (à gauche)
HEAPX = 990                                  # les blocs tombés de Snowdrop
BALL = (395, GY - 25)
BW, BH = 70, 32                              # taille d'un bloc de neige


def night(t):
    return ease((t - 139.4) / 5.0)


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
    cx, cy = 165, lerp(-130, 125, ease((t - 4.2) / 1.6))
    if t > 139.0:
        cy = lerp(125, 460, ease((t - 139.0) / 5.0))
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 60 * math.cos(a)), P(cy + 60 * math.sin(a)),
                P(cx + 80 * math.cos(a)), P(cy + 80 * math.sin(a))], fill=(255, 210, 90), width=P(8))
    circ(d, cx, cy, 50, (255, 215, 90))
    circ(d, cx, cy, 43, (255, 232, 130))
    circ(d, cx - 15, cy - 7, 5, (90, 60, 40))
    circ(d, cx + 15, cy - 7, 5, (90, 60, 40))
    d.arc([P(cx - 16), P(cy - 2), P(cx + 16), P(cy + 20)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 27, cy + 9, 7, (255, 170, 120))
    circ(d, cx + 27, cy + 9, 7, (255, 170, 120))


def sky(d, t):
    nf = night(t)
    top = lerpc((120, 175, 235), (12, 20, 62), nf)
    bot = lerpc((215, 230, 250), (60, 60, 130), nf)
    if 139.0 < t < 146.0:                                    # un peu de rose au coucher du soleil
        bot = lerpc(bot, (240, 170, 190), 0.6 * math.sin(math.pi * clamp01((t - 139.0) / 7.0)))
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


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
            kk = 0.4
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
    for cx, cy, rx, ry, c in [(250, 606, 380, 46, (228, 234, 248)), (820, 600, 420, 52, (220, 228, 246)),
                              (1200, 606, 300, 44, (228, 234, 248))]:
        ell(d, cx, cy, rx, ry, c)
    for x, hh in [(40, 100), (330, 85), (370, 110), (720, 80), (1240, 95), (1180, 70)]:
        pine(d, x, 604, hh)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOW)
    for i in range(4):
        d.rectangle([0, P(618 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOW, SNOWD, (i + 1) / 5))
    rng = random.Random(23)
    for _ in range(40):                                      # petites ombres bleues dans la neige
        x, y = rng.uniform(0, 1280), rng.uniform(616, 716)
        ell(d, x, y, rng.uniform(12, 26), 4, (205, 215, 238))
    for _ in range(40):                                      # neige qui scintille
        x, y = rng.uniform(0, 1280), rng.uniform(612, 716)
        circ(d, x, y, 2.5, (255, 255, 255))
    return img


def snow_pile(d, x):
    """Le gros tas de neige moelleux (devant tout le monde)."""
    for dx, dy, r in [(-70, -18, 46), (60, -16, 50), (-10, -42, 62), (30, -30, 52), (-50, -6, 40)]:
        circ(d, x + dx, GY + 10 + dy, r + 3, OUT)
    for dx, dy, r in [(-70, -18, 46), (60, -16, 50), (-10, -42, 62), (30, -30, 52), (-50, -6, 40)]:
        circ(d, x + dx, GY + 10 + dy, r, SNOWL)
    ell(d, x - 20, GY - 70, 22, 8, (255, 255, 255))
    d.rectangle([P(x - 130), P(GY + 10), P(x + 130), P(GY + 70)], fill=SNOWD)


# ---------------------------------------------------------------- les blocs de neige
def block(d, cx, cy, w=BW, h=BH, rot=0.0, col=(226, 236, 252)):
    c, s = math.cos(rot), math.sin(rot)

    def poly(ww, hh):
        pts = []
        for px, py in ((-ww / 2, -hh / 2), (ww / 2, -hh / 2), (ww / 2, hh / 2), (-ww / 2, hh / 2)):
            pts.append((P(cx + px * c - py * s), P(cy + px * s + py * c)))
        return pts
    d.polygon(poly(w + 6, h + 6), fill=OUT)
    d.polygon(poly(w, h), fill=col)
    d.line([poly(w - 10, h - 10)[0], poly(w - 10, h - 10)[1]], fill=(255, 255, 255), width=P(3))


def drop_in(t, t0, dur=0.35):
    """0 → 1 : le bloc tombe doucement à sa place."""
    return ease((t - t0) / dur)


def fly(t, t0, start, v, w, size=(BW, BH), g=1400.0):
    """Un bloc qui s'envole puis retombe dans la neige : (x, y, rot)."""
    x0, y0 = start
    vx, vy = v
    yl = GY - size[1] / 2 - 2
    tl = (vy + math.sqrt(vy * vy + 2 * g * max(0.0, yl - y0))) / g
    dt = min(max(0.0, t - t0), tl)
    return x0 + vx * dt, min(yl, y0 - vy * dt + 0.5 * g * dt * dt), w * dt


HEAP = [(HEAPX - 30, GY - 16, 0.15), (HEAPX + 34, GY - 16, -0.1), (HEAPX + 4, GY - 44, 0.35),
        (HEAPX - 46, GY - 40, 1.25), (HEAPX + 46, GY - 46, -0.6)]
TOWER_V = [((-160, 120), 2.0), ((150, 260), -3.0), ((-60, 320), 4.0), ((230, 220), -2.5), ((300, 380), 5.0)]
WALL_POS = [(830 + 70 * (i % 3), GY - 16 - 32 * (i // 3)) for i in range(9)]
ROOF_POS = [(830, GY - 106), (900, GY - 106), (970, GY - 106)]
WALL_V = [((-60 - 40 * (i % 3), 150 + 40 * (i // 3)), 1.5 - 0.7 * i) for i in range(9)] + \
         [((-140, 260), 3.0), ((180, 240), -3.0)]


def tower_start(k):
    if k < 4:
        return TWX, GY - 16 - 32 * k
    return TWX, GY - 128 - 230 - 16                         # le bloc posé sur la tête de Nuno


def draw_blocks(d, t, nuno_head):
    """Tous les blocs de neige (tas, tour, murs, ruines) selon le moment."""
    # le tas de blocs tombés de Snowdrop (avant que Nuno s'en serve)
    for k, (x, y, r) in enumerate(HEAP):
        tk = story.TOWER[k] - 0.5 if k < 4 else 61.8
        if t < tk:
            block(d, x, y, rot=r)
    # la tour de Nuno
    if 57.0 < t < 64.4:
        wob = 0.0
        if 63.6 < t:
            wob = (t - 63.6) * 30 * math.sin(t * 22)
        for k in range(4):
            t0 = story.TOWER[k]
            if t >= t0:
                block(d, TWX + wob * k * 0.25, GY - 16 - 32 * k, rot=0.02 * wob * k * 0.25)
            elif t >= t0 - 0.5:                              # le bloc vole du tas jusqu'à la tour
                hx, hy, _ = HEAP[k]
                x, y = arc_pos(t, t0 - 0.5, t0, (hx, hy), (TWX, GY - 16 - 32 * k), 120)
                block(d, x, y, rot=lerp(HEAP[k][2], 0, (t - t0 + 0.5) / 0.5))
    # la tour s'écroule
    if 64.4 <= t < 98.6:
        for k in range(5):
            st = tower_start(k) if k < 4 else (nuno_head[0], nuno_head[1]) if t < 64.4 else tower_start(4)
            x, y, r = fly(t, 64.4, st, TOWER_V[k][0], TOWER_V[k][1])
            block(d, x, y, rot=r)
    # les murs et le toit de Lulu
    if 98.6 <= t < 110.4:
        for i, (x, y) in enumerate(WALL_POS):
            g = drop_in(t, story.WALL[i])
            if g > 0:
                block(d, x, y - (1 - g) * 70)


def draw_roof(d, t):
    if not (104.0 <= t < 110.4):
        return
    for i, (x, y) in enumerate(ROOF_POS):
        g = drop_in(t, story.ROOF[i])
        if g <= 0:
            continue
        if i == 1 and t >= 105.4:
            continue                                        # plop ! le bloc du milieu est tombé dedans
        rot, dx, dy = 0.0, 0.0, 0.0
        if t >= 105.4:
            u = ease((t - 105.4) / 0.4)
            rot, dx, dy = (0.45 if i == 0 else -0.45) * u, (12 if i == 0 else -12) * u, 10 * u
        block(d, x + dx, y - (1 - g) * 70 + dy, BW, 22, rot)


def wall_starts():
    return WALL_POS + [(ROOF_POS[0][0] + 12, ROOF_POS[0][1] + 10), (ROOF_POS[2][0] - 12, ROOF_POS[2][1] + 10)]


def draw_wall_rubble(d, t):
    if not (110.4 <= t < 125.8):
        return
    for i, st in enumerate(wall_starts()):
        x, y, r = fly(t, 110.4, st, WALL_V[i][0], WALL_V[i][1], (BW, BH if i < 9 else 22))
        block(d, x, y, BW, BH if i < 9 else 22, r)


def dome_pts(cx, R, h0, h1, n=6):
    """Contour d'une rangée de la maison ronde, entre les hauteurs h0 et h1."""
    a0, a1 = math.asin(min(1, h0 / R)), math.asin(min(1, h1 / R))
    right = [(cx + R * math.cos(lerp(a0, a1, k / n)), GY - R * math.sin(lerp(a0, a1, k / n))) for k in range(n + 1)]
    left = [(2 * cx - x, y) for x, y in reversed(right)]
    return right + left


def dome(d, cx, R, rows, t, col=(230, 239, 253), joints=(75, 60, 48, 38), door=0.0, cap=0.0, nrows=4):
    """La maison de neige ronde. rows = progression (0..1) de chaque rangée, cap = le petit bloc du sommet."""
    rh = R / (nrows + 1)
    ell(d, cx, GY + 2, R + 18, 12, SNOWD)
    for k in range(nrows + 1):
        g = rows[k] if k < nrows else cap
        if g <= 0:
            continue
        off = (1 - g) * 50
        h0, h1 = rh * k, (R if k == nrows else rh * (k + 1))
        pts = dome_pts(cx, R, h0, h1)
        pts_o = dome_pts(cx, R + 3, max(0, h0 - 1), R + 3 if k == nrows else h1 + 1)
        d.polygon([(P(x), P(y - off)) for x, y in pts_o], fill=OUT)
        d.polygon([(P(x), P(y - off)) for x, y in pts], fill=col)
        # petit reflet à gauche
        hl = dome_pts(cx - R * 0.08, R * 0.82, h0 + 2, min(h1 - 2, R * 0.8))
        if k < nrows:
            yb, yt = GY - h0 - off, GY - h1 - off
            d.line([P(cx - math.sqrt(max(0, R * R - h0 * h0))), P(yb), P(cx + math.sqrt(max(0, R * R - h0 * h0))),
                    P(yb)], fill=OUT, width=P(3))
            wb = math.sqrt(max(0, R * R - h1 * h1))
            sp = joints[min(k, len(joints) - 1)]
            x = cx - wb + (sp / 2 if k % 2 else sp * 0.8)
            while x < cx + wb - 10:
                d.line([P(x), P(yb), P(x), P(yt)], fill=OUT, width=P(3))
                x += sp
    if door > 0.15:                                         # la porte ronde
        dw, dh = 44 * door, 74 * door
        d.pieslice([P(cx - dw - 4), P(GY - dh - 4), P(cx + dw + 4), P(GY + dh)], 180, 360, fill=OUT)
        d.rectangle([P(cx - dw - 4), P(GY - 8), P(cx + dw + 4), P(GY)], fill=OUT)
        d.pieslice([P(cx - dw), P(GY - dh), P(cx + dw), P(GY + dh - 8)], 180, 360, fill=(70, 95, 150))
        d.rectangle([P(cx - dw), P(GY - 8), P(cx + dw), P(GY)], fill=(70, 95, 150))


def tiny_rows(t):
    return [drop_in(t, tt, 0.3) for tt in story.TINY]


def big_rows(t):
    return [drop_in(t, tt, 0.4) for tt in story.ROWS]


# ---------------------------------------------------------------- l'invité : Snowdrop la petite hermine
EW = (252, 252, 255)
YEL, SRED = (255, 205, 60), (230, 80, 80)


def ermine_head(d, hx, hy, f, t, mood="smile", talk=0.0, snowhat=False):
    for sx in (-1, 1):                                       # oreilles rondes
        circ(d, hx + sx * 15, hy - 21, 10, OUT)
        circ(d, hx + sx * 15, hy - 21, 8, EW)
        circ(d, hx + sx * 15, hy - 20, 4.5, (255, 180, 195))
    circ(d, hx, hy, 26, OUT)
    circ(d, hx, hy, 24, EW)
    ell(d, hx + f * 17, hy + 9, 15, 11, OUT)                  # petit museau
    ell(d, hx + f * 17, hy + 9, 13, 9, EW)
    circ(d, hx + f * 29, hy + 5, 5.5, (255, 135, 160))         # nez rose
    eyes(d, hx + f * 4, hy - 4, 9, 5, mood, t, 3.3)
    mouth(d, hx + f * 15, hy + 15, mood, talk, 6)
    circ(d, hx - f * 9, hy + 9, 5, (255, 175, 195))
    if snowhat:
        for dx, dy, r in [(-12, -24, 13), (8, -28, 14), (0, -38, 10)]:
            circ(d, hx + dx, hy + dy, r + 2, OUT)
            circ(d, hx + dx, hy + dy, r, SNOWL)
    return hx, hy - 36


def ermine(d, x, gy, t, f=-1, mood="smile", talk=0.0, lift=0.0, run=0.0, crouch=0.0, snowhat=False):
    """Snowdrop, une petite hermine toute blanche (bout de la queue noir, nez rose, écharpe jaune à rayures
    rouges), tournée vers la gauche (f = -1) ou la droite (f = 1). Renvoie le haut de la tête."""
    by = gy - 36 - lift
    # ombre sur la neige
    ell(d, x, gy + 2, 52, 7, SNOWD)
    # queue avec le bout noir
    sw = math.sin(t * 4) * 6
    tail = [(P(x - f * 40), P(by - 2)), (P(x - f * 62), P(by - 14 + sw * 0.3)), (P(x - f * 74), P(by - 36 + sw))]
    d.line(tail, fill=OUT, width=P(14), joint="curve")
    d.line(tail, fill=EW, width=P(10), joint="curve")
    circ(d, x - f * 75, by - 40 + sw, 9, (45, 40, 50))
    # pattes
    for i, lx in enumerate((-30, -16, 18, 32)):
        ph = max(0, math.sin(run * 15 + i * 1.7) * 7) if run else 0
        d.rectangle([P(x + f * lx - 7), P(by + 8), P(x + f * lx + 7), P(gy - lift - ph)], fill=OUT)
        d.rectangle([P(x + f * lx - 5), P(by + 8), P(x + f * lx + 5), P(gy - 2 - lift - ph)], fill=EW)
        ell(d, x + f * lx, gy - 3 - lift - ph, 8, 4, (235, 215, 225))
    # corps long
    ell(d, x, by, 50, 23, OUT)
    ell(d, x, by, 47, 20, EW)
    ell(d, x + f * 6, by + 9, 28, 8, (255, 248, 236))
    # cou
    hx, hy = x + f * 46, by - 30 + crouch
    ell(d, x + f * 32, by - 12 + crouch * 0.5, 17, 20, OUT)
    ell(d, x + f * 32, by - 12 + crouch * 0.5, 15, 18, EW)
    # écharpe jaune à rayures rouges
    sy = by - 16 + crouch * 0.6
    ell(d, x + f * 36, sy, 19, 8, YEL)
    for k in (-1, 1):
        d.rectangle([P(x + f * 36 + k * 8 - 2), P(sy - 7), P(x + f * 36 + k * 8 + 2), P(sy + 7)], fill=SRED)
    ex = x + f * 24
    d.rectangle([P(ex - 6), P(sy), P(ex + 6), P(sy + 26)], fill=YEL)
    d.rectangle([P(ex - 6), P(sy + 12), P(ex + 6), P(sy + 16)], fill=SRED)
    return ermine_head(d, hx, hy, f, t, mood, talk, snowhat)


# ---------------------------------------------------------------- états des personnages
def nuno_state(t):
    """x, gy, mood, lean, run"""
    x, gy, mood, lean, run = NH, GY, "happy", 0.0, 0.0
    if t < 19.8:
        gy = GY - hop(t, 0.9, 0.6, 30) - hop(t, 2.6, 0.6, 30)
        if 9.0 < t < 14.0:
            mood = "smile"
        elif 14.0 <= t < 15.4:
            mood = "oops"
    elif t < 20.8:
        x, gy = arc_pos(t, 19.8, 20.8, (NH, GY), (560, GY), 70)
    elif t < 21.2:
        x, lean, mood = 560, 24 * ease((t - 20.8) / 0.3), "strain"
    elif t < 27.6:
        x = 560
        mood = "oops" if t < 23.0 else ("closed" if t < 25.4 else "smile")
    elif t < 28.8:
        x, lean, mood = 560, 14 * math.sin(t * 30), "closed"
    elif t < 30.0:
        x, run = seg(t, 28.8, 30.0, 560, NH), t
    elif t < 56.8:
        mood = "happy"
        if 42.2 < t < 44.4:
            mood = "oops"
        elif 44.4 <= t < 51.2:
            mood = "smile"
        elif 51.2 <= t < 55.4:
            mood = "sad"
    elif t < 58.4:
        x, run = seg(t, 56.8, 58.4, NH, 790), t
    elif t < 62.8:
        x = 790
        for tt in story.TOWER:
            gy -= hop(t, tt - 0.25, 0.4, 16)
        mood = "happy" if t < 61.8 else "strain"
    elif t < 63.6:
        x, gy = arc_pos(t, 62.8, 63.6, (790, GY), (TWX, GY - 128), 90)
    elif t < 64.4:
        x, gy, mood = TWX + (t - 63.6) * 30 * math.sin(t * 22) * 0.9, GY - 128, "oops"
        lean = 12 * math.sin(t * 25)
    elif t < 66.2:
        x, gy = arc_pos(t, 64.4, 66.2, (TWX, GY - 128), (PILEX, GY + 22), 240)
        mood = "oops"
    elif t < 70.0:
        x, gy, mood = PILEX, GY + 22, ("dizzy" if t < 68.0 else "oops")
    elif t < 70.8:
        x, gy = arc_pos(t, 70.0, 70.8, (PILEX, GY + 22), (180, GY), 90)
    elif t < 72.4:
        x = 180
        mood = "happy"
        if t > 71.6:
            lean, mood = 14 * math.sin(t * 30), "closed"
    elif t < 74.4:
        x, run = seg(t, 72.4, 74.4, 180, NH), t
    elif t < 96.6:
        mood = "smile"
        if 92.6 < t < 96.0 or 83.6 < t < 85.6:
            mood = "happy"
    elif t < 98.0:
        x, run = seg(t, 96.6, 98.0, NH, 400), t
    elif t < 125.6:
        x = 400
        mood = "smile"
        if 105.4 < t < 108.4 or 110.4 < t < 111.6:
            mood = "oops"
        elif 108.6 <= t < 110.4 or t > 118.8:
            mood = "happy"
        elif 111.6 <= t < 114.2:
            mood = "sad"
    elif t < 127.6:
        x, run = seg(t, 125.6, 127.6, 400, 1130), t
    elif t < 133.8:
        x = 1130
        lean = -10 * (hop(t, story.ROWS[0] - 0.2, 0.4, 1) + hop(t, story.ROWS[1] - 0.2, 0.4, 1))
        gy = GY - hop(t, story.ROWS[0] - 0.2, 0.4, 18) - hop(t, story.ROWS[1] - 0.2, 0.4, 18)
    elif t < 134.4:
        x, run = seg(t, 133.8, 134.4, 1130, 975), t
    elif t < 135.8:
        x, lean, mood = 975, -10 + 6 * math.sin(t * 24), "strain"
    elif t < 136.6:
        x, run = seg(t, 135.8, 136.6, 975, 1130), t
    else:
        x = 1130
        if 139.8 < t < 141.0:
            gy = GY - hop(t, 140.3, 0.6, 30)
        if t > 153.8:
            gy = GY - dance(t, 0.0, 18)
    return x, gy, mood, lean, run


def snowy_nuno(t):
    """Nuno couvert de neige ?"""
    return 21.2 <= t < 28.8 or 66.2 <= t < 72.2


def lulu_state(t):
    """x, mood, lift, walk"""
    x, mood, lift, walk = LH, "happy", 0.0, 0.0
    if t < 96.6:
        if t < 9.0:
            lift = 4 * abs(math.sin(t * 4.2 + 1.5))
        elif t < 9.4:
            x = seg(t, 9.0, 9.2, LH, LH + 14) if t < 9.2 else seg(t, 9.2, 9.4, LH + 14, LH)
        if 14.0 < t < 15.4 or 21.2 < t < 23.4:
            mood = "oops"
        elif 25.4 < t < 27.6:
            mood = "happy"
        elif 42.2 < t < 44.4 or 64.4 < t < 70.0:
            mood = "oops"
        elif 44.4 <= t < 51.2 or 9.4 <= t < 14.0 or 15.4 <= t < 21.2:
            mood = "smile"
        elif 51.2 <= t < 55.4:
            mood = "sad"
    elif t < 98.6:
        x, walk = seg(t, 96.6, 98.6, LH, 560), t
    else:
        x = 560
        mood = "smile"
        for tt in story.WALL + story.ROOF:
            lift += hop(t, tt - 0.12, 0.24, 8)
        if 105.4 < t < 108.4 or 110.4 < t < 112.4:
            mood = "oops"
        elif 108.6 <= t < 110.4 or t >= 118.8:
            mood = "happy"
        elif 112.4 <= t < 114.2:
            mood = "sad"
        lift += hop(t, story.ROWS[2] - 0.2, 0.4, 18)
        if 139.8 < t < 141.0:
            lift += hop(t, 140.4, 0.6, 26)
        if t > 153.8:
            lift = dance(t, 0.4, 16)
    return x, mood, lift, walk


def snowdrop_state(t):
    """x, gy, f, mood, lift, run, crouch, snowhat, layer ('in' = derrière les murs) ; None si absente."""
    if t < 38.0 or t >= 142.8:
        return None
    x, f, mood, lift, run, crouch, hat, layer = SDX, -1, "smile", 0.0, 0.0, 0.0, False, "out"
    if t < 41.6:
        x = lin(t, 38.0, 41.6, 1380, SDX)
        lift = abs(math.sin(t * 6.0)) * 18
        run, mood = t, "happy"
    elif t < 58.0:
        if t < 44.4:
            mood = "oops"
        elif t < 47.0:
            mood = "sad"
        elif 51.2 <= t < 55.4:
            mood = "sad"
        elif 55.4 <= t:
            mood = "happy"
    elif t < 85.6:
        mood = "smile"
        if 64.4 < t < 67.6:
            mood = "oops"
        elif 70.2 < t < 72.4 or 83.6 < t:
            mood = "happy"
    elif t < 87.0:
        x, run = seg(t, 85.6, 87.0, SDX, 745), t
    elif t < 94.6:
        x = 745
        crouch = 34 * ease((t - 87.0) / 0.6) * (1 - ease((t - 92.4) / 0.4))
        mood = "strain" if t < 92.4 else "happy"
    elif t < 96.6:
        x, run, mood = seg(t, 94.6, 96.6, 745, SDX), t, "happy"
    elif t < 103.4:
        mood = "smile"
    elif t < 104.2:
        x, gy = arc_pos(t, 103.4, 104.2, (SDX, GY), (930, GY), 120)
        lift, mood = GY - gy, "happy"
    elif t < 110.4:
        x, layer, mood = 930, "in", "smile"
        crouch = 40
        lift = -16
        if t >= 105.4:
            hat = True
        if 108.6 <= t:
            lift, crouch, mood = 34 * ease((t - 108.6) / 0.3), 0.0, "happy"
    elif t < 125.6:
        x, hat = 930, True
        mood = "oops" if t < 112.4 else ("sad" if t < 114.2 else ("smile" if t < 118.8 else "happy"))
        if 111.6 < t < 112.0:
            hat = False
        if t >= 111.8:
            hat = False
    elif t < 127.4:
        x, run, mood = seg(t, 125.6, 127.4, 930, 720), t, "happy"
    elif t < 141.4:
        x, f, mood = 720, 1, "happy"
        lift = hop(t, story.ROWS[3] - 0.2, 0.4, 20)
        if 139.8 < t < 141.0:
            lift = hop(t, 140.2, 0.6, 34)
    else:
        x, f, run, mood = seg(t, 141.4, 142.8, 720, BX), 1, t, "happy"
    return x, GY, f, mood, lift, run, crouch, hat, layer


def HOVER(t):
    return 700 + 40 * math.sin(t * 1.2), 285 + 12 * math.sin(t * 2.6)


TINYP = lambda t: (TX + 50 * math.sin(t * 2.2), GY - 120 + 10 * math.sin(t * 5))
CAPP = (BX, GY - BR - 26)


def flutter_state(t):
    """(x, y, wing_speed)"""
    if t < 30.4:
        return None
    if t < 32.6:
        g = (t - 30.4) / 2.2
        a, b = (1340, 150), HOVER(32.6)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16
    if t < 74.8:
        return HOVER(t) + (14,)
    if t < 76.0:
        return toward(t, 74.8, 76.0, HOVER(74.8), TINYP(76.0)) + (16,)
    if t < 83.4:
        return TINYP(t) + (18,)
    if t < 84.6:
        return toward(t, 83.4, 84.6, TINYP(83.4), (TX, GY - 150)) + (12,)
    if t < 85.8:
        return toward(t, 84.6, 85.8, (TX, GY - 150), HOVER(85.8)) + (14,)
    if t < 114.4:
        return HOVER(t) + (14,)
    if t < 116.4:
        return toward(t, 114.4, 116.4, HOVER(114.4), (TX, 170)) + (16,)
    if t < 120.0:
        return TX + 10 * math.sin(t * 2), 170 + 8 * math.sin(t * 3), 14
    if t < 120.8:
        return toward(t, 120.0, 120.8, (TX, 170), (TX, GY - 110)) + (18,)
    if t < 122.2:
        return TX + 6 * math.sin(t * 3), GY - 110, 12
    if t < 123.6:
        return toward(t, 122.2, 123.6, (TX, GY - 110), HOVER(123.6)) + (14,)
    if t < 136.4:
        return HOVER(t) + (14,)
    if t < story.CAP:
        return toward(t, 136.4, story.CAP, HOVER(136.4), (CAPP[0], CAPP[1] - 30)) + (20,)
    if t < 148.0:
        return CAPP[0], CAPP[1] - 26 + 3 * math.sin(t * 2), 3
    g = ease((t - 148.0) / 2.0)
    return lerp(CAPP[0], BX + 110 * math.sin((t - 148) * 0.9), g), lerp(CAPP[1] - 26, 390 + 20 * math.sin(t * 2), g), 10


def ball_state(t):
    """(x, y, rayon de la boule de neige autour du ballon, rotation)"""
    if t < 9.4:
        return BALL[0], BALL[1], 0.0, 0.0
    if t < 19.0:
        g = ease((t - 9.4) / 9.6)
        r = lerp(25, 62, g)
        x = lerp(BALL[0], 650, g)
        return x, GY - r, r, (x - BALL[0]) / 25
    if t < 21.2:
        return 650, GY - 62, 62, 9.8
    if t < 22.6:
        x, y = arc_pos(t, 21.2, 22.6, (650, GY - 62), BALL, 190)
        return x, y, 0.0, t * 6
    return BALL[0], BALL[1] - hop(t, 22.8, 0.4, 24), 0.0, 0.0


def snowball(d, x, y, r, rot):
    circ(d, x, y, r + 3, OUT)
    circ(d, x, y, r, SNOWL)
    for k in range(5):                                       # bosses de neige
        a = rot + k * 1.3
        circ(d, x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), r * 0.18, (232, 238, 250))
    a = rot                                                 # un bout de ballon rouge qui dépasse
    px, py = x + r * 0.4 * math.cos(a), y + r * 0.4 * math.sin(a)
    circ(d, px, py, 10, (240, 70, 70))
    circ(d, px - 3, py - 3, 3, (255, 170, 170))


def snow_on_goat(d, nx, ngy, lean):
    hx, hy = nx + lean, ngy - 158
    for dx, dy, r in [(-22, -40, 17), (14, -46, 19), (-2, -58, 13), (34, -26, 11), (-36, -22, 11)]:
        circ(d, hx + dx, hy + dy, r + 2, OUT)
        circ(d, hx + dx, hy + dy, r, SNOWL)
    for dx, dy, r in [(-24, -110, 20), (16, -112, 22), (-46, -96, 14), (44, -98, 14)]:
        circ(d, nx + dx, ngy + dy, r + 2, OUT)
        circ(d, nx + dx, ngy + dy, r, SNOWL)
    for dx in (-10, 8):                                      # petite barbe de neige
        circ(d, hx + dx, hy + 46, 9, SNOWL)


def flakes_out(d, cx, cy, g, n=12, rr=110):
    """Neige qui s'envole quand on se secoue."""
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


def aurora(d, t, a):
    """Les lumières d'hiver qui dansent dans le ciel (aurore boréale)."""
    if a <= 0:
        return
    cols = [(110, 250, 160), (90, 220, 235), (225, 140, 225)]
    for j, col in enumerate(cols):
        for x in range(0, 1290, 8):
            yc = 115 + j * 48 + 30 * math.sin(x / 160 + t * 0.7 + j * 1.3)
            hb = 46 + 18 * math.sin(x / 90 + t * 1.2 + j * 2)
            k = a * (0.55 + 0.35 * math.sin(x / 70 + t * 1.8 + j))
            sk = lerpc((14, 22, 64), (40, 45, 110), clamp01(yc / 300))
            d.line([P(x), P(yc - hb / 2), P(x), P(yc + hb / 2)], fill=lerpc(sk, col, k), width=P(9))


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


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    nf = night(t)
    sky(d, t)
    if t < 144.5:
        sun(d, t)
    if nf < 0.6:
        for bx, y, kk, sp in [(380, 150, 0.7, 7), (900, 95, 0.6, 10), (1200, 190, 0.5, 6)]:
            cloud(d, (bx + t * sp) % 1600 - 160, y, kk, lerpc((250, 252, 255), (200, 170, 200), nf))
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    tops = {}

    nx, ngy, nmood, nlean, nrun = nuno_state(t)
    lx, lmood, llift, lwalk = lulu_state(t)
    sd = snowdrop_state(t)
    fp = flutter_state(t)
    nhx, nhy = nx + nlean, ngy - 158

    # la grande maison ronde de Snowdrop (la bonne idée)
    if t >= story.ROWS[0] - 0.4:
        door = ease((t - 134.4) / 1.4)
        dome(d, BX, BR, big_rows(t), t, door=door, cap=drop_in(t, story.CAP, 0.3))
    # la toute petite maison de Flutter
    if t >= story.TINY[0] - 0.4:
        dome(d, TX, TR, tiny_rows(t), t, joints=(22, 18, 15, 12), door=0.0, cap=drop_in(t, story.TINY[-1] + 0.5, 0.3))
        dw = 13
        if t >= story.TINY[-1] + 0.6:
            d.pieslice([P(TX - dw), P(GY - 24), P(TX + dw), P(GY + 22)], 180, 360, fill=(70, 95, 150))

    # Snowdrop à l'intérieur des murs de Lulu (dessinée avant les murs)
    if sd and sd[8] == "in":
        x, gy, f, mood, lift, run, crouch, hat, _ = sd
        tops["snowdrop"] = ermine(d, x, gy, t, f, mood, talking("snowdrop", t), lift, run, crouch, hat)
    draw_blocks(d, t, (nhx, nhy - 88))
    draw_roof(d, t)
    draw_wall_rubble(d, t)
    # les ruines s'en vont en petit nuage de neige
    if 98.6 <= t < 99.4:
        for k in range(5):
            x, y, _ = fly(98.5, 64.4, tower_start(k), TOWER_V[k][0], TOWER_V[k][1])
            puff_cloud(d, x, y, (t - 98.6) / 0.8, 8, 40)

    # le ballon de Lulu (ou la grosse boule de neige)
    bx_, by_, br_, brot = ball_state(t)
    if br_ > 0:
        snowball(d, bx_, by_, br_, brot)
    else:
        ball(d, bx_, by_, brot)

    if sd and sd[8] == "out":
        x, gy, f, mood, lift, run, crouch, hat, _ = sd
        tops["snowdrop"] = ermine(d, x, gy, t, f, mood, talking("snowdrop", t), lift, run, crouch, hat)
    tops["lulu"] = lamb(d, lx, GY, t, lmood, talking("lulu", t), False, llift, lwalk, 0.0)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    snow_pile(d, PILEX)
    if snowy_nuno(t):
        snow_on_goat(d, nx, ngy, nlean)
    if 61.8 <= t < 64.4:                                     # le dernier bloc, sur la tête de Nuno
        block(d, nhx, nhy - 88, rot=0.1 * math.sin(t * 6))
    lt = tops["lulu"]
    lhx, lhy = lt[0], lt[1] + 46
    if 104.0 <= t < 110.4:                                  # le toit passe devant Snowdrop
        pass

    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
        fx, fy = fp[0], fp[1]
        d.rounded_rectangle([P(fx - 10), P(fy - 13), P(fx + 10), P(fy - 7)], radius=P(3), fill=(70, 140, 230))
        d.line([P(fx + 6), P(fy - 9), P(fx + 12), P(fy + 6)], fill=(70, 140, 230), width=P(4))
        if 136.4 <= t < story.CAP:                         # le tout petit bloc du sommet
            block(d, fx, fy + 34, 30, 14)

    # ---------------- effets
    if 9.3 < t < 10.3:
        splash_stars(d, BALL[0], BALL[1], (t - 9.3) / 1.0, 6, 26)
    if 21.2 < t < 22.4:
        puff_cloud(d, 640, GY - 70, (t - 21.2) / 1.2, 14, 120)
        splash_stars(d, 600, GY - 150, (t - 21.2) / 1.2, 8, 60)
    if 27.6 < t < 28.8:
        flakes_out(d, nhx, nhy - 10, (t - 27.6) / 1.2)
    if 71.6 < t < 72.6:
        flakes_out(d, nhx, nhy - 10, (t - 71.6) / 1.0)
    if 30.4 < t < 31.6 and fp:
        splash_stars(d, fp[0], fp[1], (t - 30.4) / 1.2, 6, 26)
    for k, tt in enumerate(story.TOWER):
        if tt < t < tt + 0.6:
            splash_stars(d, TWX, GY - 16 - 32 * k, (t - tt) / 0.6, 6, 30)
    if 64.4 < t < 65.4:
        puff_cloud(d, TWX, GY - 120, (t - 64.4) / 1.0, 12, 90)
    if 66.2 < t < 67.4:
        puff_cloud(d, PILEX, GY - 70, (t - 66.2) / 1.2, 12, 100)
        splash_stars(d, PILEX + 20, GY - 150, (t - 66.2) / 1.2, 8, 50)
    if 70.0 < t < 71.0:
        splash_stars(d, PILEX + 40, GY - 160, (t - 70.0) / 1.0, 8, 40)
    for k, tt in enumerate(story.TINY):
        if tt < t < tt + 0.5:
            splash_stars(d, TX, GY - 10 - 11 * k, (t - tt) / 0.5, 5, 14)
    if 83.6 < t < 84.8:
        splash_stars(d, TX, GY - 40, (t - 83.6) / 1.2, 8, 40)
    for i, tt in enumerate(story.WALL):
        if tt + 0.3 < t < tt + 0.8:
            splash_stars(d, WALL_POS[i][0], WALL_POS[i][1], (t - tt - 0.3) / 0.5, 5, 22)
    if 105.4 < t < 106.6:
        puff_cloud(d, 900, GY - 110, (t - 105.4) / 1.2, 10, 60)
    if 108.6 < t < 109.6 and "snowdrop" in tops:
        splash_stars(d, tops["snowdrop"][0], tops["snowdrop"][1] + 20, (t - 108.6) / 1.0, 8, 40)
    if 110.4 < t < 111.6:
        puff_cloud(d, 900, GY - 60, (t - 110.4) / 1.2, 14, 120)
    if 111.6 < t < 112.6 and "snowdrop" in tops:
        flakes_out(d, tops["snowdrop"][0], tops["snowdrop"][1] + 20, (t - 111.6) / 1.0, 8, 60)
    if 118.8 < t < 120.2:
        splash_stars(d, TX, GY - 40, (t - 118.8) / 1.4, 8, 50)
    if 124.0 < t < 125.4:
        splash_stars(d, 760, 400, (t - 124.0) / 1.4, 10, 80)
    if 125.6 < t < 126.4:                                    # les ruines des murs s'en vont
        for i, st in enumerate(wall_starts()):
            x, y, _ = fly(125.7, 110.4, st, WALL_V[i][0], WALL_V[i][1], (BW, BH if i < 9 else 22))
            puff_cloud(d, x, y, (t - 125.6) / 0.8, 8, 40)
    for k, tt in enumerate(story.ROWS):
        if tt + 0.3 < t < tt + 1.0:
            hh = BR / 5 * (k + 0.5)
            wb = math.sqrt(BR * BR - hh * hh)
            splash_stars(d, BX - wb, GY - hh, (t - tt - 0.3) / 0.7, 5, 20)
            splash_stars(d, BX + wb, GY - hh, (t - tt - 0.3) / 0.7, 5, 20)
    if 134.4 < t < 135.8:
        for k in range(3):
            u = ((t - 134.4) * 2 + k / 3) % 1
            circ(d, BX + 20 - 60 * u, GY - 50 - 70 * math.sin(math.pi * u), 9, (255, 255, 255))
    if 135.9 < t < 137.0:
        splash_stars(d, BX, GY - 50, (t - 135.9) / 1.1, 8, 50)
    if story.CAP < t < story.CAP + 1.2:
        splash_stars(d, BX, GY - BR, (t - story.CAP) / 1.2, 10, 50)
    if 139.8 < t < 141.2:
        hearts(d, BX, GY - 230, (t - 139.8) / 1.4)

    # ---------------- la nuit
    if nf > 0:
        img = Image.blend(img, Image.new("RGB", img.size, (25, 35, 90)), 0.3 * nf)
        d = ImageDraw.Draw(img)
        stars_sky(d, t, clamp01((nf - 0.4) / 0.6))
        aurora(d, t, ease((t - 148.0) / 3.0))
    if t >= 143.4:                                           # la petite lanterne allumée dans la maison
        gl = ease((t - 143.4) / 0.8)
        for k, (rx, ry) in enumerate([(150, 30), (115, 22), (80, 15)]):
            ell(d, BX, GY + 12, rx, ry, lerpc((165, 175, 215), (255, 215, 150), gl * (0.35 + 0.2 * k)))
        dw, dh = 44, 74
        d.pieslice([P(BX - dw), P(GY - dh), P(BX + dw), P(GY + dh - 8)], 180, 360,
                   fill=lerpc((70, 95, 150), (255, 195, 90), gl))
        d.rectangle([P(BX - dw), P(GY - 8), P(BX + dw), P(GY)], fill=lerpc((70, 95, 150), (255, 195, 90), gl))
        ell(d, BX, GY - 24, 26 * gl, 30 * gl, lerpc((255, 195, 90), (255, 235, 160), gl))
        if 143.4 < t < 144.6:
            splash_stars(d, BX, GY - 40, (t - 143.4) / 1.2, 8, 40)
        if t >= 145.2:                                      # Snowdrop sort la tête par la porte
            u = ease((t - 145.2) / 0.5)
            sy = GY - 14 - 20 * u - hop(t, 155.6, 0.6, 12)
            tops["snowdrop"] = ermine_head(d, BX + 4, sy + (1 - u) * 30, 1, t, "happy", talking("snowdrop", t))
            d.rectangle([P(BX - 30), P(GY - 2), P(BX + 30), P(GY + 6)], fill=(165, 175, 215))
    if t >= 145.0:
        snowfall(d, t, ease((t - 145.0) / 2.0))

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "snowdrop", "flutter"):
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
