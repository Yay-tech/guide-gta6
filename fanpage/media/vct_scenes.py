"""Décors animés façon Vice City, un par sujet. Chaque fonction build_*() renvoie draw(t) -> image RGBA 1080x1920."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
from PIL import ImageFont
_FC = {}
def _font(sz):
    if sz not in _FC: _FC[sz] = ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf", sz)
    return _FC[sz]
INK = (16, 6, 28)
def lerp(a, b, t): t = max(0, min(1, t)); return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def gradient(stops, h=H):
    im = Image.new("RGB", (W, h)); d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / h
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= t <= p1: d.line([(0, y), (W, y)], fill=lerp(c0, c1, (t - p0) / (p1 - p0 + 1e-9))); break
    return im.convert("RGBA")

def stars(im, n=80, ymax=700, seed=3):
    d = ImageDraw.Draw(im); rng = np.random.default_rng(seed)
    for _ in range(n):
        x, y = rng.integers(0, W), rng.integers(0, ymax); r = int(rng.choice([1, 1, 2])); d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 240, 255))

def glow(layer, radius=18, strength=2):
    g = layer.filter(ImageFilter.GaussianBlur(radius)); out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    for _ in range(strength): out.alpha_composite(g)
    out.alpha_composite(layer); return out

def palm(h, lean=1, col=INK):
    w = int(h * 0.9); im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    bx, by = w // 2, h; cx, cy = w // 2 + lean * int(h * 0.12), int(h * 0.18)
    for i in range(41):
        t = i / 40; x = (1 - t) ** 2 * bx + 2 * (1 - t) * t * (bx + lean * h * 0.02) + t * t * cx
        y = (1 - t) ** 2 * by + 2 * (1 - t) * t * (h * 0.55) + t * t * cy; r = int(h * 0.026 * (1 - 0.55 * t)) + 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,))
    for ang in (-170, -140, -110, -70, -40, -10, 15):
        a = math.radians(ang); L = h * 0.42; tx, ty = cx + math.cos(a) * L, cy + math.sin(a) * L * 0.55 + L * 0.35
        mx, my = cx + math.cos(a) * L * 0.5, cy + math.sin(a) * L * 0.5 - h * 0.04
        sp = [((1 - t) ** 2 * cx + 2 * (1 - t) * t * mx + t * t * tx, (1 - t) ** 2 * cy + 2 * (1 - t) * t * my + t * t * ty) for t in [i / 24 for i in range(25)]]
        for j, (x, y) in enumerate(sp[1:], 1):
            px, py = sp[j - 1]; nx, ny = -(y - py), (x - px); n = math.hypot(nx, ny) or 1; wd = h * 0.05 * math.sin(math.pi * j / 25)
            d.polygon([(px, py), (x + nx / n * wd, y + ny / n * wd), (x, y)], fill=col + (255,))
        d.line(sp, fill=col + (255,), width=max(3, int(h * 0.008)))
    return im

# ---------- 1. Portail : façade de club néon + vortex ----------
def build_portal():
    base = gradient([(0, (10, 4, 30)), (0.55, (60, 10, 90)), (1, (20, 4, 40))]); stars(base, 60, 600)
    d = ImageDraw.Draw(base)
    d.rectangle([90, 1150, W - 90, H], fill=(28, 10, 48))  # façade
    for x in range(110, W - 110, 70): d.rectangle([x, 1180, x + 40, H], fill=(36, 14, 60))
    neon = Image.new("RGBA", (W, H), (0, 0, 0, 0)); nd = ImageDraw.Draw(neon)
    nd.rounded_rectangle([150, 1180, W - 150, 1290], radius=30, outline=(255, 70, 190), width=8)
    nd.line([(90, 1150), (W - 90, 1150)], fill=(80, 230, 255), width=8)
    for k in range(5): nd.line([(130 + k * 200, 1330), (180 + k * 200, 1330)], fill=(80, 230, 255), width=6)
    neon = glow(neon, 14, 2)
    p1, p2 = palm(1000, 1), palm(850, -1).transpose(Image.FLIP_LEFT_RIGHT)
    def draw(t):
        im = base.copy(); vort = Image.new("RGBA", (W, H), (0, 0, 0, 0)); vd = ImageDraw.Draw(vort)
        cx, cy = W // 2, 700
        for k in range(18):  # anneaux du portail qui tournent
            r = 60 + k * 26 + 10 * math.sin(t * 3 + k); a0 = (t * (120 + k * 9) + k * 40) % 360
            col = (int(120 + 135 * (k % 2)), int(60 + 10 * k), 255)
            vd.arc([cx - r, cy - r * 1.15, cx + r, cy + r * 1.15], a0, a0 + 230, fill=col + (200,), width=10)
        vd.ellipse([cx - 70, cy - 80, cx + 70, cy + 80], fill=(255, 255, 255, 220))
        im.alpha_composite(glow(vort, 22, 2))
        flick = 0.85 + 0.15 * (math.sin(t * 17) > -0.8)
        n2 = neon.copy(); n2.putalpha(n2.getchannel("A").point(lambda v: int(v * flick))); im.alpha_composite(n2)
        im.alpha_composite(p1, (-330, H - 1000)); im.alpha_composite(p2, (W - 520, H - 850))
        return im
    return draw

# ---------- 2. Désert au crépuscule : route, cactus, poteaux, enseigne de motel ----------
def build_desert():
    base = gradient([(0, (40, 12, 60)), (0.42, (220, 80, 80)), (0.58, (255, 170, 90)), (0.6, (60, 24, 40)), (1, (30, 12, 26))]); stars(base, 30, 380)
    d = ImageDraw.Draw(base)
    sun_y = int(H * 0.5)
    d.ellipse([W // 2 - 230, sun_y - 230, W // 2 + 230, sun_y + 230], fill=(255, 200, 110))
    d.rectangle([0, int(H * 0.6), W, H], fill=(52, 20, 34))
    for i in range(6):  # mesas au loin
        x = i * 220 - 60; d.polygon([(x, int(H * 0.6)), (x + 40, int(H * 0.53) + (i % 3) * 20), (x + 170, int(H * 0.53) + (i % 3) * 20), (x + 210, int(H * 0.6))], fill=(110, 40, 60))
    def cactus(x, y, s):
        d.rounded_rectangle([x, y - 300 * s, x + 60 * s, y], radius=int(28 * s), fill=INK)
        d.rounded_rectangle([x - 70 * s, y - 210 * s, x - 20 * s, y - 120 * s], radius=int(22 * s), fill=INK)
        d.rectangle([x - 40 * s, y - 140 * s, x + 10 * s, y - 110 * s], fill=INK)
        d.rounded_rectangle([x + 80 * s, y - 250 * s, x + 130 * s, y - 160 * s], radius=int(22 * s), fill=INK)
        d.rectangle([x + 50 * s, y - 180 * s, x + 110 * s, y - 150 * s], fill=INK)
    cactus(90, H - 120, 1.4); cactus(W - 230, H - 260, 0.9)
    for k in range(7):  # poteaux électriques
        x = 150 + k * 140; top = int(H * 0.6) - 260 + k * 20; d.line([(x, top), (x, int(H * 0.6) + 10)], fill=INK, width=6); d.line([(x - 30, top + 20), (x + 30, top + 20)], fill=INK, width=5)
    sign = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sign)
    sd.rounded_rectangle([700, 1060, 960, 1150], radius=16, outline=(255, 90, 160), width=7); sd.line([(830, 1150), (830, 1300)], fill=INK, width=10)
    sd.line([(730, 1105), (930, 1105)], fill=(80, 230, 255), width=7)
    sign = glow(sign, 10, 2)
    def draw(t):
        im = base.copy(); dd = ImageDraw.Draw(im)
        road_top = int(H * 0.6)
        dd.polygon([(W // 2 - 20, road_top), (W // 2 + 20, road_top), (W - 60, H), (60, H)], fill=(36, 14, 30))
        off = (t * 1.6) % 1
        for k in range(10):  # lignes de route qui défilent
            z0, z1 = (k + off) / 10, (k + off + 0.45) / 10
            y0, y1 = road_top + (H - road_top) * z0 ** 2, road_top + (H - road_top) * z1 ** 2
            w0, w1 = 3 + 20 * z0, 3 + 20 * z1
            dd.polygon([(W // 2 - w0, y0), (W // 2 + w0, y0), (W // 2 + w1, y1), (W // 2 - w1, y1)], fill=(255, 210, 90))
        flick = 1 if math.sin(t * 9) > -0.9 else 0.4
        s2 = sign.copy(); s2.putalpha(s2.getchannel("A").point(lambda v: int(v * flick))); im.alpha_composite(s2)
        return im
    return draw

# ---------- 3. Banlieue la nuit : maisons, lampadaires, lune, palmiers ----------
def build_suburb():
    base = gradient([(0, (6, 10, 34)), (0.6, (40, 30, 90)), (0.69, (110, 60, 140)), (0.7, (18, 10, 30)), (1, (12, 6, 22))]); stars(base, 110, 900)
    d = ImageDraw.Draw(base)
    d.ellipse([720, 260, 900, 440], fill=(240, 235, 255)); d.ellipse([760, 250, 930, 420], fill=(30, 26, 80))  # croissant de lune
    ground = int(H * 0.7)
    houses = [(40, 300, 230), (380, 320, 260), (740, 300, 220)]
    for x, w, h in houses:
        d.rectangle([x, ground - h, x + w, ground], fill=(26, 16, 50)); d.polygon([(x - 20, ground - h), (x + w / 2, ground - h - 110), (x + w + 20, ground - h)], fill=(20, 12, 40))
        d.rectangle([x + w * 0.38, ground - 110, x + w * 0.62, ground], fill=(14, 8, 26))
    win = Image.new("RGBA", (W, H), (0, 0, 0, 0)); wd = ImageDraw.Draw(win)
    for x, w, h in houses:
        for wx in (x + 30, x + w - 90):
            wd.rectangle([wx, ground - h + 50, wx + 60, ground - h + 120], fill=(255, 200, 110, 255))
    win = glow(win, 12, 1)
    lamp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lamp)
    for lx in (300, 760):
        ld.line([(lx, ground + 260), (lx, ground - 120)], fill=INK, width=10); ld.ellipse([lx - 24, ground - 150, lx + 24, ground - 104], fill=(255, 220, 150, 255))
    lamp = glow(lamp, 24, 2)
    pl = palm(900, 1); pr = palm(760, -1).transpose(Image.FLIP_LEFT_RIGHT)
    def draw(t):
        im = base.copy(); dd = ImageDraw.Draw(im); dd.rectangle([0, ground, W, H], fill=(18, 10, 30))
        w2 = win.copy()
        # une fenêtre qui clignote : quelqu'un est là...
        if math.sin(t * 2.2) > 0.6: ImageDraw.Draw(w2).rectangle([380 + 30, ground - 260 + 50, 380 + 90, ground - 260 + 120], fill=(0, 0, 0, 0))
        im.alpha_composite(w2); im.alpha_composite(lamp)
        fog = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fog)
        for k in range(4):
            y = ground + 40 + k * 60; x = int((t * 40 * (k + 1)) % (W + 600)) - 600
            fd.ellipse([x, y, x + 900, y + 90], fill=(180, 160, 255, 26))
        im.alpha_composite(fog.filter(ImageFilter.GaussianBlur(20)))
        im.alpha_composite(pl, (-300, H - 900)); im.alpha_composite(pr, (W - 470, H - 760))
        return im
    return draw


def jetski(t):
    """Chien à lunettes sur jet ski (520x300)."""
    js = Image.new("RGBA", (520, 300), (0, 0, 0, 0)); jd = ImageDraw.Draw(js)
    jd.polygon([(20, 200), (470, 200), (510, 160), (400, 140), (120, 150)], fill=(255, 64, 160))
    jd.polygon([(20, 200), (470, 200), (450, 230), (60, 235)], fill=(30, 10, 50))
    jd.line([(380, 150), (420, 80)], fill=INK, width=10); jd.line([(395, 80), (450, 80)], fill=INK, width=10)
    # chien
    jd.rounded_rectangle([250, 90, 380, 165], radius=30, fill=(200, 140, 70))       # corps
    jd.rectangle([255, 110, 375, 150], fill=(255, 140, 30))                          # gilet
    jd.ellipse([330, 20, 420, 105], fill=(210, 150, 80))                             # tête
    jd.ellipse([400, 55, 445, 90], fill=(190, 130, 65)); jd.ellipse([432, 62, 448, 76], fill=INK)  # museau
    jd.polygon([(335, 40), (310, 90), (345, 70)], fill=(140, 90, 40))                # oreille
    jd.rounded_rectangle([355, 40, 425, 68], radius=12, fill=(80, 230, 255)); jd.line([(330, 54), (360, 54)], fill=INK, width=6)  # lunettes
    tail = 10 * math.sin(t * 14); jd.line([(252, 110), (215, 80 + tail)], fill=(200, 140, 70), width=12)
    return js

# ---------- 4. Océan au coucher du soleil : île aux palmiers, chien en jet ski ----------
def build_ocean():
    sea_y = int(H * 0.56)
    base = gradient([(0, (30, 10, 70)), (0.3, (190, 60, 130)), (0.5, (255, 150, 90)), (0.56, (255, 200, 120)), (0.5601, (40, 70, 140)), (1, (8, 20, 60))]); stars(base, 40, 400)
    d = ImageDraw.Draw(base)
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sun)
    sd.ellipse([W // 2 - 210, sea_y - 260, W // 2 + 210, sea_y + 160], fill=(255, 225, 140, 255))
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([0, 0, W, sea_y], fill=255)
    for k in range(6): ImageDraw.Draw(m).rectangle([0, sea_y - 150 + k * 26, W, sea_y - 150 + k * 26 + 4 + k * 2], fill=0)
    sun.putalpha(Image.fromarray(np.minimum(np.array(sun.getchannel("A")), np.array(m)))); base.alpha_composite(glow(sun, 30, 1))
    # île
    d.ellipse([640, sea_y - 60, 1180, sea_y + 50], fill=INK)
    p1, p2 = palm(420, -1), palm(330, 1)
    base.alpha_composite(p1, (720, sea_y - 400)); base.alpha_composite(p2, (900, sea_y - 320))
    def draw(t):
        im = base.copy(); dd = ImageDraw.Draw(im)
        for k in range(16):  # reflets qui bougent sur l'eau
            y = sea_y + 20 + k * k * 4; w = 120 + k * 22 + 30 * math.sin(t * 2 + k)
            dd.rounded_rectangle([W // 2 - w, y, W // 2 + w, y + 4 + k // 3], radius=3, fill=(255, 200, 130))
        for k in range(9):
            y = sea_y + 140 + k * 75; ph = t * 1.5 + k
            pts = [(x, y + 8 * math.sin(x / 70 + ph)) for x in range(0, W + 20, 20)]; dd.line(pts, fill=(60, 110, 190), width=3)
        x = int(W / 2 - 260 + 230 * math.sin(t * 0.4)); y = 1560 + int(12 * math.sin(t * 3))
        js = jetski(t).rotate(3 * math.sin(t * 3), resample=Image.BICUBIC, expand=False)
        wake = Image.new("RGBA", (W, H), (0, 0, 0, 0)); wd = ImageDraw.Draw(wake)
        for k in range(6): wd.ellipse([x - 60 - k * 70, y + 200 + k * 4, x + 60 - k * 50, y + 240 + k * 6], fill=(255, 255, 255, 120 - k * 18))
        im.alpha_composite(wake.filter(ImageFilter.GaussianBlur(6))); im.alpha_composite(js, (x, y))
        return im
    return draw

# ---------- 5. Tour radio géante la nuit : nid d'œufs au sommet, un œuf qui tombe sur une voiture ----------
def build_tower():
    base = gradient([(0, (6, 8, 30)), (0.55, (30, 40, 100)), (0.78, (120, 70, 150)), (0.8, (20, 12, 34)), (1, (12, 8, 22))]); stars(base, 140, 1100)
    d = ImageDraw.Draw(base); ground = int(H * 0.8)
    for i in range(14):  # ville au loin
        x = i * 80; h = 60 + (i * 37) % 140; d.rectangle([x, ground - h, x + 70, ground], fill=(26, 18, 50))
    cx, top = W // 2, 230
    tw = Image.new("RGBA", (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(tw)
    def half(y): return 18 + (y - top) * 0.11
    td.line([(cx - half(top), top), (cx - half(ground), ground)], fill=(200, 60, 80), width=8)
    td.line([(cx + half(top), top), (cx + half(ground), ground)], fill=(200, 60, 80), width=8)
    y = top; k = 0
    while y < ground - 60:
        y2 = y + 70; col = (230, 230, 240) if k % 2 else (200, 60, 80)
        td.line([(cx - half(y), y), (cx + half(y2), y2)], fill=col, width=4); td.line([(cx + half(y), y), (cx - half(y2), y2)], fill=col, width=4)
        td.line([(cx - half(y2), y2), (cx + half(y2), y2)], fill=col, width=4); y = y2; k += 1
    td.line([(cx, top - 130), (cx, top)], fill=(230, 230, 240), width=6)
    td.rectangle([cx - 90, top - 6, cx + 90, top + 10], fill=(40, 30, 60))
    td.chord([cx - 110, top - 60, cx + 110, top + 30], 0, 180, fill=(120, 80, 40))         # nid
    for j, c in enumerate([(255, 90, 170), (80, 230, 255), (255, 218, 80), (140, 255, 140), (190, 120, 255)]):
        ex = cx - 80 + j * 38; td.ellipse([ex, top - 40, ex + 34, top + 4], fill=c)
    for j in range(10): td.line([(cx - 110 + j * 22, top - 10), (cx - 90 + j * 22, top + 20)], fill=(90, 60, 30), width=5)
    base.alpha_composite(tw)
    lights = [(cx, top - 130)] + [(cx + s * half(yy), yy) for yy in (500, 800, 1100, 1400) for s in (-1, 1)]
    def draw(t):
        im = base.copy(); dd = ImageDraw.Draw(im)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        on = (t % 1.4) < 0.7
        for lx, ly in lights:
            if on: ld.ellipse([lx - 14, ly - 14, lx + 14, ly + 14], fill=(255, 40, 60, 255))
        # route + voitures
        dd.rectangle([0, ground + 120, W, ground + 200], fill=(30, 20, 40))
        for k in range(3):
            x = int((t * 260 + k * 420) % (W + 400)) - 200
            dd.rounded_rectangle([x, ground + 120, x + 170, ground + 170], radius=14, fill=(255, 64, 160)); dd.rectangle([x + 40, ground + 95, x + 120, ground + 125], fill=(255, 64, 160))
            ld.ellipse([x + 160, ground + 130, x + 186, ground + 150], fill=(255, 240, 180, 255))
        # un œuf qui tombe en boucle
        cyc = (t % 3.2) / 3.2
        if cyc < 0.85:
            ey = int(top + (ground + 110 - top) * (cyc / 0.85) ** 2); ex = cx + 140 + int(60 * cyc)
            ld.ellipse([ex - 18, ey - 24, ex + 18, ey + 24], fill=(255, 218, 80, 255))
        else:
            sx = cx + 200
            for a in range(0, 360, 45):
                r = 20 + 120 * (cyc - 0.85) / 0.15; ld.ellipse([sx + r * math.cos(math.radians(a)) - 10, ground + 110 + r * 0.5 * math.sin(math.radians(a)) - 10, sx + r * math.cos(math.radians(a)) + 10, ground + 110 + r * 0.5 * math.sin(math.radians(a)) + 10], fill=(255, 230, 120, 255))
        im.alpha_composite(glow(lay, 16, 2))
        return im
    return draw

# ---------- 6. Club néon : enceintes, égaliseur, affiches, vinyle ----------
def build_club():
    base = gradient([(0, (14, 4, 30)), (0.5, (50, 10, 70)), (1, (10, 4, 24))])
    d = ImageDraw.Draw(base)
    for x in range(0, W, 90): d.line([(x, 0), (x, H)], fill=(24, 8, 44), width=2)  # murs
    for sx in (40, W - 260):  # enceintes
        d.rounded_rectangle([sx, 1250, sx + 220, 1880], radius=18, fill=(20, 8, 34))
    neon = Image.new("RGBA", (W, H), (0, 0, 0, 0)); nd = ImageDraw.Draw(neon)
    posters = [(70, 200, (255, 50, 90)), (300, 260, (80, 230, 255)), (W - 300, 210, (255, 218, 80)), (W - 520, 270, (255, 90, 200))]
    for px, py, c in posters:
        nd.rounded_rectangle([px, py, px + 200, py + 280], radius=10, outline=c + (255,), width=6)
        nd.rectangle([px + 30, py + 40, px + 170, py + 150], fill=c + (90,)); nd.line([(px + 30, py + 190), (px + 170, py + 190)], fill=c + (255,), width=6)
    neon = glow(neon, 12, 2)
    def draw(t):
        im = base.copy(); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        beat = (t * 108 / 60) % 1; pulse = max(0, 1 - beat / 0.3)
        for sx in (40, W - 260):  # membranes qui battent
            for cy, r in ((1420, 70), (1700, 95)):
                rr = r + 10 * pulse; ld.ellipse([sx + 110 - rr, cy - rr, sx + 110 + rr, cy + rr], fill=(40, 14, 60, 255), outline=(255, 64, 160, 255), width=6)
                ld.ellipse([sx + 110 - rr * 0.35, cy - rr * 0.35, sx + 110 + rr * 0.35, cy + rr * 0.35], fill=(255, 64, 160, 255))
        for k in range(14):  # égaliseur
            h = 60 + 220 * abs(math.sin(t * (2 + k * 0.37) + k)) * (0.6 + 0.4 * pulse); x = 290 + k * 36
            for s in range(int(h // 24)):
                c = (80, 230, 255) if s < 5 else ((255, 218, 80) if s < 8 else (255, 50, 90))
                ld.rectangle([x, 1880 - s * 24 - 18, x + 26, 1880 - s * 24], fill=c + (255,))
        # vinyle qui tourne
        vx, vy, R = W // 2, 470, 150
        ld.ellipse([vx - R, vy - R, vx + R, vy + R], fill=(10, 4, 18, 255), outline=(80, 80, 110, 255), width=3)
        for rr in (120, 95, 75): ld.ellipse([vx - rr, vy - rr, vx + rr, vy + rr], outline=(40, 30, 60, 255), width=2)
        a = t * 4; ld.line([(vx + 40 * math.cos(a), vy + 40 * math.sin(a)), (vx + 140 * math.cos(a), vy + 140 * math.sin(a))], fill=(120, 110, 160, 200), width=3)
        ld.ellipse([vx - 45, vy - 45, vx + 45, vy + 45], fill=(255, 50, 90, 255))
        n2 = neon.copy()
        if math.sin(t * 5) > 0.2:  # l'affiche rouge clignote : c'est celle à scanner
            ImageDraw.Draw(n2).rounded_rectangle([60, 190, 280, 490], radius=14, outline=(255, 255, 255, 255), width=4)
        im.alpha_composite(n2); im.alpha_composite(glow(lay, 10, 1))
        return im
    return draw

# ---------- 7. Garage de villa la nuit : voiture de sport verte, néon dessous, serpent dans le coffre ----------
def build_garage():
    base = gradient([(0, (12, 6, 36)), (0.45, (70, 20, 100)), (0.62, (150, 50, 120)), (0.63, (24, 12, 40)), (1, (14, 8, 24))]); stars(base, 90, 700)
    d = ImageDraw.Draw(base)
    d.ellipse([140, 200, 300, 360], fill=(250, 240, 255)); d.ellipse([180, 185, 330, 335], fill=(40, 16, 70))
    gy = int(H * 0.63)
    d.rectangle([60, gy - 520, W - 60, gy + 260], fill=(36, 20, 60))                # villa
    d.polygon([(30, gy - 520), (W // 2, gy - 700), (W - 30, gy - 520)], fill=(28, 14, 48))
    for wx in (130, W - 330):
        d.rectangle([wx, gy - 440, wx + 200, gy - 300], fill=(255, 190, 110))
    d.rectangle([150, gy - 60, W - 150, gy + 470], fill=(20, 10, 30))               # ouverture du garage
    d.rectangle([150, gy - 60, W - 150, gy + 10], fill=(60, 40, 80))                # porte relevée
    for k in range(4): d.line([(150, gy - 50 + k * 16), (W - 150, gy - 50 + k * 16)], fill=(40, 26, 60), width=3)
    d.rectangle([0, gy + 470, W, H], fill=(16, 8, 26))
    lamp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lamp).polygon([(W // 2 - 40, gy + 20), (W // 2 + 40, gy + 20), (W - 170, gy + 470), (170, gy + 470)], fill=(255, 220, 160, 40))
    base.alpha_composite(lamp.filter(ImageFilter.GaussianBlur(10)))
    pl, pr = palm(900, 1), palm(780, -1).transpose(Image.FLIP_LEFT_RIGHT)
    cy = gy + 330
    def car(im, t):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        pulse = 0.6 + 0.4 * (0.5 + 0.5 * math.sin(t * 4))
        ld.rounded_rectangle([230, cy + 70, W - 230, cy + 110], radius=20, fill=(40, 255, 120, int(200 * pulse)))
        im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(26))); im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(8)))
        cd = ImageDraw.Draw(im)
        body = [(210, cy + 70), (200, cy + 10), (260, cy - 20), (420, cy - 40), (520, cy - 110), (700, cy - 115), (800, cy - 50), (880, cy - 35), (880, cy + 70)]
        cd.polygon(body, fill=(60, 220, 80))
        cd.polygon([(540, cy - 100), (690, cy - 104), (770, cy - 50), (470, cy - 45)], fill=(20, 30, 50))     # vitres
        cd.line([(610, cy - 104), (600, cy - 44)], fill=(60, 220, 80), width=8)
        cd.polygon([(260, cy + 10), (620, cy - 25), (860, cy - 10), (860, cy + 10), (600, cy + 5), (300, cy + 35)], fill=(40, 120, 255))  # bande déco
        cd.rectangle([190, cy - 60, 230, cy - 50], fill=(30, 30, 40)); cd.line([(205, cy - 50), (215, cy - 15)], fill=(30, 30, 40), width=8)  # aileron
        for wx in (330, 760):
            cd.ellipse([wx - 62, cy + 18, wx + 62, cy + 142], fill=(14, 10, 20)); cd.ellipse([wx - 34, cy + 46, wx + 34, cy + 114], fill=(180, 190, 210))
        # le coffre s'ouvre et un serpent bondit, en boucle
        c = (t % 4.0) / 4.0
        if c > 0.55:
            k = min(1, (c - 0.55) / 0.12); cd.line([(210, cy - 20), (210 - 60 * k, cy - 20 - 110 * k)], fill=(50, 200, 70), width=14)
            if c > 0.65:
                s2 = min(1, (c - 0.65) / 0.1); pts = []
                for i in range(30):
                    u = i / 29; pts.append((230 - 220 * u * s2, cy - 30 - 260 * u * s2 + 18 * math.sin(u * 12 + t * 8)))
                cd.line(pts, fill=(240, 200, 40), width=18); hx, hy = pts[-1]
                cd.ellipse([hx - 26, hy - 20, hx + 26, hy + 20], fill=(240, 200, 40)); cd.ellipse([hx - 12, hy - 10, hx - 2, hy], fill=INK)
                cd.line([(hx - 26, hy + 4), (hx - 50, hy + 10)], fill=(255, 50, 90), width=5)
    def draw(t):
        im = base.copy(); car(im, t)
        im.alpha_composite(pl, (-380, H - 900)); im.alpha_composite(pr, (W - 420, H - 780))
        return im
    return draw

# ---------- 8. Vrai ou jeu : vidéo amateur en Floride (haut) contre GTA 6 (bas) ----------
def build_realdog():
    ocean = build_ocean(); split = 820
    real = gradient([(0, (150, 190, 220)), (0.25, (190, 215, 230)), (0.3, (60, 100, 60)), (0.36, (40, 80, 50)), (0.37, (90, 110, 90)), (1, (70, 90, 80))], h=split)
    rd = ImageDraw.Draw(real)
    for k in range(9): rd.ellipse([k * 140 - 60, 190, k * 140 + 120, 330], fill=(50, 90, 55))
    rng = np.random.default_rng(1); grains = [rng.normal(0, 9, (split, W, 3)) for _ in range(4)]  # grain réutilisé : fichier vidéo plus léger
    def draw(t):
        im = ocean(t)
        top = real.copy(); td = ImageDraw.Draw(top)
        for k in range(6):
            y = 360 + k * 70; td.line([(x, y + 6 * math.sin(x / 50 + t * 2 + k)) for x in range(0, W + 20, 20)], fill=(120, 140, 125), width=3)
        x = int(W / 2 - 260 + 200 * math.sin(t * 0.5 + 1)); js = jetski(t).resize((416, 240))
        top.alpha_composite(js, (x, 470 + int(8 * math.sin(t * 3))))
        g = np.array(top.convert("L")).astype(float); col = np.array(top.convert("RGB")).astype(float)
        mix = col * 0.45 + g[..., None] * 0.55 + grains[int(t * 12) % 4]  # couleurs ternes + grain : vidéo de téléphone
        top = Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8)).convert("RGBA")
        sh = int(4 * math.sin(t * 7)); im.alpha_composite(top, (sh, 0))
        d = ImageDraw.Draw(im)
        for (x0, y0, dx, dy) in ((40, 170, 1, 1), (W - 40, 170, -1, 1), (40, split - 40, 1, -1), (W - 40, split - 40, -1, -1)):
            d.line([(x0, y0), (x0 + 70 * dx, y0)], fill=(255, 255, 255), width=6); d.line([(x0, y0), (x0, y0 + 70 * dy)], fill=(255, 255, 255), width=6)
        if (t % 1.2) < 0.7: d.ellipse([W - 230, 200, W - 200, 230], fill=(255, 40, 40))
        d.text((W - 190, 196), "REC", font=_font(34), fill=(255, 255, 255))
        d.text((80, split - 110), "REAL LIFE · FLORIDA · 2024 · ILLUSTRATION", font=_font(30), fill=(255, 255, 255))
        d.rounded_rectangle([W - 250, split + 30, W - 60, split + 100], radius=18, fill=(255, 64, 160)); d.text((W - 222, split + 38), "IN GTA 6", font=_font(36), fill=(255, 255, 255))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).rectangle([0, split - 5, W, split + 5], fill=(255, 64, 160, 255))
        im.alpha_composite(glow(lay, 12, 2))
        return im
    return draw

# ---------- 9. Route de campagne à 2 h du matin : voiture aux phares qui clignotent, OVNI et rayon ----------
def build_ufo():
    base = gradient([(0, (4, 8, 24)), (0.5, (14, 30, 60)), (0.7, (30, 60, 70)), (0.71, (10, 20, 16)), (1, (6, 12, 10))]); stars(base, 220, 1300)
    d = ImageDraw.Draw(base); gy = int(H * 0.71)
    for k in range(22):  # forêt de pins
        x = k * 55 - 20 + (k * 37) % 30; h = 160 + (k * 53) % 200
        d.polygon([(x, gy), (x + 40, gy - h), (x + 80, gy)], fill=(8, 22, 16))
    d.polygon([(W // 2 - 60, gy), (W // 2 + 60, gy), (W + 200, H), (-200, H)], fill=(24, 22, 26))  # chemin de terre
    for k in range(7): d.ellipse([200 + k * 110, gy + 120 + (k * 47) % 300, 240 + k * 110, gy + 140 + (k * 47) % 300], fill=(150, 150, 170))  # vêtements éparpillés
    def draw(t):
        im = base.copy(); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ux = W // 2 + 120 * math.sin(t * 0.6); uy = 470 + 25 * math.sin(t * 1.3)
        beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(beam).polygon([(ux - 70, uy + 40), (ux + 70, uy + 40), (ux + 260, gy + 40), (ux - 260, gy + 40)], fill=(190, 255, 220, 70 + int(30 * math.sin(t * 6))))
        im.alpha_composite(beam.filter(ImageFilter.GaussianBlur(12)))
        py = gy - 40 - 260 * ((t * 0.25) % 1)  # silhouette aspirée
        ImageDraw.Draw(im).ellipse([ux - 14, py - 70, ux + 14, py - 40], fill=(20, 20, 30)); ImageDraw.Draw(im).rounded_rectangle([ux - 18, py - 40, ux + 18, py + 30], radius=8, fill=(20, 20, 30))
        ld.ellipse([ux - 230, uy - 30, ux + 230, uy + 60], fill=(160, 170, 190, 255)); ld.ellipse([ux - 100, uy - 90, ux + 100, uy + 20], fill=(120, 255, 200, 230))
        for k in range(8):
            a = t * 3 + k * math.pi / 4; lx = ux + 190 * math.cos(a)
            if math.sin(a) > -0.2: ld.ellipse([lx - 14, uy + 10, lx + 14, uy + 38], fill=[(255, 60, 90), (255, 218, 80), (80, 230, 255)][k % 3] + (255,))
        # voiture au bord de la route, portes ouvertes, phares qui clignotent
        cd = ImageDraw.Draw(im); cx, cy = 150, gy + 130
        cd.rounded_rectangle([cx, cy, cx + 300, cy + 90], radius=24, fill=(40, 44, 60)); cd.rectangle([cx + 70, cy - 55, cx + 220, cy + 5], fill=(30, 34, 46))
        cd.polygon([(cx + 220, cy - 50), (cx + 300, cy - 90), (cx + 300, cy + 10)], fill=(50, 54, 72))
        for wx in (cx + 60, cx + 240): cd.ellipse([wx - 34, cy + 60, wx + 34, cy + 128], fill=(10, 10, 14))
        if (t % 0.5) < 0.25:
            ld.polygon([(cx + 300, cy + 30), (cx + 700, cy - 40), (cx + 700, cy + 120)], fill=(255, 250, 200, 120)); ld.ellipse([cx + 285, cy + 20, cx + 315, cy + 50], fill=(255, 255, 220, 255))
        im.alpha_composite(glow(lay, 14, 1))
        return im
    return draw

# ---------- 10. Résidence bleu pâle au bord de l'eau la nuit : appartement du coin éclairé, bateau au ponton ----------
def build_dexter():
    base = gradient([(0, (10, 6, 30)), (0.45, (60, 20, 70)), (0.55, (120, 40, 80)), (0.56, (16, 10, 30)), (1, (8, 6, 18))]); stars(base, 80, 800)
    d = ImageDraw.Draw(base); wy = int(H * 0.72)
    bx0, bx1, by = 120, W - 80, 560
    d.rectangle([bx0, by, bx1, wy], fill=(120, 170, 200))                       # immeuble bleu pâle
    d.rectangle([bx0 - 20, by - 30, bx1 + 20, by], fill=(90, 130, 160))
    for fl in range(3):
        y = by + 60 + fl * 220; d.rectangle([bx0, y + 140, bx1, y + 160], fill=(80, 120, 150))  # coursives
        for k in range(5):
            x = bx0 + 40 + k * 170; d.rectangle([x, y, x + 110, y + 120], fill=(30, 40, 70))
    d.rectangle([bx0 - 50, by + 60, bx0, wy], fill=(70, 110, 140))
    for k in range(9): d.line([(bx0 - 50, by + 80 + k * 70), (bx0, by + 60 + k * 70)], fill=(40, 70, 100), width=6)  # escalier
    d.line([(bx1 - 30, by - 200), (bx1 - 30, by)], fill=(40, 60, 80), width=8)  # échelle vers le toit
    for k in range(8): d.line([(bx1 - 50, by - 190 + k * 25), (bx1 - 10, by - 190 + k * 25)], fill=(40, 60, 80), width=5)
    d.rectangle([bx1 - 220, by - 60, bx1 - 120, by - 30], fill=(40, 30, 40))      # mallette sur le toit
    d.rectangle([0, wy, W, H], fill=(10, 18, 40)); d.rectangle([60, wy - 10, 600, wy + 20], fill=(70, 50, 40))  # eau + ponton
    pl = palm(700, 1)
    def draw(t):
        im = base.copy(); dd = ImageDraw.Draw(im)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        fl = 0.75 + 0.25 * math.sin(t * 9) * math.sin(t * 2.3)
        x, y = bx0 + 40, by + 60 + 220   # appartement du coin, 2e étage : lumière rouge qui vacille
        ld.rectangle([x, y, x + 110, y + 120], fill=(255, 60, 70, int(255 * fl)))
        ld.rectangle([bx1 - 220, by - 60, bx1 - 120, by - 30], outline=(255, 60, 70, 200), width=4)
        for k in range(10):
            yy = wy + 40 + k * 60; ph = t * 1.2 + k
            dd.line([(xx, yy + 6 * math.sin(xx / 60 + ph)) for xx in range(0, W + 20, 20)], fill=(30, 50, 100), width=3)
        bxp = 180 + int(10 * math.sin(t * 1.5)); byp = wy + 40 + int(6 * math.sin(t * 2))   # bateau
        dd.polygon([(bxp, byp), (bxp + 420, byp), (bxp + 360, byp + 70), (bxp + 40, byp + 70)], fill=(230, 230, 240))
        dd.rectangle([bxp + 120, byp - 70, bxp + 280, byp], fill=(200, 210, 230)); dd.rectangle([bxp + 140, byp - 55, bxp + 260, byp - 25], fill=(30, 40, 70))
        im.alpha_composite(glow(lay, 16, 1)); im.alpha_composite(pl, (W - 170, wy - 700))
        return im
    return draw

# ---------- 11. Marais la nuit : brume, yeux qui brillent, silhouette poilue qui passe, avis de recherche ----------
def build_swamp():
    base = gradient([(0, (6, 14, 18)), (0.5, (16, 40, 40)), (0.66, (40, 70, 60)), (0.67, (10, 24, 20)), (1, (6, 14, 12))]); stars(base, 60, 600)
    d = ImageDraw.Draw(base); gy = int(H * 0.67)
    d.ellipse([W - 330, 220, W - 150, 400], fill=(230, 240, 210))
    for k in range(7):  # cyprès
        x = k * 170 - 40; d.rectangle([x + 60, gy - 700, x + 95, gy + 30], fill=(14, 28, 22))
        for j in range(6): d.line([(x + 78, gy - 650 + j * 90), (x + 78 + (-1) ** j * 120, gy - 600 + j * 90)], fill=(14, 28, 22), width=10)
        for j in range(5): d.line([(x + 60 + j * 10, gy - 600 + j * 70), (x + 50 + j * 10, gy - 420 + j * 70)], fill=(40, 70, 55), width=4)  # mousse
    d.rectangle([0, gy, W, H], fill=(12, 30, 26))
    fx, fy = W - 330, gy - 240   # avis de recherche cloué sur un arbre
    d.rectangle([fx, fy, fx + 220, fy + 290], fill=(230, 215, 170)); d.rectangle([fx + 30, fy + 70, fx + 190, fy + 210], fill=(60, 50, 40))
    d.ellipse([fx + 80, fy + 90, fx + 140, fy + 150], fill=(20, 16, 12)); d.rectangle([fx + 70, fy + 140, fx + 150, fy + 205], fill=(20, 16, 12))
    d.text((fx + 30, fy + 15), "HAVE YOU", font=_font(34), fill=(120, 30, 30)); d.text((fx + 50, fy + 225), "SEEN ME?", font=_font(34), fill=(120, 30, 30))
    def draw(t):
        im = base.copy()
        c = (t % 6.0) / 6.0   # la créature traverse au fond toutes les 6 s
        if 0.15 < c < 0.65:
            x = int(-200 + (W + 400) * (c - 0.15) / 0.5); y = gy - 60 + int(10 * abs(math.sin(t * 8)))
            sd = ImageDraw.Draw(im)
            sd.ellipse([x - 55, y - 300, x + 55, y - 190], fill=(24, 34, 22)); sd.rounded_rectangle([x - 80, y - 210, x + 80, y + 10], radius=50, fill=(24, 34, 22))
            sd.line([(x - 70, y - 150), (x - 110 + 30 * math.sin(t * 8), y - 20)], fill=(24, 34, 22), width=36)
            sd.line([(x + 70, y - 150), (x + 110 - 30 * math.sin(t * 8), y - 20)], fill=(24, 34, 22), width=36)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        if (t % 4.0) > 0.25:  # deux yeux qui clignent dans le noir
            ex, ey = 260, gy - 130
            for o in (0, 46): ld.ellipse([ex + o, ey, ex + o + 22, ey + 14], fill=(255, 210, 60, 255))
        im.alpha_composite(glow(lay, 10, 2))
        fog = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fog)
        for k in range(6):
            x = int((t * (20 + k * 6) + k * 260) % (W + 600)) - 300; y = gy - 80 + k * 60
            fd.ellipse([x, y, x + 600, y + 120], fill=(180, 210, 200, 40))
        im.alpha_composite(fog.filter(ImageFilter.GaussianBlur(30)))
        return im
    return draw

SCENES = {"portal": build_portal, "desert": build_desert, "suburb": build_suburb, "ocean": build_ocean, "tower": build_tower, "club": build_club, "garage": build_garage, "realdog": build_realdog, "ufo": build_ufo, "dexter": build_dexter, "swamp": build_swamp}
