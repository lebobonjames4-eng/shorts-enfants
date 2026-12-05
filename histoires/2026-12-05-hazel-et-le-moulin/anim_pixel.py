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


# ---------------------------------------------------------------- monde : le moulin à vent, un après-midi d'été
LX0, NX0, HX0 = 250, 430, 640                      # places de Lulu, Nuno, Hazel
WMX, HUBY, BL = 930, 300, 230                      # le moulin : centre, moyeu, longueur des ailes
BALL_REST = (140, GY - 25)
G1, G2, G3 = (120, 195, 85), (135, 208, 95), (160, 222, 115)


def sky_grad(d, top, bot):
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 9) / 8
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))


def mountains(d):
    for row, (col, base) in enumerate([((165, 150, 210), 560), ((190, 175, 225), 575)]):
        peaks = [(80, 300), (390, 275), (720, 310), (1010, 265), (1260, 320)] if row == 0 else \
                [(230, 390), (560, 380), (870, 395), (1150, 385)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            k = 0.22
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=(250, 250, 255))


def pine(d, x, y, h, col=(55, 130, 85)):
    d.rectangle([P(x - 6), P(y - 14), P(x + 6), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (90, 170, 110), k * 0.25))


def sunflower(d, x, y, h, r=16):
    d.line([P(x), P(y), P(x), P(y - h)], fill=(80, 150, 60), width=P(6))
    ell(d, x - 12, y - h * 0.45, 12, 6, (90, 165, 65))
    ell(d, x + 12, y - h * 0.6, 12, 6, (90, 165, 65))
    for k in range(10):
        a = k * 2 * math.pi / 10
        circ(d, x + r * math.cos(a), y - h + r * math.sin(a), r * 0.55, (255, 200, 40))
    circ(d, x, y - h, r * 0.62, (130, 80, 40))
    circ(d, x - 2, y - h - 2, r * 0.25, (165, 110, 60))


def flower(d, x, y, r, col):
    for k in range(5):
        a = k * 2 * math.pi / 5
        circ(d, x + r * math.cos(a), y + r * math.sin(a), r * 0.75, col)
    circ(d, x, y, r * 0.6, (255, 215, 60))


def mill_body(d):
    x = WMX
    d.polygon([(P(x - 95), P(652)), (P(x + 95), P(652)), (P(x + 60), P(330)), (P(x - 60), P(330))],
              fill=(245, 232, 205))
    d.polygon([(P(x + 30), P(652)), (P(x + 95), P(652)), (P(x + 60), P(330)), (P(x + 22), P(330))],
              fill=(228, 210, 178))
    for yy in (420, 510, 590):                           # petites pierres
        for dx in (-50, -10, 34):
            d.rounded_rectangle([P(x + dx - 12), P(yy - 5), P(x + dx + 12), P(yy + 5)], radius=P(4),
                                fill=(225, 205, 170))
    # porte et fenêtre
    d.rounded_rectangle([P(x - 26), P(585), P(x + 26), P(652)], radius=P(24), fill=(150, 95, 60))
    d.rectangle([P(x - 26), P(615), P(x + 26), P(652)], fill=(150, 95, 60))
    d.line([P(x), P(590), P(x), P(652)], fill=(120, 75, 45), width=P(3))
    circ(d, x + 12, 625, 3, (255, 210, 80))
    circ(d, x, 450, 22, (150, 95, 60))
    circ(d, x, 450, 17, (140, 190, 235))
    d.line([P(x - 17), P(450), P(x + 17), P(450)], fill=(150, 95, 60), width=P(3))
    d.line([P(x), P(433), P(x), P(467)], fill=(150, 95, 60), width=P(3))
    # toit rouge
    d.chord([P(x - 78), P(250), P(x + 78), P(410)], 180, 360, fill=(205, 65, 60))
    d.chord([P(x + 10), P(252), P(x + 78), P(410)], 270, 360, fill=(180, 50, 50))
    d.rectangle([P(x - 82), P(326), P(x + 82), P(338)], fill=(160, 45, 45))
    circ(d, x, 248, 8, (255, 205, 60))


def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky_grad(d, (110, 185, 245), (255, 228, 180))
    mountains(d)
    # collines de blé doré au loin
    for cx, cy, rx, ry, c in [(150, 610, 330, 80, (225, 200, 110)), (640, 615, 360, 70, (150, 205, 110)),
                              (1120, 610, 330, 85, (232, 208, 120))]:
        ell(d, cx, cy, rx, ry, c)
    rng = random.Random(5)
    for _ in range(40):
        x = rng.uniform(0, 1280)
        if 360 < x < 920:
            continue
        y = rng.uniform(548, 600)
        d.line([P(x), P(y), P(x), P(y - 8)], fill=(200, 170, 80), width=P(2))
    for x, hh in [(40, 120), (110, 150), (520, 105), (590, 125), (1230, 140)]:
        pine(d, x, 600, hh)
    d.rectangle([0, P(590), int(W * S), int(H * S)], fill=G1)
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)], fill=lerpc(G2, G3, i / 3))
    for x, h in [(1070, 120), (1110, 150), (1150, 105), (1195, 140), (1240, 118)]:
        sunflower(d, x, 610, h, 15 if h > 100 else 12)
    mill_body(d)
    for _ in range(80):
        x, y = rng.uniform(0, 1280), rng.uniform(612, 718)
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(95, 170, 70), width=P(3))
        d.line([P(x), P(y), P(x + 4), P(y - 8)], fill=(95, 170, 70), width=P(3))
    cols = [(255, 255, 255), (255, 150, 190), (190, 140, 240), (255, 220, 70), (120, 180, 255)]
    for i in range(30):
        x, y = rng.uniform(0, 1280), rng.uniform(680, 716)
        flower(d, x, y, rng.uniform(5, 8), cols[i % 5])
    return img


BACK = make_back()


# ---------------------------------------------------------------- le moulin qui tourne
def mill_angle(t):
    """Angle (degrés) de l'aile où est accroché le chapeau."""
    if t < 55.8:
        return -20.0
    if t < 57.6:
        return -20.0 - 3 * abs(math.sin((t - 55.8) * 3))
    if t < 59.4:
        return lerp(-22.0, -50.0, ease((t - 57.6) / 1.8))
    if t < 60.4:
        return -50.0 + 4 * math.sin((t - 59.4) * 12) * (1 - (t - 59.4))
    if 76.0 < t < 79.0:
        return -50.0 + 1.5 * math.sin(t * 10)
    if 97.8 < t < 99.4:
        return -50.0 + 5 * math.sin(math.pi * (t - 97.8) / 1.6)
    if t < 116.4:
        return -50.0
    if t < 120.4:
        return lerp(-50.0, 90.0, ease((t - 116.4) / 4.0))
    if t < 129.5:
        return 90.0
    s = t - 129.5
    return 90.0 + (100 * s * s / 6 if s < 3 else 150 + 100 * (s - 3))


def tip(ang, k=0):
    a = math.radians(ang + 90 * k)
    return WMX + BL * math.cos(a), HUBY + BL * math.sin(a)


def blades(d, ang):
    for k in range(4):
        a = math.radians(ang + 90 * k)
        c, s = math.cos(a), math.sin(a)
        nx, ny = -s, c
        p = lambda r, o: (P(WMX + c * r + nx * o), P(HUBY + s * r + ny * o))
        d.line([p(0, 0), p(BL, 0)], fill=(130, 85, 55), width=P(11))
        d.polygon([p(55, 6), p(BL - 4, 6), p(BL - 4, 50), p(55, 44)], fill=(250, 245, 228))
        for r in range(75, BL, 38):
            d.line([p(r, 6), p(r, 48)], fill=(175, 130, 90), width=P(3))
        d.line([p(55, 27), p(BL - 4, 27)], fill=(175, 130, 90), width=P(3))
        d.line([p(55, 6), p(BL - 4, 6)], fill=(150, 105, 70), width=P(3))
    circ(d, WMX, HUBY, 18, (120, 75, 45))
    circ(d, WMX, HUBY, 9, (255, 205, 60))


# ---------------------------------------------------------------- objets
def sun_hat(d, x, y, tilt=0.0):
    """Le chapeau de paille de Hazel : y = bas du bord."""
    ell(d, x, y, 46, 11, (215, 170, 85))
    ell(d, x, y - 2, 44, 9, (240, 205, 120))
    d.chord([P(x - 26 + tilt), P(y - 34), P(x + 26 + tilt), P(y + 6)], 180, 360, fill=(240, 205, 120))
    d.rectangle([P(x - 26 + tilt * 0.6), P(y - 10), P(x + 26 + tilt * 0.6), P(y - 3)], fill=(225, 60, 65))
    for k in range(5):
        a = k * 2 * math.pi / 5
        circ(d, x + 16 + tilt * 0.6 + 5 * math.cos(a), y - 9 + 5 * math.sin(a), 4, (255, 255, 255))
    circ(d, x + 16 + tilt * 0.6, y - 9, 3, (255, 200, 40))


def pinwheel(d, x, y, r, rot, cols):
    for k in range(4):
        a = rot + k * math.pi / 2
        b = a + math.pi / 2
        d.polygon([(P(x), P(y)), (P(x + r * math.cos(a)), P(y + r * math.sin(a))),
                   (P(x + r * 0.7 * math.cos(a + 0.8)), P(y + r * 0.7 * math.sin(a + 0.8)))],
                  fill=cols[k % 2])
    circ(d, x, y, r * 0.15 + 1, (255, 255, 255))


def music_note(d, x, y, col):
    ell(d, x, y, 9, 7, col)
    d.line([P(x + 7), P(y), P(x + 7), P(y - 30)], fill=col, width=P(4))
    d.line([P(x + 7), P(y - 30), P(x + 18), P(y - 22)], fill=col, width=P(4))


def wind_puffs(d, sx, sy, t, ex=880, n=3):
    for i in range(n):
        u = (t * 1.3 + i / n) % 1
        x = lerp(sx + 26, ex, u)
        y = sy + 14 * math.sin(u * 7 + i * 2) - 30 * u
        pts = [(P(x + j * 14), P(y + 6 * math.sin(j * 1.4 + t * 6))) for j in range(5)]
        d.line(pts, fill=(150, 200, 240), width=P(9))
        d.line(pts, fill=(255, 255, 255), width=P(5))


def wind_streaks(d, t, k=1.0):
    for i in range(7):
        x = (i * 230 + t * 380) % 1600 - 200
        y = 150 + (i * 67) % 330
        pts = [(P(x + j * 18), P(y + 6 * math.sin(j * 0.9 + t * 4 + i))) for j in range(6)]
        d.line(pts, fill=(255, 255, 255), width=P(4))
        if i % 2:
            d.arc([P(x + 100), P(y - 16), P(x + 130), P(y + 14)], 180, 450, fill=(255, 255, 255), width=P(4))


def petals(d, t, t0, n=36):
    cols = [(255, 200, 40), (255, 255, 255), (255, 150, 190), (190, 140, 240), (120, 200, 255)]
    for i in range(n):
        r = random.Random(i * 17 + 3)
        ts = t0 + r.uniform(0, 6)
        if t < ts:
            continue
        a = t - ts
        x = (r.uniform(-200, 600) + a * r.uniform(150, 260)) % 1500 - 100
        y = r.uniform(140, 560) + 30 * math.sin(a * 2 + i)
        ell(d, x, y, 7 * abs(math.cos(a * 3 + i)) + 2, 5, cols[i % 5])


def leaf(d, x, y, rot):
    c, s = math.cos(rot), math.sin(rot)
    d.polygon([(P(x - 14 * c), P(y - 14 * s)), (P(x + 6 * s), P(y - 6 * c)), (P(x + 14 * c), P(y + 14 * s)),
               (P(x - 6 * s), P(y + 6 * c))], fill=(110, 185, 80))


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


# ---------------------------------------------------------------- l'invitée : Hazel la petite renarde
FO, FOD, FC, FDK = (238, 128, 52), (205, 98, 38), (255, 242, 224), (85, 52, 45)


def fox(d, x, fy, t, mood="smile", talk=0.0, walk=0.0, arms="down", sit=False, hat=False, reach=None):
    """Hazel la petite renarde (de face). Renvoie (haut de tête, mains)."""
    # queue touffue à bout blanc
    sway = 10 * math.sin(t * 2.5)
    for k in range(7):
        u = k / 6
        cx = x - 38 - 52 * u + sway * u
        cy = fy - 30 - 80 * u + 10 * u * u
        r = 18 + 10 * math.sin(math.pi * min(1, u * 1.2))
        circ(d, cx, cy, r + 2, FOD)
        circ(d, cx, cy, r, FC if k >= 5 else FO)
    by = fy - 66 + (12 if sit else 0)
    for sx in (-1, 1):
        lift = max(0, math.sin(walk * 12 + (0 if sx < 0 else math.pi))) * 8 if walk else 0
        if sit:
            ell(d, x + sx * 30, fy - 10, 20, 12, FDK)
        else:
            d.rounded_rectangle([P(x + sx * 18 - 11), P(fy - 42 - lift), P(x + sx * 18 + 11), P(fy - lift)],
                                radius=P(8), fill=FDK)
    ell(d, x, by, 40, 44, FOD)
    ell(d, x, by - 1, 37, 41, FO)
    ell(d, x, by + 8, 22, 29, FC)
    hx, hy = x, by - 80
    # bras
    hands = []
    for sx in (-1, 1):
        sh = (x + sx * 30, by - 22)
        if arms == "cheer":
            hd = (x + sx * 58, by - 86 + 8 * math.sin(t * 8 + sx))
        elif arms == "hold" and sx > 0:
            hd = (x + 54, by - 34)
        elif arms == "give":
            hd = (x + sx * 34, by - 6)
        elif arms == "reach" and sx > 0 and reach:
            hd = reach
        else:
            hd = (x + sx * 42, by + 16)
        d.line([P(sh[0]), P(sh[1]), P(hd[0]), P(hd[1])], fill=FOD, width=P(18))
        d.line([P(sh[0]), P(sh[1]), P(hd[0]), P(hd[1])], fill=FO, width=P(13))
        circ(d, hd[0], hd[1], 10, FDK)
        hands.append(hd)
    # oreilles pointues
    for sx in (-1, 1):
        d.polygon([(P(hx + sx * 42), P(hy - 12)), (P(hx + sx * 10), P(hy - 36)), (P(hx + sx * 40), P(hy - 76))],
                  fill=FOD)
        d.polygon([(P(hx + sx * 36), P(hy - 18)), (P(hx + sx * 17), P(hy - 34)), (P(hx + sx * 37), P(hy - 62))],
                  fill=(255, 190, 180))
        d.polygon([(P(hx + sx * 39.5), P(hy - 64)), (P(hx + sx * 33), P(hy - 62)), (P(hx + sx * 40), P(hy - 76))],
                  fill=FDK)
    circ(d, hx, hy, 42, FOD)
    circ(d, hx, hy - 1, 40, FO)
    for sx in (-1, 1):
        ell(d, hx + sx * 21, hy + 17, 21, 15, FC)
    ell(d, hx, hy + 20, 17, 13, FC)
    ell(d, hx, hy + 9, 8, 6, FDK)
    circ(d, hx - 2, hy + 7, 2, (150, 120, 120))
    eyes(d, hx, hy - 6, 16, 7, mood, t, 2.1)
    mouth(d, hx, hy + 23, mood, talk, 7)
    br = 11 if mood == "puff" else 6
    circ(d, hx - 30, hy + 8, br, (255, 160, 150))
    circ(d, hx + 30, hy + 8, br, (255, 160, 150))
    if hat:
        sun_hat(d, hx, hy - 30)
    return (hx, hy - 74), hands


# ---------------------------------------------------------------- états des personnages
def arc_pos(t, t0, t1, a, b, h):
    g = clamp01((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) - h * math.sin(math.pi * g)


def hang_point(ang):
    tx, ty = tip(ang, 2)
    return tx, ty + 134


def nuno_state(t):
    """nx, gy, mood, lean, run"""
    nx, gy, mood, lean, run = NX0, GY, "happy", 0.0, 0.0
    if t < 4.6:
        if 0.6 < t < 3.6:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.5)) * 40
    elif t < 10.4:
        mood = "happy"
    elif t < 13.4:
        for tb in (11.0, 11.8, 12.6):
            if tb - 0.1 < t < tb + 0.12:
                gy += 7
    elif t < 19.4:
        lean = 5 * math.sin(t * 3)
    elif t < 53.8:
        mood = "smile"
        if 28.6 < t < 31.6 or 44.0 < t < 51.8:
            mood = "sad"
        if 21.0 < t < 23.0:
            mood = "happy"
    elif t < 54.8:
        nx, run, mood = lerp(NX0, 600, ease((t - 53.8) / 1.0)), t, "happy"
    elif t < 55.8:
        nx, gy = arc_pos(t, 54.8, 55.8, (600, GY), hang_point(-20), 150)
        mood = "happy"
    elif t < 59.4:
        nx, gy = hang_point(mill_angle(t))
        mood = "strain"
        lean = 5 * math.sin(t * 4)
        nx -= lean
    elif t < 60.0:
        hx, hy = hang_point(-50)
        g = (t - 59.4) / 0.6
        nx, gy, mood = hx, lerp(hy, GY, g * g), "oops"
    elif t < 67.8:
        nx = hang_point(-50)[0]
        mood = "dizzy" if t < 62.4 else ("oops" if t < 65.4 else "happy")
    elif t < 69.2:
        nx, run = lerp(hang_point(-50)[0], NX0, ease((t - 67.8) / 1.4)), t
    elif t < 112.0:
        mood = "smile"
        if 79.0 < t < 86.4 or 95.0 < t < 98.8 or t > 104.8:
            mood = "happy"
        if 98.8 <= t < 104.8:
            mood = "sad"
        if 106.4 < t < 108.0:
            gy -= bounce(t, 7, 12)
    elif t < 120.4:
        mood = "puff"
        lean = 4 * math.sin(t * 2) if t < 116.4 else 6
    else:
        mood = "happy"
        if 122.8 < t < 124.2 or t > 141.0:
            gy -= bounce(t, 6, 16)
        if t > 141.0:
            lean = 8 * math.sin(t * 3)
    return nx, gy, mood, lean, run


def lulu_state(t):
    """lx, gy, mood, lift, lean"""
    lx, gy, mood, lift, lean = LX0, GY, "happy", 0.0, 0.0
    if t < 5.0:
        lift = bounce(t + 0.5, 3, 8)
    elif t < 24.0:
        if 10.0 < t < 10.6:
            lift = 14 * math.sin(math.pi * (t - 10.0) / 0.6)
        if 18.4 < t < 19.6:
            lift = bounce(t, 6, 10)
    elif t < 112.0:
        mood = "smile"
        if 47.8 < t < 51.8 or 98.8 < t < 104.8:
            mood = "sad"
        elif 57.8 < t < 63.4:
            mood = "oops"
        elif 81.0 < t < 89.8 or 95.2 < t < 98.8 or t > 104.8:
            mood = "happy"
        if 81.2 < t < 86.4:
            lean = 4 * math.sin(t * 20)
        if 95.2 < t < 97.6:
            lift = bounce(t, 4, 8)
            lean = 6 * math.sin(t * 4)
        if 108.3 < t < 109.9:
            lift = bounce(t, 7, 12)
    elif t < 120.4:
        mood = "puff"
    else:
        if 122.8 < t < 124.2 or t > 141.0:
            lift = bounce(t + 0.3, 6, 14)
    return lx, gy, mood, lift, lean


def hazel_state(t):
    """hx, fy, mood, walk, arms, sit, hat, lift"""
    hx, mood, walk, arms, sit, hat, lift = HX0, "smile", 0.0, "down", False, False, 0.0
    if t < 24.4:
        return 1420, GY, "sad", 0.0, "down", False, False, 0.0
    if t < 28.6:
        hx, walk, mood = lerp(1420, HX0, ease((t - 24.4) / 4.2)), t, "sad"
    elif t < 35.6:
        mood = "sad"
    elif t < 52.0:
        mood = "sad" if 43.8 < t < 51.8 else "smile"
    elif t < 59.8:
        mood = "oops" if 57.6 < t else "happy"
        if 54.8 < t < 55.8:
            arms = "cheer"
    elif t < 66.8:
        mood = "sad" if t < 65.4 else "smile"
    elif t < 98.8:
        mood = "smile"
        if 79.0 < t < 86.4 or 97.2 < t:
            mood = "happy"
    elif t < 104.8:
        mood = "sad"
        sit = t > 100.4
    elif t < 112.0:
        mood = "happy"
        if 110.1 < t < 111.6:
            arms, lift = "cheer", bounce(t, 7, 12)
    elif t < 120.5:
        mood = "puff"
    elif t < 121.6:
        hx, walk, mood = lerp(HX0, 870, ease((t - 120.5) / 1.1)), t, "happy"
    elif t < 122.5:
        hx, arms, mood = 870, "reach", "happy"
    elif t < 124.4:
        hx, hat, mood = 870, True, "happy"
        arms = "cheer"
        lift = bounce(t, 6, 14) if t > 122.8 else 0
    elif t < 126.0:
        hx, hat, walk, mood = lerp(870, HX0, ease((t - 124.4) / 1.6)), True, t, "happy"
    else:
        hat, mood = True, "happy"
        if 134.6 < t < 136.4:
            arms = "give"
        if t > 136.2:
            arms = "hold"
        if t > 141.0:
            lift = bounce(t + 0.6, 6, 14)
    return hx, GY, mood, walk, arms, sit, hat, lift


def flutter_state(t):
    hover = (560 + 40 * math.sin(t * 1.2), 300 + 15 * math.sin(t * 2.6))
    hatside = (1035 - 10 * abs(math.sin(t * 3)), 160 + 4 * math.sin(t * 6))
    wool = (LX0 + 6 * math.sin(t * 8), GY - 112)
    high = (620 + 25 * math.sin(t * 1.5), 175 + 10 * math.sin(t * 3))
    if t < 19.6:
        return None
    if t < 21.6:
        g = ease((t - 19.6) / 2.0)
        return lerp(-60, hover[0], g), lerp(220, hover[1], g) + 30 * math.sin(g * 7)
    if t < 70.4:
        return hover
    if t < 72.0:
        g = ease((t - 70.4) / 1.6)
        return lerp(hover[0], hatside[0], g), lerp(hover[1], hatside[1], g)
    if t < 79.0:
        return hatside
    if t < 81.0:                                      # boing ! elle est renvoyée en faisant des loopings
        g = (t - 79.0) / 2.0
        a = g * 4 * math.pi
        bx, by = lerp(1035, wool[0], ease(g)), lerp(160, wool[1], ease(g))
        return bx + 70 * math.sin(a) * (1 - g), by - 60 * (1 - math.cos(a)) * (1 - g)
    if t < 85.0:
        return wool
    if t < 87.0:
        g = ease((t - 85.0) / 2.0)
        return lerp(wool[0], hover[0], g), lerp(wool[1], hover[1], g) - 40 * math.sin(math.pi * g)
    if t < 127.0:
        return hover
    if t < 128.0:
        g = ease(t - 127.0)
        return lerp(hover[0], high[0], g), lerp(hover[1], high[1], g)
    if t < 141.0:
        return high
    a = (t - 141.0) * 1.1
    g = ease((t - 141.0) / 1.5)
    return lerp(high[0], 640 + 300 * math.sin(a), g), lerp(high[1], 270 + 50 * math.sin(2 * a), g)


def ball_pos(t, ltop, ntop):
    """Le ballon rouge de Lulu."""
    head = (ntop[0], ntop[1] - 4)
    lpos = (ltop[0] + 20, ltop[1] - 6)
    if t < 10.4:
        return (LX0 + 85, GY - 25), 0.3
    if t < 11.0:
        p = arc_pos(t, 10.4, 11.0, lpos, head, 90)
        return p, t * 6
    if t < 13.4:
        for t0, t1, h in [(11.0, 11.8, 80), (11.8, 12.6, 90), (12.6, 13.4, 120)]:
            if t < t1:
                return arc_pos(t, t0, t1, head, head, h), t * 6
    if t < 19.4:
        return head, 0.3
    if t < 20.4:
        return arc_pos(t, 19.4, 20.4, head, BALL_REST, 120), t * 6
    return BALL_REST, 0.3


def scene(t, with_sun=True):
    img = BACK.copy()
    d = ImageDraw.Draw(img)
    sun(d, t)
    for base, y, k, sp in [(300, 150, 0.8, 10), (900, 210, 0.7, 14)]:
        x = (base + t * sp * (3 if t > 129.5 else 1)) % 1700 - 200
        plain_cloud(d, x, y, k)

    ang = mill_angle(t)
    blades(d, ang)
    # ---------------- le chapeau accroché à l'aile
    if t < 121.9:
        tx, ty = tip(ang, 0)
        wig = 6 * math.sin(t * 10) if 72.0 < t < 79.0 else 0.0
        hx_, hy_ = tx + wig, ty + 32
        d.line([P(tx), P(ty), P(hx_), P(hy_ - 8)], fill=(225, 60, 65), width=P(4))
        sun_hat(d, hx_, hy_, wig)

    nx, ngy, nmood, nlean, nrun = nuno_state(t)
    lx, lgy, lmood, llift, llean = lulu_state(t)
    hzx, hfy, hmood, hwalk, harms, hsit, hhat, hlift = hazel_state(t)

    # ---------------- Hazel
    reach = tip(90, 0) if harms == "reach" else None
    if reach:
        reach = (reach[0], reach[1] + 22)
    htop, hands = fox(d, hzx, hfy - hlift, t, hmood, talking("hazel", t), hwalk, harms, hsit, hhat, reach)

    # ---------------- Lulu
    ltop = lamb(d, lx, lgy, t, lmood, talking("lulu", t), False, llift, 0.0, llean)
    if lmood == "puff":
        for sx in (-1, 1):
            circ(d, ltop[0] + sx * 18, ltop[1] + 58, 8, (255, 165, 185))
    # ---------------- le ballon par terre
    bpos, brot = ball_pos(t, ltop, (nx, ngy - 230))
    if t < 10.4 or t >= 20.4:
        ball(d, bpos[0], bpos[1], brot)

    # ---------------- Nuno
    ntop = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if nmood == "puff":
        for sx in (-1, 1):
            circ(d, ntop[0] + sx * 29, ntop[1] + 84, 12, (255, 170, 185))
    if 59.9 < t < 62.6:
        dizzy_stars(d, ntop[0], ntop[1] + 10, t)
    if 59.9 < t < 60.9:
        splash_stars(d, nx, GY - 20, (t - 59.9) / 1.0, 8, 50)
    if 10.4 <= t < 20.4:
        bpos, brot = ball_pos(t, ltop, ntop)
        ball(d, bpos[0], bpos[1], brot)

    # ---------------- le chapeau qui descend jusqu'à la tête de Hazel
    if 121.9 <= t < 122.5:
        a = (tip(90, 0)[0], tip(90, 0)[1] + 32)
        b = (htop[0], htop[1] + 44)
        p = arc_pos(t, 121.9, 122.5, a, b, 40)
        sun_hat(d, p[0], p[1])

    # ---------------- Flutter
    fp = flutter_state(t)
    ftop = None
    if fp:
        k = 1.3 if not (81.0 <= t < 85.0) else 1.1
        ftop = butterfly(d, fp[0], fp[1], t, k, (255, 140, 40), (255, 210, 70), True, talking("flutter", t))
        if 81.0 <= t < 85.0:                              # cachée dans la laine de Lulu
            for dx in (-22, 0, 22):
                circ(d, fp[0] + dx, fp[1] + 22, 16, LW)
        if 79.0 < t < 82.0:
            pass

    # ---------------- les moulinets offerts par Hazel
    if t > 136.2:
        g = back((t - 136.2) / 0.5)
        rot = (t - 136.2) * 9
        # Nuno le tient dans la bouche
        mx, my = ntop[0], ntop[1] + 96
        d.line([P(mx + 6), P(my), P(mx + 6 + 46 * g), P(my - 70 * g)], fill=(150, 105, 70), width=P(5))
        pinwheel(d, mx + 6 + 46 * g, my - 70 * g, 34 * g, rot, [(80, 150, 240), (150, 200, 255)])
        mx, my = ltop[0], ltop[1] + 66
        d.line([P(mx + 4), P(my), P(mx + 20 * g), P(my - 110 * g)], fill=(150, 105, 70), width=P(5))
        pinwheel(d, mx + 20 * g, my - 110 * g, 32 * g, rot + 1, [(175, 110, 230), (220, 180, 250)])
        hd = hands[1]
        d.line([P(hd[0]), P(hd[1] + 6), P(hd[0]), P(hd[1] - 60 * g)], fill=(150, 105, 70), width=P(5))
        pinwheel(d, hd[0], hd[1] - 60 * g, 32 * g, rot + 2, [(255, 90, 110), (255, 200, 60)])
        if ftop:
            pinwheel(d, fp[0] + 30, fp[1] - 10, 12 * g, rot * 1.3, [(120, 210, 140), (255, 255, 255)])
        if t < 137.8:
            for c in (ntop, ltop, htop):
                splash_stars(d, c[0], c[1] - 10, (t - 136.2) / 1.6, 6, 30)

    # ---------------- effets
    if 95.4 < t < 97.8:                                   # Lulu chante
        for i in range(4):
            u = ((t - 95.4) * 0.9 + i * 0.25) % 1
            music_note(d, ltop[0] + 30 + 90 * u, ltop[1] - 10 - 120 * u + 12 * math.sin(u * 9),
                       [(175, 110, 230), (255, 120, 170), (80, 150, 240), (255, 170, 40)][i])
    if 97.8 < t < 99.4:                                   # une toute petite brise
        g = (t - 97.8) / 1.6
        leaf(d, lerp(150, 1000, g), 420 - 80 * math.sin(math.pi * g), t * 5)
        wind_puffs(d, 150, 420, t, 900, 2)
    if 112.0 < t < 116.4:                                 # on prend une grande inspiration
        pass
    if 116.4 < t < 120.4:
        wind_puffs(d, ntop[0] + 20, ntop[1] + 100, t)
        wind_puffs(d, ltop[0] + 30, ltop[1] + 66, t + 0.3)
        wind_puffs(d, htop[0] + 20, htop[1] + 100, t + 0.6)
        if fp:
            wind_puffs(d, fp[0] + 10, fp[1], t + 0.15, 880, 2)
    if 108.3 < t < 109.9:
        splash_stars(d, ltop[0], ltop[1] - 10, (t - 108.3) / 1.6, 8, 30)
    if 104.9 < t < 106.3:
        splash_stars(d, ntop[0], ntop[1] - 10, (t - 104.9) / 1.4, 8, 30)
    if 122.5 < t < 124.1:
        splash_stars(d, htop[0], htop[1] + 20, (t - 122.5) / 1.6, 10, 40)
    if t > 129.5:
        wind_streaks(d, t)
        petals(d, t, 129.5, 30)
    if t > 141.0:
        confetti(d, t, 141.0, 34)

    ANCHORS["nuno"] = ntop
    ANCHORS["lulu"] = ltop
    ANCHORS["hazel"] = htop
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
