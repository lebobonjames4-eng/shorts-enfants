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



# ---------------------------------------------------------------- monde : l'arbre de Nutmeg, un après-midi d'automne
G1, G2, G3 = (150, 182, 82), (165, 192, 92), (182, 204, 108)
LEAFC = [(240, 140, 50), (250, 190, 60), (225, 90, 55), (245, 165, 70)]
BARK, BARKD, BARKL = (140, 95, 60), (110, 72, 45), (165, 118, 78)
SQ, SQD, SQL, SQT = (205, 115, 60), (165, 85, 42), (248, 220, 182), (238, 165, 100)
APRON, APROND = (255, 208, 75), (230, 170, 50)
ACORN, ACORND, ACAP = (195, 135, 62), (160, 105, 45), (118, 80, 45)
LX, NX, QX = 220, 560, 990                 # places de départ de Lulu, Nuno et Nutmeg
VX, VY, VL = 690, 226, 290                 # la liane : point d'attache sur la branche, longueur
RX = 800                                   # la 2e liane (celle du panier)
PILEX = 905                                # le tas de glands
LEAFX = 410                                # le tas de feuilles
TRX = 1110                                 # le tronc du grand arbre
DOOR = (1100, 310)                         # la porte ronde de Nutmeg
WIN = (1128, 405)                          # sa petite fenêtre
DOORGY = 345                               # « sol » de Nutmeg devant sa porte


def branch_y(x):
    return 214 + (x - 640) / 440 * 18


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


def round_tree(d, x, y, h, col):
    d.rectangle([P(x - 6), P(y - h * 0.45), P(x + 6), P(y)], fill=(120, 85, 55))
    dark = lerpc(col, (90, 50, 30), 0.25)
    for dx, dy, r in [(-0.22, -0.62, 0.26), (0.22, -0.62, 0.26), (0, -0.8, 0.3)]:
        circ(d, x + dx * h, y + dy * h, r * h, dark)
    for dx, dy, r in [(-0.2, -0.64, 0.22), (0.2, -0.64, 0.22), (0, -0.82, 0.26)]:
        circ(d, x + dx * h, y + dy * h, r * h, col)


def leaf(d, x, y, r, col, a=0.0):
    ell(d, x, y, r * (0.4 + 0.6 * abs(math.cos(a))), r * 0.7, col)


def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    top, bot = (115, 175, 235), (250, 222, 190)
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
    # collines au loin, arbres d'automne et sapins
    for cx, cy, rx, ry, c in [(150, 610, 330, 80, (175, 195, 105)), (640, 615, 360, 70, (165, 190, 98)),
                              (1120, 610, 330, 85, (175, 195, 105))]:
        ell(d, cx, cy, rx, ry, c)
    for x, hh, c in [(40, 130, None), (115, 110, LEAFC[0]), (190, 150, None), (300, 100, LEAFC[1]),
                     (520, 120, LEAFC[2]), (610, 105, None), (870, 115, LEAFC[1]), (950, 130, None)]:
        if c:
            round_tree(d, x, 600, hh, c)
        else:
            pine(d, x, 600, hh)
    # bande d'herbe
    d.rectangle([0, P(590), int(W * S), int(H * S)], fill=G1)
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)], fill=lerpc(G2, G3, i / 3))
    rng = random.Random(7)
    for _ in range(70):
        x, y = rng.uniform(0, 1280), rng.uniform(600, 718)
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(120, 160, 70), width=P(3))
        d.line([P(x), P(y), P(x + 4), P(y - 8)], fill=(120, 160, 70), width=P(3))
    for i in range(46):                                      # feuilles tombées dans l'herbe
        x, y = rng.uniform(0, 1280), rng.uniform(655, 716)
        leaf(d, x, y, rng.uniform(6, 9), LEAFC[i % 4], rng.uniform(0, 3))
    for i in range(10):
        x, y = rng.uniform(0, 1280), rng.uniform(680, 714)
        if 300 < x < 520:
            continue
        flower(d, x, y, 5, [(255, 255, 255), (190, 140, 240)][i % 2])
    return img


def make_tree():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # ---- le grand arbre de Nutmeg
    d.polygon([(P(TRX - 62), P(652)), (P(TRX + 62), P(652)), (P(TRX + 38), P(140)), (P(TRX - 38), P(140))], fill=BARKD)
    d.polygon([(P(TRX - 54), P(652)), (P(TRX + 54), P(652)), (P(TRX + 32), P(140)), (P(TRX - 32), P(140))], fill=BARK)
    for x0, y0, y1 in [(TRX - 22, 420, 520), (TRX + 18, 450, 600), (TRX - 8, 540, 630), (TRX + 26, 360, 420)]:
        d.line([P(x0), P(y0), P(x0 + 3), P(y1)], fill=BARKD, width=P(4))
    for sx in (-1, 1):                                       # racines
        d.polygon([(P(TRX + sx * 50), P(652)), (P(TRX + sx * 96), P(656)), (P(TRX + sx * 40), P(600))], fill=BARK)
    # le feuillage doré
    for dx, dy, r in [(-120, 150, 95), (0, 90, 140), (120, 120, 110), (-60, 30, 110), (90, 10, 120),
                      (170, 220, 80), (-150, 230, 60)]:
        circ(d, TRX + dx, dy, r + 6, (205, 120, 45))
    for dx, dy, r in [(-120, 150, 88), (0, 90, 132), (120, 120, 102), (-60, 30, 102), (90, 10, 112),
                      (170, 220, 72), (-150, 230, 52)]:
        circ(d, TRX + dx, dy, r, (240, 160, 55))
    rng2 = random.Random(4)
    for _ in range(70):
        a, rr = rng2.uniform(0, 2 * math.pi), rng2.uniform(0, 1)
        x, y = TRX + 10 + 200 * rr * math.cos(a), 110 + 150 * rr * math.sin(a)
        circ(d, x, y, rng2.uniform(9, 16), LEAFC[rng2.randrange(4)])
    # la longue branche vers la gauche
    d.line([P(TRX - 30), P(branch_y(TRX - 30) + 8), P(640), P(branch_y(640))], fill=BARKD, width=P(26))
    d.line([P(TRX - 30), P(branch_y(TRX - 30) + 5), P(640), P(branch_y(640) - 3)], fill=BARK, width=P(20))
    for x, y, r in [(640, 205, 26), (668, 190, 20), (612, 214, 18), (650, 226, 16)]:
        circ(d, x, y, r, (225, 140, 50))
        circ(d, x - 3, y - 3, r - 5, LEAFC[1])
    # la porte ronde rouge et la fenêtre
    circ(d, DOOR[0], DOOR[1], 33, (125, 85, 50))
    circ(d, DOOR[0], DOOR[1], 27, (215, 75, 65))
    d.line([P(DOOR[0]), P(DOOR[1] - 26), P(DOOR[0]), P(DOOR[1] + 26)], fill=(180, 55, 50), width=P(3))
    circ(d, DOOR[0] + 14, DOOR[1] + 4, 4, (255, 215, 70))
    d.rounded_rectangle([P(DOOR[0] - 40), P(DOOR[1] + 31), P(DOOR[0] + 40), P(DOOR[1] + 39)], radius=P(3),
                        fill=(125, 85, 50))
    circ(d, WIN[0], WIN[1], 17, (125, 85, 50))
    return img


BACK = make_back()
TREE = make_tree()


def window_light(d, t):
    g = clamp01((t - 128.6) / 0.6)
    c = lerpc((70, 55, 60), (255, 225, 120), g)
    circ(d, WIN[0], WIN[1], 12, c)
    d.line([P(WIN[0] - 12), P(WIN[1]), P(WIN[0] + 12), P(WIN[1])], fill=(125, 85, 50), width=P(3))
    d.line([P(WIN[0]), P(WIN[1] - 12), P(WIN[0]), P(WIN[1] + 12)], fill=(125, 85, 50), width=P(3))


def door_open(d):
    circ(d, DOOR[0], DOOR[1], 27, (70, 45, 35))
    circ(d, DOOR[0], DOOR[1] + 6, 20, (95, 60, 40))


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def falling_leaves(d, t, n, seed=2):
    for i in range(n):
        r = random.Random(i * 19 + seed)
        sp = r.uniform(40, 70)
        y = (r.uniform(0, 700) + t * sp) % 640 + 60
        x = r.uniform(0, 1280) + 40 * math.sin(t * 1.3 + i) + 20 * math.sin(t * 0.4 + i * 2)
        leaf(d, x % 1280, y, 8, LEAFC[i % 4], t * 2 + i)


def snow(d, t, t0):
    g = clamp01((t - t0) / 3.0)
    n = int(10 + 40 * g)
    for i in range(n):
        r = random.Random(i * 11 + 3)
        sp = r.uniform(35, 65)
        y = (r.uniform(-50, 700) + (t - t0) * sp) % 720 - 20
        x = (r.uniform(0, 1280) + 25 * math.sin(t * 1.1 + i)) % 1280
        circ(d, x, y, r.uniform(4, 7), (255, 255, 255))


def leaf_pile(d, front=False, burst=0.0):
    x, b = LEAFX, 650
    rng = random.Random(21 if front else 20)
    if not front:
        ell(d, x, b - 20, 112, 58, (215, 120, 50))
        for _ in range(80):
            a = rng.uniform(math.pi, 2 * math.pi)
            rr = math.sqrt(rng.uniform(0, 1))
            leaf(d, x + 105 * rr * math.cos(a), b - 18 + 60 * rr * math.sin(a), rng.uniform(9, 13),
                 LEAFC[rng.randrange(4)], rng.uniform(0, 3))
    else:
        for _ in range(55):
            lx = x + rng.uniform(-115, 115)
            ly = b - 4 - rng.uniform(0, 46) * (1 - abs(lx - x) / 130)
            leaf(d, lx, ly, rng.uniform(10, 14), LEAFC[rng.randrange(4)], rng.uniform(0, 3))
        for _ in range(45):
            lx = x + rng.uniform(-75, 75)
            ly = rng.uniform(640, 708)
            leaf(d, lx, ly, rng.uniform(10, 14), LEAFC[rng.randrange(4)], rng.uniform(0, 3))


def leaf_burst(d, cx, cy, g, n=16):
    for i in range(n):
        r = random.Random(i * 5 + 1)
        a = math.pi + (i + 0.5) * math.pi / n
        sp = r.uniform(120, 220)
        x = cx + sp * g * math.cos(a) * 1.3
        y = cy + sp * g * math.sin(a) + 260 * g * g
        leaf(d, x, y, 10, LEAFC[i % 4], g * 8 + i)


# ---------------------------------------------------------------- objets
def acorn(d, x, y, k=1.0):
    ell(d, x, y + 3 * k, 9 * k, 11 * k, ACORND)
    ell(d, x - 1 * k, y + 2 * k, 7 * k, 9 * k, ACORN)
    circ(d, x - 3 * k, y, 2 * k, (225, 175, 105))
    ell(d, x, y - 6 * k, 11 * k, 6 * k, ACAP)
    d.line([P(x), P(y - 11 * k), P(x + 3 * k), P(y - 16 * k)], fill=ACAP, width=max(1, P(3 * k)))


PILE = [(PILEX + (i - 3) * 20, 640) for i in range(7)] + [(PILEX + (i - 2.5) * 20, 622) for i in range(6)] + \
       [(PILEX + (i - 2) * 20, 604) for i in range(5)] + [(PILEX + (i - 1.5) * 20, 586) for i in range(4)] + \
       [(PILEX - 10, 568), (PILEX + 10, 568)]
# instants où les glands du tas s'en vont (du haut vers le bas) ; les 3 de Nuno reviennent
FILL0, FILL_DT = 114.6, 0.14


def pile_count(t):
    n = len(PILE)
    if t >= 67.4:
        n -= 1                                               # celui de Flutter
    for t0 in (86.0, 86.8, 87.6):                             # ceux des joues de Nutmeg
        if t >= t0 - 0.5:
            n -= 1
    for k, (t0, t1) in enumerate(NUNO_ACORNS):                # ceux de Nuno (ils reviennent)
        if t0 - 0.3 <= t < t1 + 1.7:
            n -= 1
    if t >= FILL0:
        n -= min(20, int((t - FILL0) / FILL_DT) + 1)
    return max(0, n)


def basket(d, bx, by, n=0):
    """Le panier de Nutmeg ; by = bord du haut. L'anse monte jusqu'à by - 40."""
    d.arc([P(bx - 30), P(by - 40), P(bx + 30), P(by + 30)], 180, 360, fill=(150, 100, 55), width=P(6))
    for i in range(n):
        ax = bx + ((i * 7) % 5 - 2) * 12
        ay = by - 4 - (i // 5) * 9
        acorn(d, ax, ay, 0.85)
    d.polygon([(P(bx - 36), P(by)), (P(bx + 36), P(by)), (P(bx + 26), P(by + 40)), (P(bx - 26), P(by + 40))],
              fill=(195, 145, 85))
    for k in range(1, 4):
        y = by + k * 10
        d.line([P(bx - 34 + k * 2.5), P(y), P(bx + 34 - k * 2.5), P(y)], fill=(160, 110, 60), width=P(3))
    for k in range(-2, 3):
        d.line([P(bx + k * 13), P(by), P(bx + k * 10), P(by + 40)], fill=(160, 110, 60), width=P(2))
    d.rounded_rectangle([P(bx - 39), P(by - 5), P(bx + 39), P(by + 4)], radius=P(4), fill=(170, 120, 65))


def vine(d, pts):
    d.line([(P(x), P(y)) for x, y in pts], fill=(70, 135, 60), width=P(6))
    for i, (x, y) in enumerate(pts[1:]):
        px, py = pts[i]
        for u in (0.33, 0.7):
            lx, ly = lerp(px, x, u), lerp(py, y, u)
            ell(d, lx + (8 if i % 2 else -8), ly, 8, 5, (100, 175, 75))


def cookie(d, x, y, k=1.0):
    circ(d, x, y, 15 * k, (185, 125, 65))
    circ(d, x, y, 13 * k, (225, 165, 95))
    for dx, dy in [(-5, -4), (5, -2), (0, 6), (-6, 5)]:
        circ(d, x + dx * k, y + dy * k, 2.2 * k, (130, 80, 45))


# ---------------------------------------------------------------- l'invitée : Nutmeg la petite écureuil
def squirrel(d, x, gy, t, mood="smile", talk=0.0, puff=0.0, paw=0.0, run=0.0, hold=False):
    """Nutmeg (de face) : rousse, ventre crème, grande queue en panache, tablier jaune à pois.
    Renvoie (haut de la tête, patte droite)."""
    sw = 5 * math.sin(t * 2.5)
    tail = [(x + 26, gy - 22), (x + 56, gy - 48), (x + 66, gy - 92), (x + 56, gy - 132),
            (x + 34, gy - 152), (x + 16, gy - 142)]
    pts = []
    for (ax, ay), (bx, by) in zip(tail, tail[1:]):
        for k in range(4):
            u = k / 4
            pts.append((lerp(ax, bx, u), lerp(ay, by, u)))
    for i, (cx, cy) in enumerate(pts):
        u = i / len(pts)
        circ(d, cx + sw * u, cy, 23 - 7 * u, SQD)
    for i, (cx, cy) in enumerate(pts):
        u = i / len(pts)
        circ(d, cx + sw * u, cy, 20 - 7 * u, SQT if u > 0.72 else SQ)
    for sx in (-1, 1):                                        # pieds
        ph = math.sin(run * 16 + sx) * 4 if run else 0
        ell(d, x + sx * 15, gy - 6 - max(0, ph), 13, 7, SQD)
    by = gy - 44
    ell(d, x, by, 32, 38, SQD)
    ell(d, x, by - 1, 30, 36, SQ)
    ell(d, x, by + 4, 21, 27, SQL)
    d.rounded_rectangle([P(x - 19), P(by - 8), P(x + 19), P(by + 28)], radius=P(7), fill=APRON)
    d.line([P(x - 24), P(by - 8), P(x + 24), P(by - 8)], fill=APROND, width=P(4))
    for dx, dy in [(-9, 2), (8, 0), (0, 13), (-10, 20), (10, 21)]:
        circ(d, x + dx, by + dy, 2.5, (255, 255, 255))
    if hold:
        lp, rp = (x - 18, by - 2), (x + 18, by - 2)
    else:
        lp = (x - 34, by + 14)
        rp = (x + 32 + 12 * paw, by + 12 - 52 * paw)
    d.line([P(x - 24), P(by - 18), P(lp[0]), P(lp[1])], fill=SQD, width=P(11))
    d.line([P(x + 24), P(by - 18), P(rp[0]), P(rp[1])], fill=SQD, width=P(11))
    circ(d, lp[0], lp[1], 7, SQD)
    circ(d, rp[0], rp[1], 7, SQD)
    hx, hy = x, gy - 104
    for sx in (-1, 1):                                        # oreilles à petites touffes
        d.polygon([(P(hx + sx * 8), P(hy - 24)), (P(hx + sx * 30), P(hy - 52)), (P(hx + sx * 32), P(hy - 12))],
                  fill=SQD)
        d.polygon([(P(hx + sx * 14), P(hy - 24)), (P(hx + sx * 27), P(hy - 42)), (P(hx + sx * 28), P(hy - 18))],
                  fill=(255, 195, 195))
        circ(d, hx + sx * 31, hy - 53, 5, SQD)
    circ(d, hx, hy, 33, SQD)
    circ(d, hx, hy - 1, 31, SQ)
    ell(d, hx, hy + 13, 19, 14, SQL)
    if puff > 0.02:                                           # les joues pleines de glands
        r = 8 + 13 * puff
        for sx in (-1, 1):
            circ(d, hx + sx * (17 + 7 * puff), hy + 10, r, SQL)
    mm = "puff" if puff > 0.3 else mood
    eyes(d, hx, hy - 7, 12, 6, mm if mm != "puff" else "closed", t, 2.1)
    ell(d, hx, hy + 5, 5, 4, (130, 65, 60))
    mouth(d, hx, hy + 16, mm, talk, 6)
    if talk < 0.02 and puff < 0.3 and mood in ("smile", "happy"):
        d.rectangle([P(hx - 4), P(hy + 22), P(hx + 4), P(hy + 28)], fill=(255, 255, 255))
        d.line([P(hx), P(hy + 22), P(hx), P(hy + 28)], fill=(220, 210, 200), width=P(1))
    circ(d, hx - 23 - 6 * puff, hy + 7, 5, (255, 160, 170))
    circ(d, hx + 23 + 6 * puff, hy + 7, 5, (255, 160, 170))
    return (hx, hy - 54), rp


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


def path2(t, keys):
    """keys = [(t, (x, y)), ...] ; interpolation adoucie entre les points."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t < t1:
            g = ease((t - t0) / (t1 - t0))
            return lerp(a[0], b[0], g), lerp(a[1], b[1], g)
    return keys[-1][1]


SW0, SW1 = 13.3, 16.6                      # Nuno se balance à la liane
SWP = 1.6


def swing_angle(t):
    if t < SW0:
        return 0.0
    if t < SW1:
        A = lerp(0.25, 0.55, clamp01((t - SW0) / 1.7))
        return A * math.sin(2 * math.pi * (t - SW0) / SWP)
    g = t - SW1                                               # la liane se balance encore un peu toute seule
    return -0.55 * math.cos(2 * math.pi * g / 1.4) * math.exp(-g * 1.1) if g < 5 else 0.0


def vine_end(a):
    return VX + VL * math.sin(a), VY + VL * math.cos(a)


NUNO_ACORNS = [(53.4, 54.6), (54.4, 55.6), (55.4, 56.6)]   # (lancé, retombe sur la tête)


def nuno_state(t):
    """x, gy, mood, lean, run"""
    x, gy, mood, lean, run = NX, GY, "smile", 0.0, 0.0
    if t < 12.4:
        mood = "happy"
        gy -= hop(t, 0.9, 0.6, 40) + hop(t, 2.4, 0.6, 40)
        if 9.0 < t:
            lean = 10 * clamp01((t - 9.0) / 0.4)
    elif t < SW0:
        x, run, mood = seg(t, 12.4, SW0, NX, VX), t, "happy"
    elif t < SW1:
        ex, ey = vine_end(swing_angle(t))
        x, gy, mood = ex, ey + 134, "happy"
    elif t < 17.3:
        ex, ey = vine_end(swing_angle(SW1 - 0.001))
        x, gy = arc_pos(t, SW1, 17.3, (ex, ey + 134), (LEAFX, GY + 45), 110)
        mood = "oops"
    elif t < 20.6:
        x, gy, mood = LEAFX, GY + 45, ("oops" if t < 18.6 else "happy")
    elif t < 21.4:
        x, gy = arc_pos(t, 20.6, 21.4, (LEAFX, GY + 45), (NX, GY), 120)
        mood = "happy"
    elif t < 51.7:
        mood = "happy" if t < 31.0 else "smile"
        if 27.0 < t < 27.8:
            x += 7 * math.sin(t * 45)
            mood = "closed"
        if 41.0 < t < 48.6:
            mood = "sad"
        if 49.4 < t:
            mood = "happy"
    elif t < 52.6:
        x, run, mood = seg(t, 51.7, 52.6, NX, 760), t, "happy"
    elif t < 64.6:
        x = 760
        mood = "happy"
        for t0, t1 in NUNO_ACORNS:
            gy -= hop(t, t0, 0.35, 26)
        if t > 54.6:
            mood = "oops"
        if 56.9 < t < 59.8:
            mood = "dizzy"
        elif 59.8 <= t:
            mood = "smile" if t < 63.2 else "happy"
    elif t < 66.0:
        x, run = seg(t, 64.6, 66.0, 760, NX + 40), t
    elif t < 117.4:
        x = NX + 40
        if 74.8 < t < 77.0:
            mood = "oops"
        elif 77.0 < t < 82.6:
            mood = "happy"
        elif 95.4 < t < 101.4:
            mood = "sad"
        elif 101.4 <= t:
            mood = "happy"
            if t < 102.6:
                gy -= hop(t, 101.7, 0.5, 30)
    elif t < 119.4:
        x, run, mood = seg(t, 117.4, 119.4, NX + 40, VX), t, "happy"
    elif t < 121.0:
        x, mood = VX, "smile"
    elif t < 126.0:
        g = (t - 121.0) / 5.0
        x, mood, lean = lerp(VX, 480, ease(g)), "strain", -6
        run = t * 0.5
    elif t < 128.0:
        x, mood = 480, "happy"
    elif t < 129.5:
        x, run, mood = seg(t, 128.0, 129.5, 480, NX + 40), t, "happy"
    elif t < 144.4:
        x, mood = NX + 40, "happy"
        if 132.4 < t < 136.4:
            gy -= hop(t, 133.0, 0.5, 26) + hop(t, 134.0, 0.5, 26)
    else:
        x, mood = NX + 40, "happy"
        gy -= dance(t, 0.0, 26)
    return x, gy, mood, lean, run


def lulu_state(t):
    """x, gy, mood, lift, lean, walk"""
    x, gy, mood, lift, lean, walk = LX, GY, "smile", 0.0, 0.0, 0.0
    if t < 6.0:
        mood, lift = "happy", bounce(t + 0.5, 3, 8)
    elif t < 13.0:
        mood = "smile" if t < 10.8 else "oops"
    elif t < 17.3:
        mood = "happy"
    elif t < 19.0:
        mood = "oops"
    elif t < 27.0:
        mood = "happy"
    elif t < 117.4:
        if 41.0 < t < 48.6:
            mood = "sad"
        elif 54.6 < t < 57.4:
            mood = "oops"
        elif 75.0 < t < 77.0:
            mood = "oops"
        elif 77.0 <= t < 83.0:
            mood = "happy"
            lift = hop(t, 80.6, 0.5, 14)
        elif 95.4 < t < 101.4:
            mood = "sad"
        elif 101.4 <= t:
            mood = "happy"
            if 112.4 < t < 114.0:
                lift = hop(t, 113.2, 0.5, 18)
    elif t < 119.6:
        x, walk, mood = seg(t, 117.4, 119.6, LX, 470), t, "happy"
    elif t < 121.0:
        x, mood = 470, "smile"
    elif t < 126.0:
        g = (t - 121.0) / 5.0
        x, mood, walk = lerp(470, 260, ease(g)), "strain", t * 0.5
    elif t < 128.0:
        x, mood = 260, "happy"
    elif t < 129.5:
        x, walk, mood = seg(t, 128.0, 129.5, 260, 300), t, "happy"
    elif t < 144.4:
        x, mood = 300, "happy"
    else:
        x, mood = 300, "happy"
        lift = dance(t, 0.4, 20)
    return x, gy, mood, lift, lean, walk


def nutmeg_state(t):
    """x, gy, mood, puff, paw, run, visible, hold"""
    x, gy, mood, puff, paw, run, hold = QX, GY, "smile", 0.0, 0.0, 0.0, False
    if t < 30.0:
        return 1450, GY, "sad", 0, 0, 0, False, False
    if t < 32.4:
        x, run, mood = seg(t, 30.0, 32.4, 1400, QX), t, "sad"
    elif t < 51.7:
        mood = "sad"
        if 37.2 < t < 39.0:
            mood = "smile"
        elif 40.6 < t < 43.4:
            paw = clamp01((t - 40.6) / 0.3)
        if 49.6 < t:
            mood = "smile"
    elif t < 83.0:
        mood = "smile"
        if 53.4 < t < 54.6:
            mood = "happy"
        elif 54.6 < t < 59.8:
            mood = "oops"
        elif 68.0 < t < 71.8:
            mood, paw = "happy", 0.7
        elif 72.0 < t < 77.0:
            mood = "oops"
        elif 77.0 < t < 83.0:
            mood = "happy"
    elif t < 89.4:
        mood = "happy"
        paw = 0.8 if t < 85.0 else 0.0
        puff = sum(ease((t - t0) / 0.3) / 3 for t0 in (86.0, 86.8, 87.6))
    elif t < 89.8:
        x, gy, puff, run = seg(t, 89.4, 89.8, QX, 1045), GY, 1.0, t
    elif t < 91.4:
        x, y = path2(t, [(89.8, (1045, GY)), (91.0, (1060, 420)), (91.4, (DOOR[0], DOORGY))])
        gy, puff, run = y, 1.0, t
    elif t < 92.6:
        return DOOR[0], DOORGY, "happy", 0, 0, 0, False, False
    elif t < 94.6:
        x, y = path2(t, [(92.6, (DOOR[0], DOORGY)), (93.0, (1060, 420)), (94.2, (1045, GY)), (94.6, (QX, GY))])
        gy, run, mood = y, t, "smile"
    elif t < 117.4:
        mood = "sad" if t < 101.4 else "happy"
        if 104.4 < t < 108.4:
            paw = 0.5
        if 110.6 < t < 112.2:
            paw = 1.0
        if 114.4 < t < 117.4:
            paw = 0.5 + 0.5 * abs(math.sin(t * 6))
    elif t < 120.4:
        x, y = path2(t, [(117.4, (QX, GY)), (117.8, (1045, GY)), (119.4, (1055, 224)), (120.4, (850, 212))])
        gy, run, mood = y, t, "happy"
    elif t < 126.0:
        x, gy, mood = 850, 212, "happy"
        paw = 0.6 + 0.4 * math.sin(t * 5)
        if t > 125.0:
            paw = 0.0
            hold = True
    elif t < 127.8:
        x, y = path2(t, [(126.0, (850, 212)), (127.0, (1055, 222)), (127.8, (DOOR[0], DOORGY))])
        gy, run, mood, hold = y, t, "happy", True
    elif t < 130.0:
        return DOOR[0], DOORGY, "happy", 0, 0, 0, False, False
    elif t < 134.8:
        x, gy, mood = DOOR[0], DOORGY, "happy"
        paw = 0.7 + 0.3 * math.sin(t * 7) if t > 130.6 else 0.0
    elif t < 136.6:
        x, y = path2(t, [(134.8, (DOOR[0], DOORGY)), (135.4, (1055, 222)), (136.6, (VX, 210))])
        gy, run, mood = y, t, "happy"
    elif t < 137.6:
        x, gy = VX, seg(t, 136.6, 137.6, 210, VY + VL + 40)
        mood, paw = "happy", 1.0
    elif t < 138.2:
        x, gy = arc_pos(t, 137.6, 138.2, (VX, VY + VL + 40), (780, GY), 50)
        mood = "happy"
    elif t < 144.4:
        x, mood = 780, "happy"
        hold = 138.2 < t < 138.9
        if t > 141.0:
            paw = 0.4
    else:
        x, mood = 780, "happy"
        gy -= dance(t, 0.7, 16)
        paw = 0.8
    return x, gy, mood, puff, paw, run, True, hold


HOVER = lambda t: (430 + 30 * math.sin(t * 1.2), 300 + 14 * math.sin(t * 2.6))
HOVER2 = lambda t: (620 + 30 * math.sin(t * 1.2), 330 + 14 * math.sin(t * 2.6))
ACT = PILE[-1]                                               # le gland que prend Flutter (tout en haut)


def flutter_state(t, ltop):
    """(x, y, wing_speed, porte_un_gland)"""
    if t < 24.5:
        return None
    if t < 27.0:
        g = (t - 24.5) / 2.5
        a = (-60, 200)
        b = HOVER(27.0)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16, False
    if t < 28.8:
        return HOVER(t) + (14, False)
    if t < 29.6:
        return toward(t, 28.8, 29.6, HOVER(28.8), (720, 130)) + (18, False)
    if t < 31.2:
        return (720 + 20 * math.sin(t * 2), 130 + 6 * math.sin(t * 4), 14, False)
    if t < 32.4:
        return toward(t, 31.2, 32.4, (720, 130), HOVER(32.4)) + (16, False)
    if t < 66.6:
        return HOVER(t) + (14, False)
    top = (ACT[0], ACT[1] - 32)
    if t < 67.4:
        return toward(t, 66.6, 67.4, HOVER(66.6), top) + (18, False)
    if t < 68.0:
        return top[0], top[1] - 3 * abs(math.sin(t * 9)), 30, True
    if t < 71.6:
        g = ease((t - 68.0) / 3.6)
        return lerp(top[0], 840, g) + 6 * math.sin(t * 7), lerp(top[1], 420, g) + 8 * math.sin(t * 5), 34, True
    if t < 75.0:
        g = ease((t - 71.6) / 3.4)
        tg = (ltop[0], ltop[1] - 18)
        return lerp(840, tg[0], g), lerp(420, tg[1], g) + 30 * math.sin(g * math.pi * 2), 30, True
    if t < 76.4:
        g = ease((t - 75.0) / 1.4)
        a = (ltop[0], ltop[1] - 18)
        b = HOVER(76.4)
        return lerp(a[0], b[0], g), lerp(a[1], b[1], g) - 40 * math.sin(math.pi * g), 18, False
    if t < 114.4:
        return HOVER(t) + (14, False)
    if t < 115.0:
        return toward(t, 114.4, 115.0, HOVER(114.4), (RX, VY + 14)) + (18, False)
    if t < 117.2:
        return toward(t, 115.0, 117.2, (RX, VY + 14), (RX + 12, 560)) + (20, False)
    if t < 118.2:
        return toward(t, 117.2, 118.2, (RX + 12, 560), HOVER2(118.2)) + (16, False)
    if t < 144.4:
        return HOVER2(t) + (14, False)
    a = (t - 144.4) * 1.4
    return 640 + 240 * math.sin(a), 300 + 50 * math.sin(a * 2), 17, False


def basket_state(t, qtop, qpaw):
    """(bx, by, n_glands) ou None"""
    n = 0
    if t >= FILL0:
        n = min(20, int((t - FILL0) / FILL_DT) + 1)
        if t >= 115.2:
            n += 1                                           # le chapeau-gland de Lulu
    n = min(n, 21)
    if t < 121.0:
        return RX, 610, n
    if t < 126.0:
        return RX, seg(t, 121.0, 126.0, 610, 292), n
    if t < 127.8:
        hx, hy = qtop[0], qtop[1] + 54 + 104 - 40             # devant le ventre de Nutmeg
        if t < 126.4:
            g = ease((t - 126.0) / 0.4)
            return lerp(RX, hx, g), lerp(292, hy, g), n
        return hx, hy, n
    return None


# ---------------------------------------------------------------- scène
GREYL = None


def scene(t, with_sun=True):
    global GREYL
    img = BACK.copy()
    d = ImageDraw.Draw(img)
    sun(d, t)
    for bx, y, kk, sp in [(300, 150, 0.8, 10), (800, 95, 0.7, 14), (560, 230, 0.6, 12)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk)
    if t > 127.0:                                            # les nuages de neige arrivent
        g = ease((t - 127.0) / 5.0)
        for i, (x0, y0, kk) in enumerate([(-250, 120, 1.6), (1500, 80, 1.4), (-400, 210, 1.2), (1650, 190, 1.5)]):
            tx = [150, 620, 420, 860][i]
            cloud(d, lerp(x0, tx, g), y0, kk, (225, 228, 238))
    img.paste(TREE, (0, 0), TREE)
    d = ImageDraw.Draw(img)
    window_light(d, t)
    if 91.3 < t < 92.8 or 127.7 < t < 130.2:
        door_open(d)
    if t > 127.0:
        if GREYL is None:
            GREYL = Image.new("RGB", img.size, (150, 160, 190))
        img = Image.blend(img, GREYL, 0.22 * ease((t - 127.0) / 6.0))
        d = ImageDraw.Draw(img)
        window_light(d, t)
        if 127.7 < t < 130.2:
            door_open(d)

    tops = {}
    nx, ngy, nmood, nlean, nrun = nuno_state(t)
    lx, lgy, lmood, llift, llean, lwalk = lulu_state(t)
    qx, qgy, qmood, qpuff, qpaw, qrun, qvis, qhold = nutmeg_state(t)

    # ---------------- la liane (et la 2e liane du panier)
    a = swing_angle(t)
    if SW0 <= t < SW1:
        vine(d, [(VX, VY), vine_end(a)])
    elif not (119.4 <= t < 126.2):
        e = vine_end(a)
        vine(d, [(VX, VY), (lerp(VX, e[0], 0.5), lerp(VY, e[1], 0.5)), e])

    # ---------------- le tas de feuilles et le tas de glands
    leaf_pile(d)
    n = pile_count(t)
    for i in range(n):
        acorn(d, *PILE[i])

    # ---------------- le panier
    qtop_guess = (qx, qgy - 158)
    bs = basket_state(t, qtop_guess, None)
    fp = flutter_state(t, (lx + 50, lgy - 80 - llift - 44 - 46))
    if 115.0 <= t < 126.4:                                    # la 2e liane : Flutter l'attache au panier
        if t < 117.2 and fp:
            end = (fp[0] - 4, fp[1] + 12)
        else:
            end = (bs[0], bs[1] - 40)
        vine(d, [(RX, VY + 4), end])
    if bs and t < 126.0:
        basket(d, bs[0], bs[1], bs[2])

    # ---------------- les personnages
    tops["lulu"] = lamb(d, lx, lgy, t, lmood, talking("lulu", t), False, llift, lwalk, llean)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if 17.3 <= t < 20.8:                                      # Nuno dans le tas de feuilles
        leaf_pile(d, True)
    if 20.6 <= t < 27.4:                                      # des feuilles sur la tête de Nuno
        hx, hy = tops["nuno"]
        for i, (dx, dy) in enumerate([(-22, 30), (0, 22), (22, 32), (-10, 40), (12, 44)]):
            leaf(d, hx + dx, hy + dy, 12, LEAFC[i % 4], i * 1.3)
    if 27.0 < t < 28.4:
        leaf_burst(d, tops["nuno"][0], tops["nuno"][1] + 30, (t - 27.0) / 1.4, 8)
    if qvis:
        tops["nutmeg"], qp = squirrel(d, qx, qgy, t, qmood, talking("nutmeg", t), qpuff, qpaw, qrun, qhold)
    if bs and t >= 126.0:
        basket(d, bs[0], bs[1], bs[2])

    # ---------------- la liane tirée par Nuno et Lulu
    if 119.4 <= t < 126.2:
        nm = (nx + nlean, ngy - 134)
        pts = [(VX, VY), nm]
        if t >= 119.6:
            pts.append((lx + 50 + llean, lgy - 104 - llift))
        vine(d, pts)

    # ---------------- les glands qui volent
    for t0, t1 in NUNO_ACORNS:                               # Nuno les envoie... et ils retombent
        if t0 <= t < t1:
            g = (t - t0) / (t1 - t0)
            sx, sy = tops["nuno"][0], tops["nuno"][1] - 6
            acorn(d, sx + 110 * math.sin(math.pi * g), sy - (sy - 250) * math.sin(math.pi * g))
        elif t1 <= t < t1 + 0.6:
            x, y = arc_pos(t, t1, t1 + 0.6, (tops["nuno"][0], tops["nuno"][1] - 6), (PILEX - 70, 645), 60)
            acorn(d, x, y)
        elif t1 + 0.6 <= t < t1 + 1.7:
            acorn(d, PILEX - 70 + 20 * NUNO_ACORNS.index((t0, t1)), 645)
        if t1 <= t < t1 + 0.6:
            splash_stars(d, tops["nuno"][0], tops["nuno"][1] - 6, (t - t1) / 0.6, 6, 20)
    if fp and fp[3]:                                         # le gland de Flutter
        acorn(d, fp[0], fp[1] + 30)
    if 75.0 <= t < 114.8:                                    # le chapeau-gland de Lulu
        hx, hy = tops["lulu"]
        acorn(d, hx + 4, hy + 6, 1.15)
    elif 114.8 <= t < 115.2:
        hx, hy = tops["lulu"]
        x, y = arc_pos(t, 114.8, 115.2, (hx + 4, hy + 6), (RX, 600), 80)
        acorn(d, x, y, 1.15)
    for k, t0 in enumerate((86.0, 86.8, 87.6)):               # dans les joues de Nutmeg
        if t0 - 0.5 <= t < t0:
            src = PILE[len(PILE) - 2 - k]
            x, y = arc_pos(t, t0 - 0.5, t0, src, (qx, qgy - 90), 60)
            acorn(d, x, y)
    if FILL0 <= t < FILL0 + 20 * FILL_DT + 0.4:               # tout le tas saute dans le panier
        for k in range(20):
            t0 = FILL0 + k * FILL_DT
            if t0 <= t < t0 + 0.4:
                idx = max(0, 19 - k)
                x, y = arc_pos(t, t0, t0 + 0.4, PILE[idx], (RX, 600), 70)
                acorn(d, x, y)

    # ---------------- Flutter
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])

    # ---------------- les biscuits
    if 138.6 <= t < 144.4:
        targets = []
        hx, hy = tops["nuno"]
        targets.append((hx + 34, hy + 110))
        hx, hy = tops["lulu"]
        targets.append((hx + 30, hy + 74))
        if fp:
            targets.append((fp[0], fp[1] + 32))
        hx, hy = tops.get("nutmeg", (qx, qgy - 158))
        targets.append((hx, hy + 112))
        for i, tg in enumerate(targets):
            t0 = 138.6 + i * 0.2
            if t < t0:
                continue
            k = 0.7 if i == 2 else 1.0
            if t < t0 + 0.6:
                x, y = arc_pos(t, t0, t0 + 0.6, (qx, qgy - 60), tg, 90)
                cookie(d, x, y, k)
            elif t < 143.6:
                cookie(d, tg[0], tg[1], k)
            else:
                g = clamp01((t - 143.6) / 0.8)
                cookie(d, tg[0], tg[1], k * (1 - g))
                if g < 1:
                    for j in range(4):
                        circ(d, tg[0] + (j - 1.5) * 10, tg[1] + 20 * g + 6, 2, (200, 140, 80))

    # ---------------- effets
    falling_leaves(d, t, 10 if t < 132 else 4)
    if t > 132.0:
        snow(d, t, 132.0)
    if 17.3 < t < 18.5:
        leaf_burst(d, LEAFX, 600, (t - 17.3) / 1.2, 18)
    if 29.0 < t < 30.2 and fp:
        splash_stars(d, fp[0], fp[1], (t - 29.0) / 1.2, 6, 26)
    if 56.9 < t < 59.8:                                       # Nuno a le tournis
        for i in range(3):
            aa = t * 5 + i * 2.1
            star(d, tops["nuno"][0] + 40 * math.cos(aa), tops["nuno"][1] + 6 + 10 * math.sin(aa), 8, t * 3,
                 (255, 220, 60))
    if 75.0 < t < 76.0:
        splash_stars(d, tops["lulu"][0], tops["lulu"][1], (t - 75.0) / 1.0, 6, 24)
    if 101.4 < t < 102.6:
        splash_stars(d, tops["nuno"][0], tops["nuno"][1] - 10, (t - 101.4) / 1.2, 8, 30)
    if 117.2 < t < 118.2:
        splash_stars(d, RX, 570, (t - 117.2) / 1.0, 6, 22)
    if 126.0 < t < 127.2:
        splash_stars(d, RX, 270, (t - 126.0) / 1.2, 10, 40)
    if 128.6 < t < 129.8:
        splash_stars(d, WIN[0], WIN[1], (t - 128.6) / 1.2, 8, 24)
    if t > 144.4:
        for i in range(16):
            r = random.Random(i * 13 + 5)
            x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.5 + i)) % 1280
            y = (r.uniform(-100, 600) + (t - 144.4) * r.uniform(60, 110)) % 700 - 40
            star(d, x, y, r.uniform(6, 9), t * 2 + i,
                 [(255, 120, 170), (255, 220, 60), (120, 190, 255), (170, 230, 140)][i % 4])

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "nutmeg", "flutter"):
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
