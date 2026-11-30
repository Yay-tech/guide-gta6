"""Vice City Times : montage « explosif » (style MrBeast) pour les Shorts avec voix off.
1 à 3 mots géants à la fois qui claquent à l'écran, zooms et secousses, flashs, éclats BD derrière les mots clés,
« boom » graves à chaque étape, petits pops sur les mots, musique plus présente, volume final normalisé à -14 LUFS.
Usage : python3 vct_boom.py DOSSIER_SORTIE nom_du_short chemin_voix.mp3"""
import math, os, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageChops, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import vct_v3 as V, vct_audio as A
from vct_voice import load_voice, speech_intervals, word_times, flamingo, SHORTS
from vct_scenes import SCENES

W, H, FPS = V.W, V.H, V.FPS
YEL = (255, 222, 40)

# ---------- son ----------
def boom():
    n = int(0.7 * A.SR); x = np.arange(n) / A.SR
    f = 38 + 90 * np.exp(-x * 18)                                   # chute de hauteur : impact grave
    s = np.sin(2 * np.pi * np.cumsum(f) / A.SR) * np.exp(-x * 5.5)
    nz = A.lp(np.random.default_rng(3).standard_normal(n), 1800) * np.exp(-x * 30) * 0.35
    return np.tanh((s + nz) * 1.6) * 0.75

def whoosh():
    n = int(0.32 * A.SR); x = np.arange(n) / A.SR; nz = np.random.default_rng(5).standard_normal(n)
    out = np.zeros(n)
    for k in range(8):
        a, b = int(k * n / 8), int((k + 1) * n / 8); c = 300 + 1800 * (k / 8)
        out[a:b] = A.bp(nz, c, c * 1.7)[a:b]
    return A.lp(out, 3500) * np.sin(np.pi * x / x[-1]) ** 2 * 0.5

def pop():
    n = int(0.09 * A.SR); x = np.arange(n) / A.SR; f = 700 * np.exp(-x * 30) + 220
    return np.sin(2 * np.pi * np.cumsum(f) / A.SR) * np.exp(-x * 40) * 0.28

def mix(voice, theme, total, seg_starts, chunk_starts, out):
    n = int(total * A.SR)
    music, _ = A.song(theme, total); m = np.zeros(n); m[: min(n, len(music))] = music[:n]
    v = np.zeros(n); v[: min(n, len(voice))] = voice[:n]; v = v / (np.max(np.abs(v)) + 1e-9) * 0.95
    env = np.convolve(np.abs(v), np.ones(int(0.12 * A.SR)) / int(0.12 * A.SR), "same")
    duck = 1 - 0.6 * np.clip(env / (np.percentile(env, 90) + 1e-9), 0, 1)
    m = m / (np.max(np.abs(m)) + 1e-9) * 0.55 * duck
    fx = np.zeros(n + A.SR); B, Wh, P = boom(), whoosh(), pop()
    def put(sig, t, g):
        i = int(t * A.SR)
        if 0 <= i < n: fx[i: i + len(sig)] += sig[: len(fx) - i] * g
    put(B, 0.12, 0.9)                                    # intro qui claque
    for s in seg_starts[1:]: put(Wh, s - 0.28, 0.6); put(B, s, 0.7)
    for c in chunk_starts: put(P, c, 0.5)
    out_a = np.tanh((v + m + fx[:n]) * 1.15) * 0.9
    f = int(0.2 * A.SR); out_a[-f:] *= np.linspace(1, 0, f)
    tmp = out + ".raw.wav"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(A.SR); w.writeframes((np.stack([out_a, out_a], 1) * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(A.SR), out], check=True); os.remove(tmp)

# ---------- texte ----------
def chunks(text, times):
    """Découpe en paquets de 1 à 3 mots, coupés sur la ponctuation. Renvoie [(début, [(mot, surligné)])]."""
    words, hl, inside = [], [], False
    for raw in text.split():
        st = raw.startswith("*"); w = raw.replace("*", "")
        if st: inside = True
        words.append(w); hl.append(inside)
        if raw.rstrip(".,!?:").endswith("*"): inside = False
    out, cur, t0 = [], [], None
    for i, (w, h) in enumerate(zip(words, hl)):
        if not cur: t0 = times[i]
        cur.append((w, h))
        brk = re.search(r"[.,!?:]$", w) or len(cur) == 3 or (len(cur) == 2 and len(w) > 7)
        if i + 1 < len(words) and hl[i + 1] != h and len(cur) >= 1 and h: brk = True
        if brk: out.append((t0, cur)); cur = []
    if cur: out.append((t0, cur))
    return out

def text_img(words, L, size=190, maxw=W - 140):
    """Image RGBA des mots : blanc ou jaune, gros contour, ombre décalée, sur 1 ou 2 lignes."""
    f = V.F(V.ANTON, size); d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    space = d0.textlength(" ", font=f); lines, cur, wid = [], [], 0
    for w, h in words:
        tw = d0.textlength(w, font=f)
        if cur and wid + space + tw > maxw: lines.append(cur); cur, wid = [], 0
        cur.append((w, h, tw)); wid += (space if len(cur) > 1 else 0) + tw
    lines.append(cur)
    lh = int(size * 1.12); im = Image.new("RGBA", (W, lh * len(lines) + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for li, line in enumerate(lines):
        tot = sum(t for _, _, t in line) + space * (len(line) - 1); x = (W - tot) / 2; y = 20 + li * lh
        for w, h, tw in line:
            col = YEL if h else (255, 255, 255)
            d.text((x + 10, y + 12), w, font=f, fill=(10, 0, 20, 230))
            d.text((x, y), w, font=f, fill=col, stroke_width=12, stroke_fill=(10, 0, 20))
            x += tw + space
    return im

def burst(color, r=430, spikes=16, rot=0):
    im = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0)); d = ImageDraw.Draw(im); pts = []
    for k in range(spikes * 2):
        a = math.radians(rot + k * 180 / spikes); rr = r if k % 2 == 0 else r * 0.62
        pts.append((r + rr * math.cos(a), r + rr * math.sin(a)))
    d.polygon(pts, fill=color + (235,), outline=(10, 0, 20, 255)); d.line(pts + [pts[0]], fill=(10, 0, 20, 255), width=10)
    return im

def speed_lines(t, color=(255, 255, 255)):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); cx, cy = W / 2, 900
    rng = np.random.default_rng(int(t * 20))
    for _ in range(46):
        a = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(380, 600); r1 = r0 + rng.uniform(300, 900); w = rng.uniform(0.01, 0.03)
        d.polygon([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a - w), cy + r1 * math.sin(a - w)), (cx + r1 * math.cos(a + w), cy + r1 * math.sin(a + w))], fill=color + (150,))
    return im

def burst_color(L):
    a = L["accent"]
    return (255, 64, 160) if (a[0] > 200 and a[1] > 150 and a[2] < 120) else a  # jamais jaune sur jaune

# ---------- rendu ----------
def render(name, out_dir, voice_path):
    look, hook, segs, credit, *rest = SHORTS[name]; opts = rest[0] if rest else {}
    L = V.LOOKS[look]; theme = "hype"; scene = SCENES[L["scene"]]() if L.get("scene") else None; B = V.build_look(L)
    voice = load_voice(voice_path); vdur = len(voice) / A.SR; speech = speech_intervals(voice); total = vdur + 0.35
    starts = [s for s, _, _ in segs]; ends = starts[1:] + [total]
    CH = []  # (début, fin, mots, n° étape)
    for i, ((s0, _, txt), s1) in enumerate(zip(segs, ends)):
        if i == 0: continue
        cs = chunks(txt, word_times(txt.replace("*", ""), s0, s1, speech))
        for j, (c0, ws) in enumerate(cs): CH.append((s0 if j == 0 else max(c0, s0), cs[j + 1][0] if j + 1 < len(cs) else s1, ws, i))
    hook_words = []; inside = False
    for raw in hook.split():
        if raw.startswith("*"): inside = True
        hook_words.append((raw.replace("*", ""), inside))
        if raw.endswith("*"): inside = False
    hook_im = text_img(hook_words, L, 180, W - 260); mascot = flamingo()
    cache = {}
    wav = os.path.join(out_dir, name + ".wav"); mix(voice, theme, total, starts, [c[0] for c in CH], wav)
    mp4 = os.path.join(out_dir, name + ".mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    veil = Image.new("RGBA", (W, H), (0, 0, 0, 0)); vd = ImageDraw.Draw(veil)
    for y in range(500, 1350): vd.line([(0, y), (W, y)], fill=(10, 0, 24, int(120 * math.sin(math.pi * (y - 500) / 850))))
    for fr in range(int(total * FPS)):
        t = fr / FPS; i = max(j for j, s in enumerate(starts) if s <= t + 1e-9); st = t - starts[i]
        im = scene(t) if scene else V.background(L, B, t)
        zoom = 1.0 + 0.10 * min(st / max(ends[i] - starts[i], 0.1), 1)      # zoom lent continu
        shake = 0.0
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if i == 0:
            layer.alpha_composite(speed_lines(t, L["accent"]))
            b = burst(burst_color(L), 470, 14, t * 40); layer.alpha_composite(b, (W // 2 - 470, 900 - 470))
            k = min(t / 0.16, 1); s = 1.12 - 0.12 * (1 - (1 - k) ** 3) + (0.06 * math.sin(min((t - 0.16) / 0.25, 1) * math.pi) if t > 0.16 else 0)
            hi = hook_im.resize((int(hook_im.width * s), int(hook_im.height * s)), Image.BICUBIC).rotate(-3, resample=Image.BICUBIC, expand=True)
            layer.alpha_composite(hi, (W // 2 - hi.width // 2, 900 - hi.height // 2))
            if t >= 0.12: shake = 26 * max(0, 1 - (t - 0.12) / 0.35)
            zoom += 0.05 * math.sin(t * 6) ** 2
        else:
            cur = [c for c in CH if c[3] == i and c[0] <= t + 0.02]
            if cur:
                c0, c1, ws, _ = cur[-1]; ct = t - c0; key = (c0, i)
                if key not in cache: cache[key] = text_img(ws, L, 190 if len(" ".join(w for w, _ in ws)) < 16 else 160)
                ti = cache[key]; hl = any(h for _, h in ws)
                if hl:
                    b = burst(burst_color(L), 360, 12, 10 * t); s_b = min(ct / 0.12, 1)
                    b = b.resize((max(1, int(b.width * s_b)), max(1, int(b.height * s_b)))); layer.alpha_composite(b, (W // 2 - b.width // 2, 900 - b.height // 2))
                k = min(ct / 0.14, 1); s = 0.6 + 0.4 * (1 - (1 - k) ** 3) + 0.12 * math.sin(min(ct / 0.22, 1) * math.pi)
                rot = ((hash(key) % 7) - 3) * 1.2
                tz = ti.resize((int(ti.width * s), int(ti.height * s)), Image.BICUBIC).rotate(rot, resample=Image.BICUBIC, expand=True)
                layer.alpha_composite(tz, (W // 2 - tz.width // 2, 900 - tz.height // 2))
                zoom += 0.05 * max(0, 1 - ct / 0.15)
                if hl: shake = max(shake, 10 * max(0, 1 - ct / 0.2))
            if st < 0.3: shake = max(shake, 22 * (1 - st / 0.3))
            if segs[i][1]: V.sticker(L, layer, segs[i][1], st)
        im.alpha_composite(veil); im.alpha_composite(layer)
        if i == len(segs) - 1:
            k = min(st / 0.35, 1); im.alpha_composite(mascot, (W - 360, int(H - 560 * (1 - (1 - k) ** 3) + 8 * math.sin(t * 5)) - 10))
        d = ImageDraw.Draw(im); n = len(segs); gw = (W - 120 - (n - 1) * 10) / n
        for j in range(n):
            x0 = 60 + j * (gw + 10); d.rounded_rectangle([x0, 60, x0 + gw, 72], radius=6, fill=(255, 255, 255, 90))
            pr = 1 if j < i else ((t - starts[i]) / (ends[i] - starts[i]) if j == i else 0)
            if pr > 0: d.rounded_rectangle([x0, 60, x0 + gw * min(pr, 1), 72], radius=6, fill=YEL)
        d.text((60, 90), "Vice City Times", font=V.F(V.SCRIPT, 62), fill=(255, 255, 255))
        if opts.get("num"):
            lab = f"SECRET #{opts['num']:02d}"; tw = d.textlength(lab, font=V.F(V.ANTON, 48))
            d.rounded_rectangle([W - 90 - tw, 92, W - 50, 160], radius=16, fill=L["accent"]); d.text((W - 70 - tw, 96), lab, font=V.F(V.ANTON, 48), fill=L["accent_ink"])
        pill = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(pill).rounded_rectangle([40, 1500, 760, 1600], radius=22, fill=(14, 4, 26, 190)); im.alpha_composite(pill)
        d = ImageDraw.Draw(im); d.text((62, 1506), V.HANDLE, font=V.F(V.POPB, 38), fill=(255, 255, 255)); d.text((62, 1556), credit, font=V.F(V.POP, 25), fill=(255, 225, 240))
        rgb = im.convert("RGB")
        # caméra : zoom + secousse
        sx = int(shake * math.sin(t * 91)); sy = int(shake * math.cos(t * 77))
        if zoom > 1.001 or shake > 0.5:
            big = rgb.resize((int(W * zoom), int(H * zoom)), Image.BILINEAR); ox, oy = (big.width - W) // 2 + sx, (big.height - H) // 2 + sy
            ox = max(0, min(ox, big.width - W)); oy = max(0, min(oy, big.height - H)); rgb = big.crop((ox, oy, ox + W, oy + H))
        # flash blanc + décalage RGB à chaque étape
        fl = 0.85 * max(0, 1 - (t - 0.12) / 0.1) if (i == 0 and t >= 0.12) else (0.6 * max(0, 1 - st / 0.09) if i > 0 else 0)
        if (i > 0 and st < 0.1) or (i == 0 and 0.12 <= t < 0.22):
            r, g, b = rgb.split(); o = 16; rgb = Image.merge("RGB", (ImageChops.offset(r, o, 0), g, ImageChops.offset(b, -o, 0)))
        if fl > 0.01: rgb = Image.blend(rgb, Image.new("RGB", (W, H), (255, 255, 255)), fl)
        p.stdin.write(rgb.tobytes())
    p.stdin.close(); p.wait(); os.remove(wav); return total

if __name__ == "__main__":
    out, nm, vp = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True)
    print("ok", nm, round(render(nm, out, vp), 1), "s", flush=True)
