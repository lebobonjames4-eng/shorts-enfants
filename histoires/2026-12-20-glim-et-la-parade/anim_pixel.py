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





# ---------------------------------------------------------------- monde : le champ de lavande, une nuit d'été
RAINB = [(255, 110, 120), (255, 170, 70), (255, 225, 80), (120, 210, 110), (100, 170, 250)]
LAV, LAVD, LAVL = (150, 110, 205), (115, 80, 170), (190, 150, 235)
STEM = (70, 130, 80)
WOOD, WOODD = (150, 105, 72), (112, 78, 55)
GLOWC = (255, 240, 140)
MOON = (1090, 125)
STX = 600                                   # la vieille souche de Glim
LAVX = 1110                                 # le gros buisson de lavande
NH, N2, NS = 360, 430, 630                  # places de Nuno
LH = 830                                    # place de Lulu (tournée vers la gauche)
GK = 1.3                                    # taille de Glim
SEAT = (STX, GY - 100 - int(64 * GK))       # Glim assis sur la souche
LB = (LH + 4, GY - 168)                     # Glim dans la laine de Lulu
CENTER = (640, 290)                         # Glim au milieu du cœur de lucioles
BUCKET0 = (250, GY - 14)
BUCKET1 = (535, GY - 14)


def night(t):
    return clamp01((t - 2.0) / 34.0)


def sky(d, t):
    u = night(t)
    top = lerpc((95, 95, 175), (24, 30, 78), u)
    bot = lerpc((245, 165, 175), (72, 72, 145), u)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


def stars(d, t):
    u = night(t)
    for i in range(46):
        r = random.Random(300 + i)
        x, y = r.uniform(10, 1270), r.uniform(10, 440)
        if u < r.uniform(0.15, 0.9):
            continue
        tw = 0.6 + 0.4 * math.sin(t * r.uniform(1.5, 3.0) + i)
        if i % 5 == 0:
            star(d, x, y, 7 * tw + 2, 0.2, (255, 250, 210))
        else:
            circ(d, x, y, 3 + 2 * tw, (255, 250, 225))


def moon(d, t):
    cx, cy = MOON[0], MOON[1] + 40 * (1 - ease(t / 30.0))
    circ(d, cx, cy, 58, (250, 240, 190))
    circ(d, cx, cy, 52, (255, 248, 210))
    circ(d, cx + 22, cy - 22, 9, (240, 230, 185))
    circ(d, cx - 26, cy + 24, 6, (240, 230, 185))
    for sx in (-1, 1):
        d.arc([P(cx + sx * 16 - 8), P(cy - 14), P(cx + sx * 16 + 8), P(cy - 2)], 200, 340, fill=(120, 100, 80),
              width=P(4))
    d.arc([P(cx - 14), P(cy), P(cx + 14), P(cy + 18)], 20, 160, fill=(120, 100, 80), width=P(4))
    circ(d, cx - 28, cy + 8, 7, (255, 200, 180))
    circ(d, cx + 28, cy + 8, 7, (255, 200, 180))
    return cx, cy


def pine(d, x, y, h, col=(40, 85, 85)):
    d.rectangle([P(x - 6), P(y - 14), P(x + 6), P(y)], fill=(80, 60, 50))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (60, 110, 105), k * 0.25))


@lru_cache(None)
def make_land():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, (col, base) in enumerate([((95, 85, 150), 575), ((115, 100, 165), 590)]):
        peaks = [(120, 340), (470, 320), (780, 350), (1060, 330), (1290, 350)] if row == 0 else \
                [(300, 440), (640, 420), (930, 430), (1200, 425)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.3
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(205, 205, 235))
    for cx, cy, rx, ry, c in [(300, 606, 360, 40, (55, 105, 90)), (800, 604, 380, 44, (60, 112, 95)),
                              (1180, 606, 300, 40, (55, 105, 90))]:
        ell(d, cx, cy, rx, ry, c)
    # la grange rouge de Lulu, au loin (fenêtre allumée)
    bx, by = 420, 596
    d.rectangle([P(bx - 46), P(by - 56), P(bx + 46), P(by)], fill=(165, 60, 65))
    d.polygon([(P(bx - 56), P(by - 52)), (P(bx + 56), P(by - 52)), (P(bx), P(by - 96))], fill=(100, 50, 65))
    d.rectangle([P(bx - 12), P(by - 40), P(bx + 12), P(by - 20)], fill=(255, 220, 120))
    for x, hh in [(60, 110), (250, 90), (300, 120), (960, 90), (1010, 115), (1240, 100)]:
        pine(d, x, 600, hh)
    # le sol de la prairie, le soir
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=(52, 100, 82))
    for i in range(4):
        d.rectangle([0, P(616 + i * 24), int(W * S), int(H * S)], fill=lerpc((52, 100, 82), (66, 122, 92), (i + 1) / 4))
    # les rangées de lavande
    for row, (yy, sp) in enumerate([(612, 34), (624, 40)]):
        for k in range(int(1280 / sp) + 2):
            x = k * sp + (row * 17)
            if 20 < x < 260 and row == 1:
                continue
            for j in range(3):
                circ(d, x + (j - 1) * 7, yy - 6 - j % 2 * 4, 5, LAVD if (k + j) % 2 else LAV)
    rng = random.Random(19)
    for _ in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(640, 716)
        ell(d, x, y, rng.uniform(8, 16), 3, (75, 135, 98))
    # la petite mare (reflet de la lune)
    ell(d, 130, GY + 32, 118, 28, (40, 70, 120))
    ell(d, 130, GY + 30, 110, 24, (60, 95, 165))
    ell(d, 150, GY + 28, 26, 6, (245, 240, 195))
    for x in (30, 228):
        for k in range(3):
            d.line([P(x + k * 8), P(GY + 18), P(x + k * 8 - 4), P(GY - 30 - k * 8)], fill=STEM, width=P(4))
            ell(d, x + k * 8 - 4, GY - 36 - k * 8, 5, 12, (120, 80, 60))
    # la vieille souche de Glim, avec sa petite porte ronde
    d.polygon([(P(STX - 80), P(GY + 2)), (P(STX - 60), P(GY - 30)), (P(STX - 50), P(GY + 2))], fill=(95, 65, 48))
    d.polygon([(P(STX + 80), P(GY + 2)), (P(STX + 60), P(GY - 30)), (P(STX + 50), P(GY + 2))], fill=(95, 65, 48))
    d.rectangle([P(STX - 62), P(GY - 100), P(STX + 62), P(GY)], fill=(120, 85, 60))
    for k in range(5):
        x = STX - 48 + k * 24
        d.line([P(x), P(GY - 90), P(x), P(GY - 4)], fill=(100, 70, 50), width=P(4))
    ell(d, STX, GY - 100, 62, 15, (190, 150, 100))
    ell(d, STX, GY - 100, 44, 10, (170, 130, 88))
    ell(d, STX, GY - 100, 22, 5, (190, 150, 100))
    circ(d, STX, GY - 34, 27, (170, 125, 80))
    circ(d, STX, GY - 34, 22, (70, 50, 40))
    circ(d, STX + 9, GY - 32, 3, (255, 210, 80))
    # petits champignons
    for x, c in [(STX - 70, (230, 90, 90)), (STX + 74, (240, 200, 90))]:
        d.rectangle([P(x - 3), P(GY - 14), P(x + 3), P(GY)], fill=(240, 230, 215))
        d.pieslice([P(x - 12), P(GY - 24), P(x + 12), P(GY - 4)], 180, 360, fill=c)
    return img


def lav_bush(d, x, gy, t, shake=0.0):
    """Le gros buisson de lavande (dessiné devant les personnages)."""
    ell(d, x, gy - 14, 112, 34, (48, 98, 72))
    for i in range(11):
        dx = (i - 5) * 20
        hh = 120 + 34 * math.cos(i * 1.7) - abs(i - 5) * 6
        sw = shake * math.sin(t * 30 + i) * 8
        tx, ty = x + dx + sw + (i - 5) * 3, gy - hh
        d.line([P(x + dx * 0.7), P(gy - 10), P(tx), P(ty)], fill=STEM, width=P(5))
        for k in range(5):
            circ(d, lerp(tx, x + dx * 0.7, k * 0.09), ty + k * 10, 8 - k * 0.6, LAVD if (i + k) % 2 else LAV)
        circ(d, tx, ty - 2, 4, LAVL)


def horn_flowers(d, hx, hy):
    """Brins de lavande coincés sur les cornes de Nuno (hy = centre de la tête)."""
    for sx in (-1, 1):
        bx, by = hx + sx * 36, hy - 52
        d.line([P(bx), P(by), P(bx + sx * 10), P(by - 34)], fill=STEM, width=P(4))
        for k in range(4):
            circ(d, bx + sx * (10 - k * 2), by - 34 + k * 7, 6, LAV if k % 2 else LAVD)
        circ(d, bx + sx * 12, by - 38, 4, LAVL)


# ---------------------------------------------------------------- l'invité : Glim la petite luciole
GH, GHD, GFACE = (120, 100, 185), (90, 75, 150), (252, 230, 210)
GBODY = (78, 68, 120)


def firefly(d, x, y, t, mood="smile", talk=0.0, lit=0.0, k=GK, sp=16):
    """Glim, petite luciole (tête violette, visage crème, casquette-feuille verte, ventre-lanterne)."""
    w = 0.3 + 0.7 * abs(math.cos(t * sp))
    for s in (-1, 1):
        ell(d, x + s * (16 + 12 * w) * k, y + 18 * k, (8 + 12 * w) * k, 13 * k, (200, 220, 250))
        ell(d, x + s * (16 + 12 * w) * k, y + 18 * k, (5 + 9 * w) * k, 9 * k, (228, 240, 255))
    ell(d, x, y + 42 * k, 17 * k, 24 * k, GBODY)
    d.line([P(x - 15 * k), P(y + 34 * k), P(x + 15 * k), P(y + 34 * k)], fill=(60, 50, 95), width=P(3 * k))
    tail = lerpc((165, 160, 135), (255, 250, 150), lit)
    ell(d, x, y + 54 * k, 15 * k, 12 * k, tail)
    if lit > 0.3:
        ell(d, x - 4 * k, y + 50 * k, 6 * k, 4 * k, (255, 255, 230))
    for s in (-1, 1):
        d.line([P(x + s * 8 * k), P(y - 18 * k), P(x + s * 18 * k), P(y - 40 * k)], fill=GBODY, width=P(3 * k))
        circ(d, x + s * 18 * k, y - 40 * k, 4 * k, lerpc(GBODY, (255, 240, 120), lit))
    circ(d, x, y, 22 * k, GHD)
    circ(d, x, y - 1 * k, 20 * k, GH)
    ell(d, x, y + 5 * k, 16 * k, 13 * k, GFACE)
    # casquette-feuille
    ell(d, x + 3 * k, y - 18 * k, 15 * k, 6 * k, (90, 175, 85))
    d.line([P(x + 3 * k), P(y - 22 * k), P(x + 9 * k), P(y - 30 * k)], fill=(60, 120, 60), width=P(3 * k))
    eyes(d, x, y + 2 * k, 7 * k, 4.5 * k, mood, t, 3.3)
    mouth(d, x, y + 11 * k, mood, talk, 4.5 * k)
    circ(d, x - 12 * k, y + 8 * k, 3 * k, (255, 160, 180))
    circ(d, x + 12 * k, y + 8 * k, 3 * k, (255, 160, 180))
    return x, y - 46 * k


def mini_fly(d, x, y, t, i):
    """Une petite luciole de la parade."""
    w = 0.3 + 0.7 * abs(math.cos(t * 18 + i))
    for s in (-1, 1):
        ell(d, x + s * 9 * w, y - 4, 6 * w + 1, 4, (225, 238, 255))
    ell(d, x, y, 6, 8, GBODY)
    circ(d, x, y + 6, 6, (255, 250, 150))


def apply_glows(img, glows):
    """Halo de lumière douce : liste de (x, y, r, force 0..1)."""
    if not glows:
        return
    mask = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(mask)
    for x, y, r, a in glows:
        for rr, aa in ((1.0, 0.28), (0.7, 0.5), (0.42, 0.75)):
            v = int(255 * a * aa)
            md.ellipse([P(x - r * rr), P(y - r * rr), P(x + r * rr), P(y + r * rr)], fill=v)
    img.paste(Image.new("RGB", img.size, GLOWC), (0, 0), mask)


def note_glyph(d, x, y, col=(255, 225, 130)):
    ell(d, x, y, 8, 6, col)
    d.line([P(x + 7), P(y), P(x + 7), P(y - 26)], fill=col, width=P(4))
    d.line([P(x + 7), P(y - 26), P(x + 18), P(y - 18)], fill=col, width=P(4))


def bucket(d, x, y, full, tilt=0.0):
    """Le petit seau bleu (y = bas du seau). full : eau avec le reflet de la lune."""
    d.polygon([(P(x - 22 + tilt), P(y - 40)), (P(x + 22 + tilt), P(y - 40)), (P(x + 16), P(y)), (P(x - 16), P(y))],
              fill=(70, 130, 220))
    d.line([P(x - 16), P(y - 14), P(x + 16), P(y - 14)], fill=(50, 100, 190), width=P(3))
    ell(d, x + tilt, y - 40, 22, 6, (40, 80, 160))
    if full:
        ell(d, x + tilt, y - 40, 19, 4.5, (80, 120, 200))
        circ(d, x + tilt + 3, y - 40, 5, (255, 248, 200))
    d.arc([P(x - 22 + tilt), P(y - 64), P(x + 22 + tilt), P(y - 28)], 180, 360, fill=(150, 150, 170), width=P(3))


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


# ---- Nuno
def nuno_state(t):
    """x, gy, mood, lean, run"""
    x, gy, mood, lean, run = NH, GY, "happy", 0.0, 0.0
    if t < 13.0:
        gy = GY - hop(t, 0.9, 0.6, 30) - hop(t, 2.6, 0.6, 30)
        if 3.4 < t < 9.4:
            mood = "smile"
    elif t < 16.6:
        gy = GY - hop(t, 15.4, 0.5, 35) - hop(t, 16.0, 0.5, 35)
    elif t < 18.0:
        x, run = seg(t, 16.6, 18.0, NH, 960), t
    elif t < 19.6:
        x, gy = arc_pos(t, 18.0, 19.6, (960, GY), (LAVX, GY + 15), 330)
        mood = "happy" if t < 19.1 else "oops"
    elif t < 22.0:
        x, gy, mood = LAVX, GY + 15, "dizzy" if t < 21.0 else "oops"
    elif t < 22.4:
        g = (t - 22.0) / 0.4
        x, gy, mood = LAVX, lerp(GY + 15, GY, g) - 40 * math.sin(math.pi * g), "oops"
    elif t < 26.0:
        x = LAVX
        mood = "oops" if t < 23.6 else "happy"
    elif t < 29.0:
        x, run = seg(t, 26.0, 29.0, LAVX, NH), t
    elif t < 47.6:
        mood = "happy" if t < 44.0 else "smile"
    elif t < 49.0:
        x, run, mood = seg(t, 47.6, 49.0, NH, N2), t, "smile"
    elif t < 63.4:
        x = N2
        gy = GY - hop(t, 49.5, 0.4, 16)
        mood = "smile"
        if 56.0 < t < 62.0:
            mood = "sad"
        elif t > 62.0:
            mood = "happy"
    elif t < 64.8:
        x, run = seg(t, 63.4, 64.8, N2, 300), t
    elif t < 66.6:
        x = 300
        lean = -24 * math.sin(math.pi * clamp01((t - 64.9) / 1.5))
    elif t < 69.4:
        x, run, mood = seg(t, 66.6, 69.4, 300, N2), t * 0.6, "smile"
    elif t < 71.6:
        x = N2
    elif t < 72.4:
        x, gy = N2, GY - hop(t, 71.9, 0.6, 40)
    elif t < 78.2:
        x = N2
        mood = "oops" if t < 78.0 else "happy"
        if 72.4 < t < 76.0:
            lean = 10 * math.sin(t * 18) * clamp01(76.0 - t)
    elif t < 79.8:
        x, run = seg(t, 78.2, 79.8, N2, NH), t
    elif t < 108.6:
        mood = "smile"
        if 86.8 < t < 92.0:
            mood = "happy"
        elif 92.0 < t < 93.4:
            mood = "oops"
        elif 96.0 < t < 102.0:
            mood = "closed"
        elif 106.8 < t:
            mood = "happy"
    elif t < 110.4:
        x, run, mood = seg(t, 108.6, 110.4, NH, NS), t * 0.5, "smile"
    elif t < 116.6:
        x, mood = NS, "smile"
        lean = 14 * clamp01((t - 110.4) / 0.6)
        if 112.6 < t < 114.8:
            mood, lean = "oops", 14 + 3 * math.sin(t * 20)
        elif 114.8 < t < 116.0:
            mood, lean = "strain", lerp(14, -16, ease((t - 114.8) / 1.0))
        elif t >= 116.0:
            mood, lean = "closed", lerp(26, 0, ease((t - 116.0) / 0.6))
    elif t < 126.0:
        x = NS
        mood = "happy"
    elif t < 127.0:
        x, run = seg(t, 126.0, 127.0, NS, N2), t
    elif t < 131.2:
        x = N2
        lean = 14 * math.sin(t * 7)
        gy = GY - abs(math.sin(t * 3.2)) * 12
    elif t < 140.0:
        x = N2
        gy = GY - hop(t, 132.2, 0.5, 30) - hop(t, 139.6, 0.5, 30)
    else:
        x = N2 - 40
        gy = GY - dance(t, 0.0, 18)
    return x, gy, mood, lean, run


def nuno_wet(t):
    if 71.9 <= t < 79.0:
        return 1.0
    if 79.0 <= t < 82.0:
        return 1 - (t - 79.0) / 3.0
    return 0.0


# ---- Lulu
def lulu_state(t):
    """mood, lift"""
    mood, lift = "happy", 0.0
    if t < 9.0:
        lift = 4 * abs(math.sin(t * 4.2 + 1.5))
    if 9.4 < t < 13.0 or 29.0 < t < 44.0:
        mood = "smile"
    if 19.4 < t < 20.8:
        mood = "oops"
    if 44.0 < t < 62.0:
        mood = "sad" if t > 55.6 else "smile"
    if 64.0 < t < 72.0:
        mood = "smile"
    if 86.6 < t < 88.4:
        mood = "oops"
    if 94.0 < t < 106.6:
        mood = "closed" if t > 96.0 else "smile"
    if 106.6 < t < 108.0:
        mood = "oops"
    if 108.0 < t < 116.0:
        mood = "smile"
    if 116.0 < t < 117.0:
        mood, lift = "oops", hop(t, 116.4, 0.5, 14)
    if t > 140.0:
        lift = dance(t, 0.4, 14)
    return mood, lift


# ---- Glim
def glim_state(t):
    """(x, y, mood, lit, wing_speed) ou None"""
    if t < 43.0:
        return None
    if t < 44.0:
        x, y = arc_pos(t, 43.0, 44.0, (STX, GY - 60), SEAT, 60)
        return x, y, "sad", 0.0, 18
    if t < 82.6:
        x, y = SEAT[0], SEAT[1] + 3 * math.sin(t * 2)
        mood = "sad"
        if 62.0 < t < 69.6 or 77.0 < t:
            mood = "smile"
        elif 69.6 < t < 71.9:
            mood = "happy"
        elif 71.9 < t < 77.0:
            mood = "oops"
        return x, y, mood, 0.0, 4
    if t < 86.6:
        return SEAT[0] + 6 * math.sin(t * 25), SEAT[1], "strain", 0.0, 30
    if t < 88.0:
        x, y = arc_pos(t, 86.6, 88.0, SEAT, LB, 140)
        return x, y, "oops", 0.0, 24
    if t < 116.0:
        mood = "happy"
        if 100.6 < t < 101.4:
            mood = "oops"
        elif t >= 101.4:
            mood = "closed"
        return LB[0], LB[1] + (2 * math.sin(t * 1.5) if t > 101.4 else 0), mood, 0.0, (2 if t > 101.4 else 5)
    if t < 126.0:
        y = LB[1] - hop(t, 116.4, 0.8, 50)
        mood = "oops" if t < 116.8 else "happy"
        lit = 0.0
        if 117.2 < t < 119.2:
            lit = 0.7 if math.sin(t * 22) > 0 else 0.1
        return LB[0], y, mood, lit, 8
    if t < 126.8:
        x, y = arc_pos(t, 126.0, 126.8, LB, SEAT, 90)
        return x, y, "happy", 0.0, 20
    if t < 131.6:
        lit = 0.0
        if t > 128.0:
            lit = (0.15 + 0.35 * clamp01((t - 128.0) / 3.0)) * (1 if math.sin(t * 17) > -0.2 else 0.3)
        return SEAT[0] + 3 * math.sin(t * 9), SEAT[1], "happy", lit, 6
    if t < 145.6:
        lit = 0.5 + 0.5 * ease((t - 131.6) / 1.2)
        y = SEAT[1] - (dance(t, 0.2, 12) if t > 138.0 else hop(t, 132.0, 0.6, 30))
        return SEAT[0], y, "happy", lit, 6
    if t < 148.0:
        x, y = toward(t, 145.6, 148.0, SEAT, CENTER)
        return x, y - 40 * math.sin(math.pi * (t - 145.6) / 2.4), "happy", 1.0, 20
    return CENTER[0], CENTER[1] + 6 * math.sin(t * 2), "happy", 1.0, 16


# ---- Flutter
def HOVER(t):
    return 760 + 40 * math.sin(t * 1.2), 250 + 12 * math.sin(t * 2.6)


FAN = (505, GY - 178)
TICKLE = (STX + 64, GY - 205)
FINALE = (960, 330)


def flutter_state(t):
    """(x, y, wing_speed)"""
    if t < 31.6:
        return None
    if t < 33.2:
        g = (t - 31.6) / 1.6
        a, b = (1340, 140), HOVER(33.2)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16
    if t < 80.4:
        return HOVER(t) + (14,)
    if t < 82.4:
        return toward(t, 80.4, 82.4, HOVER(80.4), FAN) + (16,)
    if t < 86.6:
        return FAN[0], FAN[1] + 3 * math.sin(t * 9), 55
    if t < 92.8:
        return FAN[0] + 10 * math.sin(t * 1.4), FAN[1] - 10 * math.sin(t * 2.1), 14
    if t < 94.4:
        return toward(t, 92.8, 94.4, FAN, HOVER(94.4)) + (14,)
    if t < 126.0:
        return HOVER(t) + (14,)
    if t < 127.0:
        return toward(t, 126.0, 127.0, HOVER(126.0), TICKLE) + (16,)
    if t < 131.6:
        return TICKLE[0] + 8 * math.sin(t * 11), TICKLE[1] + 6 * math.sin(t * 7), 20
    if t < 133.0:
        return toward(t, 131.6, 133.0, TICKLE, HOVER(133.0)) + (14,)
    if t < 145.0:
        return HOVER(t) + (14,)
    if t < 147.0:
        return toward(t, 145.0, 147.0, HOVER(145.0), FINALE) + (14,)
    return FINALE[0] + 24 * math.sin(t * 1.6), FINALE[1] + 12 * math.sin(t * 3.1), 14


# ---- le ballon de Lulu (jongle sur la tête de Nuno)
BALL0 = (952, GY - 25)
LNOSE = (762, GY - 205)


def ball_pos(t, ntop):
    if t < 126.6:
        return BALL0
    head = (ntop[0], ntop[1] - 22)
    if t < 127.0:
        return arc_pos(t, 126.6, 127.0, BALL0, LNOSE, 60)
    if t < 127.6:
        return arc_pos(t, 127.0, 127.6, LNOSE, head, 120)
    if t < 128.6:
        return arc_pos(t, 127.6, 128.6, head, head, 110)
    if t < 129.6:
        return arc_pos(t, 128.6, 129.6, head, head, 110)
    if t < 130.4:
        return arc_pos(t, 129.6, 130.4, head, LNOSE, 120)
    if t < 131.0:
        return arc_pos(t, 130.4, 131.0, LNOSE, BALL0, 50)
    return BALL0


# ---- les lucioles
def ambient_flies(t):
    out = []
    if t < 34.0:
        return out
    for i in range(10):
        if t < 34.0 + i * 0.4:
            continue
        r = random.Random(700 + i)
        bx, by = r.uniform(60, 1220), r.uniform(330, 560)
        x = bx + 50 * math.sin(t * r.uniform(0.3, 0.6) + i)
        y = by + 24 * math.sin(t * r.uniform(0.5, 0.9) + 2 * i)
        on = (t * r.uniform(0.4, 0.7) + r.random()) % 1 < 0.65
        out.append((x, y, on))
    return out


def heart_slot(i, n=16):
    a = 2 * math.pi * i / n
    hx = 16 * math.sin(a) ** 3
    hy = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
    return 640 + 11 * hx, 262 + 11 * hy


def parade(t):
    out = []
    if t < 140.4:
        return out
    for i in range(16):
        hx = -60 + (t - 140.4) * 200 - i * 52
        sx, sy = hx, 300 + 40 * math.sin(hx / 90 + 1.0)
        g = ease((t - 146.6 - i * 0.06) / 3.0)
        if g <= 0 and hx < -40:
            continue
        hs = heart_slot(i)
        x, y = lerp(sx, hs[0], g), lerp(sy, hs[1], g)
        if g >= 1:
            y += 4 * math.sin(t * 3 + i)
        out.append((x, y))
    return out


def dizzy_stars(d, x, y, t):
    for k in range(3):
        a = t * 5 + k * 2.1
        star(d, x + 46 * math.cos(a), y + 12 * math.sin(a), 9, t * 4, (255, 220, 60))


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    stars(d, t)
    mc = moon(d, t)
    apply_glows(img, [(mc[0], mc[1], 120, 0.35 * night(t))])
    d = ImageDraw.Draw(img)
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    tops = {}

    # les lucioles du soir (au loin)
    amb = ambient_flies(t) if t < 141.0 else []
    apply_glows(img, [(x, y, 22, 0.8) for x, y, on in amb if on])
    d = ImageDraw.Draw(img)
    for x, y, on in amb:
        circ(d, x, y, 4, (255, 250, 170) if on else (120, 120, 100))

    nx, ngy, nmood, nlean, nrun = nuno_state(t)
    nhx, nhy = nx + nlean, ngy - 158
    ntop_guess = (nhx, nhy - 72)
    lmood, llift = lulu_state(t)
    gs = glim_state(t)
    on_lulu = gs is not None and 88.0 <= t < 126.0

    # le seau
    bk = None
    if t < 65.0:
        bk = (BUCKET0[0], BUCKET0[1], False, 0.0)
    elif t < 65.4:
        x, y = arc_pos(t, 65.0, 65.4, BUCKET0, (175, GY + 30), 30)
        bk = (x, y, False, 0.0)
    elif t < 66.0:
        bk = (175, GY + 30 + 4 * math.sin(t * 10), True, 0.0)
    elif t < 66.4:
        x, y = toward(t, 66.0, 66.4, (175, GY + 30), (nhx, nhy + 96))
        bk = (x, y, True, 0.0)
    elif t < 77.6:
        full = t < 71.9
        tilt = 10 * math.sin(math.pi * clamp01((t - 71.7) / 0.5)) if 71.7 < t < 72.2 else 0
        bk = (nhx, nhy + 96 - (hop(t, 71.9, 0.6, 40) * 0.2), full, tilt)
    elif t < 78.0:
        x, y = arc_pos(t, 77.6, 78.0, (nhx, nhy + 96), BUCKET1, 30)
        bk = (x, y, False, 0.0)
    else:
        bk = (BUCKET1[0], BUCKET1[1], False, 0.0)
    carried = 66.0 <= t < 77.6

    if bk and not carried:
        bucket(d, bk[0], bk[1], bk[2], bk[3])

    # le ballon par terre
    bp = ball_pos(t, ntop_guess)
    ball_flying = 126.6 <= t < 131.0
    if not ball_flying:
        ball(d, bp[0], bp[1], 0.4)

    # Glim sur la souche (avant les autres)
    glows = []
    if gs and not on_lulu and t < 145.6:
        if gs[3] > 0.02:
            glows.append((gs[0], gs[1] + 54 * GK, 40 + 90 * gs[3], 0.4 + 0.5 * gs[3]))
            apply_glows(img, glows)
            d = ImageDraw.Draw(img)
        tops["glim"] = firefly(d, gs[0], gs[1], t, gs[2], talking("glim", t), gs[3], GK, gs[4])

    # Lulu (tournée vers la gauche)
    tops["lulu"] = flipped(img, LH, lambda dl: lamb(dl, LH, GY, t, lmood, talking("lulu", t), False, llift, 0.0, 0.0))
    d = ImageDraw.Draw(img)
    if on_lulu:
        gx, gyy = gs[0], gs[1] - llift
        if gs[3] > 0.02:
            apply_glows(img, [(gx, gyy + 54 * GK, 40 + 60 * gs[3], 0.5 + 0.4 * gs[3])])
            d = ImageDraw.Draw(img)
        tops["glim"] = firefly(d, gx, gyy, t, gs[2], talking("glim", t), gs[3], GK, gs[4])

    # Nuno
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, nuno_wet(t), nrun)
    if t >= 22.0:
        horn_flowers(d, nhx, nhy)
    if carried:
        bucket(d, bk[0], bk[1], bk[2], bk[3])
    # le gros buisson de lavande (devant)
    shake = 1.0 if 19.6 < t < 22.6 else 0.0
    lav_bush(d, LAVX, GY + 6, t, shake)
    if 19.6 <= t < 22.0:
        tops["nuno"] = (LAVX, GY - 150)

    if ball_flying:
        ball(d, bp[0], bp[1], t * 6)

    fp = flutter_state(t)
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])

    # ---------------- effets
    if 0.6 < t < 1.6:
        splash_stars(d, nx, GY - 10, (t - 0.6) / 1.0, 6, 30)
    if 18.6 < t < 19.6:                                       # tout près de la lune !
        splash_stars(d, nhx, nhy - 40, (t - 18.6) / 1.0, 6, 40)
    if 19.6 < t < 20.8:
        for i in range(10):                                   # pétales de lavande qui volent
            g = (t - 19.6) / 1.2
            a = math.pi + i * math.pi / 9
            circ(d, LAVX + (40 + 120 * g) * math.cos(a), GY - 90 + (30 + 90 * g) * math.sin(a) + 120 * g * g, 6 * (1 - g) + 1,
                 LAV if i % 2 else LAVL)
    if 20.2 < t < 21.6:
        dizzy_stars(d, LAVX, GY - 190, t)
    if 22.0 < t < 23.0:
        splash_stars(d, nhx, nhy - 60, (t - 22.0) / 1.0, 6, 40, LAVL)
    if 31.6 < t < 32.8 and fp:
        splash_stars(d, fp[0], fp[1], (t - 31.6) / 1.2, 6, 26)
    if 43.0 < t < 44.2:
        splash_stars(d, STX, GY - 60, (t - 43.0) / 1.2, 6, 30, (200, 200, 255))
    if 44.0 < t < 56.0 and gs:                                # petites larmes
        for s in (-1, 1):
            u = (t * 1.4 + (0.5 if s > 0 else 0)) % 1
            circ(d, gs[0] + s * 10 * GK, gs[1] + 6 * GK + 26 * u, 3.5, (110, 190, 255))
    if 65.3 < t < 66.2:                                       # le seau plonge dans la mare
        g = (t - 65.3) / 0.9
        for i in range(7):
            a = math.pi + i * math.pi / 6
            circ(d, 175 + (20 + 60 * g) * math.cos(a), GY + 20 + (20 + 50 * g) * math.sin(a) + 60 * g * g, 6 * (1 - g) + 1,
                 (140, 200, 255))
    if 67.6 < t < 69.0 and bk:                                # la lune brille dans le seau
        splash_stars(d, bk[0], bk[1] - 46, (t - 67.6) / 1.4, 5, 24)
    if 71.9 < t < 73.4 and bk:                                # splash : l'eau saute du seau… sur Nuno
        g = (t - 71.9) / 1.5
        for i in range(12):
            a = -math.pi / 2 + (i - 5.5) * 0.28
            r = 30 + 160 * g
            circ(d, bk[0] + r * math.cos(a), bk[1] - 40 + r * math.sin(a) + 260 * g * g, 7 * (1 - g) + 2,
                 (120, 190, 255) if i % 2 else (180, 225, 255))
        if g < 0.6:
            circ(d, bk[0] + 6, bk[1] - 40 - 200 * g, 7, (255, 248, 200))     # le reflet de la lune s'envole
    if 82.6 < t < 87.4 and fp:                                # le vent des ailes de Flutter
        for i in range(5):
            u = (t * 2.2 + i * 0.2) % 1
            y0 = FAN[1] - 40 + i * 20
            x0 = FAN[0] + 30 + 140 * u
            d.line([P(x0), P(y0), P(x0 + 40), P(y0)], fill=(220, 235, 255), width=P(4))
    if 88.0 < t < 89.0:
        splash_stars(d, LB[0], LB[1] + 40, (t - 88.0) / 1.0, 6, 30, (255, 255, 255))
    if 96.0 < t < 102.4:                                      # la chanson de Lulu
        lt = tops["lulu"]
        for i in range(3):
            u = ((t - 96.0) * 0.45 + i / 3) % 1
            note_glyph(d, lt[0] - 30 + 60 * u + 12 * math.sin(u * 8 + i), lt[1] - 10 - 140 * u)
    if 101.6 < t < 116.0 and gs:                              # Zzz
        for i in range(3):
            u = ((t - 101.6) * 0.4 + i / 3) % 1
            d.text((P(gs[0] + 34 + 50 * u), P(gs[1] - 40 - 90 * u)), "z", font=font(24 + 14 * u),
                   fill=(235, 235, 255), anchor="mm")
    if 116.0 < t < 117.4:                                     # atchoum : les pétales s'envolent des cornes
        g = (t - 116.0) / 1.4
        for i in range(10):
            a = -math.pi / 2 + (i - 4.5) * 0.35
            r = 40 + 170 * g
            circ(d, NS + r * math.cos(a) + 60 * g, nhy - 60 + r * math.sin(a) + 120 * g * g, 6 * (1 - g) + 1,
                 LAV if i % 2 else LAVL)
    if 117.2 < t < 118.4 and gs:
        splash_stars(d, LB[0], LB[1] + 60, (t - 117.2) / 1.2, 6, 30)
    if 127.0 < t < 131.6 and gs:                              # Flutter chatouille : petits traits
        for k in range(3):
            a = t * 9 + k * 2.1
            d.line([P(TICKLE[0] - 40 + 10 * math.cos(a)), P(TICKLE[1] + 40 + 10 * math.sin(a)),
                    P(TICKLE[0] - 50 + 16 * math.cos(a)), P(TICKLE[1] + 44 + 16 * math.sin(a))],
                   fill=(255, 230, 150), width=P(3))
    if 127.6 < t < 130.0:
        for tc in (127.6, 128.6, 129.6):
            if tc < t < tc + 0.6:
                splash_stars(d, nhx, nhy - 90, (t - tc) / 0.6, 5, 24)
    if 131.6 < t < 133.4 and gs:                              # la lumière de Glim revient !
        splash_stars(d, gs[0], gs[1] + 54 * GK, (t - 131.6) / 1.8, 12, 90)
    if 132.0 < t < 145.6 and gs:                              # petits rayons
        for k in range(8):
            a = k * math.pi / 4 + t * 0.8
            r0, r1 = 62, 80 + 8 * math.sin(t * 6 + k)
            cy = gs[1] + 54 * GK
            d.line([P(gs[0] + r0 * math.cos(a)), P(cy + r0 * math.sin(a)),
                    P(gs[0] + r1 * math.cos(a)), P(cy + r1 * math.sin(a))], fill=(255, 245, 160), width=P(4))

    # la parade des lucioles et le cœur
    par = parade(t)
    if par:
        apply_glows(img, [(x, y + 6, 30, 0.9) for x, y in par])
        d = ImageDraw.Draw(img)
        for i, (x, y) in enumerate(par):
            mini_fly(d, x, y, t, i)
    if t >= 145.6 and gs:                                     # Glim vole devant la parade
        apply_glows(img, [(gs[0], gs[1] + 54 * GK, 70, 0.8)])
        d = ImageDraw.Draw(img)
        tops["glim"] = firefly(d, gs[0], gs[1], t, gs[2], talking("glim", t), gs[3], GK, gs[4])
    if t > 150.0:
        for i in range(10):
            r = random.Random(i * 13 + 5)
            x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.5 + i)) % 1280
            y = (r.uniform(-100, 400) + (t - 150.0) * r.uniform(40, 70)) % 460 - 20
            star(d, x, y, r.uniform(5, 8), t * 2 + i, RAINB[i % 5])

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "glim", "flutter"):
        if kk in tops:
            ANCHORS[kk] = tops[kk]
    return img, nx, GY, tops["lulu"]


def flipped(img, x, fn):
    """Dessine fn(d) en miroir autour de la verticale x (personnage tourné vers la gauche)."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    top = fn(ImageDraw.Draw(layer))
    layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
    off = int(round(2 * x * S)) - img.size[0]
    img.paste(layer, (off, 0), layer)
    return 2 * x - top[0], top[1]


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
