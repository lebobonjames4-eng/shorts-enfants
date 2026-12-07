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



# ---------------------------------------------------------------- monde : le terrier de Mabel, un après-midi d'hiver
SX = 330                                   # le bonhomme de neige
PINEX, PINEY = 900, 640                    # le grand sapin
DOORX, DOORY, DOORR = 1092, 598, 44        # la porte ronde de Mabel
WINX, WINY = 1206, 540                     # la petite fenêtre
SNOW, SNOWD, SNOWL = (244, 248, 255), (165, 186, 228), (255, 255, 255)
ROCK, ROCKD, ROCKL = (150, 140, 178), (122, 112, 152), (178, 170, 205)
MUFF, MUFFL = (170, 100, 225), (210, 160, 250)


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
            k = 0.4                                    # beaucoup de neige en hiver
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=(250, 250, 255))


def snowy_pine(d, x, y, h, col=(50, 120, 90), sway=0.0):
    d.rectangle([P(x - 7), P(y - 16), P(x + 7), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.6 - k * 0.13) * h
        y0 = y - 12 - k * h * 0.26
        dx = sway * (k + 1) / 3
        tip = (x + dx * 1.4, y0 - h * 0.42)
        d.polygon([(P(x - w / 2 + dx), P(y0)), (P(x + w / 2 + dx), P(y0)), (P(tip[0]), P(tip[1]))],
                  fill=lerpc(col, (80, 160, 110), k * 0.25))
        # neige sur chaque étage
        d.polygon([(P(x - w * 0.3 + dx), P(y0 - h * 0.17)), (P(x + w * 0.3 + dx), P(y0 - h * 0.17)),
                   (P(tip[0]), P(tip[1]))], fill=SNOW)
        for sx in (-1, 1):
            ell(d, x + dx + sx * w * 0.38, y0 - 3, w * 0.13, 5, SNOW)


def barn(d, x, y):
    d.rectangle([P(x - 45), P(y - 55), P(x + 45), P(y)], fill=(200, 70, 70))
    d.polygon([(P(x - 55), P(y - 52)), (P(x + 55), P(y - 52)), (P(x), P(y - 95))], fill=SNOW)
    d.rectangle([P(x - 14), P(y - 34), P(x + 14), P(y)], fill=(250, 240, 230))
    d.rectangle([P(x - 10), P(y - 30), P(x + 10), P(y)], fill=(160, 50, 55))
    circ(d, x, y - 68, 7, (255, 225, 120))


def make_back(top, bot, snowtint):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky_grad(d, top, bot)
    mountains(d)
    for cx, cy, rx, ry in [(560, 606, 380, 70), (60, 600, 250, 60)]:
        ell(d, cx, cy, rx, ry, lerpc((228, 236, 250), snowtint, 0.5))
    for x, hh in [(470, 110), (540, 140), (650, 120), (720, 100), (30, 120), (250, 100)]:
        snowy_pine(d, x, 600, hh)
    barn(d, 140, 596)
    d.rectangle([0, P(590), int(W * S), int(H * S)], fill=lerpc((232, 240, 252), snowtint, 0.5))
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)],
                    fill=lerpc(lerpc((236, 243, 255), (250, 252, 255), i / 3), snowtint, 0.35))
    rng = random.Random(9)
    for _ in range(40):                                # petites ombres bleues dans la neige
        x, y = rng.uniform(0, 1280), rng.uniform(640, 715)
        ell(d, x, y, rng.uniform(14, 30), 3, lerpc((210, 224, 246), snowtint, 0.3))
    for x, y, r in [(40, 648, 16), (600, 700, 12), (1240, 690, 14)]:  # cailloux
        circ(d, x, y, r, ROCKD)
        ell(d, x, y - r * 0.5, r, r * 0.45, SNOW)
    return img


BACK_DAY = make_back((120, 180, 240), (225, 236, 252), (235, 242, 255))
BACK_DUSK = make_back((120, 105, 200), (255, 185, 175), (255, 225, 230))
_BACKS = {}


def back_at(u):
    k = int(round(clamp01(u) * 6))
    if k not in _BACKS:
        _BACKS[k] = Image.blend(BACK_DAY, BACK_DUSK, k / 6)
    return _BACKS[k].copy()


def sun(d, t, u):
    cx, cy = 230, 120 + 110 * u
    c1 = lerpc((255, 215, 70), (255, 150, 80), u)
    c2 = lerpc((255, 228, 100), (255, 180, 110), u)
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


def mound(d, t, chunk_on):
    """La butte rocheuse enneigée où vit Mabel, avec sa porte et sa fenêtre."""
    ell(d, 1150, 660, 240, 178, ROCKD)
    ell(d, 1150, 662, 232, 170, ROCK)
    for cx, cy, rx, ry in [(980, 600, 40, 26), (1250, 610, 44, 30), (1160, 640, 50, 20)]:
        ell(d, cx, cy, rx, ry, ROCKD)
        ell(d, cx - rx * 0.2, cy - ry * 0.25, rx * 0.7, ry * 0.6, ROCKL)
    # chapeau de neige sur la butte
    d.chord([P(1150 - 232), P(662 - 170), P(1150 + 232), P(662 + 170)], 196, 344, fill=SNOW)
    for dx, r in [(-180, 22), (-120, 26), (-50, 24), (30, 26), (110, 24), (180, 22)]:
        circ(d, 1150 + dx, 662 - 170 * math.sqrt(max(0, 1 - (dx / 232) ** 2)) + 54, r, SNOW)
    if chunk_on:                                   # le gros paquet de neige tout en haut
        ell(d, 1100, 486, 60, 26, SNOWD)
        ell(d, 1100, 482, 56, 24, SNOW)
        ell(d, 1086, 474, 22, 8, SNOWL)


def door(d, t, open_):
    ell(d, DOORX, DOORY, DOORR + 9, DOORR + 9, (130, 90, 60))
    if open_:
        ell(d, DOORX, DOORY, DOORR, DOORR, (55, 40, 45))
        ell(d, DOORX, DOORY + 14, DOORR - 14, DOORR - 20, (255, 210, 120))   # la lumière dedans
        return
    ell(d, DOORX, DOORY, DOORR, DOORR, (80, 150, 215))
    for dx in (-22, 0, 22):
        d.line([P(DOORX + dx), P(DOORY - DOORR + 8), P(DOORX + dx), P(DOORY + DOORR - 6)], fill=(60, 125, 190),
               width=P(3))
    circ(d, DOORX + 26, DOORY + 6, 5, (255, 215, 70))
    d.rectangle([P(DOORX - 54), P(DOORY + 40), P(DOORX + 54), P(DOORY + 50)], fill=(130, 90, 60))


def window(d, t, lit):
    circ(d, WINX, WINY, 24, (130, 90, 60))
    circ(d, WINX, WINY, 18, (255, 215, 110) if lit else (70, 90, 140))
    d.line([P(WINX - 18), P(WINY), P(WINX + 18), P(WINY)], fill=(130, 90, 60), width=P(3))
    d.line([P(WINX), P(WINY - 18), P(WINX), P(WINY + 18)], fill=(130, 90, 60), width=P(3))
    ell(d, WINX, WINY - 26, 28, 8, SNOW)


def pile(d, amt, wob=0.0):
    """Le tas de neige devant la porte (amt = 0 : plus de neige)."""
    if amt <= 0.02:
        return
    for cx, cy, rx, ry in [(1092, 612, 104, 62), (1030, 632, 66, 34), (1156, 630, 66, 36),
                           (1080, 566, 62, 40), (1120, 582, 50, 34)]:
        x = 1092 + (cx - 1092) * (0.6 + 0.4 * amt) + wob
        y = 652 - (652 - cy) * amt
        ell(d, x, y + 4, rx * (0.4 + 0.6 * amt) + 3, ry * amt + 3, SNOWD)
    for cx, cy, rx, ry in [(1092, 612, 104, 62), (1030, 632, 66, 34), (1156, 630, 66, 36),
                           (1080, 566, 62, 40), (1120, 582, 50, 34)]:
        x = 1092 + (cx - 1092) * (0.6 + 0.4 * amt) + wob
        y = 652 - (652 - cy) * amt
        ell(d, x, y, rx * (0.4 + 0.6 * amt), ry * amt, SNOW)
    ell(d, 1070 + wob, 652 - 100 * amt, 26 * amt, 8 * amt, SNOWL)


def snowball(d, x, cy, r, rot=0.0):
    circ(d, x, cy, r + 3, SNOWD)
    circ(d, x, cy, r, SNOW)
    ell(d, x + r * 0.25, cy + r * 0.35, r * 0.7, r * 0.45, (214, 226, 248))
    circ(d, x - r * 0.35, cy - r * 0.4, r * 0.22, SNOWL)
    for k in range(3):                                  # petits points qui tournent : la boule roule
        a = rot + k * 2.1
        circ(d, x + r * 0.6 * math.cos(a), cy + r * 0.6 * math.sin(a), max(1.5, r * 0.07), (200, 214, 240))


def clump(d, x, y, r):
    circ(d, x, y, r + 1.5, SNOWD)
    circ(d, x, y, r, SNOW)


def earmuffs(d, x, y, k=1.0):
    """Les cache-oreilles violets, centrés sur une tête en (x, y)."""
    d.arc([P(x - 38 * k), P(y - 44 * k), P(x + 38 * k), P(y + 28 * k)], 200, 340, fill=MUFF, width=P(7 * k))
    for sx in (-1, 1):
        circ(d, x + sx * 34 * k, y - 10 * k, 13 * k, MUFF)
        circ(d, x + sx * 34 * k, y - 12 * k, 7 * k, MUFFL)


def plain_cloud(d, x, y, k):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, (250, 252, 255))
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)],
                        radius=P(16 * k), fill=(250, 252, 255))


def splash_stars_at(d, c, t, t0, dur=1.4, n=8, r=30):
    if c and t0 < t < t0 + dur:
        splash_stars(d, c[0], c[1] - 10, (t - t0) / dur, n, r)


def snowfall(d, t, t0, n=60):
    a = clamp01((t - t0) / 3)
    for i in range(int(n * a)):
        r = random.Random(i * 13 + 5)
        sp = r.uniform(40, 80)
        x = (r.uniform(0, 1300) + 30 * math.sin(t * 0.8 + i)) % 1300 - 10
        y = (r.uniform(0, 760) + t * sp) % 760 - 30
        circ(d, x, y, r.uniform(3, 5.5), (255, 255, 255))


def confetti_snow(d, t, t0, n=30):
    """Petites étoiles qui scintillent sur la neige."""
    for i in range(n):
        r = random.Random(i * 31 + 7)
        x, y = r.uniform(40, 1240), r.uniform(600, 715)
        ph = (t - t0) * 1.3 + r.uniform(0, 3)
        g = math.sin(ph * math.pi) if (ph % 2) < 1 else 0
        if g > 0.1:
            star(d, x, y, 7 * g, 0.3, (255, 255, 255))


# ---------------------------------------------------------------- l'invitée : Mabel la petite marmotte
MB, MBD, MC, MDK = (185, 135, 92), (150, 105, 70), (245, 222, 190), (105, 72, 52)


def marmot(d, x, fy, t, mood="smile", talk=0.0, walk=0.0, arms="down", lift=0.0, muffs=True):
    """Mabel la petite marmotte (de face). Renvoie (haut de tête, mains)."""
    fy = fy - lift
    sway = 5 * math.sin(t * 2.2)
    for k in range(5):                                   # petite queue touffue foncée
        u = k / 4
        cx = x + 38 + 16 * u + sway * u
        cy = fy - 22 - 42 * u
        r = 13 + 4 * math.sin(math.pi * u)
        circ(d, cx, cy, r + 2, (80, 55, 40))
        circ(d, cx, cy, r, MDK)
    by = fy - 56
    for sx in (-1, 1):
        lf = max(0, math.sin(walk * 13 + (0 if sx < 0 else math.pi))) * 7 if walk else 0
        d.rectangle([P(x + sx * 18 - 8), P(by + 14 - lf), P(x + sx * 18 + 8), P(fy - 8 - lf)], fill=MBD)
        ell(d, x + sx * 19, fy - 6 - lf, 15, 7, MDK)
    ell(d, x, by, 42, 44, MBD)
    ell(d, x, by - 1, 40, 42, MB)
    ell(d, x, by + 8, 25, 31, MC)
    hy = by - 62
    hx = x
    hands = []
    for sx in (-1, 1):
        sh = (x + sx * 30, by - 20)
        if arms == "cheer":
            hd = (x + sx * 48, by - 70 + 6 * math.sin(t * 8 + sx))
        elif arms == "wave" and sx > 0:
            hd = (x + 50, by - 64 + 10 * math.sin(t * 9))
        elif arms == "head":
            hd = (x + sx * 34, by - 80)
        elif arms == "left":                             # elle pousse une boule à sa gauche
            hd = (x - 46 + sx * 6, by + 6 + sx * 8)
        elif arms == "throw":
            hd = (x - 30 + sx * 14, by - 96)
        else:
            hd = (x + sx * 38, by + 14)
        d.line([P(sh[0]), P(sh[1]), P(hd[0]), P(hd[1])], fill=MBD, width=P(14))
        d.line([P(sh[0]), P(sh[1]), P(hd[0]), P(hd[1])], fill=MB, width=P(10))
        circ(d, hd[0], hd[1], 7, MDK)
        hands.append(hd)
    for sx in (-1, 1):                                   # petites oreilles rondes
        circ(d, hx + sx * 27, hy - 24, 11, MBD)
        circ(d, hx + sx * 27, hy - 24, 6, (240, 170, 165))
    circ(d, hx, hy, 37, MBD)
    circ(d, hx, hy - 1, 35, MB)
    ell(d, hx, hy - 24, 26, 11, MDK)                     # le haut de la tête plus foncé
    ell(d, hx, hy + 15, 22, 16, MC)                      # museau crème
    ell(d, hx, hy + 6, 8, 5, (75, 50, 45))               # gros nez foncé
    circ(d, hx - 3, hy + 4, 2, (160, 130, 120))
    eyes(d, hx, hy - 6, 14, 6, mood, t, 0.4)
    mouth(d, hx, hy + 20, mood, talk, 6)
    if talk < 0.02 and mood in ("smile", "happy", "oops"):
        d.rectangle([P(hx - 4), P(hy + 22 + (4 if mood == "happy" else 0)), P(hx + 4),
                     P(hy + 28 + (4 if mood == "happy" else 0))], fill=(255, 255, 255))   # deux petites dents
        d.line([P(hx), P(hy + 22 + (4 if mood == "happy" else 0)), P(hx), P(hy + 28 + (4 if mood == "happy" else 0))],
               fill=(210, 200, 200), width=P(1))
    circ(d, hx - 27, hy + 10, 6, (255, 160, 150))
    circ(d, hx + 27, hy + 10, 6, (255, 160, 150))
    if muffs:
        earmuffs(d, hx, hy)
    return (hx, hy - 44), hands


# ---------------------------------------------------------------- mouvements
def arc_pos(t, t0, t1, a, b, h):
    g = clamp01((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) - h * math.sin(math.pi * g)


def seg(t, t0, t1, a, b):
    return lerp(a, b, ease((t - t0) / (t1 - t0)))


def lane_hop(t, t0, t1, a, b):
    """Changement de rang (profondeur) : de la hauteur a à b."""
    return lerp(a, b, ease((t - t0) / (t1 - t0)))


# Les boules de neige roulées (grande / moyenne / petite)
R0, R1 = 112.6, 117.0
BIG = (960, SX, 20, 68, 650)
MED = (960, 500, 20, 46, 628)
SML = (960, 640, 15, 32, 606)


def rolled(t, b):
    x0, x1, r0, r1, lane = b
    g = ease((t - R0) / (R1 - R0))
    return lerp(x0, x1, g), lerp(r0, r1, g), lane


BASE_C = (SX, 650 - 68)
MED_C = (SX, 650 - 136 - 46 + 8)
SML_C = (SX, MED_C[1] - 46 - 32 + 6)


def first_ball(t):
    """La boule de neige de Lulu au début : (x, r) ou None."""
    if t < 5.0 or t > 15.4:
        return None
    if t < 10.4:
        g = (t - 5.0) / 5.4
        lx = lerp(160, 420, g)
        r = lerp(16, 46, g)
        return lx + 77 + r, r
    if t < 12.0:
        return 543, 46
    if t < 14.4:
        return seg(t, 12.0, 14.4, 543, 760), 46
    return lerp(760, 846, 1 - (1 - (t - 14.4) / 1.0) ** 2), 46


def nuno_state(t):
    """nx, gy, mood, lean, run, sunk, hat, lane"""
    nx, gy, mood, lean, run, sunk, hat = 700, GY, "happy", 0.0, 0.0, False, False
    if t < 4.6:
        if 0.6 < t < 3.6:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.5)) * 40
    elif t < 11.2:
        mood = "happy" if t < 10.8 else "closed"
        if 10.8 < t < 11.2:
            gy += 8
    elif t < 12.0:
        nx, gy = arc_pos(t, 11.2, 12.0, (700, GY), (543, GY - 92), 90)
        mood = "happy"
    elif t < 14.4:
        nx, gy, run, mood = first_ball(t)[0], GY - 92, t, "oops"
        lean = 14 * math.sin(t * 9)
    elif t < 15.0:
        nx, gy = arc_pos(t, 14.4, 15.0, (760, GY - 92), (640, GY + 85), 70)
        mood = "dizzy"
    elif t < 18.0:
        nx, gy, sunk, mood = 640, GY + 85, True, "oops" if t < 16.6 else "smile"
    elif t < 18.6:
        g = (t - 18.0) / 0.6
        nx, gy, sunk, hat, mood = 640, lerp(GY + 85, GY, g) - 60 * math.sin(math.pi * g), True, True, "happy"
    elif t < 57.0:
        nx, hat = 640, t < 23.8
        if 23.2 < t < 23.8:
            lean, mood = 12 * math.sin(t * 40), "closed"
        mood = "happy" if t < 27.0 else "smile"
        if 31.6 < t < 38.0:
            mood = "sad"
        elif 38.0 < t < 40.0:
            mood = "oops"
        elif 40.0 < t < 49.6:
            mood = "sad" if t < 46.0 or 48.0 < t else "smile"
        elif t > 49.6:
            mood = "happy"
    elif t < 57.9:
        nx, gy = arc_pos(t, 57.0, 57.9, (640, GY), (980, GY), 170)
    elif t < 62.6:
        nx, mood = 980, "strain"
        lean = 10 * math.sin(t * 22)
        gy += 4 * abs(math.sin(t * 11))
    elif t < 69.0:
        nx = 980
        mood = "oops" if t < 66.0 else "happy"
    elif t < 69.9:
        nx, gy = arc_pos(t, 69.0, 69.9, (980, GY), (600, GY), 150)
    elif t < 111.0:
        nx, mood = 600, "smile"
        if 78.0 < t < 86.0 or 92.6 < t < 94.6 or 101.6 < t < 103.6 or 108.6 < t:
            mood = "happy"
        if 94.8 < t < 99.4:
            mood = "oops"
    elif t < 112.4:
        nx, run, mood = seg(t, 111.0, 112.4, 600, 1030), t, "happy"
    elif t < R1:
        b = rolled(t, BIG)
        nx, run, mood = b[0] + b[1] + 50, t, "strain"
    elif t < 122.4:
        nx, mood = SX + 68 + 50, "happy"
        if 120.0 < t < 121.0:
            gy -= bounce(t, 6, 12)
    elif t < 124.0:
        nx, run = seg(t, 122.4, 124.0, SX + 118, 520), t
    else:
        nx, mood = 520, "happy"
        if 124.6 < t < 126.0:
            gy -= bounce(t, 6, 14)
        if 143.8 < t < 144.6:
            gy -= 70 * math.sin(math.pi * (t - 143.8) / 0.8)
        if 145.0 < t < 146.6:
            mood = "oops"
        if 146.6 < t < 148.2:
            mood = "closed"
        if t > 148.2:
            gy -= bounce(t, 3.2, 10)
            lean = 7 * math.sin(t * 3.2)
    return nx, gy, mood, lean, run, sunk, hat, GY


def lulu_state(t):
    """lx, gy(lane), mood, lift, lean, walk, flip, cover"""
    lx, gy, mood, lift, lean, walk, flip, cover = 420, GY, "happy", 0.0, 0.0, 0.0, False, 0.0
    if t < 5.0:
        lx, lift = 160, bounce(t + 0.5, 3, 8)
    elif t < 10.4:
        lx, walk, lean = lerp(160, 420, (t - 5.0) / 5.4), t * 0.7, 4
    elif t < 27.0:
        mood = "happy"
        if 12.0 < t < 14.4:
            mood = "oops"
        if 22.6 < t < 23.8:
            lift = bounce(t, 6, 10)
    elif t < 87.0:
        mood = "smile"
        if 31.6 < t < 38.0 or 40.0 < t < 46.0:
            mood = "sad"
        elif 46.0 < t < 49.6:
            mood = "smile"
        elif 49.6 < t < 58.6:
            mood = "happy"
        if 58.6 < t < 67.4:
            cover = clamp01((t - 58.6) / 3.6)
            mood = "closed" if t < 62.6 else ("oops" if t < 64.4 else "smile")
        elif 67.4 < t < 68.4:
            cover = 1 - ease((t - 67.4) / 1.0)
            lean, mood = 10 * math.sin(t * 40), "closed"
        elif 68.4 < t:
            mood = "happy" if t < 72.0 or 80.6 < t < 86.0 else "smile"
    elif t < 89.0:
        g = (t - 87.0) / 2.0
        lx, walk, mood = seg(t, 87.0, 89.0, 420, 930), t, "happy"
        gy = GY - 28 * math.sin(math.pi * clamp01(g))
    elif t < 94.8:
        lx = 930
        mood = "strain" if t < 93.6 else "oops"
        if t < 93.4:
            lean = 8 + 5 * math.sin(t * 10)
    elif t < 100.8:
        lx, cover, mood = 930, 1.0, "oops" if t < 97.0 else "closed"
        if 99.4 < t:
            mood = "sad"
    elif t < 101.8:
        lx, cover, mood = 930, 1 - ease((t - 100.8) / 1.0), "closed"
        lean = 10 * math.sin(t * 40)
    elif t < 111.0:
        lx, mood = 930, "happy" if t > 103.6 else "smile"
        if 108.9 < t < 110.4:
            lift = bounce(t, 7, 12)
    elif t < 112.4:
        lx, walk = seg(t, 111.0, 112.4, 930, 1055), t
        gy = lane_hop(t, 111.0, 112.4, GY, 628)
        flip = t > 112.0
    elif t < R1:
        b = rolled(t, MED)
        lx, gy, walk, flip, mood = b[0] + b[1] + 75, 628, t, True, "strain"
    elif t < 122.4:
        lx, gy, flip, mood = 500 + 46 + 75, 628, True, "happy"
        if 119.8 < t < 120.6:
            lean = 14 * math.sin(math.pi * (t - 119.8) / 0.8)
            lift = 10 * math.sin(math.pi * (t - 119.8) / 0.8)
    elif t < 124.0:
        lx, walk = seg(t, 122.4, 124.0, 621, 700), t
        gy = lane_hop(t, 122.4, 124.0, 628, GY)
    else:
        lx, mood = 700, "happy"
        if 124.6 < t < 126.0:
            lift = bounce(t + 0.3, 6, 14)
        if 145.0 < t < 146.6:
            mood = "smile"
        if t > 148.2:
            lift = bounce(t + 0.5, 3.2, 10)
    return lx, gy, mood, lift, lean, walk, flip, cover


def mabel_state(t):
    """mx, gy(lane), mood, walk, arms, lift, muffs, shrink(None ou 0..1)"""
    mx, gy, mood, walk, arms, lift, muffs, shrink = 900, GY, "smile", 0.0, "down", 0.0, True, None
    if t < 27.2:
        return None
    if t < 31.6:
        mx, walk = seg(t, 27.2, 31.6, 1420, 900), t
    elif t < 57.8:
        mood = "sad" if t < 33.4 else "smile"
        if 31.6 < t < 33.4:
            arms = "head"
        if 38.0 < t < 46.0:
            mood = "smile"
        elif 46.0 < t < 49.6:
            mood = "sad" if t < 48.0 else "closed"
        elif 49.6 < t:
            mood = "happy"
        if 57.0 < t:
            mood, arms = "oops", "head"
    elif t < 59.0:
        mx, walk, mood = seg(t, 57.8, 59.0, 900, 760), t, "oops"
    elif t < 110.8:
        mx = 760
        mood = "smile"
        if 63.0 < t < 68.6 or 81.0 < t < 86.0 or 101.8 < t:
            mood = "happy"
        if 66.0 < t < 67.4 or 82.4 < t < 83.8:
            arms = "head"
        if 94.8 < t < 99.4:
            mood = "oops"
        if 107.3 < t < 108.8:
            arms, lift = "cheer", bounce(t, 7, 12)
    elif t < 112.4:
        mx, walk, mood = seg(t, 110.8, 112.4, 760, 1011), t, "happy"
        gy = lane_hop(t, 110.8, 112.4, GY, 606)
    elif t < R1:
        b = rolled(t, SML)
        mx, gy, walk, arms, mood = b[0] + b[1] + 36, 606, t, "left", "strain"
    elif t < 122.4:
        mx, gy, mood = 640 + 32 + 36, 606, "happy"
        if 117.2 < t < 118.6:
            arms, lift = "cheer", bounce(t, 7, 12)
        if 120.9 < t < 121.4:
            arms = "left"
        elif 121.4 < t < 122.0:
            arms = "throw"
    elif t < 124.0:
        mx, walk, mood = seg(t, 122.4, 124.0, 708, 880), t, "happy"
        gy = lane_hop(t, 122.4, 124.0, 606, GY)
    elif t < 133.0:
        mx, mood = 880, "happy"
        if 124.6 < t < 126.0:
            arms = "cheer"
        if 129.2 < t < 129.7:
            arms = "head"
        muffs = t < 129.6
    elif t < 134.8:
        mx, walk, muffs, mood = seg(t, 133.0, 134.8, 880, DOORX), t, False, "happy"
    elif t < 138.0:
        mx, muffs, mood = DOORX, False, "happy"
        if 135.0 < t < 136.6:
            arms = "wave"
        if 136.6 < t:
            mood = "closed"
    elif t < 138.6:
        mx, muffs, mood, shrink = DOORX, False, "happy", (t - 138.0) / 0.6
    else:
        return None
    return mx, gy, mood, walk, arms, lift, muffs, shrink


def flutter_state(t):
    hover = (560 + 40 * math.sin(t * 1.2), 300 + 15 * math.sin(t * 2.6))
    hover2 = (720 + 30 * math.sin(t * 1.3), 290 + 12 * math.sin(t * 2.4))
    high = (900 + 25 * math.sin(t * 1.5), 200 + 10 * math.sin(t * 3))
    pile_top = (1092 + 6 * math.sin(t * 4), 500)
    face = (SX + 64, SML_C[1] - 6)
    high2 = (560 + 25 * math.sin(t * 1.5), 230 + 10 * math.sin(t * 3))
    if t < 23.4:
        return None
    if t < 25.4:
        g = ease((t - 23.4) / 2.0)
        return lerp(-60, hover[0], g), lerp(220, hover[1], g) + 30 * math.sin(g * 7)
    if t < 74.6:
        return hover
    if t < 76.0:
        g = ease((t - 74.6) / 1.4)
        return lerp(hover[0], pile_top[0], g), lerp(hover[1], pile_top[1], g)
    if t < 76.4:
        return pile_top
    if t < 80.0:
        g = ease((t - 76.4) / 3.6)
        return lerp(pile_top[0], 720, g), lerp(pile_top[1], 290, g) + 10 * math.sin(t * 5)
    if t < 102.4:
        return hover2
    if t < 103.6:
        g = ease((t - 102.4) / 1.2)
        return lerp(hover2[0], high[0], g), lerp(hover2[1], high[1], g)
    if t < 122.8:
        return high
    if t < 124.4:
        g = ease((t - 122.8) / 1.6)
        return lerp(high[0], face[0], g), lerp(high[1], face[1], g) - 50 * math.sin(math.pi * g)
    if t < 125.0:
        return face[0] + 4 * math.sin(t * 8), face[1]
    if t < 126.4:
        g = ease((t - 125.0) / 1.4)
        return lerp(face[0], high2[0], g), lerp(face[1], high2[1], g)
    if t < 148.2:
        return high2
    a = (t - 148.2) * 1.1
    g = ease((t - 148.2) / 1.5)
    return lerp(high2[0], 640 + 260 * math.sin(a), g), lerp(high2[1], 370 + 40 * math.sin(2 * a), g)


def lamb_draw(img, d, x, gy, t, mood, talk, lift, walk, lean, flip):
    if not flip:
        return lamb(d, x, gy, t, mood, talk, False, lift, walk, lean)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    top = lamb(dl, W - x, gy, t, mood, talk, False, lift, walk, lean)
    lay = lay.transpose(Image.FLIP_LEFT_RIGHT)
    img.paste(lay, (0, 0), lay)
    return (W - top[0], top[1])


def lamb_snow(d, lx, gy, lift, ltop, a, t, flip):
    """Lulu couverte de neige (a = 0..1) : on ne voit plus que son petit visage."""
    if a <= 0.02:
        return
    cy = gy - 80 - lift
    hx, hy = ltop[0], ltop[1] + 46
    for dx, dy, rx, ry in [(0, 8, 74, 56), (-40, -18, 36, 30), (28, -26, 40, 30), (-62, 22, 26, 22)]:
        ell(d, lx + dx, cy + dy, rx * a + 2, ry * a + 2, SNOWD)
        ell(d, lx + dx, cy + dy - 2, rx * a, ry * a, SNOW)
    for dx, dy, r in [(-18, -30, 18), (0, -40, 22), (18, -30, 18), (-28, -10, 12), (28, -10, 12)]:
        circ(d, hx + dx, hy + dy, r * a + 1.5, SNOWD)
        circ(d, hx + dx, hy + dy - 1, r * a, SNOW)
    circ(d, hx - 6, hy - 46, 6 * a, SNOWL)


def shake_bits(d, cx, cy, g, n=10, col=SNOW):
    if not 0 < g < 1:
        return
    for i in range(n):
        a = i * 2 * math.pi / n + 0.4
        rr = 40 + 120 * g
        clump(d, cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.6 + 60 * g * g, 8 * (1 - g) + 2)


def pile_amt(t):
    if t < 16.6:
        return 0.0
    if t < 17.0:
        return back((t - 16.6) / 0.4)
    if 58.2 < t < 62.6:
        return 1 - 0.12 * abs(math.sin((t - 58.2) * 3))
    if t < R0:
        return 1.0
    if t < 116.0:
        return 1 - ease((t - R0) / (116.0 - R0))
    return 0.0


def scene(t, with_sun=True):
    dusk = ease((t - 134.0) / 10.0)
    img = back_at(dusk)
    d = ImageDraw.Draw(img)
    sun(d, t, dusk)
    for base, y, k, sp in [(500, 150, 0.8, 10), (1000, 230, 0.7, 14)]:
        x = (base + t * sp) % 1700 - 200
        plain_cloud(d, x, y, k)

    # le grand sapin (il tremble quand la boule le cogne)
    sway = 12 * math.sin(t * 30) * (1 - clamp01((t - 15.4) / 1.0)) if 15.4 < t < 16.4 else 0.0
    snowy_pine(d, PINEX, PINEY, 360, sway=sway)
    if t < 16.0:
        ell(d, 965 + sway, 470, 46, 20, SNOWD)
        ell(d, 965 + sway, 466, 42, 18, SNOW)
    elif t < 16.6:                                         # flump ! la neige tombe sur la porte
        g = (t - 16.0) / 0.6
        p = lerp(965, 1092, g), lerp(466, 600, g * g) - 40 * math.sin(math.pi * g)
        ell(d, p[0], p[1], 46, 22, SNOW)
    mound(d, t, t < 94.2)
    door(d, t, 137.8 < t < 139.0)
    window(d, t, t > 139.2)
    pa = pile_amt(t)
    wob = 6 * math.sin(t * 10) if 89.2 < t < 93.4 else 0.0
    pile(d, pa, wob)
    if 16.6 < t < 17.4:
        splash_stars(d, 1092, 560, (t - 16.6) / 0.8, 8, 60, (255, 255, 255))

    nx, ngy, nmood, nlean, nrun, nsunk, nhat, nlane = nuno_state(t)
    lx, lgy, lmood, llift, llean, lwalk, lflip, lcover = lulu_state(t)
    ms = mabel_state(t)
    tops = {}

    items = []

    def draw_nuno():
        top = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
        if nsunk:                                          # le tas de neige moelleux devant lui
            ell(d, 640, 702, 112, 60, SNOWD)
            ell(d, 640, 700, 108, 56, SNOW)
            ell(d, 610, 666, 30, 8, SNOWL)
        if nhat:
            ell(d, top[0], top[1] + 22, 40, 20, SNOWD)
            ell(d, top[0], top[1] + 20, 38, 18, SNOW)
            circ(d, top[0] + 6, top[1] + 2, 14, SNOW)
        tops["nuno"] = top
    items.append((nlane, 3, draw_nuno))

    def draw_lulu():
        top = lamb_draw(img, d, lx, lgy, t, lmood, talking("lulu", t), llift, lwalk, llean, lflip)
        lamb_snow(d, lx, lgy, llift, top, lcover, t, lflip)
        tops["lulu"] = top
    items.append((lgy, 2, draw_lulu))

    if ms:
        mx, mgy, mmood, mwalk, marms, mlift, mmuffs, mshrink = ms

        def draw_mabel():
            if mshrink is None:
                top, hands = marmot(d, mx, mgy, t, mmood, talking("mabel", t), mwalk, marms, mlift, mmuffs)
                tops["mabel"] = top
                return
            lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            marmot(ImageDraw.Draw(lay), mx, mgy, t, "happy", 0.0, 0.0, "wave", 0.0, False)
            k = 1 - 0.85 * mshrink
            box = (P(mx - 110), P(mgy - 180), P(mx + 110), P(mgy + 2))
            part = lay.crop(box)
            part = part.resize((max(1, int(part.width * k)), max(1, int(part.height * k))), Image.NEAREST)
            ox = P(mx) - part.width // 2
            oy = P(lerp(mgy, DOORY + 20, mshrink)) - part.height
            img.paste(part, (ox, oy), part)
        items.append((mgy, 1, draw_mabel))

    # la première boule de neige (Lulu)
    fb = first_ball(t)
    if fb:
        items.append((GY - 0.5, 0, lambda: snowball(d, fb[0], GY - fb[1], fb[1], fb[0] / fb[1])))

    # les boules roulées et le bonhomme de neige
    if t > R0 - 0.2:
        bb = rolled(t, BIG)
        items.append((649.5, 0, lambda: snowball(d, bb[0], GY - bb[1], bb[1], -bb[0] / bb[1])))
        mb = rolled(t, MED)
        if t < 119.8:
            items.append((627.5, 0, lambda: snowball(d, mb[0], 628 - mb[1], mb[1], -mb[0] / mb[1])))
        sb = rolled(t, SML)
        if t < 121.4:
            items.append((605.5, 0, lambda: snowball(d, sb[0], 606 - sb[1], sb[1], -sb[0] / sb[1])))

        def draw_snowman():
            if t >= 120.6:
                snowball(d, MED_C[0], MED_C[1], 46)
            if t >= 122.2:
                snowball(d, SML_C[0], SML_C[1], 32)
            if t >= 124.6:                               # le visage et les bras
                g = back((t - 124.6) / 0.4)
                hx, hy = SML_C
                for sx in (-1, 1):
                    d.line([P(SX + sx * 40), P(MED_C[1] - 6), P(SX + sx * 90 * g), P(MED_C[1] - 40 * g)],
                           fill=(120, 85, 55), width=P(5))
                    d.line([P(SX + sx * 74 * g), P(MED_C[1] - 30 * g), P(SX + sx * 84 * g), P(MED_C[1] - 54 * g)],
                           fill=(120, 85, 55), width=P(4))
                wink = 152.6 < t < 153.4
                circ(d, hx - 11, hy - 8, 4.5 * g, INK)
                if wink:
                    d.line([P(hx + 6), P(hy - 8), P(hx + 16), P(hy - 8)], fill=INK, width=P(3))
                else:
                    circ(d, hx + 11, hy - 8, 4.5 * g, INK)
                d.polygon([(P(hx), P(hy - 1)), (P(hx), P(hy + 7)), (P(hx + 24 * g), P(hy + 4))], fill=(255, 140, 50))
                for k in range(5):
                    a = math.pi * (0.2 + 0.6 * k / 4)
                    circ(d, hx + 14 * math.cos(a), hy + 8 + 7 * math.sin(a), 2.2 * g, INK)
                for k, yy in enumerate((MED_C[1] - 18, MED_C[1] + 4, BASE_C[1] - 10)):
                    circ(d, SX, yy, 4 * g, INK)
                circ(d, hx - 20, hy + 6, 4 * g, (255, 170, 185))
                circ(d, hx + 20, hy + 6, 4 * g, (255, 170, 185))
            if t >= 130.6:
                earmuffs(d, SML_C[0], SML_C[1] + 4, 0.9)
        items.append((649.6, 0, draw_snowman))

    items.sort(key=lambda it: (it[0], it[1]))
    for _, _, fn in items:
        fn()

    ntop, ltop = tops["nuno"], tops["lulu"]
    mtop = tops.get("mabel")

    # ---------------- effets
    if 15.4 < t < 16.2:                                   # la boule se casse contre le sapin
        g = (t - 15.4) / 0.8
        for i in range(10):
            a = -math.pi * (0.1 + 0.8 * i / 9)
            clump(d, 846 + math.cos(a) * 120 * g, 604 + math.sin(a) * 90 * math.sin(math.pi * g) + 50 * g * g,
                  10 * (1 - g) + 3)
    if 14.9 < t < 15.6:                                   # plouf dans la neige
        shake_bits(d, 640, 640, (t - 14.9) / 0.7, 9)
    if 23.6 < t < 24.4:                                   # Nuno secoue son chapeau de neige
        shake_bits(d, ntop[0], ntop[1] + 20, (t - 23.6) / 0.8, 8)
    if 58.2 < t < 62.6:                                   # Nuno creuse : la neige vole sur Lulu
        for k in range(18):
            t0 = 58.2 + k * 0.22
            if t0 < t < t0 + 0.7:
                r = random.Random(k)
                tx, ty = r.uniform(400, 500), r.uniform(470, 560)
                p = arc_pos(t, t0, t0 + 0.7, (980 + r.uniform(-30, 30), 600), (tx, ty), 200 + r.uniform(0, 60))
                clump(d, p[0], p[1], r.uniform(8, 12))
    if 67.4 < t < 68.4:
        shake_bits(d, lx + 20, lgy - 110, (t - 67.4) / 1.0, 12)
    if 100.8 < t < 101.8:
        shake_bits(d, lx + 20, lgy - 110, (t - 100.8) / 1.0, 12)
    if 94.2 < t < 94.8:                                   # le paquet de neige glisse du haut de la butte
        p = arc_pos(t, 94.2, 94.8, (1100, 482), (980, 480), 40)
        ell(d, p[0], p[1], 56, 24, SNOW)
    if 94.8 < t < 95.6:
        shake_bits(d, 980, 500, (t - 94.8) / 0.8, 8)
    if R0 < t < 116.0:                                    # petits bouts de neige qui volent en roulant
        for b in (BIG, MED, SML):
            x, r, lane = rolled(t, b)
            for i in range(2):
                u = ((t * 2.5) + i * 0.5) % 1
                clump(d, x + r + 10 + 30 * u, lane - 10 - 30 * math.sin(math.pi * u), 4)
    if 119.8 < t < 120.6:                                 # Lulu lance la boule moyenne
        p = arc_pos(t, 119.8, 120.6, (500, 628 - 46), MED_C, 90)
        snowball(d, p[0], p[1], 46, t * 6)
    if 121.4 < t < 122.2:                                 # Mabel lance la petite boule
        p = arc_pos(t, 121.4, 122.2, (640, 606 - 32), SML_C, 110)
        snowball(d, p[0], p[1], 32, t * 6)
    if 129.6 < t < 130.6 and mtop:                         # les cache-oreilles volent jusqu'au bonhomme
        pass
    if 129.6 < t < 130.6:
        p = arc_pos(t, 129.6, 130.6, (880, 650 - 56 - 62), (SML_C[0], SML_C[1] + 4), 120)
        earmuffs(d, p[0], p[1], 0.9)
    if t > 139.6:                                         # Zzz à la fenêtre
        for k in range(3):
            u = ((t - 139.6) * 0.35 + k / 3) % 1
            if t - 139.6 > k * 0.9:
                zx = WINX - 20 - 50 * u + 8 * math.sin(u * 8)
                zy = WINY - 40 - 160 * u
                d.text((P(zx), P(zy)), "z", font=font(26 + 18 * u), fill=(255, 255, 255), anchor="mm",
                       stroke_width=P(3), stroke_fill=(120, 100, 190))

    # ---------------- Flutter (avec sa petite écharpe bleue)
    fp = flutter_state(t)
    ftop = None
    if fp:
        k = 1.3
        ftop = butterfly(d, fp[0], fp[1], t, k, (255, 140, 40), (255, 210, 70), True, talking("flutter", t), 14)
        d.line([P(fp[0] - 7 * k), P(fp[1] - 9 * k), P(fp[0] + 7 * k), P(fp[1] - 9 * k)], fill=(70, 140, 230),
               width=P(5 * k))
        d.line([P(fp[0] + 5 * k), P(fp[1] - 8 * k), P(fp[0] + 9 * k + 2 * math.sin(t * 6)), P(fp[1] + 4 * k)],
               fill=(70, 140, 230), width=P(4 * k))
        if 76.0 < t < 79.6:                                # le petit flocon qu'elle porte
            g = (t - 76.0) / 3.6
            sz = 12 * (1 - ease((g - 0.45) / 0.55)) + 3
            star(d, fp[0], fp[1] + 36, sz, t * 2, (255, 255, 255))
            if g > 0.6:
                drop(d, fp[0], fp[1] + 40, 3 + 2 * g)
    if 79.6 < t < 80.3 and fp:
        g = (t - 79.6) / 0.7
        drop(d, fp[0], lerp(fp[1] + 40, 650, g * g), 5)

    splash_stars_at(d, ntop, t, 18.1, 1.2, 8, 30)
    splash_stars_at(d, ftop, t, 103.8, 1.4)
    splash_stars_at(d, ltop, t, 108.9, 1.6)
    if t > 117.2 and t < 118.8:
        splash_stars(d, DOORX, DOORY, (t - 117.2) / 1.6, 10, 50)
    splash_stars_at(d, (SX, SML_C[1] - 30), t, 124.6, 1.4, 10, 50)
    splash_stars_at(d, (SX, SML_C[1] - 30), t, 130.6, 1.2, 8, 40)
    if 138.2 < t < 139.6:
        splash_stars(d, DOORX, DOORY - 10, (t - 138.2) / 1.4, 8, 40)
    if t > 124.6:
        confetti_snow(d, t, 124.6)
    if t > 136.0:
        snowfall(d, t, 136.0)

    ANCHORS.clear()
    ANCHORS["nuno"] = ntop
    ANCHORS["lulu"] = ltop
    if mtop:
        ANCHORS["mabel"] = mtop
    if ftop:
        ANCHORS["flutter"] = ftop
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
