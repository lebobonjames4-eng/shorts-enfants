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


# ---------------------------------------------------------------- monde : le grand chêne, après-midi venteux d'automne
LX0, NX0 = 300, 500                         # places de Lulu et Nuno
TRX = 960                                   # tronc du grand chêne
BR0, BR1 = (950, 452), (670, 392)           # la branche basse (du tronc vers la gauche)
NESTX, NESTY = 800, 410                     # le nid (sur la branche)
PERCH = (715, 398)                          # Tilly perchée sur la branche (pieds)
STUMPX, STUMPY = 690, 598                   # la souche sous la branche (haut)
MOSS = (1090, 640)                          # le coussin de mousse au pied du chêne
PILE = (790, 640)                           # le lit de feuilles de Lulu
G1, G2, G3 = (120, 180, 80), (135, 192, 88), (158, 205, 105)


def branch_y(x):
    u = (BR0[0] - x) / (BR0[0] - BR1[0])
    return lerp(BR0[1], BR1[1], u)


def sky_grad(d, top, bot):
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 8) / 7
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))


def mountains(d, dusk):
    cols = [((150, 130, 200), 560), ((170, 150, 215), 575)]
    snow = (235, 235, 248)
    if dusk:
        cols = [((125, 95, 160), 560), ((150, 110, 170), 575)]
        snow = (255, 215, 220)
    for row, (col, base) in enumerate(cols):
        peaks = [(80, 300), (390, 275), (720, 310), (1010, 265), (1260, 320)] if row == 0 else \
                [(230, 390), (560, 380), (870, 395), (1150, 385)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            k = 0.38
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=snow)
            for j in range(-2, 3):
                circ(d, px + j * wv * k * 0.4, py + (base - py) * k, wv * k * 0.22, snow)


def pine(d, x, y, h, col=(55, 130, 85)):
    d.rectangle([P(x - 6), P(y - 14), P(x + 6), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (90, 170, 110), k * 0.25))


def leaf(d, x, y, r, col, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    pts = [(x + r * c, y + r * s), (x - 0.45 * r * s, y + 0.45 * r * c), (x - r * c, y - r * s),
           (x + 0.45 * r * s, y - 0.45 * r * c)]
    d.polygon([(P(a), P(b)) for a, b in pts], fill=col)


LEAFC = [(235, 130, 50), (250, 180, 60), (205, 85, 45), (240, 155, 40)]


def oak(d, dusk):
    tr, trd = ((130, 90, 60), (100, 68, 45))
    # racines et tronc
    d.polygon([(P(TRX - 75), P(650)), (P(TRX + 85), P(650)), (P(TRX + 48), P(560)), (P(TRX - 42), P(560))], fill=trd)
    d.rectangle([P(TRX - 45), P(200), P(TRX + 50), P(600)], fill=tr)
    d.rectangle([P(TRX - 45), P(200), P(TRX - 25), P(600)], fill=trd)
    for y in (300, 380, 470, 540):
        d.arc([P(TRX - 10), P(y), P(TRX + 30), P(y + 30)], 200, 340, fill=trd, width=P(4))
    ell(d, TRX + 14, 420, 12, 16, (70, 45, 30))                      # petit trou dans l'écorce
    # grosses branches hautes
    d.line([P(TRX), P(260), P(TRX - 210), P(150)], fill=tr, width=P(30))
    d.line([P(TRX + 20), P(250), P(TRX + 200), P(140)], fill=tr, width=P(28))
    # feuillage d'automne
    rng = random.Random(7)
    blobs = [(760, 170, 95), (870, 105, 110), (1010, 90, 115), (1150, 140, 105), (1235, 230, 80),
             (690, 250, 70), (830, 230, 90), (980, 210, 100), (1120, 250, 90)]
    for i, (x, y, r) in enumerate(blobs):
        c = [(200, 110, 45), (215, 140, 50), (190, 90, 40)][i % 3]
        if dusk:
            c = lerpc(c, (170, 80, 90), 0.35)
        circ(d, x, y + 8, r, lerpc(c, (120, 60, 40), 0.3))
        circ(d, x, y, r - 4, c)
    for _ in range(70):
        x, y = rng.uniform(640, 1280), rng.uniform(30, 320)
        c = rng.choice(LEAFC)
        leaf(d, x, y, rng.uniform(8, 13), lerpc(c, (190, 90, 110), 0.3) if dusk else c, rng.uniform(0, 3))
    # la branche basse (où vivait Tilly)
    d.line([P(BR0[0]), P(BR0[1]), P(BR1[0]), P(BR1[1])], fill=trd, width=P(24))
    d.line([P(BR0[0]), P(BR0[1] - 5), P(BR1[0]), P(BR1[1] - 5)], fill=tr, width=P(16))
    d.line([P(745), P(branch_y(745)), P(720), P(330)], fill=tr, width=P(9))
    for x, y in [(718, 326), (708, 340), (732, 322), (668, 388)]:
        leaf(d, x, y, 12, (235, 140, 50), 0.6)


def stump(d):
    x, y = STUMPX, STUMPY
    d.rectangle([P(x - 42), P(y), P(x + 42), P(652)], fill=(125, 88, 58))
    d.rectangle([P(x - 42), P(y), P(x - 28), P(652)], fill=(100, 68, 45))
    ell(d, x, y, 42, 12, (200, 160, 110))
    d.ellipse([P(x - 28), P(y - 7), P(x + 28), P(y + 7)], outline=(160, 120, 80), width=P(3))
    circ(d, x, y, 4, (160, 120, 80))


def moss(d):
    x, y = MOSS
    for dx, dy, r in [(-40, 4, 20), (-14, -4, 26), (16, -2, 24), (42, 5, 18)]:
        circ(d, x + dx, y + dy, r, (70, 140, 70))
        circ(d, x + dx - 3, y + dy - 4, r - 6, (95, 170, 85))


def make_back(dusk):
    """Renvoie (ciel, premier plan RGBA)."""
    skyim = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(skyim)
    if dusk:
        sky_grad(d, (110, 100, 185), (255, 170, 130))
    else:
        sky_grad(d, (110, 180, 240), (215, 236, 250))
    fg = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(fg)
    mountains(d, dusk)
    gc = (lambda c: lerpc(c, (150, 95, 120), 0.3)) if dusk else (lambda c: c)
    for x, hh in [(40, 120), (210, 140), (275, 105), (520, 125), (600, 100)]:
        pine(d, x, 556, hh, gc((55, 130, 85)))
    d.rectangle([0, P(548), int(W * S), int(H * S)], fill=gc(G1))
    for i in range(5):
        d.rectangle([0, P(560 + i * 34), int(W * S), int(H * S)], fill=gc(lerpc(G2, G3, i / 4)))
    oak(d, dusk)
    stump(d)
    moss(d)
    rng = random.Random(4)
    for _ in range(30):                                  # feuilles mortes dans l'herbe
        x, y = rng.uniform(0, 1280), rng.uniform(655, 716)
        leaf(d, x, y, rng.uniform(7, 11), gc(rng.choice(LEAFC)), rng.uniform(0, 3))
    for _ in range(26):
        x, y = rng.uniform(0, 1280), rng.uniform(648, 716)
        d.line([P(x), P(y), P(x - 4), P(y - 12)], fill=gc((90, 160, 70)), width=P(3))
        d.line([P(x), P(y), P(x + 5), P(y - 10)], fill=gc((90, 160, 70)), width=P(3))
    for x in (60, 1240):                                 # petits champignons
        d.rectangle([P(x - 4), P(640), P(x + 4), P(656)], fill=(245, 235, 220))
        d.pieslice([P(x - 16), P(626), P(x + 16), P(654)], 180, 360, fill=gc((230, 80, 70)))
        circ(d, x - 6, 634, 3, (255, 255, 255))
        circ(d, x + 6, 636, 2, (255, 255, 255))
    return skyim, fg


SKY_DAY, FG_DAY = make_back(False)
SKY_DUSK, FG_DUSK = make_back(True)


def dusk_amount(t):
    return ease((t - 114.0) / 20.0)


def sun(d, t, du):
    cx, cy = 140, lerp(115, 330, du)
    c1 = lerpc((255, 205, 60), (255, 150, 80), du)
    c2 = lerpc((255, 215, 70), (255, 160, 90), du)
    c3 = lerpc((255, 228, 100), (255, 185, 110), du)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 70 * math.cos(a)), P(cy + 70 * math.sin(a)),
                P(cx + 95 * math.cos(a)), P(cy + 95 * math.sin(a))], fill=c1, width=P(8))
    circ(d, cx, cy, 58, c2)
    circ(d, cx, cy, 50, c3)
    if du > 0.85:                                        # le soleil s'endort
        for sx in (-1, 1):
            d.arc([P(cx + sx * 17 - 6), P(cy - 12), P(cx + sx * 17 + 6), P(cy - 2)], 20, 160,
                  fill=(90, 60, 40), width=P(4))
    else:
        circ(d, cx - 17, cy - 8, 5, (90, 60, 40))
        circ(d, cx + 17, cy - 8, 5, (90, 60, 40))
    d.arc([P(cx - 18), P(cy - 2), P(cx + 18), P(cy + 22)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 30, cy + 10, 7, (255, 170, 120))
    circ(d, cx + 30, cy + 10, 7, (255, 170, 120))


def background(t):
    du = dusk_amount(t)
    if du <= 0.001:
        skyim, fg = SKY_DAY.copy(), FG_DAY
    elif du >= 0.999:
        skyim, fg = SKY_DUSK.copy(), FG_DUSK
    else:
        skyim, fg = Image.blend(SKY_DAY, SKY_DUSK, du), Image.blend(FG_DAY, FG_DUSK, du)
    d = ImageDraw.Draw(skyim)
    sun(d, t, du)
    for base, y, k, sp in [(300, 150, 0.8, 12), (900, 230, 0.7, 16), (1500, 120, 0.6, 10)]:
        x = (base + t * sp) % 1700 - 200
        col = lerpc((250, 252, 255), (255, 205, 200), du)
        for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
            circ(d, x + dx * k, y + dy * k, r * k, col)
        d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)
    if du > 0.3:                                         # les premières étoiles
        for i in range(10):
            r = random.Random(i * 13 + 2)
            x, y = r.uniform(280, 640), r.uniform(30, 260)
            tw = 0.6 + 0.4 * math.sin(t * 3 + i)
            star(d, x, y, 5 * tw * clamp01((du - 0.3) / 0.4), t * 0.3, (255, 245, 200))
    skyim.paste(fg, (0, 0), fg)
    return skyim, du


def falling_leaves(d, t, n=7, gust=0.0):
    for i in range(n):
        r = random.Random(i * 29 + 5)
        per = r.uniform(6, 10)
        u = ((t + r.uniform(0, per)) % per) / per
        x = r.uniform(660, 1240) - 260 * u - 120 * gust * u + 30 * math.sin(u * 9 + i)
        y = r.uniform(150, 300) + 480 * u
        if y < 650:
            leaf(d, x, y, 10, LEAFC[i % 4], t * 2 + i)


def snow(d, t, t0):
    a = clamp01((t - t0) / 3.0)
    for i in range(int(46 * a)):
        r = random.Random(i * 11 + 9)
        x = (r.uniform(0, 1320) + 25 * math.sin(t * 0.8 + i)) % 1320 - 20
        y = (r.uniform(0, 740) + t * r.uniform(35, 60)) % 740 - 20
        circ(d, x, y, r.uniform(3, 6), (255, 255, 255))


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
        y = 330 + rad * 0.5 * math.sin(ang) - 60
        if i % 3 == 0:
            star(d, x, y, 9, a * 3 + i, cols[i % 6])
        else:
            ell(d, x, y, 7 * abs(math.cos(a * 4 + i)) + 2, 5, cols[i % 6])


def wind_puffs(d, x0, y0, x1, t, t0, n=4, big=1.0):
    for j in range(n):
        u = ((t - t0) * 1.4 + j / n) % 1
        x = lerp(x0, x1, u)
        y = y0 + 22 * math.sin(u * 6 + j) + (j - n / 2) * 18 * big
        w = 40 * big
        d.arc([P(x - w), P(y - 10), P(x + w), P(y + 10)], 200, 340, fill=(255, 255, 255), width=P(4))
        d.line([P(x - w - 30), P(y - 2), P(x - w + 10), P(y - 2)], fill=(235, 245, 255), width=P(3))


def acorn(d, x, y, k=1.0):
    ell(d, x, y + 4 * k, 9 * k, 11 * k, (190, 130, 60))
    ell(d, x - 3 * k, y + 2 * k, 3 * k, 5 * k, (225, 170, 90))
    d.pieslice([P(x - 11 * k), P(y - 9 * k), P(x + 11 * k), P(y + 5 * k)], 180, 360, fill=(120, 85, 50))
    d.line([P(x), P(y - 9 * k), P(x + 3 * k), P(y - 15 * k)], fill=(100, 70, 40), width=max(1, P(3 * k)))


def big_branch(d, x, y, ang=0.0, k=1.0):
    """La grosse branche (bien trop grande pour un nid). (x, y) = milieu."""
    c, s = math.cos(ang), math.sin(ang)

    def pt(a, b):
        return (x + (a * c - b * s) * k, y + (a * s + b * c) * k)
    for (a0, b0), (a1, b1), w in [((-120, 0), (120, 0), 13), ((-30, 0), (10, -55), 8), ((40, 0), (90, -45), 7),
                                  ((-80, 0), (-110, -40), 6), ((60, 0), (100, 30), 6)]:
        p0, p1 = pt(a0, b0), pt(a1, b1)
        d.line([P(p0[0]), P(p0[1]), P(p1[0]), P(p1[1])], fill=(115, 78, 48), width=max(1, P(w * k)))
    for i, (a, b) in enumerate([(10, -58), (-34, -60), (92, -48), (-112, -44), (104, 32), (122, -4)]):
        p = pt(a, b)
        leaf(d, p[0], p[1], 13 * k, LEAFC[i % 4], ang + i)


def twig_bundle(d, x, y, k=1.0):
    for j, (a, b) in enumerate([(-34, -6), (-30, 4), (-36, 0)]):
        d.line([P(x + a * k), P(y + b * k), P(x - a * k), P(y - b * k)], fill=(120, 82, 50) if j % 2 else (140, 98, 60),
               width=max(1, P(4 * k)))


def nest(d, x, y, stage, t):
    """stage : 0 rien, 1 brindilles, 2 + feuilles, 3 + mousse (continu)."""
    if stage <= 0.02:
        return
    g = min(1, stage)
    ell(d, x, y + 4, 52 * g, 22 * g, (100, 68, 42))
    ell(d, x, y, 48 * g, 18 * g, (140, 98, 60))
    for j in range(9):
        a = j * 0.7
        d.line([P(x - 46 * g + j * 11 * g), P(y - 10 + 6 * math.sin(a)), P(x - 36 * g + j * 11 * g),
                P(y + 12 - 6 * math.sin(a))], fill=(105, 70, 42), width=P(3))
    ell(d, x, y - 10 * g, 38 * g, 9 * g, (80, 55, 35))       # le creux
    if stage > 1:
        g2 = clamp01(stage - 1)
        for j in range(7):
            leaf(d, x - 38 + j * 12.5, y - 12 + (4 if j % 2 else 0), 10 * g2, LEAFC[j % 4], j)
    if stage > 2:
        g3 = clamp01(stage - 2)
        for j in range(6):
            circ(d, x - 36 + j * 14.5, y - 13 - 2 * (j % 2), 9 * g3, (95, 170, 85) if j % 2 else (80, 150, 75))


def moss_bits(d, n, x0=NESTX, y0=NESTY - 4):
    for j in range(n):
        circ(d, x0 - 24 + j * 15, y0 - (3 if j % 2 else 0), 6, (95, 170, 85))


def leaf_bed(d, x, y, g):
    if g <= 0.02:
        return
    rng = random.Random(3)
    for j in range(int(26 * g)):
        leaf(d, x + rng.uniform(-70, 70), y - rng.uniform(0, 34) * (1 - abs(rng.uniform(-1, 1)) * 0.5), 12,
             LEAFC[j % 4], rng.uniform(0, 3))


def leaf_storm(d, t, t0):
    """Les feuilles du lit s'envolent et tourbillonnent (t0 = début du coup de vent)."""
    a = t - t0
    if not (0 <= a <= 3.4):
        return
    rng = random.Random(3)
    for j in range(26):
        x0, y0 = PILE[0] + rng.uniform(-70, 70), PILE[1] - rng.uniform(0, 30)
        sp = rng.uniform(150, 330)
        x = x0 + sp * a + 60 * math.sin(a * 4 + j)
        y = y0 - 140 * math.sin(min(a, 2.5) * 1.3 + j * 0.2) - 30 * a + 40 * math.cos(a * 5 + j)
        if x < 1320:
            leaf(d, x, y, 12, LEAFC[j % 4], a * 6 + j)


def zzz(d, x, y, t):
    for k in range(3):
        u = (t * 0.6 + k / 3) % 1
        d.text((P(x + 30 * u + 8 * k), P(y - 70 * u)), "z", font=font(20 + 14 * u), fill=(90, 60, 140),
               anchor="mm")


def music_notes(d, x, y, t, t0):
    cols = [(255, 120, 170), (120, 170, 255), (255, 200, 60), (170, 120, 240)]
    for k in range(6):
        ts = t0 + k * 0.55
        u = ((t - ts) % 3.3) / 3.3
        if t < ts:
            continue
        nx = x + (k % 2 * 2 - 1) * (30 + 90 * u) + 15 * math.sin(u * 8 + k)
        ny = y - 30 - 190 * u
        c = cols[k % 4]
        ell(d, nx, ny, 9, 7, c)
        d.line([P(nx + 8), P(ny), P(nx + 8), P(ny - 30)], fill=c, width=P(4))
        d.line([P(nx + 8), P(ny - 30), P(nx + 20), P(ny - 22)], fill=c, width=P(4))


# ---------------------------------------------------------------- l'invitée : Tilly le petit rouge-gorge
RB, RBD = (150, 115, 90), (115, 85, 65)
RBR, RBRL = (240, 110, 60), (255, 150, 90)
RCR = (250, 238, 220)


def robin(d, x, fy, t, mood="smile", talk=0.0, flap=0.0, k=1.0, shiver=0.0, fly=False):
    """Tilly le petit rouge-gorge (de face). (x, fy) = pieds. Renvoie le haut de la tête."""
    x += shiver * 3 * math.sin(t * 40)
    by = fy - 34 * k
    wa = math.sin(t * 22) if fly else math.sin(t * 6) * flap
    # queue
    d.polygon([(P(x - 8 * k), P(by + 14 * k)), (P(x + 8 * k), P(by + 14 * k)), (P(x + 4 * k), P(by + 40 * k)),
               (P(x - 14 * k), P(by + 36 * k))], fill=RBD)
    # ailes
    for sx in (-1, 1):
        if fly:
            ell(d, x + sx * 36 * k, by - 6 * k - 18 * k * wa, 22 * k, 12 * k, RBD)
            ell(d, x + sx * 38 * k, by - 8 * k - 18 * k * wa, 18 * k, 9 * k, RB)
        else:
            ell(d, x + sx * 26 * k, by + 2 * k - 8 * k * max(0, wa), 12 * k, 20 * k, RBD)
    # pattes
    if not fly:
        for sx in (-1, 1):
            d.line([P(x + sx * 8 * k), P(by + 26 * k), P(x + sx * 8 * k), P(fy)], fill=(200, 130, 80), width=max(1, P(3 * k)))
            d.line([P(x + sx * 8 * k - 6 * k), P(fy), P(x + sx * 8 * k + 6 * k), P(fy)], fill=(200, 130, 80),
                   width=max(1, P(3 * k)))
    ell(d, x, by, 28 * k, 30 * k, RBD)
    ell(d, x, by - 1 * k, 26 * k, 28 * k, RB)
    ell(d, x, by + 4 * k, 20 * k, 21 * k, RBR)                  # le ventre rouge-orangé
    ell(d, x - 5 * k, by - 2 * k, 7 * k, 8 * k, RBRL)
    ell(d, x, by + 22 * k, 14 * k, 7 * k, RCR)
    hx, hy = x, by - 36 * k
    for j, (dx, dy) in enumerate([(-6, -26), (0, -30), (6, -26)]):   # petite houppette
        ell(d, hx + dx * k, hy + dy * k, 3 * k, 7 * k, RBD)
    circ(d, hx, hy, 23 * k, RBD)
    circ(d, hx, hy - 1 * k, 21 * k, RB)
    ell(d, hx, hy + 9 * k, 16 * k, 11 * k, RBR)
    eyes(d, hx, hy - 5 * k, 9 * k, 5 * k, mood, t, 0.7)
    op = 4 * k * talk
    d.polygon([(P(hx - 5 * k), P(hy + 2 * k)), (P(hx + 5 * k), P(hy + 2 * k)), (P(hx), P(hy + 10 * k + op))],
              fill=(255, 190, 60))
    if op > 0.5:
        d.polygon([(P(hx - 4 * k), P(hy + 3 * k + op)), (P(hx + 4 * k), P(hy + 3 * k + op)), (P(hx), P(hy + 12 * k + op))],
                  fill=(230, 160, 40))
    circ(d, hx - 15 * k, hy + 6 * k, 4 * k, (255, 160, 180))
    circ(d, hx + 15 * k, hy + 6 * k, 4 * k, (255, 160, 180))
    if mood == "sad":
        for sx in (-1, 1):
            d.line([P(hx + sx * 13 * k), P(hy - 16 * k), P(hx + sx * 5 * k), P(hy - 13 * k)], fill=INK, width=P(3))
    return hx, hy - 34 * k


# ---------------------------------------------------------------- états des personnages
def ball_state(t):
    """Position du ballon rouge, rotation."""
    rest = (205, 628)
    hits = [(5.0, (330, 600), (NX0, 440)), (6.4, (NX0, 440), (LX0 + 52, 470)),
            (7.8, (LX0 + 52, 470), (NX0, 440))]
    if t < 5.0:
        return (360, 628), 0.0
    for t0, a, b in hits:
        if t0 <= t < t0 + 1.4:
            g = (t - t0) / 1.4
            return (lerp(a[0], b[0], g), lerp(a[1], b[1], g) - 190 * math.sin(math.pi * g)), t * 5
    if t < 9.6:
        return (NX0, 440), 0.0
    if t < 10.6:                                         # trop fort ! dans le chêne
        g = (t - 9.6) / 1.0
        return (lerp(NX0, 780, g), lerp(430, 250, g) - 150 * math.sin(math.pi * g)), t * 8
    if t < 11.4:
        g = (t - 10.6) / 0.8
        return (lerp(780, 640, g), lerp(250, 625, g * g)), t * 8
    if t < 13.4:
        g = ease((t - 11.4) / 2.0)
        x = lerp(640, rest[0], g)
        return (x, 625 - 40 * abs(math.sin(g * math.pi * 2)) * (1 - g)), -x / 25
    return rest, -rest[0] / 25


def acorn_state(t, ntop):
    """Le gland : tombe, rebondit, se pose sur la tête de Nuno (chapeau), puis glisse."""
    if t < 10.8:
        return None
    if t < 11.4:
        g = (t - 10.8) / 0.6
        return 730, lerp(280, 640, g * g)
    if t < 12.1:
        g = (t - 11.4) / 0.7
        tx, ty = ntop[0], ntop[1] + 6
        return lerp(730, tx, g), lerp(640, ty, g) - 160 * math.sin(math.pi * g)
    if t < 20.4:
        return ntop[0], ntop[1] + 6
    if t < 21.2:
        g = (t - 20.4) / 0.8
        return ntop[0] + 60 * g, lerp(ntop[1] + 6, 650, g * g) - 40 * math.sin(math.pi * g)
    return 560, 650


def nuno_state(t):
    """nx, gy, mood, lean, run, carry ('branch' / 'twigs' / None), fallen"""
    nx, gy, mood, lean, run, carry, fallen = NX0, GY, "happy", 0.0, 0.0, None, False
    if t < 5.0:
        if 0.6 < t < 4.6:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.0)) * 30
    elif t < 9.4:                                        # coups de tête
        for th in (6.4, 7.8 + 1.4):
            if th - 0.35 < t < th + 0.25:
                gy -= 50 * math.sin(math.pi * (t - th + 0.35) / 0.6)
    elif t < 10.0:                                       # Boing ! le gros coup de tête
        g = (t - 9.4) / 0.6
        gy -= 90 * math.sin(math.pi * g)
    elif t < 12.1:
        mood = "happy" if t < 10.8 else "oops"
    elif t < 13.4:
        mood = "dizzy"
    elif t < 21.2:
        mood = "happy"
        if 20.4 < t < 21.2:
            lean = 10 * math.sin(t * 30)
    elif t < 27.0:
        mood = "happy" if t < 25 else "smile"
    elif t < 50.8:
        mood = "smile" if t < 40 else "sad"
    elif t < 52.4:
        mood = "happy"
        gy -= bounce(t, 7, 10)
    elif t < 53.8:                                       # il court à gauche vers la grosse branche
        nx, mood, run = lerp(NX0, 150, ease((t - 52.4) / 1.4)), "happy", t
    elif t < 58.4:                                       # il la tire jusqu'au chêne
        nx, mood, run, carry = lerp(150, 520, ease((t - 53.8) / 4.6)), "strain", t * 0.6, "drag"
    elif t < 59.6:
        nx, mood, carry = 520, "happy", "drag"
    elif t < 60.2:                                       # il la soulève... ça vacille
        nx, mood, carry = 520, "strain", "lift"
        lean = 22 * math.sin((t - 59.6) * 18)
    elif t < 60.6:                                       # boum, en arrière !
        g = (t - 60.2) / 0.4
        nx, mood, fallen = 520, "oops", True
        gy = GY - 60 * math.sin(math.pi * g)
    elif t < 66.8:
        nx, mood, fallen = 520, "dizzy" if t < 63 else "happy", True
        gy = GY + 18
    elif t < 68.0:                                       # il sort de sous la branche
        g = ease((t - 66.8) / 1.2)
        nx, mood, run = lerp(520, 470, g), "happy", t
        gy = GY + 18 * (1 - g) - 30 * math.sin(math.pi * g)
    elif t < 100.6:
        nx = 470
        mood = "smile"
        if 81.5 < t < 94.0:
            mood = "happy"                                # Flutter dort sur sa corne
        if 94.0 < t < 98.0:
            mood = "oops"
        if 98.0 < t:
            mood = "happy"
    elif t < 106.6:
        nx, mood = 470, "happy"
        if t < 102.2:
            gy -= bounce(t, 7, 10)
    elif t < 108.0:                                      # il va chercher de petites brindilles
        nx, mood, run = lerp(470, 530, ease((t - 106.6) / 1.4)), "happy", t
        carry = "twigs" if t > 107.6 else None
    elif t < 111.2:
        nx, mood, run, carry = lerp(530, STUMPX - 60, ease((t - 108.0) / 3.2)), "happy", t, "twigs"
    elif t < 111.8:                                      # hop ! sur la souche
        g = (t - 111.2) / 0.6
        nx, carry = lerp(STUMPX - 60, STUMPX, g), "twigs"
        gy = lerp(GY, STUMPY + 4, g) - 70 * math.sin(math.pi * g)
    elif t < 113.0:
        nx, gy, carry, mood = STUMPX, STUMPY + 4, "twigs" if t < 112.4 else None, "happy"
        lean = 8
    elif t < 113.6:                                      # il redescend
        g = (t - 113.0) / 0.6
        nx = lerp(STUMPX, 500, g)
        gy = lerp(STUMPY + 4, GY, g) - 60 * math.sin(math.pi * g)
    elif t < 136.6:
        nx, mood = 500, "happy" if t > 120 else "smile"
        if t > 126.0:
            mood = "happy"
    else:
        nx, mood = 500, "happy"
        if t < 141.0:
            gy -= bounce(t, 6, 18)
        lean = 8 * math.sin(t * 3)
    return nx, gy, mood, lean, run, carry, fallen


def lulu_state(t):
    """lx, gy, mood, lift, walk, wool_leaves (0..1)"""
    lx, gy, mood, lift, walk, wl = LX0, GY, "happy", 0.0, 0.0, 0.0
    if t < 5.0:
        lift = bounce(t + 0.5, 3, 8)
    elif t < 9.6:
        for th in (5.0, 7.8):
            if th - 0.3 < t < th + 0.3:
                lift = 30 * math.sin(math.pi * (t - th + 0.3) / 0.6)
    elif t < 12.4:
        mood = "oops" if t > 10.4 else "happy"
    elif t < 27.0:
        mood = "happy"
    elif t < 50.0:
        mood = "smile" if t < 40 else "sad"
    elif t < 60.2:
        mood = "smile"
    elif t < 64.0:
        mood = "oops"
    elif t < 84.4:
        mood = "happy" if t < 68.6 else "smile"
        if 80.4 < t < 84.4:
            mood = "happy"
    elif t < 86.6:                                       # elle va au pied du chêne
        lx, walk, mood = lerp(LX0, 620, ease((t - 84.4) / 2.2)), t, "happy"
    elif t < 89.6:                                       # elle pousse les feuilles en tas
        lx, mood = 620 + 12 * math.sin(t * 5), "happy"
        walk = t
    elif t < 93.8:
        lx, mood = 620, "happy"
    elif t < 96.4:
        lx, mood = 620, "oops"
    elif t < 102.2:
        lx, mood = 620, "happy"
        wl = 1.0
    elif t < 104.0:
        lx, walk, mood, wl = lerp(620, 260, ease((t - 102.2) / 1.8)), t, "happy", 1.0
    elif t < 113.0:
        lx, mood, wl = 260, "happy", 1.0
    elif t < 114.6:                                      # sous la branche, près du nid
        lx, walk, mood, wl = lerp(260, 760, ease((t - 113.0) / 1.6)), t, "happy", 1.0
    elif t < 119.0:
        lx, mood = 760, "closed" if 117.8 < t < 119.0 else "happy"
        wl = 1.0 - clamp01((t - 115.0) / 3.6)
    elif t < 121.0:
        lx, walk, mood = lerp(760, 300, ease((t - 119.0) / 2.0)), t, "happy"
    else:
        lx, mood = 300, "happy"
        if 136.6 < t < 141.5:
            lift = bounce(t + 0.3, 6, 16)
    return lx, gy, mood, lift, walk, wl


def tilly_state(t, ltop):
    """x, feet_y, mood, flap, fly, shiver, carrying ('twigs'/'leaf'/None) — ou None."""
    if t < 25.2:
        return None
    px, py = PERCH
    mood, flap, fly, shiv, carry = "sad", 0.0, False, 0.0, None
    x, y = px, py
    if t < 27.2:                                         # elle arrive en volant, toute triste
        g = ease((t - 25.2) / 2.0)
        x, y, fly = lerp(1350, px, g), lerp(180, py, g) - 60 * math.sin(math.pi * g), g < 0.97
    elif t < 36.4:
        mood, shiv = "sad", 1.0 if t < 32 else 0.0
    elif t < 41.0:
        mood = "smile"
    elif t < 50.8:
        mood, shiv = "sad", 1.0 if 45.0 < t < 48 else 0.0
    elif t < 60.2:
        mood = "smile" if t > 51.6 else "sad"
    elif t < 68.0:
        mood = "oops" if t < 62.0 else "happy"
        flap = 1.0 if 65.0 < t < 66.4 else 0.0
    elif t < 90.6:
        mood = "smile" if t < 81 else "happy"
    elif t < 92.0:                                       # elle descend sur le lit de feuilles
        g = ease((t - 90.6) / 1.4)
        x, y, fly = lerp(px, PILE[0], g), lerp(py, PILE[1] - 34, g) - 50 * math.sin(math.pi * g), True
    elif t < 94.0:
        x, y, mood = PILE[0], PILE[1] - 34, "happy"
    elif t < 96.4:                                       # le vent l'emporte...
        g = (t - 94.0) / 2.4
        x = PILE[0] + 220 * math.sin(g * math.pi * 1.5) * (1 - g) + lerp(0, ltop[0] - PILE[0], ease(g))
        y = PILE[1] - 34 - 260 * math.sin(math.pi * g) + lerp(0, ltop[1] + 8 - PILE[1] + 34, ease(g))
        mood, fly = "dizzy", True
    elif t < 102.6:                                      # ... et la pose sur la tête de Lulu !
        x, y, mood = ltop[0], ltop[1] + 8, "dizzy" if t < 97.6 else "happy"
    elif t < 104.2:                                      # elle remonte sur la branche
        g = ease((t - 102.6) / 1.6)
        x, y, fly = lerp(ltop[0], px, g), lerp(ltop[1] + 8, py, g) - 60 * math.sin(math.pi * g), True
        mood = "happy"
    elif t < 112.2:
        mood = "happy"
    elif t < 113.4:                                      # elle prend les brindilles de Nuno
        g = (t - 112.2) / 1.2
        tgt = (STUMPX + 10, 470)
        if g < 0.4:
            gg = ease(g / 0.4)
            x, y = lerp(px, tgt[0], gg), lerp(py, tgt[1], gg)
        else:
            gg = ease((g - 0.4) / 0.6)
            x, y, carry = lerp(tgt[0], NESTX, gg), lerp(tgt[1], NESTY - 14, gg) - 40 * math.sin(math.pi * gg), "twigs"
        fly, mood = True, "happy"
    elif t < 115.0:
        x, y, mood = NESTX - 50, NESTY - 6, "happy"
        flap = 1.0
    elif t < 119.0:                                      # aller-retour : les feuilles dans la laine de Lulu
        g = ((t - 115.0) % 2.0) / 2.0
        wool = (ltop[0] - 60, ltop[1] + 60)
        fly, mood = True, "happy"
        if g < 0.5:
            gg = ease(g / 0.5)
            x, y = lerp(NESTX - 40, wool[0], gg), lerp(NESTY - 10, wool[1], gg) - 40 * math.sin(math.pi * gg)
        else:
            gg = ease((g - 0.5) / 0.5)
            x, y, carry = lerp(wool[0], NESTX - 40, gg), lerp(wool[1], NESTY - 10, gg) - 40 * math.sin(math.pi * gg), "leaf"
    elif t < 126.4:
        x, y, mood = NESTX - 60, NESTY - 4, "happy"
        flap = 1.0 if 122.4 < t < 124.0 else 0.0
    elif t < 127.4:                                      # elle s'installe dans son nid
        g = ease((t - 126.4) / 1.0)
        x, y = lerp(NESTX - 60, NESTX, g), lerp(NESTY - 4, NESTY - 6, g) - 40 * math.sin(math.pi * g)
        fly = g < 0.95
        mood = "happy"
    else:
        x, y = NESTX, NESTY - 6
        mood = "closed" if 128.0 < t < 130.6 else "happy"
        if t > 145.8:
            flap = 1.0
    return x, y, mood, flap, fly, shiv, carry


def flutter_state(t, ntop):
    """position (ou None), vitesse des ailes, porte de la mousse ?"""
    hover = (600 + 40 * math.sin(t * 1.2), 300 + 15 * math.sin(t * 2.6))
    sp, moss_c = 14, False
    if t < 21.0:
        return None, sp, False
    if t < 23.4:
        g = ease((t - 21.0) / 2.4)
        p = (lerp(-60, hover[0], g), lerp(200, hover[1], g) + 30 * math.sin(g * 7))
    elif t < 69.8:
        p = hover
    elif t < 80.4:                                       # allers-retours mousse ↔ nid, de plus en plus lents
        legs = [69.8, 72.2, 74.8, 77.6, 80.4]
        i = max(j for j in range(4) if legs[j] <= t)
        g = (t - legs[i]) / (legs[i + 1] - legs[i])
        a, b = (MOSS[0], MOSS[1] - 50), (NESTX, NESTY - 40)
        if g < 0.5:
            gg = ease(g / 0.5)
            p = (lerp(hover[0] if i == 0 else b[0], a[0], gg), lerp(hover[1] if i == 0 else b[1], a[1], gg)
                 - 50 * math.sin(math.pi * gg))
        else:
            gg = ease((g - 0.5) / 0.5)
            p = (lerp(a[0], b[0], gg), lerp(a[1], b[1], gg) - 70 * math.sin(math.pi * gg))
            moss_c = True
        sp = 14 - 2.5 * i
    elif t < 81.4:                                       # elle descend, fatiguée, sur la corne de Nuno
        g = ease(t - 80.4)
        tgt = (ntop[0] + 30, ntop[1] + 2)
        p = (lerp(NESTX, tgt[0], g), lerp(NESTY - 40, tgt[1], g))
        sp = 5
    elif t < 94.0:
        p, sp = (ntop[0] + 30, ntop[1] + 2), 1.2
    elif t < 95.4:                                       # réveillée par le vent !
        g = ease((t - 94.0) / 1.4)
        p = (lerp(ntop[0] + 30, hover[0], g), lerp(ntop[1] + 2, hover[1], g) - 50 * math.sin(math.pi * g))
        sp = 20
    elif t < 119.6:
        p = hover
    elif t < 122.4:                                      # la dernière mousse, avec un grand sourire
        g = (t - 119.6) / 2.8
        a, b = (MOSS[0], MOSS[1] - 50), (NESTX + 20, NESTY - 40)
        if g < 0.5:
            gg = ease(g / 0.5)
            p = (lerp(hover[0], a[0], gg), lerp(hover[1], a[1], gg) - 40 * math.sin(math.pi * gg))
        else:
            gg = ease((g - 0.5) / 0.5)
            p = (lerp(a[0], b[0], gg), lerp(a[1], b[1], gg) - 70 * math.sin(math.pi * gg))
            moss_c = True
    elif t < 124.0:
        g = ease((t - 122.4) / 1.6)
        p = (lerp(NESTX + 20, 960, g), lerp(NESTY - 40, 300, g))
    elif t < 137.0:
        p = (960 + 30 * math.sin(t * 1.4), 300 + 12 * math.sin(t * 2.6))
    else:                                                # danse en huit sous la neige
        a = (t - 137.0) * 1.3
        g = ease((t - 137.0) / 1.5)
        p = (lerp(960, 640 + 220 * math.sin(a), g), lerp(300, 290 + 50 * math.sin(2 * a), g))
    return p, sp, moss_c


def nest_stage(t):
    if t < 112.6:
        return 0.0
    if t < 114.0:
        return ease((t - 112.6) / 1.2)
    if t < 115.0:
        return 1.0
    if t < 119.0:
        return 1 + clamp01((t - 115.0) / 4.0)
    if t < 122.2:
        return 2.0
    return 2 + ease((t - 122.2) / 1.0)


def scene(t, with_sun=True):
    img, du = background(t)
    d = ImageDraw.Draw(img)
    gust = 1.0 if 93.6 < t < 97.4 else 0.0
    falling_leaves(d, t, 7, gust)

    # ---------------- le nid (ou les petits bouts de mousse de Flutter)
    if 72.0 < t < 94.4:
        moss_bits(d, min(4, 1 + int((t - 72.0) / 2.6)))
    elif 94.4 <= t < 95.4:
        g = t - 94.4
        moss_bits(d, 4, NESTX + 300 * g, NESTY - 4 - 80 * g)
    st = nest_stage(t)

    # ---------------- la grosse branche (au sol / traînée)
    nst = nuno_state(t)
    nx, ngy, nmood, nlean, nrun, ncarry, nfallen = nst
    if t < 53.8:
        big_branch(d, 145, 612, 0.0, 0.9)
    elif t >= 60.4:
        big_branch(d, 520, 640, 0.05, 1.0)               # elle reste là, dans l'herbe

    # ---------------- le lit de feuilles
    if 86.6 < t < 94.0:
        leaf_bed(d, PILE[0], PILE[1], ease((t - 86.6) / 3.0))

    # ---------------- le ballon rouge
    bpos, brot = ball_state(t)
    if not (9.6 < t < 11.4):
        ball(d, bpos[0], bpos[1], brot)

    # ---------------- Lulu
    lx, lgy, lmood, llift, lwalk, lwl = lulu_state(t)
    ltop = lamb(d, lx, lgy - (bounce(t, 9, 5) if lwalk else 0), t, lmood, talking("lulu", t), False, llift,
                lwalk, 0.0)
    if lwl > 0.02:                                       # des feuilles prises dans sa laine
        for j, (dx, dy) in enumerate([(-30, -10), (-8, -24), (14, -6), (-44, 8), (6, 12)]):
            if j < int(lwl * 5 + 0.99):
                leaf(d, lx + dx, lgy - 80 - llift + dy, 11, LEAFC[j % 4], j)

    # ---------------- Nuno
    if nfallen and t >= 60.4:
        ntop = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, 0.0)
        big_branch(d, nx + 10, ngy - 150, -0.2, 0.9)     # la branche lui est tombée dessus
        if t < 63.0:
            dizzy_stars(d, ntop[0], ntop[1] + 10, t)
    else:
        ntop = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    mx, my = ntop[0], ntop[1] + 96                       # la bouche de Nuno
    if ncarry == "drag":
        big_branch(d, mx - 110, my + 90, 0.35, 0.9)
    elif ncarry == "lift":
        big_branch(d, mx + nlean, my - 20, nlean / 60, 1.0)
    elif ncarry == "twigs":
        twig_bundle(d, mx, my + 4)
    if t >= 9.6 and t < 11.4:
        ball(d, bpos[0], bpos[1], brot)
    ac = acorn_state(t, ntop)
    if ac:
        acorn(d, ac[0], ac[1], 1.4)
    if 11.9 < t < 13.4:
        dizzy_stars(d, ntop[0], ntop[1] + 10, t)

    # ---------------- le nid + Tilly
    nest(d, NESTX, NESTY, st, t)
    ts = tilly_state(t, ltop)
    ttop = None
    if ts:
        tx, ty, tmood, tflap, tfly, tshiv, tcarry = ts
        in_nest = t >= 127.4
        ttop = robin(d, tx, ty, t, tmood, talking("tilly", t), tflap, 1.0, tshiv, tfly)
        if in_nest:                                      # le bord du nid devant elle
            ell(d, NESTX, NESTY + 2, 50, 14, (140, 98, 60))
            for j in range(6):
                circ(d, NESTX - 36 + j * 14.5, NESTY - 6 - 2 * (j % 2), 9, (95, 170, 85) if j % 2 else (80, 150, 75))
        if tcarry == "twigs":
            twig_bundle(d, tx, ty - 26, 0.7)
        elif tcarry == "leaf":
            leaf(d, tx, ty - 24, 12, (240, 155, 40), t)
        if 136.8 < t < 146.0:
            music_notes(d, ttop[0], ttop[1] + 20, t, 137.4)

    # ---------------- Flutter
    fp, fsp, fmoss = flutter_state(t, ntop)
    ftop = None
    if fp:
        ftop = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True, talking("flutter", t), fsp)
        if fmoss:
            circ(d, fp[0], fp[1] + 30, 7, (95, 170, 85))
        if 81.4 < t < 94.0:
            zzz(d, fp[0] + 30, fp[1] - 50, t)

    # ---------------- effets
    if 93.6 < t < 97.4:
        wind_puffs(d, 250, 470, 1250, t, 93.6, 5, 1.0)
        leaf_storm(d, t, 94.0)
    if 100.8 < t < 102.4:                                # la bonne idée de Nuno
        splash_stars(d, ntop[0], ntop[1] - 10, (t - 100.8) / 1.6, 8, 30)
    if 106.7 < t < 108.2:
        splash_stars(d, ltop[0], ltop[1] - 10, (t - 106.7) / 1.5, 8, 30)
    if 122.4 < t < 124.0:
        splash_stars(d, NESTX, NESTY - 20, (t - 122.4) / 1.6, 10, 50)
    if t > 132.0:
        snow(d, t, 132.0)
    if t > 141.0:
        confetti(d, t, 141.0, 30)

    ANCHORS["nuno"] = ntop
    ANCHORS["lulu"] = ltop
    if ttop:
        ANCHORS["tilly"] = ttop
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
