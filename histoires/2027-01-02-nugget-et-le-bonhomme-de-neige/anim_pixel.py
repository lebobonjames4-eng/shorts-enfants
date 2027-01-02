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





# ---------------------------------------------------------------- monde : le champ enneigé devant la grange rouge de Lulu
SNOW, SNOWD = (240, 245, 252), (222, 230, 246)
LULUX, NUNOX, NUGX = 420, 640, 900
PILEX = 90                                    # le gros tas de neige à gauche
SNOWX = 860                                   # l'endroit du bonhomme de neige
BODY_R, HEAD_R = 70, 38
BODYCY = GY - BODY_R + 8
HEADCY = BODYCY - BODY_R - HEAD_R + 12
BARN = (1150, 600)
PUSH_T, HEAD_T, SUN_T, BIRD_T = story.PUSH_T, story.HEAD_T, story.SUN_T, story.BIRD_T


def sunny(t):
    return ease((t - SUN_T) / 3.0)


def sky(d, t):
    g = sunny(t)
    top = lerpc((170, 185, 212), (110, 180, 245), g)
    bot = lerpc((226, 232, 244), (205, 232, 252), g)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


def cloud(d, x, y, k, col):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def clouds(d, t):
    g = sunny(t)
    col = lerpc((222, 228, 240), (250, 252, 255), g)
    for i, (x, y, k) in enumerate([(150, 110, 1.9), (430, 80, 1.5), (720, 120, 1.8), (1000, 85, 1.5),
                                   (1220, 125, 1.7)]):
        dx = 12 * math.sin(t * 0.2 + i) + 560 * g * (1.0 + 0.15 * i)
        cloud(d, x + dx, y, k * (1 - 0.35 * g), col)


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
        peaks = [(120, 320), (430, 280), (760, 330), (1040, 290), (1300, 330)] if row == 0 else \
                [(280, 420), (600, 395), (880, 425)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.4
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
    # douces collines de neige au fond
    ell(d, 300, 600, 420, 60, (226, 233, 248))
    ell(d, 980, 596, 460, 66, (232, 238, 250))
    for x, hh in [(520, 70), (560, 56), (760, 64), (300, 58)]:
        pine(d, x, 575, hh)
    # la grange rouge de Lulu, toit enneigé
    bx, by = BARN
    d.rectangle([P(bx - 80), P(by - 96), P(bx + 80), P(by)], fill=(200, 60, 55))
    for yy in range(int(by - 86), int(by), 14):
        d.line([P(bx - 80), P(yy), P(bx + 80), P(yy)], fill=(180, 50, 48), width=P(2))
    d.polygon([(P(bx - 96), P(by - 92)), (P(bx + 96), P(by - 92)), (P(bx), P(by - 158))], fill=(160, 45, 45))
    d.polygon([(P(bx - 70), P(by - 112)), (P(bx + 70), P(by - 112)), (P(bx), P(by - 158))], fill=(250, 252, 255))
    d.rectangle([P(bx - 100), P(by - 98), P(bx + 100), P(by - 88)], fill=(250, 252, 255))
    d.rectangle([P(bx - 30), P(by - 60), P(bx + 30), P(by)], fill=(250, 245, 235))
    d.rectangle([P(bx - 25), P(by - 55), P(bx + 25), P(by)], fill=(170, 60, 55))
    d.line([P(bx - 25), P(by - 55), P(bx + 25), P(by)], fill=(250, 245, 235), width=P(4))
    d.line([P(bx + 25), P(by - 55), P(bx - 25), P(by)], fill=(250, 245, 235), width=P(4))
    circ(d, bx, by - 122, 11, (250, 245, 235))
    circ(d, bx, by - 122, 8, (255, 215, 110))
    # le premier plan : le champ de neige
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOW)
    for i in range(4):
        d.rectangle([0, P(618 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOW, SNOWD, (i + 1) / 5))
    rng = random.Random(43)
    for _ in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(616, 716)
        ell(d, x, y, rng.uniform(12, 26), 4, (205, 215, 238))
    for _ in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(612, 716)
        circ(d, x, y, 2.5, (255, 255, 255))
    pine(d, 1250, GY + 10, 240, (45, 115, 80))
    return img


def snowfall(d, t):
    dens = 1.0 - 0.7 * sunny(t)
    for i in range(46):
        if i > 46 * dens:
            break
        r = random.Random(500 + i)
        x = (r.uniform(0, 1280) + 20 * math.sin(t * 0.8 + i)) % 1280
        y = (r.uniform(0, 640) + t * r.uniform(25, 45)) % 640
        circ(d, x, y, r.uniform(3, 5.5), (255, 255, 255))


def glitter(d, t):
    if t < SUN_T:
        return
    for i in range(22):
        r = random.Random(900 + i)
        x, y = r.uniform(20, 1260), r.uniform(612, 712)
        tw = math.sin(t * 3 + i * 1.9)
        if tw > 0.4:
            star(d, x, y, 7 * tw, i, (255, 255, 255) if i % 2 else (255, 240, 150))


def sparkle_at(d, x, y, t, t0, dur=1.6, rr=34):
    g = (t - t0) / dur
    if 0 < g < 1:
        for i in range(4):
            a = i * math.pi / 2 + g * 3
            star(d, x + rr * math.cos(a), y + rr * math.sin(a), 10 * math.sin(math.pi * g), a, (255, 230, 90))


def pile_back(d, x=PILEX, k=1.0):
    ell(d, x, GY - 6, 118 * k, 74 * k, (205, 215, 238))
    ell(d, x - 4, GY - 10, 112 * k, 68 * k, (250, 252, 255))


def pile_front(d, x=PILEX, k=1.0):
    ell(d, x, GY + 28, 124 * k, 50 * k, (205, 215, 238))
    ell(d, x - 2, GY + 24, 118 * k, 46 * k, (250, 252, 255))
    for dx in (-60, -10, 45):
        circ(d, x + dx * k, GY - 14, 14 * k, (250, 252, 255))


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


def snowball(d, x, cy, r, rot=0.0):
    if r < 1:
        return
    circ(d, x, cy, r, (200, 210, 234))
    circ(d, x - 2, cy - 2, r - 3, (250, 252, 255))
    ell(d, x - r * 0.35, cy - r * 0.4, r * 0.25, r * 0.15, (255, 255, 255))
    for i in range(3):
        a = rot + i * 2.1
        circ(d, x + 0.6 * r * math.cos(a), cy + 0.6 * r * math.sin(a), max(2, r * 0.09), (215, 224, 242))


def flutter_scarf(d, fx, fy, k=1.3):
    q = k / 1.3
    d.rounded_rectangle([P(fx - 10 * q), P(fy - 13 * q), P(fx + 10 * q), P(fy - 7 * q)], radius=P(3 * q),
                        fill=(70, 140, 230))
    d.line([P(fx + 6 * q), P(fy - 9 * q), P(fx + 12 * q), P(fy + 6 * q)], fill=(70, 140, 230),
           width=max(1, P(4 * q)))


def carrot(d, x, y, k=1.0):
    d.polygon([(P(x), P(y - 7 * k)), (P(x), P(y + 7 * k)), (P(x + 34 * k), P(y + 3 * k))], fill=(255, 140, 40))
    d.line([P(x + 8 * k), P(y - 3 * k), P(x + 12 * k), P(y + 4 * k)], fill=(220, 105, 30), width=max(1, P(2)))
    d.line([P(x + 18 * k), P(y - 1 * k), P(x + 21 * k), P(y + 4 * k)], fill=(220, 105, 30), width=max(1, P(2)))
    for a in (-0.5, 0.0, 0.5):
        d.line([P(x), P(y), P(x - 14 * k * math.cos(a)), P(y - 12 * k * math.sin(a) - 4 * k)],
               fill=(80, 170, 80), width=max(1, P(4 * k)))


# ---------------------------------------------------------------- l'invitée : Nugget la petite poussine
CY, CYD, BEAK = (255, 214, 72), (238, 180, 40), (255, 140, 40)
HAT, HATD = (60, 200, 200), (35, 160, 170)


def knit_hat(d, hx, top, k=1.0):
    """Petit bonnet turquoise à pompon blanc ; top = haut de la tête."""
    d.pieslice([P(hx - 27 * k), P(top - 4 * k), P(hx + 27 * k), P(top + 44 * k)], 180, 360, fill=HAT)
    d.rounded_rectangle([P(hx - 29 * k), P(top + 14 * k), P(hx + 29 * k), P(top + 24 * k)], radius=P(4 * k),
                        fill=HATD)
    for i in range(5):
        d.line([P(hx - 16 * k + i * 8 * k), P(top + 2 * k), P(hx - 16 * k + i * 8 * k), P(top + 13 * k)],
               fill=HATD, width=max(1, P(2)))
    circ(d, hx, top - 6 * k, 9 * k, (255, 255, 255))


def chick(d, x, gy, t, mood="smile", talk=0.0, walk=0.0, lift=0.0, hat=True, flap=0.0):
    """Nugget, de face. Renvoie le haut de la tête (pompon compris)."""
    gy = gy - lift
    for sx in (-1, 1):
        ph = max(0.0, math.sin(walk * 12 + sx)) * 6 if walk else 0
        d.line([P(x + sx * 12), P(gy - 20), P(x + sx * 12), P(gy - 5 - ph)], fill=BEAK, width=P(5))
        for a in (-0.6, 0, 0.6):
            d.line([P(x + sx * 12), P(gy - 5 - ph), P(x + sx * 12 + 11 * math.sin(a)), P(gy - ph)],
                   fill=BEAK, width=P(4))
    wag = 3 * math.sin(walk * 12) if walk else 0
    ell(d, x + wag, gy - 44, 38, 33, CYD)
    ell(d, x + wag, gy - 45, 35, 30, CY)
    ell(d, x + wag, gy - 36, 20, 16, (255, 232, 140))
    fl = flap * (0.5 + 0.5 * math.sin(t * 22))
    for sx in (-1, 1):
        ell(d, x + wag + sx * 36, gy - 50 - 14 * fl, 11, 18 - 6 * fl, CYD)
    hx, hy = x + wag * 0.5, gy - 98
    circ(d, hx, hy, 29, CYD)
    circ(d, hx, hy - 1, 27, CY)
    if not hat:
        for dx in (-6, 0, 6):
            ell(d, hx + dx, hy - 30, 4, 9, CYD)
    eyes(d, hx, hy - 2, 11, 6, mood, t, 3.3)
    op = 6 * talk
    d.polygon([(P(hx - 8), P(hy + 7)), (P(hx + 8), P(hy + 7)), (P(hx), P(hy + 13 - op * 0.2))], fill=BEAK)
    d.polygon([(P(hx - 6), P(hy + 11 + op)), (P(hx + 6), P(hy + 11 + op)), (P(hx), P(hy + 18 + op))],
              fill=(230, 110, 30))
    circ(d, hx - 19, hy + 8, 5, (255, 160, 150))
    circ(d, hx + 19, hy + 8, 5, (255, 160, 150))
    if mood == "sad":
        u = (t * 1.6) % 1
        circ(d, hx - 12, hy + 2 + 18 * u, 3.5, (110, 190, 255))
    if hat:
        knit_hat(d, hx, hy - 30)
        return hx, hy - 46
    return hx, hy - 36


# ---------------------------------------------------------------- le petit oiseau bleu (surprise de la fin)
def birdie(d, x, y, t, flying):
    if flying:
        w = 14 * math.sin(t * 24)
        d.polygon([(P(x - 4), P(y - 4)), (P(x - 22), P(y - 8 - w)), (P(x - 8), P(y + 2))], fill=(70, 130, 220))
    ell(d, x, y, 15, 12, (90, 150, 235))
    ell(d, x + 2, y + 4, 9, 7, (250, 250, 255))
    circ(d, x + 11, y - 9, 9, (90, 150, 235))
    circ(d, x + 13, y - 11, 2.5, INK)
    d.polygon([(P(x + 19), P(y - 10)), (P(x + 27), P(y - 7)), (P(x + 19), P(y - 5))], fill=(255, 190, 60))
    d.polygon([(P(x - 13), P(y - 2)), (P(x - 26), P(y - 8)), (P(x - 24), P(y + 3))], fill=(70, 130, 220))
    if not flying:
        d.line([P(x - 2), P(y + 11), P(x - 2), P(y + 16)], fill=(255, 160, 60), width=P(3))
        d.line([P(x + 5), P(y + 11), P(x + 5), P(y + 16)], fill=(255, 160, 60), width=P(3))


def music_notes(d, x, y, t, t0, dur=1.6):
    g = (t - t0) / dur
    if not 0 < g < 1:
        return
    for i in range(2):
        u = clamp01(g * 1.4 - i * 0.3)
        if 0 < u < 1:
            nx, ny = x + 10 + 30 * u + i * 14, y - 20 - 50 * u
            col = (120, 90, 200) if i == 0 else (240, 100, 150)
            ell(d, nx, ny, 6, 5, col)
            d.line([P(nx + 5), P(ny), P(nx + 5), P(ny - 18)], fill=col, width=P(3))


ARM = ((SNOWX + 58, BODYCY - 40), (SNOWX + 112, BODYCY - 86))


def snowman(d, t):
    """Le bonhomme de neige : la grosse boule (posée après 118 s), la tête, le visage…"""
    if t < PUSH_T - 0.8:
        return
    if t < 118.0:
        return                                                # la boule roule encore (dessinée à part)
    snowball(d, SNOWX, BODYCY, BODY_R, -SNOWX / BODY_R)
    if t >= 133.6:                                            # bras en bâtons + boutons
        for sx in (-1, 1):
            a, b = ARM
            ax, bx_ = SNOWX + sx * (a[0] - SNOWX), SNOWX + sx * (b[0] - SNOWX)
            d.line([P(ax), P(a[1]), P(bx_), P(b[1])], fill=(120, 80, 50), width=P(6))
            mx, my = lerp(ax, bx_, 0.6), lerp(a[1], b[1], 0.6)
            d.line([P(mx), P(my), P(mx + sx * 18), P(my - 4)], fill=(120, 80, 50), width=P(4))
        for dy in (-40, -14, 12):
            circ(d, SNOWX, BODYCY + dy, 6, (80, 75, 95))
    if t >= HEAD_T + 0.9:
        snowball(d, SNOWX, HEADCY, HEAD_R, 0.4)
        if t >= 130.6:
            for sx in (-1, 1):
                circ(d, SNOWX + sx * 13, HEADCY - 8, 5, (60, 55, 75))
                circ(d, SNOWX + sx * 13 + 1.5, HEADCY - 9.5, 1.5, (255, 255, 255))
            big = sunny(t)
            for i in range(5):
                a = math.pi * (0.2 + 0.15 * i)
                rr = 16 + 2 * big
                circ(d, SNOWX + rr * math.cos(a), HEADCY + 8 + rr * 0.6 * math.sin(a) + 2 * big, 2.6,
                     (60, 55, 75))
            if big > 0.5:
                circ(d, SNOWX - 24, HEADCY + 8, 5, (255, 180, 190))
                circ(d, SNOWX + 24, HEADCY + 8, 5, (255, 180, 190))
        if t >= 131.8:
            carrot(d, SNOWX + 2, HEADCY + 4)
        if t >= 136.6:
            knit_hat(d, SNOWX, HEADCY - HEAD_R + 3, 1.15)


# ---------------------------------------------------------------- les boules de neige
def ball1(t):
    """La boule de Nuno (1er essai) : (x, cy, r, rot) ou None."""
    if not 50.0 <= t < 58.6:
        return None
    if t < 55.2:
        x, r = seg(t, 50.6, 55.2, 560, 460), lin(t, 50.0, 55.2, 18, 44)
    else:
        g = (t - 55.2) / 3.4
        x, r = lerp(460, 150, g * g), lerp(44, 78, g)
    return x, GY - r + 8, r, -x / 20


def ball2(t):
    """La boule de Lulu (3e essai)."""
    if not 85.0 <= t < 92.8:
        return None
    x = seg(t, 85.0, 92.8, 500, 642)
    r = lin(t, 85.0, 92.8, 18, 62)
    return x, GY - r + 8, r, x / 20


def big_ball(t):
    """La grosse boule poussée ensemble, avant d'être posée."""
    if not PUSH_T - 0.8 <= t < 118.0:
        return None
    if t < PUSH_T:
        r = 24 * back((t - PUSH_T + 0.8) / 0.6)
        return 480, GY - 24 + 8, r, 0.0
    x = seg(t, PUSH_T, 118.0, 480, SNOWX)
    r = lin(t, PUSH_T, 118.0, 24, BODY_R)
    return x, GY - r + 8, r, x / 30


def nug_ball(t, ns):
    """La petite boule de Nugget (qui deviendra la tête) : (x, cy, r, rot, portée) ou None."""
    if t < 28.0 or t >= HEAD_T + 0.9:
        return None
    if t < 50.0:                                             # elle la tient contre elle
        return ns["x"], ns["gy"] - ns["lift"] - 38, 14, 0.3, True
    if t < 50.6:
        x, y = arc_pos(t, 50.0, 50.6, (ns["x"], GY - 38), (ns["x"] - 90, GY - 6), 20)
        return x, y, 14, 0.3, False
    if t < 70.8:
        return ns["x"] - 90, GY - 6, 14, 0.3, False
    if t < 76.8:                                             # Flutter essaie de la soulever
        g = ease((t - 70.8) / 4.0)
        return ns["x"] - 90 + 5 * math.sin(t * 9), GY - 6 - 70 * g + 6 * math.sin(t * 13), 14, 0.3, False
    if t < 77.2:
        return ns["x"] - 90, lerp(GY - 76, GY - 6, ease((t - 76.8) / 0.4)), 14, 0.3, False
    if t < 108.6:
        return ns["x"] - 90, GY - 6, 14, 0.3, False
    if t < 118.8:
        return ns["x"] - 44, GY - 6, 14, ns["x"] / 14, False
    if t < 124.0:
        r = lin(t, 118.8, 122.2, 14, HEAD_R)
        return ns["x"] - r - 30, GY - r + 8, r, ns["x"] / 10, False
    if t < HEAD_T:
        return ns["top"][0], ns["top"][1] - HEAD_R + 10, HEAD_R, 0.4, True
    x, y = arc_pos(t, HEAD_T, HEAD_T + 0.9, (ns["x"], ns["top"][1] - HEAD_R + 10), (SNOWX, HEADCY), 70)
    return x, y, HEAD_R, 0.4, True


# ---------------------------------------------------------------- états des personnages
NUNO_PUSH0 = 480 - 24 - 50
NUNOF, NUGF = 1075, 680


def nuno_state(t):
    """x, gy, mood, lean, run"""
    x, gy, mood, lean, run = NUNOX, GY, "happy", 0.0, 0.0
    if t < 8.8:
        gy = GY - hop(t, 0.9, 0.6, 30)
        if 4.6 < t < 8.6:
            mood = "smile"
    elif t < 10.2:
        gy = GY - hop(t, 9.4, 0.5, 24)
    elif t < 11.2:
        g = (t - 10.2) / 1.0
        gy = GY + 40 * g - 170 * math.sin(math.pi * g)
        run = t
    elif t < 19.4:
        gy = GY + 40
        mood = "oops" if t < 12.0 else "happy"
        if 12.0 <= t < 14.6:
            lean = 5 * math.sin(t * 30)                       # il grelotte
        if 14.8 < t < 18.4:
            mood = "smile"
    elif t < 20.4:
        gy = GY + 40 - 40 * (t - 19.4) - 110 * math.sin(math.pi * (t - 19.4))
    elif t < 50.0:
        mood = "smile"
        if 43.4 < t < 46.4:
            mood = "sad"
        elif t >= 46.4 or 24.2 < t < 28.0:
            mood = "happy"
    elif t < 58.6:
        b = ball1(t)
        x = b[0] + b[2] + 52
        run = t if t > 50.6 else 0.0
        mood = "happy" if t < 57.0 else "oops"
        lean = -10
    elif t < 59.6:
        x, gy = arc_pos(t, 58.6, 59.6, (150 + 78 + 52, GY), (PILEX + 20, GY + 40), 80)
        mood, run = "oops", t
    elif t < 66.2:
        x, gy = PILEX + 20, GY + 40
        mood = "dizzy" if t < 62.4 else ("oops" if t < 65.0 else "happy")
    elif t < 67.6:
        x, gy = arc_pos(t, 66.2, 67.6, (PILEX + 20, GY + 40), (NUNOX, GY), 170)
        run = t
    elif t < 83.0:
        mood = "happy"
        if 71.6 < t < 75.0:
            mood = "smile"
        elif 76.8 < t < 80.0:
            mood = "oops"
    elif t < 92.8:
        x = seg(t, 83.0, 84.2, NUNOX, 760)
        if t < 84.2:
            run = t
        mood = "smile" if t < 91.6 else "oops"
    elif t < 99.0:
        x = 760
        gy = GY - hop(t, 93.0, 0.4, 20)
        mood = "dizzy" if t < 96.4 else "happy"
    elif t < 108.6:
        x = seg(t, 99.0, 100.4, 760, NUNOX)
        if t < 100.4:
            run = t
        mood = "sad" if 100.6 < t < 104.0 else ("smile" if t < 106.8 else "happy")
        gy = GY - hop(t, 107.6, 0.6, 30)
    elif t < PUSH_T:
        x, run = seg(t, 108.6, 111.0, NUNOX, NUNO_PUSH0), t
    elif t < 118.0:
        b = big_ball(t)
        x, run, lean = b[0] - b[2] - 50, t, 8
    elif t < 122.4:
        x = SNOWX - BODY_R - 50
        gy = GY - hop(t, 118.3, 0.6, 30)
    elif t < 124.0:
        x, run = seg(t, 122.4, 124.0, SNOWX - BODY_R - 50, 1040), t
    elif t < 125.2:
        x = 1040
    elif t < HEAD_T:
        x, gy = arc_pos(t, 125.2, HEAD_T, (1040, GY), (1040, GY), 90)
        run = t
    elif t < 128.0:
        x = 1040
    elif t < 129.6:
        x, run = seg(t, 128.0, 129.6, 1040, NUNOF), t
    else:
        x, mood = NUNOF, "happy"
        gy = GY - hop(t, SUN_T + 0.3, 0.7, 40)
        if 130.6 < t < 134.4:
            mood = "smile"
        if t > 144.0:
            gy = GY - dance(t, 0.0, 22)
    return x, gy, mood, lean, run


def lulu_state(t):
    """x, gy, mood, lift, walk"""
    x, gy, mood, lift, walk = LULUX, GY, "happy", 0.0, 0.0
    if t < 8.8:
        lift = 4 * abs(math.sin(t * 4.2 + 1.5))
    elif 43.4 < t < 46.4 or 100.6 < t < 104.0:
        mood = "sad"
    elif 56.0 < t < 60.6 or 76.8 < t < 79.6 or 92.8 <= t < 96.6 or 11.2 < t < 12.4:
        mood = "oops"
    elif 14.8 < t < 18.4 or 50.6 < t < 55.0 or 71.6 < t < 75.0 or 104.0 <= t < 106.8:
        mood = "smile"
    lift += hop(t, 56.2, 0.6, 24)
    if 85.0 <= t < 92.8:
        b = ball2(t)
        x, walk = b[0] - b[2] - 62, t
    elif 92.8 <= t < 98.0:
        x = 642 - 62 - 62
    elif 98.0 <= t < 100.0:
        x, walk = seg(t, 98.0, 100.0, 518, LULUX), t
    if 108.6 <= t:
        lift = 0.0
        mood = "happy"
        if t < PUSH_T:
            x, walk = seg(t, 108.6, 111.0, LULUX, NUNO_PUSH0 - 116), t
        elif t < 118.0:
            b = big_ball(t)
            x, walk = b[0] - b[2] - 50 - 116, t
        elif t < 126.0:
            x = SNOWX - BODY_R - 50 - 116
            lift = hop(t, 118.4, 0.6, 24)
        elif t < 128.6:
            x, walk = seg(t, 126.0, 128.6, SNOWX - BODY_R - 50 - 116, LULUX + 10), t
        else:
            x = LULUX + 10
            lift = hop(t, SUN_T + 0.4, 0.7, 34)
            if 130.6 < t < 134.4:
                mood = "smile"
            if t > 144.0:
                lift = dance(t, 0.4, 16)
    return x, gy, mood, lift, walk


def nugget_state(t, ntop):
    if t < 28.0:
        return None
    s = dict(x=NUGX, gy=GY, mood="smile", walk=0.0, lift=0.0, hat=t < 135.6, flap=0.0)
    if t < 33.0:
        s["x"], s["walk"] = seg(t, 28.0, 33.0, 1400, NUGX), t
    if t < 35.0 or 43.4 < t < 46.4 or 100.6 < t < 104.0:
        s["mood"] = "sad"
    elif 35.0 <= t < 39.6 or 46.4 <= t < 50.6 or 64.0 <= t < 69.6 or 81.8 <= t < 84.0 or 98.6 <= t < 100.6:
        s["mood"] = "happy"
    elif 57.0 < t < 64.0 or 76.8 < t < 80.6 or 92.0 < t < 96.6:
        s["mood"] = "oops"
        s["flap"] = 1.0 if t < 59.6 or 76.8 < t < 78 or 92.8 < t < 94 else 0.0
    if t >= 104.0:
        s["mood"] = "smile" if t < 106.8 else "happy"
        s["lift"] = hop(t, 107.6, 0.6, 30)
        if 106.8 < t < 108.4:
            s["flap"] = 1.0
    if 108.6 <= t < 111.0:
        s["x"], s["walk"] = seg(t, 108.6, 111.0, NUGX, 1040), t
    elif t >= 111.0:
        s["x"] = 1040
        s["lift"] = hop(t, 118.2, 0.5, 24)
        if 118.8 <= t < 122.2:
            s["x"] = 1040 + 22 * math.sin((t - 118.8) * 3.0)
            s["walk"] = t
    if t >= 124.0:
        top = (ntop[0], ntop[1] + 16)
        if t < 124.8:
            x, gy = arc_pos(t, 124.0, 124.8, (1040 + 22 * math.sin(3.4 * 3.0), GY), top, 70)
        elif t < HEAD_T:
            x, gy = top
        elif t < HEAD_T + 0.9:
            x, gy = arc_pos(t, HEAD_T, HEAD_T + 0.9, top, (SNOWX, HEADCY - HEAD_R + 6), 110)
        elif t < 128.6:
            x, gy = SNOWX, HEADCY - HEAD_R + 6
        elif t < 129.8:
            x, gy = arc_pos(t, 128.6, 129.8, (SNOWX, HEADCY - HEAD_R + 6), (NUGF, GY), 60)
        else:
            x, gy = NUGF, GY
        s["x"], s["gy"], s["lift"] = x, gy, 0.0
        s["flap"] = 1.0 if 124.0 <= t < 124.8 or HEAD_T <= t < 128.6 or 128.6 <= t < 129.8 else 0.0
        s["mood"] = "happy"
        if t >= 129.8:
            s["lift"] = hop(t, SUN_T + 0.2, 0.7, 30) + hop(t, 142.4, 0.6, 24)
            if 135.0 <= t < 136.8:
                s["flap"] = 1.0
            if t > 144.0:
                s["lift"] = dance(t, 0.8, 18)
                s["flap"] = 0.6
    return s


def HOVER(t):
    return 600 + 30 * math.sin(t * 1.2), 270 + 10 * math.sin(t * 2.6)


NOSE = (SNOWX + 2, HEADCY + 4)


def flutter_state(t):
    """(x, y, wing_speed, scale) ; ou None"""
    if t < 20.2:
        return None
    if t < 23.8:
        g = (t - 20.2) / 3.6
        a, b = (-60, 200), HOVER(23.8)
        x, y = lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g))
        return x, y - 80 * math.sin(g * 3.14), 16, 1.3
    if t < 69.6:
        return HOVER(t) + (14, 1.3)
    spot = (NUGX - 90, GY - 46)
    if t < 70.8:
        return toward(t, 69.6, 70.8, HOVER(69.6), spot) + (18, 1.3)
    if t < 76.8:
        g = ease((t - 70.8) / 4.0)
        return spot[0] + 5 * math.sin(t * 9), spot[1] - 70 * g + 6 * math.sin(t * 13), 30, 1.3
    lie = (NUGX - 90, GY - 12)
    if t < 77.2:
        return toward(t, 76.8, 77.2, spot, lie) + (30, 1.3)
    if t < 82.6:
        return lie[0], lie[1], 0, 1.3
    if t < 84.0:
        return toward(t, 82.6, 84.0, lie, HOVER(84.0)) + (16, 1.3)
    if t < PUSH_T:
        return HOVER(t) + (14, 1.3)
    if t < 118.0:
        b = big_ball(t)
        return b[0] + 10 * math.sin(t * 2), GY - 250 + 8 * math.sin(t * 3), 14, 1.3
    if t < 119.4:
        b = (SNOWX + 10 * math.sin(118 * 2), GY - 250)
        return toward(t, 118.0, 119.4, b, HOVER(119.4)) + (16, 1.3)
    if t < 129.8:
        return HOVER(t) + (14, 1.3)
    hold = (NOSE[0] + 16, NOSE[1] - 28)
    if t < 131.8:
        return toward(t, 129.8, 131.8, HOVER(129.8), hold) + (18, 1.3)
    if t < 133.2:
        return toward(t, 131.8, 133.2, hold, HOVER(133.2)) + (16, 1.3)
    if t < 144.0:
        return HOVER(t) + (14, 1.3)
    u = t - 144.0
    return 640 + 240 * math.sin(u * 1.3), 280 + 40 * math.sin(u * 2.6), 18, 1.3


def bird_pos(t):
    if t < BIRD_T:
        return None
    perch = (2 * SNOWX - ARM[1][0] + 6, ARM[1][1] - 16)
    if t < BIRD_T + 1.4:
        x, y = arc_pos(t, BIRD_T, BIRD_T + 1.4, (-40, 180), perch, -60)
        return x, y, True
    return perch[0], perch[1] - hop(t, BIRD_T + 1.6, 0.3, 6) - hop(t, BIRD_T + 4.2, 0.3, 6) \
        - hop(t, 152.0, 0.3, 6), False


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    if t > SUN_T - 0.5:
        sun(d, t)
    clouds(d, t)
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    glitter(d, t)
    pile_back(d)
    tops = {}

    nx, ngy, nmood, nlean, nrun = nuno_state(t)
    lx, lgy, lmood, llift, lwalk = lulu_state(t)
    if 11.2 <= t < 20.4:
        pile_back(d, NUNOX, 0.8)
    tops["lulu"] = lamb(d, lx, lgy - llift, t, lmood, talking("lulu", t), False, 0.0, lwalk, 0.0)

    snowman(d, t)
    for b in (ball1(t), ball2(t), big_ball(t)):
        if b:
            snowball(d, b[0], b[1], b[2], b[3])

    # Nuno d'abord (pour connaître le haut de sa tête), Nugget peut monter dessus
    nimg_top = None
    ns = nugget_state(t, (nx, ngy - 230))
    nb = None
    if ns:
        ns["top"] = None
    # dessin : Nugget derrière Nuno sauf quand elle est sur sa tête
    on_top = ns is not None and t >= 124.0
    if ns and not on_top:
        ns["top"] = chick(d, ns["x"], ns["gy"], t, ns["mood"], talking("nugget", t), ns["walk"], ns["lift"],
                          ns["hat"], ns["flap"])
        nb = nug_ball(t, ns)
        if nb:
            snowball(d, nb[0], nb[1], nb[2], nb[3])
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    ntop = tops["nuno"]
    if ns and on_top:
        ns["top"] = chick(d, ns["x"], ns["gy"], t, ns["mood"], talking("nugget", t), ns["walk"], ns["lift"],
                          ns["hat"], ns["flap"])
        nb = nug_ball(t, ns)
        if nb:
            snowball(d, nb[0], nb[1], nb[2], nb[3])
    if ns:
        tops["nugget"] = ns["top"]
    if 11.2 <= t < 20.4:
        pile_front(d, NUNOX, 0.8)
    if 59.6 <= t < 66.2:
        pile_front(d)
    if 11.2 <= t < 26.0 or 59.6 <= t < 76.0 or 92.8 <= t < 100.4:
        snowcap(d, ntop)

    # le bonnet de Nugget s'envole sur la tête du bonhomme
    if ns and 135.6 <= t < 136.6:
        hx, hy = arc_pos(t, 135.6, 136.6, (ns["top"][0], ns["top"][1] + 6), (SNOWX, HEADCY - HEAD_R + 3), 90)
        knit_hat(d, hx, hy, lerp(1.0, 1.15, (t - 135.6)))

    fp = flutter_state(t)
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, fp[3], (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
        flutter_scarf(d, fp[0], fp[1], fp[3])
        if 129.8 <= t < 131.8:
            carrot(d, fp[0] - 14, fp[1] + 28)
        if 77.2 <= t < 88.0:                                   # Flutter toute pleine de neige
            for i, (dx, dy) in enumerate([(-22, -14), (20, -10), (-14, 10), (16, 12), (0, -30)]):
                circ(d, fp[0] + dx, fp[1] + dy, 5, (255, 255, 255))
        if 77.4 < t < 80.4:
            dizzy_stars(d, tops["flutter"], t, 26)
    bp = bird_pos(t)
    if bp:
        birdie(d, bp[0], bp[1], t, bp[2])
        for t0 in (BIRD_T + 1.6, BIRD_T + 4.2, 152.0):
            music_notes(d, bp[0], bp[1], t, t0)
    snowfall(d, t)

    # ---------------- effets
    if 11.2 < t < 12.6:
        snow_splat(d, NUNOX, GY - 100, (t - 11.2) / 1.4, 12, 30)
    if 58.6 < t < 60.0:
        snow_splat(d, PILEX + 40, GY - 80, (t - 58.6) / 1.4, 14, 40)
    if 59.8 < t < 62.4:
        dizzy_stars(d, ntop, t)
    if 76.9 < t < 78.0:
        snow_splat(d, NUGX - 90, GY - 40, (t - 76.9) / 1.1, 8, 14)
    if 92.8 < t < 94.2:
        snow_splat(d, 700, GY - 110, (t - 92.8) / 1.4, 14, 40)
    if 93.2 < t < 96.4:
        dizzy_stars(d, ntop, t, 34)
    if ns and 106.8 < t < 108.2:
        splash_stars(d, ns["top"][0], ns["top"][1], (t - 106.8) / 1.4, 8, 30)
    sparkle_at(d, 480, GY - 30, t, PUSH_T - 0.8, 1.2)
    sparkle_at(d, SNOWX, HEADCY, t, HEAD_T + 0.9, 1.4, 50)
    sparkle_at(d, SNOWX, HEADCY - 6, t, 130.6, 1.4, 30)
    sparkle_at(d, NOSE[0] + 20, NOSE[1], t, 131.8, 1.2, 24)
    sparkle_at(d, SNOWX, BODYCY - 40, t, 133.6, 1.4, 90)
    sparkle_at(d, SNOWX, HEADCY - HEAD_R, t, 136.6, 1.4, 34)
    if ns and 142.2 < t < 144.4:
        hearts(d, ns["top"][0], ns["top"][1], (t - 142.2) / 2.2)
    if 138.4 < t < 140.4:
        hearts(d, SNOWX, HEADCY - HEAD_R - 20, (t - 138.4) / 2.0)

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "nugget", "flutter"):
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
        if t0 - 0.1 <= t <= t1 + 0.9 and who in ANCHORS and side != "none":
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

