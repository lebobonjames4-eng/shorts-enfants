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



# ---------------------------------------------------------------- monde : la maison de Pumpkin, un après-midi d'hiver
NT, LT = 680, 520                           # places habituelles de Nuno et Lulu
PKX = 300                                   # place de Pumpkin, devant son panier
NF, LF2, PF = 490, 650, 300
NPOST = 530                 # places finales (l'écharpe)
DOOR = (110, 560)                           # porte ronde de la maisonnette
POSTX, PINEX, BUSHX = 430, 860, 1110        # le piquet, le petit sapin, le buisson
BASKET = (225, 628)
SNOW, SNOWS, SNOWD = (248, 250, 255), (226, 234, 250), (196, 210, 238)
YARN, YARND = (255, 105, 165), (215, 65, 130)
STONE, STONED = (186, 176, 200), (150, 140, 170)
WOOD, WOODD = (150, 105, 72), (112, 78, 55)
RAINB = [(255, 110, 120), (255, 170, 70), (255, 225, 80), (120, 210, 110), (100, 170, 250)]


def pine(d, x, y, h, col=(55, 130, 85)):
    d.rectangle([P(x - 6), P(y - 14), P(x + 6), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (90, 170, 110), k * 0.25))
        d.polygon([(P(x - w * 0.22), P(y0 - h * 0.25)), (P(x + w * 0.22), P(y0 - h * 0.25)),
                   (P(x), P(y0 - h * 0.45))], fill=SNOW)


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


SET0, SET1 = 138.0, 154.0                    # le soleil se couche doucement


def sunset(t):
    return ease((t - SET0) / (SET1 - SET0))


def sky(d, t):
    u = sunset(t)
    top = lerpc((110, 172, 238), (150, 120, 205), u)
    bot = lerpc((218, 236, 252), (255, 196, 170), u)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


def sun(d, t):
    u = sunset(t)
    cx, cy = 1000, 150 + 230 * u
    col = lerpc((255, 215, 70), (255, 150, 90), u)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 60 * math.cos(a)), P(cy + 60 * math.sin(a)),
                P(cx + 80 * math.cos(a)), P(cy + 80 * math.sin(a))], fill=lerpc((255, 205, 60), col, u), width=P(8))
    circ(d, cx, cy, 48, col)
    circ(d, cx, cy, 42, lerpc((255, 228, 100), (255, 175, 110), u))
    for sx in (-1, 1):
        if u > 0.5:
            d.arc([P(cx + sx * 14 - 6), P(cy - 12), P(cx + sx * 14 + 6), P(cy - 2)], 200, 340,
                  fill=(90, 60, 40), width=P(4))
        else:
            circ(d, cx + sx * 14, cy - 7, 5, (90, 60, 40))
    d.arc([P(cx - 15), P(cy - 2), P(cx + 15), P(cy + 18)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 26, cy + 9, 7, (255, 160, 120))
    circ(d, cx + 26, cy + 9, 7, (255, 160, 120))


@lru_cache(None)
def make_land():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, (col, base) in enumerate([((168, 162, 215), 575), ((192, 186, 230), 590)]):
        peaks = [(120, 340), (470, 320), (780, 350), (1060, 310), (1290, 350)] if row == 0 else \
                [(300, 440), (640, 420), (930, 430), (1200, 415)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.34
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
            for j in range(-2, 3):
                circ(d, px + j * wv * kk * 0.4, py + (base - py) * kk, wv * kk * 0.22, (250, 250, 255))
    for cx, cy, rx, ry, c in [(300, 606, 360, 40, SNOWS), (800, 604, 380, 44, (234, 240, 252)),
                              (1180, 606, 300, 40, SNOWS)]:
        ell(d, cx, cy, rx, ry, c)
    for x, hh in [(560, 90), (620, 120), (700, 85), (990, 110), (1050, 90), (1240, 120)]:
        pine(d, x, 600, hh)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOWS)
    for i in range(4):
        d.rectangle([0, P(616 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOWS, SNOW, (i + 1) / 4))
    rng = random.Random(21)
    for _ in range(60):
        x, y = rng.uniform(0, 1280), rng.uniform(622, 716)
        ell(d, x, y, rng.uniform(8, 18), 3, SNOWS)
    # la maisonnette de Pumpkin (à gauche) : pierres, toit de neige, porte ronde, fenêtre, cheminée
    d.rectangle([P(150), P(300), P(186), P(400)], fill=STONED)
    d.rectangle([P(146), P(292), P(190), P(306)], fill=STONE)
    ell(d, 168, 290, 26, 10, SNOW)
    d.rounded_rectangle([P(-10), P(420), P(220), P(650)], radius=P(20), fill=STONED)
    d.rounded_rectangle([P(-10), P(424), P(214), P(646)], radius=P(20), fill=STONE)
    rng = random.Random(5)
    for row in range(5):
        for k in range(5):
            x = k * 48 - (24 if row % 2 else 0) + 10
            y = 440 + row * 42
            if not (DOOR[0] - 58 < x < DOOR[0] + 58 and y > 480):
                d.rounded_rectangle([P(x), P(y), P(x + 40), P(y + 32)], radius=P(8),
                                    fill=lerpc(STONE, (205, 196, 218), rng.random()))
    d.polygon([(P(-30), P(440)), (P(250), P(440)), (P(110), P(330))], fill=(170, 80, 80))
    d.polygon([(P(-36), P(446)), (P(256), P(446)), (P(250), P(432)), (P(110), P(322)), (P(-30), P(432))],
              fill=SNOW)
    for k in range(9):
        circ(d, -20 + k * 33, 446, 14, SNOW)
    ell(d, 1076, 650, 110, 14, SNOW)
    # la petite clôture et le piquet (où la laine fait des boucles)
    d.rectangle([P(340), P(560), P(POSTX), P(574)], fill=WOODD)
    d.rectangle([P(340), P(600), P(POSTX), P(614)], fill=WOODD)
    for x in (350, POSTX):
        d.rectangle([P(x - 11), P(540), P(x + 11), P(652)], fill=WOODD)
        d.rectangle([P(x - 8), P(540), P(x + 8), P(650)], fill=WOOD)
        ell(d, x, 538, 15, 8, SNOW)
    ell(d, 390, 650, 70, 8, SNOW)
    # le petit sapin (tronc bien visible : la laine fait des boucles autour)
    d.rectangle([P(PINEX - 13), P(540), P(PINEX + 13), P(652)], fill=WOODD)
    d.rectangle([P(PINEX - 10), P(540), P(PINEX + 10), P(650)], fill=WOOD)
    for k in range(3):
        w = 190 - k * 46
        y0 = 560 - k * 72
        d.polygon([(P(PINEX - w / 2), P(y0)), (P(PINEX + w / 2), P(y0)), (P(PINEX), P(y0 - 120))],
                  fill=lerpc((50, 125, 80), (85, 165, 105), k * 0.35))
        d.polygon([(P(PINEX - w * 0.2), P(y0 - 70)), (P(PINEX + w * 0.2), P(y0 - 70)), (P(PINEX), P(y0 - 120))],
                  fill=SNOW)
        for sx in (-1, 1):
            ell(d, PINEX + sx * w * 0.38, y0 - 6, 22, 7, SNOW)
    ell(d, PINEX, 650, 60, 8, SNOW)
    # le buisson enneigé (à droite)
    for dx, dy, r in [(-50, 20, 44), (50, 20, 44), (0, -6, 56), (-26, 30, 40), (30, 30, 40)]:
        circ(d, BUSHX + dx, 600 + dy, r + 3, (40, 105, 70))
    for dx, dy, r in [(-50, 20, 44), (50, 20, 44), (0, -6, 56), (-26, 30, 40), (30, 30, 40)]:
        circ(d, BUSHX + dx, 600 + dy, r, (60, 140, 90))
    for dx, dy, r in [(-48, -10, 20), (-20, -46, 22), (16, -54, 22), (50, -12, 20)]:
        circ(d, BUSHX + dx, 600 + dy, r, SNOW)
    for dx, dy in [(-30, 20), (24, 36), (-6, 12), (44, 10)]:
        circ(d, BUSHX + dx, 600 + dy, 6, (220, 50, 70))
    ell(d, BUSHX, 652, 100, 9, SNOW)
    # le panier à tricot de Pumpkin
    d.rounded_rectangle([P(BASKET[0] - 38), P(BASKET[1] - 16), P(BASKET[0] + 38), P(BASKET[1] + 22)],
                        radius=P(10), fill=(190, 140, 80))
    for k in range(4):
        d.line([P(BASKET[0] - 34), P(BASKET[1] - 10 + k * 9), P(BASKET[0] + 34), P(BASKET[1] - 10 + k * 9)],
               fill=(160, 112, 62), width=P(3))
    d.arc([P(BASKET[0] - 34), P(BASKET[1] - 60), P(BASKET[0] + 34), P(BASKET[1] - 4)], 180, 360,
          fill=(160, 112, 62), width=P(5))
    return img


def cottage_door(d, t):
    op = ease((t - 37.8) / 0.6) * (1 - ease((t - 40.6) / 0.6))
    lit = ease((t - 141.0) / 3.0)
    x, y = DOOR
    d.rounded_rectangle([P(x - 50), P(y - 62), P(x + 50), P(650)], radius=P(48), fill=WOODD)
    d.rounded_rectangle([P(x - 44), P(y - 56), P(x + 44), P(650)], radius=P(44),
                        fill=lerpc((210, 70, 70), (255, 215, 140), op))
    if op < 0.5:
        d.line([P(x), P(y - 52), P(x), P(650)], fill=(170, 50, 55), width=P(4))
        circ(d, x + 24, y + 30, 6, (255, 210, 70))
    # petite fenêtre ronde (s'allume au coucher du soleil)
    circ(d, 30, 520, 26, WOODD)
    circ(d, 30, 520, 21, lerpc((180, 215, 245), (255, 220, 120), lit))
    d.line([P(9), P(520), P(51), P(520)], fill=WOODD, width=P(4))
    d.line([P(30), P(499), P(30), P(541)], fill=WOODD, width=P(4))
    if lit > 0.05:                                            # fumée de la cheminée
        for i in range(4):
            u = (t * 0.35 + i * 0.25) % 1
            circ(d, 168 + 20 * math.sin(u * 6 + i), 280 - 140 * u, 10 + 14 * u,
                 lerpc((240, 240, 250), (230, 210, 230), u))


# ---------------------------------------------------------------- l'invité : Pumpkin la petite chatte
CO, COD, COS, CW = (250, 160, 70), (215, 120, 45), (200, 100, 35), (255, 248, 238)
HAT, HATD, POM = (165, 110, 220), (130, 80, 190), (255, 215, 70)


def kitten(d, x, gy, t, mood="smile", talk=0.0, lift=0.0, lean=0.0, run=0.0, crouch=0.0):
    """Pumpkin, petite chatte orange (de face) : museau et pattes blancs, rayures, bonnet violet à pompon
    jaune. Renvoie le haut de la tête."""
    by = gy - 46 - lift + crouch * 14
    # queue rayée qui se balance
    sw = math.sin(t * 2.4) * 10
    for k in range(9):
        u = k / 8
        tx = x + 34 + 30 * u + sw * u
        ty = by + 26 - 80 * u + 14 * u * u
        circ(d, tx, ty, 10 - 2 * u, COS if k in (3, 6) else CO)
    for sx in (-1, 1):                                        # pattes arrière
        ph = math.sin(run * 14 + sx) * 5 if run else 0
        ell(d, x + sx * 26, gy - 12 - lift - ph, 16, 12, CO)
    ell(d, x, by, 38, 40, COD)
    ell(d, x, by - 2, 35, 37, CO)
    ell(d, x, by + 6, 20, 26, CW)
    for sx in (-1, 1):                                        # pattes avant blanches
        ph = math.sin(run * 14 + sx * 2) * 6 if run else 0
        d.rectangle([P(x + sx * 15 - 8), P(by + 4), P(x + sx * 15 + 8), P(gy - 8 - lift - ph)], fill=CO)
        ell(d, x + sx * 15, gy - 7 - lift - ph, 11, 8, CW)
    hx, hy = x + lean, by - 64 + crouch * 6
    for sx in (-1, 1):                                        # oreilles pointues
        d.polygon([(P(hx + sx * 12), P(hy - 30)), (P(hx + sx * 40), P(hy - 18)), (P(hx + sx * 36), P(hy - 62))],
                  fill=CO)
        d.polygon([(P(hx + sx * 20), P(hy - 30)), (P(hx + sx * 35), P(hy - 24)), (P(hx + sx * 33), P(hy - 50))],
                  fill=(255, 180, 190))
    circ(d, hx, hy, 40, COD)
    circ(d, hx, hy - 1, 37, CO)
    for sx in (-1, 0, 1):                                     # rayures sur le front
        d.line([P(hx + sx * 11), P(hy - 30), P(hx + sx * 9), P(hy - 18)], fill=COS, width=P(5))
    for sx in (-1, 1):
        d.line([P(hx + sx * 37), P(hy + 2), P(hx + sx * 26), P(hy + 4)], fill=COS, width=P(4))
    ell(d, hx, hy + 17, 20, 13, CW)
    d.polygon([(P(hx - 6), P(hy + 7)), (P(hx + 6), P(hy + 7)), (P(hx), P(hy + 13))], fill=(240, 120, 150))
    for sx in (-1, 1):                                        # moustaches
        for k in (-1, 1):
            d.line([P(hx + sx * 16), P(hy + 15 + k * 3), P(hx + sx * 46), P(hy + 12 + k * 8)],
                   fill=(255, 255, 255), width=P(2))
    mouth(d, hx, hy + 21, mood, talk, 7)
    eyes(d, hx, hy - 4, 15, 8, mood, t, 0.7)
    circ(d, hx - 27, hy + 10, 6, (255, 160, 170))
    circ(d, hx + 27, hy + 10, 6, (255, 160, 170))
    # bonnet tricoté violet à pompon jaune
    d.chord([P(hx - 36), P(hy - 50), P(hx + 36), P(hy + 16)], 180, 360, fill=HAT)
    d.rounded_rectangle([P(hx - 38), P(hy - 24), P(hx + 38), P(hy - 12)], radius=P(5), fill=HATD)
    for k in range(-3, 4):
        d.line([P(hx + k * 10), P(hy - 23), P(hx + k * 10), P(hy - 13)], fill=HAT, width=P(2))
    circ(d, hx, hy - 52, 11, POM)
    circ(d, hx - 3, hy - 55, 4, (255, 240, 160))
    return hx, hy - 62


def yarn_ball(d, x, y, r=22, rot=0.0):
    circ(d, x, y, r + 2, YARND)
    circ(d, x, y, r, YARN)
    for k in range(3):
        a = rot + k * 1.05
        d.arc([P(x - r * 0.9), P(y - r * 0.9), P(x + r * 0.9), P(y + r * 0.9)],
              math.degrees(a), math.degrees(a) + 140, fill=YARND, width=P(3))
    circ(d, x - r * 0.35, y - r * 0.4, r * 0.22, (255, 180, 210))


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


def nuno_state(t):
    """x, h, mood, lean, run, wrapped"""
    x, h, mood, lean, run, wr = NT, 0.0, "smile", 0.0, 0.0, 0.0
    if t < 9.0:
        mood, h = "happy", hop(t, 0.9, 0.6, 30) + hop(t, 2.6, 0.6, 30)
    elif t < 20.2:
        mood = "happy"
        h = hop(t, 11.0, 0.6, 40) + hop(t, 13.9, 0.5, 46) + hop(t, 14.5, 0.5, 46) + hop(t, 19.4, 0.5, 40)
    elif t < 27.0:
        mood = "oops" if t < 21.6 else "happy"
    elif t < 56.4:
        mood = "happy" if (t < 31.0 or 55.0 < t) else "smile"
        if 40.8 < t < 53.4:
            mood = "sad" if t > 49.0 else "oops" if t < 42.0 else "smile"
    elif t < 57.6:
        x, run, mood = seg(t, 56.4, 57.6, NT, 960), t, "happy"
    elif t < 58.6:
        g = (t - 57.6) / 1.0
        x, mood = lerp(960, 780, ease(g)), "oops"
        h = hop(t, 58.1, 1.0, 50)
        lean = 18 * math.sin(t * 30) * (1 - g)
        wr = ease((t - 57.8) / 0.8)
    elif t < 65.0:
        x, wr = 780, 1.0
        mood = "oops" if t < 62.4 else "happy"
    elif t < 67.0:
        x, mood = 780, "dizzy"
        lean = 20 * math.sin(t * 24)
        wr = 1 - ease((t - 65.2) / 1.4)
        h = hop(t, 65.4, 0.5, 26) + hop(t, 66.2, 0.5, 26)
    elif t < 69.2:
        x, mood = 780, "dizzy"
        lean = 8 * math.sin(t * 6)
    elif t < 70.8:
        x, run, mood = seg(t, 69.2, 70.8, 780, NT), t, "happy"
    elif t < 126.0:
        mood = "smile"
        if 82.0 < t < 88.6 or 102.0 < t < 103.6 or t > 106.0:
            mood = "happy"
        elif 103.6 < t < 106.0:
            mood = "sad"
    elif t < 127.4:
        x, run, mood = seg(t, 126.0, 127.4, NT, NPOST), t, "happy"
    elif t < 146.0:
        x, mood = (NPOST if t < 138.4 else seg(t, 138.4, 139.4, NPOST, NF)), "happy"
        h = hop(t, 128.6, 0.7, 60) + hop(t, 138.4, 0.5, 26)
        if 128.0 < t < 129.4:
            lean = -24 * math.sin(math.pi * (t - 128.0) / 1.4)
    else:
        x, mood, h = NF, "happy", dance(t, 0.0, 10)
    return x, h, mood, lean, run, wr


def lulu_state(t):
    """x, mood, lift, lean, walk"""
    x, mood, lift, lean, walk = LT, "smile", 0.0, 0.0, 0.0
    if t < 9.0:
        mood, lift = "happy", 4 * abs(math.sin(t * 4.2 + 1.5))
    elif t < 31.2:
        mood = "happy"
        if 20.2 < t < 21.6:
            mood = "oops"
        if 24.0 < t < 25.0:
            lean = 14 * math.sin(t * 30)
            mood = "closed"
    elif t < 49.0:
        mood = "smile" if t > 33.0 else "happy"
        if 31.2 < t < 33.0:
            lean = 10 * math.sin(math.pi * (t - 31.2) / 1.8)
        if 40.8 < t < 42.0:
            mood = "oops"
    elif t < 53.4:
        mood = "sad"
    elif t < 115.6:
        mood = "smile"
        if 60.6 < t < 65.0 or 81.6 < t < 90.4 or 102.0 < t < 103.6 or t > 106.0:
            mood = "happy"
        elif 103.6 < t < 106.0:
            mood = "sad"
        if 87.8 < t < 88.6:
            lean = 10 * math.sin(t * 28)
    elif t < 117.8:
        x, walk, mood = seg(t, 115.6, 117.8, LT, 960), t, "happy"
    elif t < 136.0:
        x, mood = 960, "happy"
        if 117.8 < t < 118.8:
            lean = 30 * math.sin(math.pi * (t - 117.8) / 1.0)
    elif t < 138.6:
        x, walk, mood = seg(t, 136.0, 138.6, 960, LF2), t, "happy"
    else:
        x, mood = LF2, "happy"
        if t > 146.0:
            lift = dance(t, 0.4, 8)
    return x, mood, lift, lean, walk


def pumpkin_state(t):
    """None (dans la maison) ou dict(x, lift, mood, lean, run, crouch, snowy)"""
    st = dict(x=PKX, lift=0.0, mood="smile", lean=0.0, run=0.0, crouch=0.0, snowy=0.0)
    if t < 38.4:
        return None
    if t < 40.6:
        st.update(x=seg(t, 38.4, 40.6, DOOR[0], PKX), run=t, mood="oops")
    elif t < 92.0:
        st["mood"] = "sad"
        if 55.0 < t < 56.4 or 62.6 < t < 65.0 or 82.0 < t < 92.0:
            st["mood"] = "happy"
        elif 56.4 < t < 62.6:
            st["mood"] = "oops"
    elif t < 94.6:
        st.update(x=seg(t, 92.0, 94.6, PKX, 960), run=t, mood="happy")
    elif t < 96.4:
        st.update(x=960, mood="happy", crouch=ease((t - 94.6) / 0.4))
        if t > 95.4:
            st["lean"] = 5 * math.sin(t * 30)
    elif t < 97.4:
        x, y = arc_pos(t, 96.4, 97.4, (960, 0), (1050, 0), 120)
        st.update(x=x, lift=-y, mood="happy")
    elif t < 106.4:
        st.update(x=1050, mood="happy", snowy=1.0)
        if t > 103.6:
            st["mood"] = "sad"
        if 105.4 < t < 106.4:
            st["lean"] = 12 * math.sin(t * 30)
            st["snowy"] = 1 - ease((t - 105.4) / 0.9)
            st["mood"] = "closed"
    elif t < 109.0:
        st.update(x=seg(t, 106.4, 109.0, 1050, PKX), run=t, mood="smile")
    else:
        st["mood"] = "happy" if t > 112.0 else "smile"
        if 132.4 < t < 138.0:
            st["lean"] = 5 * math.sin(t * 12)
        if t > 146.0:
            st["lift"] = dance(t, 0.8, 8)
    return st


HOVER = lambda t: (800 + 50 * math.sin(t * 1.2), 250 + 12 * math.sin(t * 2.6))
HIGH = (700, 170)
PCX, PCY, PRX, PRY = PINEX, 420, 100, 30     # ronde de Flutter autour du petit sapin


def orbit(t, t0, sgn, per=1.3):
    a = sgn * (t - t0) * 2 * math.pi / per
    return PCX + PRX * math.cos(a), PCY + PRY * math.sin(a)


def flutter_state(t, ltop, fpos):
    """(x, y, wing_speed)"""
    if t < 27.0:
        return None
    if t < 29.0:
        g = (t - 27.0) / 2.0
        a, b = (1340, 140), HOVER(29.0)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16
    if t < 71.8:
        return HOVER(t) + (14,)
    if t < 72.6:
        return toward(t, 71.8, 72.6, HOVER(71.8), orbit(72.6, 72.6, 1)) + (16,)
    if t < 77.8:
        return orbit(t, 72.6, 1, 1.3 - 0.5 * clamp01((t - 72.6) / 5)) + (20,)
    stop = (PCX + 120, PCY - 40)
    if t < 78.2:
        return toward(t, 77.8, 78.2, orbit(77.8, 72.6, 1, 0.8), stop) + (20,)
    seat = (ltop[0], ltop[1] + 16)
    if t < 79.8:
        return stop[0] + 4 * math.sin(t * 20), stop[1], 8
    if t < 81.6:
        g = (t - 79.8) / 1.8
        x, y = toward(t, 79.8, 81.6, stop, seat)
        a = g * 4 * math.pi
        return x + 50 * (1 - g) * math.sin(a), y - 50 * (1 - g) * (1 - math.cos(a)) * 0.6, 30
    if t < 88.6:
        return seat[0], seat[1], 5
    if t < 89.6:
        return toward(t, 88.6, 89.6, seat, HOVER(89.6)) + (14,)
    if t < 104.8:
        return HOVER(t) + (14,)
    if t < 105.8:
        return toward(t, 104.8, 105.8, HOVER(104.8), HIGH) + (16,)
    if t < 120.0:
        return HIGH[0] + 30 * math.sin(t * 1.4), HIGH[1] + 8 * math.sin(t * 2.8), 14
    if t < 121.0:
        return toward(t, 120.0, 121.0, (HIGH[0] + 30 * math.sin(120 * 1.4), HIGH[1]), orbit(121.0, 121.0, -1)) + (16,)
    if t < 124.9:
        return orbit(t, 121.0, -1) + (18,)
    if t < 125.8:
        return toward(t, 124.9, 125.8, orbit(124.9, 121.0, -1), (900, 330)) + (14,)
    if t < 139.0:
        return 900 + 30 * math.sin(t * 1.3), 330 + 10 * math.sin(t * 2.6), 14
    end = fpos(t)
    if t < 140.4:
        return toward(t, 139.0, 140.4, (900 + 30 * math.sin(139 * 1.3), 330), end) + (14,)
    return end[0], end[1], 12


def flutter_end(t):
    return 790 + 10 * math.sin(t * 1.6), 440 + 10 * math.sin(t * 2.4)


# ---------------------------------------------------------------- la laine
POSTL = [(POSTX, 583), (POSTX, 600)]
PINEL = [(PINEX, 590), (PINEX, 606), (PINEX, 622)]
BALL_BUSH = (BUSHX - 6, 522)
BALL_DOWN = (1060, 628)


def loops_left(t):
    pine_n = 3 - sum(1 for te in (122.3, 123.6, 124.9) if t >= te)
    post_n = 0 if t >= 129.0 else 2
    bush = t < 118.4
    return post_n, pine_n, bush


def yarn_points(t):
    post_n, pine_n, bush = loops_left(t)
    pts = [(BASKET[0] + 20, BASKET[1] - 8), (300, 652)]
    pts += [(POSTX - 12, 596), (POSTX + 12, 594)] if post_n else [(POSTX, 655)]
    pts += [(560, 664), (720, 670)]
    pts += [(PINEX - 12, 612), (PINEX + 12, 614)] if pine_n else [(PINEX, 662)]
    pts += [(990, 664)]
    pts += [(BUSHX - 64, 590), BALL_BUSH] if bush else [BALL_DOWN]
    return pts


def polylen(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def cut(pts, s):
    """Les points de la ligne jusqu'à la longueur s."""
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if s <= L:
            g = s / L if L else 0
            out.append((lerp(a[0], b[0], g), lerp(a[1], b[1], g)))
            return out
        out.append(b)
        s -= L
    return out


WIND0, WIND1 = 132.4, 138.0


def ball_state(t, pk):
    """(x, y, r, rot) de la pelote."""
    if t < 94.0:
        return BALL_BUSH[0], BALL_BUSH[1], 22, 0.0
    if t < 96.4:
        return BALL_BUSH[0] + 5 * math.sin(t * 22), BALL_BUSH[1], 22, 0.3 * math.sin(t * 22)
    if t < 97.4:
        x, y = arc_pos(t, 96.4, 97.4, BALL_BUSH, BALL_BUSH, 70)
        return x, y, 22, t * 6
    if t < 118.4:
        return BALL_BUSH[0], BALL_BUSH[1], 22, 0.0
    if t < 119.0:
        x, y = arc_pos(t, 118.4, 119.0, BALL_BUSH, BALL_DOWN, 30)
        return x, y, 22, -t * 8
    if t < WIND0:
        return BALL_DOWN[0], BALL_DOWN[1], 22, 0.0
    if t < WIND1:
        pts = yarn_points(t)
        L = polylen(pts)
        s = L * (1 - ease((t - WIND0) / (WIND1 - WIND0)))
        x, y = cut(pts, s)[-1]
        return x, min(y, 640) - 14, 22 + 4 * (1 - s / L), s / 22
    if t < 140.4:
        return pk[0], pk[1] - 52, 26, 0.0
    r = lerp(26, 13, ease((t - 140.4) / 4.4))
    return pk[0] + 50, GY - r, r, 0.0


def draw_yarn(d, t, pk):
    post_n, pine_n, bush = loops_left(t)
    pts = yarn_points(t)
    if WIND0 <= t:
        L = polylen(pts)
        s = L * (1 - ease((t - WIND0) / (WIND1 - WIND0)))
        pts = cut(pts, s)
        if t >= WIND1:
            return
    for a, b in zip(pts, pts[1:]):
        d.line([P(a[0]), P(a[1]), P(b[0]), P(b[1])], fill=YARN, width=P(6))
    for (cx, cy) in POSTL[:post_n]:
        d.arc([P(cx - 17), P(cy - 6), P(cx + 17), P(cy + 6)], 0, 180, fill=YARN, width=P(5))
    for (cx, cy) in PINEL[:pine_n]:
        d.arc([P(cx - 16), P(cy - 6), P(cx + 16), P(cy + 6)], 0, 180, fill=YARN, width=P(5))
    if bush:
        d.arc([P(BUSHX - 64), P(540), P(BUSHX + 64), P(660)], 200, 300, fill=YARN, width=P(5))
        d.arc([P(BUSHX - 50), P(556), P(BUSHX + 60), P(650)], 240, 350, fill=YARN, width=P(5))


def wrap_nuno(d, x, gy, hx, hy, w, t):
    """Nuno emballé comme un cadeau."""
    by = gy - 64
    n = int(w * 4 + 0.5)
    for i in range(n):
        y = by - 26 + i * 16
        d.line([P(x - 54), P(y + 6), P(x + 54), P(y - 6)], fill=YARN, width=P(6))
    if w > 0.3:
        d.line([P(hx - 40), P(hy - 10), P(hx + 40), P(hy + 4)], fill=YARN, width=P(5))
    if w > 0.6:                                               # le nœud sur la tête
        bx, byy = hx, hy - 76
        for sx in (-1, 1):
            d.polygon([(P(bx), P(byy)), (P(bx + sx * 26), P(byy - 14)), (P(bx + sx * 26), P(byy + 14))], fill=YARN)
        circ(d, bx, byy, 7, YARND)


def bow(d, x, y, k=1.0):
    for sx in (-1, 1):
        d.polygon([(P(x), P(y)), (P(x + sx * 16 * k), P(y - 9 * k)), (P(x + sx * 16 * k), P(y + 9 * k))], fill=YARN)
    circ(d, x, y, 5 * k, YARND)


def snow_pile(d, cx, cy, k=1.0):
    blobs = [(-30, 6, 15), (-10, -6, 19), (14, -4, 17), (32, 8, 13), (0, 8, 16)]
    for dx, dy, r in blobs:
        circ(d, cx + dx * k, cy + dy * k, (r + 3) * k, SNOWD)
    for dx, dy, r in blobs:
        circ(d, cx + dx * k, cy + dy * k, r * k, SNOW)
    circ(d, cx - 12 * k, cy - 10 * k, 5 * k, (255, 255, 255))


def snowball(d, x, y, r=20):
    circ(d, x, y, r + 4, (170, 190, 228))
    circ(d, x, y, r, SNOW)
    circ(d, x - r * 0.35, y - r * 0.35, r * 0.25, (255, 255, 255))


SCARF_COLS = [YARN, (255, 215, 80), (120, 205, 170)]


def scarf(d, pts, g, t):
    """La grande écharpe à rayures, qui apparaît le long de pts (g = 0..1)."""
    L = polylen(pts)
    s = L * g
    pts = cut(pts, s)
    n = 0
    for a, b in zip(pts, pts[1:]):
        Ls = math.dist(a, b)
        k = max(1, int(Ls / 18))
        for j in range(k):
            p0 = (lerp(a[0], b[0], j / k), lerp(a[1], b[1], j / k))
            p1 = (lerp(a[0], b[0], (j + 1) / k), lerp(a[1], b[1], (j + 1) / k))
            d.line([P(p0[0]), P(p0[1]), P(p1[0]), P(p1[1])], fill=SCARF_COLS[n % 3], width=P(20))
            n += 1


def snowflakes(d, t, n=28):
    for i in range(n):
        r = random.Random(900 + i)
        x = (r.uniform(0, 1280) + 25 * math.sin(t * r.uniform(0.6, 1.2) + i)) % 1280
        y = (r.uniform(0, 760) + t * r.uniform(28, 50)) % 760 - 20
        circ(d, x, y, r.uniform(3, 5), (255, 255, 255))


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    sun(d, t)
    for bx, y, kk, sp in [(300, 150, 0.7, 8), (900, 110, 0.6, 11)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk,
              lerpc((250, 252, 255), (255, 215, 225), sunset(t)))
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    cottage_door(d, t)
    tops = {}

    nx, nh, nmood, nlean, nrun, nwrap = nuno_state(t)
    lx, lmood, llift, llean, lwalk = lulu_state(t)
    ps = pumpkin_state(t)
    ngy = GY - nh
    nhx, nhy = nx + nlean, ngy - 158
    pk = (ps["x"], GY - ps["lift"]) if ps else (PKX, GY)

    draw_yarn(d, t, pk)
    if not (WIND0 <= t < WIND1) and t < 140.4:               # la pelote (sauf pendant le rembobinage)
        b = ball_state(t, pk)
        yarn_ball(d, b[0], b[1], b[2], b[3])

    tops["lulu"] = lamb(d, lx, GY, t, lmood, talking("lulu", t), False, llift, lwalk, llean)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if nwrap > 0.02:
        wrap_nuno(d, nx, ngy, nhx, nhy, nwrap, t)
        if nwrap > 0.6:
            tops["nuno"] = (tops["nuno"][0], tops["nuno"][1] - 16)
    if ps:
        tops["pumpkin"] = kitten(d, ps["x"], GY, t, ps["mood"], talking("pumpkin", t), ps["lift"], ps["lean"],
                                 ps["run"], ps["crouch"])
        if ps["snowy"] > 0.02:
            snow_pile(d, tops["pumpkin"][0], tops["pumpkin"][1] + 18, 0.8 * ps["snowy"])
            for sx in (-1, 1):
                d.arc([P(tops["pumpkin"][0] + sx * 30 - 14), P(tops["pumpkin"][1] + 26),
                       P(tops["pumpkin"][0] + sx * 30 + 14), P(tops["pumpkin"][1] + 50)], 0, 360,
                      fill=YARN, width=P(4))
            tops["pumpkin"] = (tops["pumpkin"][0], tops["pumpkin"][1] - 14)

    # la boule de neige : sur la tête de Nuno, puis sur celle de Lulu
    if 11.3 <= t < 19.4:
        snowball(d, nhx, nhy - 74 - 6 * abs(math.sin(t * 5)), 22)
        tops["nuno"] = (tops["nuno"][0], tops["nuno"][1] - 40)
    elif 19.4 <= t < 20.2:
        x, y = arc_pos(t, 19.4, 20.2, (nhx, nhy - 74), (tops["lulu"][0], tops["lulu"][1] - 6), 120)
        snowball(d, x, y, 22)
    elif 20.2 <= t < 24.4:
        snowball(d, tops["lulu"][0] + 3 * math.sin(t * 30) * (1 if t > 24.0 else 0), tops["lulu"][1] - 6, 22)
        tops["lulu"] = (tops["lulu"][0], tops["lulu"][1] - 30)

    if (WIND0 <= t < WIND1) or t >= 140.4:
        b = ball_state(t, pk)
        yarn_ball(d, b[0], b[1], b[2], b[3])

    # les aiguilles à tricoter, puis la grande écharpe
    if 140.4 <= t < 145.0 and ps:
        cx, cy = tops["pumpkin"][0], tops["pumpkin"][1] + 98
        a = 0.35 * math.sin(t * 24)
        piece = lerp(6, 60, ease((t - 140.4) / 4.4))
        for j in range(int(piece / 10) + 1):
            d.rectangle([P(cx - 22), P(cy + j * 10), P(cx + 22), P(cy + j * 10 + 10)], fill=SCARF_COLS[j % 3])
        for sx in (-1, 1):
            ang = sx * (0.7 + a * sx)
            x0, y0 = cx - sx * 50 * math.cos(ang), cy - 50 * abs(math.sin(ang)) + 6
            d.line([P(x0), P(y0), P(cx + sx * 34 * math.cos(ang)), P(cy + 34 * abs(math.sin(ang)) - 6)],
                   fill=(120, 110, 150), width=P(7))
            circ(d, x0, y0, 7, (255, 215, 80))
        for k in range(3):
            ph = (t * 1.5 + k / 3) % 1
            star(d, cx + 50 * math.cos(k * 2.1 + t * 3), cy - 10 + 40 * math.sin(k * 2.1 + t * 3),
                 9 * math.sin(math.pi * ph), t * 4, (255, 230, 120))

    fp = flutter_state(t, tops["lulu"], flutter_end)
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
        if 72.6 <= t < 79.8:                                  # le fil qui part du sapin
            d.line([P(PINEX), P(560), P(fp[0]), P(fp[1] + 10)], fill=YARN, width=P(4))
        if 77.8 <= t < 88.4:
            bow(d, fp[0], fp[1] + 22, 1.0)

    if t >= 144.6 and ps:                                     # l'écharpe pour tous les amis
        g = ease((t - 144.6) / 1.4)
        pts = [(tops["pumpkin"][0] - 30, tops["pumpkin"][1] + 102), (tops["pumpkin"][0] + 30, tops["pumpkin"][1] + 106),
               (tops["nuno"][0] - 40, ngy - 112), (tops["nuno"][0] + 40, ngy - 108),
               (tops["lulu"][0] - 26, tops["lulu"][1] + 84), (tops["lulu"][0] + 20, tops["lulu"][1] + 86)]
        if fp:
            pts.append((fp[0], fp[1] + 20))
        scarf(d, pts, g, t)

    # ---------------- effets
    if 11.0 < t < 12.0:
        splash_stars(d, nhx, nhy - 74, (t - 11.0) / 1.0, 6, 30, (190, 220, 255))
    if 24.2 < t < 25.4:                                       # Lulu s'ébroue
        for i in range(10):
            a = i * 2 * math.pi / 10
            g = (t - 24.2) / 1.2
            circ(d, tops["lulu"][0] + (40 + 90 * g) * math.cos(a), tops["lulu"][1] + 10 + (40 + 90 * g) * math.sin(a),
                 8 * (1 - g) + 1, SNOW)
    if 27.4 < t < 28.6 and fp:
        splash_stars(d, fp[0], fp[1], (t - 27.4) / 1.2, 6, 26)
    if 57.6 < t < 58.6:
        splash_stars(d, 960, GY - 120, (t - 57.6) / 1.0, 8, 40, YARN)
    if 77.6 < t < 78.6 and fp:
        splash_stars(d, fp[0], fp[1], (t - 77.6) / 1.0, 6, 30, YARN)
    if 81.4 < t < 82.4:
        splash_stars(d, tops["lulu"][0], tops["lulu"][1] + 10, (t - 81.4) / 1.0, 6, 30)
    if 88.2 < t < 89.2 and fp:
        splash_stars(d, fp[0], fp[1], (t - 88.2) / 1.0, 6, 26, YARN)
    if 97.4 < t < 98.6:                                       # plouf dans la neige
        g = (t - 97.4) / 1.2
        for i in range(12):
            a = math.pi + i * math.pi / 11
            circ(d, 1050 + (50 + 110 * g) * math.cos(a), GY - 60 + (40 + 90 * g) * math.sin(a), 9 * (1 - g) + 1, SNOW)
    if 106.0 < t < 107.4 and fp:
        splash_stars(d, fp[0], fp[1], (t - 106.0) / 1.4, 8, 30)
    if 118.4 < t < 119.4:
        splash_stars(d, BALL_DOWN[0], BALL_DOWN[1], (t - 118.4) / 1.0, 6, 26)
    for te, (cx, cy) in zip((122.3, 123.6, 124.9), reversed(PINEL)):
        if te < t < te + 0.8:
            splash_stars(d, cx, cy, (t - te) / 0.8, 6, 20, YARN)
    if 129.0 < t < 130.0:
        splash_stars(d, POSTX, 590, (t - 129.0) / 1.0, 8, 30, YARN)
    if 138.2 < t < 139.4 and ps:
        splash_stars(d, pk[0], GY - 60, (t - 138.2) / 1.2, 8, 40)
    if 144.6 < t < 146.2:
        splash_stars(d, 560, 520, (t - 144.6) / 1.6, 12, 90)
    snowflakes(d, t, 22 if t < 146 else 30)
    if t > 146.4:                                             # petits cœurs et étoiles pendant la fête
        for i in range(12):
            r = random.Random(i * 13 + 5)
            x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.5 + i)) % 1280
            y = (r.uniform(-100, 400) + (t - 146.4) * r.uniform(40, 70)) % 460 - 20
            star(d, x, y, r.uniform(5, 8), t * 2 + i, RAINB[i % 5])

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "pumpkin", "flutter"):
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
