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





# ---------------------------------------------------------------- monde : la clairière aux lanternes, un soir de Nouvel An
SNOW, SNOWD = (240, 245, 252), (222, 230, 246)
LULUX, NUNOX, MAPLEX = 300, 540, 1000
PILEX = 140                                    # le gros tas de neige (Nuno y atterrit)
LOG0, LOG1 = 690, 870                          # le tronc couché (le banc)
SB = [(712 + i * 36, GY - 58) for i in range(5)]   # les cinq boules de neige sur le tronc
POP_T = [112.6 + 0.6 * k for k in range(5)]
MOON = (1090, 118)
LIGHTC = [(255, 90, 90), (255, 200, 60), (90, 190, 255), (120, 220, 120), (230, 130, 230)]
NOTEC = [(255, 110, 150), (90, 170, 255), (255, 200, 50), (130, 210, 110), (190, 120, 235)]
STAR_A, STAR_B, STAR_C = (430, 130), (640, 92), (870, 135)
COUNT_T = story.COUNT_T
BURST_T = story.BURST_T


def night(t):
    return ease((t - 62.0) / 13.0)


def sky(d, t):
    nf = night(t)
    top = lerpc((120, 120, 205), (14, 20, 64), nf)
    bot = lerpc((250, 190, 205), (62, 62, 135), nf)
    h = int(600 * S)
    for y in range(h):
        v = int(y / h * 7) / 6
        d.line([(0, y), (int(W * S), y)], fill=lerpc(top, bot, v))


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
        peaks = [(150, 330), (500, 300), (820, 340), (1100, 300), (1300, 340)] if row == 0 else \
                [(330, 430), (660, 410), (960, 425), (1230, 410)]
        for px, py in peaks:
            wv = (base - py) * 1.25
            d.polygon([(P(px - wv), P(base)), (P(px + wv), P(base)), (P(px), P(py))], fill=col)
            kk = 0.4
            d.polygon([(P(px - wv * kk), P(py + (base - py) * kk)), (P(px + wv * kk), P(py + (base - py) * kk)),
                       (P(px), P(py))], fill=(250, 250, 255))
    for cx, cy, rx, ry, c in [(250, 606, 380, 46, (228, 234, 248)), (820, 600, 420, 52, (220, 228, 246)),
                              (1200, 606, 300, 44, (228, 234, 248))]:
        ell(d, cx, cy, rx, ry, c)
    # la grange rouge de Lulu, au loin
    gx, gy = 620, 590
    d.rectangle([P(gx - 34), P(gy - 40), P(gx + 34), P(gy)], fill=(200, 70, 70))
    d.polygon([(P(gx - 42), P(gy - 38)), (P(gx + 42), P(gy - 38)), (P(gx), P(gy - 70))], fill=(250, 252, 255))
    d.rectangle([P(gx - 10), P(gy - 24), P(gx + 10), P(gy)], fill=(250, 245, 240))
    for x, hh in [(300, 90), (370, 70), (800, 85), (860, 65), (960, 80)]:
        pine(d, x, 604, hh)
    d.rectangle([0, P(606), int(W * S), int(H * S)], fill=SNOW)
    for i in range(4):
        d.rectangle([0, P(618 + i * 24), int(W * S), int(H * S)], fill=lerpc(SNOW, SNOWD, (i + 1) / 5))
    rng = random.Random(31)
    for _ in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(616, 716)
        ell(d, x, y, rng.uniform(12, 26), 4, (205, 215, 238))
    for _ in range(40):
        x, y = rng.uniform(0, 1280), rng.uniform(612, 716)
        circ(d, x, y, 2.5, (255, 255, 255))
    # les deux grands sapins qui tiennent la guirlande de lanternes
    pine(d, 70, GY + 6, 430, (45, 115, 80))
    pine(d, 1210, GY + 6, 430, (45, 115, 80))
    return img


@lru_cache(None)
def land_pair():
    land = make_land()
    rgb = land.convert("RGB")
    nl = Image.blend(rgb, Image.new("RGB", rgb.size, (40, 50, 115)), 0.42)
    return rgb, nl, land.split()[3]


def moon(d, t):
    g = ease((t - 64.0) / 54.0)
    cx, cy = MOON[0], lerp(420, MOON[1], g)
    circ(d, cx, cy, 52, (250, 240, 190))
    circ(d, cx, cy, 46, (255, 248, 210))
    circ(d, cx + 20, cy - 20, 8, (240, 230, 185))
    circ(d, cx - 24, cy + 22, 5, (240, 230, 185))
    for sx in (-1, 1):
        circ(d, cx + sx * 15, cy - 8, 4.5, (120, 100, 80))
    d.arc([P(cx - 14), P(cy), P(cx + 14), P(cy + 18)], 20, 160, fill=(120, 100, 80), width=P(4))
    circ(d, cx - 26, cy + 8, 6, (255, 200, 180))
    circ(d, cx + 26, cy + 8, 6, (255, 200, 180))


def sky_stars(d, t):
    """Les trois premières étoiles (Flutter les compte), puis plein d'étoiles."""
    for (x, y), t0 in ((STAR_A, 75.4), (STAR_B, 77.8), (STAR_C, 79.2)):
        if t >= t0:
            g = back((t - t0) / 0.5)
            star(d, x, y, 14 * g * (0.85 + 0.15 * math.sin(t * 3 + x)), 0.2 * math.sin(t), (255, 235, 120))
    rng = random.Random(9)
    for i in range(46):
        x, y = rng.uniform(20, 1260), rng.uniform(20, 230)
        t0 = 80.0 + i * 0.05
        if t < t0:
            continue
        tw = 0.6 + 0.4 * math.sin(t * 3 + i)
        r = 2.5 * tw + 1 if i % 4 else 6 * tw + 2
        if i % 4:
            circ(d, x, y, r * min(1.0, (t - t0) / 0.3), (255, 250, 210))
        else:
            star(d, x, y, r * min(1.0, (t - t0) / 0.3), i, (255, 240, 170))


def burst(d, t, t0, x, y, col):
    """Étincelles du Nouvel An : un petit point monte, puis s'ouvre en étoiles (tout doux, sans bruit fort)."""
    if t0 - 0.6 < t < t0:
        g = (t - t0 + 0.6) / 0.6
        circ(d, x, lerp(y + 160, y, ease(g)), 5, (255, 250, 220))
    g = (t - t0) / 1.8
    if 0 <= g < 1:
        rad = 24 + 140 * ease(g)
        sz = 14 * (1 - g) + 3
        for i in range(16):
            a = i * math.pi / 8 + t0
            col2 = col if i % 2 else lerpc(col, (255, 255, 255), 0.5)
            px, py = x + rad * math.cos(a), y + rad * math.sin(a) + 30 * g * g
            if i % 2 == 0:
                star(d, px, py, sz + 3, g * 3 + i, col2)
            else:
                circ(d, px, py, sz * 0.6, col2)
        if g < 0.3:
            circ(d, x, y, 18 * (1 - g / 0.3), (255, 255, 230))


def bursts(d, t):
    for i, t0 in enumerate(BURST_T):
        x = 230 + (i * 397) % 830
        y = 90 + (i * 53) % 110
        burst(d, t, t0, x, y, LIGHTC[i % 5])


# ---------------------------------------------------------------- la guirlande de lanternes
LANT_N = 9


def string_y(x):
    u = (x - 80) / (1200 - 80)
    return 248 + 52 * math.sin(math.pi * clamp01(u))


def lit(t, i):
    return ease((t - 132.6 - i * 0.12) / 0.4)


def lanterns(d, t):
    pts = [(x, string_y(x)) for x in range(80, 1204, 16)]
    d.line([(P(x), P(y)) for x, y in pts], fill=(110, 80, 60), width=P(3))
    for i in range(LANT_N):
        x = 80 + (i + 1) * (1120 / (LANT_N + 1))
        y = string_y(x)
        sw = 4 * math.sin(t * 1.6 + i)
        col = LIGHTC[i % 5]
        g = lit(t, i)
        dull = lerpc(col, (150, 150, 175), 0.55)
        c = lerpc(dull, col, g)
        cx, cy = x + sw * 0.4, y + 24
        if g > 0:
            tw = 0.8 + 0.2 * math.sin(t * 4 + i * 1.3)
            circ(d, cx, cy, 26 * g * tw, lerpc(lerpc((40, 50, 110), col, 0.5), (255, 250, 220), 0.3))
        d.line([P(x), P(y), P(cx), P(cy - 16)], fill=(110, 80, 60), width=P(2))
        d.rounded_rectangle([P(cx - 13), P(cy - 16), P(cx + 13), P(cy + 16)], radius=P(9), fill=c)
        d.rectangle([P(cx - 8), P(cy - 19), P(cx + 8), P(cy - 14)], fill=(90, 70, 70))
        d.rectangle([P(cx - 8), P(cy + 14), P(cx + 8), P(cy + 19)], fill=(90, 70, 70))
        if g > 0:
            ell(d, cx, cy, 6, 9, lerpc(c, (255, 255, 230), 0.7 * g))
        d.line([P(cx), P(cy + 19), P(cx), P(cy + 27)], fill=(255, 210, 80), width=P(2))


# ---------------------------------------------------------------- le tas de neige, le tronc, les boules de neige
def pile_back(d):
    ell(d, PILEX, GY - 6, 118, 74, (205, 215, 238))
    ell(d, PILEX - 4, GY - 10, 112, 68, (250, 252, 255))
    circ(d, PILEX - 50, GY - 52, 6, (255, 255, 255))


def pile_front(d):
    ell(d, PILEX, GY + 28, 124, 50, (205, 215, 238))
    ell(d, PILEX - 2, GY + 24, 118, 46, (250, 252, 255))
    for dx in (-60, -10, 45):
        circ(d, PILEX + dx, GY - 14, 14, (250, 252, 255))


def log(d):
    d.rounded_rectangle([P(LOG0), P(GY - 44), P(LOG1), P(GY - 2)], radius=P(18), fill=(140, 95, 60))
    d.line([P(LOG0 + 26), P(GY - 30), P(LOG1 - 20), P(GY - 30)], fill=(115, 75, 45), width=P(3))
    d.line([P(LOG0 + 40), P(GY - 16), P(LOG1 - 30), P(GY - 16)], fill=(115, 75, 45), width=P(3))
    ell(d, LOG0 + 12, GY - 23, 14, 21, (225, 190, 140))
    ell(d, LOG0 + 12, GY - 23, 8, 13, (195, 150, 100))
    d.rounded_rectangle([P(LOG0 + 6), P(GY - 50), P(LOG1 - 4), P(GY - 38)], radius=P(6), fill=(250, 252, 255))


def snowball(d, x, y, r=16):
    if r < 3:
        return
    circ(d, x, y, r, (205, 215, 238))
    circ(d, x - 1, y - 1, r - 2, (252, 253, 255))
    circ(d, x - r * 0.35, y - r * 0.35, r * 0.25, (255, 255, 255))


def snowballs(d, t):
    for k, (x, y) in enumerate(SB):
        if t < POP_T[k]:
            continue
        tf = COUNT_T[4 - k] + 0.1
        if t < tf:
            sc = back((t - POP_T[k]) / 0.35)
            yy = y + 16 * (1 - sc)
            snowball(d, x, yy, 16 * sc)
        else:
            tx, ty = x + 20 + (k - 2) * 8, GY + 40
            if t < tf + 0.45:
                bx, by = arc_pos(t, tf, tf + 0.45, (x, y), (tx, ty), 50)
            else:
                bx, by = tx, ty - hop(t, tf + 0.6, 0.3, 10)
            snowball(d, bx, by, 16)


# ---------------------------------------------------------------- petits effets
def snowfall(d, t, a):
    if a <= 0:
        return
    for i in range(50):
        r = random.Random(500 + i)
        x = (r.uniform(0, 1280) + 20 * math.sin(t * 0.8 + i)) % 1280
        y = (r.uniform(0, 720) + t * r.uniform(30, 60)) % 740 - 10
        if r.random() < a:
            circ(d, x, y, r.uniform(2.5, 4.5), (255, 255, 255))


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


def music_note(d, x, y, col):
    circ(d, x, y, 8, col)
    d.line([P(x + 6), P(y), P(x + 6), P(y - 26)], fill=col, width=P(4))
    d.line([P(x + 6), P(y - 26), P(x + 16), P(y - 20)], fill=col, width=P(4))


def notes(d, x, y, t, t0, t1):
    for i in range(10):
        ts = t0 + i * 0.9
        if not (ts <= t < min(ts + 3.0, t1 + 1.5)):
            continue
        u = (t - ts) / 3.0
        music_note(d, x + 30 * math.sin(u * 6 + i) + 40 * u, y - 140 * u, NOTEC[i % 5])


def zzz(d, x, y, t, t0, t1):
    for i in range(8):
        ts = t0 + i * 0.8
        if not (ts <= t < min(ts + 2.4, t1)):
            continue
        u = (t - ts) / 2.4
        sz = 26 + 30 * u
        d.text((P(x + 30 + 50 * u + 10 * math.sin(u * 8)), P(y - 110 * u)), "z", font=font(sz),
               fill=(255, 255, 255), anchor="mm", stroke_width=P(4), stroke_fill=(90, 60, 140))


def bignum(d, t):
    """Les grands chiffres qui s'affichent quand on compte."""
    items = [(53.5 + k - 0.2, 53.5 + k + 0.75, str(k + 1), LIGHTC[k % 5]) for k in range(7)]
    items += [(46.4, 47.0, "5", LIGHTC[0]), (47.0, 47.6, "4", LIGHTC[1]), (47.7, 48.8, "7?", LIGHTC[2])]
    items += [(tc, tc + 1.4, str(5 - k), LIGHTC[k]) for k, tc in enumerate(COUNT_T)]
    for t0, t1, txt, col in items:
        if t0 <= t < t1:
            g = back((t - t0) / 0.3)
            sz = max(10, 150 * g)
            d.text((P(640), P(140 + 4 * math.sin(t * 5))), txt, font=font(sz), fill=col, anchor="mm",
                   stroke_width=P(8), stroke_fill=(255, 255, 255))


def beard(d, top, k=1.0):
    hx, hy = top[0], top[1] + 72
    for dx, dy, r in [(-14, 40, 14), (0, 48, 16), (14, 40, 14), (-4, 60, 11), (8, 58, 10)]:
        circ(d, hx + dx * k, hy + dy * k, r * k, (252, 253, 255))
    circ(d, hx - 2, hy + 14, 6 * k, (252, 253, 255))           # un peu de neige sur le nez


def snowcap(d, top):
    hx, hy = top
    ell(d, hx, hy + 36, 34, 12, (205, 215, 238))
    ell(d, hx, hy + 33, 31, 11, (252, 253, 255))
    circ(d, hx - 10, hy + 26, 11, (252, 253, 255))
    circ(d, hx + 10, hy + 24, 9, (252, 253, 255))


# ---------------------------------------------------------------- l'invitée : Maple la petite panda roux
def bez(p0, p1, p2, p3, s):
    u = 1 - s
    return (u ** 3 * p0[0] + 3 * u * u * s * p1[0] + 3 * u * s * s * p2[0] + s ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * s * p1[1] + 3 * u * s * s * p2[1] + s ** 3 * p3[1])


RP, RPD, RPK, CREAM = (210, 100, 50), (170, 72, 38), (75, 42, 36), (252, 240, 225)


def red_panda(d, x, gy, t, mood="smile", talk=0.0, walk=0.0, lift=0.0):
    """Maple, de face, grosse queue à anneaux à droite, chapeau de fête violet. Renvoie le haut de la tête."""
    by = gy - 52 - lift
    wag = 6 * math.sin(t * 2.4)
    p0, p1, p2, p3 = (x + 26, by + 12), (x + 92, by - 10), (x + 88 + wag, by - 100), (x + 52 + wag, by - 116)
    pts = [bez(p0, p1, p2, p3, i / 13) for i in range(14)]
    for i, (px, py) in enumerate(pts):
        circ(d, px, py, 24 - i * 0.5 + 2, RPD)
    for i, (px, py) in enumerate(pts):
        band = (i // 2) % 2
        circ(d, px, py, 24 - i * 0.5, (232, 190, 140) if band else RP)
    for i, lx in enumerate((-26, -10, 10, 26)):
        ph = max(0.0, math.sin(walk * 12 + i * 1.6)) * 7 if walk else 0
        d.rectangle([P(x + lx - 7), P(by + 10), P(x + lx + 7), P(gy - 2 - ph)], fill=RPK)
    ell(d, x, by, 42, 34, RPD)
    ell(d, x, by - 2, 40, 32, RP)
    ell(d, x, by + 8, 18, 18, (135, 62, 42))                   # ventre foncé
    hx, hy = x, by - 62
    for sx in (-1, 1):                                        # oreilles bordées de blanc
        circ(d, hx + sx * 27, hy - 26, 14, CREAM)
        circ(d, hx + sx * 27, hy - 25, 9, RPK)
    circ(d, hx, hy, 37, RPD)
    circ(d, hx, hy - 1, 35, RP)
    for sx in (-1, 1):
        ell(d, hx + sx * 15, hy - 20, 9, 6, CREAM)            # sourcils blancs
        ell(d, hx + sx * 24, hy + 10, 11, 13, CREAM)          # joues blanches
        d.line([P(hx + sx * 13), P(hy + 2), P(hx + sx * 17), P(hy + 20)], fill=RPD, width=P(5))
    ell(d, hx, hy + 14, 15, 12, CREAM)
    eyes(d, hx, hy - 4, 13, 8, mood, t, 0.5)
    circ(d, hx, hy + 8, 5, (50, 30, 35))
    mouth(d, hx, hy + 19, mood, talk, 7)
    circ(d, hx - 26, hy + 2, 4.5, (255, 160, 170))
    circ(d, hx + 26, hy + 2, 4.5, (255, 160, 170))
    # le petit chapeau de fête violet à pois jaunes, un peu penché
    cx, cy = hx + 6, hy - 30
    tip = (cx + 10, cy - 54)
    d.polygon([(P(cx - 18), P(cy)), (P(cx + 18), P(cy)), (P(tip[0]), P(tip[1]))], fill=(160, 100, 230))
    for u, dx in ((0.25, -4), (0.5, 6), (0.72, 2)):
        circ(d, lerp(cx + dx, tip[0], u), lerp(cy - 4, tip[1], u), 3.5, (255, 215, 60))
    d.rectangle([P(cx - 19), P(cy - 4), P(cx + 19), P(cy + 2)], fill=(255, 215, 60))
    circ(d, tip[0], tip[1], 7, (255, 215, 60))
    if mood == "sad":
        u = (t * 1.6) % 1
        circ(d, hx - 15, hy + 4 + 20 * u, 3.5, (110, 190, 255))
    return hx, tip[1] - 4


# ---------------------------------------------------------------- états des personnages
def nuno_state(t):
    """x, gy, mood, lean, run"""
    x, gy, mood, lean, run = NUNOX, GY, "happy", 0.0, 0.0
    if t < 8.8:
        gy = GY - hop(t, 0.9, 0.6, 30)
        if 4.6 < t < 8.6:
            mood = "smile"
    elif t < 10.6:
        mood = "happy"
    elif t < 12.4:
        mood, lean = "oops", 6 * math.sin(t * 30) * (1 - (t - 10.6) / 1.8)
    elif t < 20.0:
        mood = "happy" if t < 14.4 or t > 17.8 else "smile"
    elif t < 53.0:
        mood = "smile"
        if 27.0 < t < 30.4 or 46.2 < t < 48.6:
            mood = "sad"
        elif 34.8 <= t < 42.4 or 51.0 <= t:
            mood = "happy"
    elif t < 60.4:
        k = min(6, int(t - 53.0))
        gy = GY - hop(t, 53.5 + k, 0.8, 60)
    elif t < 61.8:
        x, gy = arc_pos(t, 60.4, 61.8, (NUNOX, GY), (PILEX, GY + 40), 240)
        mood, run = "oops", t
    elif t < 69.6:
        x, gy = PILEX, GY + 40
        mood = "dizzy" if t < 64.6 else ("oops" if t < 68.6 else "happy")
    elif t < 71.2:
        x, gy = arc_pos(t, 69.6, 71.2, (PILEX, GY + 40), (NUNOX, GY), 150)
        run = t
    elif t < 95.0:
        mood = "smile"
        if 83.4 < t < 86.8:
            mood = "oops"
        elif 74.0 < t < 83.4 or 86.8 <= t < 89.0:
            mood = "happy"
    elif t < 104.6:
        mood = "smile" if t < 96.2 else "closed"
        if t > 97.0:
            lean = 10 * math.sin((t - 97.0) * 1.3)
    elif t < 105.6:
        gy = GY - hop(t, 105.1, 0.7, 55)
        mood = "oops"
    elif t < 124.0:
        mood = "smile"
        if 107.0 < t < 108.8:
            mood = "sad"
        elif 109.0 <= t < 110.6:
            mood, lean = "happy", 8 * math.sin(t * 20) * (1 - (t - 109.0) / 1.6)
        elif t >= 110.6:
            mood = "happy"
    else:
        mood = "happy"
        for tc in COUNT_T:
            gy -= hop(t, tc + 0.2, 0.4, 16)
        gy -= hop(t, 132.8, 0.7, 60)
        if t > 147.0:
            gy = GY - dance(t, 0.0, 22)
    return x, gy, mood, lean, run


def lulu_state(t):
    """x, gy, mood, lift, walk"""
    x, gy, mood, lift, walk = LULUX, GY, "happy", 0.0, 0.0
    if t < 8.8:
        lift = 4 * abs(math.sin(t * 4.2 + 1.5))
    elif 8.8 <= t < 10.0:
        mood = "smile"
    elif 27.0 < t < 30.4 or 46.2 < t < 48.6:
        mood = "sad"
    elif 60.6 < t < 61.6:
        mood, lift = "oops", -10
    elif 61.8 < t < 64.6 or 83.4 < t < 86.4:
        mood = "oops"
    elif 69.8 < t < 70.6:
        mood, lift = "oops", -10
    elif 91.0 < t < 100.4:
        mood = "closed"
        x += 5 * math.sin(t * 2.0)
    elif 100.4 <= t < 104.6:
        mood = "oops"
    elif 107.0 < t < 108.8:
        mood = "sad"
    elif t >= 124.0:
        for tc in COUNT_T:
            lift += hop(t, tc + 0.2, 0.4, 12)
        lift += hop(t, 132.9, 0.7, 50)
        if t > 147.0:
            lift = dance(t, 0.4, 16)
    return x, gy, mood, lift, walk


def maple_state(t):
    if t < 26.6:
        return None
    s = dict(x=MAPLEX, mood="smile", walk=0.0, lift=0.0)
    if t < 30.4:
        s["x"], s["walk"] = seg(t, 26.6, 30.4, 1380, MAPLEX), t
    if t < 31.0 or 46.2 < t < 48.6 or 107.0 < t < 108.8:
        s["mood"] = "sad"
    elif 34.8 <= t < 42.4 or 48.6 <= t < 53.0 or 74.0 < t < 83.4 or 109.0 <= t:
        s["mood"] = "happy"
    elif 61.8 < t < 66.4 or 83.4 < t < 86.8:
        s["mood"] = "oops"
    if 53.0 <= t < 60.4:
        s["mood"] = "happy"
        s["lift"] = hop(t, 53.5 + min(6, int(t - 53.0)), 0.8, 12)
    if 96.0 < t < 97.8:
        s["mood"] = "smile"
    elif 97.8 <= t < 99.4:
        s["mood"] = "oops"
    elif 99.4 <= t < 104.2:
        s["mood"] = "closed"
    elif 104.2 <= t < 105.6:
        s["mood"] = "oops"
    if t >= 124.0:
        s["mood"] = "happy"
        for tc in COUNT_T:
            s["lift"] += hop(t, tc + 0.2, 0.4, 14)
        s["lift"] += hop(t, 132.7, 0.7, 50)
        if t > 147.0:
            s["lift"] = dance(t, 0.8, 18)
    return s


def HOVER(t):
    return 790 + 40 * math.sin(t * 1.2), 392 + 12 * math.sin(t * 2.6)


def zig(t):
    u = t - 79.4
    return 640 + 330 * math.sin(u * 4.1), 150 + 50 * math.sin(u * 6.3)


def flutter_state(t, ltop):
    """(x, y, wing_speed) ; ou None"""
    if t < 21.0:
        return None
    if t < 24.6:
        g = (t - 21.0) / 3.6
        a, b = (-60, 200), HOVER(24.6)
        x, y = lerp(a[0], b[0], ease(g)), lerp(a[1], b[1], ease(g))
        return x, y - 80 * math.sin(g * 3.14), 16
    if t < 74.2:
        return HOVER(t) + (14,)
    if t < 75.4:
        return toward(t, 74.2, 75.4, HOVER(74.2), (STAR_A[0], STAR_A[1] + 40)) + (16,)
    if t < 77.0:
        return STAR_A[0], STAR_A[1] + 40 + 5 * math.sin(t * 4), 14
    if t < 77.8:
        return toward(t, 77.0, 77.8, (STAR_A[0], STAR_A[1] + 40), (STAR_B[0], STAR_B[1] + 40)) + (16,)
    if t < 78.6:
        return STAR_B[0], STAR_B[1] + 40, 14
    if t < 79.2:
        return toward(t, 78.6, 79.2, (STAR_B[0], STAR_B[1] + 40), (STAR_C[0], STAR_C[1] + 40)) + (16,)
    if t < 79.4:
        return STAR_C[0], STAR_C[1] + 40, 14
    if t < 82.4:
        g = ease((t - 79.4) / 0.6)
        z = zig(t)
        return lerp(STAR_C[0], z[0], g), lerp(STAR_C[1] + 40, z[1], g), 24
    seat = (ltop[0] + 4, ltop[1] + 4)
    if t < 86.4:
        g = (t - 82.4) / 4.0
        z = zig(82.4)
        r = 120 * (1 - g)
        cx, cy = lerp(z[0], seat[0], ease(g)), lerp(z[1], seat[1], g)
        return cx + r * math.cos(t * 6), cy + r * 0.4 * math.sin(t * 6), 18
    if t < 89.6:
        return seat[0], seat[1], 4
    if t < 91.4:
        return toward(t, 89.6, 91.4, seat, HOVER(91.4)) + (16,)
    if t < 99.0:
        return HOVER(t) + (10,)
    if t < 103.4:
        x, y = HOVER(t)
        return x, y + 6 * math.sin(t * 2), 5
    near = (NUNOX + 120, GY - 290)
    if t < 104.2:
        return toward(t, 103.4, 104.2, HOVER(103.4), near) + (24,)
    if t < 105.8:
        return near[0] + 14 * math.sin(t * 9), near[1] + 6 * math.sin(t * 13), 24
    if t < 107.2:
        return toward(t, 105.8, 107.2, near, HOVER(107.2)) + (16,)
    if t < 117.6:
        return HOVER(t) + (14,)
    up = (990, 240)
    if t < 118.4:
        return toward(t, 117.6, 118.4, HOVER(117.6), up) + (18,)
    if t < 121.0:
        return up[0] + 10 * math.sin(t * 1.4), up[1] + 6 * math.sin(t * 2.4), 14
    if t < 123.0:
        return toward(t, 121.0, 123.0, up, HOVER(123.0)) + (16,)
    if t < 147.0:
        return HOVER(t) + (14,)
    u = t - 147.0
    return 640 + 280 * math.sin(u * 1.3), 380 + 40 * math.sin(u * 2.6), 18


def flutter_scarf(d, fx, fy):
    d.rounded_rectangle([P(fx - 10), P(fy - 13), P(fx + 10), P(fy - 7)], radius=P(3), fill=(70, 140, 230))
    d.line([P(fx + 6), P(fy - 9), P(fx + 12), P(fy + 6)], fill=(70, 140, 230), width=P(4))


# ---------------------------------------------------------------- scène
def scene(t, with_sun=True):
    img = Image.new("RGB", (int(W * S), int(H * S)))
    d = ImageDraw.Draw(img)
    sky(d, t)
    nf = night(t)
    if t > 62.0:
        moon(d, t)
    sky_stars(d, t)
    bursts(d, t)
    rgb, nl, mask = land_pair()
    img.paste(Image.blend(rgb, nl, nf) if nf > 0 else rgb, (0, 0), mask)
    d = ImageDraw.Draw(img)
    lanterns(d, t)
    pile_back(d)
    log(d)
    snowballs(d, t)
    tops = {}

    nx, ngy, nmood, nlean, nrun = nuno_state(t)
    lx, lgy, lmood, llift, lwalk = lulu_state(t)
    ms = maple_state(t)
    if ms:
        tops["maple"] = red_panda(d, ms["x"], GY, t, ms["mood"], talking("maple", t), ms["walk"], ms["lift"])
    tops["lulu"] = lamb(d, lx, lgy - llift, t, lmood, talking("lulu", t), False, max(0.0, 0.0), lwalk, 0.0)
    tops["nuno"] = goat(d, nx, ngy, t, nmood, talking("nuno", t), nlean, 0.0, nrun)
    ntop = tops["nuno"]
    if 61.8 <= t < 69.6:
        pile_front(d)
    if 10.6 <= t < 20.0:
        beard(d, ntop)
    elif 20.0 <= t < 20.8:
        g = (t - 20.0) / 0.8
        for i, dx in enumerate((-14, 0, 14)):
            circ(d, ntop[0] + dx + (i - 1) * 20 * g, ntop[1] + 72 + 46 + 120 * g * g, 13, (252, 253, 255))
    if 61.8 <= t < 82.0:
        snowcap(d, ntop)

    fp = flutter_state(t, tops["lulu"])
    if fp:
        tops["flutter"] = butterfly(d, fp[0], fp[1], t, 1.3, (255, 140, 40), (255, 210, 70), True,
                                    talking("flutter", t), fp[2])
        flutter_scarf(d, fp[0], fp[1])
        if 82.4 < t < 89.6:
            dizzy_stars(d, tops["flutter"], t, 26)

    # ---------------- la boule de neige de Lulu
    lt = tops["lulu"]
    if 9.6 <= t < 10.6:
        bx, by = arc_pos(t, 9.6, 10.6, (lt[0] + 30, lt[1] + 60), (ntop[0], ntop[1] + 110), 120)
        snowball(d, bx, by, 13)
    if 10.6 < t < 11.6:
        splash_stars(d, ntop[0], ntop[1] + 100, (t - 10.6) / 1.0, 8, 30, (200, 225, 255))
    # ---------------- Nuno dans le tas de neige
    if 61.8 < t < 63.2:
        snow_splat(d, PILEX, GY - 80, (t - 61.8) / 1.4, 12, 30)
    if 62.0 < t < 64.6:
        dizzy_stars(d, ntop, t)
    if 53.0 < t < 60.4:
        k = min(6, int(t - 53.0))
        if abs(t - (53.5 + k + 0.4)) < 0.2:
            splash_stars(d, nx, GY, (t - 53.5 - k - 0.2) / 0.4, 6, 40)
    # ---------------- la chanson de Lulu, et tout le monde s'endort
    if 91.4 < t < 101.6:
        notes(d, lt[0] + 20, lt[1] + 10, t, 91.6, 100.4)
    if 97.2 < t < 104.6:
        zzz(d, ntop[0], ntop[1] + 20, t, 97.2, 104.6)
        if ms and t > 99.6:
            zzz(d, tops["maple"][0], tops["maple"][1] + 50, t, 99.6, 104.4)
    if 104.6 < t < 105.6:
        splash_stars(d, ntop[0], ntop[1], (t - 104.6) / 1.0, 6, 30)
    # ---------------- la bonne idée de Nuno
    if 109.0 < t < 110.4:
        splash_stars(d, ntop[0], ntop[1] - 10, (t - 109.0) / 1.4, 8, 34)
    for k, (x, y) in enumerate(SB):
        if POP_T[k] < t < POP_T[k] + 0.6:
            splash_stars(d, x, y, (t - POP_T[k]) / 0.6, 6, 18, (200, 225, 255))
    # ---------------- la fête
    if ms and 138.2 < t < 140.2:
        hearts(d, tops["maple"][0], tops["maple"][1], (t - 138.2) / 2.0)
    if 132.4 < t < 133.6 and ms:
        splash_stars(d, tops["maple"][0], tops["maple"][1], (t - 132.4) / 1.2, 10, 40)
    snowfall(d, t, 0.45 * (1 - ease((t - 66.0) / 3.0)) + 0.4 * ease((t - 140.0) / 3.0))
    bignum(d, t)

    ANCHORS.clear()
    for kk in ("nuno", "lulu", "maple", "flutter"):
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

