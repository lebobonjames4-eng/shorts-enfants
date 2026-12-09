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



# ---------------------------------------------------------------- monde : le bois de bouleaux, un matin de neige
SNOW, SNOWD, SNOWL = (244, 248, 255), (175, 192, 228), (255, 255, 255)
BANKX = 1150                                # le gros tas de neige à droite (scène A)
SCENE_B = 110.0                             # on arrive au vieux tronc creux
LOGX, LOGY = 860, 560                       # l'ouverture du tronc creux (scène B)
SCARF, SCARFD, SCARFL = (225, 50, 60), (175, 30, 45), (255, 245, 235)
BARK, BARKD = (238, 236, 228), (60, 55, 60)


def sky_grad(d, top, bot):
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 9) / 8
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))


def mountains(d, tint):
    for row, (col, base) in enumerate([((170, 160, 205), 560), ((192, 184, 222), 575)]):
        peaks = [(80, 300), (390, 275), (720, 310), (1010, 265), (1260, 320)] if row == 0 else \
                [(230, 390), (560, 380), (870, 395), (1150, 385)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=lerpc(col, tint, 0.25))
            k = 0.4
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=(250, 250, 255))


def snowy_pine(d, x, y, h, col=(60, 125, 100)):
    d.rectangle([P(x - 7), P(y - 16), P(x + 7), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.6 - k * 0.13) * h
        y0 = y - 12 - k * h * 0.26
        tip = (x, y0 - h * 0.42)
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(tip[0]), P(tip[1]))],
                  fill=lerpc(col, (90, 160, 120), k * 0.25))
        d.polygon([(P(x - w * 0.3), P(y0 - h * 0.17)), (P(x + w * 0.3), P(y0 - h * 0.17)),
                   (P(tip[0]), P(tip[1]))], fill=SNOW)


def birch(d, x, y, h, w=16, seed=0):
    """Un bouleau : tronc blanc à petites taches noires, branches fines, un peu de neige."""
    rng = random.Random(seed)
    top = y - h
    for k in range(5):                                     # branches
        by = top + 30 + k * h * 0.12
        sx = -1 if k % 2 else 1
        ln = rng.uniform(50, 90) * (1 - k * 0.1)
        ex, ey = x + sx * ln, by - ln * 0.55
        d.line([P(x), P(by), P(ex), P(ey)], fill=(120, 105, 110), width=max(1, P(5)))
        d.line([P(lerp(x, ex, 0.6)), P(lerp(by, ey, 0.6)), P(lerp(x, ex, 0.6) + sx * 18), P(lerp(by, ey, 0.6) - 22)],
               fill=(120, 105, 110), width=max(1, P(3)))
        ell(d, lerp(x, ex, 0.55), lerp(by, ey, 0.55) - 5, 16, 5, SNOW)
    d.rectangle([P(x - w / 2 - 2), P(top), P(x + w / 2 + 2), P(y)], fill=(200, 200, 205))
    d.rectangle([P(x - w / 2), P(top), P(x + w / 2), P(y)], fill=(246, 244, 238))
    for k in range(int(h / 34)):                           # taches noires du bouleau
        yy = top + 20 + k * 34 + rng.uniform(-6, 6)
        x0 = x - w / 2 + rng.uniform(0, w * 0.4)
        d.rectangle([P(x0), P(yy), P(x0 + w * rng.uniform(0.3, 0.6)), P(yy + 4)], fill=(70, 65, 70))
    ell(d, x, top, w * 0.7, 6, SNOW)


def berry_bush(d, x, y):
    for dx, dy, r in [(-50, -30, 40), (0, -52, 50), (50, -30, 40), (0, -20, 55)]:
        circ(d, x + dx, y + dy, r + 2, (40, 95, 70))
    for dx, dy, r in [(-50, -32, 38), (0, -54, 48), (50, -32, 38), (0, -22, 52)]:
        circ(d, x + dx, y + dy, r, (60, 125, 90))
    for dx, dy in [(-30, -92), (10, -100), (40, -80)]:
        ell(d, x + dx, y + dy, 26, 9, SNOW)
    rng = random.Random(4)
    for _ in range(16):
        bx, by = x + rng.uniform(-80, 80), y + rng.uniform(-80, -10)
        circ(d, bx, by, 7, (210, 40, 55))
        circ(d, bx - 2, by - 2, 2.5, (255, 170, 170))


def grey_cloud(d, x, y, k, col):
    for dx, dy, r in [(-60, 8, 36), (0, -16, 48), (60, 8, 38), (-25, 10, 40), (30, 6, 40)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)


def make_back(kind, top, bot, tint, cloudy):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky_grad(d, top, bot)
    if cloudy > 0:
        for x, y, k in [(160, 90, 1.4), (520, 60, 1.6), (900, 100, 1.4), (1220, 70, 1.5)]:
            grey_cloud(d, x, y, k, lerpc(top, (238, 238, 246), 0.6 * cloudy))
    mountains(d, tint)
    for cx, cy, rx, ry in [(400, 608, 420, 70), (1100, 610, 300, 60)]:
        ell(d, cx, cy, rx, ry, lerpc((226, 234, 250), tint, 0.4))
    pines = [(250, 110), (700, 130), (790, 100), (1180, 120)] if kind == "A" else \
            [(120, 100), (330, 130), (420, 100), (1060, 120)]
    for x, hh in pines:
        snowy_pine(d, x, 600, hh)
    small = [(170, 150), (560, 170), (620, 140), (900, 160), (1100, 150)] if kind == "A" else \
            [(220, 160), (520, 140), (600, 170), (720, 150), (1230, 150)]
    for i, (x, hh) in enumerate(small):                    # petits bouleaux au loin
        birch(d, x, 596, hh, 8, i + (10 if kind == "B" else 0))
    d.rectangle([0, P(590), int(W * S), int(H * S)], fill=lerpc((232, 240, 252), tint, 0.4))
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)],
                    fill=lerpc(lerpc((236, 243, 255), (250, 252, 255), i / 3), tint, 0.3))
    big = [(40, 470, 22), (360, 430, 16), (990, 470, 20), (1250, 500, 24)] if kind == "A" else \
          [(60, 480, 22), (300, 420, 16), (720, 440, 18)]
    for i, (x, hh, w) in enumerate(big):                   # grands bouleaux
        birch(d, x, 612, hh, w, 30 + i + (10 if kind == "B" else 0))
        ell(d, x, 612, w * 1.6, 7, (215, 226, 248))
    if kind == "A":
        berry_bush(d, 110, 648)
    rng = random.Random(9)
    for _ in range(26):                                    # petites ombres bleues dans la neige
        x, y = rng.uniform(0, 1280), rng.uniform(640, 715)
        ell(d, x, y, rng.uniform(14, 30), 3, lerpc((214, 226, 246), tint, 0.3))
    return img


SNOWY_TOP, SNOWY_BOT = (150, 160, 200), (225, 222, 240)
BACK_A = make_back("A", SNOWY_TOP, SNOWY_BOT, (235, 232, 248), 1.0)
BACK_B0 = make_back("B", SNOWY_TOP, SNOWY_BOT, (235, 232, 248), 1.0)
BACK_B1 = make_back("B", (110, 180, 245), (225, 238, 255), (245, 240, 236), 0.0)
_BACKS = {}


def back_at(t):
    if t < SCENE_B:
        return BACK_A.copy()
    k = int(round(ease((t - 136.6) / 4.0) * 6))
    if k not in _BACKS:
        _BACKS[k] = Image.blend(BACK_B0, BACK_B1, k / 6)
    return _BACKS[k].copy()


def sun(d, t, u):
    cx, cy = 200, 260 - 140 * u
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
    circ(d, cx - 30, cy + 10, 7, (255, 170, 120))
    circ(d, cx + 30, cy + 10, 7, (255, 170, 120))


def plain_cloud(d, x, y, k):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, (250, 252, 255))
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)],
                        radius=P(16 * k), fill=(250, 252, 255))


def bank(d):
    """Le gros tas de neige moelleux, à droite."""
    for cx, cy, rx, ry in [(BANKX, 640, 110, 56), (BANKX - 70, 660, 60, 34), (BANKX + 60, 620, 70, 44)]:
        ell(d, cx, cy + 4, rx + 3, ry + 3, SNOWD)
    for cx, cy, rx, ry in [(BANKX, 640, 110, 56), (BANKX - 70, 660, 60, 34), (BANKX + 60, 620, 70, 44)]:
        ell(d, cx, cy, rx, ry, SNOW)
    ell(d, BANKX - 20, 604, 34, 9, SNOWL)


def clump(d, x, y, r):
    circ(d, x, y, r + 1.5, SNOWD)
    circ(d, x, y, r, SNOW)


def shake_bits(d, cx, cy, g, n=10):
    if not 0 < g < 1:
        return
    for i in range(n):
        a = i * 2 * math.pi / n + 0.4
        rr = 40 + 120 * g
        clump(d, cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.6 + 60 * g * g, 8 * (1 - g) + 2)


def shadow(d, x, gy, rx=46):
    ell(d, x, gy - 1, rx, 7, (205, 216, 242))


def snowflake(d, x, y, r, rot, col=(255, 255, 255)):
    for k in range(3):
        a = rot + k * math.pi / 3
        ca, sa = math.cos(a), math.sin(a)
        d.line([P(x - r * ca), P(y - r * sa), P(x + r * ca), P(y + r * sa)], fill=col, width=max(1, P(r * 0.28)))
    circ(d, x, y, r * 0.3, col)


def wind_speed(t):
    if 92.4 < t < 96.6:
        return 60 + 520 * math.sin(math.pi * (t - 92.4) / 4.2)
    if 19.0 < t < 23.6:
        return 60 + 160 * math.sin(math.pi * (t - 19.0) / 4.6)
    return 60


def wind_pos(t):
    """Décalage horizontal cumulé du vent (intégrale de wind_speed)."""
    x = 60 * t
    if t > 19.0:
        g = min(t, 23.6) - 19.0
        x += 160 * 4.6 / math.pi * (1 - math.cos(math.pi * g / 4.6))
    if t > 92.4:
        g = min(t, 96.6) - 92.4
        x += 520 * 4.2 / math.pi * (1 - math.cos(math.pi * g / 4.2))
    return x


def snowfall(d, t, amount):
    if amount <= 0.02:
        return
    wx = wind_pos(t)
    gust = wind_speed(t) > 200
    n = int(70 * amount)
    for i in range(n):
        r = random.Random(i * 13 + 5)
        sp = r.uniform(40, 75)
        x = (r.uniform(0, 1500) + wx * r.uniform(0.8, 1.2) + 18 * math.sin(t * r.uniform(0.8, 1.6) + i)) % 1500 - 110
        y = (r.uniform(0, 720) + t * sp) % 740 - 10
        sz = r.uniform(3, 6.5)
        if gust:
            d.line([P(x - 34), P(y), P(x), P(y)], fill=(255, 255, 255), width=max(1, P(sz)))
        else:
            circ(d, x, y, sz, (255, 255, 255))


def music_note(d, x, y, col):
    ell(d, x, y, 9, 7, col)
    d.line([P(x + 8), P(y), P(x + 8), P(y - 30)], fill=col, width=max(1, P(4)))
    d.line([P(x + 8), P(y - 30), P(x + 20), P(y - 20)], fill=col, width=max(1, P(4)))


def rell(d, cx, cy, rx, ry, ang, fill):
    a = math.radians(ang)
    pts = []
    for i in range(20):
        u = i * 2 * math.pi / 20
        px, py = rx * math.cos(u), ry * math.sin(u)
        pts.append((P(cx + px * math.cos(a) - py * math.sin(a)), P(cy + px * math.sin(a) + py * math.cos(a))))
    d.polygon(pts, fill=fill)


# ---------------------------------------------------------------- l'écharpe rouge
def scarf_band(d, pts, r=10):
    """Une écharpe en laine qui suit une liste de points : rouge à rayures blanches, franges au bout."""
    for i, (x, y) in enumerate(pts):
        circ(d, x, y + 2, r + 1.5, SCARFD)
    for i, (x, y) in enumerate(pts):
        circ(d, x, y, r, SCARFL if i % 4 == 2 else SCARF)
    for (x, y), (x2, y2) in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        a = math.atan2(y - y2, x - x2)
        for k in (-1, 0, 1):
            b = a + k * 0.35
            d.line([P(x), P(y), P(x + 16 * math.cos(b)), P(y + 16 * math.sin(b))], fill=SCARF, width=max(1, P(4)))


def flying_scarf(d, t):
    g = (t - 19.2) / 4.2
    x = lerp(-180, 1480, g)
    y = 250 + 50 * math.sin(g * 5)
    pts = [(x - i * 15, y + 16 * math.sin(t * 9 - i * 0.6) - i * 2) for i in range(12)]
    scarf_band(d, pts, 10)


# ---------------------------------------------------------------- l'invitée : Fern la petite faonne
FB, FBD, FBL, FC = (205, 145, 90), (170, 112, 70), (225, 170, 115), (250, 232, 208)
HOOF, FNOSE = (85, 60, 50), (55, 40, 40)


def fawn(d, x, fy, t, mood="smile", talk=0.0, walk=0.0, lift=0.0, shiver=0.0):
    """Fern la petite faonne (de face). Renvoie le haut de la tête."""
    bc = fy - 98 - lift
    sh = shiver * 3 * math.sin(t * 45)
    x += sh
    for lx, back_leg in ((-26, True), (26, True), (-11, False), (11, False)):
        ph = max(0, math.sin(walk * 12 + lx)) * 7 if walk else 0
        top_y = bc + 8
        d.rectangle([P(x + lx - 5), P(top_y), P(x + lx + 5), P(fy - 9 - ph)], fill=FBD if back_leg else FB)
        d.rectangle([P(x + lx - 6), P(fy - 12 - ph), P(x + lx + 6), P(fy - ph)], fill=HOOF)
    ell(d, x, bc, 44, 38, FBD)
    ell(d, x, bc - 1, 42, 36, FB)
    ell(d, x, bc + 12, 24, 20, FC)
    for dx, dy in [(-28, -12), (-16, -24), (22, -20), (31, -4), (-33, 4), (6, -30)]:
        circ(d, x + dx, bc + dy, 5, (255, 250, 238))
    d.rectangle([P(x - 13), P(bc - 64), P(x + 13), P(bc - 20)], fill=FB)
    hx, hy = x, bc - 84
    droop = 14 if mood == "sad" else 0
    for sx in (-1, 1):                                     # grandes oreilles
        ang = sx * (-22 + droop)
        rell(d, hx + sx * 44, hy - 22 + droop * 0.6, 26, 13, ang, FBD)
        rell(d, hx + sx * 44, hy - 22 + droop * 0.6, 17, 7, ang, (255, 190, 195))
    ell(d, hx, hy, 36, 33, FBD)
    ell(d, hx, hy - 1, 34, 31, FB)
    for dx, dy, r in [(-6, -30, 8), (4, -33, 9), (12, -29, 7)]:   # petite touffe sur le front
        circ(d, hx + dx, hy + dy, r, FBL)
    ell(d, hx, hy + 17, 21, 15, FC)
    ell(d, hx, hy + 9, 8, 5.5, FNOSE)
    circ(d, hx - 2, hy + 7, 2, (140, 120, 120))
    mouth(d, hx, hy + 22, mood, talk, 8)
    eyes(d, hx, hy - 7, 15, 10, mood, t, 2.1)
    circ(d, hx - 26, hy + 10, 6, (255, 160, 150))
    circ(d, hx + 26, hy + 10, 6, (255, 160, 150))
    if mood == "sad" and talk < 0.02 and (t % 6) < 3:
        u = (t * 1.2) % 1
        circ(d, hx + 15, hy + 2 + 24 * u, 4, (110, 190, 255))
    return hx, hy - 44


# ---------------------------------------------------------------- les trois petits oiseaux
CHB, CHBD, CHCAP = (175, 188, 205), (140, 152, 172), (55, 50, 60)


def chick(d, x, y, t, mood="smile", talk=0.0, k=1.0, wing=0.0, seed=0.0):
    """Petit oiseau tout rond (mésange) : corps gris-bleu, calotte noire, joues blanches. y = centre."""
    for sx in (-1, 1):
        a = wing * math.sin(t * 20 + seed)
        ell(d, x + sx * 20 * k, y + 4 * k - a * 6 * k, 8 * k, 12 * k, CHBD)
    circ(d, x, y, 22 * k, CHBD)
    circ(d, x, y - 1 * k, 21 * k, CHB)
    ell(d, x, y + 8 * k, 13 * k, 10 * k, (250, 244, 232))
    d.pieslice([P(x - 21 * k), P(y - 22 * k), P(x + 21 * k), P(y + 8 * k)], 180, 360, fill=CHCAP)
    for sx in (-1, 1):
        ell(d, x + sx * 10 * k, y - 2 * k, 8 * k, 6 * k, (255, 255, 255))
    eyes(d, x, y - 3 * k, 8 * k, max(2.5, 4 * k), mood, t, seed)
    op = talk * 6 * k
    d.polygon([(P(x - 5 * k), P(y + 2 * k)), (P(x + 5 * k), P(y + 2 * k)), (P(x), P(y + 9 * k + op))],
              fill=(255, 170, 60))
    if op > 1:
        d.polygon([(P(x - 4 * k), P(y + 4 * k + op)), (P(x + 4 * k), P(y + 4 * k + op)), (P(x), P(y + 10 * k + op))],
                  fill=(225, 130, 40))
    return x, y - 26 * k


# ---------------------------------------------------------------- le vieux tronc creux (scène B)
def log_back(d):
    """Le tronc couché (bouleau), vu de côté, avec son ouverture ronde à gauche."""
    x0, x1, y0, y1 = LOGX, 1330, 466, 646
    ell(d, (x0 + x1) / 2, y1 + 2, (x1 - x0) / 2 + 30, 10, (200, 212, 240))
    d.rectangle([P(x0), P(y0 - 2), P(x1), P(y1 + 2)], fill=(200, 200, 205))
    d.rectangle([P(x0), P(y0), P(x1), P(y1)], fill=BARK)
    rng = random.Random(3)
    for _ in range(22):
        xx, yy = rng.uniform(x0 + 70, x1), rng.uniform(y0 + 14, y1 - 12)
        d.rectangle([P(xx), P(yy), P(xx + rng.uniform(16, 40)), P(yy + 4)], fill=BARKD)
    for xx in (1000, 1180):                               # petites branches coupées
        ell(d, xx, y0 - 2, 12, 6, (215, 200, 170))
    d.rectangle([P(x0), P(y0 - 18), P(x1), P(y0 + 4)], fill=SNOW)
    for xx in range(int(x0), int(x1), 50):
        circ(d, xx + 20, y0 - 14, 16, SNOW)
    # l'ouverture
    ell(d, LOGX, LOGY, 82, 94, (200, 200, 205))
    ell(d, LOGX, LOGY, 79, 91, BARK)
    ell(d, LOGX, LOGY, 70, 82, (215, 190, 150))
    for r in (60, 48):
        ell(d, LOGX, LOGY, r + 4, r * 1.2 + 4, (195, 168, 128))
        ell(d, LOGX, LOGY, r + 2, r * 1.2 + 2, (215, 190, 150))
    ell(d, LOGX, LOGY, 62, 74, (85, 60, 50))
    ell(d, LOGX + 6, LOGY + 6, 54, 64, (60, 42, 38))
    d.pieslice([P(LOGX - 70), P(LOGY - 112), P(LOGX + 70), P(LOGY - 62)], 180, 360, fill=SNOW)


def log_inside(d, t):
    """L'écharpe dans le tronc et les petits oiseaux blottis dedans."""
    tops = []
    wig = 4 * math.sin(t * 7) if 114.0 < t < 119.6 else 1.5 * math.sin(t * 2)
    peek = clamp01((t - 119.6) / 0.5)
    out_g = clamp01((t - 141.0) / 1.2)
    for i, (dx, dy) in enumerate([(-30, -10), (2, -24), (32, -10)]):
        if peek <= 0:
            break
        if out_g > 0:
            hop = math.sin(math.pi * out_g) * 70
            tx, ty = 980 + i * 110, 425
            cx = lerp(LOGX + dx, tx, out_g)
            cy = lerp(LOGY + dy, ty, out_g) - hop
            if out_g >= 1:
                cy -= abs(math.sin(t * 6 + i)) * 12
            tops.append(chick(d, cx, cy, t, "happy", talking("chick", t) if i == 1 else 0.0, 1.25, 1.0, i))
        else:
            cy = LOGY + dy + 30 * (1 - back(peek)) + 2 * math.sin(t * 3 + i)
            mood = "happy" if t > 126.0 else "smile"
            tops.append(chick(d, LOGX + dx, cy, t, mood, talking("chick", t) if i == 1 else 0.0, 1.2, 0.0, i))
    # l'écharpe : une couverture rouge dans le tronc, et un bout qui pend jusqu'à la neige
    pts = [(LOGX - 48 + i * 16, LOGY + 30 + 3 * math.sin(i * 1.1 + wig * 0.3)) for i in range(7)]
    scarf_band(d, pts, 11)
    tail = [(LOGX - 54 - i * 3, LOGY + 40 + i * 12 + (wig if i > 2 else 0) * (i - 2) * 0.4) for i in range(6)]
    tail += [(tail[-1][0] - 14 * (i + 1), tail[-1][1] + 2) for i in range(3)]
    scarf_band(d, tail, 10)
    return tops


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


def nuno_state(t):
    """nx, gy, mood, lean, run, sunk, cone"""
    nx, gy, mood, lean, run, sunk, cone = 520, GY, "happy", 0.0, 0.0, False, False
    if t < SCENE_B:
        if t < 4.6:
            if 0.6 < t < 3.6:
                gy -= abs(math.sin((t - 0.6) * math.pi / 1.5)) * 40
        elif t < 13.4:
            mood = "happy" if t > 10.6 else "smile"
        elif t < 14.4:
            gy -= 95 * math.sin(math.pi * (t - 13.4))
            mood = "happy"
        elif t < 19.2:
            mood = "oops" if t < 15.6 else "smile"
            if 15.6 < t < 17.0:
                mood = "closed"
        elif t < 27.6:
            mood = "happy" if t < 24.0 else "smile"
        elif t < 50.6:
            mood = "smile"
            if 31.8 < t < 42.0:
                mood = "sad"
            elif 42.0 < t:
                mood = "happy"
        elif t < 52.4:
            gy -= bounce(t, 6, 10)
        elif t < 53.8:
            nx, run = lin(t, 52.4, 53.8, 520, 1060), t
        elif t < 54.4:
            nx, gy = arc_pos(t, 53.8, 54.4, (1060, GY), (1150, GY + 95), 60)
            mood = "oops"
        elif t < 59.0:
            nx, gy, sunk = 1150, GY + 95, True
        elif t < 59.6:
            g = (t - 59.0) / 0.6
            nx, gy = lerp(1150, 1090, g), lerp(GY + 95, GY, g) - 70 * math.sin(math.pi * g)
            sunk, cone, mood = True, True, "happy"
        elif t < 64.8:
            nx, cone, mood = 1090, t < 64.6, "happy"
            if 62.0 < t < 64.0:
                mood = "closed"
            if 64.0 < t < 64.8:
                mood, lean = "oops", 12 * math.sin(t * 40)
        elif t < 66.6:
            nx, run, mood = seg(t, 64.8, 66.6, 1090, 610), t, "smile"
        elif t < 71.0:
            nx, mood = 610, "smile"
        elif t < 74.6:
            nx, run, mood = seg(t, 71.0, 74.6, 610, 470), t, "smile"
        elif t < 85.8:
            nx, mood = 470, "smile"
            if 74.9 < t < 77.0:
                mood = "oops"
            elif 77.0 < t < 79.0:
                mood = "happy"
        elif t < 86.3:
            g = (t - 85.8) / 0.5
            nx, gy, mood = lerp(470, 440, g), GY - 30 * math.sin(math.pi * g), "oops"
        elif t < 103.6:
            nx, mood = 440, "smile"
            if 86.3 < t < 90.0:
                mood = "happy" if t < 88.4 else "closed"
            elif 90.0 < t < 92.4:
                mood = "sad"
            elif 92.4 < t < 96.6:
                mood, lean = "oops", 6 * math.sin(t * 9)
            elif 96.6 < t < 101.0:
                mood = "smile"
            elif 101.0 < t:
                mood = "happy"
                gy -= bounce(t, 6, 10)
        else:
            nx, run, mood = lin(t, 104.0, 108.6, 440, 1450), t, "happy"
    else:
        mood = "smile"
        if t < 114.0:
            nx, run = seg(t, 110.6, 114.0, -150, 430), t
        elif t < 135.4:
            nx = 430
            if 114.4 < t < 116.0 or 126.0 < t:
                mood = "happy"
            elif 119.6 < t < 121.0:
                mood = "oops"
        elif t < 136.4:
            nx, run, mood = seg(t, 135.4, 136.4, 430, 450), t, "happy"
        else:
            nx, mood = 450, "happy"
            if t > 141.4:
                gy -= dance(t, 0.0, 30)
                lean = 8 * math.sin(t * 4.2)
    return nx, gy, mood, lean, run, sunk, cone


def lulu_state(t):
    """lx, gy, mood, lift, lean, walk, flip"""
    lx, gy, mood, lift, lean, walk, flip = 780, GY, "happy", 0.0, 0.0, 0.0, True
    if t < SCENE_B:
        if t < 5.0:
            lift = bounce(t + 0.5, 3, 8)
        elif t < 71.0:
            mood = "smile"
            if 10.6 < t < 15.0:
                mood = "happy"
            elif 15.0 < t < 15.6:
                mood = "oops"
            elif 15.6 < t < 19.2:
                mood = "closed" if t < 17.2 else "happy"
            elif 31.8 < t < 42.0:
                mood = "sad"
            elif 42.0 < t < 46.0 or 59.2 < t < 64.8:
                mood = "happy"
        elif t < 74.6:
            lx, walk, mood = seg(t, 71.0, 74.6, 780, 690), t * 0.7, "smile"
        elif t < 80.8:
            lx, mood = 690, "smile"
            if 74.9 < t < 76.6:
                mood = "oops"
            elif 77.0 < t:
                mood = "happy"
        elif t < 83.0:
            lx, walk, flip, mood = seg(t, 80.8, 83.0, 690, 1040), t, False, "smile"
        elif t < 83.4:
            lx, flip, mood = 1040, t > 83.2, "smile"
        elif t < 85.8:
            lx, walk, mood = lin(t, 83.4, 85.8, 1040, 560), t, "smile"
        elif t < 86.4:
            g = (t - 85.8) / 0.6
            lx, lift, mood = lerp(560, 600, g), 24 * math.sin(math.pi * g), "oops"
        elif t < 103.6:
            lx, mood = 600, "happy"
            if 90.0 < t < 92.4:
                mood = "sad"
            elif 92.4 < t < 96.6:
                mood = "oops"
            elif 96.6 < t < 100.8:
                mood = "smile"
            elif 101.0 < t:
                lift = bounce(t + 0.3, 6, 12)
        else:
            lx, walk, flip, mood = lin(t, 104.6, 109.6, 600, 1500), t, False, "happy"
    else:
        flip, mood = False, "smile"
        if t < 114.6:
            lx, walk = seg(t, 111.2, 114.6, -200, 230), t
        elif t < 133.0:
            lx = 230
            if 114.4 < t < 116.0 or 126.0 < t:
                mood = "happy"
            elif 119.6 < t < 121.0:
                mood = "oops"
        elif t < 134.4:
            lx, walk, mood = seg(t, 133.0, 134.4, 230, 540), t, "happy"
            gy = GY + 14 * clamp01((t - 133.0) / 0.4)
        else:
            lx, gy, mood = 540, GY + 14, "happy" if t < 135.0 or t > 136.0 else "closed"
            if t > 141.4:
                lift = dance(t, 0.4, 24)
    return lx, gy, mood, lift, lean, walk, flip


FERN_X = 260


def fern_state(t):
    """x, gy, mood, walk, lift, shiver  (ou None)"""
    x, gy, mood, walk, lift, shiver = FERN_X, GY, "sad", 0.0, 0.0, 0.0
    if t < SCENE_B:
        if t < 27.6:
            return None
        if t < 32.0:
            x, walk = seg(t, 27.6, 32.0, -150, FERN_X), t * 0.8
        elif t < 42.2:
            mood = "sad"
        elif t < 62.0:
            mood = "smile"
            if 54.0 < t < 59.0:
                mood = "happy" if (t % 1.4) < 0.7 else "smile"
        elif t < 71.0:
            mood = "happy" if t < 64.8 else "smile"
            if 62.0 < t < 64.0:
                mood = "closed"
        elif t < 74.6:
            x, walk, mood = seg(t, 71.0, 74.6, FERN_X, 290), t * 0.6, "smile"
        elif t < 103.6:
            x, mood = 290, "smile"
            if 74.9 < t < 77.0:
                mood = "oops"
            elif 86.2 < t < 89.6:
                mood = "happy" if t < 88.0 else "closed"
            elif 89.6 < t < 96.6:
                mood = "sad"
            elif 96.6 < t < 100.8:
                mood = "smile"
            elif 100.8 < t:
                mood = "happy"
        else:
            x, walk, mood = lin(t, 104.4, 109.2, 290, 1450), t, "happy"
    else:
        mood = "smile"
        if t < 113.6:
            x, walk = seg(t, 110.0, 113.6, -150, 650), t
        elif t < 131.8:
            x = 650
            if 114.0 < t < 116.0:
                mood = "happy"
            elif 119.6 < t < 121.0:
                mood = "oops"
            elif 125.6 < t:
                mood = "happy"
        elif t < 133.8:
            x, mood, shiver = 650, "strain", 1.0
        else:
            x, mood = 650, "happy" if t < 134.6 or t > 136.0 else "closed"
            if t > 141.4:
                lift = dance(t, 0.8, 26)
    return x, gy, mood, walk, lift, shiver


H1 = lambda t: (650 + 30 * math.sin(t * 1.2), 320 + 14 * math.sin(t * 2.6))
H2 = lambda t: (390 + 30 * math.sin(t * 1.2), 300 + 12 * math.sin(t * 2.6))
H3 = lambda t: (560 + 30 * math.sin(t * 1.2), 300 + 12 * math.sin(t * 2.6))
BUSH_P = (150, 420)


def toward(t, t0, t1, a, b, wob=0.0):
    g = ease((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) + wob * math.sin(g * 9)


def flutter_state(t):
    """(x, y, wing_speed) ou None"""
    if t < 22.6:
        return None
    if t < SCENE_B:
        if t < 24.0:
            return toward(t, 22.6, 24.0, (-60, 260), H1(24.0), 30) + (16,)
        if t < 66.4:
            return H1(t) + (14,)
        if t < 68.2:
            return toward(t, 66.4, 68.2, H1(66.4), (640, 150)) + (18,)
        if t < 71.0:
            return 640 + 12 * math.sin(t * 2), 150 + 6 * math.sin(t * 4), 14
        if t < 74.6:
            return toward(t, 71.0, 74.6, (652, 150), BUSH_P, 20) + (14,)
        if t < 79.0:
            return BUSH_P[0] + 10 * math.sin(t * 2), BUSH_P[1] + 6 * math.sin(t * 3), 14
        if t < 80.8:
            return toward(t, 79.0, 80.8, BUSH_P, H2(80.8)) + (14,)
        if t < 92.6:
            return H2(t) + (14,)
        if t < 95.0:                                       # le vent emporte Flutter
            g = ease((t - 92.6) / 2.4)
            h = H2(92.6)
            return lerp(h[0], 960, g) + 30 * math.sin(t * 9), lerp(h[1], 250, g) + 25 * math.sin(t * 7), 22
        if t < 96.8:
            return toward(t, 95.0, 96.8, (960, 250), H2(96.8)) + (14,)
        if t < 103.6:
            return H2(t) + (14,)
        return toward(t, 103.6, 107.4, H2(103.6), (1450, 260), 30) + (16,)
    if t < 112.6:
        return toward(t, 110.0, 112.6, (-60, 260), H3(112.6), 25) + (14,)
    if t < 135.2:
        return H3(t) + (14,)
    land = (650, 405)
    if t < 136.4:
        return toward(t, 135.2, 136.4, H3(135.2), land) + (14,)
    if t < 141.4:
        return land[0], land[1], 5
    g = ease((t - 141.4) / 1.2)
    tx, ty = 640 + 260 * math.sin((t - 141.4) * 1.1), 280 + 40 * math.sin(t * 2.2)
    return lerp(land[0], tx, g), lerp(land[1], ty, g), 16


def lamb_draw(img, d, x, gy, t, mood, talk, lift, walk, lean, flip):
    if not flip:
        return lamb(d, x, gy, t, mood, talk, False, lift, walk, lean)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    top = lamb(dl, W - x, gy, t, mood, talk, False, lift, walk, lean)
    lay = lay.transpose(Image.FLIP_LEFT_RIGHT)
    img.paste(lay, (0, 0), lay)
    return (W - top[0], top[1])


def big_flake_pos(t):
    if t < 11.0 or t > 18.4:
        return None
    if t < 13.4:
        g = (t - 11.0) / 2.4
        return lerp(420, 540, g) + 20 * math.sin(g * 6), lerp(40, 360, g), 1.0
    if t < 15.2:
        g = ease((t - 13.4) / 1.8)
        return lerp(540, 724, g), lerp(360, 532, g) - 60 * math.sin(math.pi * g), 1.0
    if t < 17.2:
        return 724, 532, 1.0
    return 724, 532, 1 - (t - 17.2) / 1.2


def hoofprints(d, x0, x1, y):
    if x1 < x0:
        x0, x1 = x1, x0
    x = x0
    k = 0
    while x <= x1:
        for dx in (-5, 5):
            ell(d, x + dx, y + (4 if k % 2 else -4), 3.5, 2.5, (180, 196, 228))
        x += 30
        k += 1


def tracks(d, t, nx):
    """Les traces de pas de Nuno dans la neige (scène A)."""
    if t < 52.4:
        return
    end1 = 1060 if t > 53.8 else nx
    hoofprints(d, 560, end1, 676)
    if t > 64.8:
        hoofprints(d, max(470, nx), 1060, 698)


def scene(t, with_sun=True):
    img = back_at(t)
    d = ImageDraw.Draw(img)
    inB = t >= SCENE_B
    sunu = ease((t - 136.6) / 4.0) if inB else 0.0
    if sunu > 0:
        sun(d, t, sunu)
        for base, y, k, sp in [(500, 150, 0.8, 10), (1000, 230, 0.7, 14)]:
            x = (base + t * sp) % 1700 - 200
            plain_cloud(d, x, y, k * sunu)
    nx, ngy, nmood, nlean, nrun, nsunk, ncone = nuno_state(t)
    lx, lgy, lmood, llift, llean, lwalk, lflip = lulu_state(t)
    fs = fern_state(t)
    tops = {}
    items = []
    if not inB:
        bank(d)
        tracks(d, t, nx)
    else:
        log_back(d)
        tops["chicks"] = log_inside(d, t)

    def draw_nuno():
        if not nsunk:
            shadow(d, nx, GY, 54)
        top = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
        if nsunk:                                          # le tas de neige moelleux devant lui
            ell(d, BANKX, 708, 116, 62, SNOWD)
            ell(d, BANKX, 706, 112, 58, SNOW)
            ell(d, BANKX - 30, 670, 30, 8, SNOWL)
        if ncone:                                          # une pomme de pin sur la corne
            cx, cy = top[0] + 34, top[1] + 10
            ell(d, cx, cy, 13, 18, (130, 85, 50))
            for k in range(3):
                d.arc([P(cx - 11), P(cy - 14 + k * 9), P(cx + 11), P(cy - 2 + k * 9)], 20, 160, fill=(90, 55, 35),
                      width=max(1, P(3)))
            ell(d, cx, cy - 16, 7, 4, SNOW)
        tops["nuno"] = top
    items.append((ngy if not nsunk else GY, 3, draw_nuno))

    def draw_lulu():
        shadow(d, lx + (-10 if lflip else 10), lgy, 62)
        tops["lulu"] = lamb_draw(img, d, lx, lgy, t, lmood, talking("lulu", t), llift, lwalk, llean, lflip)
    items.append((lgy, 2, draw_lulu))

    if fs:
        fx, fgy, fmood, fwalk, flift, fshiv = fs

        def draw_fern():
            shadow(d, fx, fgy, 46)
            tops["fern"] = fawn(d, fx, fgy, t, fmood, talking("fern", t), fwalk, flift, fshiv)
        items.append((fgy, 1, draw_fern))

    items.sort(key=lambda it: (it[0], it[1]))
    for _, _, fn in items:
        fn()
    ntop, ltop, ftop_fern = tops["nuno"], tops["lulu"], tops.get("fern")

    # ---------------- effets
    if 19.2 < t < 23.4:
        flying_scarf(d, t)
    fl = big_flake_pos(t)
    if fl:
        snowflake(d, fl[0], fl[1], 16 * fl[2] + 1, t * 1.5, (255, 255, 255))
        if fl[2] > 0.3:
            star(d, fl[0] + 14, fl[1] - 14, 5 * abs(math.sin(t * 5)), t, (255, 240, 150))
    if 52.4 < t < 53.8:                                   # petits traits de vitesse derrière Nuno
        for k in range(3):
            y = 560 + k * 30
            d.line([P(nx - 70 - 40 * k), P(y), P(nx - 130 - 40 * k), P(y)], fill=(255, 255, 255), width=P(4))
    if 54.2 < t < 58.8:                                   # Nuno creuse : la neige vole
        for k in range(10):
            g = ((t - 54.2) * 1.6 + k * 0.1) % 1
            sx = -1 if k % 2 else 1
            clump(d, BANKX + sx * (20 + 130 * g) + (k % 3) * 10, 600 - 170 * math.sin(math.pi * g) + 40 * g, 9)
    if 59.0 < t < 60.0:
        shake_bits(d, BANKX - 30, 600, (t - 59.0) / 1.0, 10)
    if 64.6 < t < 65.4:                                   # la pomme de pin tombe
        g = (t - 64.6) / 0.8
        ell(d, ntop[0] + 34 + 30 * g, ntop[1] + 10 + 200 * g * g, 13, 18, (130, 85, 50))
    if 85.7 < t < 86.7:
        splash_stars(d, 520, 500, (t - 85.7) / 1.0, 8, 40)
    if 79.0 < t < 86.0 and not inB:                       # petites étoiles sur les traces
        for k in range(5):
            xx = 600 + k * 110
            g = math.sin((t * 2 + k) * math.pi)
            if g > 0.3:
                star(d, xx, 676 if k % 2 else 698, 6 * g, t, (255, 230, 120))
    if 62.0 < t < 64.0 and ftop_fern:
        pass
    # les oiseaux chantent : notes de musique
    if t > 141.4:
        for i in range(6):
            g = ((t - 141.4) * 0.6 + i / 6) % 1
            bx = 980 + (i % 3) * 110
            music_note(d, bx + 20 + 30 * math.sin(g * 6 + i), 420 - 200 * g,
                       [(255, 100, 150), (90, 150, 250), (255, 170, 40), (150, 100, 230)][i % 4])

    # ---------------- Flutter (avec sa petite écharpe bleue)
    fp = flutter_state(t)
    ftop = None
    if fp:
        k = 1.3
        ftop = butterfly(d, fp[0], fp[1], t, k, (255, 140, 40), (255, 210, 70), True, talking("flutter", t), fp[2])
        d.line([P(fp[0] - 7 * k), P(fp[1] - 9 * k), P(fp[0] + 7 * k), P(fp[1] - 9 * k)], fill=(70, 140, 230),
               width=P(5 * k))
        d.line([P(fp[0] + 5 * k), P(fp[1] - 8 * k), P(fp[0] + 9 * k + 2 * math.sin(t * 6)), P(fp[1] + 4 * k)],
               fill=(70, 140, 230), width=P(4 * k))
        if 92.6 < t < 95.0:
            for j in range(2):
                a = t * 5 + j * 3.1
                star(d, fp[0] + 24 * math.cos(a), fp[1] - 50 + 6 * math.sin(a), 5, t, (255, 220, 60))

    # ---------------- la neige qui tombe (s'arrête quand le soleil revient)
    snowfall(d, t, 1.0 - sunu if inB else 1.0)

    splash_stars_at = lambda c, t0, dur=1.4, n=8, r=30: (c and t0 < t < t0 + dur and
                                                         splash_stars(d, c[0], c[1] - 10, (t - t0) / dur, n, r))
    splash_stars_at(ntop, 59.4, 1.2)
    splash_stars_at(ftop_fern, 114.4, 1.4)
    splash_stars_at(ltop, 101.0, 1.6)
    splash_stars_at(ftop_fern, 128.0, 1.6, 10, 40)
    splash_stars_at(ntop, 96.8, 1.2)
    if ftop:
        splash_stars_at(ftop, 68.6, 1.2)
    if t > 141.6:
        for i in range(24):                              # confettis de neige scintillante
            r = random.Random(i * 17 + 3)
            x = (r.uniform(0, 1280) + 20 * math.sin(t + i)) % 1280
            y = (r.uniform(0, 600) + (t - 141.6) * r.uniform(50, 90)) % 620
            star(d, x, y, r.uniform(5, 8), t * 2 + i, [(255, 255, 255), (255, 220, 60), (170, 220, 255)][i % 3])

    ANCHORS.clear()
    ANCHORS["nuno"] = ntop
    ANCHORS["lulu"] = ltop
    if ftop_fern:
        ANCHORS["fern"] = ftop_fern
    if ftop:
        ANCHORS["flutter"] = ftop
    ch = tops.get("chicks")
    if ch:
        ANCHORS["chick"] = ch[1] if len(ch) > 1 else ch[0]
    return img, nx, GY, ltop

def drop(d, x, y, r=6):
    circ(d, x, y, r, (90, 175, 245))
    d.polygon([(P(x - r * 0.8), P(y - r * 0.4)), (P(x + r * 0.8), P(y - r * 0.4)), (P(x), P(y - r * 2))],
              fill=(90, 175, 245))
    circ(d, x - r * 0.3, y - r * 0.2, r * 0.3, (220, 240, 255))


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
