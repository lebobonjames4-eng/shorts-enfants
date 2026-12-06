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


# ---------------------------------------------------------------- monde : la cascade, un matin de printemps
LX0, NX0, CX0, NX1 = 470, 690, 1050, 625                    # places de Lulu, Nuno, Chip
PX = 900                                           # le petit jardin de Chip (la graine)
FALLX0, FALLX1, FALLTOP, POOLY = 150, 270, 205, 615   # la cascade
BUSHX = 1210
G1, G2, G3 = (115, 195, 90), (130, 208, 100), (155, 222, 120)
ROCK, ROCKD, ROCKL = (150, 140, 178), (122, 112, 152), (178, 170, 205)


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


def flower(d, x, y, r, col):
    for k in range(5):
        a = k * 2 * math.pi / 5
        circ(d, x + r * math.cos(a), y + r * math.sin(a), r * 0.75, col)
    circ(d, x, y, r * 0.6, (255, 215, 60))


def cliff(d):
    pts = [(0, 140), (60, 128), (140, 150), (290, 160), (340, 200), (372, 300), (395, 420), (420, 540),
           (440, 615), (0, 615)]
    d.polygon([(P(x), P(y)) for x, y in pts], fill=ROCK)
    # ombres et reflets dans la roche
    for cx, cy, rx, ry in [(70, 270, 55, 34), (330, 330, 30, 40), (80, 440, 60, 30), (345, 490, 40, 50),
                           (100, 560, 50, 28), (20, 360, 30, 40)]:
        ell(d, cx, cy, rx, ry, ROCKD)
        ell(d, cx - rx * 0.15, cy - ry * 0.2, rx * 0.8, ry * 0.7, ROCK)
        ell(d, cx - rx * 0.35, cy - ry * 0.45, rx * 0.35, ry * 0.18, ROCKL)
    for x0, y0, x1, y1 in [(10, 200, 40, 230), (300, 240, 330, 280), (30, 500, 70, 520), (380, 570, 410, 600)]:
        d.line([P(x0), P(y0), P(x1), P(y1)], fill=ROCKD, width=P(4))
    # herbe et fleurs en haut de la falaise
    d.polygon([(P(0), P(150)), (P(60), P(124)), (P(140), P(146)), (P(290), P(156)), (P(342), P(196)),
               (P(330), P(206)), (P(280), P(176)), (P(140), P(166)), (P(60), P(146)), (P(0), P(172))], fill=G1)
    for x, hh in [(40, 110), (300, 90)]:
        pine(d, x, 156 if x < 100 else 172, hh)
    for x, c in [(95, (255, 150, 190)), (120, (255, 255, 255)), (250, (255, 220, 70)), (325, (190, 140, 240))]:
        flower(d, x, 158, 6, c)


def make_back():
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky_grad(d, (115, 190, 248), (225, 245, 230))
    mountains(d)
    for cx, cy, rx, ry, c in [(640, 612, 380, 75, (150, 210, 115)), (1120, 606, 330, 85, (140, 205, 110))]:
        ell(d, cx, cy, rx, ry, c)
    for x, hh in [(560, 110), (620, 135), (1030, 120), (1100, 150), (1170, 110), (1250, 140)]:
        pine(d, x, 600, hh)
    d.rectangle([0, P(590), int(W * S), int(H * S)], fill=G1)
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)], fill=lerpc(G2, G3, i / 3))
    cliff(d)
    # la mare au pied de la cascade
    ell(d, 225, 622, 225, 30, (70, 150, 220))
    ell(d, 225, 620, 212, 24, (95, 175, 238))
    for x, y, r in [(18, 625, 26), (440, 624, 22), (408, 640, 16), (60, 642, 14)]:
        circ(d, x, y, r, ROCKD)
        circ(d, x - r * 0.25, y - r * 0.3, r * 0.5, ROCKL)
    rng = random.Random(9)
    for _ in range(80):
        x, y = rng.uniform(0, 1280), rng.uniform(652, 718)
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(95, 170, 70), width=P(3))
        d.line([P(x), P(y), P(x + 4), P(y - 8)], fill=(95, 170, 70), width=P(3))
    cols = [(255, 255, 255), (255, 150, 190), (190, 140, 240), (255, 220, 70), (120, 180, 255)]
    for i in range(22):
        x, y = rng.uniform(480, 1280), rng.uniform(684, 716)
        if 790 < x < 1010:
            continue
        flower(d, x, y, rng.uniform(5, 7), cols[i % 5])
    return img


BACK = make_back()


def sun(d, t):
    cx, cy = 1140, 105
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 70 * math.cos(a)), P(cy + 70 * math.sin(a)),
                P(cx + 95 * math.cos(a)), P(cy + 95 * math.sin(a))],
               fill=(255, 205, 60), width=P(8))
    circ(d, cx, cy, 58, (255, 215, 70))
    circ(d, cx, cy, 50, (255, 228, 100))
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


def waterfall(d, t):
    """La cascade qui coule (animée) + l'écume et les ronds dans l'eau."""
    d.polygon([(P(FALLX0 - 8), P(FALLTOP - 12)), (P(FALLX1 + 8), P(FALLTOP - 8)), (P(FALLX1 + 2), P(FALLTOP + 14)),
               (P(FALLX0), P(FALLTOP + 14))], fill=(150, 210, 250))
    d.rectangle([P(FALLX0), P(FALLTOP), P(FALLX1), P(POOLY)], fill=(120, 195, 248))
    d.rectangle([P(FALLX0 + 14), P(FALLTOP), P(FALLX1 - 14), P(POOLY)], fill=(140, 210, 252))
    L = POOLY - FALLTOP
    for i in range(12):
        x = FALLX0 + 10 + (i * 37) % (FALLX1 - FALLX0 - 20)
        y = FALLTOP + (t * 320 + i * 97) % L
        y2 = min(POOLY, y + 50 + (i % 3) * 20)
        d.line([P(x), P(y), P(x), P(y2)], fill=(235, 248, 255), width=P(5))
    for i in range(9):                                   # écume en bas
        x = FALLX0 - 20 + i * 20
        circ(d, x, POOLY - 4 + 5 * math.sin(t * 7 + i * 1.9), 14 + 4 * math.sin(t * 5 + i), (245, 252, 255))
    for k in range(3):                                   # ronds dans l'eau
        u = (t * 0.5 + k / 3) % 1
        rx = 60 + 150 * u
        d.arc([P(210 - rx), P(622 - rx * 0.12), P(210 + rx), P(622 + rx * 0.12)], 0, 180,
              fill=lerpc((230, 245, 255), (95, 175, 238), u), width=P(3))


def bush(d):
    x = BUSHX
    for dx, dy, r, c in [(-65, 665, 46, (70, 150, 75)), (62, 662, 48, (70, 150, 75)), (0, 642, 56, (80, 165, 85)),
                         (-40, 690, 50, (85, 172, 88)), (45, 692, 52, (85, 172, 88))]:
        circ(d, x + dx, dy, r, c)
    d.rectangle([P(x - 105), P(680), P(x + 110), P(720)], fill=(85, 172, 88))
    for dx, dy in [(-30, 620), (20, 600), (60, 650), (-75, 660), (-10, 676), (80, 690)]:
        flower(d, x + dx, dy, 6, (255, 175, 205))


# ---------------------------------------------------------------- objets
def can(img, x, y, tilt=0.0):
    """L'arrosoir vert de Chip, centré en (x, y), incliné de tilt degrés (vers la droite)."""
    sz = P(140)
    lay = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    o = 70

    def q(a, b):
        return (P(o + a), P(o + b))
    d.arc([q(-16, -40), q(16, -6)], 180, 360, fill=(40, 120, 90), width=P(6))
    d.polygon([q(16, 4), q(54, -26), q(58, -20), q(22, 14)], fill=(50, 150, 110))
    d.polygon([q(50, -32), q(64, -24), q(60, -14), q(46, -22)], fill=(40, 120, 90))
    d.rounded_rectangle([q(-24, -18), q(24, 18)], radius=P(7), fill=(60, 175, 125))
    d.rectangle([q(-24, -6), q(24, 0)], fill=(255, 215, 70))
    d.rounded_rectangle([q(-18, -14), q(-8, 12)], radius=P(4), fill=(110, 205, 160))
    circ(d, o - 12, o + 14, 2.5, (30, 70, 55))                # le petit trou
    if tilt:
        lay = lay.rotate(-tilt, resample=Image.NEAREST)
    img.paste(lay, (P(x - o), P(y - o)), lay)


def spout_tip(x, y, tilt):
    a = math.radians(tilt)
    dx, dy = 60, -22
    return x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a)


def drop(d, x, y, r=6):
    circ(d, x, y, r, (90, 175, 245))
    d.polygon([(P(x - r * 0.8), P(y - r * 0.4)), (P(x + r * 0.8), P(y - r * 0.4)), (P(x), P(y - r * 2))],
              fill=(90, 175, 245))
    circ(d, x - r * 0.3, y - r * 0.2, r * 0.3, (220, 240, 255))


def splash(d, x, y, g, n=7, spread=60, up=60):
    for i in range(n):
        a = math.pi * (0.15 + 0.7 * i / max(1, n - 1))
        px = x - math.cos(a) * spread * g
        py = y - math.sin(a) * up * math.sin(math.pi * min(1, g)) * 1.2 + 40 * g * g
        if g < 1:
            drop(d, px, py, 5)


def garden(d, t):
    """Le petit jardin de Chip : la terre sèche, puis mouillée."""
    w = clamp01((t - 118.6) / 1.8)
    soil = lerpc((190, 140, 95), (120, 80, 55), w)
    dark = lerpc((160, 110, 70), (95, 60, 40), w)
    ell(d, PX, 658, 88, 18, dark)
    ell(d, PX, 655, 84, 15, soil)
    if w < 0.6:
        for x0, y0, x1, y1 in [(-50, 652, -30, 660), (-30, 660, -12, 654), (20, 650, 40, 658), (40, 658, 58, 652),
                               (-8, 664, 10, 668)]:
            d.line([P(PX + x0), P(y0), P(PX + x1), P(y1)], fill=dark, width=P(2))
    circ(d, PX, 652, 4, (90, 60, 40))
    # petit panneau avec une fleur dessinée
    sx = PX + 70
    d.rectangle([P(sx - 3), P(600), P(sx + 3), P(660)], fill=(150, 105, 70))
    d.rounded_rectangle([P(sx - 22), P(584), P(sx + 22), P(616)], radius=P(4), fill=(225, 185, 130))
    flower(d, sx, 598, 5, (255, 120, 160))
    d.line([P(sx), P(604), P(sx), P(612)], fill=(80, 150, 60), width=P(2))


RAINBOW = [(255, 90, 100), (255, 150, 50), (255, 215, 60), (110, 200, 90), (80, 160, 245), (150, 110, 230),
           (240, 120, 200)]


def plant(d, t):
    """La pousse puis la grande fleur arc-en-ciel."""
    if t < 121.2:
        return None
    if t < 128.6:
        h = 72 * back((t - 121.2) / 1.2)
    else:
        h = lerp(72, 235, ease((t - 128.6) / 4.8))
    sway = 4 * math.sin(t * 1.6) * min(1, h / 80)
    top = (PX + sway, 652 - h)
    d.line([P(PX), P(652), P(top[0]), P(top[1])], fill=(70, 150, 60), width=P(9))
    if h < 90:
        for sx in (-1, 1):                               # deux petites feuilles de pousse
            ell(d, top[0] + sx * 18, top[1] + 4, 18, 9, (110, 200, 90))
        return top
    for k, fy in enumerate((0.3, 0.55)):                 # feuilles sur la tige
        sx = -1 if k == 0 else 1
        yy = 652 - h * fy
        ell(d, PX + sx * 24, yy, 24, 10, (100, 185, 80))
    ob = back((t - 133.4) / 1.0) if t > 133.4 else 0.0
    if ob <= 0.01:                                       # bouton
        ell(d, top[0], top[1], 16, 22, (90, 170, 75))
        d.pieslice([P(top[0] - 14), P(top[1] - 24), P(top[0] + 14), P(top[1] + 4)], 200, 340,
                   fill=(240, 120, 200))
        return top
    r = 52 * ob
    rot = t * 0.3
    for k in range(7):
        a = rot + k * 2 * math.pi / 7
        circ(d, top[0] + r * math.cos(a), top[1] + r * math.sin(a), r * 0.55, RAINBOW[k])
    circ(d, top[0], top[1], r * 0.55, (255, 220, 70))
    circ(d, top[0], top[1], r * 0.46, (255, 232, 110))
    if ob > 0.6:                                         # la fleur sourit
        for sx in (-1, 1):
            circ(d, top[0] + sx * 9, top[1] - 5, 3.5, INK)
        d.arc([P(top[0] - 11), P(top[1] - 2), P(top[0] + 11), P(top[1] + 14)], 20, 160, fill=INK, width=P(3))
        circ(d, top[0] - 17, top[1] + 5, 4, (255, 160, 150))
        circ(d, top[0] + 17, top[1] + 5, 4, (255, 160, 150))
    return top


POPS = []
_r = random.Random(42)
for _i in range(34):
    if _i % 4 == 3:                                       # en haut de la falaise
        _x, _y = _r.uniform(20, 330), _r.uniform(150, 168)
    else:
        _x, _y = _r.uniform(470, 1250), _r.uniform(600, 626)
        if 830 < _x < 980:
            _x += 170
    POPS.append((_x, _y, 136.4 + _i * 0.1 + _r.uniform(0, 0.4), _r.uniform(8, 12)))


def pop_flowers(d, t):
    cols = [(255, 120, 170), (255, 215, 60), (120, 180, 255), (190, 140, 240), (255, 160, 70), (255, 255, 255)]
    for i, (x, y, t0, r) in enumerate(POPS):
        if t > t0:
            g = back((t - t0) / 0.4)
            d.line([P(x), P(y + 6), P(x), P(y - 14 * g)], fill=(70, 150, 60), width=P(4))
            flower(d, x, y - 14 * g, r * g, cols[i % 6])


def splash_stars_at(d, c, t, t0, dur=1.4, n=8, r=30):
    if t0 < t < t0 + dur:
        splash_stars(d, c[0], c[1] - 10, (t - t0) / dur, n, r)


def petals(d, t, t0, n=36):
    cols = RAINBOW
    for i in range(n):
        r = random.Random(i * 17 + 3)
        ts = t0 + r.uniform(0, 6)
        if t < ts:
            continue
        a = t - ts
        x = (r.uniform(-200, 600) + a * r.uniform(90, 160)) % 1500 - 100
        y = r.uniform(140, 520) + 30 * math.sin(a * 2 + i)
        ell(d, x, y, 7 * abs(math.cos(a * 3 + i)) + 2, 5, cols[i % 7])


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
        x = 700 + rad * math.cos(ang) * 1.2
        y = 300 + rad * 0.5 * math.sin(ang) - 60
        if i % 3 == 0:
            star(d, x, y, 9, a * 3 + i, cols[i % 6])
        else:
            ell(d, x, y, 7 * abs(math.cos(a * 4 + i)) + 2, 5, cols[i % 6])


# ---------------------------------------------------------------- l'invité : Chip le petit tamia
CB, CBD, CC, CDK = (200, 130, 75), (170, 102, 55), (255, 236, 208), (95, 60, 45)
KER = (55, 175, 170)


def chipmunk(d, x, fy, t, mood="smile", talk=0.0, walk=0.0, arms="down", lift=0.0):
    """Chip le petit tamia (de face). Renvoie (haut de tête, centre des mains)."""
    fy = fy - lift
    # grosse queue touffue (à droite) avec une rayure foncée
    sway = 6 * math.sin(t * 2.4)
    for k in range(8):
        u = k / 7
        cx = x + 34 + 34 * math.sin(u * 2.2) + sway * u
        cy = fy - 22 - 110 * u
        r = 15 + 8 * math.sin(math.pi * u)
        circ(d, cx, cy, r + 2, CBD)
        circ(d, cx, cy, r, CB)
        circ(d, cx, cy, r * 0.35, CDK)
    by = fy - 50
    for sx in (-1, 1):
        lf = max(0, math.sin(walk * 13 + (0 if sx < 0 else math.pi))) * 7 if walk else 0
        ell(d, x + sx * 16, fy - 6 - lf, 14, 7, CDK)
        d.rectangle([P(x + sx * 16 - 7), P(by + 10 - lf), P(x + sx * 16 + 7), P(fy - 8 - lf)], fill=CBD)
    ell(d, x, by, 32, 38, CBD)
    ell(d, x, by - 1, 30, 36, CB)
    ell(d, x, by + 6, 18, 26, CC)
    for sx in (-1, 1):                                   # rayures sur les côtés
        d.arc([P(x + sx * 22 - 8), P(by - 26), P(x + sx * 22 + 8), P(by + 22)], 60 if sx > 0 else 120,
              300 if sx > 0 else 420, fill=CDK, width=P(4))
    hy = by - 60
    hx = x
    hand = (x, by + 2)
    hands = []
    for sx in (-1, 1):
        sh = (x + sx * 24, by - 18)
        if arms == "hold":
            hd = (x + sx * 20, by + 2)
        elif arms == "cheer":
            hd = (x + sx * 44, by - 66 + 6 * math.sin(t * 8 + sx))
        elif arms == "wave" and sx > 0:
            hd = (x + 44, by - 60 + 10 * math.sin(t * 9))
        elif arms == "head":
            hd = (x + sx * 30, by - 76)
        else:
            hd = (x + sx * 32, by + 12)
        d.line([P(sh[0]), P(sh[1]), P(hd[0]), P(hd[1])], fill=CBD, width=P(13))
        d.line([P(sh[0]), P(sh[1]), P(hd[0]), P(hd[1])], fill=CB, width=P(9))
        circ(d, hd[0], hd[1], 7, CDK)
        hands.append(hd)
    # foulard turquoise à pois
    d.polygon([(P(hx - 26), P(hy + 26)), (P(hx + 26), P(hy + 26)), (P(hx), P(hy + 50))], fill=KER)
    for dx, dy in [(-12, 31), (10, 31), (0, 41)]:
        circ(d, hx + dx, hy + dy, 2.5, (255, 255, 255))
    # oreilles rondes
    for sx in (-1, 1):
        circ(d, hx + sx * 24, hy - 26, 12, CBD)
        circ(d, hx + sx * 24, hy - 26, 7, (255, 185, 180))
    circ(d, hx, hy, 34, CBD)
    circ(d, hx, hy - 1, 32, CB)
    # rayures sur le front
    d.line([P(hx), P(hy - 32), P(hx), P(hy - 12)], fill=CDK, width=P(6))
    for sx in (-1, 1):
        d.line([P(hx + sx * 11), P(hy - 29), P(hx + sx * 8), P(hy - 14)], fill=CDK, width=P(4))
    # joues rebondies et museau
    for sx in (-1, 1):
        ell(d, hx + sx * 17, hy + 12, 17, 13, CC)
    ell(d, hx, hy + 14, 12, 10, CC)
    ell(d, hx, hy + 6, 6, 4, (210, 110, 120))
    eyes(d, hx, hy - 4, 13, 6, mood, t, 0.7)
    mouth(d, hx, hy + 17, mood, talk, 6)
    if mood in ("happy", "smile") and talk < 0.02:
        d.rectangle([P(hx - 3), P(hy + 19), P(hx + 3), P(hy + 24)], fill=(255, 255, 255))   # petites dents
    br = 6
    circ(d, hx - 25, hy + 6, br, (255, 160, 150))
    circ(d, hx + 25, hy + 6, br, (255, 160, 150))
    if arms == "hold":
        hand = ((hands[0][0] + hands[1][0]) / 2, hands[0][1])
    return (hx, hy - 40), hand


# ---------------------------------------------------------------- états des personnages
def arc_pos(t, t0, t1, a, b, h):
    g = clamp01((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) - h * math.sin(math.pi * g)


def nuno_state(t):
    """nx, gy, mood, lean, run, wet"""
    nx, gy, mood, lean, run, wet = NX0, GY, "happy", 0.0, 0.0, 0.0
    if t < 4.6:
        if 0.6 < t < 3.6:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.5)) * 40
    elif t < 11.6:
        mood = "happy"
    elif t < 12.5:                                       # il court se cacher derrière le buisson
        nx, run = lerp(NX0, BUSHX, ease((t - 11.6) / 0.9)), t
    elif t < 18.4:
        nx, gy, mood = BUSHX, GY + 90, "happy"
        lean = 4 * math.sin(t * 2)
    elif t < 19.8:
        nx = BUSHX
        g = (t - 18.4) / 0.35
        gy = GY - 40 * math.sin(math.pi * min(1, g)) if g < 1 else GY
    elif t < 21.2:
        nx, run = lerp(BUSHX, NX0, ease((t - 19.8) / 1.4)), t
    elif t < 52.8:
        mood = "smile"
        if 28.6 < t < 31.6 or 44.0 < t < 51.8:
            mood = "sad"
        if 21.2 < t < 23.4:
            mood = "happy"
    elif t < 53.8:
        nx, run = lerp(NX0, 960, ease((t - 52.8) / 1.0)), t
    elif t < 54.2:
        nx = 960
    elif t < 55.6:
        nx, run = lerp(960, 210, ease((t - 54.2) / 1.4)), t
    elif t < 56.4:
        nx, mood, wet = 210, "closed", clamp01((t - 55.8) / 0.4)
    elif t < 59.0:
        nx, run, wet = lerp(210, 840, (t - 56.4) / 2.6), t, 1.0
        for t0 in (57.0, 57.9):
            if t0 < t < t0 + 0.7:
                gy -= 90 * math.sin(math.pi * (t - t0) / 0.7)
    elif t < 68.2:
        nx, wet = 840, 1.0 if t < 67.0 else 0.0
        mood = "oops" if t < 65.2 else "happy"
        if 66.0 < t < 67.0:
            lean, mood = 14 * math.sin(t * 30), "closed"
    elif t < 69.4:
        nx, run = lerp(840, NX1, ease((t - 68.2) / 1.2)), t
    elif t < 112.4:
        nx = NX1
        mood = "smile"
        if 76.2 < t < 78.3:                              # la goutte sur le nez : atchoum !
            mood = "closed"
            lean = -6 * clamp01((t - 76.8) / 1.2)
        elif 78.3 < t < 78.8:
            mood, lean = "oops", 10
        elif 78.8 < t < 89.0 or 97.0 < t < 99.4 or t > 105.0:
            mood = "happy"
        if 99.4 < t < 102.6:
            mood = "sad"
    elif t < 114.4:
        nx, run = lerp(NX1, 780, ease((t - 112.4) / 2.0)), t
    elif t < 125.0:
        nx = 780
        mood = "happy"
        if 118.3 < t < 120.6:
            lean = 10
    else:
        nx = 780
        mood = "happy"
        if 128.4 < t < 129.6 or t > 141.0:
            gy -= bounce(t, 6, 16)
        if t > 141.0:
            lean = 8 * math.sin(t * 3)
    return nx, gy, mood, lean, run, wet


def lulu_state(t):
    """lx, gy, mood, lift, lean, walk, flip"""
    lx, gy, mood, lift, lean, walk, flip = LX0, GY, "happy", 0.0, 0.0, 0.0, False
    if t < 5.0:
        lift = bounce(t + 0.5, 3, 8)
    elif t < 24.0:
        if 12.6 < t < 18.4:                              # elle cherche Nuno
            flip = 12.6 < t < 14.6 or 16.4 < t < 18.0
            mood = "smile"
        if 19.9 < t < 21.3:
            lift = bounce(t, 6, 10)
    elif t < 91.5:
        mood = "smile"
        if 28.6 < t < 31.6 or 44.0 < t < 51.8:
            mood = "sad"
        elif 56.9 < t < 58.4:
            mood, lean = "oops", -4
        elif 63.4 < t < 68.6 or 78.4 < t < 89.0:
            mood = "happy"
        if 89.8 < t < 91.3:
            lift = bounce(t, 5, 8)
    elif t < 93.5:
        lx, walk, flip = lerp(LX0, 300, ease((t - 91.5) / 2.0)), t, True
    elif t < 94.5:
        lx, flip, mood = 300, True, "closed"
    elif t < 99.4:
        lx, walk, mood = lerp(300, 800, (t - 94.5) / 4.9), t * 0.6, "smile"
    elif t < 112.8:
        lx = 800
        mood = "sad" if t < 103.0 else ("smile" if t < 106.3 else "happy")
        if 108.3 < t < 109.9:
            lift = bounce(t, 7, 12)
    elif t < 115.0:
        lx, walk, flip = lerp(800, 500, ease((t - 112.8) / 2.2)), t, True
    elif t < 125.0:
        lx = 500
    else:
        lx = 500
        if 140.6 < t < 141.4 or t > 141.0:
            lift = bounce(t + 0.3, 6, 14)
    return lx, gy, mood, lift, lean, walk, flip


def chip_state(t):
    """cx, mood, walk, arms, lift"""
    cx, mood, walk, arms, lift = CX0, "smile", 0.0, "hold", 0.0
    if t < 24.4:
        return 1420, "sad", 0.0, "hold", 0.0
    if t < 28.6:
        cx, walk, mood = lerp(1420, CX0, ease((t - 24.4) / 4.2)), t, "sad"
    elif t < 35.6:
        mood = "sad"
    elif t < 53.8:
        mood = "sad" if 43.8 < t < 51.8 else "smile"
    elif t < 59.8:
        arms = "down"
        mood = "oops" if t > 57.8 else "happy"
    elif t < 69.0:
        arms = "down"
        mood = "sad" if t < 63.6 else "happy"
        if 65.3 < t < 66.8:
            arms = "head"
    elif t < 89.6:
        arms, mood = "down", "smile"
        if 78.4 < t < 89.6:
            mood = "happy"
            if 80.6 < t < 86.0:
                arms = "head"
    elif t < 111.8:
        arms = "down"
        mood = "sad" if 99.4 < t < 104.6 else ("happy" if t > 104.6 else "smile")
        if 106.3 < t < 107.8:
            arms, lift = "cheer", bounce(t, 7, 12)
    elif t < 115.2:
        cx, walk, mood = lerp(CX0, 230, ease((t - 111.8) / 3.4)), t, "happy"
        arms = "down" if t < 112.6 else "hold"
    elif t < 116.4:
        cx, mood = 230, "closed" if t < 115.8 else "happy"
    elif t < 120.8:
        cx, arms, mood = 230, "down", "happy"
    elif t < 123.2:
        cx, walk, arms, mood = lerp(230, CX0, ease((t - 120.8) / 2.4)), t, "down", "happy"
    else:
        mood, arms = "happy", "down"
        if 123.6 < t < 124.8 or 134.4 < t < 136.0:
            arms = "cheer"
        if 146.8 < t:
            arms = "wave"
        if t > 141.0:
            lift = bounce(t + 0.6, 6, 14)
    return cx, mood, walk, arms, lift


def flutter_state(t, ntop, chtop, canp):
    hover = (560 + 40 * math.sin(t * 1.2), 300 + 15 * math.sin(t * 2.6))
    high = (620 + 25 * math.sin(t * 1.5), 190 + 10 * math.sin(t * 3))
    fall = (FALLX1 + 40, 380 + 10 * math.sin(t * 5))
    onchip = (chtop[0] + 4 * math.sin(t * 6), chtop[1] + 12)
    if t < 19.6:
        return None
    if t < 21.6:
        g = ease((t - 19.6) / 2.0)
        return lerp(-60, hover[0], g), lerp(220, hover[1], g) + 30 * math.sin(g * 7)
    if t < 70.4:
        return hover
    if t < 71.8:
        g = ease((t - 70.4) / 1.4)
        return lerp(hover[0], fall[0], g), lerp(hover[1], fall[1], g)
    if t < 72.4:
        return fall
    if t < 76.0:                                         # elle porte la goutte vers le jardin
        g = ease((t - 72.4) / 3.6)
        return lerp(fall[0], ntop[0], g), lerp(fall[1], ntop[1] - 120, g) + 8 * math.sin(t * 5)
    if t < 78.4:
        return ntop[0] + 6 * math.sin(t * 3), ntop[1] - 120
    if t < 80.6:                                         # atchoum ! elle part en loopings
        g = (t - 78.4) / 2.2
        a = g * 4 * math.pi
        bx, by = lerp(ntop[0], onchip[0], ease(g)), lerp(ntop[1] - 120, onchip[1], ease(g))
        return bx + 70 * math.sin(a) * (1 - g), by - 60 * (1 - math.cos(a)) * (1 - g)
    if t < 88.4:
        return onchip
    if t < 90.0:
        g = ease((t - 88.4) / 1.6)
        return lerp(onchip[0], hover[0], g), lerp(onchip[1], hover[1], g) - 40 * math.sin(math.pi * g)
    if t < 101.6:
        return hover
    if t < 102.8:
        g = ease((t - 101.6) / 1.2)
        return lerp(hover[0], 820, g), lerp(hover[1], 300, g)
    if t < 110.0:
        return 820 + 8 * math.sin(t * 2), 300 + 8 * math.sin(t * 3)
    if t < 112.6:
        return 820 + 8 * math.sin(t * 2), 300 + 8 * math.sin(t * 3)
    if t < 115.0:                                        # elle va boucher le trou
        g = ease((t - 112.6) / 2.4)
        return lerp(820, canp[0] - 12, g), lerp(300, canp[1] + 20, g)
    if t < 121.0:
        return canp[0] - 12, canp[1] + 20
    if t < 122.6:
        g = ease((t - 121.0) / 1.6)
        return lerp(canp[0] - 12, high[0], g), lerp(canp[1] + 20, high[1], g)
    if t < 141.0:
        return high
    a = (t - 141.0) * 1.1
    g = ease((t - 141.0) / 1.5)
    return lerp(high[0], 680 + 300 * math.sin(a), g), lerp(high[1], 260 + 50 * math.sin(2 * a), g)


def lamb_draw(img, d, x, gy, t, mood, talk, lift, walk, lean, flip):
    if not flip:
        return lamb(d, x, gy, t, mood, talk, False, lift, walk, lean)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    top = lamb(dl, W - x, gy, t, mood, talk, False, lift, walk, lean)
    lay = lay.transpose(Image.FLIP_LEFT_RIGHT)
    img.paste(lay, (0, 0), lay)
    return (W - top[0], top[1])


def can_state(t, ntop, ltop, lflip, chand, chip_x):
    """Position de l'arrosoir : (x, y, inclinaison) ou None."""
    nm = (ntop[0] + 30, ntop[1] + 134)                   # dans la bouche de Nuno
    lm = (ltop[0] + (-26 if lflip else 26), ltop[1] + 104)  # dans la bouche de Lulu
    ch = (chand[0], chand[1] - 4)                        # dans les mains de Chip
    if t < 53.8:
        return ch[0], ch[1], 0.0
    if t < 54.2:
        p = arc_pos(t, 53.8, 54.2, ch, nm, 40)
        return p[0], p[1], 0.0
    if t < 59.0:
        sw = 10 * math.sin(t * 12) if 56.4 < t else 0
        return nm[0], nm[1], sw
    if t < 60.4:
        return nm[0] + 20, nm[1], 50 * ease((t - 59.0) / 0.4)
    if t < 90.9:
        return nm[0], nm[1], 0.0
    if t < 91.4:
        p = arc_pos(t, 90.9, 91.4, nm, lm, 60)
        return p[0], p[1], 0.0
    if t < 99.4:
        sw = 5 * math.sin(t * 6) if 94.5 < t else 0
        return lm[0], lm[1], sw
    if t < 101.0:
        return lm[0] + 10, lm[1], 50 * ease((t - 99.4) / 0.5)
    if t < 112.6:
        return lm[0], lm[1], 0.0
    if t < 112.9:
        p = arc_pos(t, 112.6, 112.9, lm, ch, 30)
        return p[0], p[1], 0.0
    if t < 116.4:
        return ch[0], ch[1], 0.0
    if t < 116.9:
        p = arc_pos(t, 116.4, 116.9, ch, lm, 70)
        return p[0], p[1], 0.0
    if t < 117.6:
        return lm[0], lm[1], 0.0
    if t < 118.1:
        p = arc_pos(t, 117.6, 118.1, lm, nm, 70)
        return p[0], p[1], 0.0
    if t < 120.6:
        return nm[0] + 30, nm[1] - 4, 45 * ease((t - 118.1) / 0.3)
    if t < 121.0:
        return nm[0] + 30, nm[1] - 4, 45 * (1 - ease((t - 120.6) / 0.4))
    if t < 121.5:
        p = arc_pos(t, 121.0, 121.5, (nm[0] + 30, nm[1] - 4), (640, 630), 50)
        return p[0], p[1], 0.0
    return 640, 630, 0.0


def scene(t, with_sun=True):
    img = BACK.copy()
    d = ImageDraw.Draw(img)
    sun(d, t)
    for base, y, k, sp in [(500, 150, 0.8, 10), (1000, 230, 0.7, 14)]:
        x = (base + t * sp) % 1700 - 200
        plain_cloud(d, x, y, k)
    waterfall(d, t)
    garden(d, t)
    ptop = plant(d, t)
    pop_flowers(d, t)

    nx, ngy, nmood, nlean, nrun, nwet = nuno_state(t)
    lx, lgy, lmood, llift, llean, lwalk, lflip = lulu_state(t)
    cx, cmood, cwalk, carms, clift = chip_state(t)

    def draw_chip():
        return chipmunk(d, cx, GY, t, cmood, talking("chip", t), cwalk, carms, clift)

    def draw_lulu():
        return lamb_draw(img, d, lx, lgy, t, lmood, talking("lulu", t), llift, lwalk, llean, lflip)

    def draw_nuno():
        return goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, nwet, nrun)

    chip_front = 111.8 < t < 123.2
    lulu_front = 94.5 < t < 115.0
    if not chip_front:
        chtop, chand = draw_chip()
    if not lulu_front:
        ltop = draw_lulu()
    ntop = draw_nuno()
    if lulu_front:
        ltop = draw_lulu()
    if chip_front:
        chtop, chand = draw_chip()
    bush(d)

    # ---------------- l'arrosoir
    cp = can_state(t, ntop, ltop, lflip, chand, cx)
    can(img, cp[0], cp[1], cp[2])
    d = ImageDraw.Draw(img)
    # remplissage sous la cascade
    for t0, t1 in [(55.6, 56.4), (93.5, 94.5), (115.2, 115.8)]:
        if t0 < t < t1:
            for i in range(4):
                u = ((t - t0) * 2 + i / 4) % 1
                drop(d, cp[0] - 30 + 20 * i, cp[1] - 30 + 30 * u, 5)
            ell(d, cp[0], cp[1] - 22, 44, 10, (235, 248, 255))
    # Nuno court trop vite : l'eau éclabousse partout
    if 56.6 < t < 58.8:
        for k in range(3):
            t0 = 56.6 + k * 0.7
            if t0 < t < t0 + 0.9:
                splash(d, cp[0], cp[1] - 20, (t - t0) / 0.9, 6, 70, 50)
    if 57.0 < t < 58.2:                                   # quelques gouttes sur Lulu
        for i in range(4):
            u = ((t - 57.0) * 1.5 + i / 4) % 1
            drop(d, ltop[0] - 30 + 22 * i, ltop[1] + 10 + 60 * u, 4)
    # l'arrosoir vide : une seule goutte
    for t0, ok in [(59.4, 1), (99.8, 1)]:
        if t0 < t < t0 + 0.6 and ok:
            st = spout_tip(cp[0], cp[1], cp[2])
            g = (t - t0) / 0.6
            drop(d, st[0], lerp(st[1], 650, g * g), 5)
    # Lulu : le trou fait goutte à goutte
    if 94.5 < t < 99.4:
        for i in range(5):
            u = ((t - 94.5) * 1.3 + i / 5) % 1
            hx_ = cp[0] - 12 - 60 * u * 0.3
            drop(d, hx_, lerp(cp[1] + 18, 645, u), 4)
        for i in range(8):                                # petite traînée de gouttes par terre
            px = lerp(300, cp[0], i / 8)
            if px < cp[0] - 20:
                ell(d, px, 652, 6, 2, (110, 185, 240))
    # on verse sur la graine
    if 118.3 < t < 120.6:
        st = spout_tip(cp[0], cp[1], cp[2])
        for i in range(6):
            u = ((t - 118.3) * 2.2 + i / 6) % 1
            px = lerp(st[0], PX, u)
            py = st[1] + (650 - st[1]) * u * u
            drop(d, px, py, 5)
        splash(d, PX, 650, ((t - 118.3) * 2) % 1, 5, 40, 30)

    # ---------------- la goutte de Flutter
    fp0 = flutter_state(t, ntop, chtop, cp)
    if 72.4 < t < 76.2 and fp0:
        drop(d, fp0[0], fp0[1] + 34, 6)
    if 76.2 <= t < 76.8:
        g = (t - 76.2) / 0.6
        drop(d, ntop[0], lerp(ntop[1] - 86, ntop[1] + 76, g * g), 6)
    if 76.8 <= t < 78.3:
        drop(d, ntop[0], ntop[1] + 80, 5)
    if 78.3 < t < 79.3:                                  # atchoum !
        g = (t - 78.3) / 1.0
        for i in range(6):
            a = -math.pi / 2 + (i - 2.5) * 0.35
            circ(d, ntop[0] + math.cos(a) * 140 * g, ntop[1] + 70 + math.sin(a) * 140 * g, 10 * (1 - g) + 2,
                 (235, 248, 255))

    # ---------------- Flutter
    fp = fp0
    ftop = None
    if fp:
        k = 0.85 if 114.0 < t < 121.4 else 1.3
        ftop = butterfly(d, fp[0], fp[1], t, k, (255, 140, 40), (255, 210, 70), True, talking("flutter", t),
                         6 if k < 1 else 14)

    # ---------------- effets
    splash_stars_at(d, ntop, t, 18.4, 1.2, 8, 30)
    splash_stars_at(d, chtop, t, 106.3, 1.4)
    splash_stars_at(d, ltop, t, 108.3, 1.6)
    if ptop:
        splash_stars_at(d, ptop, t, 121.2, 1.4, 8, 30)
        splash_stars_at(d, ptop, t, 133.4, 1.8, 10, 60)
    if t > 134.4:
        petals(d, t, 134.4, 28)
    if t > 141.0:
        confetti(d, t, 141.0, 34)

    ANCHORS["nuno"] = ntop
    ANCHORS["lulu"] = ltop
    ANCHORS["chip"] = chtop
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
