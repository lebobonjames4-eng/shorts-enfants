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
    r = max(0.0, r)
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


def hops(t, pts, t0, dt, h):
    """Petits sauts successifs d'un point à l'autre (x, gy)."""
    k = int((t - t0) // dt)
    if t < t0:
        return pts[0]
    if k >= len(pts) - 1:
        return pts[-1]
    return arc_pos(t, t0 + k * dt, t0 + (k + 1) * dt, pts[k], pts[k + 1], h)






# ---------------------------------------------------------------- monde : le rocher de l'écho, le matin du Nouvel An
SNOW, SNOWD = (240, 245, 252), (222, 230, 246)
LULUX, NUNOX, PEBX = 480, 680, 900
ROCKX, ROCKTOP = 280, GY - 130                # le gros rocher de l'écho (Nuno y grimpe)
PILEX = 90                                    # le gros tas de neige (Nuno y tombe)
BALLREST = (396, GY - 25)                     # le ballon rouge de Lulu, posé dans la neige
HOUSE = (1120, 445)                           # la maison de Mamie Âne, sur la colline d'en face
SHOUT_T = story.SHOUT_T
GRANNY_T = story.GRANNY_T
LIGHTC = [(255, 90, 90), (255, 200, 60), (90, 190, 255), (120, 220, 120), (230, 130, 230)]


def dawn(t):
    return ease((t - 2.0) / 30.0)


def sky(d, t):
    g = dawn(t)
    top = lerpc((150, 140, 215), (110, 180, 245), g)
    bot = lerpc((255, 200, 190), (205, 232, 252), g)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


def rising_sun(d, t):
    g = ease(t / 32.0)
    cx, cy = 150, lerp(330, 115, g)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 70 * math.cos(a)), P(cy + 70 * math.sin(a)),
                P(cx + 95 * math.cos(a)), P(cy + 95 * math.sin(a))],
               fill=(255, 205, 60), width=P(8))
    circ(d, cx, cy, 58, (255, 215, 70))
    circ(d, cx, cy, 50, (255, 228, 100))
    sleepy = t < 14.0
    for sx in (-1, 1):
        if sleepy:
            d.arc([P(cx + sx * 17 - 6), P(cy - 12), P(cx + sx * 17 + 6), P(cy - 2)], 200, 340,
                  fill=(90, 60, 40), width=P(4))
        else:
            circ(d, cx + sx * 17, cy - 8, 5, (90, 60, 40))
    d.arc([P(cx - 18), P(cy - 2), P(cx + 18), P(cy + 22)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 30, cy + 10, 7, (255, 170, 120))
    circ(d, cx + 30, cy + 10, 7, (255, 170, 120))


def rainbow(d, t):
    g = ease((t - 137.0) / 2.5)
    if g <= 0:
        return
    cols = [(255, 95, 95), (255, 165, 60), (255, 225, 80), (110, 205, 110), (90, 160, 250), (160, 110, 230)]
    cx, cy = 800, 600
    a1 = 180 + 180 * g
    for i, c in enumerate(cols):
        r = 470 - i * 13
        d.arc([P(cx - r), P(cy - r), P(cx + r), P(cy + r)], 180, a1, fill=c, width=P(14))


def pine(d, x, y, h, col=(55, 130, 85)):
    d.rectangle([P(x - 6 - h * 0.01), P(y - 14), P(x + 6 + h * 0.01), P(y)], fill=(120, 85, 55))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (90, 170, 110), k * 0.25))
        d.polygon([(P(x - w / 4), P(y0 - h * 0.22)), (P(x + w / 4), P(y0 - h * 0.22)), (P(x), P(y0 - h * 0.45))],
                  fill=(250, 252, 255))


@lru_cache(None)
def make_land():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, (col, base) in enumerate([((160, 150, 215), 560), ((182, 172, 228), 585)]):
        peaks = [(150, 330), (480, 290), (800, 330), (1060, 300), (1300, 340)] if row == 0 else \
                [(330, 430), (640, 400), (900, 430)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.4
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
    # la vallée, toute bleue de brume, tout au fond
    ell(d, 640, 612, 700, 50, (205, 220, 245))
    # la colline d'en face, où habite Mamie Âne
    ell(d, 1130, 545, 270, 112, (214, 224, 244))
    ell(d, 1128, 548, 262, 106, (238, 243, 252))
    for x, hh in [(920, 60), (960, 48), (1250, 62)]:
        pine(d, x, 520 if x < 1000 else 500, hh)
    hx, hy = HOUSE
    d.rectangle([P(hx - 30), P(hy - 44), P(hx + 30), P(hy)], fill=(225, 185, 130))
    for yy in (hy - 32, hy - 20, hy - 8):
        d.line([P(hx - 30), P(yy), P(hx + 30), P(yy)], fill=(195, 150, 100), width=P(2))
    d.rectangle([P(hx + 14), P(hy - 80), P(hx + 24), P(hy - 52)], fill=(160, 90, 80))
    d.polygon([(P(hx - 42), P(hy - 42)), (P(hx + 42), P(hy - 42)), (P(hx), P(hy - 78))], fill=(210, 75, 70))
    d.polygon([(P(hx - 24), P(hy - 61)), (P(hx + 24), P(hy - 61)), (P(hx), P(hy - 78))], fill=(250, 252, 255))
    d.rectangle([P(hx - 44), P(hy - 46), P(hx + 44), P(hy - 40)], fill=(250, 252, 255))
    circ(d, hx - 18, hy - 24, 7, (255, 215, 90))
    # le premier plan : le plateau enneigé
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOW)
    for i in range(4):
        d.rectangle([0, P(618 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOW, SNOWD, (i + 1) / 5))
    rng = random.Random(41)
    for _ in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(616, 716)
        ell(d, x, y, rng.uniform(12, 26), 4, (205, 215, 238))
    for _ in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(612, 716)
        circ(d, x, y, 2.5, (255, 255, 255))
    for x, hh in [(40, 260), (1235, 230)]:
        pine(d, x, GY + 10, hh, (45, 115, 80))
    return img


def house_life(d, t):
    hx, hy = HOUSE
    op = ease((t - GRANNY_T) / 0.6)
    d.rounded_rectangle([P(hx - 2), P(hy - 30), P(hx + 14), P(hy)], radius=P(7),
                        fill=lerpc((90, 160, 90), (90, 60, 50), op))
    if op > 0:
        d.rounded_rectangle([P(hx - 2 - 14 * op), P(hy - 30), P(hx - 2), P(hy)], radius=P(4),
                            fill=(90, 160, 90))
    for i in range(6):
        u = ((t * 0.35) + i / 6) % 1
        x = hx + 19 + 18 * u + 6 * math.sin(u * 7 + i)
        y = hy - 84 - 90 * u
        if t > 137.0 and i % 2 == 0:
            r = 7 * (0.6 + 0.6 * u)
            c = (255, 120, 150)
            circ(d, x - r * 0.6, y, r, c)
            circ(d, x + r * 0.6, y, r, c)
            d.polygon([(P(x - r * 1.5), P(y + 2)), (P(x + r * 1.5), P(y + 2)), (P(x), P(y + r * 2))], fill=c)
        else:
            circ(d, x, y, 6 + 8 * u, (248, 248, 252))


def sparkle_at(d, x, y, t, t0, dur=1.6):
    g = (t - t0) / dur
    if 0 < g < 1:
        for i in range(4):
            a = i * math.pi / 2 + g * 3
            star(d, x + 34 * math.cos(a), y + 34 * math.sin(a), 10 * math.sin(math.pi * g), a, (255, 230, 90))


def rock(d):
    ell(d, ROCKX, GY - 50, 112, 82, (120, 120, 150))
    ell(d, ROCKX - 6, GY - 54, 104, 76, (150, 150, 180))
    ell(d, ROCKX - 30, GY - 80, 30, 16, (175, 175, 205))
    ell(d, ROCKX, ROCKTOP + 8, 80, 14, (250, 252, 255))
    circ(d, ROCKX - 60, ROCKTOP + 14, 12, (250, 252, 255))
    circ(d, ROCKX + 56, ROCKTOP + 16, 10, (250, 252, 255))
    d.line([P(ROCKX + 40), P(GY - 60), P(ROCKX + 62), P(GY - 30)], fill=(115, 115, 145), width=P(4))


def pile_back(d):
    ell(d, PILEX, GY - 6, 118, 74, (205, 215, 238))
    ell(d, PILEX - 4, GY - 10, 112, 68, (250, 252, 255))


def pile_front(d):
    ell(d, PILEX, GY + 28, 124, 50, (205, 215, 238))
    ell(d, PILEX - 2, GY + 24, 118, 46, (250, 252, 255))
    for dx in (-60, -10, 45):
        circ(d, PILEX + dx, GY - 14, 14, (250, 252, 255))


def frost(d, t):
    """Petites paillettes de givre qui brillent dans l'air du matin."""
    for i in range(26):
        r = random.Random(700 + i)
        x = (r.uniform(0, 1280) + 14 * math.sin(t * 0.5 + i)) % 1280
        y = (r.uniform(40, 600) + t * r.uniform(6, 14)) % 600
        tw = math.sin(t * 2.2 + i * 1.7)
        if tw > 0.3:
            star(d, x, y, 5 * tw, t + i, (255, 255, 255))


def wind(d, t):
    a = clamp01(min((t - 78.6) / 0.6, (84.4 - t) / 0.6))
    if a <= 0:
        return
    for i in range(9):
        r = random.Random(60 + i)
        y = r.uniform(170, 470)
        x = 1350 - ((t * r.uniform(700, 950) + r.uniform(0, 1400)) % 1600)
        ln = r.uniform(80, 160) * a
        d.line([P(x), P(y), P(x + ln), P(y)], fill=(255, 255, 255), width=P(4))
        d.arc([P(x - 24), P(y - 24), P(x + 4), P(y + 4)], 90, 270, fill=(255, 255, 255), width=P(4))


def hearts(d, x, y, g):
    for i in range(3):
        u = clamp01(g * 1.3 - i * 0.15)
        if 0 < u < 1:
            hx, hy = x + (i - 1) * 30, y - 60 * u
            r = 7
            circ(d, hx - r * 0.6, hy, r, (255, 110, 140))
            circ(d, hx + r * 0.6, hy, r, (255, 110, 140))
            d.polygon([(P(hx - r * 1.5), P(hy + 2)), (P(hx + r * 1.5), P(hy + 2)), (P(hx), P(hy + r * 2))],
                      fill=(255, 110, 140))


def dizzy_stars(d, top, t, rr=40):
    for i in range(3):
        a = t * 4 + i * 2.1
        star(d, top[0] + rr * math.cos(a), top[1] + 6 + 12 * math.sin(a), 8, a, (255, 220, 60))


def snow_splat(d, cx, cy, g, n=10, r0=20):
    if not 0 < g < 1:
        return
    for i in range(n):
        a = math.pi + i * math.pi / (n - 1)
        rad = r0 + 110 * g
        circ(d, cx + rad * math.cos(a), cy + rad * 0.8 * math.sin(a) + 140 * g * g, 9 * (1 - g) + 3,
             (255, 255, 255) if i % 2 else (225, 232, 248))


def snowcap(d, top):
    hx, hy = top
    ell(d, hx, hy + 36, 34, 12, (205, 215, 238))
    ell(d, hx, hy + 33, 31, 11, (252, 253, 255))
    circ(d, hx - 10, hy + 26, 11, (252, 253, 255))
    circ(d, hx + 10, hy + 24, 9, (252, 253, 255))


def shout_rings(d, cx, cy, t, t0, t1):
    """Petites ondes qui partent de la bouche quand on crie."""
    if not t0 < t < t1:
        return
    for i in range(3):
        u = ((t - t0) * 1.4 + i / 3) % 1
        r = 30 + 90 * u
        d.arc([P(cx - r), P(cy - r), P(cx + r), P(cy + r)], -40, 40, fill=(255, 255, 255), width=P(5))


# ---------------------------------------------------------------- l'invité : Pebble le petit âne
DK, DKD, DKL, MANE, HOOF = (150, 150, 168), (118, 116, 136), (226, 222, 228), (110, 80, 70), (75, 62, 62)


def donkey(d, x, gy, t, mood="smile", talk=0.0, walk=0.0, lift=0.0, k=1.0, granny=False, wave=0.0):
    """Pebble (ou Mamie Âne si granny), de face. Renvoie le haut de la tête."""
    body = (188, 186, 198) if granny else DK
    bodyd = (158, 156, 170) if granny else DKD
    mane = (240, 240, 245) if granny else MANE

    def X(v):
        return x + v * k

    def Y(v):
        return gy - lift + v * k

    by = -50
    # queue à gauche
    d.line([P(X(-38)), P(Y(by - 4)), P(X(-58)), P(Y(by + 26))], fill=bodyd, width=max(1, P(6 * k)))
    circ(d, X(-60), Y(by + 30), 8 * k, mane)
    for i, lx in enumerate((-24, -9, 9, 24)):
        ph = max(0.0, math.sin(walk * 12 + i * 1.6)) * 7 if walk else 0
        if wave and i == 3:
            a = 0.5 + 0.5 * math.sin(t * 8)
            d.line([P(X(lx)), P(Y(by + 4)), P(X(lx + 30 + 8 * a)), P(Y(by - 26 - 12 * a))],
                   fill=bodyd, width=max(1, P(12 * k)))
            circ(d, X(lx + 30 + 8 * a), Y(by - 26 - 12 * a), 7 * k, HOOF)
            continue
        d.rectangle([P(X(lx - 7)), P(Y(by + 6)), P(X(lx + 7)), P(Y(-6)) - P(ph)], fill=bodyd)
        d.rectangle([P(X(lx - 8)), P(Y(-10) - ph), P(X(lx + 8)), P(Y(0) - ph)], fill=HOOF)
    ell(d, X(0), Y(by), 44 * k, 34 * k, bodyd)
    ell(d, X(0), Y(by - 2), 42 * k, 32 * k, body)
    ell(d, X(0), Y(by + 10), 22 * k, 16 * k, DKL)
    if granny:                                                # le châle rose de Mamie
        d.pieslice([P(X(-40)), P(Y(by - 40)), P(X(40)), P(Y(by + 18))], 0, 180, fill=(245, 140, 180))
        for i in range(5):
            circ(d, X(-28 + i * 14), Y(by + 16), 3 * k, (255, 225, 90))
    else:                                                     # la petite couverture rouge à étoiles jaunes
        d.rounded_rectangle([P(X(-44)), P(Y(by - 22)), P(X(44)), P(Y(by - 4))], radius=P(6 * k), fill=(215, 60, 60))
        d.line([P(X(-44)), P(Y(by - 4)), P(X(44)), P(Y(by - 4))], fill=(255, 240, 240), width=max(1, P(3 * k)))
        for dx in (-26, 0, 26):
            star(d, X(dx), Y(by - 13), 6 * k, 0.0, (255, 215, 60))
    hx, hy = X(0), Y(by - 70)
    # grandes oreilles
    if mood == "sad":
        for sx in (-1, 1):
            ell(d, hx + sx * 38 * k, hy - 18 * k, 26 * k, 9 * k, bodyd)
            ell(d, hx + sx * 38 * k, hy - 18 * k, 18 * k, 4 * k, (250, 185, 195))
    else:
        for sx in (-1, 1):
            tilt = 4 * math.sin(t * 2.0 + sx) * k
            ell(d, hx + sx * 20 * k + tilt * sx, hy - 48 * k, 10 * k, 28 * k, bodyd)
            ell(d, hx + sx * 20 * k + tilt * sx, hy - 46 * k, 5 * k, 20 * k, (250, 185, 195))
    ell(d, hx, hy - 4 * k, 33 * k, 31 * k, bodyd)
    ell(d, hx, hy - 5 * k, 31 * k, 29 * k, body)
    for dx in (-8, 0, 8):                                     # petite mèche
        circ(d, hx + dx * k, hy - 32 * k, 6 * k, mane)
    ell(d, hx, hy + 24 * k, 26 * k, 20 * k, DKL)
    circ(d, hx - 9 * k, hy + 20 * k, 3.5 * k, (90, 70, 80))
    circ(d, hx + 9 * k, hy + 20 * k, 3.5 * k, (90, 70, 80))
    if k > 0.6:
        eyes(d, hx, hy - 10, 14, 7, mood, t, 2.1)
        mouth(d, hx, hy + 33, mood, talk, 8)
        circ(d, hx - 25, hy + 6, 5, (255, 165, 180))
        circ(d, hx + 25, hy + 6, 5, (255, 165, 180))
        if mood == "sad":
            u = (t * 1.6) % 1
            circ(d, hx - 14, hy - 2 + 20 * u, 3.5, (110, 190, 255))
    else:                                                     # tout petit (Mamie, au loin)
        for sx in (-1, 1):
            circ(d, hx + sx * 12 * k, hy - 10 * k, 1.8, INK)
        if False:
            for sx in (-1, 1):
                d.ellipse([P(hx + sx * 12 * k - 4.5), P(hy - 10 * k - 4.5), P(hx + sx * 12 * k + 4.5),
                           P(hy - 10 * k + 4.5)], outline=(90, 70, 90), width=1)
        d.arc([P(hx - 8 * k), P(hy + 24 * k), P(hx + 8 * k), P(hy + 36 * k)], 20, 160, fill=INK, width=1)
    return hx, hy - 78 * k


# ---------------------------------------------------------------- états des personnages
def nuno_state(t):
    """x, gy, mood, lean, run"""
    x, gy, mood, lean, run = NUNOX, GY, "happy", 0.0, 0.0
    if t < 9.0:
        gy = GY - hop(t, 0.9, 0.6, 30)
        if 4.6 < t < 8.6:
            mood = "smile"
    elif t < 10.6:
        mood, lean = "happy", -6
    elif t < 12.4:
        mood = "oops"
    elif t < 14.4:
        mood, lean = "oops", 16 * math.sin((t - 12.4) * 5)
    elif t < 30.0:
        mood = "happy"
        if 16.4 < t < 20.0:
            mood = "smile"
    elif t < 55.0:
        mood = "smile"
        if 30.4 < t < 34.0 or 47.0 < t < 51.0:
            mood = "sad"
        elif t >= 51.0:
            mood = "happy"
    elif t < 55.8:
        x, gy = arc_pos(t, 55.0, 55.8, (NUNOX, GY), (470, GY), 70)
        run = t
    elif t < 56.6:
        x, gy = arc_pos(t, 55.8, 56.6, (470, GY), (ROCKX, ROCKTOP + 8), 110)
        run = t
    elif t < 64.2:
        x, gy = ROCKX, ROCKTOP + 8
        mood = "happy"
        if 60.4 <= t < 62.6:
            lean = -8
        elif 62.6 <= t < 63.4:
            mood = "oops"
        elif t >= 63.4:
            mood, lean = "oops", 14 * math.sin((t - 63.4) * 18)
    elif t < 65.4:
        x, gy = arc_pos(t, 64.2, 65.4, (ROCKX, ROCKTOP + 8), (PILEX, GY + 40), 90)
        mood, run = "oops", t
    elif t < 72.2:
        x, gy = PILEX, GY + 40
        mood = "dizzy" if t < 67.8 else ("oops" if t < 71.0 else "sad")
    elif t < 73.6:
        x, gy = arc_pos(t, 72.2, 73.6, (PILEX, GY + 40), (NUNOX, GY), 160)
        run = t
    elif t < 93.6:
        mood = "smile"
        if 80.2 < t < 84.0:
            mood = "oops"
        elif 73.6 < t < 76.0 or 87.6 < t < 89.2:
            mood = "happy"
    elif t < 98.0:
        mood = "dizzy" if t < 96.0 else "oops"
        gy = GY - hop(t, 93.9, 0.5, 20)
    elif t < 101.6:
        mood = "happy"
    elif t < 107.2:
        mood = "sad" if t < 104.0 else "smile"
    else:
        mood = "happy"
        gy = GY - hop(t, 107.6, 0.6, 30) - hop(t, SHOUT_T + 0.2, 0.7, 40)
        if SHOUT_T <= t < SHOUT_T + 3.0:
            lean = -6
        if 120.2 < t < GRANNY_T:
            mood = "smile"
        gy -= hop(t, 128.9, 0.6, 40) + hop(t, 135.6, 0.7, 50)
        if t > 143.0:
            gy = GY - dance(t, 0.0, 22)
    return x, gy, mood, lean, run


def lulu_state(t):
    """x, gy, mood, lift, walk"""
    x, gy, mood, lift, walk = LULUX, GY, "happy", 0.0, 0.0
    if t < 8.8:
        lift = 4 * abs(math.sin(t * 4.2 + 1.5))
    elif 30.4 < t < 34.0 or 47.0 < t < 51.0 or 101.6 < t < 104.0:
        mood = "sad"
    elif 64.2 < t < 66.4 or 80.2 < t < 84.0 or 93.6 < t < 96.0 or 99.8 <= t < 101.4:
        mood = "oops"
    elif 16.4 < t < 20.0 or 56.8 < t < 60.2 or 104.0 <= t < 107.2:
        mood = "smile"
    if 90.6 < t < 91.2:
        lift = 14 * math.sin(math.pi * (t - 90.6) / 0.6)
    if 110.0 <= t:
        x = seg(t, 110.0, 112.6, LULUX, LULUX + 50)
        if t < 112.6:
            walk = t
        lift += hop(t, SHOUT_T + 0.3, 0.7, 34) + hop(t, 129.0, 0.6, 30) + hop(t, 135.8, 0.7, 40)
        if 120.2 < t < GRANNY_T:
            mood = "smile"
        if t > 143.0:
            lift = dance(t, 0.4, 16)
    return x, gy, mood, lift, walk


def pebble_state(t):
    if t < 30.0:
        return None
    s = dict(x=PEBX, mood="smile", walk=0.0, lift=0.0)
    if t < 34.0:
        s["x"], s["walk"] = seg(t, 30.0, 34.0, 1400, PEBX), t
    if t < 35.0 or 47.0 < t < 51.0 or 69.2 < t < 73.6 or 101.6 < t < 106.4:
        s["mood"] = "sad"
    elif 38.2 <= t < 43.0 or 51.0 <= t < 56.0 or 73.6 <= t < 76.0 or 89.2 <= t < 91.0:
        s["mood"] = "happy"
    elif 62.6 < t < 69.2 or 80.2 < t < 84.0 or 93.6 < t < 96.0:
        s["mood"] = "oops"
    if t >= 106.4:
        s["mood"] = "happy"
        s["x"] = seg(t, 110.0, 112.6, PEBX, PEBX - 40)
        if 110.0 <= t < 112.6:
            s["walk"] = t
        s["lift"] = hop(t, 107.6, 0.6, 20) + hop(t, SHOUT_T + 0.25, 0.7, 30)
        if 120.2 < t < GRANNY_T:
            s["mood"] = "smile"
        s["lift"] += hop(t, 129.1, 0.6, 30) + hop(t, 135.4, 0.9, 70)
        if t > 143.0:
            s["lift"] = dance(t, 0.8, 18)
    return s


def HOVER(t):
    return 590 + 30 * math.sin(t * 1.2), 270 + 10 * math.sin(t * 2.6)


FAR = (1090, 330)


def flutter_state(t, ltop):
    """(x, y, wing_speed, scale) ; ou None"""
    if t < 24.2:
        return None
    if t < 27.8:
        g = (t - 24.2) / 3.6
        a, b = (-60, 200), HOVER(27.8)
        x, y = lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g))
        return x, y - 80 * math.sin(g * 3.14), 16, 1.3
    if t < 75.0:
        return HOVER(t) + (14, 1.3)
    if t < 79.4:
        g = ease((t - 75.0) / 4.4)
        h0 = HOVER(75.0)
        return lerp(h0[0], FAR[0], g), lerp(h0[1], FAR[1], g) - 40 * math.sin(g * 3.14), 18, lerp(1.3, 0.7, g)
    if t < 80.4:
        return FAR[0] + 10 * math.sin(t * 20), FAR[1] + 6 * math.sin(t * 13), 26, 0.7
    seat = (ltop[0] + 4, ltop[1] + 4)
    if t < 83.6:
        g = (t - 80.4) / 3.2
        r = 60 * (1 - g)
        cx, cy = lerp(FAR[0], seat[0], ease(g)), lerp(FAR[1], seat[1], ease(g)) - 60 * math.sin(g * 3.14)
        return cx + r * math.cos(t * 9), cy + r * 0.5 * math.sin(t * 9), 24, lerp(0.7, 1.3, g)
    if t < 89.4:
        return seat[0], seat[1], 4, 1.3
    if t < 90.8:
        return toward(t, 89.4, 90.8, seat, HOVER(90.8)) + (16, 1.3)
    if t < 125.4:
        return HOVER(t) + (14, 1.3)
    up = (780, 230)
    if t < 126.2:
        return toward(t, 125.4, 126.2, HOVER(125.4), up) + (18, 1.3)
    if t < 130.6:
        return up[0] + 10 * math.sin(t * 1.4), up[1] + 6 * math.sin(t * 2.4), 14, 1.3
    if t < 132.4:
        return toward(t, 130.6, 132.4, up, HOVER(132.4)) + (16, 1.3)
    if t < 143.0:
        return HOVER(t) + (14, 1.3)
    u = t - 143.0
    return 640 + 260 * math.sin(u * 1.3), 300 + 40 * math.sin(u * 2.6), 18, 1.3


def flutter_scarf(d, fx, fy, k=1.3):
    q = k / 1.3
    d.rounded_rectangle([P(fx - 10 * q), P(fy - 13 * q), P(fx + 10 * q), P(fy - 7 * q)], radius=P(3 * q),
                        fill=(70, 140, 230))
    d.line([P(fx + 6 * q), P(fy - 9 * q), P(fx + 12 * q), P(fy + 6 * q)], fill=(70, 140, 230),
           width=max(1, P(4 * q)))


def ball_pos(t, ltop, ntop):
    """Le ballon rouge de Lulu : (x, y, rotation)."""
    if t < 90.2 or t >= 96.0:
        return BALLREST + (0.0,)
    hand = (ltop[0] + 10, ltop[1] - 10)
    if t < 91.0:
        x, y = arc_pos(t, 90.2, 91.0, BALLREST, hand, 60)
        return x, y, t * 6
    if t < 93.6:
        x, y = arc_pos(t, 91.0, 93.6, hand, (NUNOX, ntop[1] - 14), 420)
        return x, y, t * 6
    if t < 94.8:
        x, y = arc_pos(t, 93.6, 94.8, (NUNOX, ntop[1] - 14), (560, GY - 25), 140)
        return x, y, t * 6
    x = seg(t, 94.8, 96.0, 560, BALLREST[0])
    return x, GY - 25 - hop(t, 95.0, 0.4, 14), -x / 25


def granny_state(t):
    if t < GRANNY_T + 0.3:
        return None
    g = ease((t - GRANNY_T - 0.3) / 1.4)
    x = lerp(HOUSE[0] + 6, HOUSE[0] - 48, g)
    wave = 1.0 if t > GRANNY_T + 1.8 else 0.0
    lift = hop(t, 128.9, 0.6, 8) + hop(t, 135.8, 0.6, 8) if t < 143 else dance(t, 0.2, 6)
    return x, HOUSE[1] + 4, wave, lift


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    rising_sun(d, t)
    rainbow(d, t)
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    house_life(d, t)
    gs = granny_state(t)
    tops = {}
    if gs:
        tops["grandma"] = donkey(d, gs[0], gs[1], t, "happy", 0.0, 0.0, gs[3], 0.4, True, gs[2])
    sparkle_at(d, HOUSE[0], HOUSE[1] - 40, t, 41.0, 2.0)
    sparkle_at(d, HOUSE[0], HOUSE[1] - 40, t, GRANNY_T, 2.0)
    frost(d, t)
    rock(d)
    pile_back(d)

    nx, ngy, nmood, nlean, nrun = nuno_state(t)
    lx, lgy, lmood, llift, lwalk = lulu_state(t)
    ps = pebble_state(t)
    if ps:
        tops["pebble"] = donkey(d, ps["x"], GY, t, ps["mood"], talking("pebble", t), ps["walk"], ps["lift"])
    tops["lulu"] = lamb(d, lx, lgy - llift, t, lmood, talking("lulu", t), False, 0.0, lwalk, 0.0)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    ntop = tops["nuno"]
    if 65.4 <= t < 72.2:
        pile_front(d)
    if 65.4 <= t < 76.0:
        snowcap(d, ntop)

    bx, by, br = ball_pos(t, tops["lulu"], ntop)
    ball(d, bx, by, br)

    fp = flutter_state(t, tops["lulu"])
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, fp[3], (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
        flutter_scarf(d, fp[0], fp[1], fp[3])
        if 83.6 < t < 87.6:
            dizzy_stars(d, tops["flutter"], t, 26)
    wind(d, t)

    # ---------------- effets
    if 65.4 < t < 66.8:
        snow_splat(d, PILEX, GY - 80, (t - 65.4) / 1.4, 12, 30)
    if 65.6 < t < 67.8:
        dizzy_stars(d, ntop, t)
    if 93.6 < t < 94.4:
        splash_stars(d, ntop[0], ntop[1], (t - 93.6) / 0.8, 8, 30)
    if 94.0 < t < 96.0:
        dizzy_stars(d, ntop, t, 34)
    if 107.2 < t < 108.6 and ps:
        splash_stars(d, tops["pebble"][0], tops["pebble"][1], (t - 107.2) / 1.4, 8, 34)
    # quand on crie : petites ondes
    shout_rings(d, ntop[0] + 30, ntop[1] + 96, t, 60.4, 62.6)
    if ps:
        shout_rings(d, tops["pebble"][0] + 30, tops["pebble"][1] + 110, t, SHOUT_T, SHOUT_T + 2.6)
        shout_rings(d, tops["pebble"][0] + 30, tops["pebble"][1] + 110, t, 135.8, 137.0)
    shout_rings(d, ntop[0] + 30, ntop[1] + 96, t, SHOUT_T, SHOUT_T + 2.6)
    shout_rings(d, tops["lulu"][0] + 24, tops["lulu"][1] + 66, t, SHOUT_T, SHOUT_T + 2.6)
    if ps and 135.2 < t < 137.4:
        hearts(d, tops["pebble"][0], tops["pebble"][1], (t - 135.2) / 2.2)
    if ps and 145.0 < t < 147.0:
        hearts(d, tops["pebble"][0], tops["pebble"][1], (t - 145.0) / 2.0)

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "pebble", "flutter", "grandma"):
        if kk in tops:
            ANCHORS[kk] = tops[kk]
    return img, nx, GY, tops["lulu"]


# ---------------------------------------------------------------- l'écho et le grand cri (dessinés avec le texte)
def echo_text(d, t):
    for who, t0, t1, text, side in SPANS:
        if who != "echo" or not (t0 - 0.1 <= t <= t1 + 1.4):
            continue
        g = clamp01((t - t0) / (t1 + 1.4 - t0))
        u = min(back((t - t0 + 0.1) / 0.3), ease((t1 + 1.4 - t) / 0.4))
        sz = max(8, (46 - 14 * g) * u)
        x, y = 680 - 80 * g, 250 + 6 * math.sin(t * 5)
        col = lerpc((140, 110, 200), (185, 170, 225), g)
        d.text((P(x), P(y)), text, font=font(sz), fill=col, anchor="mm", stroke_width=P(5),
               stroke_fill=(255, 255, 255))


def big_shout(d, t):
    text = "HAPPY NEW YEAR!"
    t0 = SHOUT_T
    if not t0 <= t < t0 + 4.2:
        return
    f0 = font(60)
    total = f0.getlength(text) / S
    x = 650 - total / 2
    for i, ch in enumerate(text):
        wch = f0.getlength(ch) / S
        ts = t0 + i * 0.03
        g = clamp01((t - ts) / 2.8)
        if ch != " " and t >= ts and g < 1:
            px, py = arc_pos(t, ts, ts + 2.8, (x, 360), (HOUSE[0] - 20 + (x - 650) * 0.4, 380), 120)
            sz = max(8, 60 * (1 - 0.7 * ease(g)))
            d.text((P(px), P(py)), ch, font=font(sz), fill=TITLE_COLS[i % 6], anchor="mm",
                   stroke_width=P(6 * (1 - 0.5 * g)), stroke_fill=(255, 255, 255))
        x += wch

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
        if t0 - 0.1 <= t <= t1 + 0.9 and who in ANCHORS and side != "none":
            u = min(back((t - t0 + 0.1) / 0.3), ease((t1 + 0.9 - t) / 0.2))
            ax, ay = ANCHORS[who]
            bubble(d, text, ax, ay + 20, side, u)
    echo_text(d, t)
    big_shout(d, t)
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

