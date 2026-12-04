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

# ---------------------------------------------------------------- monde : la forêt de sapins, un soir d'hiver
LX0, NX0, NX1, LX1, BX0 = 200, 400, 480, 300, 640   # places de Lulu, Nuno, Bruno
TX, TIPY = 900, 205                                  # le grand sapin : centre, pointe (où va l'étoile)
PILEX = 745                                          # le tas de neige
TWX = 700                                            # la tour : Bruno ici, Lulu sur ses pattes levées
LULU_TOP_GY = 450                                    # pieds de Lulu dans la tour
NTX, NT_GY = 668, 368                                # Nuno en haut de la tour
BARNX = 1185
SN, SN2, SNS = (248, 250, 255), (226, 234, 250), (200, 212, 238)


def sky_grad(d, top, bot):
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 9) / 8
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))


def mountains(d):
    for row, (col, base) in enumerate([((120, 110, 175), 560), ((150, 135, 195), 575)]):
        peaks = [(80, 300), (390, 275), (720, 310), (1010, 265), (1260, 320)] if row == 0 else \
                [(230, 390), (560, 380), (870, 395), (1150, 385)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            k = 0.4
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=(245, 235, 250))
            for j in range(-2, 3):
                circ(d, px + j * wv * k * 0.4, py + (base - py) * k, wv * k * 0.2, (245, 235, 250))


def snowy_pine(d, x, y, h, col=(45, 105, 90)):
    d.rectangle([P(x - 6), P(y - 14), P(x + 6), P(y)], fill=(110, 78, 55))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (70, 140, 110), k * 0.25))
        d.polygon([(P(x - w * 0.22), P(y0 - h * 0.25)), (P(x + w * 0.22), P(y0 - h * 0.25)), (P(x), P(y0 - h * 0.45))],
                  fill=SN)
        ell(d, x, y0 - 2, w / 2, 5, SN2)


def barn(d):
    x0, x1, top = BARNX - 70, BARNX + 70, 520
    d.rectangle([P(x0), P(top), P(x1), P(600)], fill=(200, 60, 60))
    d.polygon([(P(x0 - 12), P(top)), (P(x1 + 12), P(top)), (P(BARNX), P(top - 55))], fill=(150, 45, 50))
    d.polygon([(P(x0 - 16), P(top + 4)), (P(BARNX), P(top - 60)), (P(x1 + 16), P(top + 4)),
               (P(x1 + 4), P(top - 4)), (P(BARNX), P(top - 48)), (P(x0 - 4), P(top - 4))], fill=SN)
    d.rectangle([P(BARNX - 26), P(555), P(BARNX + 26), P(600)], fill=(240, 235, 225))
    d.line([P(BARNX - 26), P(555), P(BARNX + 26), P(600)], fill=(200, 60, 60), width=P(4))
    d.line([P(BARNX + 26), P(555), P(BARNX - 26), P(600)], fill=(200, 60, 60), width=P(4))
    d.rectangle([P(BARNX - 14), P(top - 14), P(BARNX + 14), P(top + 14)], fill=(255, 225, 120))   # fenêtre éclairée


def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky_grad(d, (55, 65, 145), (250, 175, 165))
    rng = random.Random(3)
    for _ in range(30):                                   # premières étoiles
        x, y = rng.uniform(0, 1280), rng.uniform(10, 230)
        circ(d, x, y, rng.uniform(1.5, 3), (255, 250, 220))
    # petite lune en croissant
    circ(d, 1120, 100, 36, (255, 245, 200))
    circ(d, 1136, 90, 32, lerpc((55, 65, 145), (250, 175, 165), 1 / 8))
    mountains(d)
    for cx, cy, rx, ry, c in [(150, 610, 330, 80, SN2), (640, 615, 360, 70, (235, 240, 252)),
                              (1120, 610, 330, 85, SN2)]:
        ell(d, cx, cy, rx, ry, c)
    for x, hh in [(40, 120), (120, 150), (300, 110), (470, 140), (560, 105), (1060, 120)]:
        snowy_pine(d, x, 598, hh)
    barn(d)
    d.rectangle([0, P(588), int(W * S), int(H * S)], fill=SN2)
    for i in range(4):
        d.rectangle([0, P(606 + i * 28), int(W * S), int(H * S)], fill=lerpc((232, 238, 252), SN, i / 3))
    for _ in range(40):                                   # petites ombres bleues dans la neige
        x, y = rng.uniform(0, 1280), rng.uniform(605, 715)
        ell(d, x, y, rng.uniform(14, 30), 3, SNS)
    for x in (60, 1240):                                  # deux petits sapins devant, sur les côtés
        snowy_pine(d, x, 700, 150)
    return img


BACK = make_back()


def snowfall(d, t, n=60, k=1.0):
    for i in range(n):
        r = random.Random(i * 13 + 5)
        sp = r.uniform(25, 55)
        x = (r.uniform(0, 1300) + 25 * math.sin(t * 0.8 + i)) % 1300 - 10
        y = (r.uniform(0, 760) + t * sp) % 760 - 30
        circ(d, x, y, r.uniform(2.5, 5) * k, (255, 255, 255))


# ---------------------------------------------------------------- le grand sapin
TIERS = [(650 - 40, 190), (520, 160), (430, 125), (345, 90), (270, 55)]     # (bas du étage, demi-largeur)
LIGHTS = []
_r = random.Random(11)
for _i, (_yb, _hw) in enumerate(TIERS):
    for _j in range(3 + (4 - _i)):
        _u = (_j + 0.5) / (3 + (4 - _i))
        LIGHTS.append((TX + (_u * 2 - 1) * _hw * 0.78, _yb - 12 - _r.uniform(0, 30) * (1 - abs(_u * 2 - 1)), _i))
LCOLS = [(255, 90, 110), (255, 210, 60), (90, 170, 255), (130, 230, 130), (220, 130, 255)]


def tree_shake(t):
    if 95.6 < t < 96.9:
        return 9 * math.sin((t - 95.6) * 30) * math.sin(math.pi * (t - 95.6) / 1.3)
    return 0.0


def big_tree(d, t, lit):
    sh = tree_shake(t)
    d.rectangle([P(TX - 22), P(590), P(TX + 22), P(652)], fill=(115, 80, 55))
    d.rectangle([P(TX - 22), P(590), P(TX - 10), P(652)], fill=(95, 65, 45))
    tops = [TIPY + 10, 270, 345, 430, 520]
    for i, (yb, hw) in enumerate(TIERS):
        top = [500, 405, 320, 250, TIPY][i]
        k = 1 - i / 6
        s = sh * (i + 1) / 5
        d.polygon([(P(TX - hw + s), P(yb)), (P(TX + hw + s), P(yb)), (P(TX + s * 1.2), P(top))],
                  fill=lerpc((40, 110, 80), (60, 140, 100), i / 4))
        d.polygon([(P(TX - hw + s), P(yb)), (P(TX + s), P(yb)), (P(TX + s * 1.2), P(top))],
                  fill=lerpc((35, 95, 72), (52, 125, 90), i / 4))
        # neige sur le bord de l'étage (elle tombe sur Bruno !)
        if not (i >= 2 and t > 96.6):
            for j in range(-3, 4):
                circ(d, TX + s + j * hw / 3.6, yb - 4 + abs(j) * 2, hw / 9 + 3, SN)
    if t <= 96.6 or True:
        circ(d, TX + sh * 1.2, TIPY + 22, 10, SN)
    for i, (x, y, tier) in enumerate(LIGHTS):
        s = sh * (tier + 1) / 5
        col = LCOLS[i % 5]
        on = lit(t, y)
        if on > 0:
            tw = 0.6 + 0.4 * math.sin(t * 5 + i * 1.7)
            circ(d, x + s, y, 10 * on * tw, lerpc((255, 255, 255), col, 0.4))
            circ(d, x + s, y, 6, col)
            circ(d, x + s - 2, y - 2, 2, (255, 255, 255))
        else:
            circ(d, x + s, y, 5, lerpc(col, (40, 70, 70), 0.6))


def lights_on(t, y):
    """Les lumières s'allument du haut vers le bas à partir de 133.4 s."""
    if t < 133.4:
        return 0.0
    return clamp01((t - 133.4 - (y - 200) / 450 * 1.2) / 0.3)


def gold_star(d, x, y, r, rot=0.0, glow=0.0, t=0.0):
    if glow > 0:
        for k in range(12):
            a = k * math.pi / 6 + t * 0.6
            l0, l1 = r + 8, r + 8 + (26 + 10 * math.sin(t * 4 + k)) * glow
            d.line([P(x + l0 * math.cos(a)), P(y + l0 * math.sin(a)), P(x + l1 * math.cos(a)),
                    P(y + l1 * math.sin(a))], fill=(255, 240, 150), width=P(5))
        circ(d, x, y, r * (1 + 0.35 * glow), (255, 245, 180))
    star(d, x, y, r + 3, rot, (220, 150, 30))
    star(d, x, y, r, rot, (255, 210, 50))
    star(d, x - r * 0.12, y - r * 0.12, r * 0.45, rot, (255, 240, 150))


def snow_pile(d, front=False):
    c = SN if front else (240, 244, 255)
    for dx, dy, r in [(-60, 0, 38), (-20, -18, 46), (30, -12, 44), (68, 2, 34)]:
        circ(d, PILEX + dx, 650 + dy + (14 if front else 0), r, c)
    ell(d, PILEX, 664, 108, 32, c)
    if not front:
        for dx in (-40, 10, 50):
            ell(d, PILEX + dx, 640, 12, 3, SNS)


def snow_hat(d, top, k=1.0):
    x, y = top[0], top[1] + 34
    for dx, dy, r in [(-22, 4, 16), (0, -6, 20), (22, 4, 16)]:
        circ(d, x + dx * k, y + dy * k, r * k, SN)
    ell(d, x, y + 10 * k, 34 * k, 10 * k, SN)


def snow_puff(d, x, y, g, n=10, spread=110):
    if not (0 <= g <= 1):
        return
    for i in range(n):
        a = math.pi * (0.05 + 0.9 * i / (n - 1))
        r = 30 + spread * g
        circ(d, x - r * math.cos(a), y - r * math.sin(a) * 0.9 + 100 * g * g, 12 * (1 - g) + 3, SN)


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
        x = 640 + rad * math.cos(ang) * 1.2
        y = 300 + rad * 0.5 * math.sin(ang) - 60
        if i % 3 == 0:
            star(d, x, y, 9, a * 3 + i, cols[i % 6])
        else:
            ell(d, x, y, 7 * abs(math.cos(a * 4 + i)) + 2, 5, cols[i % 6])


def scarf(d, x, y, k=1.3):
    """Petite écharpe bleue de Flutter (comme dans l'épisode de la colline enneigée)."""
    d.rounded_rectangle([P(x - 9 * k), P(y - 13 * k), P(x + 9 * k), P(y - 8 * k)], radius=P(2 * k),
                        fill=(80, 150, 240))
    d.polygon([(P(x + 3 * k), P(y - 9 * k)), (P(x + 9 * k), P(y - 9 * k)), (P(x + 12 * k), P(y + 2 * k)),
               (P(x + 6 * k), P(y + 3 * k))], fill=(80, 150, 240))


# ---------------------------------------------------------------- l'invité : Bruno l'ourson
BR, BRD, BRL = (160, 108, 66), (125, 82, 50), (232, 196, 150)
HAT, HATW = (225, 60, 70), (255, 250, 245)


def bear(d, x, fy, t, mood="smile", talk=0.0, walk=0.0, arms="down", snow=0.0, sit=False, wig=0.0):
    """Bruno le petit ourson brun (de face), bonnet rouge à pompon blanc. Renvoie (haut de tête, mains)."""
    x += wig
    # pattes
    for sx in (-1, 1):
        lift = max(0, math.sin(walk * 12 + (0 if sx < 0 else math.pi))) * 8 if walk else 0
        if sit:
            ell(d, x + sx * 34, fy - 12, 22, 14, BRD)
            ell(d, x + sx * 40, fy - 12, 10, 9, BRL)
        else:
            d.rounded_rectangle([P(x + sx * 22 - 15), P(fy - 44 - lift), P(x + sx * 22 + 15), P(fy - lift)],
                                radius=P(10), fill=BRD)
            ell(d, x + sx * 22, fy - 6 - lift, 17, 8, BRD)
    by = fy - 72 + (14 if sit else 0)
    ell(d, x, by, 50, 52, BRD)
    ell(d, x, by - 1, 47, 49, BR)
    ell(d, x, by + 8, 30, 34, BRL)
    hx, hy = x, by - 82
    # bras
    hands = []
    for sx in (-1, 1):
        sh = (x + sx * 40, by - 28)
        if arms == "up":
            hd = (x + sx * 34, fy - 202)
        elif arms == "climb":
            ph = math.sin(t * 7 + (0 if sx < 0 else math.pi))
            hd = (x + sx * 36, by - 80 + 22 * ph)
        elif arms == "hold":
            hd = (x + sx * 20, by + 4)
        elif arms == "cheer":
            hd = (x + sx * 70, by - 90 + 8 * math.sin(t * 8 + sx))
        else:
            hd = (x + sx * 50, by + 18)
        d.line([P(sh[0]), P(sh[1]), P(hd[0]), P(hd[1])], fill=BRD, width=P(24))
        d.line([P(sh[0]), P(sh[1]), P(hd[0]), P(hd[1])], fill=BR, width=P(18))
        circ(d, hd[0], hd[1], 13, BR)
        hands.append(hd)
    # oreilles
    for sx in (-1, 1):
        circ(d, hx + sx * 36, hy - 30, 17, BRD)
        circ(d, hx + sx * 36, hy - 30, 9, BRL)
    circ(d, hx, hy, 45, BRD)
    circ(d, hx, hy - 1, 42, BR)
    # bonnet rouge, bande blanche, pompon
    d.chord([P(hx - 40), P(hy - 54), P(hx + 40), P(hy + 18)], 180, 360, fill=HAT)
    for k in range(4):
        d.line([P(hx - 24 + k * 16), P(hy - 46 + abs(k - 1.5) * 4), P(hx - 24 + k * 16), P(hy - 22)],
               fill=(200, 45, 55), width=P(3))
    d.rounded_rectangle([P(hx - 43), P(hy - 24), P(hx + 43), P(hy - 12)], radius=P(5), fill=HATW)
    circ(d, hx, hy - 58, 12, HATW)
    ell(d, hx, hy + 16, 22, 16, BRL)
    ell(d, hx, hy + 7, 8, 6, (70, 45, 35))
    eyes(d, hx, hy - 4, 17, 7, mood, t, 0.7)
    mouth(d, hx, hy + 20, mood, talk, 7)
    circ(d, hx - 30, hy + 10, 6, (240, 140, 140))
    circ(d, hx + 30, hy + 10, 6, (240, 140, 140))
    if snow > 0.02:
        k = snow
        for dx, dy, r in [(-20, -60, 16), (6, -68, 18), (26, -58, 14)]:
            circ(d, hx + dx, hy + dy, r * k, SN)
        for sx in (-1, 1):
            circ(d, x + sx * 42, by - 40, 15 * k, SN)
            circ(d, x + sx * 26, by - 48, 12 * k, SN)
        circ(d, hx - 28, hy - 22, 10 * k, SN)
    return (hx, hy - 70), hands


# ---------------------------------------------------------------- états des personnages
def arc_pos(t, t0, t1, a, b, h):
    g = clamp01((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) - h * math.sin(math.pi * g)


def nuno_state(t):
    """nx, gy, mood, lean, run, inpile, snowhat"""
    nx, gy, mood, lean, run, pile, hat = NX0, GY, "happy", 0.0, 0.0, False, False
    if t < 4.6:
        if 0.6 < t < 3.6:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.5)) * 40
    elif t < 11.8:
        mood = "happy"
        if 8.6 < t < 10.2:
            gy -= bounce(t, 6, 12)
    elif t < 19.6:
        hat = True
        mood = "oops" if t < 12.4 else "happy"
    elif t < 20.4:                                       # il s'ébroue
        lean, mood = 12 * math.sin(t * 30), "closed"
    elif t < 51.8:
        mood = "smile"
        if 46.2 < t < 51.8:
            mood = "sad"
    elif t < 53.8:
        mood = "happy"
        gy -= bounce(t, 7, 10)
    elif t < 54.8:
        nx, run, mood = lerp(NX0, 640, ease((t - 53.8) / 1.0)), t, "happy"
    elif t < 55.6:
        nx, gy = arc_pos(t, 54.8, 55.6, (640, GY), (660, GY), 40)
    elif t < 57.4:                                       # le grand saut... raté !
        nx, gy = arc_pos(t, 55.6, 57.4, (660, GY), (PILEX, 690), 250)
        mood = "happy" if t < 56.5 else "oops"
        lean = 14 * clamp01((t - 55.6) / 0.6)
    elif t < 67.8:
        nx, gy, pile, hat = PILEX, 690, True, True
        mood = "dizzy" if t < 59.6 else ("oops" if t < 63.6 else "happy")
    elif t < 68.8:
        nx, gy = arc_pos(t, 67.8, 68.8, (PILEX, 690), (NX1, GY), 190)
        hat = True
    elif t < 69.6:
        nx, lean, mood = NX1, 12 * math.sin(t * 30), "closed"
    elif t < 113.4:
        nx, mood = NX1, "happy"
        if 80.4 < t < 82.0:
            mood = "oops"
        if 86.0 < t < 88.0:
            mood = "smile"
        if 98.8 < t < 105.4:
            mood = "sad"
        if 109.4 < t < 111.0:
            gy -= bounce(t, 7, 10)
    elif t < 114.4:
        nx, run, mood = lerp(NX1, 590, ease((t - 113.4) / 1.0)), t, "happy"
    elif t < 115.2:
        nx, gy = arc_pos(t, 114.4, 115.2, (590, GY), (NTX, NT_GY), 90)
    elif t < 124.0:
        nx, gy, mood = NTX, NT_GY, "smile" if t < 118.8 else "happy"
        lean = 5 * math.sin(t * 2)
    elif t < 124.6:                                      # hop ! l'étoile sur la pointe
        nx, gy = arc_pos(t, 124.0, 124.6, (NTX, NT_GY), (NTX + 190, NT_GY - 50), 70)
        lean, mood = 40 * ease((t - 124.0) / 0.5), "happy"
    elif t < 125.2:
        nx, gy = arc_pos(t, 124.6, 125.2, (NTX + 190, NT_GY - 50), (NTX, NT_GY), 50)
        lean, mood = 40 * (1 - ease((t - 124.6) / 0.6)), "happy"
    elif t < 126.0:
        nx, gy, mood = NTX, NT_GY, "happy"
    elif t < 126.8:
        nx, gy = arc_pos(t, 126.0, 126.8, (NTX, NT_GY), (520, GY), 60)
    else:
        nx, mood = 520, "happy"
        if 127.4 < t < 129.0 or t > 141.4:
            gy -= bounce(t, 6, 16)
        if t > 141.4:
            lean = 8 * math.sin(t * 3)
    return nx, gy, mood, lean, run, pile, hat


def lulu_state(t):
    """lx, gy, mood, lift, walk"""
    lx, gy, mood, lift, walk = LX0, GY, "happy", 0.0, 0.0
    if t < 5.0:
        lift = bounce(t + 0.5, 3, 8)
    elif t < 11.8:
        mood = "happy"
        if 10.6 < t < 11.2:
            lift = 14 * math.sin(math.pi * (t - 10.6) / 0.6)
    elif t < 24.0:
        mood = "happy"
        if 18.4 < t < 20.2:
            lift = bounce(t, 6, 10)
    elif t < 46.2:
        mood = "smile"
    elif t < 52.0:
        mood = "sad"
    elif t < 57.4:
        mood = "smile"
    elif t < 60.0:
        mood = "oops"
    elif t < 70.0:
        mood = "happy"
    elif t < 71.4:
        lx, walk = lerp(LX0, LX1, ease((t - 70.0) / 1.4)), t
    elif t < 80.4:
        lx, mood = LX1, "happy"
        if 76.2 < t < 77.0:
            lift = -6 * ease((t - 76.2) / 0.8)
        elif 77.0 < t < 77.6:
            lift = 22 * math.sin(math.pi * (t - 77.0) / 0.6)
    elif t < 88.0:
        lx, mood = LX1, "oops" if t < 87.6 else "smile"
    elif t < 98.8:
        lx, mood = LX1, "smile"
    elif t < 105.4:
        lx, mood = LX1, "sad"
    elif t < 112.4:
        lx, mood = LX1, "happy"
        if 109.4 < t < 110.8:
            lift = bounce(t, 7, 12)
    elif t < 113.6:                                      # hop ! sur les pattes de Bruno
        lx, gy = arc_pos(t, 112.4, 113.6, (LX1, GY), (TWX, LULU_TOP_GY), 140)
    elif t < 126.6:
        lx, gy, mood = TWX, LULU_TOP_GY, "smile" if t < 115.4 else "happy"
    elif t < 127.4:
        lx, gy = arc_pos(t, 126.6, 127.4, (TWX, LULU_TOP_GY), (320, GY), 50)
    else:
        lx, mood = 320, "happy"
        if 127.4 < t < 128.8 or t > 141.4:
            lift = bounce(t + 0.3, 6, 14)
    return lx, gy, mood, lift, walk


def bruno_state(t):
    """bx, fy, mood, walk, arms, snow, sit, wig, lift"""
    bx, fy, mood, walk, arms, snow, sit, wig, lift = BX0, GY, "smile", 0.0, "hold", 0.0, False, 0.0, 0.0
    if t < 24.4:
        return 1420, GY, "sad", 0.0, "hold", 0.0, False, 0.0, 0.0
    if t < 28.6:
        bx, walk, mood = lerp(1420, BX0, ease((t - 24.4) / 4.2)), t, "sad"
    elif t < 35.6:
        mood = "sad"
    elif t < 39.2:
        mood = "smile"
    elif t < 52.0:
        mood = "smile" if t < 43.8 else "sad"
    elif t < 57.4:
        mood = "smile"
        arms = "down" if 53.4 < t < 56.8 else "hold"
    elif t < 63.8:
        mood = "oops"
    elif t < 68.2:
        mood = "happy"
    elif t < 72.8:
        mood = "smile"
        if t > 72.0:
            arms = "down"
    elif t < 88.0:
        arms = "down"
        mood = "happy" if 80.4 < t < 86.4 else "smile"
    elif t < 88.6:
        mood = "happy"
    elif t < 89.8:
        bx, walk, mood = lerp(BX0, TX, ease((t - 88.6) / 1.2)), t, "happy"
    elif t < 95.6:                                       # il grimpe, patte après patte
        bx, arms, mood = TX, "climb", "strain"
        fy = GY - 175 * ease((t - 89.8) / 5.8)
    elif t < 96.8:
        bx, fy, arms, mood = TX, GY - 175, "climb", "oops"
    elif t < 97.2:
        bx, fy, arms, mood, snow = TX, GY - 175, "up", "oops", clamp01((t - 96.8) / 0.3)
    elif t < 98.2:                                       # il glisse en bas, plein de neige
        bx, arms, mood, snow = TX, "up", "dizzy", 1.0
        fy = lerp(GY - 175, GY, ease((t - 97.2) / 1.0))
    elif t < 105.4:
        bx, snow, sit, mood = TX, 1.0, True, "sad" if t > 98.8 else "dizzy"
    elif t < 111.6:
        bx, snow, sit, mood = TX, 1.0, True, "happy"
    elif t < 112.6:                                      # il s'ébroue et vient faire la tour
        g = ease((t - 111.6) / 1.0)
        bx, snow, mood, walk = lerp(TX, TWX, g), 1 - g, "happy", t
        wig = 6 * math.sin(t * 30)
        arms = "down"
    elif t < 127.0:
        bx, arms = TWX, "up"
        mood = "strain" if 113.4 < t < 115.8 else "happy"
    else:
        bx, mood, arms = TWX, "happy", "down"
        if 127.4 < t < 129.0:
            arms = "cheer"
            lift = bounce(t + 0.2, 6, 12)
        if t > 141.4:
            arms = "cheer"
            lift = bounce(t + 0.6, 6, 14)
    return bx, fy, mood, walk, arms, snow, sit, wig, lift


def flutter_state(t):
    hover = (560 + 40 * math.sin(t * 1.2), 300 + 15 * math.sin(t * 2.6))
    if t < 20.4:
        return None
    if t < 22.4:
        g = ease((t - 20.4) / 2.0)
        return lerp(-60, hover[0], g), lerp(220, hover[1], g) + 30 * math.sin(g * 7)
    if t < 112.0:
        return hover
    tip = (1015 + 15 * math.sin(t * 2), 250 + 12 * math.sin(t * 3))
    if t < 113.4:
        g = ease((t - 112.0) / 1.4)
        return lerp(hover[0], tip[0], g), lerp(hover[1], tip[1], g)
    if t < 141.4:
        return tip
    a = (t - 141.4) * 1.1
    g = ease((t - 141.4) / 1.5)
    return lerp(tip[0], 640 + 300 * math.sin(a), g), lerp(tip[1], 270 + 50 * math.sin(2 * a), g)


def star_pos(t, P_):
    """Où est l'étoile ? P_ = positions utiles (fonctions du temps déjà calculées)."""
    def tr(t0, t1, a, b, h=70):
        g = ease((t - t0) / (t1 - t0))
        return lerp(a[0], b[0], g), lerp(a[1], b[1], g) - h * math.sin(math.pi * g)
    bru, mouth_n, horn, lhead = P_["bruno"], P_["nmouth"], P_["horn"], P_["lhead"]
    tip = (TX, TIPY - 14)
    if t < 52.6:
        return bru, 22
    if t < 53.4:
        return tr(52.6, 53.4, bru, mouth_n), 22
    if t < 56.6:
        return mouth_n, 20
    if t < 57.8:
        return tr(56.6, 57.8, P_["drop"], bru, 30), 22
    if t < 72.0:
        return bru, 22
    if t < 72.8:
        return tr(72.0, 72.8, bru, lhead, 80), 22
    if t < 77.0:
        return lhead, 22
    if t < 78.4:
        return tr(77.0, 78.4, (lhead[0], lhead[1]), (800, 262), 120), 24
    if t < 79.4:
        return tr(78.4, 79.4, (800, 262), (650, 320), 50), 24
    if t < 80.4:
        return tr(79.4, 80.4, (650, 320), horn, 60), 22
    if t < 88.0:
        return horn, 18
    if t < 88.8:
        return tr(88.0, 88.8, horn, bru, 60), 22
    if t < 111.6:
        return bru, 22
    if t < 112.4:
        return tr(111.6, 112.4, bru, mouth_n, 80), 20
    if t < 124.4:
        return mouth_n, 20
    if t < 124.8:
        return tr(124.4, 124.8, mouth_n, tip, 10), lerp(20, 26, (t - 124.4) / 0.4)
    return tip, 26


def scene(t, with_sun=True):
    img = BACK.copy()
    d = ImageDraw.Draw(img)
    for base, y, k, sp in [(300, 170, 0.7, 10), (1100, 250, 0.6, 14)]:
        x = (base + t * sp) % 1700 - 200
        for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
            circ(d, x + dx * k, y + dy * k, r * k, (235, 200, 220))
        d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k),
                            fill=(235, 200, 220))
    snow_pile(d)
    big_tree(d, t, lights_on)

    nx, ngy, nmood, nlean, nrun, npile, nhat = nuno_state(t)
    lx, lgy, lmood, llift, lwalk = lulu_state(t)
    bx, bfy, bmood, bwalk, barms, bsnow, bsit, bwig, blift = bruno_state(t)

    # ---------------- Bruno (derrière Lulu quand il la porte)
    btop, hands = bear(d, bx, bfy - blift, t, bmood, talking("bruno", t), bwalk, barms, bsnow, bsit, bwig)

    # ---------------- Lulu
    ltop = lamb(d, lx, lgy - (bounce(t, 9, 4) if lwalk else 0), t, lmood, talking("lulu", t), False, llift,
                lwalk, 15.0 if (lgy < GY - 100 and t > 113.6) else 0.0)
    if barms == "up" and lgy < GY - 100:                  # les pattes de Bruno par-dessus les sabots de Lulu
        for hd in hands:
            circ(d, hd[0], hd[1], 13, BR)

    # ---------------- Nuno
    ntop = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if npile:
        snow_pile(d, True)
    if nhat:
        snow_hat(d, ntop)
    if 57.4 < t < 58.6:
        snow_puff(d, PILEX, 640, (t - 57.4) / 1.2)
    if 59.0 < t < 60.8:
        dizzy_stars(d, ntop[0], ntop[1] + 10, t)
    if 19.6 < t < 20.4:
        snow_puff(d, ntop[0], ntop[1] + 40, (t - 19.6) / 0.8, 8, 70)
    if 69.0 < t < 69.8:
        snow_puff(d, ntop[0], ntop[1] + 40, (t - 69.0) / 0.8, 8, 70)
    if 111.6 < t < 112.6:
        snow_puff(d, btop[0], btop[1] + 60, (t - 111.6) / 1.0, 10, 90)

    # ---------------- la boule de neige de Lulu
    if 10.9 < t < 11.8:
        sx, sy = arc_pos(t, 10.9, 11.8, (ltop[0] + 10, ltop[1] + 20), (ntop[0], ntop[1] + 30), 90)
        circ(d, sx, sy, 16, SN)
        circ(d, sx - 4, sy - 4, 6, (255, 255, 255))
    # ---------------- la neige du sapin tombe sur Bruno
    if 96.5 < t < 97.3:
        g = (t - 96.5) / 0.8
        for i, dx in enumerate((-60, -20, 25, 60, -40, 40)):
            y0 = 330 + 40 * (i % 3)
            yy = lerp(y0, btop[1] + 40, ease(g))
            circ(d, TX + dx * (1 - g * 0.6), yy, 22 - 3 * (i % 3), SN)

    # ---------------- l'étoile
    hx = ntop[0]
    nmouth = (hx, ntop[1] + 104)
    horn = (hx + 40, ntop[1] + 6)
    lhead = (ltop[0] - 4, ltop[1] + 6)
    if barms in ("climb", "up") and bfy < GY - 5:
        bru = (bx + 62, bfy - 110)
    elif barms == "down":
        bru = (hands[1][0] + 4, hands[1][1] - 18)
    else:
        bru = (bx, bfy - 62 - blift)
    drop = arc_pos(56.6, 55.6, 57.4, (660, GY), (PILEX, 712), 250)
    drop = (drop[0] + 14, drop[1] - 134)
    spos, ssz = star_pos(t, {"bruno": bru, "nmouth": nmouth, "horn": horn, "lhead": lhead, "drop": drop})
    if t >= 24.4:
        glow = clamp01((t - 131.6) / 1.0)
        gold_star(d, spos[0], spos[1], ssz, 0.0 if t > 124.8 else 0.2 * math.sin(t * 3), glow, t)
    if 124.8 < t < 126.4:
        splash_stars(d, TX, TIPY - 14, (t - 124.8) / 1.6, 10, 30)
    if 133.4 < t < 135.0:
        splash_stars(d, TX, TIPY - 14, (t - 133.4) / 1.6, 12, 50, (255, 240, 150))

    # ---------------- Flutter
    fp = flutter_state(t)
    ftop = None
    if fp:
        ftop = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True, talking("flutter", t))
        scarf(d, fp[0], fp[1], 1.3)

    # ---------------- effets
    if 109.4 < t < 111.0:
        splash_stars(d, ltop[0], ltop[1] - 10, (t - 109.4) / 1.6, 8, 30)
    if 127.4 < t < 129.0:
        splash_stars(d, btop[0], btop[1] - 10, (t - 127.4) / 1.6, 10, 40)
    snowfall(d, t, 70 if t > 133.4 else 45, 1.0)
    if t > 141.4:
        confetti(d, t, 141.4, 34)

    ANCHORS["nuno"] = ntop
    ANCHORS["lulu"] = ltop
    ANCHORS["bruno"] = btop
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
