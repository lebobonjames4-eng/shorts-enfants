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




# ---------------------------------------------------------------- monde : le petit chemin enneigé, un matin d'hiver givré
SNOW, SNOWS, SNOWD = (248, 250, 255), (226, 234, 250), (196, 210, 238)
STONE, STONED = (176, 168, 196), (140, 132, 164)
WOOD, WOODD = (150, 105, 72), (112, 78, 55)
RAINB = [(255, 110, 120), (255, 170, 70), (255, 225, 80), (120, 210, 110), (100, 170, 250)]
SX = 1180                                   # le bonhomme de neige en forme de chèvre (« snow goat »)
SHEAD = (SX, GY - 142)                      # sa tête de neige
STUCK = (1150, GY - 38)                     # la roue coincée dans le gros tas de neige
ROCK = (200, GY - 26)                       # le gros rocher (pivot du levier)
PIVOT = (200, GY - 52)
STONEX = 378                                # le petit caillou qui fait sauter la roue
WSTAND = 490                                # la roue posée debout à côté de la charrette
WFLAT = 620                                 # la roue tombée à plat
AXLE = 330                                  # place de la charrette (centre)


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


def sky(d, t):
    u = clamp01(t / 60.0)
    top = lerpc((120, 170, 235), (95, 165, 240), u)
    bot = lerpc((235, 215, 235), (210, 235, 252), u)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


def sun(d, t):
    cx, cy = 150, 190 - 70 * ease(t / 60.0)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 60 * math.cos(a)), P(cy + 60 * math.sin(a)),
                P(cx + 80 * math.cos(a)), P(cy + 80 * math.sin(a))], fill=(255, 205, 60), width=P(8))
    circ(d, cx, cy, 48, (255, 215, 70))
    circ(d, cx, cy, 42, (255, 228, 100))
    for sx in (-1, 1):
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
    # la grange rouge de Lulu, au loin
    bx, by = 640, 596
    d.rectangle([P(bx - 46), P(by - 56), P(bx + 46), P(by)], fill=(200, 70, 65))
    d.polygon([(P(bx - 56), P(by - 52)), (P(bx + 56), P(by - 52)), (P(bx), P(by - 96))], fill=(120, 60, 70))
    d.polygon([(P(bx - 60), P(by - 50)), (P(bx + 60), P(by - 50)), (P(bx + 52), P(by - 60)), (P(bx), P(by - 100)),
               (P(bx - 52), P(by - 60))], fill=SNOW)
    d.rectangle([P(bx - 16), P(by - 34), P(bx + 16), P(by)], fill=(250, 245, 235))
    d.line([P(bx - 16), P(by - 34), P(bx + 16), P(by)], fill=(200, 70, 65), width=P(3))
    d.line([P(bx + 16), P(by - 34), P(bx - 16), P(by)], fill=(200, 70, 65), width=P(3))
    for x, hh in [(60, 110), (430, 90), (480, 120), (800, 85), (860, 115), (1240, 100)]:
        pine(d, x, 600, hh)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOWS)
    for i in range(4):
        d.rectangle([0, P(616 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOWS, SNOW, (i + 1) / 4))
    rng = random.Random(19)
    for _ in range(50):
        x, y = rng.uniform(0, 1280), rng.uniform(622, 716)
        ell(d, x, y, rng.uniform(8, 18), 3, SNOWS)
    # le petit chemin : deux traces de roues dans la neige
    for yy in (658, 676):
        d.line([0, P(yy), int(W * S), P(yy)], fill=SNOWD, width=P(5))
    # le gros tas de neige (à droite)
    for dx, dy, r in [(-60, 20, 48), (0, -10, 70), (60, 10, 60), (110, 30, 50)]:
        circ(d, 1225 + dx, GY - 20 + dy, r + 4, SNOWD)
    for dx, dy, r in [(-60, 20, 48), (0, -10, 70), (60, 10, 60), (110, 30, 50)]:
        circ(d, 1225 + dx, GY - 20 + dy, r, SNOW)
    circ(d, 1200, GY - 70, 14, (255, 255, 255))
    # le gros rocher (pivot du levier) et le petit caillou
    ell(d, ROCK[0], ROCK[1] + 4, 46, 32, STONED)
    ell(d, ROCK[0], ROCK[1], 42, 30, STONE)
    ell(d, ROCK[0] - 6, ROCK[1] - 22, 28, 9, SNOW)
    circ(d, ROCK[0] + 14, ROCK[1] - 4, 6, (205, 198, 222))
    ell(d, STONEX, GY - 6, 13, 9, STONED)
    ell(d, STONEX - 2, GY - 8, 10, 7, STONE)
    # le bonhomme de neige-chèvre : son corps
    ell(d, SX, GY - 4, 74, 10, SNOWD)
    circ(d, SX, GY - 52, 58, SNOWD)
    circ(d, SX, GY - 54, 54, SNOW)
    circ(d, SX - 18, GY - 72, 10, (255, 255, 255))
    for k in range(3):
        circ(d, SX, GY - 76 + k * 22, 5, (80, 70, 90))
    return img


def snow_head(d, x, y, horns, nose, k=1.0):
    """La tête de neige du « snow goat » (avec ses cornes en brindilles et, à la fin, un nez carotte)."""
    if horns:
        for sx in (-1, 1):
            d.line([P(x + sx * 14 * k), P(y - 26 * k), P(x + sx * 26 * k), P(y - 64 * k)], fill=WOODD, width=P(6 * k))
            d.line([P(x + sx * 22 * k), P(y - 50 * k), P(x + sx * 36 * k), P(y - 58 * k)], fill=WOODD, width=P(4 * k))
    circ(d, x, y, 40 * k, SNOWD)
    circ(d, x, y - 2 * k, 37 * k, SNOW)
    for sx in (-1, 1):
        ell(d, x + sx * 44 * k, y - 6 * k, 14 * k, 7 * k, SNOW)
        circ(d, x + sx * 13 * k, y - 8 * k, 5 * k, (60, 50, 70))
    for j in range(5):
        circ(d, x - 12 * k + j * 6 * k, y + 14 * k + 3 * k * math.sin(j / 4 * math.pi), 2.5 * k, (60, 50, 70))
    if nose:
        d.polygon([(P(x - 3 * k), P(y - 2 * k)), (P(x - 3 * k), P(y + 8 * k)), (P(x + 34 * k), P(y + 6 * k))],
                  fill=(255, 140, 40))
        d.line([P(x - 2 * k), P(y - 2 * k), P(x - 10 * k), P(y - 10 * k)], fill=(90, 170, 80), width=P(4 * k))


def flipped(img, x, fn):
    """Dessine fn(d) en miroir autour de la verticale x (personnage tourné vers la gauche)."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    top = fn(ImageDraw.Draw(layer))
    layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
    off = int(round(2 * x * S)) - img.size[0]
    img.paste(layer, (off, 0), layer)
    return 2 * x - top[0], top[1]


# ---------------------------------------------------------------- l'invitée : Penny la petite ponette
PB, PBD, PSN = (240, 200, 150), (212, 165, 115), (252, 232, 205)
MANE, MANED = (245, 135, 195), (210, 95, 165)


def pony(d, x, gy, t, mood="smile", talk=0.0, trot=0.0, lift=0.0, hitched=False):
    """Penny, petite ponette caramel (crinière et queue roses, nœud jaune, étoile blanche sur le front),
    tournée vers la droite. Renvoie le haut de la tête."""
    by = gy - 98 - lift
    # queue rose
    sw = math.sin(t * 2.2) * 8
    for k in range(8):
        u = k / 7
        circ(d, x - 66 - 18 * u + sw * u, by - 14 + 64 * u, 15 - 4 * u, MANED if k % 3 == 2 else MANE)
    # pattes (celles du fond plus foncées)
    for i, (lx, back) in enumerate([(-40, 1), (30, 1), (-26, 0), (44, 0)]):
        ph = math.sin(trot * 12 + i * 1.6) * 7 if trot else 0
        col = PBD if back else PB
        d.rectangle([P(x + lx - 8), P(by + 14), P(x + lx + 8), P(gy - 12 - lift - max(0, ph))], fill=col)
        d.rectangle([P(x + lx - 10), P(gy - 16 - lift - max(0, ph)), P(x + lx + 10), P(gy - lift - max(0, ph))],
                    fill=(120, 80, 70))
    ell(d, x, by, 66, 38, PBD)
    ell(d, x, by - 3, 63, 35, PB)
    ell(d, x - 6, by + 8, 40, 18, lerpc(PB, PSN, 0.5))
    if hitched:                                               # petit harnais rouge
        d.line([P(x + 34), P(by - 34), P(x + 30), P(by + 30)], fill=(210, 60, 70), width=P(9))
        circ(d, x + 32, by - 2, 6, (255, 210, 70))
    # cou et tête
    hx, hy = x + 80, by - 88
    d.polygon([(P(x + 28), P(by - 18)), (P(x + 66), P(by - 4)), (P(hx + 6), P(hy + 18)), (P(hx - 22), P(hy + 4))],
              fill=PB)
    for k in range(6):                                        # crinière le long du cou
        u = k / 5
        circ(d, lerp(x + 24, hx - 22, u), lerp(by - 26, hy - 18, u), 15 - 2 * u, MANED if k % 2 else MANE)
    for sx in (-1, 1):                                        # oreilles
        d.polygon([(P(hx + sx * 13 - 9), P(hy - 18)), (P(hx + sx * 13 + 9), P(hy - 18)), (P(hx + sx * 15), P(hy - 50))],
                  fill=PBD)
        d.polygon([(P(hx + sx * 13 - 4), P(hy - 20)), (P(hx + sx * 13 + 4), P(hy - 20)), (P(hx + sx * 14), P(hy - 40))],
                  fill=(255, 180, 190))
    ell(d, hx, hy, 34, 30, PBD)
    ell(d, hx, hy - 1, 31, 28, PB)
    ell(d, hx + 22, hy + 16, 25, 19, PSN)                      # museau
    circ(d, hx + 34, hy + 10, 3, (160, 110, 90))
    star(d, hx - 2, hy - 18, 8, 0, (255, 255, 255))           # étoile blanche sur le front
    for k in range(4):                                        # mèche rose
        circ(d, hx - 18 + k * 8, hy - 26 + abs(k - 1.5) * 3, 9, MANE if k % 2 else MANED)
    # nœud jaune dans la crinière
    bx, byy = hx - 28, hy - 22
    for sx in (-1, 1):
        d.polygon([(P(bx), P(byy)), (P(bx + sx * 15), P(byy - 9)), (P(bx + sx * 15), P(byy + 9))], fill=(255, 210, 60))
    circ(d, bx, byy, 5, (235, 170, 40))
    eyes(d, hx + 4, hy - 2, 11, 7, mood, t, 2.1)
    circ(d, hx - 14, hy + 12, 6, (255, 165, 185))
    mouth(d, hx + 24, hy + 26, mood, talk, 8)
    return hx, hy - 50


def cart_y(drop):
    yb = GY - 58 + drop
    return yb, yb - 62


HEAP = [(-74, -6, "a"), (-46, -12, "a"), (-16, -8, "c"), (14, -14, "a"), (44, -8, "a"), (72, -4, "c"),
        (-58, -30, "a"), (-26, -34, "a"), (6, -36, "c"), (40, -30, "a"), (-8, -54, "a"), (22, -52, "a")]
JUMPER = 9                                  # la pomme qui saute sur la tête de Lulu


def apple(d, x, y, r=13):
    circ(d, x, y, r + 2, (170, 35, 45))
    circ(d, x, y, r, (230, 55, 60))
    circ(d, x - r * 0.35, y - r * 0.35, r * 0.3, (255, 160, 160))
    d.line([P(x), P(y - r), P(x + 2), P(y - r - 7)], fill=WOODD, width=P(3))
    ell(d, x + 7, y - r - 4, 6, 3, (90, 180, 80))


def carrot(d, x, y, ang=-0.6, k=1.0):
    ca, sa = math.cos(ang), math.sin(ang)
    tip = (x + 34 * k * ca, y + 34 * k * sa)
    nx, ny = -sa, ca
    d.polygon([(P(x + 8 * k * nx), P(y + 8 * k * ny)), (P(x - 8 * k * nx), P(y - 8 * k * ny)), (P(tip[0]), P(tip[1]))],
              fill=(255, 140, 40))
    for j in (-1, 0, 1):
        d.line([P(x), P(y), P(x - 16 * k * ca + j * 6 * k * nx), P(y - 16 * k * sa + j * 6 * k * ny)],
               fill=(80, 170, 80), width=P(4 * k))


def cart_back(d, cx, drop, t, missing=()):
    """Le chargement de pommes et de carottes (dessiné avant les passagers)."""
    yb, yt = cart_y(drop)
    for i, (dx, dy, kind) in enumerate(HEAP):
        if i in missing:
            continue
        if kind == "a":
            apple(d, cx + dx, yt + dy)
        else:
            carrot(d, cx + dx - 10, yt + dy - 4, -0.4 + 0.3 * (i % 2))


def shafts(d, cx, drop, end):
    yb, yt = cart_y(drop)
    for k, col in ((0, WOODD), (1, WOOD)):
        d.line([P(cx + 98), P(yb - 22 - k), P(end[0]), P(end[1] - k)], fill=col, width=P(8 - 3 * k))


def cart_front(d, cx, drop, t):
    yb, yt = cart_y(drop)
    d.rounded_rectangle([P(cx - 104), P(yt - 4), P(cx + 104), P(yb + 2)], radius=P(10), fill=(150, 40, 50))
    d.rounded_rectangle([P(cx - 100), P(yt), P(cx + 100), P(yb)], radius=P(8), fill=(220, 70, 70))
    for k in (1, 2):
        d.line([P(cx - 96), P(yt + k * 20), P(cx + 96), P(yt + k * 20)], fill=(190, 55, 60), width=P(3))
    d.rectangle([P(cx - 100), P(yt), P(cx + 100), P(yt + 9)], fill=(255, 205, 70))
    for sx in (-1, 1):
        circ(d, cx + sx * 78, yt + 36, 6, (255, 205, 70))
    if drop > 8:                                              # l'essieu sans roue
        circ(d, cx, yb + 8, 8, (90, 70, 60))


def wheel(d, x, y, rot=0.0, squash=1.0):
    rx, ry = 42, 42 * squash
    d.ellipse([P(x - rx), P(y - ry), P(x + rx), P(y + ry)], outline=(100, 62, 40), width=max(1, P(10)))
    d.ellipse([P(x - rx + 3), P(y - ry + 3 * squash), P(x + rx - 3), P(y + ry - 3 * squash)],
              outline=(175, 118, 70), width=max(1, P(5)))
    if squash > 0.35:
        for k in range(6):
            a = rot + k * math.pi / 3
            d.line([P(x), P(y), P(x + 36 * math.cos(a)), P(y + 36 * squash * math.sin(a))], fill=(165, 110, 66),
                   width=max(1, P(6)))
    ell(d, x, y, 10, 10 * max(squash, 0.3), (255, 205, 70))
    ell(d, x, y, 4, 4 * max(squash, 0.3), (190, 140, 40))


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


# ---- la charrette et la ponette
def penny_x(t):
    if t < 44.0:
        return lin(t, 38.4, 44.0, -250, 590)
    if t < 56.0:
        return 590
    if t < 138.6:
        return seg(t, 56.0, 58.0, 590, 830)
    if t < 143.0:
        return seg(t, 138.6, 140.6, 830, 590)
    return seg(t, 143.0, 148.0, 590, 820)


def hitched(t):
    return t < 56.0 or t >= 140.6


def cart_x(t):
    if t < 44.0:
        return penny_x(t) - 260
    if t < 143.0:
        return AXLE
    return penny_x(t) - 260


def penny_state(t):
    """x, flip (tournée vers la gauche), mood, trot, lift"""
    x = penny_x(t)
    flip = 58.0 <= t < 140.6
    mood, trot, lift = "smile", 0.0, 0.0
    if t < 44.0:
        trot, lift = t, abs(math.sin(t * 6)) * 4
        mood = "happy"
    elif t < 47.6:
        mood = "oops"
        lift = hop(t, 44.3, 0.5, 20)
    elif t < 66.0:
        mood = "sad" if (52.6 < t < 56.0 or 62.8 < t < 65.0) else "smile"
        if 56.0 <= t < 58.0:
            trot = t
    elif t < 138.6:
        mood = "smile"
        if 70.8 < t < 74.0 or 95.4 < t < 99.0 or 131.8 < t:
            mood = "happy"
        elif 84.8 < t < 86.6 or 105.0 < t < 113.0:
            mood = "sad"
        elif 67.8 < t < 69.2 or 103.2 < t < 104.4:
            mood = "oops"
    elif t < 140.6:
        mood, trot = "happy", t
    else:
        mood = "happy"
        if 143.0 <= t < 148.0:
            trot, lift = t, abs(math.sin(t * 6)) * 4
        elif t >= 148.0:
            lift = dance(t, 0.3, 6)
    return x, flip, mood, trot, lift


def cart_drop(t, lever_a):
    if t < 44.2:
        return 0.0
    if t < 44.6:
        g = (t - 44.2) / 0.4
        return 30 * ease(g) - 10 * math.sin(math.pi * g)
    if t < 125.8:
        dr = 30.0
        if 88.6 < t < 93.0:                                   # Flutter tire : ça bouge à peine
            dr -= abs(math.sin(t * 20)) * 2
        if 103.2 < t < 103.6:
            dr -= 6 * math.sin(math.pi * (t - 103.2) / 0.4)
        return dr
    if t < 133.4:
        return min(30.0, lever_a - (GY - 58))
    if t < 134.0:
        g = ease((t - 133.4) / 0.6)
        return lerp(-24, 0, g) - 6 * math.sin(math.pi * g)
    return 0.0


def lever(t):
    """Extrémités (A sous la charrette, B côté Nuno) du grand bâton."""
    rest = ((282, GY - 30), (100, GY - 77))
    down = ((282, GY - 82), (100, GY - 12))
    if t < 123.4:
        return None
    if t < 124.0:
        return None
    if t < 125.8:
        return rest
    if t < 126.2:
        g = ease((t - 125.8) / 0.4)
        return tuple((lerp(a[0], b[0], g), lerp(a[1], b[1], g)) for a, b in zip(rest, down))
    if t < 133.4:
        return down
    if t < 133.8:
        g = ease((t - 133.4) / 0.4)
        return tuple((lerp(b[0], a[0], g), lerp(b[1], a[1], g)) for a, b in zip(rest, down))
    return rest


# ---- la roue
def wheel_state(t, ntop):
    """(x, y, rot, squash, mode)   mode : cart / free / stuck / head / gone"""
    if t < 44.2:
        cx = cart_x(t)
        return cx, GY - 42, cx / 42, 1.0, "cart"
    if t < 44.4:
        x, y = arc_pos(t, 44.2, 44.4, (AXLE, GY - 42), (AXLE + 12, GY - 42), 26)
        return x, y, x / 42, 1.0, "free"
    if t < 47.6:
        x = lin(t, 44.4, 47.6, AXLE + 12, STUCK[0])
        return x, GY - 42 - abs(math.sin(t * 9)) * 6, x / 42, 1.0, "free"
    if t < 67.8:
        return STUCK[0], STUCK[1], 0.4, 1.0, "stuck"
    head = (ntop[0], ntop[1] + 4)
    if t < 69.0:
        x, y = arc_pos(t, 67.8, 69.0, STUCK, head, 230)
        return x, y, t * 7, 1.0, "free"
    if t < 77.0:
        return head[0], head[1], 0.2 * math.sin(t * 3), 1.0, "head"
    if t < 77.6:
        x, y = arc_pos(t, 77.0, 77.6, head, (WSTAND, GY - 42), 40)
        return x, y, -t * 5, 1.0, "free"
    if t < 102.4:
        return WSTAND, GY - 42, 0.0, 1.0, "free"
    if t < 103.2:
        x = seg(t, 102.4, 103.2, WSTAND, 472)
        return x, GY - 42, x / 42, 1.0, "free"
    if t < 105.0:
        g = (t - 103.2) / 1.8
        x = lerp(472, WFLAT, ease(g))
        sq = lerp(1.0, 0.22, g * g) + 0.12 * math.sin(g * 20) * (1 - g)
        return x, lerp(GY - 42, GY - 10, g * g), x / 30, max(0.22, sq), "free"
    if t < 127.6:
        return WFLAT, GY - 10, 0.0, 0.22, "free"
    if t < 128.2:
        g = ease((t - 127.6) / 0.6)
        return WFLAT, lerp(GY - 10, GY - 42, g), 0.0, lerp(0.22, 1.0, g), "free"
    if t < 130.4:
        x = seg(t, 128.4, 130.4, WFLAT, AXLE)
        return x, GY - 42, x / 42, 1.0, "free"
    cx = cart_x(t)
    return cx, GY - 42, cx / 42, 1.0, "cart"


# ---- Nuno
NH = 1040                                    # place de Nuno au début
NH2 = 1080                                  # sa place quand Penny est là
RIDE_N, RIDE_L = -45, 42                    # places dans la charrette


def nuno_state(t, lev):
    """x, gy, mood, lean, run, riding"""
    x, gy, mood, lean, run = NH, GY, "happy", 0.0, 0.0
    if t < 13.0:
        gy = GY - hop(t, 0.9, 0.6, 30) - hop(t, 2.6, 0.6, 30)
        if 3.4 < t < 9.4:
            mood = "smile"
    elif t < 17.0:
        if t < 14.0:
            x, run = seg(t, 13.0, 14.0, NH, 1080), t
        elif t < 15.4:
            x = 1080
            gy = GY - hop(t, 14.5, 0.6, 40)
        else:
            x, run = seg(t, 15.4, 16.4, 1080, NH), t
    elif t < 24.2:
        gy = GY - hop(t, 21.0, 0.5, 40) - hop(t, 21.8, 0.5, 40) - hop(t, 22.6, 0.7, 70)
        if t > 23.2:
            mood = "oops"
    elif t < 33.0:
        mood = "oops" if t < 25.2 else "happy"
        if 31.6 < t < 32.4:
            lean = 16 * math.sin(t * 34)
            mood = "closed"
    elif t < 40.0:
        mood = "happy"
    elif t < 66.4:
        x = seg(t, 40.0, 41.0, NH, NH2)
        gy = GY - hop(t, 47.2, 0.5, 70)
        mood = "happy" if t < 47.8 else "smile"
        if 52.6 < t < 62.8:
            mood = "sad" if 54.0 < t < 56.0 else "smile"
        if 62.8 < t < 65.0:
            mood = "sad"
        if 65.0 < t:
            mood = "happy"
    elif t < 74.0:
        if t < 67.4:
            x, run = seg(t, 66.4, 67.4, NH2, 1090), t
        else:
            x = 1090
            if t < 67.8:
                lean = 22 * math.sin(math.pi * (t - 67.4) / 0.4)
            if 69.0 < t < 70.6:
                mood, lean = "dizzy", 10 * math.sin(t * 14)
            elif t > 70.6:
                mood = "happy"
            else:
                mood = "oops"
    elif t < 78.4:
        if t < 77.0:
            x, run = seg(t, 74.0, 77.0, 1090, 570), t
        else:
            x = 570
            lean = -12 * math.sin(math.pi * clamp01((t - 77.0) / 0.6))
    elif t < 119.6:
        x = seg(t, 78.4, 80.4, 570, NH2)
        run = t if t < 80.4 else 0.0
        mood = "smile"
        if 90.0 < t < 99.0 or 113.0 < t:
            mood = "happy"
        elif 105.0 < t < 113.0:
            mood = "sad"
        elif 103.2 < t < 104.4:
            mood = "oops"
    elif t < 125.0:
        if t < 121.4:
            x, run = seg(t, 119.6, 121.4, NH2, 100), t
        elif t < 121.8:
            x = 100
            lean = -6 * math.sin(math.pi * (t - 121.4) / 0.4)
        elif t < 123.4:
            x, run = seg(t, 121.8, 123.4, 100, 200), t
        else:
            x, run = seg(t, 123.4, 124.2, 200, 66), (t if t < 124.2 else 0.0)
    elif t < 133.4:
        if t < 125.8:
            x, y = arc_pos(t, 125.0, 125.8, (66, GY), (100, GY - 77), 90)
            gy = y
        else:
            x, gy = 100, lev[1][1]
            mood = "happy"
    elif t < 141.6:
        if t < 134.0:
            x, y = arc_pos(t, 133.4, 134.0, (100, GY - 12), (80, GY), 60)
            gy = y
        elif t < 140.0:
            x = 80
            gy = GY - hop(t, 135.0, 0.5, 30) - hop(t, 136.0, 0.5, 30)
        else:
            x, run = seg(t, 140.0, 141.4, 80, 190), (t if t < 141.4 else 0.0)
    elif t < 142.2:
        x, gy = arc_pos(t, 141.6, 142.2, (190, GY), (AXLE + RIDE_N, GY - 62), 110)
        return x, gy, "happy", 0.0, 0.0, True
    else:
        cx = cart_x(t)
        gy = GY - 62 - (abs(math.sin(t * 6)) * 4 if t < 148.0 else dance(t, 0.0, 10))
        return cx + RIDE_N, gy, "happy", 0.0, 0.0, True
    return x, gy, mood, lean, run, False


# ---- Lulu
LH = 860
LH2 = 960


def lulu_state(t):
    """x, flip, mood, lift, lean, walk, riding"""
    x, flip, mood, lift, lean, walk = LH, False, "happy", 0.0, 0.0, 0.0
    if t < 40.0:
        lift = 4 * abs(math.sin(t * 4.2 + 1.5)) if t < 9.0 else 0.0
        if 24.2 < t < 25.0:
            mood = "oops"
        if 9.4 < t < 11.2 or 13.0 < t < 17.0:
            mood = "smile"
    elif t < 100.0:
        x = seg(t, 40.0, 41.4, LH, LH2)
        walk = t if t < 41.4 else 0.0
        lift = hop(t, 46.9, 0.6, 60)
        flip = t >= 41.4
        mood = "happy" if t < 47.6 else "smile"
        if 46.2 < t < 47.4:
            mood = "oops"
        if 52.6 < t < 56.0 or 62.8 < t < 65.0:
            mood = "sad"
        if 70.8 < t < 74.4 or 95.0 < t:
            mood = "happy"
    elif t < 126.4:
        flip = True
        if t < 102.2:
            x, walk = seg(t, 100.0, 102.2, LH2, WSTAND + 95), t
        elif t < 103.2:
            x, walk = seg(t, 102.4, 103.2, WSTAND + 95, 472 + 95), t
        else:
            x = 472 + 95
        mood = "happy"
        if 103.2 < t < 105.4:
            mood = "oops"
        elif 105.4 < t < 113.0:
            mood = "sad" if t > 107.0 else "oops"
        if 104.0 < t < 104.5:
            lift = -6 * math.sin(math.pi * (t - 104.0) / 0.5)
    elif t < 141.0:
        if t < 127.4:
            x, walk = seg(t, 126.4, 127.4, 567, WFLAT + 95), t
            flip = False
        elif t < 128.4:
            x, flip = WFLAT + 95, True
        elif t < 130.4:
            x, flip, walk = seg(t, 128.4, 130.4, WFLAT + 95, AXLE + 95), True, t
        else:
            x, flip = AXLE + 95, True
            if t > 134.0:
                lift = hop(t, 134.6, 0.5, 26) + hop(t, 135.6, 0.5, 26)
        mood = "happy"
    elif t < 142.4:
        x, gy = arc_pos(t, 141.8, 142.4, (AXLE + 95, GY), (AXLE + RIDE_L, GY - 62), 90)
        if t < 141.8:
            x, gy = AXLE + 95, GY
        return x, False, "happy", GY - gy, 0.0, 0.0, t >= 141.8
    else:
        cx = cart_x(t)
        lift = 62 + (abs(math.sin(t * 6 + 1)) * 4 if t < 148.0 else dance(t, 0.4, 8))
        return cx + RIDE_L, False, "happy", lift, 0.0, 0.0, True
    return x, flip, mood, lift, lean, walk, False


# ---- Flutter
def HOVER(t):
    return 830 + 40 * math.sin(t * 1.2), 250 + 12 * math.sin(t * 2.6)


SEEW = (1150, 300)
CORNER = (246, GY - 112)
PEG0 = None


def flutter_state(t, ptop):
    """(x, y, wing_speed)"""
    if t < 35.0:
        return None
    if t < 36.6:
        g = (t - 35.0) / 1.6
        a, b = (1340, 140), HOVER(36.6)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 40 * math.sin(g * 7) * (1 - g), 16
    if t < 48.0:
        return HOVER(t) + (14,)
    if t < 49.4:
        return toward(t, 48.0, 49.4, HOVER(48.0), SEEW) + (16,)
    if t < 55.0:
        return SEEW[0] + 20 * math.sin(t * 1.5), SEEW[1] + 8 * math.sin(t * 3), 14
    if t < 56.2:
        return toward(t, 55.0, 56.2, (SEEW[0] + 20 * math.sin(55 * 1.5), SEEW[1]), HOVER(56.2)) + (14,)
    if t < 87.6:
        return HOVER(t) + (14,)
    if t < 88.6:
        return toward(t, 87.6, 88.6, HOVER(87.6), CORNER) + (16,)
    if t < 94.0:
        sh = 3 * math.sin(t * 40) if t < 93.0 else 0
        return CORNER[0] + sh, CORNER[1] - 4 * abs(math.sin(t * 9)), (44 if t < 93.0 else 6)
    seat = (AXLE + 10, GY - 28 - 62 - 66)
    if t < 95.0:
        g = (t - 94.0) / 1.0
        x, y = toward(t, 94.0, 95.0, CORNER, seat)
        return x - 40 * math.sin(g * 2 * math.pi) * (1 - g), y - 60 * math.sin(math.pi * g), 30
    if t < 98.0:
        return seat[0], seat[1], 4
    if t < 99.0:
        return toward(t, 98.0, 99.0, seat, HOVER(99.0)) + (14,)
    if t < 129.0:
        return HOVER(t) + (14,)
    hub = (AXLE + 22, GY - 70)
    if t < 131.0:
        return toward(t, 129.0, 131.0, HOVER(129.0), hub) + (16,)
    if t < 132.4:
        return hub[0] - 6 * math.sin(math.pi * clamp01((t - 131.0) / 0.8)), hub[1], 16
    if t < 133.6:
        return toward(t, 132.4, 133.6, hub, HOVER(133.6)) + (14,)
    if t < 140.0:
        return HOVER(t) + (14,)
    on_head = (ptop[0] - 4, ptop[1] + 10)
    if t < 141.6:
        return toward(t, 140.0, 141.6, HOVER(140.0), on_head) + (14,)
    if t < 150.4:
        return on_head[0], on_head[1], 5
    nose = (SX + 6, SHEAD[1] - 28)
    if t < 152.0:
        return toward(t, 150.4, 152.0, on_head, nose) + (16,)
    if t < 153.0:
        return nose[0], nose[1], 12
    return toward(t, 153.0, 154.0, nose, (1060, 330))[0] + 14 * math.sin(t * 1.5), \
        toward(t, 153.0, 154.0, nose, (1060, 330))[1] + 6 * math.sin(t * 3), 14


# ---- la tête de neige du snow goat
def snow_head_pos(t, ntop):
    """(x, y, k) ou None si dessinée sur la statue normalement."""
    on_nuno = (ntop[0], ntop[1] - 10)
    if t < 22.8:
        return SHEAD[0], SHEAD[1], 1.0
    if t < 23.4:
        return SHEAD[0] + 4 * math.sin(t * 40), SHEAD[1], 1.0
    if t < 24.2:
        x, y = arc_pos(t, 23.4, 24.2, SHEAD, on_nuno, 90)
        return x, y, lerp(1.0, 0.8, (t - 23.4) / 0.8)
    if t < 32.2:
        return on_nuno[0], on_nuno[1], 0.8
    if t < 33.0:
        x, y = arc_pos(t, 32.2, 33.0, on_nuno, SHEAD, 110)
        return x, y, lerp(0.8, 1.0, (t - 32.2) / 0.8)
    return SHEAD[0], SHEAD[1], 1.0


def sparkles(d, t, n=18):
    """Le givre qui scintille sur la neige."""
    for i in range(n):
        r = random.Random(500 + i)
        x, y = r.uniform(20, 1260), r.uniform(612, 712)
        ph = (t * r.uniform(0.3, 0.6) + r.random()) % 1
        if ph < 0.25:
            star(d, x, y, 7 * math.sin(math.pi * ph / 0.25), 0.3, (255, 255, 255))


def dizzy_stars(d, x, y, t):
    for k in range(3):
        a = t * 5 + k * 2.1
        star(d, x + 46 * math.cos(a), y + 12 * math.sin(a), 9, t * 4, (255, 220, 60))


def snow_puff(d, cx, cy, g, n=12, rr=110):
    for i in range(n):
        a = math.pi + i * math.pi / (n - 1)
        circ(d, cx + (40 + rr * g) * math.cos(a), cy + (30 + rr * 0.8 * g) * math.sin(a), 10 * (1 - g) + 1, SNOW)


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    sun(d, t)
    for bx, y, kk, sp in [(380, 150, 0.7, 7), (950, 105, 0.6, 10)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk)
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    sparkles(d, t, 18 if t < 148 else 30)
    tops = {}

    lev = lever(t)
    nx, ngy, nmood, nlean, nrun, nride = nuno_state(t, lev)
    lx, lflip, lmood, llift, llean, lwalk, lride = lulu_state(t)
    px, pflip, pmood, ptrot, plift = penny_state(t)
    cx = cart_x(t)
    drop = cart_drop(t, lev[0][1] if lev else GY)
    nhx, nhy = nx + nlean, ngy - 158                   # centre de la tête de Nuno
    ntop_guess = (nhx, nhy - 72)

    # le bâton : par terre, porté par Nuno, puis levier sur le rocher
    if t < 121.8:
        stick = ((20, GY + 12), (190, GY + 14))
    elif t < 123.4:
        stick = ((nhx - 95, nhy + 30), (nhx + 95, nhy + 30))
    elif lev is None:
        g = ease((t - 123.4) / 0.6)
        a0, b0 = (nhx - 95, nhy + 30), (nhx + 95, nhy + 30)
        rest = ((282, GY - 30), (100, GY - 77))
        stick = ((lerp(b0[0], rest[0][0], g), lerp(b0[1], rest[0][1], g)),
                 (lerp(a0[0], rest[1][0], g), lerp(a0[1], rest[1][1], g)))
    else:
        stick = lev
    carried = 121.8 <= t < 123.4

    def draw_stick():
        (ax, ay), (bx, by) = stick
        d.line([P(ax), P(ay), P(bx), P(by)], fill=WOODD, width=P(14))
        d.line([P(ax), P(ay - 3), P(bx), P(by - 3)], fill=WOOD, width=P(6))
        mx, my = lerp(ax, bx, 0.35), lerp(ay, by, 0.35)
        d.line([P(mx), P(my), P(mx + 10), P(my - 24)], fill=WOODD, width=P(5))
        ell(d, mx + 14, my - 28, 8, 5, (90, 170, 90))

    if not carried:
        draw_stick()

    # le snow goat (tête sur la statue)
    sh = snow_head_pos(t, ntop_guess)
    head_on_statue = t < 23.4 or t >= 33.0
    if head_on_statue:
        snow_head(d, sh[0], sh[1], t >= 14.6, t >= 152.0, sh[2])

    # les brancards, puis Penny
    if hitched(t):
        shaft_end = (px + 30, GY - 98 - plift)
    else:
        shaft_end = (cx + 205, GY - 6)
    if t >= 38.0:
        shafts(d, cx, drop, shaft_end)
        if pflip:
            tops["penny"] = flipped(img, px, lambda dl: pony(dl, px, GY, t, pmood, talking("penny", t), ptrot,
                                                             plift, False))
            d = ImageDraw.Draw(img)
        else:
            tops["penny"] = pony(d, px, GY, t, pmood, talking("penny", t), ptrot, plift, hitched(t))

    def draw_lulu():
        gy, lf = GY, llift
        if lride or 141.8 <= t < 142.4:
            gy, lf = GY - llift, 0.0
        if lflip:
            tops["lulu"] = flipped(img, lx, lambda dl: lamb(dl, lx, gy, t, lmood, talking("lulu", t), False, lf,
                                                            lwalk, llean))
        else:
            tops["lulu"] = lamb(d, lx, gy, t, lmood, talking("lulu", t), False, lf, lwalk, llean)

    def draw_nuno():
        tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)

    # la charrette : chargement, passagers, caisse
    missing = (JUMPER,) if 103.2 <= t < 116.8 else ()
    if 148.6 <= t:
        missing = (0, 3, 4, 7)
    if t >= 38.0:
        cart_back(d, cx, drop, t, missing)
    if nride:
        draw_nuno()
        d = ImageDraw.Draw(img)
    if lride:
        draw_lulu()
        d = ImageDraw.Draw(img)
    ws = wheel_state(t, (nhx, nhy - 66))
    if t >= 38.0:
        cart_front(d, cx, drop, t)
        if ws[4] == "cart":
            wheel(d, ws[0], ws[1], ws[2], ws[3])
    if ws[4] == "stuck":
        wheel(d, ws[0], ws[1], ws[2], ws[3])
        for dx, dy, r in [(-40, 10, 24), (-10, 16, 26), (24, 14, 24), (50, 6, 22)]:
            circ(d, ws[0] + dx, ws[1] + 24 + dy, r + 3, SNOWD)
            circ(d, ws[0] + dx, ws[1] + 24 + dy, r, SNOW)
    elif ws[4] == "free":
        wheel(d, ws[0], ws[1], ws[2], ws[3])

    if not lride:
        draw_lulu()
        d = ImageDraw.Draw(img)
    if not nride:
        draw_nuno()
    if carried:
        draw_stick()

    # chapeaux rigolos : la tête de neige, puis la roue
    if not head_on_statue:
        snow_head(d, sh[0], sh[1], t >= 14.6, False, sh[2])
        if 24.2 <= t < 32.2:
            tops["nuno"] = (tops["nuno"][0], tops["nuno"][1] - 70)
    if ws[4] == "head":
        wheel(d, ws[0], ws[1], ws[2], ws[3])
        tops["nuno"] = (tops["nuno"][0], tops["nuno"][1] - 40)
    # la pomme sur la tête de Lulu
    jx, jy = cx + HEAP[JUMPER][0], cart_y(drop)[1] + HEAP[JUMPER][1]
    lt = tops["lulu"]
    if 103.2 <= t < 104.0:
        x, y = arc_pos(t, 103.2, 104.0, (jx, jy), (lt[0], lt[1] - 2), 120)
        apple(d, x, y)
    elif 104.0 <= t < 116.0:
        apple(d, lt[0], lt[1] - 2 + (3 if 104.0 < t < 104.4 else 0))
        tops["lulu"] = (lt[0], lt[1] - 22)
    elif 116.0 <= t < 116.8:
        x, y = arc_pos(t, 116.0, 116.8, (lt[0], lt[1] - 2), (jx, jy), 100)
        apple(d, x, y)
    # une pomme pour chaque ami
    if t >= 148.6:
        friends = [tops["nuno"], tops["lulu"], tops["penny"]]
        for i, (fx, fy) in enumerate(friends):
            dest = (fx + 46, fy + 76)
            src = (cx + HEAP[(0, 3, 4)[i]][0], cart_y(drop)[1] + HEAP[(0, 3, 4)[i]][1])
            if t < 149.4:
                x, y = arc_pos(t, 148.6 + i * 0.1, 149.4 + i * 0.1, src, dest, 90)
            else:
                x, y = dest
            apple(d, x, y - 3 * math.sin(t * 4 + i))

    fp = flutter_state(t, tops.get("penny", (0, 0)))
    if fp:
        if 129.0 <= t < 131.6:                                # la petite cheville jaune
            d.rounded_rectangle([P(fp[0] - 12), P(fp[1] + 18), P(fp[0] + 12), P(fp[1] + 28)], radius=P(4),
                                fill=(255, 205, 70))
        if 150.4 <= t < 152.0:                                # la carotte pour le nez
            carrot(d, fp[0] - 10, fp[1] + 24, 0.2, 0.9)
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
        if 148.6 <= t:
            apple(d, fp[0] + 34, fp[1] + 30, 9) if t < 150.4 else None

    # ---------------- effets
    if 14.4 < t < 15.4:
        splash_stars(d, SHEAD[0], SHEAD[1] - 40, (t - 14.4) / 1.0, 6, 30)
    if 22.6 < t < 23.6:
        splash_stars(d, nhx, GY - 10, (t - 22.6) / 1.0, 8, 40, (190, 220, 255))
    if 24.2 < t < 25.0:
        splash_stars(d, nhx, nhy - 80, (t - 24.2) / 0.8, 6, 30, (190, 220, 255))
    if 31.8 < t < 32.8:
        snow_puff(d, nhx, nhy - 60, (t - 31.8) / 1.0, 10, 80)
    if 33.0 < t < 34.0:
        splash_stars(d, SHEAD[0], SHEAD[1], (t - 33.0) / 1.0, 6, 30)
    if 35.4 < t < 36.6 and fp:
        splash_stars(d, fp[0], fp[1], (t - 35.4) / 1.2, 6, 26)
    if 44.0 < t < 45.0:
        splash_stars(d, AXLE + 40, GY - 40, (t - 44.0) / 1.0, 8, 40)
    if 47.6 < t < 48.8:
        snow_puff(d, STUCK[0], GY - 30, (t - 47.6) / 1.2)
    if 52.2 < t < 53.4 and fp:
        splash_stars(d, fp[0], fp[1], (t - 52.2) / 1.2, 6, 26)
    if 67.6 < t < 68.8:
        snow_puff(d, 1140, GY - 60, (t - 67.6) / 1.2)
    if 69.0 < t < 70.6:
        dizzy_stars(d, nhx, nhy - 40, t)
    if 77.4 < t < 78.4:
        splash_stars(d, WSTAND, GY - 42, (t - 77.4) / 1.0, 6, 40)
    if 88.6 < t < 93.0 and fp:                                # petites gouttes d'effort
        for k in range(2):
            u = (t * 1.6 + k * 0.5) % 1
            circ(d, fp[0] + (k * 2 - 1) * (30 + 20 * u), fp[1] - 30 + 30 * u, 4, (110, 190, 255))
    if 94.8 < t < 95.8:
        splash_stars(d, AXLE + 10, GY - 150, (t - 94.8) / 1.0, 6, 26)
    if 103.2 < t < 104.2:
        splash_stars(d, 430, GY - 50, (t - 103.2) / 1.0, 8, 30)
    if 105.0 < t < 106.0:
        splash_stars(d, WFLAT, GY - 10, (t - 105.0) / 1.0, 6, 40, (190, 220, 255))
    if 113.0 < t < 114.4:                                     # l'idée de Lulu : le bâton et le rocher brillent
        g = (t - 113.0) / 1.4
        splash_stars(d, 110, GY - 30, g, 8, 40)
    if 125.8 < t < 126.8:
        splash_stars(d, 100, GY - 20, (t - 125.8) / 1.0, 8, 40)
    if 128.0 < t < 129.0:
        splash_stars(d, WFLAT, GY - 42, (t - 128.0) / 1.0, 6, 40)
    if 131.8 < t < 132.8:
        splash_stars(d, AXLE, GY - 42, (t - 131.8) / 1.0, 8, 30)
    if 133.8 < t < 135.4:
        splash_stars(d, AXLE, GY - 120, (t - 133.8) / 1.6, 12, 90)
    if 148.6 < t < 150.0:
        splash_stars(d, cx, GY - 200, (t - 148.6) / 1.4, 12, 100)
    if 152.0 < t < 153.2:
        splash_stars(d, SX + 20, SHEAD[1], (t - 152.0) / 1.2, 8, 40)
    if t > 148.8:                                             # confettis et étoiles pendant la fête
        for i in range(14):
            r = random.Random(i * 13 + 5)
            x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.5 + i)) % 1280
            y = (r.uniform(-100, 400) + (t - 148.8) * r.uniform(40, 70)) % 460 - 20
            star(d, x, y, r.uniform(5, 8), t * 2 + i, RAINB[i % 5])

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "penny", "flutter"):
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
