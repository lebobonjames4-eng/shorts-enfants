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




# ---------------------------------------------------------------- monde : le grand arbre et la feuille dorée, un après-midi d'automne venteux
TREEX = 1010                                   # le grand vieil arbre (il ne lui reste qu'une feuille)
DOORX = 1185                                   # la butte et la porte ronde de Posy et de sa mamie
LEAFT = (978, 150)                             # bout de la petite branche où pend la feuille dorée
LULUX = 330
NUNO_X = 760
POSYX = 1110
LANDX = 846                                    # là où la feuille se pose (sur la queue de Posy)
GOLD, GOLDD = (255, 205, 45), (225, 150, 20)
LEAFC = [(230, 80, 50), (245, 140, 40), (250, 190, 50), (200, 100, 50), (215, 60, 70)]
G1, G2, G3 = (130, 180, 85), (145, 192, 92), (160, 200, 100)
NOTEC = [(255, 110, 150), (90, 170, 255), (255, 200, 50), (130, 210, 110), (190, 120, 235)]


def wind(t):
    """1 = le vent souffle, 0 = tout est calme (on attend la feuille)."""
    w = 1 - ease((t - 121.0) / 2.0)
    return max(w, ease((t - 150.0) / 2.0) * 0.8)


def dusk(t):
    """0 = après-midi, 1 = coucher du soleil doré."""
    return ease((t - 136.0) / 16.0)


def mleaf(d, x, y, r, rot, col, stem=True):
    """Feuille d'érable : 5 pointes et une petite tige."""
    tips = [-150, -90, -30, 20, 160]
    pts = []
    for i, a in enumerate(tips):
        pts.append((a, r * (1.0 if a == -90 else 0.85)))
        nxt = tips[i + 1] if i + 1 < len(tips) else 210
        if i == 3:
            pts.append((50, r * 0.55))
            pts.append((90, r * 0.32))
            pts.append((130, r * 0.55))
        elif i < 4:
            pts.append(((a + nxt) / 2, r * 0.58))
        else:
            pts.append((185, r * 0.58))
    poly = []
    for a, rr in pts:
        aa = math.radians(a) + rot
        poly.append((P(x + rr * math.cos(aa)), P(y + rr * math.sin(aa))))
    d.polygon(poly, fill=col)
    if stem:
        aa = math.radians(90) + rot
        d.line([P(x + r * 0.25 * math.cos(aa)), P(y + r * 0.25 * math.sin(aa)),
                P(x + r * 0.75 * math.cos(aa)), P(y + r * 0.75 * math.sin(aa))],
               fill=lerpc(col, (90, 50, 30), 0.5), width=max(1, P(r * 0.12)))


def golden(d, x, y, r, rot, t):
    mleaf(d, x, y, r + 3, rot, GOLDD)
    mleaf(d, x, y, r, rot, GOLD, False)
    for a in (-90, -30, -150):                                 # nervures
        aa = math.radians(a) + rot
        d.line([P(x), P(y), P(x + r * 0.7 * math.cos(aa)), P(y + r * 0.7 * math.sin(aa))], fill=GOLDD,
               width=max(1, P(3)))
    tw = math.sin(t * 3.1)
    if tw > 0.3:
        star(d, x + r * 0.7, y - r * 0.7, 9 * tw, t, (255, 255, 255))


def sky(d, t):
    g = dusk(t)
    if g < 0.5:
        top = lerpc((110, 178, 240), (175, 160, 230), g * 2)
        bot = lerpc((215, 235, 250), (240, 215, 235), g * 2)
    else:
        top = lerpc((175, 160, 230), (240, 150, 150), g * 2 - 1)
        bot = lerpc((240, 215, 235), (255, 215, 150), g * 2 - 1)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


def sun(d, t):
    g = dusk(t)
    cx, cy = 150, lerp(115, 230, g)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 62 * math.cos(a)), P(cy + 62 * math.sin(a)),
                P(cx + 84 * math.cos(a)), P(cy + 84 * math.sin(a))], fill=lerpc((255, 205, 60), (255, 160, 70), g),
               width=P(8))
    circ(d, cx, cy, 52, lerpc((255, 215, 70), (255, 170, 80), g))
    circ(d, cx, cy, 45, lerpc((255, 228, 100), (255, 190, 100), g))
    for sx in (-1, 1):
        circ(d, cx + sx * 15, cy - 7, 5, (90, 60, 40))
    d.arc([P(cx - 16), P(cy - 2), P(cx + 16), P(cy + 20)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 27, cy + 9, 7, (255, 170, 120))
    circ(d, cx + 27, cy + 9, 7, (255, 170, 120))


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def round_tree(d, x, y, r, col):
    d.rectangle([P(x - 7), P(y - r - 30), P(x + 7), P(y + 10)], fill=(120, 85, 55))
    cy = y - r - 40
    circ(d, x, cy, r, lerpc(col, (90, 50, 30), 0.15))
    circ(d, x - 4, cy - 3, r * 0.88, col)
    circ(d, x - r * 0.35, cy - r * 0.4, r * 0.25, lerpc(col, (255, 255, 255), 0.25))


@lru_cache(None)
def make_land():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, (col, base) in enumerate([((160, 150, 215), 560), ((182, 172, 228), 585)]):
        peaks = [(120, 330), (470, 300), (800, 340), (1080, 300), (1300, 340)] if row == 0 else \
                [(300, 430), (640, 410), (940, 425), (1220, 410)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.3
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
    for cx, cy, rx, ry, c in [(250, 606, 380, 46, (175, 175, 95)), (820, 600, 420, 52, (190, 185, 100)),
                              (1200, 606, 300, 44, (175, 175, 95))]:
        ell(d, cx, cy, rx, ry, c)
    # la grange rouge de Lulu, au loin
    gx, gy = 640, 590
    d.rectangle([P(gx - 34), P(gy - 40), P(gx + 34), P(gy)], fill=(200, 70, 70))
    d.polygon([(P(gx - 42), P(gy - 38)), (P(gx + 42), P(gy - 38)), (P(gx), P(gy - 70))], fill=(120, 60, 60))
    d.rectangle([P(gx - 10), P(gy - 24), P(gx + 10), P(gy)], fill=(250, 245, 240))
    for x, y, r, c in [(90, 592, 34, (240, 140, 40)), (190, 598, 28, (250, 195, 55)), (380, 596, 30, (220, 80, 55)),
                       (470, 600, 24, (245, 160, 45)), (800, 596, 30, (250, 195, 55)), (880, 600, 26, (220, 80, 55))]:
        round_tree(d, x, y, r, c)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=G1)
    for i in range(4):
        d.rectangle([0, P(620 + i * 24), int(W * S), int(H * S)], fill=lerpc(G1, G3, (i + 1) / 5))
    rng = random.Random(30)
    for _ in range(60):                                      # feuilles tombées dans l'herbe
        x, y = rng.uniform(0, 1280), rng.uniform(612, 716)
        mleaf(d, x, y, rng.uniform(6, 9), rng.uniform(-1, 1), LEAFC[rng.randrange(5)], False)
    for _ in range(20):
        x, y = rng.uniform(0, 1280), rng.uniform(612, 716)
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(95, 150, 70), width=P(3))
        d.line([P(x + 4), P(y), P(x + 6), P(y - 8)], fill=(95, 150, 70), width=P(3))
    # la butte et la porte ronde de Posy
    ell(d, DOORX + 20, GY - 10, 110, 88, (150, 110, 75))
    ell(d, DOORX + 20, GY - 70, 92, 32, (120, 170, 80))
    for dx in (-60, -20, 30, 80):
        mleaf(d, DOORX + dx, GY - 92 + abs(dx) * 0.25, 9, dx * 0.02, LEAFC[(dx // 20) % 5], False)
    d.pieslice([P(DOORX - 32), P(GY - 84), P(DOORX + 32), P(GY - 20)], 180, 360, fill=(80, 145, 210))
    d.rectangle([P(DOORX - 32), P(GY - 52), P(DOORX + 32), P(GY - 8)], fill=(80, 145, 210))
    d.line([P(DOORX), P(GY - 82), P(DOORX), P(GY - 8)], fill=(60, 115, 180), width=P(3))
    circ(d, DOORX + 18, GY - 40, 4, (255, 220, 70))
    circ(d, DOORX + 72, GY - 46, 12, (110, 80, 55))
    circ(d, DOORX + 72, GY - 46, 9, (255, 225, 140))
    # le tronc du grand arbre
    tb, tt = GY - 4, 300
    d.polygon([(P(TREEX - 40), P(tb)), (P(TREEX + 40), P(tb)), (P(TREEX + 22), P(tt)), (P(TREEX - 22), P(tt))],
              fill=(125, 85, 55))
    d.polygon([(P(TREEX - 26), P(tb)), (P(TREEX - 8), P(tb)), (P(TREEX - 8), P(tt + 10)), (P(TREEX - 16), P(tt + 10))],
              fill=(145, 100, 65))
    for sx in (-1, 1):
        d.polygon([(P(TREEX + sx * 30), P(tb - 30)), (P(TREEX + sx * 70), P(tb + 2)), (P(TREEX + sx * 20), P(tb + 2))],
                  fill=(125, 85, 55))
    ell(d, TREEX + 6, 470, 12, 16, (85, 55, 40))                # petit trou dans le tronc
    return img


BRANCHES = [((TREEX - 6, 330), (905, 240), 15), ((905, 240), (860, 205), 9), ((930, 250), (915, 205), 7),
            ((TREEX + 6, 316), (1110, 232), 14), ((1110, 232), (1160, 200), 8), ((1060, 262), (1082, 196), 7),
            ((TREEX, 305), (1004, 212), 15), ((1004, 212), (990, 168), 9), ((990, 168), LEAFT, 5),
            ((1004, 230), (1040, 175), 6)]


def shake(t):
    s = 0.0
    if 55.8 < t < 58.6:
        s = 9 * math.sin(t * 40) * (1 - (t - 55.8) / 2.8)
    if 70.6 < t < 74.4:
        s += 3 * math.sin(t * 25)
    return s + 3 * wind(t) * math.sin(t * 2.3)


def sway(x, y, t):
    return x + shake(t) * (GY - y) / 420.0, y


def tree_branches(d, t):
    for a, b, w in BRANCHES:
        ax, ay = sway(a[0], a[1], t)
        bx, by = sway(b[0], b[1], t)
        d.line([P(ax), P(ay), P(bx), P(by)], fill=(125, 85, 55), width=P(w))
        circ(d, bx, by, w * 0.45, (125, 85, 55))


def fallleaves(d, t, a):
    if a <= 0.02:
        return
    for i in range(18):
        r = random.Random(500 + i)
        if r.random() > a:
            continue
        sp = r.uniform(60, 110)
        x = (r.uniform(0, 1400) + t * sp) % 1400 - 60
        y = (r.uniform(0, 600) + t * r.uniform(22, 40)) % 640 - 20 + 20 * math.sin(t * 2 + i)
        mleaf(d, x, y, r.uniform(7, 10), t * r.uniform(1.5, 3) + i, LEAFC[i % 5], False)


def windlines(d, t, a):
    if a < 0.3:
        return
    for i in range(5):
        r = random.Random(40 + i)
        x = (r.uniform(0, 1500) + t * 260) % 1600 - 200
        y = r.uniform(120, 560)
        for k in range(3):
            d.line([P(x + k * 30), P(y + 4 * math.sin(k + t * 3)), P(x + k * 30 + 24), P(y + 4 * math.sin(k + 1 + t * 3))],
                   fill=(255, 255, 255), width=P(4))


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


def leaf_burst(d, cx, cy, g, n=14):
    if not 0 < g < 1:
        return
    for i in range(n):
        a = math.pi + i * math.pi / (n - 1)
        rad = 30 + 130 * g
        mleaf(d, cx + rad * math.cos(a), cy + rad * 0.8 * math.sin(a) + 150 * g * g, 10, g * 6 + i,
              LEAFC[i % 5], False)


def leafy(d, top, t, k=1.0):
    """Des feuilles collées sur un personnage (après la grosse bousculade)."""
    x, y = top
    for i, (dx, dy) in enumerate([(-26, 20), (18, 8), (0, -4), (32, 40), (-36, 60), (10, 70)]):
        mleaf(d, x + dx * k, y + dy * k, 11, i * 1.1 + 0.2 * math.sin(t * 2 + i), LEAFC[i % 5], False)


def dizzy_stars(d, top, t):
    for i in range(3):
        a = t * 4 + i * 2.1
        star(d, top[0] + 40 * math.cos(a), top[1] + 6 + 12 * math.sin(a), 8, a, (255, 220, 60))


def confetti(d, t, a):
    if a <= 0:
        return
    for i in range(40):
        r = random.Random(700 + i)
        x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.1 + i) + t * 40) % 1280
        y = (r.uniform(0, 720) + t * r.uniform(35, 60)) % 740 - 10
        if r.random() < a:
            if i % 3 == 0:
                star(d, x, y, 8, t * 2 + i, NOTEC[i % 5])
            else:
                mleaf(d, x, y, 9, t * 2 + i, LEAFC[i % 5], False)


def crown(d, cx, cy, gold, t, k=1.0):
    """La couronne de feuilles (rouge, orange, jaune) ; avec la feuille dorée sur le dessus."""
    d.ellipse([P(cx - 24 * k), P(cy - 7 * k), P(cx + 24 * k), P(cy + 7 * k)], outline=(150, 100, 55), width=P(3))
    if gold:
        golden(d, cx, cy - 15 * k, 13 * k, 0.0, t)
    for i in range(7):
        a = math.pi * (0.05 + 0.9 * i / 6)
        mleaf(d, cx - 24 * k * math.cos(a), cy + 7 * k * math.sin(a) - 4 * k, 8.5 * k, -0.6 + i * 0.2,
              LEAFC[i % 5], False)


# ---------------------------------------------------------------- l'invitée : Posy la petite mouffette (et sa mamie)
def bez(p0, p1, p2, p3, s):
    u = 1 - s
    return (u ** 3 * p0[0] + 3 * u * u * s * p1[0] + 3 * u * s * s * p2[0] + s ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * s * p1[1] + 3 * u * s * s * p2[1] + s ** 3 * p3[1])


def skunk(d, x, gy, t, mood="smile", talk=0.0, walk=0.0, lift=0.0, old=False, basket=None):
    """Posy (ou sa mamie, old=True), de face, grosse queue touffue à gauche.
    Renvoie (haut de la tête, poitrine, haut de la queue)."""
    fur = (125, 125, 148) if old else (62, 64, 90)
    furd = lerpc(fur, (20, 20, 30), 0.3)
    wh = (250, 250, 255)
    by = gy - 52 - lift
    # la queue (derrière)
    wag = 6 * math.sin(t * 2.6)
    p0, p1, p2, p3 = (x - 26, by + 10), (x - 86, by - 30), (x - 84 + wag, by - 118), (x - 50 + wag, by - 126)
    pts = [bez(p0, p1, p2, p3, i / 11) for i in range(12)]
    for i, (px, py) in enumerate(pts):
        circ(d, px, py, 27 - i * 0.6 + 2, furd)
    for i, (px, py) in enumerate(pts):
        circ(d, px, py, 27 - i * 0.6, fur)
    for i, (px, py) in enumerate(pts[2:], 2):
        circ(d, px, py - 3, 8, wh)
    # pattes
    for i, lx in enumerate((-26, -10, 10, 26)):
        ph = max(0.0, math.sin(walk * 12 + i * 1.6)) * 7 if walk else 0
        d.rectangle([P(x + lx - 7), P(by + 10), P(x + lx + 7), P(gy - 2 - ph)], fill=furd if i in (0, 3) else fur)
    ell(d, x, by, 42, 34, furd)
    ell(d, x, by - 2, 40, 32, fur)
    ell(d, x, by + 4, 20, 22, (225, 225, 235))                # petit ventre clair
    if old:                                                   # châle lilas de Mamie
        d.polygon([(P(x - 40), P(by - 24)), (P(x + 40), P(by - 24)), (P(x), P(by + 22))], fill=(190, 150, 225))
        circ(d, x, by - 22, 6, (255, 220, 70))
    hx, hy = x, by - 62
    for sx in (-1, 1):
        circ(d, hx + sx * 25, hy - 24, 12, furd)
        circ(d, hx + sx * 25, hy - 24, 6, (255, 185, 195))
    circ(d, hx, hy, 36, furd)
    circ(d, hx, hy - 1, 34, fur)
    ell(d, hx, hy - 20, 7, 18, wh)                            # la raie blanche
    ell(d, hx, hy + 14, 21, 15, (238, 236, 245))
    for sx in (-1, 1):
        ell(d, hx + sx * 13, hy - 4, 10, 11, wh)
    eyes(d, hx, hy - 4, 13, 8, mood, t, 0.7)
    circ(d, hx, hy + 8, 4.5, (70, 40, 55))
    mouth(d, hx, hy + 18, mood, talk, 7)
    circ(d, hx - 25, hy + 10, 5, (255, 160, 185))
    circ(d, hx + 25, hy + 10, 5, (255, 160, 185))
    if old:                                                   # lunettes rondes
        for sx in (-1, 1):
            d.ellipse([P(hx + sx * 13 - 12), P(hy - 16), P(hx + sx * 13 + 12), P(hy + 8)], outline=(150, 95, 60),
                      width=P(3))
        d.line([P(hx - 2), P(hy - 6), P(hx + 2), P(hy - 6)], fill=(150, 95, 60), width=P(3))
    else:                                                     # nœud vert menthe
        bx, byy = hx + 20, hy - 32
        d.polygon([(P(bx), P(byy)), (P(bx - 16), P(byy - 10)), (P(bx - 16), P(byy + 10))], fill=(110, 215, 175))
        d.polygon([(P(bx), P(byy)), (P(bx + 16), P(byy - 10)), (P(bx + 16), P(byy + 10))], fill=(110, 215, 175))
        circ(d, bx, byy, 5, (80, 185, 150))
    if mood == "sad":
        u = (t * 1.6) % 1
        circ(d, hx - 15, hy + 4 + 20 * u, 3.5, (110, 190, 255))
    if basket is not None:                                    # le petit panier avec la couronne de feuilles
        bx, byy = x + 4, by - 2
        if basket != "empty":
            crown(d, bx, byy - 16, basket, t)
        d.arc([P(bx - 24), P(byy - 34), P(bx + 24), P(byy + 6)], 180, 360, fill=(160, 110, 60), width=P(4))
        d.polygon([(P(bx - 26), P(byy - 10)), (P(bx + 26), P(byy - 10)), (P(bx + 19), P(byy + 16)),
                   (P(bx - 19), P(byy + 16))], fill=(195, 145, 85))
        for k in range(3):
            d.line([P(bx - 22), P(byy - 4 + k * 7), P(bx + 22), P(byy - 4 + k * 7)], fill=(165, 115, 65), width=P(2))
    tail_top = (p3[0] - 4, p3[1] - 26)
    return (hx, hy - 48), (x + 4, by - 18), tail_top


# ---------------------------------------------------------------- états des personnages
NB = 905                                       # Nuno contre le tronc


def nuno_state(t):
    """x, gy, mood, lean, run"""
    x, gy, mood, lean, run = 540, GY, "happy", 0.0, 0.0
    if t < 24.0:
        gy = GY - hop(t, 0.9, 0.6, 30) - hop(t, 9.9, 0.5, 26)
        if 4.6 < t < 8.6:
            mood = "smile"
        elif 17.0 < t < 18.4:
            mood = "smile"
        elif 18.4 <= t < 19.6:
            mood = "closed"
        elif 19.6 <= t < 20.4:
            mood, lean = "oops", -12 * math.sin(math.pi * (t - 19.6) / 0.8)
    elif t < 26.4:
        x, run = seg(t, 24.0, 26.4, 540, NUNO_X), t
    elif t < 54.0:
        x = NUNO_X
        if 28.6 < t < 31.0 or 47.6 < t < 50.2:
            mood = "sad"
        elif 31.0 <= t < 47.6:
            mood = "smile"
    elif t < 55.6:
        x, run = seg(t, 54.0, 55.6, NUNO_X, NB), t
    elif t < 57.4:
        x, mood = NB, "strain"
        lean = 14 * math.sin(math.pi * clamp01((t - 55.6) / 0.4))
    elif t < 63.4:
        x, mood = NB, "dizzy"
        gy = GY - hop(t, 57.7, 0.5, 14)
        if t > 62.6:
            mood = "oops"
    elif t < 65.4:
        x, run = seg(t, 63.4, 65.4, NB, NUNO_X), t
    elif t < 95.8:
        x = NUNO_X
        if 74.4 < t < 76.0:
            mood = "happy"
        elif 82.2 < t < 84.4:
            mood = "oops"
        elif 85.4 < t < 88.4:
            mood = "sad"
        elif 76.0 <= t < 82.2 or 66.0 < t < 74.4:
            mood = "smile"
    elif t < 98.8:
        x, gy = hops(t, [(NUNO_X, GY), (735, GY), (712, GY), (690, GY)], 95.8, 1.0, 34)
    elif t < 99.6:
        x, gy = arc_pos(t, 98.8, 99.6, (690, GY), (740, GY), 40)
        mood = "oops"
    elif t < 118.0:
        x = 740
        if t < 101.6:
            mood = "dizzy"
        elif 109.2 < t < 111.0:
            mood = "sad"
        elif 111.0 <= t < 111.8:
            lean = 8 * math.sin(t * 30)
        elif t >= 111.8:
            mood = "smile"
    elif t < 121.0:
        x, run = seg(t, 118.0, 121.0, 740, 600), t
    else:
        x = 600
        mood = "closed" if 121.0 < t < 124.0 else "smile"
        if 128.2 < t < 130.0:
            mood = "oops"
        elif 130.0 <= t < 131.6:
            mood = "sad"
        elif t >= 133.2:
            mood = "happy"
            gy = GY - hop(t, 133.8, 0.6, 30)
        if t > 151.4:
            gy = GY - dance(t, 0.0, 20)
    return x, gy, mood, lean, run


def lulu_state(t):
    """x, gy, mood, lift, walk"""
    x, gy, mood, lift, walk = LULUX, GY, "happy", 0.0, 0.0
    if t < 9.0:
        lift = 4 * abs(math.sin(t * 4.2 + 1.5))
    elif 11.8 < t < 13.0:
        mood = "smile"
    elif 28.6 < t < 31.0 or 47.6 < t < 50.2:
        mood = "sad"
    elif 57.6 < t < 60.0 or 82.2 < t < 84.4:
        mood = "oops"
    elif 85.4 < t < 88.4:
        mood = "sad"
    elif 93.8 <= t < 98.8:
        x, walk = seg(t, 93.8, 98.8, LULUX, 600), t
        lift = hop(t, 96.6, 0.7, 40)
    elif 98.8 <= t < 99.6:
        x, gy = arc_pos(t, 98.8, 99.6, (600, GY), (550, GY), 40)
        mood = "oops"
    elif 99.6 <= t < 118.0:
        x = 550
        if t < 101.6:
            mood = "dizzy"
        elif 109.2 < t < 111.0:
            mood = "sad"
        elif 111.0 <= t < 111.8:
            x += 4 * math.sin(t * 30)
    elif 118.0 <= t < 121.0:
        x, walk = seg(t, 118.0, 121.0, 550, 400), t
    elif t >= 121.0:
        x = 400
        mood = "closed" if t < 124.0 else "smile"
        if t >= 133.2:
            mood = "happy"
        if t > 151.4:
            lift = dance(t, 0.4, 16)
    return x, gy, mood, lift, walk


def leaf_dance(t):
    u = t - 84.4
    x, y = 640 + 230 * math.sin(0.75 * u), 300 + 45 * math.sin(1.9 * u)
    y -= 80 * math.sin(math.pi * clamp01((t - 95.0) / 6.0))          # elle s'échappe pendant la course
    g = ease((t - 84.4) / 1.2)
    return lerp(640, x, g), lerp(330, y, g)


def posy_state(t, leafx):
    """dict : x, mood, walk ; ou None"""
    if t < 28.4:
        return None
    s = dict(x=POSYX, mood="smile", walk=0.0, lift=0.0)
    if t < 31.0:
        s["x"], s["walk"] = seg(t, 28.4, 31.0, DOORX, POSYX), t
    if 28.4 <= t < 31.0 or 47.6 <= t < 50.2 or 85.4 < t < 88.4 or 109.2 < t < 111.0:
        s["mood"] = "sad"
    elif 57.6 < t < 60.0 or 82.2 < t < 84.4 or 98.8 < t < 101.6:
        s["mood"] = "oops"
    elif 50.2 <= t < 54.0 or 74.4 < t < 77.0 or 105.4 < t < 109.0 or 115.0 < t < 118.0:
        s["mood"] = "happy"
    if 53.0 <= t < 66.0:                                      # elle recule un peu pendant que Nuno secoue l'arbre
        s["x"] = POSYX + 45 * min(ease((t - 53.0) / 1.2), 1 - ease((t - 64.6) / 1.4))
        s["walk"] = t if (t < 54.2 or t > 64.6) else 0.0
    if 118.0 <= t < 121.0:
        s["x"], s["walk"] = seg(t, 118.0, 121.0, POSYX, LANDX + 54), t
        s["mood"] = "happy"
    elif 121.0 <= t < 133.0:
        s["x"] = LANDX + 54 + 0.35 * (leafx - LANDX) * ease((t - 122.6) / 1.5)
        s["walk"] = t if t > 122.6 else 0.0
        s["mood"] = "closed" if t < 124.0 else "smile"
    elif 133.0 <= t < 144.2:
        s["x"], s["mood"] = LANDX + 54, "happy"
    elif 144.2 <= t < 145.4:
        s["x"], s["walk"], s["mood"] = seg(t, 144.2, 145.4, LANDX + 54, 920), t, "happy"
    elif t >= 145.4:
        s["x"], s["mood"] = 920, "happy"
    if t > 151.4:
        s["lift"] = dance(t, 0.8, 18)
    return s


def grandma_state(t):
    if t < 141.6:
        return None
    s = dict(x=1120, mood="smile", walk=0.0, lift=0.0)
    if t < 144.2:
        s["x"], s["walk"] = seg(t, 141.6, 144.2, DOORX, 1120), t
    if t > 146.6:
        s["mood"] = "happy"
    if t > 151.4:
        s["lift"] = dance(t, 1.2, 12)
    return s


def HOVER(t):
    return 440 + 40 * math.sin(t * 1.2), 255 + 12 * math.sin(t * 2.6)


TUG = (LEAFT[0], LEAFT[1] + 76)
SPOT = lambda t: (700 + 10 * math.sin(t * 1.4), 170 + 8 * math.sin(t * 2.4))
FLOAT_END = (640, 330)


def float_path(t):
    g = clamp01((t - 74.4) / 7.6)
    return lerp(TUG[0], FLOAT_END[0], g) + 90 * math.sin(g * math.pi * 3) * (1 - g * 0.6), \
        lerp(TUG[1], FLOAT_END[1], ease(g))


def flutter_state(t):
    """(x, y, wing_speed)"""
    if t < 22.4:
        return None
    if t < 26.4:                                              # elle arrive portée par le vent
        g = (t - 22.4) / 4.0
        a, b = (-60, 160), HOVER(26.4)
        x, y = lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g))
        return x + 60 * math.sin(g * 6.3) * (1 - g), y - 70 * math.sin(g * 3.14), 16
    if t < 68.0:
        return HOVER(t) + (14,)
    if t < 70.6:
        return toward(t, 68.0, 70.6, HOVER(68.0), TUG) + (16,)
    if t < 74.4:
        return TUG[0] + 3 * math.sin(t * 20), TUG[1] + 6 * abs(math.sin(t * 6)), 22
    if t < 82.0:
        return float_path(t) + (8,)
    if t < 84.4:
        return FLOAT_END[0] + 5 * math.sin(t * 14), FLOAT_END[1], 20
    if t < 86.0:
        return toward(t, 84.4, 86.0, FLOAT_END, HOVER(86.0)) + (16,)
    if t < 118.0:
        return HOVER(t) + (14,)
    if t < 121.0:
        return toward(t, 118.0, 121.0, HOVER(118.0), SPOT(121.0)) + (14,)
    if t < 138.0:
        return SPOT(t) + (12,)
    if t < 140.0:
        return toward(t, 138.0, 140.0, SPOT(138.0), HOVER(140.0)) + (14,)
    if t < 151.4:
        return HOVER(t) + (14,)
    u = t - 151.4
    return 640 + 260 * math.sin(u * 1.3), 300 + 50 * math.sin(u * 2.6), 18


def leaf_state(t, fp, tail, chest):
    """(x, y, rot, r) de la feuille dorée, ou None quand elle est dans la couronne."""
    if t < 74.4:
        x, y = sway(LEAFT[0], LEAFT[1], t)
        rot = 0.15 * math.sin(t * 2.0) * (0.4 + wind(t))
        if 70.6 < t < 74.4:
            y += 6 * abs(math.sin(t * 6))
        return x + 32 * math.sin(rot), y + 32, rot, 32
    if t < 82.0:                                              # comme un parachute au-dessus de Flutter
        return fp[0], fp[1] - 40, math.pi + 0.35 * math.sin(t * 4), 36
    if t < 84.4:                                              # elle se retourne et couvre Flutter
        return fp[0], fp[1] - 4, 0.25 * math.sin(t * 9), 44
    if t < 122.6:
        x, y = leaf_dance(t)
        return x, y, 0.8 * math.sin(t * 3), 32
    if t < 133.0:                                             # elle se balance doucement jusqu'à la queue de Posy
        g = (t - 122.6) / 10.4
        s = leaf_dance(122.6)
        tx, ty = tail
        x = lerp(s[0], LANDX - 4, ease(g)) + 100 * math.sin(g * math.pi * 3) * (1 - g)
        y = lerp(s[1], ty, g)
        k = ease((g - 0.8) / 0.2)
        x, y = lerp(x, tx, k), lerp(y, ty, k)
        return x, y, 0.6 * math.cos(g * math.pi * 3) * (1 - g), 32
    if t < 140.2:
        return tail[0], tail[1] - 4, 0.1 * math.sin(t * 2), 32
    if t < 141.0:
        g = (t - 140.2) / 0.8
        x, y = arc_pos(t, 140.2, 141.0, tail, (chest[0], chest[1] - 31), 70)
        return x, y, 0.0, lerp(32, 13, g)
    return None


def crown_pos(t, ptop, chest, gtop):
    """Où est la couronne : 'basket', ou (x, y) quand elle vole / est sur la tête de Mamie."""
    if t < 146.0 or not gtop:
        return "basket"
    tgt = (gtop[0], gtop[1] + 12)
    if t < 146.8:
        return arc_pos(t, 146.0, 146.8, (chest[0], chest[1] - 16), tgt, 90)
    return tgt


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    sun(d, t)
    for bx, y, kk, sp in [(300, 150, 0.8, 40), (700, 95, 0.7, 30), (950, 210, 0.55, 46)]:
        cloud(d, (bx + t * sp * (0.3 + 0.7 * wind(t))) % 1600 - 160, y, kk,
              lerpc((250, 252, 255), (255, 225, 200), dusk(t)))
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    tree_branches(d, t)
    tops = {}

    nx, ngy, nmood, nlean, nrun = nuno_state(t)
    lx, lgy, lmood, llift, lwalk = lulu_state(t)
    fp = flutter_state(t)

    # Posy : sa position dépend de la feuille pendant qu'elle se balance
    pre = None
    if 121.0 <= t < 133.0:
        g = (t - 122.6) / 10.4
        s0 = leaf_dance(122.6)
        pre = lerp(s0[0], LANDX - 4, ease(clamp01(g))) + 100 * math.sin(clamp01(g) * math.pi * 3) * (1 - clamp01(g))
        if t < 122.6:
            pre = LANDX
    ps = posy_state(t, pre if pre is not None else LANDX)
    gs = grandma_state(t)

    ptop = pchest = ptail = gtop = None
    has_crown = t < 146.0
    if gs:
        gtop, _, _ = skunk(d, gs["x"], GY - gs["lift"], t, gs["mood"], talking("grandma", t), gs["walk"], 0.0, True)
        tops["grandma"] = gtop
    if ps:
        ptop, pchest, ptail = skunk(d, ps["x"], GY - ps["lift"], t, ps["mood"], talking("posy", t), ps["walk"], 0.0,
                                    False, (t >= 141.0) if has_crown else "empty")
        tops["posy"] = ptop

    tops["lulu"] = lamb(d, lx, lgy - max(0.0, llift), t, lmood, talking("lulu", t), False, 0.0, lwalk, 0.0)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if fp and not (82.0 <= t < 84.4):
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
    elif fp:
        tops["flutter"] = (fp[0], fp[1] - 50)

    # ---------------- les feuilles du début (Nuno croque, puis éternue)
    nhx, nhy = nx + nlean, ngy - 158
    if 5.0 < t < 10.2:
        g = (t - 5.0) / 5.0
        mx, my = nhx, nhy + 26
        mleaf(d, lerp(620, mx, g) + 60 * math.sin(g * math.pi * 3) * (1 - g), lerp(170, my, g), 14,
              math.sin(t * 3), LEAFC[0])
    if 15.6 < t < 19.6:
        g = clamp01((t - 15.6) / 2.8)
        mleaf(d, lerp(470, nhx, g) + 50 * math.sin(g * math.pi * 3) * (1 - g), lerp(170, nhy + 10, g), 14,
              math.sin(t * 3) * (1 - g), LEAFC[1])
    lt = tops["lulu"]
    if 19.6 <= t < 20.4:
        x, y = arc_pos(t, 19.6, 20.4, (nhx, nhy + 10), (lt[0], lt[1] + 10), 90)
        mleaf(d, x, y, 14, t * 8, LEAFC[1])
    elif 20.4 <= t < 24.6:
        mleaf(d, lt[0], lt[1] + 10, 14, 0.3, LEAFC[1])
    elif 24.6 <= t < 27.0:
        g = (t - 24.6) / 2.4
        mleaf(d, lerp(lt[0], 1350, g), lerp(lt[1] + 10, 120, g) - 40 * math.sin(g * 6), 14, t * 5, LEAFC[1])
    # ---------------- l'arbre secoué : le gland tombe sur la tête de Nuno
    ntop = tops["nuno"]
    if 56.2 < t < 57.4:
        g = (t - 56.2) / 1.2
        ax, ay = lerp(945, ntop[0], g), lerp(340, ntop[1] - 6, g * g)
    elif 57.4 <= t < 58.4:
        ax, ay = arc_pos(t, 57.4, 58.4, (ntop[0], ntop[1] - 6), (850, GY - 10), 60)
    elif t >= 58.4:
        ax, ay = 850, GY - 10
    else:
        ax = None
    if ax is not None:
        ell(d, ax, ay + 3, 9, 11, (180, 125, 60))
        d.pieslice([P(ax - 11), P(ay - 12), P(ax + 11), P(ay + 6)], 180, 360, fill=(120, 80, 45))
        d.line([P(ax), P(ay - 8), P(ax + 3), P(ay - 15)], fill=(100, 65, 40), width=P(3))
    if 57.4 < t < 58.4:
        splash_stars(d, ntop[0], ntop[1], (t - 57.4) / 1.0, 6, 24)
    if 57.6 < t < 62.6:
        dizzy_stars(d, ntop, t)
    if 55.6 < t < 56.6:
        splash_stars(d, TREEX - 40, GY - 160, (t - 55.6) / 1.0, 6, 26)

    # ---------------- la feuille dorée
    ls = leaf_state(t, fp, ptail or (LANDX - 4, GY - 230), pchest or (LANDX + 66, GY - 70))
    if ls:
        golden(d, ls[0], ls[1], ls[3], ls[2], t)
    if 74.4 < t < 75.4:
        splash_stars(d, LEAFT[0], LEAFT[1] + 20, (t - 74.4) / 1.0, 6, 24)
    if 82.0 <= t < 84.4 and fp:                               # on voit les antennes de Flutter qui dépassent
        for sx in (-1, 1):
            d.line([P(fp[0] + sx * 4), P(fp[1] + 30), P(fp[0] + sx * 10), P(fp[1] + 44)], fill=(80, 55, 70),
                   width=P(3))
    if 133.0 < t < 134.6 and ptail:
        splash_stars(d, ptail[0], ptail[1], (t - 133.0) / 1.6, 8, 40)
    if 140.8 < t < 142.0 and pchest:
        splash_stars(d, pchest[0], pchest[1] - 30, (t - 140.8) / 1.2, 6, 30)

    # ---------------- la bousculade
    if 98.8 < t < 100.4:
        leaf_burst(d, 646, GY - 120, (t - 98.8) / 1.6)
    if 99.2 < t < 111.0:
        leafy(d, tops["nuno"], t)
        leafy(d, tops["lulu"], t, 0.8)
    if 111.0 <= t < 112.6:
        g = (t - 111.0) / 1.6
        for i, (top, k) in enumerate(((tops["nuno"], 1.0), (tops["lulu"], 0.8))):
            for j, (dx, dy) in enumerate([(-26, 20), (18, 8), (0, -4), (32, 40)]):
                mleaf(d, top[0] + dx * k + (j - 1.5) * 30 * g, top[1] + dy * k + 160 * g * g, 11, j + g * 5,
                      LEAFC[j % 5], False)
    if 99.6 < t < 101.6:
        dizzy_stars(d, tops["nuno"], t)
        dizzy_stars(d, tops["lulu"], t + 1)

    # ---------------- la couronne pour Mamie
    cp = crown_pos(t, ptop, pchest, gtop)
    if cp != "basket":
        crown(d, cp[0], cp[1], True, t, 1.15)
    if 146.8 < t < 148.6 and gtop:
        hearts(d, gtop[0], gtop[1] - 20, (t - 146.8) / 1.8)
    if 138.0 < t < 139.8 and ptop:
        hearts(d, ptop[0], ptop[1], (t - 138.0) / 1.8)

    # ---------------- vent, feuilles qui volent, fête
    wa = wind(t) * (1 - ease((t - 150.0) / 1.0))
    fallleaves(d, t, wind(t))
    windlines(d, t, wa)
    confetti(d, t, ease((t - 151.4) / 1.5))

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "posy", "grandma", "flutter"):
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

