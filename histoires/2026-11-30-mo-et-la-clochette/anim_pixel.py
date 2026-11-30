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


# ---------------------------------------------------------------- monde : la colline aux étoiles, nuit d'été
LX0, NX0, MX0 = 200, 460, 610              # places de Lulu, Nuno et Mo
RX, RTOP = 900, GY - 128                   # le gros rocher (centre, hauteur où l'on se tient dessus)
BUX = 1110                                 # le buisson
HOUSEX = 1060                              # la maison de Mo (2e décor)
SWITCH = 122.2                             # changement de décor (fondu au noir)
MOONX, MOONY = 1165, 110
G1, G2, G3 = (40, 95, 75), (48, 108, 82), (58, 122, 90)
NIGHT_T, NIGHT_B = (22, 30, 78), (78, 82, 150)


def night_sky(d):
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(NIGHT_T, NIGHT_B, u))
    rng = random.Random(11)
    for _ in range(70):
        x, y = rng.uniform(0, 1280), rng.uniform(10, 420)
        circ(d, x, y, rng.choice([2, 2, 3, 4]), rng.choice([(255, 255, 230), (220, 230, 255), (255, 240, 180)]))


def mountains(d):
    for row, (col, base) in enumerate([((70, 62, 120), 560), ((88, 76, 138), 575)]):
        peaks = [(80, 300), (390, 275), (720, 310), (1010, 265), (1260, 320)] if row == 0 else \
                [(230, 390), (560, 380), (870, 395), (1150, 385)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            k = 0.38
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=(190, 190, 230))
            for j in range(-2, 3):
                circ(d, px + j * wv * k * 0.4, py + (base - py) * k, wv * k * 0.22, (190, 190, 230))


def pine(d, x, y, h, col=(30, 75, 65)):
    d.rectangle([P(x - 6), P(y - 14), P(x + 6), P(y)], fill=(70, 55, 45))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (45, 100, 80), k * 0.25))


def flower(d, x, y, r, col):
    for k in range(5):
        a = k * 2 * math.pi / 5
        circ(d, x + r * math.cos(a), y + r * math.sin(a), r * 0.75, col)
    circ(d, x, y, r * 0.6, (240, 210, 90))


def ground(d, seed):
    for cx, cy, rx, ry, c in [(170, 600, 330, 95, (38, 88, 72)), (640, 615, 360, 70, (34, 82, 68)),
                              (1120, 610, 330, 85, (40, 92, 74))]:
        ell(d, cx, cy, rx, ry, c)
    d.rectangle([0, P(592), int(W * S), int(H * S)], fill=G1)
    for i in range(4):
        d.rectangle([0, P(614 + i * 26), int(W * S), int(H * S)], fill=lerpc(G2, G3, i / 3))
    rng = random.Random(seed)
    for _ in range(26):
        x, y = rng.uniform(0, 1280), rng.uniform(612, 715)
        flower(d, x, y, rng.uniform(5, 8), rng.choice([(200, 160, 230), (230, 150, 180), (210, 210, 240)]))
    for _ in range(30):
        x, y = rng.uniform(0, 1280), rng.uniform(605, 716)
        d.line([P(x), P(y), P(x - 4), P(y - 12)], fill=(70, 140, 100), width=P(3))
        d.line([P(x), P(y), P(x + 5), P(y - 10)], fill=(70, 140, 100), width=P(3))


def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    night_sky(d)
    mountains(d)
    for x, hh in [(40, 120), (330, 140), (395, 110), (620, 125), (1240, 135)]:
        pine(d, x, 600, hh)
    ground(d, 5)
    # le gros rocher
    ell(d, RX, GY - 50, 118, 82, (85, 90, 125))
    ell(d, RX - 6, GY - 56, 110, 74, (115, 120, 160))
    ell(d, RX - 36, GY - 92, 46, 20, (145, 150, 190))
    for dx, dy in [(40, -30), (60, -70), (-60, -40)]:
        ell(d, RX + dx, GY + dy, 14, 7, (90, 140, 100))
    bush(d)
    return img


def molehill(d, x, y, k=1.0):
    ell(d, x, y, 34 * k, 18 * k, (95, 65, 45))
    ell(d, x - 4 * k, y - 4 * k, 26 * k, 12 * k, (125, 88, 60))
    circ(d, x - 10 * k, y - 8 * k, 4 * k, (150, 110, 75))


def make_back2():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    night_sky(d)
    mountains(d)
    for x, hh in [(60, 130), (150, 105), (470, 120), (1250, 140)]:
        pine(d, x, 600, hh)
    ground(d, 8)
    # petit chemin et petites taupinières
    for i, x in enumerate([60, 230, 400, 570, 740]):
        molehill(d, x, 690 - (i % 2) * 14, 0.9)
    # la maison de Mo : une grosse butte de terre avec une porte ronde
    hx = HOUSEX
    ell(d, hx, GY + 20, 182, 160, (95, 65, 45))
    ell(d, hx - 6, GY + 16, 172, 150, (125, 88, 60))
    for dx, dy in [(-120, -70), (-40, -128), (60, -120), (130, -60)]:
        for j in range(3):
            d.line([P(hx + dx + j * 6), P(GY + dy), P(hx + dx + j * 6 - 6 + j * 6), P(GY + dy - 16)],
                   fill=(70, 140, 100), width=P(4))
    circ(d, hx, GY - 40, 50, (90, 60, 40))
    circ(d, hx, GY - 40, 44, (70, 150, 95))
    d.rectangle([P(hx - 50), P(GY - 30), P(hx + 50), P(GY + 4)], fill=(125, 88, 60))
    d.rectangle([P(hx - 44), P(GY - 40), P(hx + 44), P(GY)], fill=(70, 150, 95))
    for j in (-22, 0, 22):
        d.line([P(hx + j), P(GY - 80), P(hx + j), P(GY)], fill=(55, 125, 80), width=P(3))
    circ(d, hx + 30, GY - 30, 5, (255, 210, 80))
    circ(d, hx + 110, GY - 92, 22, (90, 60, 40))
    circ(d, hx + 110, GY - 92, 18, (255, 215, 120))
    d.line([P(hx + 110), P(GY - 110), P(hx + 110), P(GY - 74)], fill=(90, 60, 40), width=P(3))
    d.line([P(hx + 92), P(GY - 92), P(hx + 128), P(GY - 92)], fill=(90, 60, 40), width=P(3))
    # petite lanterne
    d.line([P(hx - 150), P(GY), P(hx - 150), P(GY - 110)], fill=(90, 60, 40), width=P(6))
    d.line([P(hx - 150), P(GY - 106), P(hx - 128), P(GY - 106)], fill=(90, 60, 40), width=P(5))
    d.rectangle([P(hx - 138), P(GY - 104), P(hx - 118), P(GY - 78)], fill=(255, 215, 110))
    d.rectangle([P(hx - 140), P(GY - 108), P(hx - 116), P(GY - 102)], fill=(60, 45, 40))
    return img


def bush(d, front=False):
    if not front:
        for dx, dy, r in [(-60, -30, 46), (60, -30, 46), (-30, -70, 50), (30, -72, 50), (0, -40, 60)]:
            circ(d, BUX + dx, GY + dy, r + 4, (25, 70, 50))
        for dx, dy, r in [(-60, -30, 46), (60, -30, 46), (-30, -70, 50), (30, -72, 50), (0, -40, 60)]:
            circ(d, BUX + dx, GY + dy, r, (40, 110, 70))
        for dx, dy in [(-40, -80), (20, -95), (50, -50), (-70, -40)]:
            circ(d, BUX + dx, GY + dy, 6, (230, 150, 190))
    else:
        for dx, dy, r in [(-70, -10, 40), (70, -10, 40), (-30, -20, 44), (30, -22, 44), (0, 0, 46)]:
            circ(d, BUX + dx, GY + dy, r + 4, (25, 70, 50))
        for dx, dy, r in [(-70, -10, 40), (70, -10, 40), (-30, -20, 44), (30, -22, 44), (0, 0, 46)]:
            circ(d, BUX + dx, GY + dy, r, (45, 120, 76))
        for dx, dy in [(-30, -40), (40, -30)]:
            circ(d, BUX + dx, GY + dy, 6, (230, 150, 190))


BACK = make_back()
BACK2 = make_back2()


def moon(d, t):
    cx, cy = MOONX, MOONY + 4 * math.sin(t * 0.8)
    circ(d, cx, cy, 66, (90, 95, 160))
    circ(d, cx, cy, 58, (250, 240, 190))
    circ(d, cx + 22, cy - 24, 9, (235, 222, 170))
    circ(d, cx - 28, cy + 22, 7, (235, 222, 170))
    for sx in (-1, 1):
        d.arc([P(cx + sx * 18 - 9), P(cy - 12), P(cx + sx * 18 + 9), P(cy + 2)], 200, 340, fill=(110, 90, 70),
              width=P(4))
    d.arc([P(cx - 16), P(cy), P(cx + 16), P(cy + 20)], 20, 160, fill=(110, 90, 70), width=P(4))
    circ(d, cx - 32, cy + 8, 7, (250, 190, 160))
    circ(d, cx + 32, cy + 8, 7, (250, 190, 160))


def twinkles(d, t, n=14):
    for i in range(n):
        r = random.Random(i * 13 + 2)
        x, y = r.uniform(30, 1250), r.uniform(20, 380)
        if abs(x - MOONX) < 90 and abs(y - MOONY) < 90:
            continue
        s = 5 + 6 * abs(math.sin(t * r.uniform(1.0, 2.2) + i))
        star(d, x, y, s, 0, (255, 245, 190))


def cloud(d, x, y, k, col=(120, 125, 175)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def big_cloud_x(t):
    if t < 72.4:
        return None
    if t < 74.4:
        return lerp(1480, MOONX, ease((t - 72.4) / 2.0))
    if t < 82.4:
        return MOONX + 10 * math.sin(t)
    if t < 86.0:
        return lerp(MOONX, 1520, ease((t - 82.4) / 3.6))
    return None


def darkness(t):
    return 0.5 * (ease((t - 73.6) / 1.0) - ease((t - 82.6) / 1.4))


def firefly(d, x, y, t, i):
    b = 0.6 + 0.4 * math.sin(t * 5 + i)
    circ(d, x, y, 6 + 3 * b, lerpc((60, 90, 90), (190, 230, 120), b))
    circ(d, x, y, 3 + b, (255, 255, 180))


def fireflies(d, t, t0, n=26):
    for i in range(n):
        r = random.Random(i * 29 + 5)
        ts = t0 + r.uniform(0, 2.5)
        if t < ts:
            continue
        g = ease((t - ts) / 3.0)
        tx, ty = r.uniform(80, 1200), r.uniform(150, 560)
        x = lerp(HOUSEX + r.uniform(-60, 60), tx, g) + 25 * math.sin(t * r.uniform(0.8, 1.6) + i)
        y = lerp(GY - 120, ty, g) + 20 * math.cos(t * r.uniform(0.7, 1.4) + i)
        firefly(d, x, y, t, i)


def shooting_star(d, t, t0):
    g = (t - t0) / 1.4
    if not (0 <= g <= 1):
        return
    x, y = lerp(200, 900, g), lerp(60, 240, g)
    for j in range(8):
        circ(d, x - j * 22, y - j * 5.6, 7 - j * 0.8, (255, 250, 200) if j < 3 else (200, 200, 240))
    star(d, x, y, 14, g * 6, (255, 240, 150))


def leaf_hat(d, x, y):
    for dx, dy, c in [(-22, 2, (60, 150, 80)), (0, -8, (80, 175, 95)), (22, 0, (60, 150, 80)),
                      (-8, 10, (90, 185, 100)), (14, 12, (70, 160, 85))]:
        cx, cy = x + dx, y + dy
        d.polygon([(P(cx - 16), P(cy)), (P(cx), P(cy - 9)), (P(cx + 16), P(cy)), (P(cx), P(cy + 9))], fill=c)
        d.line([P(cx - 12), P(cy), P(cx + 12), P(cy)], fill=(40, 100, 55), width=P(2))


def leaf_burst(d, cx, cy, g, n=12, seed=1):
    if not (0 <= g <= 1):
        return
    for i in range(n):
        r = random.Random(i + seed * 50)
        a = r.uniform(math.pi * 1.05, math.pi * 1.95)
        sp = r.uniform(100, 240)
        x = cx + sp * g * math.cos(a)
        y = cy + sp * g * math.sin(a) + 260 * g * g
        c = (60, 150, 80) if i % 2 else (90, 185, 100)
        d.polygon([(P(x - 10), P(y)), (P(x), P(y - 6)), (P(x + 10), P(y)), (P(x), P(y + 6))], fill=c)


def music_note(d, x, y, col=(255, 225, 90)):
    ell(d, x, y, 8, 6, col)
    d.line([P(x + 7), P(y), P(x + 7), P(y - 26)], fill=col, width=P(4))
    d.line([P(x + 7), P(y - 26), P(x + 17), P(y - 18)], fill=col, width=P(4))


def ring_notes(d, bx, by, t):
    for j in range(3):
        u = (t * 0.9 + j / 3) % 1
        x = bx + 30 + 50 * u + 8 * math.sin(t * 5 + j)
        y = by - 10 - 90 * u
        if u < 0.9:
            music_note(d, x, y, (255, 225, 90) if j % 2 else (255, 255, 255))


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
        x = 640 + rad * math.cos(ang) * 1.3
        y = 360 + rad * 0.55 * math.sin(ang) - 60
        if i % 3 == 0:
            star(d, x, y, 9, a * 3 + i, cols[i % 6])
        else:
            ell(d, x, y, 7 * abs(math.cos(a * 4 + i)) + 2, 5, cols[i % 6])


# ---------------------------------------------------------------- l'invité : Mo la petite taupe
MOLE, MOLED, MBELLY = (100, 88, 118), (75, 65, 92), (140, 128, 156)
MPINK, MPINKD = (255, 150, 170), (225, 105, 135)
CAP, CAPW = (80, 125, 225), (245, 245, 255)


def mole(d, x, gy, t, mood="smile", talk=0.0, hop=0.0, lean=0.0, walk=0.0, k=1.1):
    """Mo la petite taupe (de face), bonnet de nuit bleu rayé. Renvoie le haut de la tête."""
    gy = gy - hop

    def X(v):
        return x + v * k

    def Y(v):
        return gy + v * k

    for sx in (-1, 1):                                       # pieds roses
        st = math.sin(walk * 12 + sx) * 5 if walk else 0
        ell(d, X(sx * 22), Y(-6 - max(0, st * sx)), 16 * k, 8 * k, MPINK)
    ell(d, x, Y(-44), 46 * k, 42 * k, MOLED)
    ell(d, x, Y(-46), 43 * k, 39 * k, MOLE)
    ell(d, x, Y(-36), 26 * k, 26 * k, MBELLY)
    for sx in (-1, 1):                                       # grosses pattes roses avec griffes
        sw = math.sin(walk * 12 + sx * 1.5) * 6 if walk else 0
        px, py = X(sx * 46), Y(-50 + sw)
        ell(d, px, py, 15 * k, 12 * k, MPINK)
        for j in (-1, 0, 1):
            d.line([P(px + sx * 10 * k), P(py + j * 6 * k), P(px + sx * 18 * k), P(py + j * 8 * k)],
                   fill=(250, 245, 235), width=P(3))
    hx, hy0 = X(lean), Y(-104)
    circ(d, hx, hy0, 37 * k, MOLED)
    circ(d, hx, hy0, 34 * k, MOLE)
    ell(d, hx, hy0 + 14 * k, 20 * k, 14 * k, MBELLY)
    eyes(d, hx, hy0 - 6 * k, 14 * k, 4 * k, mood, t, 0.7)
    ell(d, hx, hy0 + 6 * k, 14 * k, 10 * k, MPINK)           # gros nez rose
    ell(d, hx, hy0 + 4 * k, 9 * k, 5 * k, (255, 190, 205))
    circ(d, hx - 4 * k, hy0 + 8 * k, 2 * k, MPINKD)
    circ(d, hx + 4 * k, hy0 + 8 * k, 2 * k, MPINKD)
    mouth(d, hx, hy0 + 22 * k, mood, talk, 6 * k)
    circ(d, hx - 24 * k, hy0 + 10 * k, 5 * k, (230, 140, 170))
    circ(d, hx + 24 * k, hy0 + 10 * k, 5 * k, (230, 140, 170))
    # bonnet de nuit bleu à rayures, pompon jaune
    d.polygon([(P(hx - 32 * k), P(hy0 - 18 * k)), (P(hx + 32 * k), P(hy0 - 18 * k)),
               (P(hx + 26 * k), P(hy0 - 44 * k)), (P(hx + 56 * k), P(hy0 - 58 * k)),
               (P(hx + 4 * k), P(hy0 - 56 * k)), (P(hx - 26 * k), P(hy0 - 40 * k))], fill=CAP)
    d.line([P(hx - 22 * k), P(hy0 - 44 * k), P(hx + 26 * k), P(hy0 - 46 * k)], fill=CAPW, width=P(5 * k))
    d.line([P(hx + 10 * k), P(hy0 - 55 * k), P(hx + 40 * k), P(hy0 - 55 * k)], fill=CAPW, width=P(4 * k))
    ell(d, hx, hy0 - 20 * k, 35 * k, 8 * k, CAPW)
    circ(d, hx + 58 * k, hy0 - 60 * k, 9 * k, (255, 215, 70))
    return hx, hy0 - 62 * k


# ---------------------------------------------------------------- états des personnages
WALK0, WALK1 = 114.0, SWITCH                 # la marche (décor 1)
IN0, IN1 = SWITCH, 128.0                     # l'arrivée (décor 2)


def walk1(t, a):
    return lerp(a, a + 680, (t - WALK0) / (WALK1 - WALK0))


def walk2(t, a, b):
    return lerp(a, b, ease((t - IN0) / (IN1 - IN0)) * 0.5 + 0.5 * clamp01((t - IN0) / (IN1 - IN0)))


def nuno_state(t):
    """nx, gy, mood, lean, run, dans le buisson, feuilles, sonne la clochette"""
    nx, gy, mood, lean, run, inbush, leaves, ring = NX0, GY, "smile", 0.0, 0.0, False, False, False
    if t < 9.4:
        mood = "happy"
        if 0.6 < t < 4.0:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.2)) * 40
        elif t > 4.0:
            gy -= bounce(t, 3, 6)
    elif t < 14.6:
        mood = "happy"
    elif t < 18.4:                                         # il compte les étoiles en tournant la tête
        mood = "happy"
        lean = 26 * math.sin((t - 14.6) * 3.2)
    elif t < 18.8:
        mood = "dizzy"
        gy -= 30 * math.sin(math.pi * (t - 18.4) / 0.4)
    elif t < 21.0:
        mood = "dizzy"
        lean = 10 * math.sin(t * 6)
    elif t < 31.0:
        mood = "happy" if t < 28 else "smile"
    elif t < 33.0:
        mood = "oops"
        nx += 4 * math.sin(t * 30) if t < 31.6 else 0
    elif t < 40.8:
        mood = "smile"
    elif t < 46.8:
        mood = "sad"
    elif t < 49.6:
        mood = "happy"
        gy -= bounce(t, 7, 12)
    elif t < 51.6:                                         # il court vers le rocher
        nx, mood, run = lerp(NX0, 820, ease((t - 49.6) / 2.0)), "happy", t
    elif t < 52.4:                                         # hop ! sur le rocher
        g = (t - 51.6) / 0.8
        nx = lerp(820, RX, g)
        gy = lerp(GY, RTOP, g) - 90 * math.sin(math.pi * g)
        mood = "happy"
    elif t < 55.2:
        nx, gy, mood = RX, RTOP, "happy"
        lean = 12 * math.sin(t * 2)
    elif t < 56.0:                                         # ça vacille...
        nx, gy, mood = RX, RTOP, "strain"
        lean = 18 * math.sin(t * 22)
    elif t < 56.8:                                         # ... et il tombe dans le buisson
        g = (t - 56.0) / 0.8
        nx = lerp(RX, BUX, g)
        gy = lerp(RTOP, GY + 40, g) - 70 * math.sin(math.pi * g)
        mood = "oops"
    elif t < 61.0:
        nx, gy, inbush = BUX, GY + 40, True
        mood = "oops" if t < 57.8 else "dizzy" if t < 59.0 else "happy"
        leaves = t > 57.4
    elif t < 61.6:
        g = (t - 61.0) / 0.6
        nx, gy, mood, leaves = BUX, lerp(GY + 40, GY, g) - 60 * math.sin(math.pi * g), "happy", True
        inbush = g < 0.3
    elif t < 64.6:
        nx, mood, leaves = BUX, "happy", True
    elif t < 67.0:
        nx, mood, run, leaves = lerp(BUX, NX0, ease((t - 64.6) / 2.4)), "happy", t, True
    elif t < 68.2:                                         # il se secoue
        mood = "closed"
        nx += 7 * math.sin(t * 45)
        leaves = t < 67.4
    elif t < 74.4:
        mood = "smile"
    elif t < 78.8:
        mood = "oops"
    elif t < 82.6:                                         # Flutter sur son nez
        mood = "oops" if t < 80.0 else "closed" if t < 81.8 else "happy"
    elif t < 92.6:
        mood = "smile" if t < 86 else "happy"
    elif t < 97.0:
        mood = "smile" if t < 95.0 else "oops"
    elif t < 101.4:
        mood = "sad"
    elif t < 103.6:
        mood = "smile"
    elif t < 113.0:                                        # la clochette !
        mood = "happy"
        ring = t < 108.0
        lean = 14 * math.sin(t * 9) if t < 105.0 else 0
        gy -= bounce(t, 6, 8) if t > 108.0 else 0
    elif t < WALK0:
        g = (t - 113.0) / 1.0
        nx = lerp(NX0, 760, g)
        gy -= 70 * math.sin(math.pi * g)
        mood = "happy"
    elif t < WALK1:
        nx, mood, run, ring = walk1(t, 760), "happy", t * 0.6, True
    elif t < IN1:
        nx, mood, run, ring = walk2(t, -90, 760), "happy", t * 0.6, True
    elif t < 133.0:
        nx, mood, ring = 760, "happy", t < 129.0
    else:
        nx, mood = 760, "happy"
        gy -= bounce(t, 6, 18)
        lean = 12 * math.sin(t * 4)
    return nx, gy, mood, lean, run, inbush, leaves, ring


def lulu_state(t):
    """lx, gy, mood, lift, walk"""
    lx, gy, mood, lift, walk = LX0, GY, "happy", 0.0, 0.0
    if t < 9.4:
        lift = bounce(t + 0.5, 3, 8)
    elif t < 21.0:
        mood = "happy"
    elif t < 40.8:
        mood = "smile"
    elif t < 46.8:
        mood = "sad"
    elif t < 55.4:
        mood = "smile" if t > 48 else "happy"
    elif t < 61.0:
        mood = "oops"
    elif t < 68.0:
        mood = "happy" if t < 64 else "smile"
    elif t < 74.2:
        mood = "smile"
    elif t < 82.6:
        mood = "oops"
    elif t < 88.6:
        mood = "smile"
    elif t < 90.6:                                         # elle appelle très fort
        mood = "happy"
        lift = 6
    elif t < 97.0:
        mood = "smile" if t < 95 else "oops"
    elif t < 103.6:
        mood = "sad" if t < 102.4 else "smile"
    elif t < 113.0:
        mood = "happy"
        if 108.2 < t < 111.6:
            lift = bounce(t, 7, 12)
    elif t < WALK0:
        lx, mood, walk = lerp(LX0, 430, ease(t - 113.0)), "happy", t
    elif t < WALK1:
        lx, mood, walk = walk1(t, 430), "happy", t * 0.6
    elif t < IN1:
        lx, mood, walk = walk2(t, -420, 400), "happy", t * 0.6
    else:
        lx, mood = 400, "happy"
        if t > 133.0:
            lift = bounce(t + 0.3, 6, 16)
    return lx, gy, mood, lift, walk


def mo_state(t):
    """x, gy, mood, hop, lean, walk"""
    if t < 26.0:
        return None
    mx, gy, mood, hop, lean, walk = MX0, GY, "smile", 0.0, 0.0, 0.0
    if t < 31.0:                                           # il arrive à petits pas en reniflant
        mx, walk = lerp(1380, 590, (t - 26.0) / 5.0), t * 0.7
        mood = "closed" if (t % 1.2) < 0.6 else "smile"
        lean = 6 * math.sin(t * 5)
    elif t < 31.5:                                         # bonk contre Nuno
        g = (t - 31.0) / 0.5
        mx, hop, mood = lerp(590, MX0, g), 20 * math.sin(math.pi * g), "oops"
    elif t < 33.0:
        mood = "oops"
    elif t < 34.6:
        mood = "happy"
    elif t < 40.8:
        mood = "smile"
    elif t < 47.0:
        mood = "sad"
    elif t < 56.0:
        mood = "smile"
    elif t < 61.6:
        mood = "oops"
    elif t < 64.0:
        mood = "happy"
        hop = bounce(t, 8, 8)
    elif t < 74.2:
        mood = "smile"
    elif t < 82.6:
        mood = "oops" if t < 80 else "happy"
    elif t < 92.6:
        mood = "smile"
    elif t < 95.0:                                         # il marche vers... le rocher
        mx, walk, mood = lerp(MX0, 742, ease((t - 92.6) / 2.4)), t * 0.7, "smile"
    elif t < 95.5:
        g = (t - 95.0) / 0.5
        mx, hop, mood = lerp(742, 715, g), 24 * math.sin(math.pi * g), "oops"
    elif t < 97.0:
        mx, mood = 715, "dizzy"
    elif t < 99.0:
        mx, walk, mood = lerp(715, MX0, ease((t - 97.0) / 2.0)), t * 0.7, "sad"
    elif t < 102.4:
        mood = "sad"
    elif t < 113.0:
        mood = "happy"
        if 102.4 < t < 104.0:
            hop = bounce(t, 7, 10)
        lean = 8 * math.sin(t * 3) if 104 < t < 108 else 0       # il écoute la clochette
    elif t < WALK0:
        mood = "happy"
    elif t < WALK1:
        mx, mood, walk = walk1(t, MX0), "happy", t * 0.7
    elif t < IN1:
        mx, mood, walk = walk2(t, -260, 590), "happy", t * 0.7
    elif t < 128.4:
        mx, mood = 590, "happy"
    elif t < 131.2:                                        # jusqu'à sa porte
        mx, mood, walk = lerp(590, HOUSEX, ease((t - 128.4) / 2.8)), "happy", t * 0.7
    else:
        mx, mood = HOUSEX, "happy"
        hop = bounce(t, 6, 16) if t < 134.0 or t > 138.8 else 0
    return mx, gy, mood, hop, lean, walk


def flutter_pos(t, ntop):
    """Position de Flutter (ou None), vitesse des ailes."""
    hover = (320 + 40 * math.sin(t * 1.2), 310 + 15 * math.sin(t * 2.6))
    high = (640 + 60 * math.sin(t * 0.9), 150 + 10 * math.sin(t * 2.2))
    sp = 14
    if t < 20.4:
        return None, sp
    if t < 23.8:
        g = ease((t - 20.4) / 3.4)
        p = (lerp(-60, hover[0], g), lerp(240, hover[1], g) + 30 * math.sin(g * 7))
    elif t < 68.4:
        p = hover
    elif t < 71.4:
        g = ease((t - 68.4) / 3.0)
        p = (lerp(hover[0], high[0], g), lerp(hover[1], high[1], g))
    elif t < 75.6:
        p = high
    elif t < 78.8:                                         # dans le noir, elle descend en zigzag
        g = ease((t - 75.6) / 3.2)
        nz = (ntop[0], ntop[1] + 76)
        p = (lerp(high[0], nz[0], g) + 50 * math.sin(g * 9) * (1 - g), lerp(high[1], nz[1], g))
    elif t < 82.6:                                         # posée sur le nez de Nuno
        p = (ntop[0], ntop[1] + 76)
        sp = 4
    elif t < 84.6:
        g = ease((t - 82.6) / 2.0)
        p = (lerp(ntop[0], hover[0], g), lerp(ntop[1] + 76, hover[1], g) - 60 * math.sin(math.pi * g))
    elif t < 111.0:
        p = hover
    elif t < 112.4:
        g = ease((t - 111.0) / 1.4)
        p = (lerp(hover[0], 960, g), lerp(hover[1], 220, g))
    elif t < WALK0:
        p = (960 + 20 * math.sin(t * 2), 220 + 10 * math.sin(t * 3))
    elif t < WALK1:
        g = (t - WALK0) / (WALK1 - WALK0)
        p = (lerp(960, 1400, g), 220 + 10 * math.sin(t * 3))
    elif t < IN1:
        p = (walk2(t, -60, 940), 250 + 20 * math.sin(t * 3))
    elif t < 134.0:
        p = (940 + 30 * math.sin(t * 1.4), 300 + 12 * math.sin(t * 2.6))
    else:                                                  # danse en huit avec les lucioles
        a = (t - 134.0) * 1.3
        g = ease((t - 134.0) / 1.5)
        p = (lerp(940, 640 + 260 * math.sin(a), g), lerp(300, 280 + 60 * math.sin(2 * a), g))
    return p, sp


ECHO_AT = (1000, 330)


def scene(t, with_sun=True):
    second = t >= SWITCH
    img = (BACK2 if second else BACK).copy()
    d = ImageDraw.Draw(img)
    twinkles(d, t)
    moon(d, t)
    for base, y, k, sp in [(300, 190, 0.8, 9), (850, 250, 0.7, 12)]:
        cloud(d, (base + t * sp) % 1580 - 150, y, k)
    bc = big_cloud_x(t)
    if bc is not None:
        cloud(d, bc, MOONY + 20, 1.6, (105, 110, 160))
    if 141.0 <= t:
        shooting_star(d, t, 141.4)

    # ---------------- Lulu
    lx, lgy, lmood, llift, lwalk = lulu_state(t)
    ltop = lamb(d, lx, lgy - (bounce(t, 9, 5) if lwalk else 0), t, lmood, talking("lulu", t), False, llift,
                lwalk, 0.0)

    # ---------------- Nuno
    nx, ngy, nmood, nlean, nrun, nbush, nleaves, nring = nuno_state(t)
    ntop = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if nbush:
        bush(d, front=True)
    if 56.8 <= t < 58.2:
        leaf_burst(d, BUX, GY - 60, (t - 56.8) / 1.4, 14, 1)
    if 67.2 <= t < 68.6:
        leaf_burst(d, ntop[0], ntop[1] + 30, (t - 67.2) / 1.4, 10, 2)
    if nleaves:
        leaf_hat(d, ntop[0] + 2, ntop[1] + 38)
    if nring:
        ring_notes(d, ntop[0], ntop[1] + 140, t)
    if 18.6 <= t < 21.0:
        dizzy_stars(d, ntop[0], ntop[1] + 10, t)
    if 58.0 <= t < 59.0:
        dizzy_stars(d, ntop[0], ntop[1] + 10, t)

    # ---------------- Mo
    ms = mo_state(t)
    mtop = None
    if ms:
        mx, mgy, mmood, mhop, mlean, mwalk = ms
        mtop = mole(d, mx, mgy - (bounce(t, 8, 4) if mwalk else 0), t, mmood, talking("mo", t), mhop, mlean, mwalk)
        if 95.4 <= t < 97.0:
            dizzy_stars(d, mtop[0], mtop[1] + 20, t)

    # ---------------- Flutter
    fp, fsp = flutter_pos(t, ntop)
    ftop = None
    if fp:
        ftop = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True, talking("flutter", t), fsp)

    # ---------------- effets
    if 110.0 < t < 111.6:                                  # la bonne idée de Lulu
        splash_stars(d, ltop[0], ltop[1] - 10, (t - 110.0) / 1.6, 8, 30)
    if 131.4 < t < 133.0:
        splash_stars(d, HOUSEX, GY - 200, (t - 131.4) / 1.6, 10, 60)
    if t >= 134.0:
        fireflies(d, t, 134.0)
    if t > 139.0:
        confetti(d, t, 139.0, 30)

    # nuit noire quand le nuage cache la lune, fondu au noir entre les deux décors
    dk = darkness(t)
    if dk > 0.01:
        img = Image.blend(img, Image.new("RGB", img.size, (8, 10, 35)), dk)
    fd = 1 - abs(t - SWITCH) / 0.7
    if fd > 0:
        img = Image.blend(img, Image.new("RGB", img.size, (5, 5, 20)), clamp01(fd))

    ANCHORS["nuno"] = ntop
    ANCHORS["lulu"] = ltop
    ANCHORS["echo"] = ECHO_AT
    if mtop:
        ANCHORS["mo"] = mtop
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
