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



# ---------------------------------------------------------------- monde : la flaque gelée devant la cabane ronde de Lolly, un matin d'hiver
PILEX = 120                                    # le gros tas de neige (Nuno y glisse)
HUTX = 1185                                    # la petite cabane ronde de Lolly
ICEX = 640                                     # la flaque gelée où Mr. Hop est coincé
ICEH0 = 82
LULUX = 360
BALL0 = 262
SNOW, SNOWD, SNOWS = (245, 248, 255), (215, 225, 245), (190, 205, 235)
NOTEC = [(255, 110, 150), (90, 170, 255), (255, 200, 50), (130, 210, 110), (190, 120, 235)]
PONCHO = [(235, 85, 95), (250, 200, 60), (60, 180, 170), (240, 120, 180)]
PINK = (255, 130, 180)


def clear(t):
    """0 = matin nuageux, 1 = grand soleil (quand tout le monde souffle)."""
    return ease((t - 125.0) / 8.0)


def pine(d, x, y, h, col=(55, 130, 95)):
    d.rectangle([P(x - 7), P(y - 16), P(x + 7), P(y)], fill=(110, 80, 55))
    for k in range(3):
        w = (0.55 - k * 0.12) * h
        y0 = y - 10 - k * h * 0.27
        d.polygon([(P(x - w / 2), P(y0)), (P(x + w / 2), P(y0)), (P(x), P(y0 - h * 0.45))],
                  fill=lerpc(col, (80, 160, 120), k * 0.25))
        d.polygon([(P(x - w * 0.22), P(y0 - h * 0.25)), (P(x + w * 0.22), P(y0 - h * 0.25)),
                   (P(x), P(y0 - h * 0.45))], fill=SNOW)


def cloud(d, x, y, k, col=(250, 252, 255)):
    for dx, dy, r in [(-40, 5, 28), (0, -12, 36), (40, 5, 28)]:
        circ(d, x + dx * k, y + dy * k, r * k, col)
    d.rounded_rectangle([P(x - 62 * k), P(y), P(x + 62 * k), P(y + 32 * k)], radius=P(16 * k), fill=col)


def sky(d, t):
    g = clear(t)
    top = lerpc((150, 168, 205), (95, 165, 245), g)
    bot = lerpc((220, 226, 240), (205, 232, 255), g)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


def sun(d, t):
    g = clear(t)
    cx, cy = 1090, lerp(150, 115, g)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 62 * math.cos(a)), P(cy + 62 * math.sin(a)),
                P(cx + 84 * math.cos(a)), P(cy + 84 * math.sin(a))], fill=(255, 205, 60), width=P(8))
    circ(d, cx, cy, 52, (255, 215, 70))
    circ(d, cx, cy, 45, (255, 228, 100))
    for sx in (-1, 1):
        if g < 0.5:                                         # le soleil dort encore
            d.arc([P(cx + sx * 15 - 6), P(cy - 10), P(cx + sx * 15 + 6), P(cy - 2)], 0, 180, fill=(90, 60, 40),
                  width=P(4))
        else:
            circ(d, cx + sx * 15, cy - 7, 5, (90, 60, 40))
    d.arc([P(cx - 16), P(cy - 2), P(cx + 16), P(cy + 20)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 27, cy + 9, 7, (255, 170, 120))
    circ(d, cx + 27, cy + 9, 7, (255, 170, 120))
    # le gros nuage gris qui cache le soleil, puis s'en va
    gx = lerp(1080, 1520, g)
    cloud(d, gx, cy + 4, 1.45, (205, 212, 228))
    cloud(d, gx - 20, cy - 6, 1.3, (222, 228, 240))


def flower(d, x, y, col, r=7):
    for k in range(5):
        a = k * 2 * math.pi / 5
        circ(d, x + r * math.cos(a), y + r * math.sin(a), r * 0.75, col)
    circ(d, x, y, r * 0.6, (255, 220, 70))


@lru_cache(None)
def make_land():
    img = Image.new("RGBA", (int(W * S), int(H * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for row, (col, base) in enumerate([((160, 150, 215), 560), ((182, 172, 228), 585)]):
        peaks = [(150, 330), (500, 300), (820, 340), (1100, 300), (1300, 340)] if row == 0 else \
                [(330, 430), (660, 410), (960, 425), (1230, 410)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.35
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
    for cx, cy, rx, ry, c in [(250, 606, 380, 46, SNOWD), (820, 600, 420, 52, (225, 233, 248)),
                              (1200, 606, 300, 44, SNOWD)]:
        ell(d, cx, cy, rx, ry, c)
    # la grange rouge de Lulu, au loin (toit enneigé)
    gx, gy = 760, 590
    d.rectangle([P(gx - 34), P(gy - 40), P(gx + 34), P(gy)], fill=(200, 70, 70))
    d.polygon([(P(gx - 42), P(gy - 38)), (P(gx + 42), P(gy - 38)), (P(gx), P(gy - 70))], fill=(120, 60, 60))
    d.polygon([(P(gx - 30), P(gy - 48)), (P(gx + 30), P(gy - 48)), (P(gx), P(gy - 70))], fill=SNOW)
    d.rectangle([P(gx - 10), P(gy - 24), P(gx + 10), P(gy)], fill=(250, 245, 240))
    for x, hh in [(300, 70), (360, 84), (420, 60), (880, 80), (950, 66)]:
        pine(d, x, 604, hh)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOW)
    for i in range(4):
        d.rectangle([0, P(620 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOW, SNOWD, (i + 1) / 7))
    rng = random.Random(29)
    for _ in range(36):                                      # touffes d'herbe qui sortent de la neige
        x, y = rng.uniform(0, 1280), rng.uniform(612, 716)
        if abs(x - ICEX) < 110:
            continue
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(110, 160, 110), width=P(3))
        d.line([P(x + 4), P(y), P(x + 6), P(y - 8)], fill=(110, 160, 110), width=P(3))
    # la petite cabane ronde de Lolly (murs ocre, toit de neige en dôme, porte ronde rose)
    hb = GY - 18
    pine(d, HUTX - 110, hb - 30, 120)
    d.rounded_rectangle([P(HUTX - 82), P(hb - 100), P(HUTX + 82), P(hb)], radius=P(20), fill=(215, 160, 110))
    rng = random.Random(8)
    for _ in range(14):
        x, y = rng.uniform(HUTX - 70, HUTX + 70), rng.uniform(hb - 85, hb - 10)
        ell(d, x, y, 9, 5, (200, 140, 95))
    d.pieslice([P(HUTX - 100), P(hb - 190), P(HUTX + 100), P(hb - 20)], 180, 360, fill=(240, 205, 120))
    d.pieslice([P(HUTX - 104), P(hb - 196), P(HUTX + 104), P(hb - 40)], 180, 360, fill=SNOW)
    for dx in (-70, -20, 30, 76):
        ell(d, HUTX + dx, hb - 108, 16, 10, SNOW)
    d.rectangle([P(HUTX + 40), P(hb - 210), P(HUTX + 60), P(hb - 160)], fill=(150, 110, 90))
    d.rectangle([P(HUTX + 36), P(hb - 216), P(HUTX + 64), P(hb - 206)], fill=SNOW)
    d.pieslice([P(HUTX - 34), P(hb - 86), P(HUTX + 34), P(hb - 18)], 180, 360, fill=PINK)
    d.rectangle([P(HUTX - 34), P(hb - 52), P(HUTX + 34), P(hb)], fill=PINK)
    circ(d, HUTX + 20, hb - 36, 4, (255, 220, 70))
    circ(d, HUTX - 60, hb - 60, 13, (120, 90, 70))
    circ(d, HUTX - 60, hb - 60, 10, (255, 225, 140))
    # le gros tas de neige (arrière)
    ell(d, PILEX, GY - 18, 92, 62, SNOWD)
    ell(d, PILEX - 6, GY - 22, 86, 56, SNOW)
    # la flaque (dessous la glace)
    ell(d, ICEX, GY + 4, 100, 16, (150, 200, 240))
    ell(d, ICEX, GY + 2, 92, 12, (175, 220, 250))
    return img


def pile_front(d):
    ell(d, PILEX, GY + 2, 98, 46, SNOWD)
    ell(d, PILEX - 4, GY - 2, 92, 42, SNOW)
    ell(d, PILEX - 30, GY - 16, 30, 12, (255, 255, 255))


def snowfall(d, t, a):
    if a <= 0:
        return
    for i in range(34):
        r = random.Random(900 + i)
        if r.random() > a:
            continue
        x = (r.uniform(0, 1400) + 25 * math.sin(t * 0.8 + i)) % 1320 - 20
        y = (r.uniform(0, 620) + t * r.uniform(25, 45)) % 640
        circ(d, x, y, r.uniform(3, 5), (255, 255, 255))


def sparkles(d, t, a=1.0):
    for i in range(16):
        r = random.Random(300 + i)
        x, y = r.uniform(20, 1260), r.uniform(614, 712)
        tw = math.sin(t * 3 + i * 2.1) * (0.6 + 0.6 * a)
        if tw > 0.6:
            star(d, x, y, 7 * tw, i, (255, 255, 255))


def snow_puff(d, cx, cy, g, n=10, rr=40):
    if not 0 < g < 1:
        return
    for i in range(n):
        a = math.pi + i * math.pi / (n - 1)
        rad = rr + 90 * g
        circ(d, cx + rad * math.cos(a), cy + rad * 0.9 * math.sin(a) + 120 * g * g, 10 * (1 - g) + 2,
             SNOW if i % 2 else (255, 255, 255))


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


def confetti(d, t, a):
    if a <= 0:
        return
    for i in range(40):
        r = random.Random(700 + i)
        x = (r.uniform(0, 1280) + 30 * math.sin(t * 1.1 + i)) % 1280
        y = (r.uniform(0, 720) + t * r.uniform(35, 60)) % 740 - 10
        if r.random() < a:
            if i % 2:
                star(d, x, y, 8, t * 2 + i, NOTEC[i % 5])
            else:
                flower(d, x, y, NOTEC[i % 5], 5)


def puffs(d, src, dst, t, t0, t1, n=5, size=12):
    """Petits nuages de souffle chaud (blanc-rose) qui vont de la bouche vers la glace."""
    if not t0 < t < t1:
        return
    fade = min(ease((t - t0) / 0.3), ease((t1 - t) / 0.3))
    for i in range(n):
        u = ((t - t0) * 1.3 + i / n) % 1
        x = lerp(src[0], dst[0], u)
        y = lerp(src[1], dst[1], u) + 6 * math.sin(u * 9 + i)
        r = size * (0.45 + 0.8 * u) * fade * (1 - 0.5 * u * u)
        if r > 1.5:
            circ(d, x, y, r, lerpc((255, 225, 235), (255, 250, 252), u))


# ---------------------------------------------------------------- Mr. Hop, le petit lapin en tricot, et la glace
def ice_h(t):
    h = ICEH0
    if t > 99.0:
        h = lerp(ICEH0, 60, ease((t - 99.0) / 5.0))
    if t > 128.0:
        h = lerp(60, 0, ease((t - 128.0) / 6.0))
    return h


def ice_top(t):
    return GY + 5 - ice_h(t)


def toy(d, x, y, t, wet=False, fluffy=0.0):
    """Mr. Hop : petit lapin rose en tricot avec un nœud bleu. (x, y) = centre de la tête-corps."""
    pk, pkd = (245, 165, 200), (220, 130, 170)
    for sx in (-1, 1):
        ell(d, x + sx * 8, y - 30, 6, 13, pkd)
        ell(d, x + sx * 8, y - 30, 3, 9, (255, 215, 230))
    ell(d, x, y + 10, 15, 15, pkd)
    ell(d, x, y + 9, 13, 13, pk)
    circ(d, x, y - 10, 14, pkd)
    circ(d, x, y - 11, 12, pk)
    circ(d, x - 5, y - 13, 2.2, INK)
    circ(d, x + 5, y - 13, 2.2, INK)
    circ(d, x, y - 7, 2, (200, 90, 120))
    d.polygon([(P(x - 10), P(y - 6)), (P(x - 10), P(y + 4)), (P(x), P(y - 1))], fill=(80, 150, 240))
    d.polygon([(P(x + 10), P(y - 6)), (P(x + 10), P(y + 4)), (P(x), P(y - 1))], fill=(80, 150, 240))
    circ(d, x, y - 1, 3, (60, 120, 220))
    for sx in (-1, 1):
        ell(d, x + sx * 9, y + 22, 6, 4, pkd)
    if wet:
        for i in range(3):
            u = (t * 1.7 + i * 0.33) % 1
            circ(d, x - 12 + 12 * i, y + 18 + 22 * u, 3, (110, 190, 255))
    if fluffy > 0:
        for i in range(5):
            a = t * 3 + i * 1.26
            star(d, x + 26 * math.cos(a), y - 6 + 22 * math.sin(a), 5 * fluffy, a, (255, 240, 140))


def ice_layer(img, t, front=False):
    h = ice_h(t)
    if h < 1:
        return
    w = 70 * (0.55 + 0.45 * h / ICEH0)
    y1, y0 = GY + 5, GY + 5 - h
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if front:                                                # le bas de la glace, devant les pattes de Lulu
        y0 = max(y0, y1 - 30)
        d.rounded_rectangle([P(ICEX - w), P(y0), P(ICEX + w), P(y1)], radius=P(10), fill=(170, 215, 245, 215))
        img.paste(layer, (0, 0), layer)
        return
    d.rounded_rectangle([P(ICEX - w - 3), P(y0 - 3), P(ICEX + w + 3), P(y1)], radius=P(18), fill=(120, 175, 225, 200))
    d.rounded_rectangle([P(ICEX - w), P(y0), P(ICEX + w), P(y1)], radius=P(16), fill=(185, 225, 250, 150))
    d.polygon([(P(ICEX - w + 12), P(y0 + 10)), (P(ICEX - w + 26), P(y0 + 10)), (P(ICEX - w + 14), P(y1 - 10)),
               (P(ICEX - w + 4), P(y1 - 10))], fill=(255, 255, 255, 170))
    ell(d, ICEX + w * 0.4, y0 + 6, w * 0.35, 4, (255, 255, 255, 200))
    img.paste(layer, (0, 0), layer)


def ice_shine(d, t):
    h = ice_h(t)
    if h < 4:
        return
    w = 70 * (0.55 + 0.45 * h / ICEH0)
    for i in range(3):
        tw = math.sin(t * 2.4 + i * 2.2)
        if tw > 0.5:
            star(d, ICEX - w * 0.6 + i * w * 0.6, GY + 5 - h * (0.3 + 0.25 * i), 8 * tw, i, (255, 255, 255))


def drips(d, t, a):
    if a <= 0:
        return
    h = ice_h(t)
    w = 70 * (0.55 + 0.45 * h / ICEH0)
    for i in range(6):
        u = (t * 1.4 + i / 6) % 1
        x = ICEX - w + 4 + (2 * w - 8) * ((i * 0.37) % 1)
        circ(d, x, GY + 5 - h * 0.7 + 50 * u, 4 * a, (110, 190, 255))


# ---------------------------------------------------------------- l'invitée : Lolly la petite lama
LC, LCD, HOOF = (252, 240, 220), (226, 206, 180), (130, 95, 75)


def llama(d, x, gy, t, mood="smile", talk=0.0, walk=0.0, lift=0.0, lean=0.0):
    """Lolly la petite lama (de face), poncho arc-en-ciel, pompons roses aux oreilles.
    Renvoie (haut de la tête, bouche, poitrine)."""
    by = gy - 70 - lift
    for i, lx in enumerate((-30, -11, 11, 30)):
        ph = max(0.0, math.sin(walk * 12 + i * 1.6)) * 8 if walk else 0
        d.rectangle([P(x + lx - 7), P(by + 8), P(x + lx + 7), P(gy - 9 - ph)], fill=LCD if i in (0, 3) else LC)
        d.rectangle([P(x + lx - 8), P(gy - 11 - ph), P(x + lx + 8), P(gy - ph)], fill=HOOF)
    ell(d, x, by, 48, 40, LCD)
    ell(d, x, by - 2, 45, 37, LC)
    hx, hy = x + lean, by - 128
    d.rectangle([P(x + lean * 0.4 - 16), P(hy + 20), P(x + lean * 0.4 + 16), P(by - 40)], fill=LCD)
    d.rectangle([P(x + lean * 0.4 - 13), P(hy + 20), P(x + lean * 0.4 + 13), P(by - 40)], fill=LC)
    # poncho arc-en-ciel avec franges
    ys = [by - 42, by - 26, by - 10, by + 6, by + 22]
    wid = lambda y: lerp(26, 54, (y - ys[0]) / (ys[-1] - ys[0]))
    for k in range(4):
        y0, y1 = ys[k], ys[k + 1]
        d.polygon([(P(x - wid(y0)), P(y0)), (P(x + wid(y0)), P(y0)), (P(x + wid(y1)), P(y1)),
                   (P(x - wid(y1)), P(y1))], fill=PONCHO[k])
    for k in range(9):
        fx = x - 50 + k * 12.5
        d.line([P(fx), P(ys[-1]), P(fx), P(ys[-1] + 9)], fill=PONCHO[k % 4], width=P(4))
    # oreilles en banane + pompons roses
    for sx in (-1, 1):
        ell(d, hx + sx * 20, hy - 34, 9, 21, LCD)
        ell(d, hx + sx * 20, hy - 33, 4, 14, (255, 190, 200))
        circ(d, hx + sx * 22, hy - 56, 8, PINK)
        circ(d, hx + sx * 20, hy - 58, 3, (255, 200, 225))
    ell(d, hx, hy, 31, 30, LCD)
    ell(d, hx, hy - 1, 29, 28, LC)
    for dx, dy in [(-12, -26), (0, -31), (12, -26)]:
        circ(d, hx + dx, hy + dy, 11, (255, 250, 240))
    ell(d, hx, hy + 16, 20, 14, (255, 247, 235))
    circ(d, hx - 6, hy + 11, 2.5, (150, 100, 90))
    circ(d, hx + 6, hy + 11, 2.5, (150, 100, 90))
    mouth(d, hx, hy + 21, mood, talk, 7)
    eyes(d, hx, hy - 7, 13, 9, mood, t, 0.4)
    circ(d, hx - 22, hy + 8, 5, (255, 165, 185))
    circ(d, hx + 22, hy + 8, 5, (255, 165, 185))
    if mood == "sad":
        u = (t * 1.6) % 1
        circ(d, hx - 13, hy + 2 + 22 * u, 3.5, (110, 190, 255))
    return (hx, hy - 62), (hx, hy + 22), (x, by - 14)


# ---------------------------------------------------------------- états des personnages
NUNO_X = 830


def nuno_state(t):
    """x, gy, mood, lean, run, buried"""
    x, gy, mood, lean, run, bur = 540, GY, "happy", 0.0, 0.0, False
    it = GY + 5 - ICEH0
    if t < 24.0:
        gy = GY - hop(t, 0.9, 0.6, 30) - hop(t, 20.8, 0.6, 34)
        if 9.2 < t < 10.4:
            lean = 9 * math.sin(t * 26)
        if 9.2 < t < 17.4:
            mood = "oops"
        elif 17.4 <= t < 20.2:
            mood = "closed"
        elif 4.6 < t < 9.2:
            mood = "smile"
    elif t < 26.4:
        x, run = seg(t, 24.0, 26.4, 540, NUNO_X), t
    elif t < 55.0:
        x = NUNO_X
        if 29.2 < t < 32.0 or 47.6 < t < 50.2:
            mood = "sad"
        elif 32.0 <= t < 41.0:
            mood = "smile"
        elif 41.0 <= t < 42.8:
            mood = "sad"
    elif t < 56.0:
        x, gy = arc_pos(t, 55.0, 56.0, (NUNO_X, GY), (ICEX, it), 120)
    elif t < 60.6:
        x, gy, mood = ICEX, it - abs(math.sin((t - 56.0) * math.pi / 0.8)) * 18, "strain"
    elif t < 61.4:
        x, gy, mood = lerp(ICEX, ICEX - 40, (t - 60.6) / 0.8), it, "oops"
        lean = 14 * math.sin(t * 30)
    elif t < 63.0:
        g = (t - 61.4) / 1.6
        x = lerp(ICEX - 40, PILEX + 60, g)
        gy = lerp(it, GY, clamp01(g / 0.2))
        lean, mood = 10 * math.sin(t * 18), "happy"
    elif t < 63.4:
        x, gy = arc_pos(t, 63.0, 63.4, (PILEX + 60, GY), (PILEX, GY + 30), 40)
        mood = "oops"
    elif t < 70.0:
        x, gy, bur, mood = PILEX, GY + 30, True, ("oops" if t < 68.2 else "smile")
    elif t < 70.6:
        x, gy = arc_pos(t, 70.0, 70.6, (PILEX, GY + 30), (PILEX + 70, GY), 70)
    elif t < 72.6:
        x, run = seg(t, 70.6, 72.6, PILEX + 70, NUNO_X), t
    elif t < 123.0:
        x = NUNO_X
        if 84.0 < t < 86.4 or 102.6 < t < 105.4:
            mood = "oops"
        elif 91.6 < t < 93.4 or 111.2 < t < 113.4:
            mood = "sad"
        elif 113.4 < t < 116.0:
            gy = GY - hop(t, 113.9, 0.6, 30)
    elif t < 125.0:
        x, run = seg(t, 123.0, 125.0, NUNO_X, 905), t
    else:
        x = 905
        if 127.6 < t < 134.0:
            mood = "puff"
        if t > 151.8:
            gy = GY - dance(t, 0.0, 20)
    return x, gy, mood, lean, run, bur


def lulu_state(t):
    """x, gy, mood, lift, walk"""
    x, gy, mood, lift, walk = LULUX, GY, "happy", 0.0, 0.0
    sit = ice_top(t) + 45
    if t < 9.2:
        lift = 4 * abs(math.sin(t * 4.2 + 1.5))
    elif t < 17.4:
        mood = "happy" if t < 12.6 else "smile"
    elif t < 20.2:
        mood = "puff"
    elif 29.2 < t < 32.0 or 47.6 < t < 50.2:
        mood = "sad"
    elif 60.8 < t < 64.0 or 84.0 < t < 86.4:
        mood = "oops"
    elif 94.8 <= t < 97.4:
        x, walk = seg(t, 94.8, 97.4, LULUX, 560), t
    elif 97.4 <= t < 98.2:
        x, gy = arc_pos(t, 97.4, 98.2, (560, GY), (625, sit), 70)
    elif 98.2 <= t < 104.0:
        x, gy = 625, sit
        mood = "closed" if t < 102.4 else "oops"
        if t > 102.4:
            x += 3 * math.sin(t * 45)
    elif 104.0 <= t < 105.0:
        x, gy = arc_pos(t, 104.0, 105.0, (625, sit), (470, GY), 130)
        mood = "oops"
    elif t >= 105.0:
        x = 470
        if 111.2 < t < 113.4:
            mood = "sad"
        elif 127.6 < t < 134.0:
            mood = "puff"
        elif 143.6 < t < 148.4:
            mood = "closed"
        elif t > 151.8:
            lift = dance(t, 0.4, 16)
    return x, gy, mood, lift, walk


def lolly_state(t):
    """dict : x, mood, walk, lift ; ou None"""
    if t < 29.0:
        return None
    s = dict(x=1010, mood="smile", walk=0.0, lift=0.0)
    if t < 31.6:
        s["x"], s["walk"] = seg(t, 29.0, 31.6, HUTX, 1010), t
    if 29.0 <= t < 36.8 or 41.0 < t < 42.8 or 47.6 <= t < 50.2 or 91.6 < t < 93.4:
        s["mood"] = "sad"
    elif 56.0 < t < 63.4 or 84.0 < t < 86.4 or 102.6 < t < 105.4:
        s["mood"] = "oops"
    elif 50.2 <= t < 55.0 or 70.0 < t < 72.6 or 105.4 < t < 111.0:
        s["mood"] = "happy"
    elif t >= 113.4:
        s["mood"] = "happy"
    if 123.0 <= t < 125.0:
        s["x"], s["walk"] = seg(t, 123.0, 125.0, 1010, 775), t
    elif 125.0 <= t < 134.6:
        s["x"] = 775
        if 127.6 < t < 134.0:
            s["mood"] = "puff"
    elif 134.6 <= t < 136.6:
        s["x"], s["walk"] = seg(t, 134.6, 136.6, 775, 700), t
    elif t >= 136.6:
        s["x"] = 700
        if 140.4 < t < 142.0:
            s["mood"] = "sad"
        elif 142.0 <= t < 148.4:
            s["mood"] = "smile"
        if t > 151.8:
            s["lift"] = dance(t, 0.8, 18)
    return s


def HOVER(t):
    return 640 + 40 * math.sin(t * 1.2), 285 + 12 * math.sin(t * 2.6)


ICEF = lambda t: (735 + 6 * math.sin(t * 1.6), 500 + 8 * math.sin(t * 2.6) + 30 * ease((t - 81.6) / 2.0))
ABOVE = lambda t: (640 + 10 * math.sin(t * 1.4), 455 + 8 * math.sin(t * 2.4))


def flutter_state(t, ltop):
    """(x, y, wing_speed)"""
    if t < 23.6:
        return None
    if t < 26.6:                                              # elle arrive en faisant une boucle
        g = (t - 23.6) / 3.0
        a, b = (-60, 200), HOVER(26.6)
        x, y = lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g))
        return x + 60 * math.sin(g * 6.3) * (1 - g), y - 60 * math.sin(g * 3.14), 16
    if t < 72.8:
        return HOVER(t) + (14,)
    if t < 74.6:
        return toward(t, 72.8, 74.6, HOVER(72.8), ICEF(74.6)) + (16,)
    if t < 84.0:
        return ICEF(t) + ((8,) if t > 81.6 else (14,))
    it = ice_top(t)
    if t < 85.0:                                              # elle se pose sur la glace et glisse
        g = (t - 84.0) / 1.0
        if g < 0.3:
            return lerp(ICEF(84.0)[0], 610, g / 0.3), lerp(ICEF(84.0)[1], it - 22, g / 0.3), 6
        return lerp(610, 720, (g - 0.3) / 0.7), it - 22, 4
    if t < 86.2:
        tgt = (ltop[0], ltop[1] + 10) if ltop else (1010, 400)
        x, y = arc_pos(t, 85.0, 86.2, (720, it - 22), tgt, 120)
        return x, y, 20
    if t < 92.0:
        tgt = (ltop[0], ltop[1] + 10) if ltop else (1010, 400)
        return tgt[0], tgt[1], 3
    if t < 93.6:
        tgt = (ltop[0], ltop[1] + 10) if ltop else (1010, 400)
        return toward(t, 92.0, 93.6, tgt, HOVER(93.6)) + (16,)
    if t < 123.0:
        return HOVER(t) + (14,)
    if t < 125.0:
        return toward(t, 123.0, 125.0, HOVER(123.0), ABOVE(125.0)) + (16,)
    if t < 136.0:
        return ABOVE(t) + (14,)
    if t < 137.6:
        return toward(t, 136.0, 137.6, ABOVE(136.0), HOVER(137.6)) + (16,)
    if t < 151.8:
        return HOVER(t) + (14,)
    u = t - 151.8
    return 640 + 260 * math.sin(u * 1.3), 300 + 50 * math.sin(u * 2.6), 18


def ball_pos(t):
    return BALL0, GY - 25, 0.0


def toy_pos(t, lolly_chest, lulu_back):
    """(x, y, wet, fluffy) de Mr. Hop."""
    base = (ICEX, GY - 28)
    if t < 137.0 or not lolly_chest:
        return base + (134.0 < t, 0.0)
    if t < 137.6:
        g = ease((t - 137.0) / 0.6)
        return lerp(base[0], lolly_chest[0], g), lerp(base[1], lolly_chest[1], g), True, 0.0
    if t < 142.8:
        return lolly_chest + (True, 0.0)
    if t < 143.6:
        x, y = arc_pos(t, 142.8, 143.6, lolly_chest, lulu_back, 80)
        return x, y, True, 0.0
    if t < 148.4:
        return lulu_back + (t < 146.0, 0.0)
    if t < 149.0:
        x, y = arc_pos(t, 148.4, 149.0, lulu_back, lolly_chest, 80)
        return x, y, False, 1.0
    return lolly_chest + (False, clamp01(1 - (t - 149.0) / 2.5))


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    sun(d, t)
    for bx, y, kk, sp in [(300, 150, 0.8, 12), (700, 95, 0.7, 9), (950, 210, 0.55, 14)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk, lerpc((225, 230, 242), (250, 252, 255), clear(t)))
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    tops = {}
    sparkles(d, t, clear(t))

    nx, ngy, nmood, nlean, nrun, nbur = nuno_state(t)
    lx, lgy, lmood, llift, lwalk = lulu_state(t)
    ls = lolly_state(t)

    bx, byy, brot = ball_pos(t)
    ball(d, bx, byy, brot)

    # Mr. Hop dans la glace
    lulu_back = (lx - 4, lgy - 80 - max(0.0, llift) - 44)
    lchest = None
    if ls:
        # position de la poitrine de Lolly (calculée comme dans llama())
        lchest = (ls["x"], GY - 70 - ls["lift"] - 14)
    tx, ty, twet, tfl = toy_pos(t, lchest, lulu_back)
    on_lulu = 143.6 <= t < 148.4
    held = t >= 137.6 and not on_lulu
    if not (held or on_lulu or 137.0 <= t < 137.6 or 142.8 <= t < 143.6 or 148.4 <= t < 149.0):
        toy(d, tx, ty, t, twet)
    ice_layer(img, t)
    d = ImageDraw.Draw(img)
    ice_shine(d, t)

    lulu_sitting = 97.8 <= t < 104.2
    if not lulu_sitting:
        tops["lulu"] = lamb(d, lx, lgy - max(0.0, llift), t, lmood, talking("lulu", t), False, 0.0, lwalk, 0.0)
    if ls:
        ltop, lmouth, _ = llama(d, ls["x"], GY - ls["lift"], t, ls["mood"], talking("lolly", t), ls["walk"])
        tops["lolly"] = ltop
    if lulu_sitting:
        tops["lulu"] = lamb(d, lx, lgy, t, lmood, talking("lulu", t), False, 0.0, 0.0, 0.0)
        ice_layer(img, t, front=True)
        d = ImageDraw.Draw(img)
    if on_lulu:
        toy(d, tx, ty, t, twet)
        ell(d, lx - 4, lgy - 80 - max(0.0, llift) - 22, 30, 12, LW)   # bien blotti dans la laine
        circ(d, lx - 22, lgy - 80 - max(0.0, llift) - 26, 12, LW)
        circ(d, lx + 14, lgy - 80 - max(0.0, llift) - 26, 12, LW)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if nbur:
        pile_front(d)
    nhx, nhy = nx + nlean, ngy - 158
    if t < 20.2:                                             # la clochette gelée
        g = 1 - ease((t - 18.6) / 1.6)
        if g > 0:
            circ(d, nhx, ngy - 90, 14 * g + 1, (190, 230, 255))
            circ(d, nhx - 4, ngy - 94, 4 * g, (255, 255, 255))
            d.polygon([(P(nhx - 4), P(ngy - 78)), (P(nhx + 4), P(ngy - 78)), (P(nhx), P(ngy - 78 + 14 * g))],
                      fill=(190, 230, 255))
    if 70.0 <= t < 94.0:                                     # petit chapeau de neige sur la tête de Nuno
        ell(d, nhx, nhy - 40, 26, 12, SNOW)
        circ(d, nhx - 6, nhy - 50, 12, (255, 255, 255))
    if held or 137.0 <= t < 137.6 or 142.8 <= t < 143.6 or 148.4 <= t < 149.0:
        toy(d, tx, ty, t, twet, tfl)

    fp = flutter_state(t, tops.get("lolly"))
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])

    # ---------------- effets
    snowfall(d, t, 1 - ease((t - 121.0) / 6.0))
    it = ice_top(t)
    ice_c = (ICEX, GY + 5 - ice_h(t) * 0.5)
    lm = (LULUX + 50 + 14, GY - 104)                         # bouche de Lulu (petit souffle sur la clochette)
    puffs(d, lm, (540 - 6, GY - 90), t, 17.8, 20.0, 5, 11)
    if fp:
        puffs(d, (fp[0] - 6, fp[1] - 12), (ICEX + 40, it + 14), t, 75.6, 80.0, 4, 5)
        puffs(d, (fp[0], fp[1] - 10), (ICEX, it + 6), t, 127.6, 134.0, 4, 6)
    puffs(d, (lx + 50 + 14, GY - 104), (ICEX - 20, ice_c[1]), t, 127.6, 134.0, 5, 12)
    if ls:
        puffs(d, (lmouth[0] - 12, lmouth[1]), (ICEX + 30, ice_c[1]), t, 127.6, 134.0, 5, 12)
    puffs(d, (nx - 14, GY - 134), (ICEX + 50, ice_c[1] - 10), t, 127.6, 134.0, 5, 12)
    if 80.2 < t < 81.6:                                      # une seule goutte fond !
        g = (t - 80.2) / 1.4
        circ(d, ICEX + 44, it + 10 + 60 * g * g, 5, (110, 190, 255))
    if 80.2 < t < 81.4:
        splash_stars(d, ICEX + 44, it + 10, (t - 80.2) / 1.2, 6, 14)
    drips(d, t, max(ease((t - 99.0) / 0.5) * (1 - ease((t - 104.0) / 0.5)),
                    ease((t - 128.0) / 0.5) * (1 - ease((t - 134.0) / 0.4))))
    if 56.0 < t < 60.6:                                      # petits « poc » à chaque saut
        g = ((t - 56.0) % 0.8) / 0.8
        if g < 0.4:
            splash_stars(d, ICEX, it - 4, g / 0.4, 6, 30, (200, 235, 255))
    if 61.4 < t < 63.0:                                      # neige qui gicle pendant la glissade
        for i in range(5):
            u = ((t - 61.4) * 3 + i / 5) % 1
            circ(d, nx + 50 + 60 * u, GY - 10 - 40 * math.sin(math.pi * u), 7 * (1 - u) + 2, (255, 255, 255))
    if 63.2 < t < 64.4:
        snow_puff(d, PILEX, GY - 40, (t - 63.2) / 1.2, 12, 50)
    if 20.2 < t < 21.2:
        splash_stars(d, 540, GY - 90, (t - 20.2) / 1.0, 6, 24)
    if 113.6 < t < 115.0:
        splash_stars(d, tops["nuno"][0], tops["nuno"][1] - 20, (t - 113.6) / 1.4, 8, 40)
    if 104.6 < t < 106.0:
        splash_stars(d, ICEX, it - 10, (t - 104.6) / 1.4, 6, 30)
    if 134.0 < t < 135.6:
        splash_stars(d, ICEX, GY - 40, (t - 134.0) / 1.6, 10, 50)
    if 138.4 < t < 140.2 and "lolly" in tops:
        hearts(d, tops["lolly"][0], tops["lolly"][1], (t - 138.4) / 1.8)
    if 144.0 < t < 145.8:
        hearts(d, tops["lulu"][0], tops["lulu"][1], (t - 144.0) / 1.8)
    if 150.2 < t < 152.0 and "lolly" in tops:
        hearts(d, tops["lolly"][0], tops["lolly"][1], (t - 150.2) / 1.8)
    confetti(d, t, ease((t - 151.8) / 1.5))

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "lolly", "flutter"):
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

