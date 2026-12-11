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


# ---------------------------------------------------------------- monde : le jardin de Biscuit, un matin de brouillard
GRASS, GRASSD, GRASSL = (128, 196, 92), (104, 172, 78), (150, 210, 105)
WOOD, WOODD, WOODL = (196, 140, 84), (150, 100, 60), (226, 180, 120)
MUD, MUDD, MUDL = (128, 88, 58), (100, 66, 44), (156, 112, 76)
PINK, PINKD, PINKL, SNOUT = (255, 182, 193), (232, 140, 160), (255, 214, 220), (250, 150, 170)
FOGC = (236, 239, 246)
PX, PY, HL = 770, 598, 220                  # la bascule : pivot (haut du support) et demi-longueur
A = math.asin(50 / HL)                      # inclinaison max (le bout touche presque l'herbe)
MUDX, MUDY = 1105, 676                       # la flaque de boue
DOORX = 1185                                 # la porte jaune de la maison de Biscuit
NX, LX = 460, 300                            # places de Nuno et Lulu au début


def tree(d, x, y, r, col):
    d.rectangle([P(x - 9), P(y - r * 1.2), P(x + 9), P(y)], fill=(125, 85, 60))
    for dx, dy, k in [(-0.55, -1.3, 0.62), (0.55, -1.3, 0.62), (0, -1.75, 0.75), (0, -1.2, 0.7)]:
        circ(d, x + dx * r, y + dy * r, r * k, col)
    circ(d, x - 0.25 * r, y - 1.85 * r, r * 0.3, lerpc(col, (255, 240, 170), 0.35))


def pine(d, x, y, h, col=(70, 135, 100)):
    d.rectangle([P(x - 7), P(y - 16), P(x + 7), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.6 - k * 0.13) * h
        y0 = y - 12 - k * h * 0.26
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.42))],
                  fill=lerpc(col, (100, 170, 120), k * 0.25))


def house(d):
    x0, x1, y0, y1 = 1100, 1272, 478, 614
    d.rectangle([P(1222), P(380), P(1250), P(450)], fill=(160, 80, 70))           # cheminée
    d.rectangle([P(1218), P(376), P(1254), P(388)], fill=(130, 65, 60))
    d.rectangle([P(x0), P(y0), P(x1), P(y1)], fill=WOOD)
    for y in range(y0 + 22, y1, 22):
        d.line([P(x0), P(y), P(x1), P(y)], fill=WOODD, width=max(1, P(3)))
    d.polygon([(P(x0 - 22), P(y0 + 4)), (P(x1 + 22), P(y0 + 4)), (P((x0 + x1) / 2), P(392))], fill=(120, 150, 90))
    d.polygon([(P(x0 - 6), P(y0 - 2)), (P(x1 + 6), P(y0 - 2)), (P((x0 + x1) / 2), P(404))], fill=(145, 180, 105))
    # porte jaune arrondie
    d.rectangle([P(DOORX - 30), P(540), P(DOORX + 30), P(y1)], fill=(250, 205, 70))
    d.pieslice([P(DOORX - 30), P(510), P(DOORX + 30), P(570)], 180, 360, fill=(250, 205, 70))
    circ(d, DOORX + 16, 580, 5, (190, 130, 40))
    # fenêtres rondes
    for wx in (1130, 1246):
        circ(d, wx, 525, 19, (250, 240, 225))
        circ(d, wx, 525, 14, (150, 195, 235))
        d.line([P(wx - 14), P(525), P(wx + 14), P(525)], fill=(250, 240, 225), width=max(1, P(3)))
    # petite boîte à fleurs
    d.rectangle([P(1112), P(548), P(1148), P(558)], fill=WOODD)
    for k, c in enumerate([(255, 120, 150), (255, 210, 70), (190, 140, 240)]):
        circ(d, 1118 + k * 12, 544, 5, c)


def cabbage(d, x, y, r):
    circ(d, x, y, r, (110, 175, 95))
    circ(d, x, y - 2, r * 0.72, (150, 210, 120))
    circ(d, x, y - 3, r * 0.4, (185, 230, 150))


def pumpkin(d, x, y, r):
    for dx in (-0.45, 0.45, 0):
        ell(d, x + dx * r, y, r * 0.6, r * 0.75, (240, 140, 50) if dx else (250, 160, 60))
    d.rectangle([P(x - 3), P(y - r * 0.95), P(x + 3), P(y - r * 0.6)], fill=(110, 140, 70))


def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    top, bot = (130, 190, 240), (225, 238, 250)
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))
    for row, (col, base) in enumerate([((165, 150, 205), 560), ((188, 176, 222), 575)]):
        peaks = [(120, 300), (430, 275), (760, 310), (1040, 270)] if row == 0 else \
                [(260, 390), (590, 380), (900, 395), (1200, 385)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            k = 0.3
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=(250, 248, 255))
    for cx, cy, rx, ry, col in [(200, 612, 380, 80, (140, 198, 110)), (820, 608, 420, 72, (128, 190, 100))]:
        ell(d, cx, cy, rx, ry, col)
    for x, hh in [(40, 120), (560, 95), (640, 120), (900, 105)]:
        pine(d, x, 598, hh)
    for x, y, r, c in [(150, 600, 48, (240, 150, 60)), (250, 604, 40, (250, 200, 70)),
                       (980, 600, 46, (235, 120, 60)), (1050, 606, 34, (250, 185, 70))]:
        tree(d, x, y, r, c)
    d.rectangle([0, P(592), int(W * S), int(H * S)], fill=GRASSD)
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)], fill=lerpc(GRASS, GRASSL, i / 3))
    house(d)
    # la flaque de boue
    ell(d, MUDX, MUDY, 92, 22, MUDD)
    ell(d, MUDX, MUDY - 2, 86, 18, MUD)
    ell(d, MUDX - 30, MUDY - 6, 20, 5, MUDL)
    # le potager : choux et citrouilles
    for x, y, r in [(70, 676, 18), (120, 696, 20), (175, 678, 17), (40, 704, 16), (220, 700, 18)]:
        cabbage(d, x, y, r)
    for x, y, r in [(1000, 700, 20), (1240, 690, 24)]:
        pumpkin(d, x, y, r)
    rng = random.Random(4)
    for _ in range(26):                                         # feuilles mortes dans l'herbe
        x, y = rng.uniform(250, 1260), rng.uniform(640, 715)
        if MUDX - 110 < x < MUDX + 110 and y < 700:
            continue
        ell(d, x, y, 7, 4, [(240, 150, 60), (250, 200, 70), (225, 110, 60)][rng.randrange(3)])
    for _ in range(30):
        x, y = rng.uniform(0, 1280), rng.uniform(640, 715)
        d.line([P(x), P(y), P(x - 4), P(y - 12)], fill=(85, 160, 70), width=max(1, P(3)))
        d.line([P(x + 6), P(y), P(x + 9), P(y - 10)], fill=(85, 160, 70), width=max(1, P(3)))
    return img


BACK = make_back()
FOG = Image.new("RGB", BACK.size, FOGC)


def fog_a(t):
    """Brouillard sur le décor : épais au début, il s'en va, puis le soleil le chasse."""
    if t < 26:
        return 0.55
    if t < 32:
        return lerp(0.55, 0.2, ease((t - 26) / 6))
    if t < 112:
        return 0.2
    return lerp(0.2, 0.0, ease((t - 112) / 5))


def fogged(col, t):
    return lerpc(col, FOGC, fog_a(t))


def smoke(d, t):
    for i in range(5):
        g = (t * 0.25 + i / 5) % 1
        circ(d, 1236 + 30 * g + 8 * math.sin(t + i), 370 - 160 * g, 10 + 16 * g, (238, 238, 245))


def cloud(d, x, y, k, col):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def fog_layer(t):
    """Gros nuages de brouillard devant la scène (Nuno s'y cache, Biscuit aussi), puis ils s'envolent."""
    if t > 32.5:
        return None
    lay = Image.new("RGBA", BACK.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    g = ease((t - 28.0) / 4.0)
    al = int(238 * (1 - g))
    if al <= 4:
        return None
    for (cx, cy, k, drift) in [(700, 560, 1.0, -260), (1010, 565, 1.05, 300)]:
        x = cx + drift * g + 6 * math.sin(t * 0.8 + cx)
        y = cy - 60 * g
        col = (246, 248, 252, al)
        for dx, dy, r in [(-120, 30, 70), (-60, -40, 85), (20, -70, 90), (95, -30, 80), (140, 35, 62),
                          (0, 40, 105), (-130, 85, 55), (120, 90, 60), (0, 110, 80)]:
            circ(d, x + dx * k, y + dy * k, r * k, col)
    wa = int(110 * (1 - g))
    for i, (y, sp) in enumerate([(612, 22), (650, -16), (690, 12)]):     # petites nappes au ras de l'herbe
        x = (i * 430 + t * sp) % 1700 - 200
        ell(d, x, y, 230, 14, (246, 248, 252, wa))
    return lay


def sun(d, t):
    cx, cy = 1000, 105
    c1, c2 = (255, 205, 60), (255, 228, 100)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 70 * math.cos(a)), P(cy + 70 * math.sin(a)),
                P(cx + 95 * math.cos(a)), P(cy + 95 * math.sin(a))], fill=c1, width=P(8))
    circ(d, cx, cy, 58, c1)
    circ(d, cx, cy, 50, c2)
    circ(d, cx - 17, cy - 8, 5, (90, 60, 40))
    circ(d, cx + 17, cy - 8, 5, (90, 60, 40))
    d.arc([P(cx - 18), P(cy - 2), P(cx + 18), P(cy + 22)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 30, cy + 10, 7, (255, 150, 120))
    circ(d, cx + 30, cy + 10, 7, (255, 150, 120))


# ---------------------------------------------------------------- la bascule
def theta(t):
    """Inclinaison de la planche : > 0 = le bout droit est en bas."""
    if t < 55.0:
        return A
    if t < 57.2:
        return A - 0.03 * abs(math.sin(t * 18))
    if t < 69.6:
        return A
    if t < 69.85:
        return lerp(A, -A, ease((t - 69.6) / 0.25))
    if t < 85.2:
        return -A
    if t < 86.0:
        return lerp(-A, A, ease((t - 85.2) / 0.8))
    if t < 91.2:
        return A
    if t < 92.2:
        return lerp(A, -A, ease((t - 91.2) / 1.0))
    if t < 114.6:
        return -A
    if t < 115.8:
        return lerp(-A, A, ease((t - 114.6) / 1.2))
    if t < 119.8:
        return A
    if t < 120.8:
        return lerp(A, -A, ease((t - 119.8) / 1.0))
    if t < 128.0:
        return -A * math.cos(math.pi * (t - 120.8) / 1.44)
    if t < 128.4:
        return A
    if t < 129.4:
        return lerp(A, -A, ease((t - 128.4) / 1.0))
    if t < 141.0:
        return -A
    if t < 141.6:
        return lerp(-A, A, ease((t - 141.0) / 0.6))
    return A * math.cos(math.pi * (t - 141.6) / 1.4)


def ends(th):
    c, s = math.cos(th), math.sin(th)
    return (PX - HL * c, PY - HL * s), (PX + HL * c, PY + HL * s)


def seesaw(d, th, t):
    # le support (un petit chevalet en bois)
    d.polygon([(P(PX - 46), P(652)), (P(PX + 46), P(652)), (P(PX + 10), P(PY + 4)), (P(PX - 10), P(PY + 4))],
              fill=fogged(WOODD, t))
    d.polygon([(P(PX - 36), P(652)), (P(PX + 36), P(652)), (P(PX + 6), P(PY + 10)), (P(PX - 6), P(PY + 10))],
              fill=fogged(WOOD, t))
    circ(d, PX, PY + 2, 10, fogged((120, 80, 50), t))
    (lx, ly), (rx, ry) = ends(th)
    d.line([P(lx), P(ly + 3), P(rx), P(ry + 3)], fill=fogged(WOODD, t), width=P(18))
    d.line([P(lx), P(ly), P(rx), P(ry)], fill=fogged(WOOD, t), width=P(14))
    d.line([P(lx), P(ly - 4), P(rx), P(ry - 4)], fill=fogged(WOODL, t), width=max(1, P(4)))
    c, s = math.cos(th), math.sin(th)
    for (ex, ey), sx, col in (((lx, ly), 1, (235, 80, 80)), ((rx, ry), -1, (80, 150, 235))):
        x2, y2 = ex + sx * 58 * c, ey + sx * 58 * s
        d.line([P(ex), P(ey - 1), P(x2), P(y2 - 1)], fill=fogged(col, t), width=P(16))
    circ(d, PX, PY, 7, fogged((250, 205, 70), t))


# ---------------------------------------------------------------- l'invité : Biscuit le petit cochon
def pig(d, x, gy, t, mood="smile", talk=0.0, kick=0.0, mud=False, lean=0.0, run=0.0, carry=False):
    """Biscuit le petit cochon rose (de face), nœud papillon vert. Renvoie le haut de la tête."""
    for lx, k in ((-28, 1), (28, 1), (-12, 0), (12, 0)):
        ph = math.sin(run * 14 + lx) * 5 if run else 0
        kk = math.sin(t * 16 + lx) * 10 * kick
        d.rectangle([P(x + lx - 8), P(gy - 40), P(x + lx + 8), P(gy - 8 - ph + kk)], fill=PINKD if k else PINK)
        d.rectangle([P(x + lx - 9), P(gy - 12 - ph + kk), P(x + lx + 9), P(gy - ph + kk)], fill=(150, 95, 100))
    # petite queue en tire-bouchon
    tx, ty = x + 46, gy - 66
    d.arc([P(tx - 4), P(ty - 10), P(tx + 14), P(ty + 8)], 120, 470, fill=PINKD, width=max(1, P(5)))
    by = gy - 56
    ell(d, x, by, 48, 38, PINKD)
    ell(d, x, by - 2, 45, 35, PINK)
    ell(d, x, by + 6, 28, 22, PINKL)
    hx, hy = x + lean, gy - 124
    for sx in (-1, 1):                                        # oreilles
        d.polygon([(P(hx + sx * 14), P(hy - 30)), (P(hx + sx * 42), P(hy - 50)), (P(hx + sx * 38), P(hy - 14))],
                  fill=PINKD)
        d.polygon([(P(hx + sx * 20), P(hy - 28)), (P(hx + sx * 37), P(hy - 42)), (P(hx + sx * 34), P(hy - 20))],
                  fill=(255, 150, 170))
    circ(d, hx, hy, 38, PINKD)
    circ(d, hx, hy - 1, 36, PINK)
    eyes(d, hx, hy - 10, 15, 7, mood, t, 0.4)
    ell(d, hx, hy + 10, 17, 12, (232, 128, 150))
    ell(d, hx, hy + 9, 15, 10, SNOUT)
    ell(d, hx - 6, hy + 9, 3, 4, (170, 80, 100))
    ell(d, hx + 6, hy + 9, 3, 4, (170, 80, 100))
    mouth(d, hx, hy + 27, mood, talk, 8)
    circ(d, hx - 27, hy + 10, 6, (255, 140, 160))
    circ(d, hx + 27, hy + 10, 6, (255, 140, 160))
    # nœud papillon vert
    bx, by2 = hx, hy + 42
    d.polygon([(P(bx), P(by2)), (P(bx - 16), P(by2 - 9)), (P(bx - 16), P(by2 + 9))], fill=(70, 175, 95))
    d.polygon([(P(bx), P(by2)), (P(bx + 16), P(by2 - 9)), (P(bx + 16), P(by2 + 9))], fill=(70, 175, 95))
    circ(d, bx, by2, 5, (120, 210, 130))
    if mud:
        for dx, dy, r in [(-30, 40, 9), (22, 58, 11), (-8, 70, 7), (30, 30, 6), (-22, 4, 5)]:
            circ(d, hx + dx, hy + dy, r, MUD)
        circ(d, hx + 22, hy - 22, 5, MUD)
    if carry:
        plate(d, hx, hy + 66, 4)
    return hx, hy - 50


def star_cookie(d, x, y, r=12, rot=0.0):
    star(d, x, y, r + 3, rot, (200, 135, 60))
    star(d, x, y, r, rot, (240, 185, 95))
    circ(d, x, y, r * 0.25, (255, 120, 150))


def plate(d, x, y, n):
    ell(d, x, y + 6, 46, 11, (200, 205, 220))
    ell(d, x, y + 4, 44, 9, (252, 252, 255))
    for k in range(n):
        star_cookie(d, x - 24 + k * 16, y - 4 - (k % 2) * 6, 11, 0.3 * k)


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


def on_left(t):
    (x, y), _ = ends(theta(t))
    return x, y - 8


def on_right(t):
    _, (x, y) = ends(theta(t))
    return x, y - 8


def nuno_state(t):
    """x, gy, mood, lean, run, hidden"""
    x, gy, mood, lean, run, hidden = NX, GY, "smile", 0.0, 0.0, False
    if t < 4.6:
        mood = "happy"
        if 0.6 < t < 3.6:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.5)) * 40
    elif t < 13.0:
        mood = "happy" if t > 9.0 else "smile"
    elif t < 14.2:
        x, run, mood = seg(t, 13.0, 14.2, NX, 700), t, "happy"
    elif t < 19.6:
        x, mood, hidden = 700, "happy", True
        lean = 5 * math.sin(t * 2)
    elif t < 20.3:
        x, run, mood = seg(t, 19.6, 20.3, 700, NX), t, "happy"
    elif t < 22.0:
        mood, lean = "smile", -6
    elif t < 23.0:
        mood = "oops"
    elif t < 26.4:
        mood = "happy"
        gy -= hop(t, 23.4, 0.4, 16) + hop(t, 24.0, 0.4, 16)
    elif t < 32.0:
        mood = "oops" if t < 28.0 else "smile"
    elif t < 67.8:
        if 42.0 < t < 46.0 or 57.4 < t < 61.6:
            mood = "sad"
        elif 61.6 < t < 64.6:
            mood = "happy"
    elif t < 68.4:
        x, run, mood = seg(t, 67.8, 68.4, NX, 480), t, "happy"
    elif t < 69.6:
        x, gy = arc_pos(t, 68.4, 69.6, (480, GY), on_left(69.6), 190)
        mood, run = "happy", t
    elif t < 83.8:
        x, gy = on_left(t)
        if t < 71.4:
            mood = "oops"
        elif t < 77.6:
            mood = "sad" if t > 75.8 else "oops"
        else:
            mood = "happy"
    elif t < 84.4:
        x, gy = arc_pos(t, 83.8, 84.4, on_left(83.8), (PX, GY), 60)
        mood = "happy"
    elif t < 128.8:
        x = PX
        if 92.0 < t < 96.0:
            mood = "oops"
        elif 100.0 < t < 106.2:
            mood = "sad"
        elif 112.2 < t < 114.6:
            mood = "happy"
        elif 114.6 < t:
            mood = "happy"
            if t < 116.4:
                gy -= hop(t, 115.6, 0.5, 26)
            elif 120.8 < t:
                gy -= bounce(t, 2.2, 26)
    elif t < 129.8:
        x, mood = seg(t, 128.8, 129.8, PX, 680), "happy"
        gy -= hop(t, 129.3, 1.0, 20)
    elif t < 140.2:
        x, mood = 680, "happy"
        if 136.0 < t < 139.8:
            mood = "closed" if int(t * 3) % 2 else "happy"
    elif t < 141.0:
        x, gy = arc_pos(t, 140.2, 141.0, (680, GY), on_right(141.0), 130)
        mood = "happy"
    else:
        x, gy = on_right(t)
        mood = "happy"
    return x, gy, mood, lean, run, hidden


def lulu_state(t):
    """x, gy, mood, lift, lean, walk"""
    x, gy, mood, lift, lean, walk = LX, GY, "smile", 0.0, 0.0, 0.0
    if t < 6.0:
        mood, lift = "happy", bounce(t + 0.5, 3, 8)
    elif t < 12.6:
        mood = "happy" if t > 9.0 else "smile"
    elif t < 14.6:
        mood = "closed"
    elif t < 18.6:
        lean = 8 * math.sin(t * 1.6)
    elif t < 20.4:
        pass
    elif t < 22.0:
        mood = "oops"
    elif t < 26.4:
        mood = "happy"
    elif t < 86.6:
        if t < 32.6:
            mood = "oops" if t < 28.0 else "smile"
        elif 42.0 < t < 46.0 or 57.4 < t < 61.6:
            mood = "sad"
        elif 61.6 < t < 64.6 or 77.6 < t < 80.0:
            mood = "happy"
        elif 69.6 < t < 71.4:
            mood = "oops"
    elif t < 90.4:
        x, walk = seg(t, 86.6, 90.4, LX, 470), t
    elif t < 90.6:
        x = 470
    elif t < 91.2:
        x, gy = arc_pos(t, 90.6, 91.2, (470, GY), on_left(91.2), 50)
        mood = "happy"
    elif t < 129.6:
        x, gy = on_left(t)
        if t < 96.0:
            mood = "oops"
        elif 98.5 < t < 106.2:
            mood = "sad"
        elif 112.2 < t < 114.4:
            mood = "happy"
        elif 114.4 < t < 114.9:
            mood, lean = "strain", 10
        elif t > 114.9:
            mood = "happy"
    elif t < 130.2:
        x, gy = arc_pos(t, 129.6, 130.2, on_left(129.6), (470, GY), 40)
        mood = "happy"
    elif t < 140.0:
        x, mood = 470, "happy"
        if 136.6 < t < 139.8:
            mood = "closed" if int(t * 3 + 1) % 2 else "happy"
    elif t < 140.6:
        x, gy = arc_pos(t, 140.0, 140.6, (470, GY), on_left(140.6), 50)
        mood = "happy"
    else:
        x, gy = on_left(t)
        mood = "happy"
    return x, gy, mood, lift, lean, walk


def biscuit_state(t):
    """x, gy, mood, kick, visible, carry, run, lean"""
    mood, kick, vis, carry, run, lean = "smile", 0.0, True, False, 0.0, 0.0
    if t < 69.75:
        x, gy = on_right(t)
        if t < 34.0 or 42.0 < t < 50.6 or 57.4 < t < 61.6:
            mood = "sad"
        elif t < 36.6 or 61.6 < t < 64.6:
            mood = "happy"
        if 55.0 < t < 57.2:
            mood, kick = "strain", 0.4
    elif t < 70.95:
        x, gy = arc_pos(t, 69.75, 70.95, on_right(69.75), (MUDX, MUDY + 6), 240)
        mood, kick = "happy", 1.0
    elif t < 84.4:
        x, gy = MUDX, MUDY + 6
        mood = "oops" if t < 72.0 else ("smile" if t < 77.4 else "happy")
        lean = 6 * math.sin(t * 5) if 77.4 < t < 80.0 else 0.0
    elif t < 85.2:
        x, gy = arc_pos(t, 84.4, 85.2, (MUDX, MUDY + 6), on_right(85.2), 80)
        mood = "happy"
    elif t < 128.0:
        x, gy = on_right(t)
        mood = "happy"
        if 92.0 < t < 106.2:
            mood, kick = ("sad" if 99.0 < t else "oops"), 1.0
        elif 106.2 < t < 111.0:
            mood = "smile"
        elif 119.4 < t < 119.8:
            mood = "strain"
    elif t < 128.6:
        x, gy = arc_pos(t, 128.0, 128.6, on_right(128.0), (1040, GY), 50)
        mood = "happy"
    elif t < 130.0:
        x, gy, run, mood = seg(t, 128.6, 130.0, 1040, DOORX), GY, t, "happy"
    elif t < 131.2:
        x, gy, vis = DOORX, GY, False
    elif t < 133.0:
        x, gy, run, mood, carry = seg(t, 131.2, 133.0, DOORX, 900), GY, t, "happy", True
    elif t < 140.4:
        x, gy, mood, carry = 900, GY, "happy", t < 140.2
        if 136.0 < t < 139.8:
            mood = "closed" if int(t * 3 + 0.5) % 2 else "happy"
    elif t < 141.2:
        x, gy = arc_pos(t, 140.4, 141.2, (900, GY), (PX, PY - 12), 110)
        mood = "happy"
    else:
        x, gy, mood = PX, PY - 12 - dance(t, 0.2, 10), "happy"
    return x, gy, mood, kick, vis, carry, run, lean


HOVER = lambda t: (700 + 30 * math.sin(t * 1.2), 260 + 14 * math.sin(t * 2.6))
HIGH = lambda t: (770 + 20 * math.sin(t * 1.4), 205 + 10 * math.sin(t * 2.8))


def flutter_state(t):
    """(x, y, wing_speed) ou None"""
    if t < 23.4:
        return None
    if t < 24.6:
        return toward(t, 23.4, 24.6, (1360, 200), HOVER(24.6), 30) + (16,)
    if t < 52.0:
        return HOVER(t) + (14,)
    perch = (on_left(53.6)[0], on_left(53.6)[1] - 30)
    if t < 53.6:
        return toward(t, 52.0, 53.6, HOVER(52.0), perch) + (16,)
    if t < 64.0:
        if 55.0 < t < 57.2:
            return perch[0], perch[1] - 4 * abs(math.sin(t * 9)), 32
        return perch + (4,)
    if t < 65.4:
        return toward(t, 64.0, 65.4, perch, HOVER(65.4)) + (16,)
    if t < 105.8:
        return HOVER(t) + (14,)
    if t < 106.6:
        return toward(t, 105.8, 106.6, HOVER(105.8), HIGH(106.6)) + (18,)
    if t < 128.0:
        return HIGH(t) + (14,)
    if t < 141.0:
        a = (t - 128.0) * 0.9
        tx, ty = 620 + 160 * math.sin(a), 250 + 30 * math.sin(a * 2)
        g = ease((t - 128.0) / 1.2)
        return lerp(HIGH(128.0)[0], tx, g), lerp(HIGH(128.0)[1], ty, g), 15
    a = (t - 141.0) * 1.3
    return 770 + 200 * math.sin(a), 230 + 40 * math.sin(a * 2), 17


# ---------------------------------------------------------------- les biscuits étoiles
def mouths(t, tops):
    return {"nuno": (tops["nuno"][0], tops["nuno"][1] + 96),
            "lulu": (tops["lulu"][0] + 4, tops["lulu"][1] + 66),
            "flutter": (tops["flutter"][0] + 18, tops["flutter"][1] + 32) if "flutter" in tops else None,
            "biscuit": (tops["biscuit"][0], tops["biscuit"][1] + 78)}


COOKIES = [("nuno", 134.0), ("lulu", 134.6), ("flutter", 135.2), ("biscuit", 135.8)]


def cookies_left(t):
    return 4 - sum(1 for _, t0 in COOKIES if t >= t0)


def draw_cookies(d, t, tops):
    if not 134.0 <= t < 140.0:
        return
    m = mouths(t, tops)
    src = (tops["biscuit"][0], tops["biscuit"][1] + 112)
    for i, (who, t0) in enumerate(COOKIES):
        if t < t0 or m.get(who) is None:
            continue
        tgt = m[who]
        if t < t0 + 0.6:
            x, y = arc_pos(t, t0, t0 + 0.6, src, tgt, 90)
            star_cookie(d, x, y, 11, t * 6)
            continue
        bites = int(clamp01((t - 136.4 - i * 0.2) / 3.0) * 4)
        r = 11 * (1 - bites / 4)
        if r > 1:
            star_cookie(d, tgt[0], tgt[1], r, 0.3)
        if 136.4 < t < 139.6 and (t * 3 + i) % 1 < 0.3:            # miettes
            for k in range(3):
                circ(d, tgt[0] - 10 + 10 * k, tgt[1] + 14 + 6 * ((t * 3) % 1), 2.5, (220, 160, 80))


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = BACK.copy()
    d = ImageDraw.Draw(img)
    for bx, y, k, sp in [(420, 140, 0.8, 6), (900, 80, 0.7, 9), (1250, 190, 0.75, 7)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, k, (252, 252, 255))
    sun(d, t)
    smoke(d, t)
    if 130.0 < t < 131.4:                                       # la porte ouverte
        d.rectangle([P(DOORX - 26), P(544), P(DOORX + 26), P(614)], fill=(90, 60, 40))
        d.pieslice([P(DOORX - 26), P(518), P(DOORX + 26), P(570)], 180, 360, fill=(90, 60, 40))
    img = Image.blend(img, FOG, fog_a(t))
    d = ImageDraw.Draw(img)

    th = theta(t)
    seesaw(d, th, t)
    tops = {}
    nx, ngy, nmood, nlean, nrun, nhidden = nuno_state(t)
    lx, lgy, lmood, llift, llean, lwalk = lulu_state(t)
    bx, bgy, bmood, bkick, bvis, bcarry, brun, blean = biscuit_state(t)

    if 140.2 <= t:
        plate(d, 900, 650, cookies_left(t))
    if bvis:
        tops["biscuit"] = pig(d, bx, bgy, t, bmood, talking("biscuit", t), bkick, t > 70.95, blean, brun, bcarry)
        if MUDX - 95 < bx < MUDX + 95 and bgy > GY + 10:       # la boue devant ses pattes
            ell(d, MUDX, MUDY + 8, 92, 15, fogged(MUDD, t))
            ell(d, MUDX, MUDY + 6, 86, 12, fogged(MUD, t))
            for k in range(3):
                g = (t * 0.7 + k / 3) % 1
                circ(d, MUDX - 60 + 60 * k, MUDY + 4 - 4 * g, 5 * (1 - g) + 1, fogged(MUDL, t))
    else:
        tops["biscuit"] = (DOORX, 430)
    if nhidden:
        tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    lay = fog_layer(t)
    if lay is not None:
        img.paste(lay, (0, 0), lay)
        d = ImageDraw.Draw(img)

    tops["lulu"] = lamb(d, lx, lgy - llift * 0, t, lmood, talking("lulu", t), False, llift, lwalk, llean)
    if not nhidden:
        tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if 13.0 < t < 14.2 or 67.8 < t < 68.4:                     # traits de vitesse
        for k in range(3):
            y = 560 + k * 30
            d.line([P(nx - 70 - 40 * k), P(y), P(nx - 130 - 40 * k), P(y)], fill=(255, 255, 255), width=P(4))

    # ---------------- Flutter
    fp = flutter_state(t)
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
    draw_cookies(d, t, tops)

    # ---------------- effets
    if 69.55 < t < 70.6:
        lx_, ly_ = on_left(69.6)
        splash_stars(d, lx_, ly_ - 20, (t - 69.55) / 1.05, 8, 40)
    if 70.9 < t < 71.9:                                         # splotch ! la boue gicle
        g = (t - 70.9) / 1.0
        for k in range(12):
            a = math.pi + k * math.pi / 11
            rr = 40 + 120 * g
            circ(d, MUDX + rr * math.cos(a), MUDY - 10 + rr * math.sin(a) * 0.8 + 150 * g * g, 9 * (1 - g) + 2,
                 MUD if k % 2 else MUDL)
    if 106.0 < t < 107.2:
        f = tops.get("flutter")
        if f:
            splash_stars(d, f[0], f[1] + 40, (t - 106.0) / 1.2, 8, 30)
    if 115.6 < t < 116.6:
        splash_stars(d, tops["lulu"][0], tops["lulu"][1] + 20, (t - 115.6) / 1.0, 8, 40)
    if 120.6 < t < 121.6:
        splash_stars(d, tops["biscuit"][0], tops["biscuit"][1] + 20, (t - 120.6) / 1.0, 8, 40)
    if 126.8 < t < 128.4:
        splash_stars(d, PX, 400, (t - 126.8) / 1.6, 12, 80)
    if 131.4 < t < 132.6:
        splash_stars(d, tops["biscuit"][0], tops["biscuit"][1] + 110, (t - 131.4) / 1.2, 8, 40)
    if t > 141.2:                                              # fête : confettis et feuilles
        for i in range(24):
            r = random.Random(i * 13 + 5)
            x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.5 + i)) % 1280
            y = (r.uniform(-100, 600) + (t - 141.2) * r.uniform(60, 110)) % 700 - 40
            if i % 3 == 0:
                ell(d, x, y, 8, 5, [(240, 150, 60), (250, 200, 70), (225, 110, 60)][i % 3])
            else:
                star(d, x, y, r.uniform(6, 9), t * 2 + i,
                     [(255, 120, 170), (255, 220, 60), (120, 190, 255), (170, 230, 140)][i % 4])

    ANCHORS.clear()
    for k in ("nuno", "lulu", "biscuit", "flutter"):
        if k in tops:
            ANCHORS[k] = tops[k]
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
