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


# ---------------------------------------------------------------- monde : le ruisseau et le pont-tronc, matin d'été
LX0, NX0, KX0 = 130, 300, 425               # places de Lulu, Nuno et Kiki (rive gauche)
FLX = 235                                   # la grande fleur rose que Nuno renifle
LA, LB = 470, 795                           # le pont-tronc : bout gauche, bout droit
LC, LH = (LA + LB) / 2, (LB - LA) / 2
LOG_Y = 640                                 # dessus du tronc (au milieu)
HOUSEX = 1215                               # la maison-souche de Kiki (rive droite)
G1, G2, G3 = (110, 195, 80), (125, 208, 90), (150, 222, 110)
WATER, WATERD, WATERL = (90, 175, 235), (70, 150, 215), (175, 225, 252)


def stream_x(y):
    f = (y - 588) / 132
    return lerp(545, 470, f), lerp(715, 800, f)


def sky_grad(d, top, bot):
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 8) / 7
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))


def mountains(d):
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


def sunflower(d, x, y, h):
    d.line([P(x), P(y), P(x), P(y - h)], fill=(80, 150, 60), width=P(7))
    for sx in (-1, 1):
        ell(d, x + sx * 16, y - h * 0.45, 16, 7, (90, 165, 65))
    for k in range(12):
        a = k * 2 * math.pi / 12
        ell(d, x + 26 * math.cos(a), y - h + 26 * math.sin(a), 11, 11, (255, 205, 40))
    circ(d, x, y - h, 18, (140, 85, 40))
    circ(d, x - 5, y - h - 5, 5, (170, 110, 55))


def stump_house(d):
    x0, x1, top = HOUSEX - 68, HOUSEX + 68, 478
    d.polygon([(P(x0 - 18), P(655)), (P(x1 + 18), P(655)), (P(x1), P(600)), (P(x0), P(600))], fill=(105, 72, 46))
    d.rectangle([P(x0), P(top), P(x1), P(652)], fill=(140, 98, 62))
    d.rectangle([P(x0), P(top), P(x0 + 22), P(652)], fill=(115, 80, 50))
    for y in (520, 575, 625):
        d.arc([P(x1 - 46), P(y), P(x1 - 14), P(y + 22)], 200, 340, fill=(110, 75, 48), width=P(4))
    ell(d, HOUSEX, top, 68, 16, (215, 175, 120))
    for r in (48, 30, 14):
        d.ellipse([P(HOUSEX - r), P(top - r * 0.24), P(HOUSEX + r), P(top + r * 0.24)], outline=(175, 135, 90),
                  width=P(3))
    for dx in (-50, -30, 40, 58):                       # brins d'herbe sur le toit
        d.line([P(HOUSEX + dx), P(top - 4), P(HOUSEX + dx - 4), P(top - 18)], fill=(90, 165, 70), width=P(3))
    # porte ronde rouge
    dx, dy = HOUSEX - 18, 652
    d.pieslice([P(dx - 28), P(dy - 92), P(dx + 28), P(dy - 36)], 180, 360, fill=(215, 70, 70))
    d.rectangle([P(dx - 28), P(dy - 64), P(dx + 28), P(dy)], fill=(215, 70, 70))
    d.line([P(dx), P(dy - 90), P(dx), P(dy)], fill=(180, 50, 55), width=P(3))
    circ(d, dx + 15, dy - 32, 4, (255, 210, 70))
    # fenêtre ronde
    circ(d, HOUSEX + 38, 535, 20, (110, 75, 48))
    circ(d, HOUSEX + 38, 535, 16, (255, 230, 140))
    d.line([P(HOUSEX + 22), P(535), P(HOUSEX + 54), P(535)], fill=(110, 75, 48), width=P(3))
    d.line([P(HOUSEX + 38), P(519), P(HOUSEX + 38), P(551)], fill=(110, 75, 48), width=P(3))
    for fx, c in [(HOUSEX - 70, (255, 150, 190)), (HOUSEX + 60, (255, 220, 70)), (HOUSEX + 20, (190, 140, 240))]:
        flower(d, fx, 650, 7, c)


def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky_grad(d, (100, 180, 245), (210, 238, 252))
    mountains(d)
    for cx, cy, rx, ry, c in [(150, 610, 330, 80, (150, 205, 115)), (640, 615, 360, 70, (140, 200, 105)),
                              (1120, 610, 330, 85, (150, 205, 115))]:
        ell(d, cx, cy, rx, ry, c)
    for x, hh in [(40, 120), (120, 150), (380, 115), (860, 130), (930, 160), (1060, 120)]:
        pine(d, x, 598, hh)
    d.rectangle([0, P(588), int(W * S), int(H * S)], fill=G1)
    for i in range(4):
        d.rectangle([0, P(610 + i * 27), int(W * S), int(H * S)], fill=lerpc(G2, G3, i / 3))
    rng = random.Random(7)
    for _ in range(90):
        x, y = rng.uniform(0, 1280), rng.uniform(598, 718)
        a, b = stream_x(y)
        if a - 30 < x < b + 30:
            continue
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(90, 165, 70), width=P(3))
        d.line([P(x), P(y), P(x + 4), P(y - 8)], fill=(90, 165, 70), width=P(3))
    for x, h in [(20, 120), (1110, 95)]:
        sunflower(d, x, 600, h)
    cols = [(255, 255, 255), (255, 150, 190), (190, 140, 240), (255, 220, 70), (120, 180, 255)]
    for i in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(672, 716)
        a, b = stream_x(y)
        if a - 30 < x < b + 30:
            continue
        flower(d, x, y, rng.uniform(5, 8), cols[i % 5])
    # le ruisseau (il coule vers nous)
    pts = [(P(stream_x(y)[0] - 10), P(y)) for y in (588, 720)]
    d.polygon([(P(545 - 8), P(588)), (P(715 + 8), P(588)), (P(800 + 18), P(720)), (P(470 - 18), P(720))],
              fill=(95, 150, 70))
    d.polygon([(P(545), P(588)), (P(715), P(588)), (P(800), P(720)), (P(470), P(720))], fill=WATER)
    d.polygon([(P(585), P(588)), (P(675), P(588)), (P(730), P(720)), (P(540), P(720))], fill=WATERD)
    for x, y, r in [(530, 610, 8), (722, 618, 9), (480, 700, 13), (792, 690, 12), (500, 655, 10), (775, 650, 9)]:
        circ(d, x, y, r, (150, 150, 160))
        circ(d, x - r * 0.3, y - r * 0.3, r * 0.45, (190, 190, 200))
    stump_house(d)
    return img


BACK = make_back()


def stream_anim(d, t):
    for i in range(12):
        y = 592 + ((i * 23 + t * 45) % 126)
        a, b = stream_x(y)
        x0 = a + 20 + (i * 47) % max(10, int(b - a - 60))
        d.line([P(x0), P(y), P(x0 + 18), P(y)], fill=WATERL, width=P(3))


# ---------------------------------------------------------------- le pont-tronc qui bouge
def wob(t):
    w = 0.0
    if 44.2 < t < 46.6:
        w += 9 * math.sin((t - 44.2) * 11) * math.sin(math.pi * (t - 44.2) / 2.4)
    if 54.8 < t < 59.6:
        env = clamp01((t - 54.8) / 2.4) * clamp01((59.6 - t) / 0.6)
        w += (5 + 15 * env) * math.sin(t * 9)
    if 96.4 < t < 98.8:
        w += 11 * math.sin((t - 96.4) * 12) * math.sin(math.pi * (t - 96.4) / 2.4)
    return w


def log_y(x, t):
    return LOG_Y + wob(t) * (x - LC) / LH


def bridge(d, t):
    w = wob(t)
    ya, yb = LOG_Y - w, LOG_Y + w
    th = 28
    d.polygon([(P(LA), P(ya)), (P(LB), P(yb)), (P(LB), P(yb + th)), (P(LA), P(ya + th))], fill=(130, 88, 55))
    d.polygon([(P(LA), P(ya)), (P(LB), P(yb)), (P(LB), P(yb + 8)), (P(LA), P(ya + 8))], fill=(160, 112, 70))
    d.polygon([(P(LA), P(ya + th - 7)), (P(LB), P(yb + th - 7)), (P(LB), P(yb + th)), (P(LA), P(ya + th))],
              fill=(100, 68, 42))
    for j, xx in enumerate((540, 610, 690, 750)):
        yy = log_y(xx, t) + 13
        d.line([P(xx), P(yy), P(xx + 22), P(yy)], fill=(105, 72, 45), width=P(3))
    circ(d, 655, log_y(655, t) + 4, 7, (95, 160, 70))         # un peu de mousse
    for x, y in ((LA, ya), (LB, yb)):
        ell(d, x, y + th / 2, 11, th / 2 + 1, (110, 75, 48))
        ell(d, x, y + th / 2, 8, th / 2 - 3, (215, 175, 120))
        ell(d, x, y + th / 2, 3, 4, (170, 130, 85))
    if abs(w) > 3:                                     # petits traits « ça bouge ! »
        for x, y in ((LA - 26, ya), (LB + 26, yb)):
            for k in (-1, 1):
                d.arc([P(x - 14), P(y - 6 + k * 10), P(x + 14), P(y + 6 + k * 10)], 200 if k < 0 else 20,
                      340 if k < 0 else 160, fill=(255, 255, 255), width=P(3))


def water_feet(d, x, gy, t):
    """L'eau autour des pattes de Nuno quand il est dans le ruisseau."""
    ell(d, x, gy - 6, 74, 15, WATER)
    ell(d, x, gy - 8, 64, 10, WATERL)
    for k in range(2):
        u = ((t * 0.9 + k * 0.5) % 1)
        d.ellipse([P(x - 70 - 40 * u), P(gy - 10 - 6 * u), P(x + 70 + 40 * u), P(gy + 6 + 6 * u)],
                  outline=lerpc(WATERL, WATER, u), width=P(3))


def splash(d, x, y, g):
    if not (0 <= g <= 1):
        return
    for i in range(10):
        a = math.pi * (0.1 + 0.8 * i / 9)
        r = 30 + 110 * g
        circ(d, x - r * math.cos(a), y - r * math.sin(a) * 1.2 + 120 * g * g, 9 * (1 - g) + 2, (130, 200, 255))


# ---------------------------------------------------------------- petits effets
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
        x = 760 + rad * math.cos(ang) * 1.2
        y = 320 + rad * 0.5 * math.sin(ang) - 60
        if i % 3 == 0:
            star(d, x, y, 9, a * 3 + i, cols[i % 6])
        else:
            ell(d, x, y, 7 * abs(math.cos(a * 4 + i)) + 2, 5, cols[i % 6])


def music_notes(d, x, y, t, t0):
    cols = [(255, 120, 170), (120, 170, 255), (255, 200, 60), (170, 120, 240)]
    for k in range(6):
        ts = t0 + k * 0.55
        if t < ts:
            continue
        u = ((t - ts) % 3.3) / 3.3
        nx = x + (k % 2 * 2 - 1) * (30 + 90 * u) + 15 * math.sin(u * 8 + k)
        ny = y - 30 - 170 * u
        c = cols[k % 4]
        ell(d, nx, ny, 9, 7, c)
        d.line([P(nx + 8), P(ny), P(nx + 8), P(ny - 30)], fill=c, width=P(4))
        d.line([P(nx + 8), P(ny - 30), P(nx + 20), P(ny - 22)], fill=c, width=P(4))


def petal(d, x, y, rot, col=(255, 140, 185)):
    c, s = math.cos(rot), math.sin(rot)
    d.polygon([(P(x + 9 * c), P(y + 9 * s)), (P(x - 5 * s), P(y + 5 * c)), (P(x - 9 * c), P(y - 9 * s)),
               (P(x + 5 * s), P(y - 5 * c))], fill=col)


PET_WOOL = [(-30, -14), (-6, -26), (18, -12), (-44, 6), (4, 6), (30, 2), (-20, 14)]


def big_flower(d, t):
    x, top = FLX, 548
    d.line([P(x), P(650), P(x), P(top)], fill=(80, 150, 60), width=P(7))
    ell(d, x - 16, 610, 16, 7, (90, 165, 65))
    ell(d, x + 15, 590, 15, 6, (90, 165, 65))
    sway = 3 * math.sin(t * 1.5)
    if t < 11.6:
        for k in range(6):
            a = k * 2 * math.pi / 6 + 0.3
            circ(d, x + sway + 17 * math.cos(a), top + 17 * math.sin(a), 13, (255, 140, 185))
    circ(d, x + sway, top, 11, (255, 215, 60))


def petals(d, t, lhead):
    """Les pétales : ACHOO ! ils volent sur la laine de Lulu, puis s'envolent quand Flutter arrive."""
    if t < 11.6 or t > 25.0:
        return
    lx = LX0
    cy = GY - 80
    for i, (dx, dy) in enumerate(PET_WOOL):
        tx, ty = lx + dx, cy + dy
        if t < 12.4:
            g = ease((t - 11.6 - i * 0.04) / 0.7)
            x = lerp(FLX, tx, g)
            y = lerp(548, ty, g) - 50 * math.sin(math.pi * g)
            rot = t * 8 + i
        elif t < 22.2:
            x, y, rot = tx, ty, i
        else:
            a = t - 22.2 - i * 0.08
            if a < 0:
                x, y, rot = tx, ty, i
            else:
                x = tx + 160 * a + 20 * math.sin(a * 5 + i)
                y = ty - 110 * a + 15 * math.cos(a * 4 + i)
                rot = a * 6 + i
        petal(d, x, y, rot)


def sneeze_puff(d, t, ntop):
    if not (11.5 < t < 12.5):
        return
    g = (t - 11.5) / 1.0
    nx, ny = ntop[0] - 10, ntop[1] + 84
    for k in range(4):
        circ(d, nx - 30 - 90 * g - k * 22, ny - 6 + k * 6, (14 + 6 * k) * (1 - g * 0.6), (255, 255, 255))


def strawberry(d, x, y, k=1.0):
    d.polygon([(P(x - 14 * k), P(y - 6 * k)), (P(x + 14 * k), P(y - 6 * k)), (P(x), P(y + 18 * k))],
              fill=(220, 45, 60))
    circ(d, x - 7 * k, y - 4 * k, 8 * k, (220, 45, 60))
    circ(d, x + 7 * k, y - 4 * k, 8 * k, (220, 45, 60))
    for dx, dy in ((-6, 0), (5, 2), (0, 8), (-2, -5)):
        circ(d, x + dx * k, y + dy * k, 1.5 * k, (255, 230, 120))
    for a in (-0.7, 0, 0.7):
        d.line([P(x), P(y - 11 * k), P(x + 12 * k * math.sin(a)), P(y - 11 * k - 7 * k * math.cos(a))],
               fill=(70, 160, 70), width=max(1, P(4 * k)))


def basket(d, x, y, t, open_=False):
    d.arc([P(x - 22), P(y - 30), P(x + 22), P(y + 10)], 180, 360, fill=(150, 100, 55), width=P(5))
    if not open_:
        for dx in (-10, 3, 12):
            circ(d, x + dx, y - 4, 7, (220, 45, 60))
    d.polygon([(P(x - 26), P(y - 6)), (P(x + 26), P(y - 6)), (P(x + 20), P(y + 22)), (P(x - 20), P(y + 22))],
              fill=(195, 140, 80))
    for yy in (2, 12):
        d.line([P(x - 23), P(y + yy), P(x + 23), P(y + yy)], fill=(160, 110, 60), width=P(3))
    d.rectangle([P(x - 26), P(y - 8), P(x + 26), P(y - 2)], fill=(235, 90, 100))       # petit tissu rose


def friend_butterflies(d, t, t0):
    cols = [((255, 120, 180), (255, 200, 230)), ((110, 170, 255), (190, 225, 255)), ((180, 120, 240), (225, 200, 255)),
            ((255, 200, 60), (255, 240, 160))]
    for i, (c1, c2) in enumerate(cols):
        a = t - t0 - i * 0.3
        if a < 0:
            continue
        g = ease(a / 2.0)
        cx = 760 + 330 * math.sin(a * 0.9 + i * 1.6)
        cy = 280 + 70 * math.sin(a * 1.7 + i)
        sx = -80 if i % 2 == 0 else 1360
        butterfly(d, lerp(sx, cx, g), lerp(200 + 40 * i, cy, g), t + i, 0.9, c1, c2)


# ---------------------------------------------------------------- l'invitée : Kiki la petite souris
MB, MBD, MBL = (190, 175, 168), (150, 136, 130), (246, 234, 222)
MPINK = (255, 175, 190)


def mouse(d, x, fy, t, mood="smile", talk=0.0, walk=0.0, shiver=0.0, hold=True, open_=False, sit=False):
    """Kiki la petite souris (de face), noeud bleu sur l'oreille, panier de fraises. Renvoie le haut de la tête."""
    x += shiver * 3 * math.sin(t * 40)
    # queue rose
    pts = []
    for k in range(14):
        u = k / 13
        pts.append((x + 18 + 60 * u, fy - 14 - 40 * u + 12 * math.sin(u * 6 + t * 3)))
    for (a, b), (c, e) in zip(pts, pts[1:]):
        d.line([P(a), P(b), P(c), P(e)], fill=(240, 150, 165), width=P(5))
    # pieds
    for sx in (-1, 1):
        lift = max(0, math.sin(walk * 14 + (0 if sx < 0 else math.pi))) * 7 if walk else 0
        ell(d, x + sx * 13, fy - 5 - lift, 12, 6, (240, 150, 165))
    by = fy - 36
    ell(d, x, by, 30, 33, MBD)
    ell(d, x, by - 1, 28, 31, MB)
    ell(d, x, by + 4, 18, 22, MBL)
    hx, hy = x, by - 50
    # oreilles
    for sx in (-1, 1):
        circ(d, hx + sx * 30, hy - 24, 23, MBD)
        circ(d, hx + sx * 30, hy - 24, 20, MB)
        circ(d, hx + sx * 30, hy - 23, 14, MPINK)
    # noeud bleu sur l'oreille gauche
    bx, byy = hx - 40, hy - 46
    d.polygon([(P(bx), P(byy)), (P(bx - 15), P(byy - 10)), (P(bx - 15), P(byy + 10))], fill=(70, 140, 235))
    d.polygon([(P(bx), P(byy)), (P(bx + 15), P(byy - 10)), (P(bx + 15), P(byy + 10))], fill=(70, 140, 235))
    circ(d, bx, byy, 5, (120, 180, 255))
    circ(d, hx, hy, 28, MBD)
    circ(d, hx, hy - 1, 26, MB)
    ell(d, hx, hy + 12, 17, 12, MBL)
    eyes(d, hx, hy - 4, 10, 6, mood, t, 2.1)
    circ(d, hx, hy + 9, 5, (240, 120, 140))
    for sx in (-1, 1):                                   # moustaches
        for dy in (-2, 4):
            d.line([P(hx + sx * 12), P(hy + 11 + dy * 0.3), P(hx + sx * 34), P(hy + 8 + dy)], fill=(120, 105, 100),
                   width=max(1, P(2)))
    mouth(d, hx, hy + 18, mood, talk, 5)
    circ(d, hx - 18, hy + 8, 4, (255, 160, 180))
    circ(d, hx + 18, hy + 8, 4, (255, 160, 180))
    if mood == "sad":
        for sx in (-1, 1):
            d.line([P(hx + sx * 15), P(hy - 15), P(hx + sx * 6), P(hy - 12)], fill=INK, width=P(3))
    if hold:
        basket(d, x, by + 6, t, open_)
        for sx in (-1, 1):                               # petites pattes sur l'anse
            circ(d, x + sx * 20, by - 2, 6, MB)
    else:
        for sx in (-1, 1):
            circ(d, x + sx * 22, by + 2, 6, MB)
    return hx, hy - 50


# ---------------------------------------------------------------- états des personnages
def arc_pos(t, t0, t1, a, b, h):
    g = clamp01((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) - h * math.sin(math.pi * g)


def nuno_state(t):
    """nx, gy, mood, lean, run, wet, inwater"""
    nx, gy, mood, lean, run, wet, inw = NX0, GY, "happy", 0.0, 0.0, 0.0, False
    if t < 4.6:
        if 0.6 < t < 3.6:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.5)) * 40
    elif t < 9.0:
        mood = "happy"
    elif t < 10.4:                                       # il se penche vers la fleur
        lean = -40 * ease((t - 9.0) / 0.8)
        mood = "closed" if t > 9.9 else "happy"
    elif t < 11.5:                                       # ah... ah...
        g = (t - 10.4) / 1.1
        lean, mood = lerp(-40, -14, g), "oops"
        gy -= 10 * g
    elif t < 12.3:                                       # ACHOO !
        g = (t - 11.5) / 0.8
        lean, mood = -14 + 40 * math.sin(math.pi * g) * (1 - g), "closed"
        gy -= 10 * (1 - g)
    elif t < 24.0:
        mood = "happy"
        if 15.5 < t < 17.5:
            gy -= bounce(t, 6, 14)
    elif t < 51.8:
        mood = "smile"
        if 46.2 < t < 51.8:
            mood = "sad"
    elif t < 53.8:
        mood = "happy"
        gy -= bounce(t, 7, 10)
    elif t < 54.8:                                       # grand saut par-dessus Kiki, sur le tronc
        nx, gy = arc_pos(t, 53.8, 54.8, (NX0, GY), (540, log_y(540, t)), 130)
        mood = "happy"
    elif t < 56.8:                                       # boing boing sur le tronc
        if t < 55.8:
            nx, gy = arc_pos(t, 54.8, 55.8, (540, 0), (585, 0), 50)
        else:
            nx, gy = arc_pos(t, 55.8, 56.8, (585, 0), (620, 0), 50)
        gy = log_y(nx, t) + gy
        mood = "happy"
    elif t < 58.6:                                       # ça bouge !
        nx, gy, mood = 620, log_y(620, t), "oops"
        lean = 26 * math.sin(t * 9)
    elif t < 59.2:                                       # plouf !
        nx, gy = arc_pos(t, 58.6, 59.2, (620, log_y(620, t)), (640, 705), 40)
        mood, lean = "oops", 0
    elif t < 67.8:
        nx, gy, wet, inw = 640, 705, 1.0, True
        mood = "dizzy" if t < 60.6 else ("oops" if t < 63.6 else "happy")
    elif t < 69.4:                                       # il revient en pataugeant
        nx, gy = lerp(640, 520, ease((t - 67.8) / 1.6)), 702
        run, wet, inw, mood = t, 1.0, True, "happy"
    elif t < 70.2:
        nx, gy = arc_pos(t, 69.4, 70.2, (520, 702), (NX0, GY), 110)
        wet, mood = 1.0, "happy"
    elif t < 111.6:
        nx, mood = NX0, "happy"
        wet = 1.0 - clamp01((t - 70.2) / 10.0)
        if t < 71.4:                                     # il s'ébroue
            lean = 12 * math.sin(t * 30)
            mood = "closed"
        if 80.2 < t < 81.6 or 96.6 < t < 98.6:
            mood = "oops"
        if 90 < t < 96.4:
            mood = "closed" if 91 < t < 95 else "happy"
        if 98.6 < t < 105.4:
            mood = "sad"
    elif t < 112.4:                                      # hop ! dans le ruisseau
        nx, gy = arc_pos(t, 111.6, 112.4, (NX0, GY), (600, 705), 100)
        mood = "happy"
    elif t < 114.6:                                      # il traverse en pataugeant
        nx, gy = lerp(600, 760, ease((t - 112.4) / 2.2)), 702
        run, wet, inw, mood = t, 1.0, True, "happy"
    elif t < 115.2:
        nx, gy = arc_pos(t, 114.6, 115.2, (760, 702), (870, GY), 70)
        wet, mood = 1.0, "happy"
    elif t < 125.0:                                      # il tient le tronc
        nx, lean = 870, -16
        mood = "strain" if t < 118.0 else "happy"
        wet = 1.0 - clamp01((t - 115.2) / 8.0)
    elif t < 126.0:
        nx, gy = arc_pos(t, 125.0, 126.0, (870, GY), (990, GY), 60)
        mood = "happy"
    else:
        nx, mood = 990, "happy"
        if 127.4 < t < 129.0 or t > 141.4:
            gy -= bounce(t, 6, 16)
        if t > 141.4:
            lean = 8 * math.sin(t * 3)
    return nx, gy, mood, lean, run, wet, inw


def lulu_state(t):
    """lx, gy, mood, lift, walk, sing"""
    lx, gy, mood, lift, walk, sing = LX0, GY, "happy", 0.0, 0.0, False
    if t < 5.0:
        lift = bounce(t + 0.5, 3, 8)
    elif t < 11.5:
        mood = "happy"
    elif t < 12.4:
        mood = "oops"
    elif t < 24.0:
        mood = "happy"
        if 18.4 < t < 20.2:
            lift = bounce(t, 6, 10)
    elif t < 46.2:
        mood = "smile"
    elif t < 52.0:
        mood = "sad"
    elif t < 59.0:
        mood = "smile"
    elif t < 62.0:
        mood = "oops"
    elif t < 70.0:
        mood = "happy"
    elif t < 80.4:
        mood = "smile"
    elif t < 90.0:
        mood = "happy"
    elif t < 96.4:                                       # la chanson courageuse
        mood, sing = "closed", True
        lift = bounce(t, 3, 6)
    elif t < 98.6:
        mood = "oops"
    elif t < 105.4:
        mood = "sad"
    elif t < 112.0:
        mood = "happy"
        if 109.4 < t < 110.8:
            lift = bounce(t, 7, 12)
    elif t < 114.0:
        lx, walk, mood = lerp(LX0, 330, ease((t - 112.0) / 2.0)), t, "happy"
    elif t < 119.0:
        lx, mood = 330, "happy"
    elif t < 120.4:                                      # elle monte sur le tronc
        g = ease((t - 119.0) / 1.4)
        lx, walk = lerp(330, 470, g), t
        gy = lerp(GY, log_y(470, t), g)
    elif t < 126.4:                                      # pas à pas sur le tronc
        g = (t - 120.4) / 6.0
        lx, walk = lerp(470, 790, g), t * 0.7
        gy = log_y(lx, t)
        mood = "smile" if t < 123.6 else "happy"
    elif t < 127.4:
        g = ease((t - 126.4) / 1.0)
        lx, walk = lerp(790, 840, g), t
        gy = lerp(log_y(790, t), GY, g)
    else:
        lx, mood = 840, "happy"
        if 127.4 < t < 128.8 or t > 141.4:
            lift = bounce(t + 0.3, 6, 14)
    return lx, gy, mood, lift, walk, sing


def lulu_back(lx, gy, lift):
    return lx - 8, gy - 80 - lift - 22


def kiki_state(t, lst):
    """kx, fy, mood, walk, shiver, lift, on_lulu"""
    kx, fy, mood, walk, shiv, lift, on = KX0, GY, "sad", 0.0, 0.0, 0.0, False
    lx, lgy, _, llift, _, _ = lst
    if t < 24.0:
        mood = "sad" if (t % 6) > 1.0 else "smile"
    elif t < 35.6:
        mood, shiv = "sad", (1.0 if 28.6 < t < 31.0 else 0.0)
    elif t < 39.2:
        mood = "smile"
    elif t < 43.8:
        mood = "sad"
    elif t < 44.4:
        kx, walk = lerp(KX0, 452, ease((t - 43.8) / 0.6)), t
    elif t < 46.4:
        kx, mood, shiv = 452, "oops", 1.0
    elif t < 47.0:
        kx, walk, mood = lerp(452, KX0, ease((t - 46.4) / 0.6)), t, "sad"
    elif t < 52.0:
        mood = "sad"
    elif t < 59.2:
        mood = "smile" if t < 57.2 else "oops"
    elif t < 63.8:
        mood = "oops"
    elif t < 68.2:
        mood = "happy"
    elif t < 70.0:
        mood = "sad"
    elif t < 73.0:
        mood = "smile"
    elif t < 80.4:                                       # Flutter essaie de la soulever
        mood = "happy" if t < 77.8 else "oops"
        lift = clamp01((t - 73.0) / 1.0) * (8 + 6 * math.sin(t * 7))
        if t > 79.2:
            lift += 14 * math.sin(math.pi * (t - 79.2) / 1.2)
    elif t < 81.0:
        mood = "oops"
    elif t < 88.0:
        mood = "happy"
    elif t < 92.6:
        mood = "smile" if t < 91 else "happy"
    elif t < 95.6:                                       # elle ose... pas à pas
        g = (t - 92.6) / 3.0
        kx, walk, mood = lerp(KX0, 540, g), t * 0.6, "smile"
        fy = lerp(GY, log_y(470, t), clamp01((kx - KX0) / 45)) if kx < 470 else log_y(kx, t)
    elif t < 96.4:
        kx, mood = 540, "happy"
        fy = log_y(kx, t)
    elif t < 97.4:
        kx, mood, shiv = 540, "oops", 1.0
        fy = log_y(kx, t)
    elif t < 98.4:                                       # elle repart en courant
        g = ease((t - 97.4) / 1.0)
        kx, walk, mood = lerp(540, 405, g), t * 1.5, "oops"
        fy = lerp(log_y(540, t), GY, g)
    elif t < 105.4:
        kx, mood = 405, "sad"
    elif t < 114.0:
        kx, mood = 405, "happy"
    elif t < 114.8:                                      # hop ! sur le dos de Lulu
        bx, by = lulu_back(lx, lgy, llift)
        kx, fy = arc_pos(t, 114.0, 114.8, (405, GY), (bx, by), 80)
        mood = "happy"
    elif t < 128.0:
        kx, fy = lulu_back(lx, lgy, llift)
        on = True
        mood = "oops" if t < 119.2 else ("closed" if t < 123.6 else "happy")
    elif t < 129.6:                                      # elle descend et court jusqu'à chez elle
        bx, by = lulu_back(lx, lgy, llift)
        if t < 128.6:
            kx, fy = arc_pos(t, 128.0, 128.6, (bx, by), (bx + 90, GY), 50)
        else:
            kx, walk = lerp(bx + 90, 1110, ease((t - 128.6) / 1.0)), t * 1.5
        mood = "happy"
    else:
        kx, mood = 1110, "happy"
        if t > 141.4:
            lift = bounce(t + 0.6, 6, 14)
    return kx, fy, mood, walk, shiv, lift, on


def flutter_state(t, ktop):
    """position (ou None), vitesse des ailes"""
    hover = (600 + 40 * math.sin(t * 1.2), 320 + 15 * math.sin(t * 2.6))
    sp = 14
    if t < 20.4:
        return None, sp
    if t < 22.4:
        g = ease((t - 20.4) / 2.0)
        return (lerp(-60, hover[0], g), lerp(220, hover[1], g) + 30 * math.sin(g * 7)), sp
    if t < 70.4:
        return hover, sp
    grab = (ktop[0] - 4, ktop[1] - 22)
    if t < 71.6:
        g = ease((t - 70.4) / 1.2)
        return (lerp(hover[0], grab[0], g), lerp(hover[1], grab[1], g)), sp
    if t < 80.4:
        return grab, 28
    if t < 87.4:                                         # assise sur la tête de Kiki
        return (ktop[0], ktop[1] + 10), 2 if t < 82 else 4
    if t < 88.6:
        g = ease((t - 87.4) / 1.2)
        return (lerp(ktop[0], hover[0], g), lerp(ktop[1] + 10, hover[1], g)), sp
    if t < 115.0:
        return hover, sp
    lead = (520 + 20 * math.sin(t * 2), 390 + 10 * math.sin(t * 3))
    if t < 116.4:
        g = ease((t - 115.0) / 1.4)
        return (lerp(hover[0], lead[0], g), lerp(hover[1], lead[1], g)), sp
    if t < 119.0:
        return lead, sp
    if t < 127.0:
        lx = lerp(470, 790, clamp01((t - 120.4) / 6.0)) if t > 120.4 else lerp(330, 470, (t - 119.0) / 1.4)
        return (lx + 140 + 15 * math.sin(t * 2), 380 + 12 * math.sin(t * 3)), sp
    end = (920 + 30 * math.sin(t * 1.4), 330 + 12 * math.sin(t * 2.6))
    if t < 128.4:
        g = ease((t - 127.0) / 1.4)
        return (lerp(930, end[0], g), lerp(380, end[1], g)), sp
    if t < 141.4:
        return end, sp
    a = (t - 141.4) * 1.3
    g = ease((t - 141.4) / 1.5)
    return (lerp(end[0], 800 + 220 * math.sin(a), g), lerp(end[1], 300 + 50 * math.sin(2 * a), g)), sp


BERRY_T = [(134.4, "lulu", 140.6), (134.7, "nuno", 139.4), (135.0, "flutter", 141.6), (135.3, "kiki", 142.0)]


def berries(d, t, mouths, src):
    if t < 134.4:
        return
    for t0, who, te in BERRY_T:
        if t < t0 or who not in mouths or t > te + 0.4:
            continue
        tgt = mouths[who]
        g = ease((t - t0) / 0.9)
        x = lerp(src[0], tgt[0], g)
        y = lerp(src[1], tgt[1], g) - 120 * math.sin(math.pi * g)
        k = 1.3 * (1 - clamp01((t - te) / 0.4))
        if k > 0.05:
            strawberry(d, x, y, k)


def scene(t, with_sun=True):
    img = BACK.copy()
    d = ImageDraw.Draw(img)
    sun(d, t)
    for base, y, k, sp in [(300, 150, 0.8, 12), (900, 230, 0.7, 16), (1500, 120, 0.6, 10)]:
        x = (base + t * sp) % 1700 - 200
        plain_cloud(d, x, y, k)
    stream_anim(d, t)
    big_flower(d, t)
    bridge(d, t)

    nx, ngy, nmood, nlean, nrun, nwet, ninw = nuno_state(t)
    lst = lulu_state(t)
    lx, lgy, lmood, llift, lwalk, lsing = lst
    ks = kiki_state(t, lst)
    kx, kfy, kmood, kwalk, kshiv, klift, kon = ks

    # ---------------- Lulu
    ltop = lamb(d, lx, lgy - (bounce(t, 9, 4) if lwalk else 0), t, lmood, talking("lulu", t), False, llift,
                lwalk, 0.0)
    petals(d, t, ltop)

    # ---------------- Kiki (devant Lulu quand elle est sur son dos)
    kopen = t > 133.6
    ktop = mouse(d, kx, kfy - klift, t, kmood, talking("kiki", t), kwalk, kshiv, True, kopen)

    # ---------------- Nuno
    ntop = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, nwet, nrun)
    if ninw:
        water_feet(d, nx, ngy, t)
    sneeze_puff(d, t, ntop)
    if 59.0 < t < 60.2:
        splash(d, 640, 690, (t - 59.0) / 1.2)
    if 112.2 < t < 113.4:
        splash(d, 600, 690, (t - 112.2) / 1.2)
    if 59.2 < t < 60.8:
        dizzy_stars(d, ntop[0], ntop[1] + 10, t)

    # ---------------- Flutter
    fp, fsp = flutter_state(t, ktop)
    ftop = None
    if fp:
        ftop = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True, talking("flutter", t), fsp)
        if 80.4 < t < 82.0:
            dizzy_stars(d, fp[0], fp[1] - 40, t)

    # ---------------- effets
    if lsing:
        music_notes(d, ltop[0], ltop[1] + 20, t, 90.2)
    if 109.4 < t < 111.0:
        splash_stars(d, ltop[0], ltop[1] - 10, (t - 109.4) / 1.6, 8, 30)
    if 127.4 < t < 129.0:
        splash_stars(d, ltop[0], ltop[1] - 10, (t - 127.4) / 1.6, 10, 40)
    mouths = {"lulu": (ltop[0] + 30, ltop[1] + 70), "nuno": (ntop[0], ntop[1] + 100),
              "kiki": (ktop[0] + 34, ktop[1] + 66)}
    if ftop:
        mouths["flutter"] = (ftop[0] + 30, ftop[1] + 40)
    berries(d, t, mouths, (kx, kfy - 70))
    if t > 141.4:
        friend_butterflies(d, t, 141.4)
        confetti(d, t, 141.4, 34)

    ANCHORS["nuno"] = ntop
    ANCHORS["lulu"] = ltop
    ANCHORS["kiki"] = ktop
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
