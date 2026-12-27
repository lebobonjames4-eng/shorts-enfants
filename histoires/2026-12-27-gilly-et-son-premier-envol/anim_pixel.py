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


# ---------------------------------------------------------------- monde : le vieux mur de pierres, un après-midi d'hiver venteux
WALLX0, WALLX1, WALLTOP = 40, 250, GY - 92     # le vieux mur de pierres (Nuno monte dessus)
PILEX = 520                                    # le gros tas de neige (Nuno y atterrit)
BUSHX = 1170                                   # le buisson enneigé (Gilly glisse dedans)
LULUX = 300
BALL0 = 410                                    # le ballon de Lulu, posé devant elle
SNOW, SNOWD, SNOWS = (245, 248, 255), (215, 225, 245), (190, 205, 235)
CAP, CAPD = (90, 170, 100), (60, 130, 75)       # le bonnet d'aviatrice vert de Gilly
GOLD = (255, 170, 60)
NOTEC = [(255, 110, 150), (90, 170, 255), (255, 200, 50), (130, 210, 110), (190, 120, 235)]


def sunset(t):
    return ease((t - 118.0) / 26.0)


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
    g = sunset(t)
    top = lerpc((110, 170, 240), (120, 95, 175), g)
    bot = lerpc((210, 232, 255), (255, 175, 140), g)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


def sun(d, t):
    g = ease((t - 118.0) / 32.0)
    cx, cy = lerp(1110, 1040, g), lerp(115, 500, g)
    col = lerpc((255, 215, 70), (255, 150, 80), g)
    for k in range(10):
        a = k * 2 * math.pi / 10 + t * 0.4
        d.line([P(cx + 62 * math.cos(a)), P(cy + 62 * math.sin(a)),
                P(cx + 84 * math.cos(a)), P(cy + 84 * math.sin(a))], fill=lerpc((255, 205, 60), (255, 130, 70), g),
               width=P(8))
    circ(d, cx, cy, 52, col)
    circ(d, cx, cy, 45, lerpc((255, 228, 100), (255, 175, 100), g))
    for sx in (-1, 1):
        if g > 0.6:                                         # le soleil s'endort
            d.arc([P(cx + sx * 15 - 6), P(cy - 10), P(cx + sx * 15 + 6), P(cy - 2)], 0, 180, fill=(90, 60, 40),
                  width=P(4))
        else:
            circ(d, cx + sx * 15, cy - 7, 5, (90, 60, 40))
    d.arc([P(cx - 16), P(cy - 2), P(cx + 16), P(cy + 20)], 20, 160, fill=(90, 60, 40), width=P(4))
    circ(d, cx - 27, cy + 9, 7, (255, 170, 120))
    circ(d, cx + 27, cy + 9, 7, (255, 170, 120))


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
    for x, hh in [(880, 70), (940, 84), (1000, 66), (600, 60)]:
        pine(d, x, 604, hh)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOW)
    for i in range(4):
        d.rectangle([0, P(620 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOW, SNOWD, (i + 1) / 7))
    rng = random.Random(27)
    for _ in range(40):                                      # touffes d'herbe qui sortent de la neige
        x, y = rng.uniform(0, 1280), rng.uniform(612, 716)
        d.line([P(x), P(y), P(x - 3), P(y - 9)], fill=(110, 160, 110), width=P(3))
        d.line([P(x + 4), P(y), P(x + 6), P(y - 8)], fill=(110, 160, 110), width=P(3))
    # le vieux mur de pierres (neige sur le dessus)
    d.rectangle([P(WALLX0), P(WALLTOP), P(WALLX1), P(GY + 6)], fill=(120, 115, 140))
    rng = random.Random(5)
    for row in range(4):
        y0 = WALLTOP + 6 + row * 24
        x = WALLX0 + (0 if row % 2 else -20)
        while x < WALLX1:
            w = rng.uniform(40, 58)
            x0, x1 = max(WALLX0 + 3, x + 3), min(WALLX1 - 3, x + w - 3)
            if x1 > x0 + 6:
                d.rounded_rectangle([P(x0), P(y0), P(x1), P(y0 + 20)], radius=P(6),
                                    fill=rng.choice([(160, 155, 180), (150, 145, 172), (172, 168, 190)]))
            x += w
    d.rounded_rectangle([P(WALLX0 - 8), P(WALLTOP - 16), P(WALLX1 + 8), P(WALLTOP + 8)], radius=P(12), fill=SNOW)
    for dx in (30, 90, 160):
        ell(d, WALLX0 + dx, WALLTOP + 8, 14, 7, SNOW)
    # le gros tas de neige (arrière)
    ell(d, PILEX, GY - 18, 92, 62, SNOWD)
    ell(d, PILEX - 6, GY - 22, 86, 56, SNOW)
    # le buisson enneigé (arrière)
    for dx, dy, r in [(-60, -40, 50), (0, -70, 62), (60, -40, 50)]:
        circ(d, BUSHX + dx, GY + dy, r, (60, 120, 85))
    for dx, dy, r in [(-60, -76, 26), (0, -116, 32), (60, -76, 26)]:
        ell(d, BUSHX + dx, GY + dy, r * 1.3, r * 0.7, SNOW)
    for dx, dy in [(-70, -40), (-20, -60), (40, -30), (75, -50), (10, -20)]:
        circ(d, BUSHX + dx, GY + dy, 6, (220, 50, 60))
    return img


def pile_front(d):
    """L'avant du tas de neige, dessiné par-dessus Nuno quand il est dedans."""
    ell(d, PILEX, GY + 2, 98, 46, SNOWD)
    ell(d, PILEX - 4, GY - 2, 92, 42, SNOW)
    ell(d, PILEX - 30, GY - 16, 30, 12, (255, 255, 255))


def bush_front(d):
    for dx, dy, r in [(-80, -20, 40), (-20, -14, 44), (40, -20, 40)]:
        circ(d, BUSHX + dx, GY + dy, r, (70, 135, 95))
    for dx, dy in [(-90, -30), (-30, -36), (30, -24)]:
        circ(d, BUSHX + dx, GY + dy, 6, (220, 50, 60))
    for dx, dy, r in [(-80, -54, 20), (-20, -54, 24), (40, -54, 20)]:
        ell(d, BUSHX + dx, GY + dy, r * 1.3, r * 0.55, SNOW)


def wind(d, t, a):
    """Traits de vent et petits flocons qui filent vers la droite."""
    for i in range(10):
        r = random.Random(40 + i)
        sp = r.uniform(380, 560)
        x = (r.uniform(0, 1500) + t * sp) % 1600 - 160
        y = r.uniform(160, 560) + 12 * math.sin(t * 2 + i)
        if r.random() < a:
            ln = r.uniform(70, 130)
            col = (255, 255, 255)
            d.line([P(x - ln), P(y), P(x), P(y)], fill=col, width=P(4))
            d.arc([P(x - 14), P(y - 22), P(x + 14), P(y)], 270, 90, fill=col, width=P(4))
    for i in range(30):
        r = random.Random(900 + i)
        x = (r.uniform(0, 1400) + t * r.uniform(120, 220)) % 1360 - 40
        y = (r.uniform(0, 620) + t * r.uniform(15, 30) + 20 * math.sin(t * 2 + i)) % 640
        circ(d, x, y, r.uniform(3, 5), (255, 255, 255))


def sparkles(d, t):
    for i in range(14):
        r = random.Random(300 + i)
        x, y = r.uniform(20, 1260), r.uniform(614, 712)
        tw = math.sin(t * 3 + i * 2.1)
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


# ---------------------------------------------------------------- l'invitée : Gilly la petite oie
GO, GOD, GWG = (255, 255, 255), (220, 222, 232), (200, 205, 220)
BEAK = (255, 150, 40)


def goose(d, x, gy, t, mood="smile", talk=0.0, dirn=-1, wings=0.0, flap=0.0, lift=0.0, walk=0.0,
          k=1.0, slide=0.0):
    """Gilly la petite oie (presque de face), bec vers dirn (-1 gauche, 1 droite), bonnet d'aviatrice vert.
    wings : 0 ailes repliées, 1 grandes ailes ouvertes ; flap : angle de battement. Renvoie le haut de la tête."""
    by = gy - (48 + lift) * k + 14 * slide * k
    Q = lambda v: v * k
    if lift < 12 and slide < 0.5:                             # pattes et pieds orange
        for sx in (-1, 1):
            ph = max(0.0, math.sin(walk * 13 + sx)) * 8 if walk else 0
            d.line([P(x + sx * Q(16)), P(by + Q(30)), P(x + sx * Q(16)), P(gy - Q(6) - ph)], fill=BEAK,
                   width=max(1, P(Q(6))))
            d.polygon([(P(x + sx * Q(16) - Q(14)), P(gy - ph)), (P(x + sx * Q(16) + Q(14)), P(gy - ph)),
                       (P(x + sx * Q(16)), P(gy - Q(12) - ph))], fill=BEAK)
    # ailes
    for sx in (-1, 1):
        if wings > 0.05:
            a = math.radians(20 + 40 * flap) * wings
            L = Q(30 + 50 * wings)
            rx, ry = x + sx * Q(32), by - Q(8)
            tx, ty = rx + sx * L * math.cos(a), ry - L * math.sin(a)
            d.polygon([(P(rx), P(ry - Q(18))), (P(tx), P(ty)), (P(tx - sx * Q(12)), P(ty + Q(16))),
                       (P(rx), P(ry + Q(22)))], fill=GWG)
            for j in range(3):
                u = 0.45 + j * 0.25
                circ(d, lerp(rx, tx, u) - sx * Q(4), lerp(ry + Q(14), ty + Q(10), u), Q(9 - j * 2), GOD)
        else:
            ell(d, x + sx * Q(36), by - Q(2), Q(16), Q(28), GWG)
            ell(d, x + sx * Q(35), by - Q(4), Q(12), Q(22), GOD)
    ell(d, x, by, Q(45), Q(41), (175, 180, 200))
    ell(d, x, by - Q(1), Q(42), Q(38), GO)
    ell(d, x, by + Q(14), Q(30), Q(18), (240, 242, 248))
    ell(d, x - dirn * Q(34), by - Q(18), Q(14), Q(10), GO)                # petite queue
    # cou et tête
    hx = x + dirn * Q(10) + dirn * Q(30) * slide
    hy = by - Q(80) + Q(30) * slide
    d.line([P(x), P(by - Q(20)), P(hx), P(hy + Q(14))], fill=(175, 180, 200), width=max(1, P(Q(30))))
    d.line([P(x), P(by - Q(20)), P(hx), P(hy + Q(14))], fill=GO, width=max(1, P(Q(25))))
    circ(d, hx, hy, Q(31), (175, 180, 200))
    circ(d, hx, hy - Q(1), Q(29), GO)
    # bec
    d.polygon([(P(hx + dirn * Q(14)), P(hy + Q(1))), (P(hx + dirn * Q(44)), P(hy + Q(8))),
               (P(hx + dirn * Q(14)), P(hy + Q(16)))], fill=BEAK)
    d.line([P(hx + dirn * Q(16)), P(hy + Q(9)), P(hx + dirn * Q(40)), P(hy + Q(9))], fill=(210, 110, 30),
           width=max(1, P(Q(2))))
    if talk > 0.05:
        d.polygon([(P(hx + dirn * Q(16)), P(hy + Q(9))), (P(hx + dirn * Q(38)), P(hy + Q(9) + Q(8) * talk)),
                   (P(hx + dirn * Q(16)), P(hy + Q(10) + Q(8) * talk))], fill=(170, 60, 60))
    if k > 0.8:
        eyes(d, hx - dirn * Q(3), hy + Q(1), Q(12), Q(6.5), mood, t, 0.7)
        if mood == "sad":
            d.arc([P(hx - dirn * Q(10) - Q(6)), P(hy + Q(14)), P(hx - dirn * Q(10) + Q(6)), P(hy + Q(22))],
                  200, 340, fill=INK, width=P(3))
        circ(d, hx - dirn * Q(20), hy + Q(13), Q(6), (255, 165, 185))
    else:
        circ(d, hx - dirn * Q(2), hy - Q(4), max(1.5, Q(4)), INK)
    # bonnet d'aviatrice vert, avec ses rabats et un petit bouton jaune
    d.pieslice([P(hx - Q(31)), P(hy - Q(40)), P(hx + Q(31)), P(hy + Q(6))], 180, 360, fill=CAP)
    d.rectangle([P(hx - Q(31)), P(hy - Q(20)), P(hx + Q(31)), P(hy - Q(15))], fill=CAPD)
    for sx in (-1, 1):
        d.rounded_rectangle([P(hx + sx * Q(30) - Q(7)), P(hy - Q(20)), P(hx + sx * Q(30) + Q(7)), P(hy + Q(10))],
                            radius=P(Q(6)), fill=CAP)
    circ(d, hx, hy - Q(39), Q(6), (255, 210, 60))
    return hx, hy - Q(44)


def flygoose(d, x, y, t, k=1.0, ph=0.0):
    """Une oie de la famille, de profil, qui vole vers la droite."""
    f = math.sin(t * 7 + ph)
    for s, dy in ((-1, 0),):
        pass
    d.polygon([(P(x - 6 * k), P(y - 4 * k)), (P(x + 10 * k), P(y - 4 * k)), (P(x - 2 * k), P(y - (4 + 26 * f) * k))],
              fill=GWG)
    ell(d, x, y, 24 * k, 11 * k, GO)
    ell(d, x - 22 * k, y - 3 * k, 8 * k, 5 * k, GO)
    d.line([P(x + 16 * k), P(y - 2 * k), P(x + 34 * k), P(y - 10 * k)], fill=GO, width=max(1, P(8 * k)))
    circ(d, x + 36 * k, y - 11 * k, 8 * k, GO)
    d.polygon([(P(x + 42 * k), P(y - 14 * k)), (P(x + 54 * k), P(y - 10 * k)), (P(x + 42 * k), P(y - 7 * k))],
              fill=BEAK)
    circ(d, x + 38 * k, y - 13 * k, max(1, 2 * k), INK)
    d.polygon([(P(x - 8 * k), P(y + 2 * k)), (P(x + 12 * k), P(y + 2 * k)), (P(x + 2 * k), P(y + (2 + 16 * f) * k))],
              fill=GOD)


def family_x(t):
    return (-150 + 140 * (t - 138.6)) % 1700 - 200


V_OFF = [(0, 0), (-62, -28), (-62, 28), (-124, -56), (-124, 56)]


def family(d, t):
    if t < 138.6:
        return
    xl, yl = family_x(t), 150 + 8 * math.sin(t * 1.5)
    for i, (dx, dy) in enumerate(V_OFF):
        flygoose(d, xl + dx, yl + dy, t, 1.15 if i == 0 else 0.95, i * 0.9)
    if t < 149.0 or True:
        pass


def tail_pos(t):
    """La place de Gilly au bout du V (centre du corps)."""
    xl, yl = family_x(t), 150 + 8 * math.sin(t * 1.5)
    return xl - 186, yl + 84


# ---------------------------------------------------------------- états des personnages
def nuno_state(t):
    """x, gy, mood, lean, run, buried"""
    x, gy, mood, lean, run, bur = 680, GY, "happy", 0.0, 0.0, False
    if t < 10.4:
        gy = GY - hop(t, 0.9, 0.6, 30)
        if 4.6 < t < 9.4:
            mood = "smile"
        elif t > 9.4:
            mood = "oops"
    elif t < 16.6:
        x, run = seg(t, 10.4, 16.6, 680, 1010), t
    elif t < 20.0:
        x = 1010
        if 17.6 < t < 18.4:
            lean = -10 * ease((t - 17.6) / 0.8)
        elif 18.0 <= t < 18.6:
            lean = -10 + 14 * ease((t - 18.0) / 0.3)
    elif t < 22.6:
        x, run = seg(t, 20.0, 22.6, 1010, 680), t
    elif t < 54.0:
        if 43.4 < t < 47.6:
            mood = "smile"
        elif 48.0 <= t < 52.6:
            mood = "sad"
    elif t < 55.6:
        x, run = seg(t, 54.0, 55.6, 680, 330), t
    elif t < 56.4:
        x, gy = arc_pos(t, 55.6, 56.4, (330, GY), (150, WALLTOP), 70)
    elif t < 62.2:
        x, gy = 150, WALLTOP
        if t > 60.8:
            lean = 6 * math.sin(t * 20)
    elif t < 63.4:
        x, gy = arc_pos(t, 62.2, 63.4, (150, WALLTOP), (PILEX, GY + 30), 200)
        lean, mood = 10 * math.sin(t * 30), "happy"
    elif t < 66.4:
        x, gy, bur, mood = PILEX, GY + 30, True, ("oops" if t < 64.8 else "smile")
    elif t < 67.0:
        x, gy = arc_pos(t, 66.4, 67.0, (PILEX, GY + 30), (PILEX + 40, GY), 70)
    elif t < 70.0:
        x = PILEX + 40
    elif t < 72.0:
        x, run = seg(t, 70.0, 72.0, PILEX + 40, 650), t
    elif t < 121.6:
        x = 650
        if 85.0 < t < 88.0 or 105.0 < t < 108.0:
            mood = "oops"
        elif 109.4 < t < 112.0:
            mood = "sad"
    elif t < 124.4:
        x, run = seg(t, 121.6, 124.4, 650, 960), t
    elif t < 125.4:
        x = 960
    elif t < 129.0:
        gx = gilly_run_x(t)
        x, run = max(840, gx - 110), (t if gx - 110 > 840 else 0.0)
    else:
        x = 840
        if t > 151.6:
            gy = GY - dance(t, 0.0, 20)
    return x, gy, mood, lean, run, bur


def lulu_state(t):
    """x, mood, lift, walk"""
    x, mood, lift, walk = LULUX, "happy", 0.0, 0.0
    if t < 9.4:
        lift = 4 * abs(math.sin(t * 4.2 + 1.5))
    elif t < 20.0:
        mood = "oops" if t < 12.0 else "smile"
    elif 48.0 <= t < 52.6:
        mood = "sad"
    elif 63.4 < t < 66.0 or 103.6 < t < 109.0:
        mood = "oops"
    elif 109.4 < t < 112.0:
        mood = "sad"
    elif 128.8 < t < 140.0:
        lift = abs(math.sin(t * 7)) * 18
    elif 146.0 < t < 149.0:
        x, walk = seg(t, 146.0, 149.0, LULUX, 440), t
    elif t >= 149.0:
        x = 440
        if t > 151.6:
            lift = dance(t, 0.4, 16)
    return x, mood, lift, walk


def gilly_run_x(t):
    return lin(t, 125.4, 131.4, 1080, 520)


FLY_KEYS = [(131.4, (520, 470)), (133.4, (300, 380)), (135.6, (640, 300)), (137.6, (980, 340)),
            (139.6, (760, 290))]


def gilly_state(t):
    """dict : x, gy, mood, dirn, wings, flap, lift, walk, k, slide, inbush ; ou None"""
    if t < 29.8:
        return None
    s = dict(x=920, gy=GY, mood="happy", dirn=-1, wings=0.0, flap=0.0, lift=0.0, walk=0.0, k=1.0, slide=0.0,
             inbush=False)
    if t < 32.0:
        s["x"], s["walk"] = seg(t, 29.8, 32.0, 1360, 920), t
    elif t < 54.0:
        if 43.4 < t < 47.6:                                   # elle bat des ailes, petits sauts
            s["wings"], s["flap"] = 0.8, math.sin(t * 16)
            s["lift"] = abs(math.sin(t * 5)) * 14
            s["mood"] = "strain"
        elif 47.6 <= t < 53.0:
            s["mood"] = "sad"
    elif t < 56.0:
        s["x"], s["walk"] = seg(t, 54.0, 56.0, 920, 860), t
    elif t < 96.0:
        s["x"] = 860
        if 62.2 < t < 69.0:
            s["mood"] = "happy"
        if 76.2 < t < 80.6:
            s["mood"] = "smile"
        elif 80.6 <= t < 85.0:                                # elle tourne, tourne...
            s["wings"], s["flap"] = 0.6, math.sin(t * 40)
            s["dirn"] = -1 if int(t * 7) % 2 else 1
            s["lift"] = 10 + 8 * math.sin(t * 9)
            s["x"] = 860 + 10 * math.sin(t * 14)
            s["mood"] = "strain"
        elif 85.0 <= t < 91.0:
            s["mood"] = "dizzy"
            s["x"] = 860 + 6 * math.sin(t * 5)
    elif t < 98.6:
        s["x"], s["walk"] = seg(t, 96.0, 98.6, 860, 440), t
    elif t < 99.0:
        s["x"], s["dirn"] = 440, 1
    elif t < 103.4:
        s["x"], s["walk"], s["dirn"] = lin(t, 99.0, 103.4, 440, 860), t * 1.6, 1
        s["mood"] = "strain"
    elif t < 105.0:
        g = (t - 103.4) / 1.6
        s["x"], s["dirn"], s["slide"] = lerp(860, 1110, 1 - (1 - g) ** 2), 1, 1.0
        s["mood"] = "oops"
    elif t < 111.4:
        s["x"], s["gy"], s["dirn"], s["inbush"] = 1110, GY + 10, 1, True
        s["mood"] = "oops" if t < 108.0 else ("sad" if t > 109.4 else "smile")
    elif t < 112.2:
        s["x"], s["gy"] = arc_pos(t, 111.4, 112.2, (1110, GY), (1080, GY), 60)
    elif t < 125.4:
        s["x"] = 1080
        s["mood"] = "smile" if t < 120.4 else "happy"
        if t > 124.4:
            s["wings"] = ease((t - 124.4) / 1.0)
    elif t < 131.4:
        s["x"], s["walk"] = gilly_run_x(t), t * 1.5
        s["wings"], s["flap"] = 1.0, math.sin(t * 6)
        s["lift"] = 150 * ease((t - 128.6) / 2.8) if t > 128.6 else 0.0
        s["mood"] = "strain" if t < 129.2 else "happy"
        if s["lift"] > 12:
            s["walk"] = 0.0
    elif t < 146.0:
        s["wings"], s["flap"] = 1.0, math.sin(t * 6)
        s["mood"] = "happy"
        if t < 139.6:
            for (t0, a), (t1, b) in zip(FLY_KEYS, FLY_KEYS[1:]):
                if t0 <= t < t1:
                    bx, byy = toward(t, t0, t1, a, b)
            s["x"], cy = bx, byy
            s["dirn"] = 1 if (t >= 133.4 and t < 137.6) else -1
        else:
            g = ease((t - 139.6) / 1.6)
            tx, ty = tail_pos(t)
            s["x"], cy = lerp(760, tx, g), lerp(290, ty, g)
            s["k"] = lerp(1.0, 0.55, g)
            s["dirn"] = 1
        s["gy"], s["lift"] = cy + 48 * s["k"], 0.0
        s["lift_fly"] = True
    elif t < 149.0:
        g = ease((t - 146.0) / 3.0)
        tx, ty = tail_pos(146.0)
        cx, cy = lerp(tx, 620, g), lerp(ty, GY - 48, g) - 60 * math.sin(math.pi * g)
        s["k"] = lerp(0.55, 1.0, g)
        s["x"], s["gy"] = cx, cy + 48 * s["k"]
        s["wings"], s["flap"] = 1.0 - 0.8 * ease((t - 148.2) / 0.8), math.sin(t * 6)
        s["dirn"] = -1
        s["lift_fly"] = g < 0.95
    else:
        s["x"] = 620
        if t > 151.6:
            s["lift"] = dance(t, 0.8, 18)
            s["wings"], s["flap"] = 0.7, math.sin(t * 8)
    return s


def HOVER(t):
    return 640 + 40 * math.sin(t * 1.2), 285 + 12 * math.sin(t * 2.6)


def flutter_state(t, gs):
    """(x, y, wing_speed)"""
    if t < 23.4:
        return None
    if t < 26.4:                                              # elle arrive en culbutant dans le vent
        g = (t - 23.4) / 3.0
        a, b = (-60, 170), HOVER(26.4)
        return lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g)) + 50 * math.sin(g * 12) * (1 - g), 20
    near = lambda tt: (980 + 14 * math.sin(tt * 1.6), 420 + 10 * math.sin(tt * 2.6))
    if t < 73.6:
        return HOVER(t) + (14,)
    if t < 75.0:
        return toward(t, 73.6, 75.0, HOVER(73.6), near(75.0)) + (16,)
    if t < 92.8:
        return near(t) + ((32,) if 76.2 < t < 85.0 else (14,))
    if t < 94.4:
        return toward(t, 92.8, 94.4, near(92.8), HOVER(94.4)) + (16,)
    high = lambda tt: (700 + 20 * math.sin(tt * 1.3), 200 + 10 * math.sin(tt * 2.4))
    if t < 112.0:
        return HOVER(t) + (14,)
    if t < 114.4:                                             # le vent la soulève
        g = (t - 112.0) / 2.4
        x, y = toward(t, 112.0, 114.4, HOVER(112.0), high(114.4))
        return x, y + 30 * math.sin(g * 9) * (1 - g), 20
    if t < 124.8:
        return high(t) + (14,)
    ahead = lambda tt: (gilly_run_x(tt) - 170, 360 + 12 * math.sin(tt * 3))
    if t < 125.8:
        return toward(t, 124.8, 125.8, high(124.8), ahead(125.8)) + (16,)
    if t < 131.4:
        return ahead(t) + (16,)
    if t < 146.0:
        if gs:
            gx, gy0 = gs["x"], gs["gy"] - 48 * gs["k"]
            tgt = (gx + 120 * gs["k"], gy0 - 70 * gs["k"])
            if t < 132.4:
                return toward(t, 131.4, 132.4, ahead(131.4), tgt) + (18,)
            return tgt[0], tgt[1] + 8 * math.sin(t * 3), 18
    if t < 151.6:
        tgt = (740 + 14 * math.sin(t * 1.6), 330 + 10 * math.sin(t * 2.6))
        return tgt + (14,)
    u = t - 151.6
    return 700 + 200 * math.sin(u * 1.3), 300 + 40 * math.sin(u * 2.6), 18


def ball_pos(t):
    """(x, y, rotation) du ballon de Lulu."""
    by = GY - 25
    if t < 9.0:
        return BALL0, by, 0.0
    if t < 15.6:
        x = seg(t, 9.0, 15.6, BALL0, 1080)
        return x, by, (x - BALL0) / 25
    if t < 18.0:
        return 1080, by, 0.3
    if t < 19.6:
        x, y = arc_pos(t, 18.0, 19.6, (1080, by), (BALL0, by), 240)
        return x, y, t * 8
    if t < 112.0:
        return BALL0, by, 0.0
    if t < 115.6:
        x = seg(t, 112.0, 115.6, BALL0, 1000)
        return x, by, (x - BALL0) / 25
    return 1000, by, 0.0


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    sun(d, t)
    for bx, y, kk, sp in [(420, 140, 0.7, 40), (820, 90, 0.6, 55), (1200, 210, 0.5, 35)]:
        cloud(d, (bx + t * sp) % 1600 - 160, y, kk, lerpc((250, 252, 255), (255, 205, 200), sunset(t)))
    family(d, t)
    land = make_land()
    img.paste(land, (0, 0), land)
    d = ImageDraw.Draw(img)
    tops = {}
    sparkles(d, t)

    nx, ngy, nmood, nlean, nrun, nbur = nuno_state(t)
    lx, lmood, llift, lwalk = lulu_state(t)
    gs = gilly_state(t)
    fp = flutter_state(t, gs)
    gust = 0.35 + 0.65 * max(ease((t - 9.0) / 0.5) * (1 - ease((t - 13.0) / 0.6)),
                             ease((t - 112.0) / 0.5) * (1 - ease((t - 115.6) / 0.6)),
                             ease((t - 125.0) / 0.5) * (1 - ease((t - 131.0) / 0.6)),
                             ease((t - 23.4) / 0.4) * (1 - ease((t - 26.0) / 0.5)))

    bx, byy, brot = ball_pos(t)
    if not 18.0 <= t < 19.6:
        ball(d, bx, byy, brot)

    tops["lulu"] = lamb(d, lx, GY - max(0.0, llift), t, lmood, talking("lulu", t), False, min(0.0, llift), lwalk, 0.0)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    if nbur:
        pile_front(d)
    nhx, nhy = nx + nlean, ngy - 158
    if 66.4 <= t < 82.0:                                     # un petit chapeau de neige sur la tête de Nuno
        ell(d, nhx, nhy - 40, 26, 12, SNOW)
        circ(d, nhx - 6, nhy - 50, 12, (255, 255, 255))
    if 18.0 <= t < 19.6:
        ball(d, bx, byy, brot)

    if gs:
        tops["gilly"] = goose(d, gs["x"], gs["gy"], t, gs["mood"], talking("gilly", t), gs["dirn"], gs["wings"],
                              gs["flap"], gs["lift"], gs["walk"] if not gs.get("lift_fly") else 0.0, gs["k"],
                              gs["slide"])
        if gs.get("lift_fly") and gs["k"] < 0.99:
            pass
        if gs["inbush"]:
            bush_front(d)

    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])

    # ---------------- effets
    wind(d, t, gust)
    if 63.4 < t < 64.6:
        snow_puff(d, PILEX, GY - 40, (t - 63.4) / 1.2, 12, 50)
    if 105.0 < t < 106.2:
        snow_puff(d, BUSHX - 40, GY - 60, (t - 105.0) / 1.2, 10, 50)
    if 103.4 < t < 105.0 and gs:                             # neige qui gicle pendant la glissade
        for i in range(5):
            u = ((t - 103.4) * 3 + i / 5) % 1
            circ(d, gs["x"] - 50 - 60 * u, GY - 10 - 40 * math.sin(math.pi * u), 7 * (1 - u) + 2, (255, 255, 255))
    if 85.0 < t < 91.0 and gs:                               # petites étoiles du tournis
        hx, hy = tops["gilly"]
        for i in range(3):
            a = t * 4 + i * 2.1
            star(d, hx + 34 * math.cos(a), hy - 4 + 10 * math.sin(a), 8, a, (255, 220, 60))
    if 18.0 < t < 18.8:
        splash_stars(d, 1060, GY - 60, (t - 18.0) / 0.8, 6, 30)
    if 122.4 < t < 123.8:
        splash_stars(d, 640, 380, (t - 122.4) / 1.4, 10, 80)
    if 130.8 < t < 132.2 and gs:
        splash_stars(d, gs["x"], gs["gy"] - 48, (t - 130.8) / 1.4, 10, 60)
    if 144.4 < t < 146.0 and gs:
        hearts(d, tops["gilly"][0], tops["gilly"][1] - 6, (t - 144.4) / 1.6)
    if 150.0 < t < 151.6 and gs:
        hearts(d, tops["gilly"][0], tops["gilly"][1] - 10, (t - 150.0) / 1.6)
    confetti(d, t, ease((t - 151.6) / 1.5))

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "gilly", "flutter"):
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

