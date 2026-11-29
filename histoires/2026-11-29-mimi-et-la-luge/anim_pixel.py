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



# ---------------------------------------------------------------- monde : la colline enneigée de Sunny Meadow (premier matin de neige)
HX0, HX1, TOPY = 780, 1100, 440            # la colline : pied, sommet, hauteur du plateau
LX0, NX0, MX0 = 150, 360, 740              # places de départ de Lulu, Nuno et Mimi
SLED0, PILEX = 630, 480                    # la luge rouge au pied de la colline, le tas de neige
SN1, SN2, SN3 = (214, 228, 246), (224, 236, 250), (234, 242, 252)
SNOW = (250, 252, 255)


def hy(x):
    """Hauteur du sol (pieds) à l'abscisse x."""
    return GY - (GY - TOPY) * clamp01((x - HX0) / (HX1 - HX0))


def snowy_pine(d, x, y, h, col=(50, 115, 90)):
    d.rectangle([P(x - 6), P(y - 14), P(x + 6), P(y)], fill=(110, 80, 55))
    for k in range(3):
        w = (0.6 - k * 0.13) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (80, 150, 115), k * 0.25))
        d.polygon([(P(x - w * 0.22), P(y0 - h * 0.25)), (P(x + w * 0.22), P(y0 - h * 0.25)),
                   (P(x), P(y0 - h * 0.45))], fill=SNOW)
        ell(d, x, y0 - 2, w * 0.45, 6, SNOW)


def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    top, bot = (140, 180, 225), (225, 232, 245)            # ciel d'hiver
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))
    # montagnes violettes couvertes de neige
    for row, (col, base) in enumerate([((165, 155, 205), 560), ((190, 175, 215), 575)]):
        peaks = [(80, 300), (390, 275), (720, 310), (1010, 265), (1260, 320)] if row == 0 else \
                [(230, 390), (560, 380), (870, 395), (1150, 385)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            k = 0.42
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=(250, 250, 255))
            for j in range(-2, 3):
                circ(d, px + j * wv * k * 0.4, py + (base - py) * k, wv * k * 0.22, (250, 250, 255))
    # collines enneigées au loin
    for cx, cy, rx, ry, c in [(170, 600, 330, 95, (225, 233, 248)), (640, 615, 360, 70, (215, 226, 244)),
                              (1120, 610, 330, 85, (222, 231, 247))]:
        ell(d, cx, cy, rx, ry, c)
    for x, hh in [(40, 120), (330, 140), (395, 110), (880, 130), (950, 105)]:
        snowy_pine(d, x, 600, hh)
    # la grange rouge de Lulu, au loin, avec de la neige sur le toit
    bx, by = 600, 598
    d.rectangle([P(bx - 60), P(by - 70), P(bx + 60), P(by)], fill=(200, 70, 60))
    d.polygon([(P(bx - 72), P(by - 66)), (P(bx + 72), P(by - 66)), (P(bx), P(by - 118))], fill=(160, 55, 50))
    d.polygon([(P(bx - 76), P(by - 62)), (P(bx), P(by - 124)), (P(bx + 76), P(by - 62)), (P(bx + 60), P(by - 58)),
               (P(bx), P(by - 106)), (P(bx - 60), P(by - 58))], fill=SNOW)
    d.rectangle([P(bx - 20), P(by - 44), P(bx + 20), P(by)], fill=(250, 240, 220))
    d.line([P(bx - 20), P(by - 44), P(bx + 20), P(by)], fill=(200, 70, 60), width=P(4))
    d.line([P(bx + 20), P(by - 44), P(bx - 20), P(by)], fill=(200, 70, 60), width=P(4))
    d.rectangle([P(bx - 14), P(by - 98), P(bx + 14), P(by - 76)], fill=(255, 225, 120))
    # sol enneigé
    d.rectangle([0, P(590), int(W * S), int(H * S)], fill=SN1)
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)], fill=lerpc(SN2, SN3, i / 3))
    rng = random.Random(5)
    for _ in range(40):                                      # petites bosses et traces
        x, y = rng.uniform(0, 1280), rng.uniform(605, 716)
        ell(d, x, y, rng.uniform(8, 18), 4, (205, 220, 242))
        ell(d, x, y - 2, rng.uniform(6, 14), 3, SNOW)
    # la grande colline enneigée
    pts = [(HX0 - 70, 720), (HX0 - 70, GY + 14), (HX0 - 30, GY + 4), (HX0, GY)]
    pts += [(HX1, TOPY), (HX1 + 30, TOPY - 6), (1280, TOPY - 6), (1280, 720)]
    d.polygon([(P(a), P(b)) for a, b in pts], fill=(236, 243, 253))
    d.line([P(HX0 - 70), P(GY + 14), P(HX0 - 30), P(GY + 4), P(HX0), P(GY), P(HX1), P(TOPY),
            P(HX1 + 30), P(TOPY - 6), P(1280), P(TOPY - 6)], fill=SNOW, width=P(10))
    for i in range(7):                                       # ombres bleues sur la pente
        u = (i + 0.5) / 7
        x = lerp(HX0 + 40, 1240, u)
        y = max(hy(x), TOPY) + 60 + (i % 3) * 50
        ell(d, x, y, 50, 9, (210, 224, 245))
    for x, hh in [(1150, 120), (1235, 150)]:                 # sapins sur le sommet
        snowy_pine(d, x, TOPY - 2, hh)
    return img


BACK = make_back()


def winter_sun(d, t, cy):
    cx = 130
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 70 * math.cos(a)), P(cy + 70 * math.sin(a)),
                P(cx + 95 * math.cos(a)), P(cy + 95 * math.sin(a))], fill=(255, 205, 60), width=P(8))
    circ(d, cx, cy, 58, (255, 215, 70))
    circ(d, cx, cy, 50, (255, 228, 100))
    circ(d, cx - 17, cy - 8, 5, (90, 60, 40))
    circ(d, cx + 17, cy - 8, 5, (90, 60, 40))
    d.arc([P(cx - 18), P(cy - 2), P(cx + 18), P(cy + 22)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 30, cy + 10, 7, (255, 170, 120))
    circ(d, cx + 30, cy + 10, 7, (255, 170, 120))


def grey_cloud(d, x, y, k, col):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def snowfall(d, t, n=45):
    for i in range(n):
        r = random.Random(i * 17 + 3)
        per = r.uniform(8, 13)
        u = ((t + r.uniform(0, per)) % per) / per
        x = r.uniform(0, 1280) + 30 * math.sin(t * 0.9 + i)
        y = -20 + u * 760
        circ(d, x, y, r.uniform(3, 6), SNOW)


def snow_burst(d, cx, cy, g, n=16, seed=1, spread=1.0):
    if not (0 <= g <= 1):
        return
    for i in range(n):
        r = random.Random(i + seed * 100)
        a = r.uniform(math.pi * 1.05, math.pi * 1.95)
        sp = r.uniform(120, 300) * spread
        x = cx + sp * g * math.cos(a)
        y = cy + sp * g * math.sin(a) + 280 * g * g
        circ(d, x, y, r.uniform(6, 12) * (1 - 0.5 * g), SNOW if i % 3 else (215, 230, 250))


def snow_hat(d, x, y):
    OL = (150, 180, 225)
    ell(d, x, y + 4, 35, 17, OL)
    circ(d, x - 12, y - 8, 13, OL)
    circ(d, x + 8, y - 11, 15, OL)
    ell(d, x, y + 2, 32, 14, SNOW)
    circ(d, x - 12, y - 8, 10, SNOW)
    circ(d, x + 8, y - 11, 12, SNOW)


def pile(d, front=False):
    """Le tas de neige moelleux."""
    if not front:
        ell(d, PILEX, GY - 6, 100, 48, (210, 225, 245))
        ell(d, PILEX, GY - 12, 94, 42, SNOW)
        ell(d, PILEX - 30, GY - 34, 30, 14, (255, 255, 255))
    else:
        ell(d, PILEX, GY + 20, 104, 44, (210, 225, 245))
        ell(d, PILEX, GY + 14, 98, 38, SNOW)
        for dx in (-60, -20, 20, 60):
            circ(d, PILEX + dx, GY - 14 + abs(dx) * 0.2, 22, SNOW)


def sled(d, cx, L=70, jig=0.0):
    """La luge rouge (avant à droite). Renvoie une fonction : hauteur du siège à l'abscisse x."""
    cx += jig
    xa, xb = cx - L, cx + L
    ya, yb = hy(xa) - 6, hy(xb) - 6
    d.line([P(xa), P(ya), P(xb), P(yb)], fill=(240, 190, 40), width=P(7))
    d.arc([P(xb - 14), P(yb - 30), P(xb + 14), P(yb + 2)], 270, 90, fill=(240, 190, 40), width=P(7))
    for u in (0.2, 0.8):
        x, y = lerp(xa, xb, u), lerp(ya, yb, u)
        d.line([P(x), P(y), P(x), P(y - 14)], fill=(200, 150, 30), width=P(5))
    d.polygon([(P(xa - 4), P(ya - 14)), (P(xb + 2), P(yb - 14)), (P(xb + 2), P(yb - 30)), (P(xa - 4), P(ya - 30))],
              fill=(215, 50, 55))
    d.line([P(xa - 4), P(ya - 28), P(xb + 2), P(yb - 28)], fill=(245, 95, 90), width=P(4))

    def seat(x):
        return lerp(ya, yb, clamp01((x - xa) / (xb - xa))) - 26
    return seat, (xb + 4, yb - 22)


def rope(d, a, b, sag=12):
    pts = []
    for i in range(9):
        u = i / 8
        pts += [P(lerp(a[0], b[0], u)), P(lerp(a[1], b[1], u) + sag * math.sin(math.pi * u))]
    d.line(pts, fill=(150, 100, 60), width=P(4))


def confetti(d, t, t0, n=46):
    cols = [(255, 120, 170), (255, 200, 60), (120, 200, 255), (170, 130, 240), (120, 220, 150), SNOW]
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


# ---------------------------------------------------------------- l'invitée : Mimi la petite lapine
BF, BFD, BCR = (210, 160, 110), (180, 130, 90), (250, 234, 210)
SCARF, SCARFD = (90, 200, 170), (60, 160, 140)


def bunny(d, x, gy, t, mood="smile", talk=0.0, hop=0.0, lean=0.0, k=1.15, sit=False):
    """Mimi la petite lapine caramel, écharpe vert menthe. Renvoie le haut de la tête."""
    gy = gy - hop

    def X(v):
        return x + v * k

    def Y(v):
        return gy + v * k

    if not sit:
        for sx in (-1, 1):
            ell(d, X(sx * 18), Y(-6), 16 * k, 8 * k, BFD)
    else:
        for sx in (-1, 1):
            ell(d, X(sx * 30), Y(-8), 15 * k, 8 * k, BFD)
    ell(d, x, Y(-40), 36 * k, 34 * k, BF)
    ell(d, x, Y(-34), 22 * k, 24 * k, BCR)
    circ(d, X(36), Y(-30), 9 * k, (255, 255, 255))             # petite queue
    for sx in (-1, 1):
        circ(d, X(sx * 30), Y(-46), 8 * k, BFD)              # pattes
    hx, hy0 = X(lean), Y(-96)
    droop = 10 if mood == "sad" else 0
    for sx in (-1, 1):                                       # longues oreilles
        ex = hx + sx * (15 + droop * 0.8) * k
        ey = hy0 - (52 - droop) * k
        ell(d, ex, ey, 10 * k, 30 * k, BF)
        ell(d, ex, ey + 2 * k, 5 * k, 22 * k, (255, 180, 190))
    circ(d, hx, hy0, 34 * k, BF)
    ell(d, hx, hy0 + 12 * k, 22 * k, 16 * k, BCR)
    eyes(d, hx, hy0 - 4 * k, 13 * k, 6 * k, mood, t, 2.1)
    ell(d, hx, hy0 + 6 * k, 5 * k, 4 * k, (240, 120, 140))     # petit nez rose
    mouth(d, hx, hy0 + 15 * k, mood, talk, 6 * k)
    circ(d, hx - 22 * k, hy0 + 8 * k, 5 * k, (255, 160, 170))
    circ(d, hx + 22 * k, hy0 + 8 * k, 5 * k, (255, 160, 170))
    # écharpe vert menthe
    ell(d, x + lean * 0.3 * k, Y(-66), 30 * k, 9 * k, SCARF)
    d.polygon([(P(X(8)), P(Y(-66))), (P(X(22)), P(Y(-66))), (P(X(26)), P(Y(-36))), (P(X(12)), P(Y(-36)))],
              fill=SCARF)
    for j in range(3):
        d.line([P(X(-24 + j * 16)), P(Y(-71)), P(X(-24 + j * 16)), P(Y(-61))], fill=SCARFD, width=P(3))
    return hx, hy0 - 84 * k


def nose_of(mtop, k=1.15):
    return mtop[0], mtop[1] + 90 * k


# ---------------------------------------------------------------- frame
def seg(t, a, b):
    return a <= t < b


def stepg(g):
    """Progression « pas à pas » 0..1 (8 pas)."""
    g = clamp01(g)
    n = 8
    return (g * n - math.sin(2 * math.pi * g * n) / (2 * math.pi)) / n


RIDE0, RIDE1 = 127.4, 133.4


def ride_x(t):
    g = clamp01((t - RIDE0) / (RIDE1 - RIDE0))
    return lerp(1100, 560, g * g * (3 - 2 * g) * 0.6 + g * 0.4)


def climb_g(t):
    return stepg((t - 112.0) / 9.0)


def sled_state(t):
    """x du centre, demi-longueur, tremblement."""
    if t < 26.0:
        return None
    if t < 31.0:
        return mimi_x(t) - 115, 70, 0.0
    if t < 88.0:
        jig = 3 * math.sin(t * 30) if 67.8 <= t < 74.4 else 0.0
        return SLED0, 70, jig
    if t < 91.4:
        return lerp(SLED0, 850, ease((t - 88.0) / 3.4)), 70, 0.0
    if t < 92.2:
        return 850 - 10 * (t - 91.4) / 0.8, 70, 2 * math.sin(t * 40)
    if t < 93.4:
        return lerp(840, SLED0, ease((t - 92.2) / 1.2)), 70, 0.0
    if t < 112.0:
        return SLED0, 70, 0.0
    if t < 121.0:
        return lerp(SLED0, 1080, climb_g(t)), 70, 0.0
    if t < 126.0:
        return 1080, 70, 0.0
    if t < RIDE0:
        u = ease((t - 126.0) / 1.4)
        return lerp(1080, 1100, u), lerp(70, 150, u), 0.0
    if t < RIDE1:
        return ride_x(t), 150, 0.0
    return 620, 70, 0.0


def mimi_x(t):
    return lerp(-90, MX0, ease((t - 26.0) / 5.0))


def nuno_state(t):
    """nx, gy, mood, lean, run, dans le tas, chapeau de neige"""
    nx, gy, mood, lean, run, inpile, hat = NX0, GY, "smile", 0.0, 0.0, False, False
    if t < 9.4:
        mood = "happy"
        if 0.6 < t < 4.0:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.2)) * 40       # boing dans la neige
        elif t > 4.0:
            gy -= bounce(t, 3, 6)
    elif t < 15.4:
        mood = "smile"
    elif t < 17.6:
        mood, hat = ("oops" if t < 15.8 else "happy"), True
    elif t < 18.6:
        mood = "closed"
        nx += 7 * math.sin(t * 45)
    elif t < 26.0:
        mood = "happy"
    elif t < 39.6:
        mood = "smile"
    elif t < 46.2:
        mood = "sad"
    elif t < 48.8:
        mood = "happy"
        gy -= bounce(t, 7, 12)
    elif t < 52.4:                                         # il fonce vers la colline
        g = (t - 48.8) / 3.6
        nx, mood, run = lerp(NX0, 1000, ease(g)), "happy", t
        gy = hy(nx)
    elif t < 53.2:                                         # ça glisse !
        nx = 1000 - 12 * (t - 52.4) / 0.8
        mood, run, gy = "strain", t * 2.5, hy(nx)
    elif t < 55.0:                                         # il redescend en glissant
        g = (t - 53.2) / 1.8
        nx = lerp(988, PILEX, g ** 1.3)
        gy, mood, lean = hy(nx), "oops", 14 * math.sin(t * 9)
    elif t < 57.5:                                         # plouf dans le tas de neige
        nx, gy, inpile = PILEX, GY + 70, True
        mood = "oops" if t < 55.8 else "dizzy" if t < 56.6 else "happy"
        hat = t > 55.6
    elif t < 58.3:
        g = (t - 57.5) / 0.8
        nx = lerp(PILEX, 420, g)
        gy = lerp(GY + 70, GY, g) - 90 * math.sin(math.pi * g)
        mood, hat = "happy", True
    elif t < 60.4:
        nx, mood, run, hat = lerp(420, NX0, ease((t - 58.3) / 2.1)), "happy", t, True
    elif t < 63.4:
        mood, hat = "happy", True
    elif t < 64.4:
        mood = "closed"
        nx += 7 * math.sin(t * 45)
    elif t < 74.4:
        mood = "smile"
    elif t < 79.4:
        mood = "oops" if t < 76.4 else "smile"
    elif t < 82.0:
        mood = "happy"
    elif t < 92.2:
        mood = "smile"
    elif t < 96.2:
        mood = "oops"
    elif t < 97.6:
        mood = "smile"
    elif t < 99.2:
        mood = "happy"
    elif t < 104.2:
        mood = "sad"
    elif t < 106.2:
        mood = "happy"
        gy -= bounce(t, 7, 14)
    elif t < 109.6:                                        # devant la luge, la corde dans la bouche
        nx, mood, run = lerp(NX0, 800, ease((t - 106.2) / 3.4)), "happy", t
        gy = hy(nx)
    elif t < 112.0:
        nx, mood = 800, "smile"
        gy = hy(nx)
    elif t < 121.0:
        nx = lerp(800, 1210, climb_g(t))
        mood, run = ("strain" if (t * 1.0) % 2 < 1 else "smile"), t * 0.6
        gy = hy(nx)
    elif t < 126.0:
        nx, mood = 1210, "happy"
        gy = TOPY - 6 - bounce(t, 6, 14)
    elif t < RIDE1:
        sx = sled_state(t)[0]
        x1 = sx + (110 if t >= RIDE0 else lerp(130, 110, ease((t - 126.0) / 1.4)))
        if t < RIDE0:
            x1 = lerp(1210, sx + 110, ease((t - 126.0) / 1.4))
        nx, mood = x1, "happy"
        gg = clamp01((t - 126.0) / 1.4)
        gy = hy(nx) - 30 * gg - (50 * math.sin(math.pi * gg) if t < RIDE0 else 0)
        lean = 0 if t < RIDE0 else -12
    elif t < 134.8:                                        # culbute dans la neige
        g = (t - RIDE1) / 1.4
        nx = lerp(670, 800, ease(g))
        gy = lerp(hy(670) - 30, hy(800), g) - 120 * math.sin(math.pi * g)
        mood = "dizzy" if g < 0.6 else "happy"
    else:
        nx, mood = 800, "happy"
        gy = hy(800) - bounce(t, 6, 18)
        lean = 14 * math.sin(t * 4)
    return nx, gy, mood, lean, run, inpile, hat


def lulu_state(t):
    """lx, gy, mood, lift, walk, dans le tas, chapeau de neige"""
    lx, gy, mood, lift, walk, inpile, hat = LX0, GY, "smile", 0.0, 0.0, False, False
    if t < 13.8:
        mood = "happy"
        if t < 9.4:
            lift = bounce(t + 0.5, 3, 8)
    elif t < 14.6:
        mood = "strain" if t > 14.2 else "happy"
    elif t < 18.0:
        mood = "happy"
    elif t < 18.7:
        mood, hat = "oops", True
    elif t < 26.0:
        mood, hat = "happy", t < 22
    elif t < 39.6:
        mood = "smile"
    elif t < 46.2:
        mood = "sad"
    elif t < 55.0:
        mood = "smile"
    elif t < 57.5:
        mood = "oops"
    elif t < 64.4:
        mood = "happy"
    elif t < 74.4:
        mood = "smile"
    elif t < 79.4:
        mood = "oops" if t < 76.4 else "smile"
    elif t < 85.6:
        mood = "happy"
    elif t < 88.0:
        lx, mood, walk = lerp(LX0, 480, ease((t - 85.6) / 2.4)), "happy", t
    elif t < 92.2:                                         # elle pousse la luge
        lx = sled_state(t)[0] - 150
        mood = "strain"
        gy = hy(lx + 30)
    elif t < 93.4:                                         # ... et tout redescend
        g = (t - 92.2) / 1.2
        lx, mood = lerp(690, PILEX, ease(g)), "oops"
        gy = hy(lx + 30) - 40 * math.sin(math.pi * g)
    elif t < 97.6:                                         # plouf dans le tas
        lx, gy, inpile, mood = PILEX, GY + 80, True, "oops" if t < 95 else "smile"
    elif t < 98.4:
        g = (t - 97.6) / 0.8
        lx = lerp(PILEX, 480, g)
        gy = lerp(GY + 80, GY, g) - 80 * math.sin(math.pi * g)
        mood, hat = "happy", True
    elif t < 99.2:
        lx, mood, hat = 480, "happy", True
    elif t < 104.2:
        lx, mood, hat = 480, "sad", t < 101
    elif t < 112.0:
        lx, mood = 480, "happy"
        if t < 107.4:
            lift = bounce(t, 7, 10)
    elif t < 121.0:
        lx = lerp(480, 930, climb_g(t))
        mood, walk = ("strain" if (t + 0.5) % 2 < 1 else "smile"), t * 0.6
        gy = hy(lx + 30)
    elif t < 126.0:
        lx, mood = 930, "happy"
        gy = hy(lx + 30)
        lift = bounce(t + 0.3, 6, 12)
    elif t < RIDE1:
        sx = sled_state(t)[0]
        if t < RIDE0:
            g = ease((t - 126.0) / 1.4)
            lx = lerp(930, sx - 20, g)
            gy = lerp(hy(960), hy(lx + 30) - 30, g) - 60 * math.sin(math.pi * g)
        else:
            lx = sx - 20
            gy = hy(lx + 30) - 30
        mood = "happy"
    elif t < 134.8:
        g = (t - RIDE1) / 1.4
        lx = lerp(540, 180, ease(g))
        gy = GY - 150 * math.sin(math.pi * g)
        mood = "dizzy" if g < 0.6 else "happy"
    else:
        lx, mood = 180, "happy"
        lift = bounce(t + 0.2, 6, 16)
    return lx, gy, mood, lift, walk, inpile, hat


def mimi_state(t):
    """x, gy, mood, hop, lean, assise sur la luge"""
    if t < 26.0:
        return None
    mx, gy, mood, hop, lean, sit = MX0, GY, "smile", 0.0, 0.0, False
    if t < 31.0:
        mx, mood = mimi_x(t), "smile"
        hop = bounce(t, 8, 10)
    elif t < 36.4:
        mood = "smile"
    elif t < 39.6:
        mood = "sad" if t > 38 else "smile"
    elif t < 42.4:                                         # elle essaie de monter
        mx = lerp(MX0, 880, ease((t - 39.6) / 2.8))
        mood, hop = "strain", bounce(t, 8, 6)
        gy = hy(mx)
    elif t < 43.0:
        mx, mood = 880 - 8 * (t - 42.4) / 0.6, "oops"
        gy = hy(mx)
    elif t < 44.2:
        mx = lerp(872, MX0, ease((t - 43.0) / 1.2))
        mood, gy = "oops", hy(mx)
    elif t < 47.0:
        mood = "sad"
    elif t < 55.0:
        mood = "smile"
    elif t < 57.5:
        mood = "oops"
    elif t < 64.4:
        mood = "happy"
    elif t < 74.4:
        mood = "smile"
    elif t < 76.4:
        mood = "oops"
    elif t < 79.4:                                         # ah... ah...
        mood = "oops" if t < 78.6 else "closed"
        lean = -10 * ease((t - 76.4) / 2.6)
        hop = 4 * ease((t - 76.4) / 2.6)
    elif t < 80.0:                                         # atchoum !
        mood, lean, hop = "closed", 14, 0
    elif t < 84.6:
        mood = "happy"
    elif t < 85.6:                                         # elle s'assoit sur la luge
        g = (t - 84.6) / 1.0
        mx, sit = lerp(MX0, SLED0, ease(g)), g > 0.5
        hop = 70 * math.sin(math.pi * g)
        mood = "happy"
    elif t < RIDE1:
        sit = True
        sx = sled_state(t)[0]
        mx = sx
        if 126.0 <= t < RIDE0:
            mx = lerp(1080, sx - 110, ease((t - 126.0) / 1.4))
        elif t >= RIDE0:
            mx = sx - 110
        if t < 92.2:
            mood = "happy"
        elif t < 96.2:
            mood = "oops"
        elif t < 99.2:
            mood = "smile"
        elif t < 104.2:
            mood = "sad"
        else:
            mood = "happy"
    elif t < 134.8:
        g = (t - RIDE1) / 1.4
        mx = lerp(450, 470, g)
        hop = 140 * math.sin(math.pi * g)
        mood = "dizzy" if g < 0.6 else "happy"
    else:
        mx, mood = 470, "happy"
        hop = bounce(t + 0.4, 6, 20)
    return mx, gy, mood, hop, lean, sit


def flutter_pos(t, mtop):
    """Position de Flutter (ou None), vitesse des ailes, dizzy."""
    hover = (270 + 40 * math.sin(t * 1.2), 330 + 15 * math.sin(t * 2.6))
    sp, dizzy = 14, False
    if t < 19.6:
        return None, sp, dizzy
    if t < 23.0:
        g = ease((t - 19.6) / 3.4)
        p = (lerp(-60, hover[0], g), lerp(260, hover[1], g) + 30 * math.sin(g * 7))
    elif t < 64.6:
        p = hover
    elif t < 67.8:                                         # vers la corde
        g = ease((t - 64.6) / 3.2)
        p = (lerp(hover[0], 800, g), lerp(hover[1], 560, g) - 60 * math.sin(math.pi * g))
    elif t < 74.4:                                         # elle tire, elle tire
        p = (800 + 4 * math.sin(t * 20), 545 + 4 * math.sin(t * 13))
        sp = 24
    elif t < 76.4:                                         # elle lâche et fait des culbutes
        g = (t - 74.4) / 2.0
        a = g * 4 * math.pi
        nz = nose_of(mtop) if mtop else (740, 549)
        bx, by = lerp(800, nz[0], ease(g)), lerp(500, nz[1] - 50, ease(g))
        p = (bx + 40 * math.sin(a), by - 40 * math.cos(a) + 40)
    elif t < 79.4:                                         # posée sur le nez de Mimi
        nz = nose_of(mtop) if mtop else (740, 549)
        p = (nz[0], nz[1] - 8)
        sp, dizzy = 4, t < 77.6
    elif t < 81.4:                                         # atchoum : elle s'envole
        g = (t - 79.4) / 2.0
        a = g * 5 * math.pi
        p = (lerp(740, 560, g) + 40 * math.sin(a), lerp(540, 230, ease(g)) + 40 * math.cos(a))
        sp = 24
    elif t < 84.0:
        g = ease((t - 81.4) / 2.6)
        p = (lerp(560, hover[0], g), lerp(230, hover[1], g))
    elif t < 112.0:
        p = hover
    elif t < 121.0:
        g = climb_g(t)
        cx = lerp(820, 1080, g)
        p = (cx + 20 * math.sin(t * 1.5), 250 + 12 * math.sin(t * 2.6))
        if t < 113.4:
            u = ease((t - 112.0) / 1.4)
            p = (lerp(hover[0], p[0], u), lerp(hover[1], p[1], u))
    elif t < RIDE0:
        p = (1050 + 20 * math.sin(t * 1.5), 240 + 12 * math.sin(t * 2.6))
    elif t < RIDE1:
        sx = ride_x(t)
        p = (sx - 20, hy(sx) - 290 + 15 * math.sin(t * 4))
        sp = 22
    elif t < 135.0:
        g = ease((t - RIDE1) / 1.6)
        sx = ride_x(RIDE1)
        p = (lerp(sx - 20, 640, g), lerp(hy(sx) - 290, 300, g))
    else:                                                  # danse en huit
        a = (t - 135.0) * 1.5
        p = (640 + 220 * math.sin(a), 300 + 50 * math.sin(2 * a))
    return p, sp, dizzy


def arc(a, b, g, hgt):
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) - hgt * math.sin(math.pi * g)


def scene(t, with_sun=True):
    img = BACK.copy()
    d = ImageDraw.Draw(img)
    if with_sun and t > 134.0:
        winter_sun(d, t, lerp(-120, 115, ease((t - 134.0) / 3.0)))
    clear = ease((t - 134.0) / 3.0)
    for base, y, k, sp in [(300, 150, 0.9, 14), (900, 210, 0.8, 18), (1250, 110, 0.7, 11)]:
        grey_cloud(d, (base + t * sp) % 1580 - 150, y - 260 * clear, k, (236, 240, 248))

    # ---------------- tas de neige, luge, corde
    pile(d)
    ss = sled_state(t)
    seat = front = None
    if ss:
        seat, front = sled(d, ss[0], ss[1], ss[2])

    # ---------------- Mimi
    ms = mimi_state(t)
    mtop = None
    if ms:
        mx, mgy, mmood, mhop, mlean, msit = ms
        if msit and seat:
            mgy = seat(mx) + 6
        mtop = bunny(d, mx, mgy, t, mmood, talking("mimi", t), mhop, mlean, sit=msit)

    # ---------------- Nuno
    nx, ngy, nmood, nlean, nrun, npile, nhat = nuno_state(t)
    ntop = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if npile:
        pile(d, front=True)
    if 55.0 <= t < 56.4:
        snow_burst(d, PILEX, GY - 40, (t - 55.0) / 1.4, 22, 1)
    if nhat:
        snow_hat(d, ntop[0] + 2, ntop[1] + 34)
    if 17.6 <= t < 18.8:
        snow_burst(d, ntop[0], ntop[1] + 30, (t - 17.6) / 1.2, 14, 2, 0.7)
    if 63.4 <= t < 64.8:
        snow_burst(d, ntop[0], ntop[1] + 30, (t - 63.4) / 1.4, 14, 3, 0.7)

    # ---------------- Lulu
    lx, lgy, lmood, llift, lwalk, lpile, lhat = lulu_state(t)
    ltop = lamb(d, lx, lgy - (bounce(t, 9, 5) if lwalk else 0), t, lmood, talking("lulu", t), False, llift,
                lwalk, 0.0)
    if lpile:
        pile(d, front=True)
    if 93.4 <= t < 94.8:
        snow_burst(d, PILEX, GY - 40, (t - 93.4) / 1.4, 22, 4)
    if lhat:
        snow_hat(d, ltop[0], ltop[1] + 30)

    # ---------------- la corde
    if ss and front:
        if t < 31.0 and mtop:
            rope(d, front, (mtop[0] - 34, mgy - 52), 6)
        elif 67.8 <= t < 74.4:
            pass                                            # dessinée avec Flutter
        elif 106.2 <= t < 121.0:
            mo = (ntop[0], ntop[1] + 96)
            rope(d, front, mo, 4 if t > 109.6 else 18)
        elif t < RIDE0 - 1.4 or t >= RIDE1:
            rope(d, front, (front[0] + 70, hy(front[0] + 70) - 4), 3)

    # ---------------- la boule de neige du début
    if 14.6 <= t < 15.4:
        g = (t - 14.6) / 0.8
        x, y = arc((ltop[0] + 10, ltop[1] + 20), (ntop[0], ntop[1] + 30), g, 110)
        circ(d, x, y, 15, (210, 225, 245))
        circ(d, x - 2, y - 2, 13, SNOW)
    if 17.9 <= t < 18.7:                                   # un peu de neige retombe sur Lulu
        g = (t - 17.9) / 0.8
        for j in range(3):
            x, y = arc((ntop[0] - 20, ntop[1] + 30), (ltop[0] - 20 + j * 20, ltop[1] + 30), g, 90)
            circ(d, x, y, 9, SNOW)

    # ---------------- Flutter
    fp, fsp, fdizzy = flutter_pos(t, mtop)
    ftop = None
    if fp:
        if 67.8 <= t < 74.4 and front:
            rope(d, front, (fp[0], fp[1] + 24), 2)
        ftop = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True, talking("flutter", t), fsp)
        # sa petite écharpe bleue (accessoire d'hiver)
        ell(d, fp[0], fp[1] - 9, 9, 4, (70, 140, 230))
        d.line([P(fp[0] + 4), P(fp[1] - 8), P(fp[0] + 10), P(fp[1] + 6)], fill=(70, 140, 230), width=P(4))
        if fdizzy:
            for k in range(3):
                a = t * 5 + k * 2.1
                star(d, fp[0] + 34 * math.cos(a), fp[1] - 60 + 10 * math.sin(a), 8, a, (255, 220, 60))

    # ---------------- effets
    if t < 136.0:
        snowfall(d, t, 45)
    else:
        snowfall(d, t, 12)
    if 79.4 <= t < 80.6 and mtop:                          # atchoum !
        g = (t - 79.4) / 1.2
        nz = nose_of(mtop)
        for j in range(6):
            a = -math.pi / 2 + (j - 2.5) * 0.35
            circ(d, nz[0] + 160 * g * math.cos(a), nz[1] - 30 + 160 * g * math.sin(a), 6 * (1 - g) + 1, SNOW)
    if 104.4 < t < 106.0:                                  # l'idée de Nuno
        splash_stars(d, ntop[0], ntop[1] - 10, (t - 104.4) / 1.6, 8, 30)
    if 121.0 < t < 122.6:
        splash_stars(d, 1080, TOPY - 140, (t - 121.0) / 1.6, 10, 60)
    if RIDE0 < t < RIDE1:                                  # poudre de neige derrière la luge
        sx = ride_x(t)
        for j in range(8):
            u = ((t * 3 + j * 0.13) % 1)
            circ(d, sx + 160 + 60 * u, hy(sx + 160) - 10 - 30 * u + 6 * math.sin(j), 9 * (1 - u) + 2, SNOW)
    if RIDE1 <= t < RIDE1 + 1.6:
        snow_burst(d, 560, GY - 40, (t - RIDE1) / 1.6, 30, 5, 1.4)
    if t > 135.5:
        confetti(d, t, 135.5)

    ANCHORS["nuno"] = ntop
    ANCHORS["lulu"] = ltop
    if mtop:
        ANCHORS["mimi"] = mtop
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
