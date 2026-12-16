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




# ---------------------------------------------------------------- monde : la rivière et le saule, un après-midi d'été
NT, LT, ZT = 430, 230, 860                  # places habituelles de Nuno, Lulu et Ziggy
TUBX = 640                                  # le baquet de Ziggy (eau à bulles)
RIVER0, RIVER1 = 578, 606
WATER, WATERD, WATERL = (90, 175, 235), (70, 150, 215), (175, 225, 250)
RING_C = (640, 380)                         # la grande baguette, quand on souffle
RING_R = 90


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


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def sun(d, t):
    cx, cy = 1130, 105
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 68 * math.cos(a)), P(cy + 68 * math.sin(a)),
                P(cx + 90 * math.cos(a)), P(cy + 90 * math.sin(a))], fill=(255, 205, 60), width=P(8))
    circ(d, cx, cy, 56, (255, 215, 70))
    circ(d, cx, cy, 48, (255, 228, 100))
    circ(d, cx - 16, cy - 8, 5, (90, 60, 40))
    circ(d, cx + 16, cy - 8, 5, (90, 60, 40))
    d.arc([P(cx - 18), P(cy - 2), P(cx + 18), P(cy + 22)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 30, cy + 10, 7, (255, 170, 120))
    circ(d, cx + 30, cy + 10, 7, (255, 170, 120))


WL, WM, WD = (135, 198, 100), (100, 168, 82), (70, 138, 68)


def willow(d, x, y):
    """Le grand saule pleureur au bord de la rivière."""
    d.polygon([(P(x - 18), P(y)), (P(x + 18), P(y)), (P(x + 9), P(y - 210)), (P(x - 9), P(y - 210))],
              fill=(125, 90, 60))
    d.line([P(x), P(y - 190), P(x + 60), P(y - 250)], fill=(125, 90, 60), width=P(10))
    d.line([P(x), P(y - 180), P(x - 50), P(y - 240)], fill=(125, 90, 60), width=P(10))
    blobs = [(-60, -255, 58), (10, -285, 68), (80, -250, 58), (-25, -220, 52), (50, -215, 52)]
    for dx, dy, r in blobs:
        circ(d, x + dx, y + dy, r + 5, WD)
    for dx, dy, r in blobs:
        circ(d, x + dx, y + dy, r, WM)
    for dx, dy, r in [(-50, -270, 20), (20, -300, 24), (85, -262, 18)]:
        circ(d, x + dx, y + dy, r, WL)
    for i in range(12):
        fx = x - 105 + i * 17
        top = y - 225 + abs(fx - x) * 0.2
        L = 140 + (i * 37) % 60
        col = WM if i % 2 else WL
        d.line([P(fx), P(top), P(fx + 4), P(top + L)], fill=col, width=P(6))
        for k in range(5):
            ell(d, fx + 2 + k * 0.8, top + 30 + k * L / 5.5, 5, 3, WL if i % 2 else WM)


def cattail(d, x, y, h):
    d.line([P(x), P(y), P(x + 3), P(y - h)], fill=(80, 140, 70), width=P(4))
    ell(d, x + 3, y - h + 14, 6, 14, (140, 95, 60))
    d.line([P(x - 4), P(y), P(x - 14), P(y - h * 0.6)], fill=(95, 160, 80), width=P(4))


@lru_cache(None)
def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    top, bot = (100, 178, 245), (210, 236, 252)
    h = int(600 * S)
    for y in range(h):
        u = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, u))
    d.rectangle([0, h, int(W * S), int(H * S)], fill=bot)
    return img


G1, G2, G3 = (120, 192, 82), (135, 202, 92), (152, 214, 104)


@lru_cache(None)
def make_land():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, (col, base) in enumerate([((160, 150, 210), 568), ((185, 175, 225), 582)]):
        peaks = [(80, 360), (380, 320), (720, 345), (1010, 300), (1260, 350)] if row == 0 else \
                [(230, 440), (560, 420), (870, 430), (1150, 415)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.28
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
            for j in range(-2, 3):
                circ(d, px + j * wv * kk * 0.4, py + (base - py) * kk, wv * kk * 0.22, (250, 250, 255))
    for cx, cy, rx, ry, c in [(150, 598, 330, 46, (140, 200, 105)), (640, 600, 380, 40, (130, 192, 98)),
                              (1120, 598, 330, 48, (140, 200, 105))]:
        ell(d, cx, cy, rx, ry, c)
    for x, hh in [(300, 80), (355, 100), (820, 95), (880, 115), (945, 80)]:
        pine(d, x, 584, hh)
    # la rivière qui traverse la prairie
    pts = [(P(x), P(RIVER0 + 3 * math.sin(x / 90))) for x in range(0, 1291, 10)]
    d.polygon(pts + [(P(1280), P(RIVER1)), (P(0), P(RIVER1))], fill=WATER)
    pts = [(P(x), P(RIVER0 + 10 + 2 * math.sin(x / 70))) for x in range(0, 1291, 10)]
    d.polygon(pts + [(P(1280), P(RIVER1 - 8)), (P(0), P(RIVER1 - 8))], fill=WATERD)
    # la berge et l'herbe
    d.rectangle([0, P(RIVER1), int(W * S), int(H * S)], fill=G1)
    for i in range(4):
        d.rectangle([0, P(622 + i * 24), int(W * S), int(H * S)], fill=lerpc(G2, G3, i / 3))
    d.line([0, P(RIVER1), int(W * S), P(RIVER1)], fill=(95, 160, 70), width=P(4))
    rng = random.Random(16)
    for _ in range(90):
        x, y = rng.uniform(0, 1280), rng.uniform(612, 718)
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(90, 160, 66), width=P(3))
        d.line([P(x), P(y), P(x + 4), P(y - 8)], fill=(90, 160, 66), width=P(3))
    cols = [(255, 255, 255), (255, 150, 190), (190, 140, 240), (255, 220, 70), (120, 180, 255)]
    for i in range(36):
        x, y = rng.uniform(0, 1280), rng.uniform(660, 716)
        flower(d, x, y, rng.uniform(5, 7), cols[i % 5])
    # le grand saule (à gauche)
    willow(d, 90, 614)
    # le rocher plat de Ziggy et les quenouilles (à droite)
    ell(d, 1172, 640, 88, 28, (120, 120, 145))
    ell(d, 1166, 631, 80, 23, (160, 160, 182))
    ell(d, 1140, 622, 32, 7, (195, 195, 212))
    for x, h in [(1238, 110), (1258, 86), (1272, 124), (24, 90), (44, 70)]:
        cattail(d, x, 640, h)
    return img


def river_anim(d, t):
    for i in range(14):
        x = (i * 113 + t * 38) % 1340 - 30
        y = RIVER0 + 6 + (i * 7) % 18
        d.line([P(x), P(y), P(x + 26), P(y)], fill=WATERL, width=P(3))


def rainbow(img, g):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cols = [(255, 90, 90), (255, 160, 60), (255, 225, 70), (110, 200, 90), (80, 150, 240), (160, 100, 220)]
    a = int(190 * g)
    for i, c in enumerate(cols):
        r = 560 - i * 18
        d.arc([P(640 - r), P(700 - r), P(640 + r), P(700 + r)], 180, 360, fill=c + (a,), width=P(18))
    base = img.convert("RGBA")
    base.alpha_composite(ov)
    return base.convert("RGB")


# ---------------------------------------------------------------- le baquet, les bulles, les baguettes
WOOD, WOODD = (160, 108, 64), (120, 78, 45)


def tub_back(d):
    ell(d, TUBX, GY - 52, 104, 20, WOODD)
    ell(d, TUBX, GY - 52, 94, 14, (175, 225, 250))
    for i in range(9):
        circ(d, TUBX - 70 + i * 17, GY - 56 + (i % 3) * 3, 7, (240, 250, 255))


def tub_front(d):
    d.polygon([(P(TUBX - 104), P(GY - 52)), (P(TUBX + 104), P(GY - 52)), (P(TUBX + 92), P(GY - 4)),
               (P(TUBX - 92), P(GY - 4))], fill=WOOD)
    d.chord([P(TUBX - 104), P(GY - 72), P(TUBX + 104), P(GY - 32)], 0, 180, fill=WOOD)
    d.arc([P(TUBX - 104), P(GY - 72), P(TUBX + 104), P(GY - 32)], 0, 180, fill=WOODD, width=P(5))
    for yy in (GY - 36, GY - 16):
        d.line([P(TUBX - 99), P(yy), P(TUBX + 99), P(yy)], fill=(110, 110, 125), width=P(6))
    for xx in (-60, -20, 20, 60):
        d.line([P(TUBX + xx), P(GY - 40), P(TUBX + xx * 0.92), P(GY - 6)], fill=WOODD, width=P(2))


def loop(d, x, y, r=16):
    d.ellipse([P(x - r), P(y - r), P(x + r), P(y + r)], outline=(255, 110, 170), width=max(1, P(6)))


def draw_bubbles(img, bubs):
    if not bubs:
        return img
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for b in bubs:
        x, y, rx, ry, kind = b
        if rx < 1.5:
            continue
        box = [P(x - rx), P(y - ry), P(x + rx), P(y + ry)]
        if kind == "film":
            d.ellipse(box, fill=(220, 240, 255, 55))
            d.arc(box, 200, 260, fill=(255, 150, 220, 150), width=max(1, P(5)))
            continue
        w = max(1, P(5 if rx > 40 else 3))
        d.ellipse(box, fill=(225, 245, 255, 45), outline=(255, 255, 255, 200), width=w)
        if rx > 13:
            d.arc(box, 195, 290, fill=(255, 140, 220, 215), width=w)
            d.arc(box, 15, 115, fill=(110, 215, 255, 215), width=w)
            if rx > 60:
                d.arc(box, 300, 345, fill=(255, 230, 110, 215), width=w)
                d.arc(box, 130, 170, fill=(150, 240, 150, 200), width=w)
        ell(d, x - rx * 0.42, y - ry * 0.42, max(2.5, rx * 0.17), max(2.0, ry * 0.11), (255, 255, 255, 235))
    base = img.convert("RGBA")
    base.alpha_composite(ov)
    return base.convert("RGB")


def pop_fx(d, x, y, g, big=1.0):
    for i in range(10):
        a = i * 2 * math.pi / 10 + 0.3
        rr = (18 + 70 * g) * big
        sz = 7 * (1 - g) * big + 1
        circ(d, x + rr * math.cos(a), y + rr * math.sin(a), sz, (190, 230, 255) if i % 2 else (255, 255, 255))
    if g < 0.8:
        d.text((P(x), P(y - 55 * big - 25 * g)), "Pop!", font=font(int(40 * big)), fill=(255, 255, 255),
               anchor="mm", stroke_width=P(5), stroke_fill=(70, 130, 220))


def foam_beard(d, hx, hy, k):
    for dx, dy, r in [(-24, 12, 12), (-12, 26, 13), (6, 30, 13), (22, 16, 12), (0, 44, 11), (-16, 40, 9),
                      (16, 40, 9), (30, 2, 8), (-32, 2, 8)]:
        circ(d, hx + dx, hy + dy, (r + 2) * k, (205, 225, 245))
    for dx, dy, r in [(-24, 12, 12), (-12, 26, 13), (6, 30, 13), (22, 16, 12), (0, 44, 11), (-16, 40, 9),
                      (16, 40, 9), (30, 2, 8), (-32, 2, 8)]:
        circ(d, hx + dx, hy + dy, r * k, (255, 255, 255))


WOOL_B = [(-40, -10), (-20, -25), (0, -28), (20, -22), (38, -8), (-30, 10), (-6, 6), (18, 12), (42, 14),
          (-46, -28), (8, -12), (28, -34)]


def wool_bubbles(d, lx, cy, t):
    for i, (ox, oy) in enumerate(WOOL_B):
        t_on, t_off = 69.2 + i * 0.35, 81.4 + i * 0.22
        if t_on < t < t_off:
            r = 7 + (i % 3) * 1.5
            x, y = lx + ox, cy + oy
            d.ellipse([P(x - r), P(y - r), P(x + r), P(y + r)], outline=(110, 180, 245), width=max(1, P(3)))
            circ(d, x - r * 0.35, y - r * 0.35, r * 0.28, (255, 255, 255))
        elif t_off <= t < t_off + 0.4:
            pop_fx(d, lx + ox, cy + oy, (t - t_off) / 0.4, 0.25)


def air_puffs(d, a, b, t, ph=0.0):
    """Petits traits de souffle qui vont de a vers b."""
    for i in range(3):
        u = ((t + ph) * 1.4 + i / 3) % 1
        x0, y0 = lerp(a[0], b[0], u * 0.8), lerp(a[1], b[1], u * 0.8)
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        d.line([P(x0), P(y0), P(x0 + dx / L * 22), P(y0 + dy / L * 22)], fill=(255, 255, 255), width=P(4))


# ---------------------------------------------------------------- l'invité : Ziggy la petite loutre
OB, OBD, OC, ON = (155, 104, 66), (118, 78, 50), (242, 218, 180), (60, 40, 40)
GOG, GOGL = (60, 120, 220), (185, 228, 255)


def otter(d, x, gy, t, mood="smile", talk=0.0, walk=0.0, lift=0.0, wand=None, arm_up=False):
    """Ziggy (de face) : loutre brune, museau crème, moustaches, lunettes de natation bleues sur le front,
    longue queue. Renvoie le haut de la tête (ancre de bulle)."""
    gy = gy - lift
    bob = abs(math.sin(walk * 9)) * 4 if walk else 0
    for k in range(7):                                        # la longue queue
        u = k / 6
        circ(d, x + 18 + u * 62, gy - 16 + u * 8 + 3 * math.sin(t * 3 + u * 2) * u, 13 - 7 * u, OBD)
    for sx in (-1, 1):
        fy = gy - 6 - (abs(math.sin(walk * 9 + (0 if sx < 0 else math.pi / 2))) * 8 if walk else 0)
        ell(d, x + sx * 18, fy, 15, 7, OBD)
    by = gy - 62 - bob
    ell(d, x, by, 36, 52, OBD)
    ell(d, x, by - 2, 33, 49, OB)
    ell(d, x, by + 6, 22, 36, OC)
    sh_l, sh_r = (x - 28, by - 26), (x + 28, by - 26)
    if wand:
        dx, dy = wand[0] - sh_l[0], wand[1] - sh_l[1]
        L = math.hypot(dx, dy) or 1
        ux, uy = dx / L, dy / L
        hl = max(8, min(38, L - 22))
        hand = (sh_l[0] + ux * hl, sh_l[1] + uy * hl)
        d.line([P(sh_l[0]), P(sh_l[1]), P(hand[0]), P(hand[1])], fill=OB, width=P(14))
        e = (wand[0] - ux * 16, wand[1] - uy * 16)
        d.line([P(hand[0]), P(hand[1]), P(e[0]), P(e[1])], fill=(255, 200, 80), width=P(5))
        circ(d, hand[0], hand[1], 8, OBD)
        loop(d, wand[0], wand[1], 16)
    elif arm_up:
        d.line([P(sh_l[0]), P(sh_l[1]), P(x - 52), P(by - 70)], fill=OB, width=P(14))
        circ(d, x - 52, by - 70, 8, OBD)
    else:
        ell(d, x - 34, by + 4, 9, 20, OB)
    if arm_up:
        d.line([P(sh_r[0]), P(sh_r[1]), P(x + 52), P(by - 70)], fill=OB, width=P(14))
        circ(d, x + 52, by - 70, 8, OBD)
    else:
        ell(d, x + 34, by + 4, 9, 20, OB)
    hx, hy = x, by - 78
    for sx in (-1, 1):
        circ(d, hx + sx * 27, hy - 22, 10, OBD)
        circ(d, hx + sx * 27, hy - 22, 5, (205, 155, 125))
    circ(d, hx, hy, 34, OBD)
    circ(d, hx, hy - 1, 32, OB)
    ell(d, hx, hy + 14, 22, 15, OC)
    if mood == "puff":
        circ(d, hx - 20, hy + 12, 11, OC)
        circ(d, hx + 20, hy + 12, 11, OC)
    ell(d, hx, hy + 5, 7, 5, ON)
    for sx in (-1, 1):
        for k in (-1, 1):
            d.line([P(hx + sx * 12), P(hy + 10 + k * 3), P(hx + sx * 34), P(hy + 6 + k * 8)], fill=(95, 65, 55),
                   width=P(2))
    eyes(d, hx, hy - 7, 13, 6, mood, t, 0.7)
    mouth(d, hx, hy + 21, mood, talk, 7)
    circ(d, hx - 24, hy + 4, 5, (255, 160, 170))
    circ(d, hx + 24, hy + 4, 5, (255, 160, 170))
    d.line([P(hx - 33), P(hy - 23), P(hx + 33), P(hy - 23)], fill=(40, 80, 160), width=P(5))
    for sx in (-1, 1):
        circ(d, hx + sx * 12, hy - 25, 10, GOG)
        circ(d, hx + sx * 12, hy - 25, 7, GOGL)
        circ(d, hx + sx * 12 - 3, hy - 28, 2, (255, 255, 255))
    return hx, hy - 40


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


def hop(t, tc, dur, h):
    g = (t - tc) / dur + 0.5
    return h * math.sin(math.pi * g) if 0 < g < 1 else 0.0


def toward(t, t0, t1, a, b, wob=0.0):
    g = ease((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) + wob * math.sin(g * 9)


RUN = (51.0, 52.6, 55.8, 56.0)              # Nuno court : à gauche, puis à droite, stop, pop !


def nuno_state(t):
    """x, h, mood, lean, run, foam, wet"""
    x, h, mood, lean, run, foam, wet = NT, 0.0, "smile", 0.0, 0.0, 0.0, 0.0
    if t < 10.0:
        mood = "happy"
        h = hop(t, 0.9, 0.6, 40) + hop(t, 2.4, 0.6, 40) + hop(t, 6.4, 0.6, 30)
    elif t < 11.4:
        lean = 6 * math.sin(t * 3)
    elif t < 12.2:
        h, mood = 60 * math.sin(math.pi * (t - 11.4) / 0.8), "happy"
    elif t < 14.8:
        x = NT + 30 * math.sin((t - 12.2) * 3)
        lean, mood = 12 * math.sin((t - 12.2) * 4), "oops"
    elif t < 22.6:
        mood = "oops" if t < 15.8 else "happy"
    elif t < 23.2:
        lean, mood = 14 * math.sin(t * 30), "closed"
    elif t < 46.4:
        mood = "smile"
        if 24.0 < t < 26.4 or 29.0 < t < 31.0:
            mood = "happy"
        elif 28.2 <= t <= 29.0:
            mood = "closed"
    elif t < 48.4:
        mood = "sad"
    elif t < 50.4:
        x, run, mood = seg(t, 48.4, 50.4, NT, 780), t, "happy"
    elif t < RUN[0]:
        x, mood = 780, "happy"
    elif t < RUN[1]:
        x, run, mood, lean = seg(t, RUN[0], RUN[1], 780, 200), t * 1.5, "happy", -8
    elif t < RUN[2]:
        x, run, mood, lean = lin(t, RUN[1], RUN[2], 200, 1060), t * 1.5, "happy", 8
    elif t < RUN[3]:
        x, mood, lean = 1060, "oops", -10
    elif t < 64.6:
        x, foam = 1060, 1.0 if t < 63.0 else 1 - (t - 63.0) / 2.6
        mood = "oops" if t < 57.4 else "happy"
        h = hop(t, 59.4, 0.5, 16) if 57.4 < t < 60 else 0
    elif t < 67.0:
        x, run, mood = seg(t, 64.6, 67.0, 1060, NT), t, "happy"
        foam = max(0.0, 1 - (t - 63.0) / 2.6)
    elif t < 94.0:
        mood = "happy" if 70.0 < t < 82.0 else "smile"
        h = hop(t, 70.6, 0.5, 30)
    elif t < 96.4:
        mood, wet = "oops", 1 - (t - 94.0) / 2.4
    elif t < 102.8:
        mood = "sad" if t > 100.8 else "smile"
    elif t < 105.6:
        mood, h = "happy", hop(t, 103.4, 0.5, 26)
    elif t < 106.8:
        x, run, mood = seg(t, 105.6, 106.8, NT, 190), t, "happy"
    elif t < 109.0:
        x, mood, lean = 190, "strain", -8 * abs(math.sin((t - 106.8) * 6))
    elif t < 109.4:
        x, mood, h = 190, "oops", hop(t, 109.2, 0.4, 14)
    elif t < 111.2:
        x, run, mood = seg(t, 109.4, 111.2, 190, NT), t, "happy"
    elif t < 126.6:
        mood = "strain" if 112.2 < t < 115.2 else "happy"
    elif t < 133.4:
        mood = "puff"
    elif t < 143.6:
        mood = "happy"
        h = hop(t, 134.0, 0.5, 28) + hop(t, 134.8, 0.5, 28) + hop(t, 142.4, 0.5, 22)
    else:
        mood, h = "happy", dance(t, 0.0, 26)
    return x, h, mood, lean, run, foam, wet


def lulu_state(t):
    """x, mood, lift, lean, walk"""
    x, mood, lift, lean, walk = LT, "smile", 0.0, 0.0, 0.0
    if t < 10.4:
        mood, lift = "happy", 4 * abs(math.sin(t * 4.2 + 1.5))
    elif t < 10.8:
        mood, lift = "happy", hop(t, 10.6, 0.4, 16)
    elif t < 82.6:
        if 15.4 < t < 19.0 or 57.0 < t < 64.6:
            mood, lift = "happy", 4 * abs(math.sin(t * 8))
        elif 23.0 < t < 27.0 or 35.8 < t < 37.4 or 69.0 < t < 82.6:
            mood = "happy"
        elif 46.4 < t < 48.4:
            mood = "sad"
    elif t < 85.0:
        x, walk, mood = seg(t, 82.6, 85.0, LT, 645), t, "happy"
    elif t < 106.0:
        x = 645
        if 86.0 < t < 90.2:
            mood = "puff"
        elif 90.2 <= t < 94.0 or 102.8 <= t:
            mood = "happy"
            lift = hop(t, 104.9, 0.5, 16)
        elif 94.0 <= t < 96.4:
            mood = "oops"
        elif 100.8 < t < 102.8:
            mood = "sad"
    elif t < 109.6:
        x, walk, mood = seg(t, 106.0, 109.6, 645, 140), t, "happy"
    elif t < 126.6:
        x, mood = 140, "happy"
    elif t < 133.4:
        x, mood = 140, "puff"
    elif t < 143.6:
        x, mood = 140, "happy"
        lift = hop(t, 134.2, 0.5, 18) + hop(t, 142.6, 0.5, 16)
    else:
        x, mood, lift = 140, "happy", dance(t, 0.4, 20)
    return x, mood, lift, lean, walk


WAND_UP = (800, 440)                        # Flutter fait du vent
WAND_LOW = (790, 545)                       # Lulu souffle tout doucement


def ziggy_state(t):
    """None, ou dict(x, mood, walk, lift, wand, arm_up)"""
    if t < 27.0:
        return None
    x, mood, walk, lift, arm_up = ZT, "smile", 0.0, 0.0, False
    rest = lambda xx: (xx - 52, GY - 122)
    wand = rest(ZT)
    if t < 31.5:
        x = lin(t, 27.0, 31.5, 1380, ZT)
        walk, mood, wand = t, "happy", (x - 52, GY - 150)
    elif t < 50.6:
        mood = "happy" if t < 41.0 else "smile"
        if 40.2 < t < 41.0:
            mood = "puff"
        elif 46.4 < t < 48.8:
            mood = "sad"
    elif t < 65.6:
        wand = None
        if 56.0 < t < 64.0:
            mood, lift = "happy", 3 * abs(math.sin(t * 8))
    elif t < 66.0:
        mood = "happy"
    elif t < 74.6:
        mood = "happy"
        wand = toward(t, 66.0, 66.8, rest(ZT), WAND_UP) if t < 66.8 else WAND_UP
    elif t < 82.4:
        mood = "sad" if 78.6 < t < 80.4 else "smile"
        wand = toward(t, 74.6, 75.4, WAND_UP, rest(ZT)) if t < 75.4 else rest(ZT)
    elif t < 94.0:
        mood = "happy"
        wand = toward(t, 82.4, 83.4, rest(ZT), WAND_LOW) if t < 83.4 else WAND_LOW
    elif t < 108.0:
        mood = "smile"
        if t < 96.4:
            mood = "oops"
        elif 101.0 < t < 102.6:
            mood = "sad"
        elif t >= 102.6:
            mood, lift = "happy", hop(t, 103.0, 0.5, 24)
    else:
        wand = None
        mood = "happy"
        if t < 109.4:
            pass
        elif t < 111.4:
            x, walk = seg(t, 109.4, 111.4, ZT, 790), t
        elif t < 120.0:
            x = 790
            if 112.2 < t < 115.2:
                mood, arm_up = "strain", True
        elif t < 123.4:
            x, walk = seg(t, 120.0, 123.4, 790, 300), t
        elif t < 143.6:
            x = 300
            if 126.6 < t < 133.4:
                mood = "puff"
            elif t >= 133.4:
                lift = hop(t, 133.8, 0.5, 22) + hop(t, 134.6, 0.5, 22)
                arm_up = 133.6 < t < 136.4
        else:
            x, lift = 300, dance(t, 0.8, 18)
            arm_up = int((t - 143.6) / 1.5) % 2 == 0
    return dict(x=x, mood=mood, walk=walk, lift=lift, wand=wand, arm_up=arm_up)


HOVER = lambda t: (640 + 40 * math.sin(t * 1.2), 290 + 14 * math.sin(t * 2.6))
PERCH = (900, 400)
BLOW_F = (505, 325)


def giant(t):
    """La bulle géante : (cx, cy, rx, ry) ou None."""
    if t < 126.8 or t >= 143.6:
        return None
    if t < 133.4:
        r = lerp(14, 140, ease((t - 126.8) / 6.6))
        return RING_C[0] + 0.9 * r, RING_C[1] - 0.1 * r, r, r
    if t < 137.4:
        cx, cy = toward(t, 133.4, 137.4, (766, 366), (790, 290))
    else:
        cx, cy = toward(t, 137.4, 143.6, (790, 290), (760, 330))
    w = 0.03 * math.sin(t * 5)
    return cx, cy, 140 * (1 + w), 140 * (1 - w)


def flutter_state(t):
    """(x, y, wing_speed)"""
    if t < 21.0:
        return None
    if t < 23.0:
        g = (t - 21.0) / 2.0
        a, b = (-60, 180), HOVER(23.0)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16
    if t < 66.0:
        return HOVER(t) + (14,)
    if t < 67.6:
        return toward(t, 66.0, 67.6, HOVER(66.0), PERCH) + (18,)
    if t < 74.4:
        if 70.0 < t < 72.0:                                   # elle se perd dans les bulles
            a = (t - 70.0) * 3
            return PERCH[0] + 40 * math.sin(a), PERCH[1] - 30 + 30 * math.cos(a), 30
        return PERCH[0] + 6 * math.sin(t * 5), PERCH[1] + 8 * math.sin(t * 9), 48
    if t < 76.0:
        return toward(t, 74.4, 76.0, PERCH, HOVER(76.0)) + (16,)
    if t < 121.6:
        return HOVER(t) + (14,)
    if t < 123.0:
        return toward(t, 121.6, 123.0, HOVER(121.6), BLOW_F) + (16,)
    if t < 133.4:
        return BLOW_F[0] + 4 * math.sin(t * 2), BLOW_F[1] + 6 * math.sin(t * 3), (5 if t > 126.6 else 14)
    if t < 136.4:
        return toward(t, 133.4, 136.4, BLOW_F, HOVER(136.4)) + (14,)
    if t < 138.4:
        gb = giant(138.4)
        return toward(t, 136.4, 138.4, HOVER(136.4), (gb[0], gb[1] - gb[3] - 18)) + (16,)
    if t < 143.6:
        gb = giant(t)
        return gb[0], gb[1] - gb[3] - 18, 4
    a = (t - 143.6) * 1.3
    return 700 + 260 * math.sin(a), 240 + 40 * math.sin(a * 2), 17


def ball_state(t, ntop, ltop):
    """(x, y, rot, au_sol)"""
    if t < 10.4:
        return ltop[0], ltop[1] - 18 - abs(math.sin(t * 4.2)) * 60, t * 2, False
    if t < 11.8:
        x, y = arc_pos(t, 10.4, 11.8, (280, 462), (430, 345), 160)
        return x, y, t * 6, False
    if t < 13.3:
        g = (t - 11.8) / 1.5
        g = 1 - (1 - g) ** 2
        return lerp(430, 520, g), lerp(345, -60, g), t * 6, False
    if t < 14.8:
        g = ((t - 13.3) / 1.5) ** 2
        return lerp(520, ntop[0], g), lerp(-60, ntop[1] + 2, g), t * 6, False
    if t < 23.0:
        return ntop[0] + 3 * math.sin(t * 5), ntop[1] + 2, 0.3, False
    if t < 23.8:
        x, y = arc_pos(t, 23.0, 23.8, (430, 422), (370, GY - 25), 60)
        return x, y, t * 6, False
    if t < 24.2:
        x, y = arc_pos(t, 23.8, 24.2, (370, GY - 25), (330, GY - 25), 20)
        return x, y, t * 6, False
    return 330, GY - 25, 0.3, True


def lulu_bubble(t):
    """La bulle de Lulu (troisième essai) : (cx, cy, r) ou None."""
    if 86.0 < t < 90.4:
        r = lerp(8, 70, ease((t - 86.0) / 4.0))
        return WAND_LOW[0] + r - 10, WAND_LOW[1] - 0.2 * r, r
    if 90.4 <= t < 92.2:
        x, y = toward(t, 90.4, 92.2, (850, 531), (740, 380))
        return x, y, 70
    if 92.2 <= t < 94.0:
        x, y = toward(t, 92.2, 94.0, (740, 380), (470, 372))
        return x, y, 70
    return None


def small_bubbles(t):
    out = []
    for i in range(9):                                        # des bulles arrivent de la droite
        r = random.Random(100 + i)
        a = t - (24.6 + i * 0.5)
        if 0 <= a < 10:
            x = 1320 - a * r.uniform(110, 170)
            if x > -40:
                out.append((x, r.uniform(230, 470) + 25 * math.sin(a * 2 + i), r.uniform(9, 17)))
    if 25.6 < t < 28.2:                                       # celle qui éclate sur le nez de Nuno
        g = (t - 25.6) / 2.6
        out.append((lerp(1320, NT, g), lerp(330, 506, ease(g)) + 30 * math.sin(g * 8) * (1 - g), 15))
    spawns = [27.2 + k * 0.4 for k in range(11)] + [40.3, 40.5, 40.7, 40.9]
    for k, ts in enumerate(spawns):                           # les bulles de Ziggy
        a = t - ts
        r = random.Random(200 + k)
        if 0 <= a < r.uniform(2.5, 4.0):
            wx, wy = ziggy_state(ts)["wand"]
            out.append((wx - a * r.uniform(40, 90), wy - a * r.uniform(35, 70) + 8 * math.sin(a * 3 + k),
                        min(1, a / 0.3) * r.uniform(9, 16)))
    for k in range(70):                                       # Flutter : plein de toutes petites bulles
        a = t - (68.4 + k * 0.085)
        r = random.Random(300 + k)
        if 0 <= a < r.uniform(1.8, 3.6):
            out.append((WAND_UP[0] - a * r.uniform(150, 300), WAND_UP[1] + a * r.uniform(-70, 90) +
                        10 * math.sin(a * 5 + k), r.uniform(3.5, 6.5)))
    if t > 143.6:                                             # la pluie de petites bulles
        cx, cy, R = 760, 330, 140
        for k in range(60):
            r = random.Random(400 + k)
            a0, rr = r.uniform(0, 2 * math.pi), R * r.uniform(0.3, 1.0)
            a = t - (143.6 + r.uniform(0, 0.4))
            if 0 <= a < r.uniform(5, 9):
                x = cx + rr * math.cos(a0) + a * r.uniform(-40, 40) + 20 * math.sin(a * 1.5 + k)
                y = cy + rr * math.sin(a0) + a * r.uniform(25, 55)
                if y < 640:
                    out.append((x, y, min(1, a / 0.3) * r.uniform(6, 13)))
    if t > 148.0:                                             # des bulles montent pendant la danse
        for k in range(24):
            r = random.Random(500 + k)
            a = t - (148.0 + k * 0.45)
            if 0 <= a < r.uniform(4, 7):
                out.append((r.uniform(80, 1200) + 25 * math.sin(a * 2 + k), 640 - a * r.uniform(60, 110),
                            min(1, a / 0.4) * r.uniform(8, 16)))
    return [(x, y, rr, rr, "b") for x, y, rr in out]


def ring_state(t):
    """La grande baguette en saule : None ou dict(kind, c, sweep)."""
    if t < 109.0:
        return None
    if t < 112.2:
        return dict(kind="straight")
    c, sweep = (640, 470), 360
    if t < 115.2:
        sweep = 360 * ease((t - 112.2) / 3.0)
    elif t < 117.8:
        pass
    elif t < 119.0:
        c = (640, seg(t, 117.8, 119.0, 470, 592))
    elif t < 120.0:
        c = (640 + 10 * math.sin((t - 119.0) * 12), 592)
    elif t < 121.6:
        c = (640, seg(t, 120.0, 121.6, 592, RING_C[1]))
    elif t < 143.6:
        c = RING_C
    elif t < 144.4:
        g = ((t - 143.6) / 0.8) ** 2
        return dict(kind="rest", c=(640, lerp(RING_C[1], 585, g)), sweep=360)
    else:
        return dict(kind="rest", c=(640, 585), sweep=360)
    return dict(kind="ring", c=c, sweep=sweep, film=t > 120.4)


def draw_ring(d, c, sweep, handle_from=None):
    r = RING_R
    bb = [P(c[0] - r), P(c[1] - r), P(c[0] + r), P(c[1] + r)]
    if sweep > 1:
        d.arc(bb, 135, 135 + sweep, fill=(105, 160, 72), width=P(10))
        d.arc(bb, 135, 135 + sweep, fill=(150, 205, 105), width=P(4))
        for k in range(6):
            a = math.radians(135 + sweep * (k + 0.5) / 6)
            ell(d, c[0] + (r + 6) * math.cos(a), c[1] + (r + 6) * math.sin(a), 8, 5, WL)
    if handle_from:
        ax, ay = c[0] - 0.707 * r, c[1] + 0.707 * r
        d.line([P(handle_from[0]), P(handle_from[1]), P(ax), P(ay)], fill=(105, 160, 72), width=P(9))
        d.line([P(handle_from[0]), P(handle_from[1]), P(ax), P(ay)], fill=(150, 205, 105), width=P(3))


def frond(d, t, mouth):
    """La branche du saule que Nuno va tirer."""
    if t >= 109.0:
        return
    top = (198, 392)
    end = mouth if 106.8 <= t < 109.0 else (204 + 4 * math.sin(t * 1.3), 565)
    d.line([P(top[0]), P(top[1]), P(end[0]), P(end[1])], fill=WL, width=P(7))
    for k in range(1, 6):
        u = k / 6
        ell(d, lerp(top[0], end[0], u) + 4, lerp(top[1], end[1], u), 6, 3, WM)


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = make_back().copy()
    d = ImageDraw.Draw(img)
    sun(d, t)
    for bx, y, kk, sp in [(300, 150, 0.8, 9), (900, 200, 0.7, 12), (620, 90, 0.55, 7)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk)
    if t > 144.0:
        img = rainbow(img, ease((t - 144.0) / 2.5))
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    river_anim(d, t)

    bubs, tops = [], {}
    nx, nh, nmood, nlean, nrun, nfoam, nwet = nuno_state(t)
    lx, lmood, llift, llean, lwalk = lulu_state(t)
    zs = ziggy_state(t)
    fp = flutter_state(t)
    ring = ring_state(t)
    ngy = GY - nh
    nhx, nhy = nx + nlean, ngy - 158                          # tête de Nuno
    nmouth = (nhx, nhy + 24)
    ntop_est = (nhx, nhy - 72)

    tub_back(d)
    if ring and ring["kind"] == "rest":
        draw_ring(d, ring["c"], 360)
    tub_front(d)
    frond(d, t, nmouth)

    lt_est = (lx + 50 + llean, GY - 170 - llift)
    bp = ball_state(t, ntop_est, lt_est)
    if bp[3]:
        ball(d, bp[0], bp[1], bp[2])

    tops["lulu"] = lamb(d, lx, GY, t, lmood, talking("lulu", t), False, llift, lwalk, llean)
    wool_bubbles(d, lx, GY - 80 - llift, t)
    if zs:
        tops["ziggy"] = otter(d, zs["x"], GY, t, zs["mood"], talking("ziggy", t), zs["walk"], zs["lift"],
                              zs["wand"], zs["arm_up"])
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, nwet, nrun)
    if nfoam > 0.02:
        foam_beard(d, nhx, nhy, nfoam)
    if not bp[3]:
        ball(d, bp[0], bp[1], bp[2])

    # ---------------- la petite baguette dans la bouche de Nuno (premier essai)
    if 50.6 <= t < 65.6:
        dirn = -1 if t < RUN[1] else 1
        lp = (nhx - dirn * 58, nhy + 10)
        d.line([P(nmouth[0] - dirn * 6), P(nmouth[1]), P(lp[0] + dirn * 14), P(lp[1])], fill=(255, 200, 80),
               width=P(5))
        loop(d, lp[0], lp[1], 16)
        if RUN[1] <= t < RUN[2]:
            r = lerp(10, 58, ease((t - RUN[1]) / (RUN[2] - RUN[1])))
            bubs.append((lp[0] - r + 8, lp[1] - 0.15 * r, r, r, "b"))
        elif RUN[2] <= t < RUN[3]:
            g = (t - RUN[2]) / (RUN[3] - RUN[2])
            bubs.append((lerp(lp[0] - 50, nhx, g), lerp(lp[1] - 9, nhy + 10, g), 58, 58, "b"))
    # ---------------- la grande baguette en saule
    if ring and ring["kind"] == "straight":
        e = (nmouth[0] + 280, nmouth[1] - 12 + 6 * math.sin(t * 4))
        d.line([P(nmouth[0]), P(nmouth[1]), P(e[0]), P(e[1])], fill=(105, 160, 72), width=P(9))
        d.line([P(nmouth[0]), P(nmouth[1]), P(e[0]), P(e[1])], fill=(150, 205, 105), width=P(3))
        for k in range(1, 6):
            u = k / 6
            ell(d, lerp(nmouth[0], e[0], u), lerp(nmouth[1], e[1], u) + 7, 7, 4, WL)
    elif ring and ring["kind"] == "ring":
        draw_ring(d, ring["c"], ring["sweep"], nmouth)
        if ring["film"]:
            bubs.append((ring["c"][0], ring["c"][1], RING_R - 5, RING_R - 5, "film"))
        if 117.6 < t < 121.8:
            tub_front(d)
            if 119.0 < t < 121.8:                             # gouttes d'eau à bulles
                for i in range(6):
                    u = ((t - 119.0) * 1.8 + i / 6) % 1
                    circ(d, ring["c"][0] - 70 + i * 28, ring["c"][1] + RING_R * 0.6 + 90 * u, 5, WATERL)

    # ---------------- Flutter
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])

    # ---------------- bulles
    bubs += small_bubbles(t)
    lb = lulu_bubble(t)
    if lb:
        bubs.append((lb[0], lb[1], lb[2], lb[2], "b"))
    gb = giant(t)
    if gb:
        bubs.append(gb + ("b",))

    # ---------------- effets
    if 21.4 < t < 22.6 and fp:
        splash_stars(d, fp[0], fp[1], (t - 21.4) / 1.2, 6, 26)
    if 28.2 < t < 28.8:
        pop_fx(d, NT, 506, (t - 28.2) / 0.6, 0.5)
    if 11.8 < t < 12.4:
        splash_stars(d, 430, 345, (t - 11.8) / 0.6, 6, 20)
    if RUN[1] < t < RUN[2]:                                   # traits de vitesse
        for i in range(4):
            yy = ngy - 60 - i * 26
            d.line([P(nx - 80 - 10 * i), P(yy), P(nx - 140 - 30 * i), P(yy)], fill=(255, 255, 255), width=P(4))
    if RUN[3] < t < RUN[3] + 0.9:
        pop_fx(d, nhx, nhy + 10, (t - RUN[3]) / 0.9, 1.0)
    if 68.4 < t < 74.4 and fp:                                # le vent de Flutter
        for i in range(3):
            u = ((t - 68.4) * 2.5 + i / 3) % 1
            yy = fp[1] - 20 + 20 * i
            d.line([P(fp[0] - 40 - 60 * u), P(yy), P(fp[0] - 70 - 60 * u), P(yy)], fill=(255, 255, 255),
                   width=P(3))
    if 86.0 < t < 90.2:                                       # Lulu souffle doucement
        air_puffs(d, (lx + 75, GY - 104), WAND_LOW, t)
    if 94.0 < t < 94.9:
        pop_fx(d, 470, 372, (t - 94.0) / 0.9, 1.2)
    if 102.8 < t < 104.0 and zs:
        splash_stars(d, tops["ziggy"][0], tops["ziggy"][1] + 10, (t - 102.8) / 1.2, 8, 30)
    if 109.0 < t < 110.0:
        splash_stars(d, 200, 470, (t - 109.0) / 1.0, 8, 30)
    if 115.0 < t < 116.4:
        splash_stars(d, 640, 470, (t - 115.0) / 1.4, 10, 90)
    if 121.6 < t < 122.8:
        splash_stars(d, RING_C[0], RING_C[1], (t - 121.6) / 1.2, 10, 90)
    if 126.6 < t < 133.4:                                     # tout le monde souffle
        att = (RING_C[0] - 70, RING_C[1] + 30)
        air_puffs(d, (lx + 75, GY - 104), att, t, 0.0)
        if zs:
            air_puffs(d, (zs["x"] + 20, GY - 120), att, t, 0.33)
        if fp:
            for i in range(2):
                u = ((t - 126.6) * 1.2 + i / 2) % 1
                d.arc([P(fp[0] + 20 + 50 * u), P(fp[1] - 20), P(fp[0] + 50 + 50 * u), P(fp[1] + 20)], 300, 60,
                      fill=(255, 255, 255), width=P(3))
    if 133.4 < t < 134.8:
        splash_stars(d, 766, 366, (t - 133.4) / 1.4, 10, 150)
    if 143.6 < t < 145.0:
        pop_fx(d, 760, 330, (t - 143.6) / 1.4, 2.2)
        splash_stars(d, 760, 330, (t - 143.6) / 1.4, 12, 140)
    if t > 147.0:                                             # petites étoiles qui pétillent
        for i in range(12):
            r = random.Random(i * 13 + 5)
            x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.5 + i)) % 1280
            y = (r.uniform(-100, 400) + (t - 147.0) * r.uniform(40, 70)) % 460 - 20
            star(d, x, y, r.uniform(5, 8), t * 2 + i,
                 [(255, 120, 170), (255, 220, 60), (120, 190, 255), (170, 230, 140)][i % 4])

    img = draw_bubbles(img, bubs)

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "ziggy", "flutter"):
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
