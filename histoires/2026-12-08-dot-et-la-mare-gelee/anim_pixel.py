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



# ---------------------------------------------------------------- monde : la mare gelée, un matin d'hiver
ICX, ICY, IRX, IRY = 760, 660, 420, 60      # la mare gelée (la glace)
SNOW, SNOWD, SNOWL = (244, 248, 255), (165, 186, 228), (255, 255, 255)
ICE, ICED, ICEL, ICESH = (188, 224, 248), (140, 190, 230), (236, 248, 255), (160, 200, 235)
BANKX = 1200                                # le gros tas de neige à droite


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
            k = 0.4
            d.polygon([(P(px - wv * k), P(py + (base - py) * k)), (P(px + wv * k), P(py + (base - py) * k)),
                       (P(px), P(py))], fill=(250, 250, 255))


def snowy_pine(d, x, y, h, col=(50, 120, 90)):
    d.rectangle([P(x - 7), P(y - 16), P(x + 7), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.6 - k * 0.13) * h
        y0 = y - 12 - k * h * 0.26
        tip = (x, y0 - h * 0.42)
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(tip[0]), P(tip[1]))],
                  fill=lerpc(col, (80, 160, 110), k * 0.25))
        d.polygon([(P(x - w * 0.3), P(y0 - h * 0.17)), (P(x + w * 0.3), P(y0 - h * 0.17)),
                   (P(tip[0]), P(tip[1]))], fill=SNOW)
        for sx in (-1, 1):
            ell(d, x + sx * w * 0.38, y0 - 3, w * 0.13, 5, SNOW)


def barn(d, x, y):
    d.rectangle([P(x - 45), P(y - 55), P(x + 45), P(y)], fill=(200, 70, 70))
    d.polygon([(P(x - 55), P(y - 52)), (P(x + 55), P(y - 52)), (P(x), P(y - 95))], fill=SNOW)
    d.rectangle([P(x - 14), P(y - 34), P(x + 14), P(y)], fill=(250, 240, 230))
    d.rectangle([P(x - 10), P(y - 30), P(x + 10), P(y)], fill=(160, 50, 55))
    circ(d, x, y - 68, 7, (255, 225, 120))


def cattail(d, x, y, h, lean=0):
    d.line([P(x), P(y), P(x + lean), P(y - h)], fill=(110, 140, 90), width=P(4))
    ell(d, x + lean * 0.8, y - h * 0.78, 6, 16, (130, 85, 55))
    ell(d, x + lean * 0.8, y - h * 0.78 - 14, 6, 4, SNOW)          # un petit chapeau de neige


def make_back(top, bot, tint):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky_grad(d, top, bot)
    mountains(d)
    for cx, cy, rx, ry in [(560, 606, 380, 70), (1120, 610, 260, 60)]:
        ell(d, cx, cy, rx, ry, lerpc((228, 236, 250), tint, 0.5))
    for x, hh in [(470, 110), (540, 140), (650, 120), (1000, 120), (1080, 150), (1170, 110), (300, 100)]:
        snowy_pine(d, x, 600, hh)
    barn(d, 140, 596)
    d.rectangle([0, P(590), int(W * S), int(H * S)], fill=lerpc((232, 240, 252), tint, 0.5))
    for i in range(4):
        d.rectangle([0, P(612 + i * 26), int(W * S), int(H * S)],
                    fill=lerpc(lerpc((236, 243, 255), (250, 252, 255), i / 3), tint, 0.35))
    # la mare gelée
    ell(d, ICX, ICY + 3, IRX + 8, IRY + 7, lerpc(ICED, tint, 0.2))
    ell(d, ICX, ICY, IRX, IRY, lerpc(ICE, tint, 0.2))
    ell(d, ICX + 30, ICY + 10, IRX * 0.8, IRY * 0.6, lerpc((200, 232, 252), tint, 0.2))
    for x0, y0, ln in [(520, 628, 90), (640, 690, 120), (880, 640, 100), (1000, 680, 70), (760, 612, 60)]:
        d.line([P(x0), P(y0), P(x0 + ln), P(y0 - 10)], fill=ICEL, width=P(4))
        d.line([P(x0 + ln * 0.2), P(y0 + 8), P(x0 + ln * 0.6), P(y0 + 3)], fill=ICEL, width=P(3))
    for x, lean in [(372, -8), (390, 4), (1150, 6), (1168, -6)]:
        cattail(d, x, 640, 90 + (x % 3) * 10, lean)
    rng = random.Random(9)
    for _ in range(30):                                     # petites ombres bleues dans la neige
        x, y = rng.uniform(0, 1280), rng.uniform(640, 715)
        if ((x - ICX) / (IRX + 30)) ** 2 + ((y - ICY) / (IRY + 20)) ** 2 > 1:
            ell(d, x, y, rng.uniform(14, 30), 3, lerpc((210, 224, 246), tint, 0.3))
    return img


BACK_MORN = make_back((140, 150, 220), (255, 205, 200), (255, 228, 236))
BACK_DAY = make_back((110, 180, 245), (225, 238, 255), (235, 242, 255))
_BACKS = {}


def back_at(u):
    k = int(round(clamp01(u) * 6))
    if k not in _BACKS:
        _BACKS[k] = Image.blend(BACK_MORN, BACK_DAY, k / 6)
    return _BACKS[k].copy()


def sun(d, t, u):
    cx, cy = 230, 200 - 90 * u
    c1 = lerpc((255, 170, 90), (255, 215, 70), u)
    c2 = lerpc((255, 195, 120), (255, 228, 100), u)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 70 * math.cos(a)), P(cy + 70 * math.sin(a)),
                P(cx + (82 + 13 * u) * math.cos(a)), P(cy + (82 + 13 * u) * math.sin(a))], fill=c1, width=P(8))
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
    """Le gros tas de neige moelleux au bord de la mare, à droite."""
    for cx, cy, rx, ry in [(BANKX, 640, 110, 56), (BANKX - 70, 660, 60, 34), (BANKX + 60, 620, 70, 44)]:
        ell(d, cx, cy + 4, rx + 3, ry + 3, SNOWD)
    for cx, cy, rx, ry in [(BANKX, 640, 110, 56), (BANKX - 70, 660, 60, 34), (BANKX + 60, 620, 70, 44)]:
        ell(d, cx, cy, rx, ry, SNOW)
    ell(d, BANKX - 20, 604, 34, 9, SNOWL)


def frost_cloud(d, x, y, r):
    """Petit nuage de souffle givré."""
    if r < 2:
        return
    for dx, dy, rr in [(-0.55, 0.15, 0.6), (0.5, 0.2, 0.62), (0, -0.25, 0.75), (0, 0.25, 0.65)]:
        circ(d, x + dx * r, y + dy * r, rr * r + 2, (200, 215, 240))
    for dx, dy, rr in [(-0.55, 0.15, 0.6), (0.5, 0.2, 0.62), (0, -0.25, 0.75), (0, 0.25, 0.65)]:
        circ(d, x + dx * r, y + dy * r, rr * r, (246, 250, 255))
    circ(d, x - 0.2 * r, y - 0.35 * r, 0.2 * r, SNOWL)


def splash_stars_at(d, c, t, t0, dur=1.4, n=8, r=30):
    if c and t0 < t < t0 + dur:
        splash_stars(d, c[0], c[1] - 10, (t - t0) / dur, n, r)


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


def ice_twinkles(d, t, n=16, strong=0.0):
    """Petites étoiles qui scintillent sur la glace."""
    for i in range(int(n + 20 * strong)):
        r = random.Random(i * 31 + 7)
        a, rr = r.uniform(0, 2 * math.pi), math.sqrt(r.uniform(0, 1))
        x, y = ICX + IRX * 0.95 * rr * math.cos(a), ICY + IRY * 0.9 * rr * math.sin(a)
        ph = t * (0.8 + strong) + r.uniform(0, 3)
        g = math.sin(ph * math.pi) if (ph % 2) < 1 else 0
        if g > 0.15:
            star(d, x, y, (5 + 4 * strong) * g, 0.3, (255, 255, 255))


def shadow(d, x, gy, rx=46):
    ell(d, x, gy - 1, rx, 7, ICESH)


def transformed(img, fn, px, py, ang=0.0, sx=1.0):
    """Dessine fn sur un calque, tourné de ang degrés autour de (px, py) et étiré de sx en largeur."""
    if abs(ang) < 0.5 and abs(sx - 1) < 0.02:
        return fn(ImageDraw.Draw(img))
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    top = fn(ImageDraw.Draw(lay))
    cx, cy = P(px), P(py)
    if abs(ang) >= 0.5:
        lay = lay.rotate(ang, resample=Image.NEAREST, center=(cx, cy))
        a = math.radians(ang)
        dx, dy = top[0] - px, top[1] - py
        top = (px + dx * math.cos(a) + dy * math.sin(a), py - dx * math.sin(a) + dy * math.cos(a))
    ox = 0
    if abs(sx - 1) >= 0.02:
        k = max(0.12, abs(sx))
        lay = lay.resize((max(1, int(lay.width * k)), lay.height), Image.NEAREST)
        ox = int(round(cx - cx * k))
    img.paste(lay, (ox, 0), lay)
    return top


# ---------------------------------------------------------------- l'invitée : Dot la petite cane
DY, DYD, DYL, BEAK, BEAKD = (255, 214, 70), (225, 170, 40), (255, 238, 150), (255, 150, 45), (225, 115, 30)
HAT, HATD, HATL = (50, 170, 160), (35, 130, 125), (125, 215, 200)


def duck(d, x, fy, t, mood="smile", talk=0.0, walk=0.0, wings="down", lift=0.0, k=1.0, hat=True, bow=None):
    """Dot la petite cane (de face), ou un petit frère/une petite sœur (k plus petit, sans bonnet)."""
    bc = fy - 52 * k - lift
    feet = []
    for sx in (-1, 1):
        lf = max(0, math.sin(walk * 12 + (0 if sx < 0 else math.pi))) * 6 * k if walk else 0
        if bc + 28 * k < fy - 8 * k:
            d.rectangle([P(x + sx * 15 * k - 3 * k), P(bc + 26 * k), P(x + sx * 15 * k + 3 * k), P(fy - 6 * k - lf)],
                        fill=BEAKD)
        feet.append((x + sx * 17 * k, fy - 5 * k - lf))
    if lift >= 0:
        for fx, fyy in feet:
            ell(d, fx, fyy, 15 * k, 6 * k, BEAK)
    ell(d, x, bc, 42 * k, 38 * k, DYD)
    ell(d, x, bc - 1 * k, 40 * k, 36 * k, DY)
    ell(d, x, bc + 8 * k, 25 * k, 22 * k, DYL)
    hands = []
    for sx in (-1, 1):
        if wings == "out":
            cx, cy, rx, ry = x + sx * 52 * k, bc - 10 * k + 3 * math.sin(t * 5 + sx), 20 * k, 10 * k
        elif wings in ("up", "cheer"):
            sp = 20 if wings == "up" else 8
            cx, cy, rx, ry = x + sx * 46 * k, bc - 32 * k - 7 * k * math.sin(t * sp + sx), 10 * k, 20 * k
        else:
            cx, cy, rx, ry = x + sx * 40 * k, bc + 2 * k, 11 * k, 20 * k
        ell(d, cx, cy, rx + 2 * k, ry + 2 * k, DYD)
        ell(d, cx, cy, rx, ry, DY)
        hands.append((cx + sx * rx, cy))
    if lift < 0:                                          # assise : les pattes dépassent devant
        for fx, fyy in feet:
            ell(d, fx, fy - 4 * k, 15 * k, 6 * k, BEAK)
    hx, hy = x, bc - 58 * k
    circ(d, hx, hy, 34 * k, DYD)
    circ(d, hx, hy - 1 * k, 32 * k, DY)
    if not hat:
        for dx, dy, r in [(-7, -33, 7), (0, -38, 8), (7, -33, 7)]:
            circ(d, hx + dx * k, hy + dy * k, r * k, DY)
        if bow:
            for sx in (-1, 1):
                d.polygon([(P(hx + 14 * k), P(hy - 30 * k)), (P(hx + 14 * k + sx * 12 * k), P(hy - 37 * k)),
                           (P(hx + 14 * k + sx * 12 * k), P(hy - 23 * k))], fill=bow)
            circ(d, hx + 14 * k, hy - 30 * k, 3.5 * k, bow)
    eyes(d, hx, hy - 2 * k, 13 * k, max(3.5, 6.5 * k), mood, t, 0.7 + k)
    circ(d, hx - 24 * k, hy + 9 * k, 5.5 * k, (255, 160, 140))
    circ(d, hx + 24 * k, hy + 9 * k, 5.5 * k, (255, 160, 140))
    op = talk * 9 * k if talk > 0.02 else (3 * k if mood == "happy" else (4 * k if mood in ("oops", "dizzy") else 0))
    if op > 0.5:
        ell(d, hx, hy + 15 * k + op / 2, 11 * k, 4 * k + op / 2, (140, 50, 60))
    ell(d, hx, hy + 15 * k + op, 12 * k, 4.5 * k, BEAKD)
    ell(d, hx, hy + 10 * k, 16 * k, 6 * k, BEAK)
    circ(d, hx - 5 * k, hy + 8 * k, 1.5 * k, BEAKD)
    circ(d, hx + 5 * k, hy + 8 * k, 1.5 * k, BEAKD)
    if hat:                                               # le bonnet vert en laine
        d.pieslice([P(hx - 35 * k), P(hy - 46 * k), P(hx + 35 * k), P(hy + 22 * k)], 180, 360, fill=HAT)
        for dx in (-20, -7, 7, 20):
            d.line([P(hx + dx * k), P(hy - 14 * k), P(hx + dx * 0.6 * k), P(hy - 40 * k)], fill=HATD, width=P(3))
        d.rounded_rectangle([P(hx - 37 * k), P(hy - 20 * k), P(hx + 37 * k), P(hy - 10 * k)], radius=P(5 * k),
                            fill=HATL)
        circ(d, hx, hy - 50 * k, 11 * k, (200, 215, 240))
        circ(d, hx, hy - 51 * k, 10 * k, (255, 255, 255))
        return (hx, hy - 62 * k)
    return (hx, hy - 46 * k)


# ---------------------------------------------------------------- mouvements
def arc_pos(t, t0, t1, a, b, h):
    g = clamp01((t - t0) / (t1 - t0))
    return lerp(a[0], b[0], g), lerp(a[1], b[1], g) - h * math.sin(math.pi * g)


def seg(t, t0, t1, a, b):
    return lerp(a, b, ease((t - t0) / (t1 - t0)))


def train_dx(t):
    return path(t, [(106.2, 0), (110.6, -150), (115.0, 120)])


def conga_dx(t):
    return 80 * math.sin((t - 142.0) * 0.8) * clamp01((t - 142.0) / 1.0)


SK0, SK1 = 120.6, 128.4                        # Dot patine toute seule


def skate_pos(t):
    s = clamp01((t - SK0) / (SK1 - SK0)) * 2 * math.pi
    return 700 + 250 * math.sin(s), 640 + 12 * math.sin(2 * s), -10 * math.cos(s)


def nuno_state(t):
    """nx, gy, mood, lean, run, sunk, hat, ang, sx"""
    nx, gy, mood, lean, run, sunk, hat, ang, sx = 400, GY, "happy", 0.0, 0.0, False, False, 0.0, 1.0
    if t < 4.6:
        if 0.6 < t < 3.6:
            gy -= abs(math.sin((t - 0.6) * math.pi / 1.5)) * 40
    elif t < 26.0:
        if 9.0 < t < 11.0 or 14.4 < t < 16.0:
            mood = "puff"
        elif 16.0 < t < 18.6:
            mood = "oops"
        elif 22.8 < t < 24.6:
            mood = "closed"
    elif t < 50.0:
        mood = "smile"
        if 31.4 < t < 34.0:
            mood = "oops"
        elif 38.6 < t < 42.2:
            mood = "sad"
        elif 42.2 < t:
            mood = "happy"
    elif t < 51.6:
        gy -= bounce(t, 6, 10)
    elif t < 52.4:
        nx, run = seg(t, 51.6, 52.4, 400, 560), t
    elif t < 55.6:
        g = (t - 52.4) / 3.2
        nx, mood = lerp(560, 1080, g), "oops"
        sx = math.cos((t - 52.4) * 6)
        lean = 8 * math.sin(t * 13)
    elif t < 56.2:
        nx, gy = arc_pos(t, 55.6, 56.2, (1080, GY), (1130, GY + 85), 50)
        mood = "dizzy"
    elif t < 61.4:
        nx, gy, sunk, mood = 1130, GY + 85, True, "oops" if t < 59.0 else "smile"
    elif t < 62.0:
        g = (t - 61.4) / 0.6
        nx, gy = lerp(1130, 1100, g), lerp(GY + 85, GY, g) - 60 * math.sin(math.pi * g)
        sunk, hat, mood = True, True, "happy"
    elif t < 65.0:
        nx, hat, mood = 1100, t < 64.4, "happy"
        if 64.4 < t:
            lean, mood = 12 * math.sin(t * 40), "closed"
    elif t < 66.8:
        nx, run, mood = seg(t, 65.0, 66.8, 1100, 680), t, "smile"
    elif t < 85.6:
        nx, mood = 680, "smile"
        if 71.4 < t < 76.4 or 78.6 < t < 80.0:
            mood = "happy"
        if 83.2 < t:
            mood = "oops"
    elif t < 86.6:
        g = (t - 85.6) / 1.0
        nx, gy, mood = lerp(680, 760, ease(g)), GY - 34 * math.sin(math.pi * g), "dizzy"
        ang = -25 * math.sin(math.pi * g)
    elif t < 103.0:
        nx, mood = 760, "happy"
        if 92.6 < t < 97.0:
            mood = "closed" if (t % 1.2) < 0.6 else "happy"
        elif 97.0 < t < 102.4:
            mood = "smile"
    elif t < 105.4:
        nx, run = seg(t, 103.0, 105.4, 760, 500), t
    elif t < 115.4:
        nx = 500 + train_dx(t)
        gy -= 3 * abs(math.sin(t * 3))
    elif t < 117.4:
        nx, run = seg(t, 115.4, 117.4, 620, 330), t
    elif t < 140.6:
        nx, mood = 330, "smile" if t < 121.0 else "happy"
        if 128.6 < t < 130.6:
            gy -= bounce(t, 6, 16)
    elif t < 142.0:
        nx, run = seg(t, 140.6, 142.0, 330, 360), t
    else:
        nx = 360 + conga_dx(t)
        if 146.6 < t < 147.4:
            gy -= 60 * math.sin(math.pi * (t - 146.6) / 0.8)
        lean = 5 * math.sin(t * 3)
    return nx, gy, mood, lean, run, sunk, hat, ang, sx


def lulu_state(t):
    """lx, gy, mood, lift, lean, walk, flip"""
    lx, gy, mood, lift, lean, walk, flip = 200, GY, "happy", 0.0, 0.0, 0.0, False
    if t < 5.0:
        lift = bounce(t + 0.5, 3, 8)
    elif t < 80.0:
        if 11.0 < t < 12.6:
            mood = "puff"
        elif 16.0 < t < 18.6 or 31.4 < t < 34.0:
            mood = "oops"
        elif 26.0 < t < 31.4 or 34.0 < t < 38.6:
            mood = "smile"
        elif 38.6 < t < 42.2:
            mood = "sad"
        elif 52.4 < t < 61.0 or 69.2 < t < 74.4:
            mood = "oops" if 55.6 < t < 57.0 else "happy"
        elif 78.6 < t:
            mood = "happy"
    elif t < 82.6:
        lx, walk, mood = seg(t, 80.0, 82.6, 200, 420), t * 0.6, "smile"
    elif t < 83.2:
        lx, mood, lean = 420, "oops", 10 * math.sin(t * 25)
    elif t < 83.5:
        lx, mood, lift = 420, "oops", lerp(0, -38, (t - 83.2) / 0.3)
    elif t < 85.6:
        lx, lift = lerp(420, 570, 1 - (1 - (t - 83.5) / 2.1) ** 2), -38
        mood = "oops" if t < 84.4 else "happy"
    elif t < 88.6:
        lx, lift, mood = 570, -38, "closed" if t < 87.0 else "happy"
    elif t < 89.2:
        lx, lift = 570, lerp(-38, 0, (t - 88.6) / 0.6) + 30 * math.sin(math.pi * (t - 88.6) / 0.6)
    elif t < 103.0:
        lx, mood = 570, "happy"
        if 92.6 < t < 97.0:
            mood = "closed" if ((t + 0.6) % 1.2) < 0.6 else "happy"
        if 102.4 < t < 103.0:
            lift = bounce(t, 7, 12)
    elif t < 105.4:
        lx, walk, flip = seg(t, 103.0, 105.4, 570, 790), t, t > 105.0
        gy = GY - 24 * math.sin(math.pi * clamp01((t - 103.0) / 2.4))
    elif t < 115.4:
        lx, flip = 790 + train_dx(t), True
    elif t < 117.4:
        lx, walk, flip = seg(t, 115.4, 117.4, 910, 990), t, True
    elif t < 140.6:
        lx, flip, mood = 990, True, "smile" if t < 121.0 else "happy"
        if 128.6 < t < 131.0:
            lift = bounce(t + 0.3, 6, 16)
    elif t < 142.0:
        lx, walk, flip = seg(t, 140.6, 142.0, 990, 900), t, True
    else:
        lx, flip = 900 + conga_dx(t), True
        if t > 146.6:
            lift = bounce(t + 0.5, 3.2, 10)
    return lx, gy, mood, lift, lean, walk, flip


def dot_state(t):
    """x, gy, mood, walk, wings, lift, ang, sx  (ou None)"""
    x, gy, mood, walk, wings, lift, ang, sx = 860, 632, "smile", 0.0, "down", 0.0, 0.0, 1.0
    if t < 26.0:
        return None
    if t < 30.6:
        x, walk, wings, ang = seg(t, 26.0, 30.6, 1400, 860), t, "out", 6 * math.sin(t * 5)
    elif t < 31.4:
        wings = "out"
    elif t < 33.0:
        ang, mood, wings = 18 * math.sin((t - 31.4) * 12), "oops", "up"
    elif t < 33.3:
        g = (t - 33.0) / 0.3
        ang, lift, mood, wings = -20 * g, -16 * g, "oops", "up"
    elif t < 38.4:
        lift, mood = -16, "oops" if t < 34.4 else "smile"
    elif t < 39.0:
        lift = lerp(-16, 0, (t - 38.4) / 0.6) + 14 * math.sin(math.pi * (t - 38.4) / 0.6)
    elif t < 69.2:
        if 40.0 < t < 42.2:
            mood = "sad"
        elif 42.2 < t < 50.0:
            mood = "happy" if t > 44.0 else "smile"
        if 53.8 < t < 55.4:
            mood, ang, wings = "oops", 12 * math.sin(t * 14), "up"
        elif 61.6 < t < 65.4:
            mood = "happy"
            if 63.4 < t < 65.0:
                wings = "cheer"
    elif t < 71.4:
        x, mood, wings, ang = seg(t, 69.2, 71.4, 860, 940), "oops", "out", -8
    elif t < 74.4:
        x, mood, wings = 940, "happy", "out"
        sx = math.cos((t - 71.4) * 7)
    elif t < 103.0:
        x = 940
        if t < 79.0:
            mood, ang = "dizzy", 7 * math.sin(t * 4)
        elif 83.0 < t < 85.6:
            mood = "oops"
        elif 85.6 < t < 92.6 or 100.8 < t:
            mood = "happy"
        elif 92.6 < t < 97.0:
            mood = "closed" if ((t + 0.3) % 1.2) < 0.6 else "happy"
    elif t < 105.4:
        x, walk, mood = seg(t, 103.0, 105.4, 940, 640), t, "happy"
        gy = lerp(632, GY, ease((t - 103.0) / 2.4))
    elif t < 115.4:
        x, gy, mood, wings = 640 + train_dx(t), GY, "happy", "out"
        ang = 3 * math.sin(t * 3)
    elif t < 117.4:
        x, gy, walk, wings = seg(t, 115.4, 117.4, 760, 700), seg(t, 115.4, 117.4, GY, 640), t, "out"
    elif t < SK0:
        x, gy, mood, wings = 700, 640, "strain", "out"
        ang = 10 * math.sin(t * 6)
    elif t < SK1:
        x, gy, ang = skate_pos(t)
        mood, wings = "happy", "out"
    elif t < 140.6:
        x, gy, mood = 700, 640, "happy"
        if 128.6 < t < 131.0:
            wings, lift = "cheer", bounce(t, 7, 12)
    elif t < 142.0:
        x, gy, walk, mood = seg(t, 140.6, 142.0, 700, 500), seg(t, 140.6, 142.0, 640, GY), t, "happy"
    else:
        x, gy, mood, wings = 500 + conga_dx(t), GY, "happy", "out"
    return x, gy, mood, walk, wings, lift, ang, sx


BABIES = [(790, 610, (255, 130, 170)), (860, 690, (110, 170, 250)), (930, 770, (180, 120, 230))]


def baby_state(t, i):
    if t < 136.0:
        return None
    ax, cx, bow = BABIES[i]
    t0 = 136.0 + i * 0.9
    if t < t0:
        return None
    if t < t0 + 2.6:
        return seg(t, t0, t0 + 2.6, 1360, ax), 662, t, bow, "happy"
    if t < 140.6:
        return ax, 662, 0.0, bow, "happy"
    if t < 142.0:
        return seg(t, 140.6, 142.0, ax, cx), seg(t, 140.6, 142.0, 662, GY + 1), t, bow, "happy"
    return cx + conga_dx(t), GY + 1, 0.0, bow, "happy"


H1 = lambda t: (560 + 40 * math.sin(t * 1.2), 330 + 15 * math.sin(t * 2.6))
H2 = lambda t: (700 + 40 * math.sin(t * 1.2), 280 + 12 * math.sin(t * 2.6))
CLOUD_C = (520, 390)


def flutter_state(t):
    """(x, y, wing_speed) ou None"""
    if t < 14.6:
        return None
    if t < 16.0:
        g = ease((t - 14.6) / 1.4)
        return lerp(-60, CLOUD_C[0], g), lerp(260, CLOUD_C[1], g) + 20 * math.sin(g * 7), 14
    if t < 18.4:
        return CLOUD_C[0] + 10 * math.sin(t * 5), CLOUD_C[1], 14
    if t < 20.4:
        g = ease((t - 18.4) / 2.0)
        h = H1(t)
        return lerp(CLOUD_C[0], h[0], g), lerp(CLOUD_C[1], h[1], g) - 30 * math.sin(math.pi * g), 14
    if t < 67.6:
        return H1(t) + (14,)
    hold = (860, 445)
    if t < 69.2:
        g = ease((t - 67.6) / 1.6)
        h = H1(67.6)
        return lerp(h[0], hold[0], g), lerp(h[1], hold[1], g), 14
    if t < 71.4:
        return seg(t, 69.2, 71.4, 860, 940), hold[1], 20
    if t < 74.4:
        a = (t - 71.4) * 7
        return 940 + 70 * math.cos(a), 470 + 25 * math.sin(a), 20
    if t < 77.0:
        return 900 + 12 * math.sin(t * 6), 400 + 10 * math.sin(t * 9), 10
    wool = (200, 515)
    if t < 78.6:
        g = (t - 77.0) / 1.6
        return lerp(900, wool[0], ease(g)) + 30 * math.sin(g * 12), lerp(400, wool[1], g * g), 10
    if t < 80.0:
        return wool[0], wool[1], 4
    if t < 81.4:
        g = ease((t - 80.0) / 1.4)
        h = H1(t)
        return lerp(wool[0], h[0], g), lerp(wool[1], h[1], g), 14
    if t < 103.6:
        return H1(t) + (14,)
    if t < 105.4:
        g = ease((t - 103.6) / 1.8)
        h = H1(103.6)
        return lerp(h[0], 640, g), lerp(h[1], 370, g), 14
    if t < 115.4:
        return 640 + train_dx(t) - 40 * math.sin(t * 1.4), 370 + 10 * math.sin(t * 3), 14
    if t < 117.4:
        g = ease((t - 115.4) / 2.0)
        return lerp(760 - 40 * math.sin(115.4 * 1.4), H2(t)[0], g), lerp(370, H2(t)[1], g), 14
    if t < SK0:
        return H2(t) + (14,)
    if t < SK1 + 1.0:
        g = ease((t - SK0) / 1.0)
        px, py, _ = skate_pos(t - 0.7)
        h = H2(SK0)
        return lerp(h[0], px, g), lerp(h[1], 372 + 15 * math.sin(t * 4), g), 16
    if t < 133.8:
        g = ease((t - SK1 - 1.0) / 1.5)
        h = H2(t)
        return lerp(700, h[0], g), lerp(372, h[1], g), 14
    if t < 135.0:
        g = ease((t - 133.8) / 1.2)
        h = H2(133.8)
        return lerp(h[0], 1000, g), lerp(h[1], 240, g), 14
    if t < 142.0:
        return 1000 + 15 * math.sin(t * 1.5), 240 + 10 * math.sin(t * 3), 14
    g = ease((t - 142.0) / 1.5)
    tx, ty = 640 + conga_dx(t) + 220 * math.sin((t - 142.0) * 1.1), 330 + 25 * math.sin(t * 2)
    return lerp(1000, tx, g), lerp(240, ty, g), 14


def lamb_draw(img, d, x, gy, t, mood, talk, lift, walk, lean, flip):
    if not flip:
        return lamb(d, x, gy, t, mood, talk, False, lift, walk, lean)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    top = lamb(dl, W - x, gy, t, mood, talk, False, lift, walk, lean)
    lay = lay.transpose(Image.FLIP_LEFT_RIGHT)
    img.paste(lay, (0, 0), lay)
    return (W - top[0], top[1])


def nuno_cloud(t):
    """(x, y, r) du souffle de Nuno."""
    if 9.4 < t < 11.6:
        g = (t - 9.4) / 2.2
        return lerp(440, 480, g), lerp(512, 440, g), 26 * math.sin(math.pi * min(1, g * 1.4)) + 4
    if 14.4 < t < 18.6:
        if t < 16.2:
            g = ease((t - 14.4) / 1.8)
            return lerp(440, CLOUD_C[0], g), lerp(512, CLOUD_C[1], g), lerp(12, 88, g)
        if t < 17.4:
            return CLOUD_C[0], CLOUD_C[1] + 3 * math.sin(t * 4), 88 + 3 * math.sin(t * 6)
        g = (t - 17.4) / 1.2
        return CLOUD_C[0], CLOUD_C[1] - 30 * g, 88 * (1 - ease(g))
    return None


def lulu_cloud(t):
    if 12.0 < t < 13.9:
        g = (t - 12.0) / 1.9
        return lerp(290, 330, g), lerp(540, 470, g), 22 * math.sin(math.pi * min(1, g * 1.3)) + 3
    return None


def scene(t, with_sun=True):
    day = ease((t - 117.0) / 10.0)
    img = back_at(day)
    d = ImageDraw.Draw(img)
    sun(d, t, day)
    for base, y, k, sp in [(500, 150, 0.8, 10), (1000, 230, 0.7, 14)]:
        x = (base + t * sp) % 1700 - 200
        plain_cloud(d, x, y, k)
    bank(d)
    ice_twinkles(d, t, 14, day)

    # la trace de patin de Dot
    if t > SK0:
        pts = []
        s = SK0
        while s <= min(t, SK1):
            px, py, _ = skate_pos(s)
            pts.append((P(px), P(py + 2)))
            s += 0.06
        if len(pts) > 1:
            d.line(pts, fill=(250, 253, 255), width=max(1, P(5)))

    nx, ngy, nmood, nlean, nrun, nsunk, nhat, nang, nsx = nuno_state(t)
    lx, lgy, lmood, llift, llean, lwalk, lflip = lulu_state(t)
    ds = dot_state(t)
    tops = {}
    items = []

    def draw_nuno():
        if not nsunk:
            shadow(d, nx, GY, 54)
        top = transformed(img, lambda dd: goat(dd, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun),
                          nx, GY, nang, nsx)
        if nsunk:                                          # le tas de neige moelleux devant lui
            ell(d, 1130, 704, 112, 60, SNOWD)
            ell(d, 1130, 702, 108, 56, SNOW)
            ell(d, 1100, 668, 30, 8, SNOWL)
        if nhat:
            ell(d, top[0], top[1] + 22, 40, 20, SNOWD)
            ell(d, top[0], top[1] + 20, 38, 18, SNOW)
            circ(d, top[0] + 6, top[1] + 2, 14, SNOW)
        tops["nuno"] = top
    items.append((ngy if not nsunk else GY, 3, draw_nuno))

    def draw_lulu():
        shadow(d, lx + (-10 if lflip else 10), lgy, 62)
        tops["lulu"] = lamb_draw(img, d, lx, lgy, t, lmood, talking("lulu", t), llift, lwalk, llean, lflip)
    items.append((lgy, 2, draw_lulu))

    if ds:
        dx, dgy, dmood, dwalk, dwings, dlift, dang, dsx = ds

        def draw_dot():
            shadow(d, dx, dgy, 40)
            tops["dot"] = transformed(img, lambda dd: duck(dd, dx, dgy, t, dmood, talking("dot", t), dwalk, dwings,
                                                            dlift), dx, dgy, dang, dsx)
        items.append((dgy, 1, draw_dot))

    for i in range(3):
        bs = baby_state(t, i)
        if bs:
            bx, bgy, bwalk, bow, bmood = bs

            def draw_baby(bx=bx, bgy=bgy, bwalk=bwalk, bow=bow, bmood=bmood, i=i):
                shadow(d, bx, bgy, 24)
                duck(d, bx, bgy, t + i, bmood, 0.0, bwalk, "out" if t > 142 else "down",
                     bounce(t + i * 0.4, 5, 6) if t < 142 else 0.0, 0.55, False, bow)
            items.append((bgy, 0, draw_baby))

    items.sort(key=lambda it: (it[0], it[1]))
    for _, _, fn in items:
        fn()

    ntop, ltop = tops["nuno"], tops["lulu"]
    dtop = tops.get("dot")

    # ---------------- effets
    nc = nuno_cloud(t)
    lc = lulu_cloud(t)
    if lc:
        frost_cloud(d, *lc)
    if 52.4 < t < 55.6:                                   # petits traits de vitesse derrière Nuno
        for k in range(3):
            y = 560 + k * 30
            d.line([P(nx - 70 - 40 * k), P(y), P(nx - 130 - 40 * k), P(y)], fill=(255, 255, 255), width=P(4))
    if 55.9 < t < 56.7:
        shake_bits(d, 1130, 620, (t - 55.9) / 0.8, 10)
    if 64.4 < t < 65.2:
        shake_bits(d, ntop[0], ntop[1] + 20, (t - 64.4) / 0.8, 8)
    if 83.5 < t < 85.6:                                   # Lulu glisse sur le ventre
        for k in range(3):
            y = 600 + k * 22
            d.line([P(lx - 80 - 30 * k), P(y), P(lx - 130 - 30 * k), P(y)], fill=(255, 255, 255), width=P(4))
    if 33.2 < t < 34.2 and dtop:
        splash_stars(d, dx, dgy - 20, (t - 33.2) / 1.0, 8, 40, (255, 255, 255))
    if 85.5 < t < 86.5:
        splash_stars(d, 650, 540, (t - 85.5) / 1.0, 8, 40)
    if 74.4 < t < 79.0 and dtop:                          # petites étoiles qui tournent (tête qui tourne)
        for k in range(3):
            a = t * 4 + k * 2.1
            star(d, dtop[0] + 34 * math.cos(a), dtop[1] + 10 + 8 * math.sin(a), 7, t, (255, 220, 60))
    if SK0 < t < SK1 and dtop:                            # paillettes derrière Dot
        for k in range(6):
            px, py, _ = skate_pos(t - 0.12 * (k + 1))
            g = 1 - k / 6
            star(d, px + 10 * math.sin(k * 2.3), py - 6 - 8 * k * 0.4, 8 * g, t * 3 + k, (255, 255, 255))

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
        if 74.4 < t < 78.6:
            for j in range(2):
                a = t * 5 + j * 3.1
                star(d, fp[0] + 24 * math.cos(a), fp[1] - 50 + 6 * math.sin(a), 5, t, (255, 220, 60))
    if nc:                                                 # le grand nuage givré cache Flutter
        frost_cloud(d, *nc)

    splash_stars_at(d, ntop, t, 61.5, 1.2, 8, 30)
    splash_stars_at(d, ltop, t, 97.0, 1.4)
    splash_stars_at(d, ltop, t, 102.4, 1.6)
    splash_stars_at(d, dtop, t, 128.6, 1.6, 10, 40)
    splash_stars_at(d, ftop, t, 134.4, 1.4)
    if t > 142.4:
        for i in range(24):                              # confettis de neige scintillante
            r = random.Random(i * 17 + 3)
            x = (r.uniform(0, 1280) + 20 * math.sin(t + i)) % 1280
            y = (r.uniform(0, 600) + (t - 142.4) * r.uniform(50, 90)) % 620
            star(d, x, y, r.uniform(5, 8), t * 2 + i, [(255, 255, 255), (255, 220, 60), (170, 220, 255)][i % 3])

    ANCHORS.clear()
    ANCHORS["nuno"] = ntop
    ANCHORS["lulu"] = ltop
    if dtop:
        ANCHORS["dot"] = dtop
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
