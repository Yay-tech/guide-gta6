"""Vice City Times : Shorts avec voix off (ElevenLabs).
Les pauses de la voix découpent les étapes ; les sous-titres suivent la voix mot par mot ;
la musique baisse automatiquement quand la voix parle ; l'accroche est entièrement visible dès la 1re image.
Usage : python3 vct_voice.py DOSSIER_SORTIE nom_du_short chemin_voix.mp3"""
import os, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import vct_v3 as V, vct_audio as A
from vct_scenes import SCENES

def load_voice(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(A.SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(float) / 32768

def speech_intervals(v, thr_db=-35, min_sil=0.18):
    win = int(0.02 * A.SR); n = len(v) // win
    rms = np.sqrt(np.mean(v[: n * win].reshape(n, win) ** 2, axis=1) + 1e-12); loud = 20 * np.log10(rms) > thr_db
    ints, start, sil = [], None, 0
    for i, on in enumerate(loud):
        t = i * win / A.SR
        if on:
            if start is None: start = t
            sil = 0
        elif start is not None:
            sil += win / A.SR
            if sil >= min_sil: ints.append((start, t - sil + win / A.SR)); start, sil = None, 0
    if start is not None: ints.append((start, n * win / A.SR))
    return ints

def word_times(text, s0, s1, speech):
    """Répartit les mots d'une étape sur les plages de parole entre s0 et s1, au prorata du nombre de lettres."""
    words = text.split(); parts = [(max(a, s0), min(b, s1)) for a, b in speech if b > s0 and a < s1]
    total = sum(b - a for a, b in parts) or (s1 - s0); parts = parts or [(s0, s1)]
    weights = [len(re.sub(r"[^A-Za-z0-9]", "", w)) + 1 for w in words]; cum = np.cumsum([0] + weights) / sum(weights)
    def at(frac):
        acc = 0
        for a, b in parts:
            d = (b - a) / total
            if frac <= acc + d + 1e-9: return a + (frac - acc) / d * (b - a) if d else a
            acc += d
        return parts[-1][1]
    return [at(c) for c in cum[:-1]]

def mix(voice, theme, total, cuts, out):
    music, _ = A.song(theme, total); music = music[: len(music)]
    n = int(total * A.SR); v = np.zeros(n); v[: min(n, len(voice))] = voice[:n]
    v = v / (np.max(np.abs(v)) + 1e-9) * 0.95
    env = np.convolve(np.abs(v), np.ones(int(0.15 * A.SR)) / int(0.15 * A.SR), "same")
    duck = 1 - 0.75 * np.clip(env / (np.percentile(env, 90) + 1e-9), 0, 1)
    m = np.zeros(n); m[: len(music)] = music[:n]; m = m / (np.max(np.abs(m)) + 1e-9) * 0.42 * duck
    s, lead_in = A.sfx(A.THEMES[theme]["sfx"])
    for c in cuts:
        i = int((c - lead_in) * A.SR); j = min(n, i + len(s))
        if i >= 0: m[i:j] += s[: j - i] * 0.45
    out_a = np.tanh((v + m) * 1.1) * 0.9
    f = int(0.25 * A.SR); out_a[-f:] *= np.linspace(1, 0, f)
    st = (np.stack([out_a, out_a], 1) * 32767).astype(np.int16)
    with wave.open(out, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(A.SR); w.writeframes(st.tobytes())


def flamingo():
    """Mascotte de la chaîne : flamant rose néon à lunettes de soleil (création originale)."""
    im = Image.new("RGBA", (360, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P, P2 = (255, 90, 170), (255, 140, 200)
    d.line([(190, 400), (200, 545)], fill=P, width=10); d.line([(165, 400), (150, 470), (205, 470)], fill=P, width=9)  # pattes
    d.ellipse([90, 250, 300, 420], fill=P)                                                      # corps
    d.polygon([(110, 300), (40, 280), (95, 360)], fill=P2)                                    # queue
    d.chord([150, 280, 290, 390], 200, 360, fill=P2)                                          # aile
    neck = [(255 - 60 * math.sin(math.pi * u) + 10 * u, 300 - 230 * u) for u in [i / 30 for i in range(31)]]
    d.line(neck, fill=P, width=34, joint="curve")
    hx, hy = neck[-1]; d.ellipse([hx - 45, hy - 45, hx + 45, hy + 40], fill=P)                 # tête
    d.polygon([(hx + 30, hy - 5), (hx + 105, hy + 25), (hx + 30, hy + 30)], fill=(255, 240, 230)); d.polygon([(hx + 85, hy + 16), (hx + 105, hy + 25), (hx + 82, hy + 30)], fill=(20, 10, 30))
    d.rounded_rectangle([hx - 40, hy - 22, hx + 40, hy + 4], radius=10, fill=(80, 230, 255)); d.line([(hx - 40, hy - 12), (hx - 55, hy - 18)], fill=(20, 10, 30), width=6)
    g = im.filter(ImageFilter.GaussianBlur(14)); out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(im)
    return out

def render(name, look, segs, credit, voice_path, out_dir, hook_text, opts=None):
    opts = opts or {}; mascot = flamingo()
    L = V.LOOKS[look]; B = V.build_look(L); music = L.get("music", look)
    scene = SCENES[L["scene"]]() if L.get("scene") else None
    veil = B["veil"].copy(); veil.putalpha(veil.getchannel("A").point(lambda a: int(a * 0.7)))
    voice = load_voice(voice_path); vdur = len(voice) / A.SR; speech = speech_intervals(voice)
    total = vdur + 0.35; starts = [s for s, _, _ in segs]; ends = starts[1:] + [total]
    timings = [word_times(txt, s0, s1, speech) for (s0, _, txt), s1 in zip(segs, ends)]
    beat = 60 / A.THEMES[music]["bpm"]
    wav = os.path.join(out_dir, name + ".wav"); mix(voice, music, total, starts[1:], wav)
    mp4 = os.path.join(out_dir, name + ".mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{V.W}x{V.H}", "-r", str(V.FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                          "-shortest", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    for fr in range(int(total * V.FPS)):
        t = fr / V.FPS; i = max(j for j, s in enumerate(starts) if s <= t + 1e-9); st = t - starts[i]
        _, kicker, text = segs[i]
        if scene: im = scene(t); im.alpha_composite(veil)
        else: im = V.background(L, B, t)
        layer = Image.new("RGBA", (V.W, V.H), (0, 0, 0, 0))
        if i == 0:  # accroche courte, entière dès la 1re image
            V.captions(L, layer, hook_text, 99, 170)
        else:
            shown = sum(1 for wt in timings[i] if wt <= t + 0.05)
            V.captions(L, layer, text, max(shown, 1), 116)
        im.alpha_composite(layer)
        if kicker: V.sticker(L, im, kicker, st)
        d = ImageDraw.Draw(im); n = len(segs); gw = (V.W - 120 - (n - 1) * 10) / n
        for j in range(n):
            x0 = 60 + j * (gw + 10); d.rounded_rectangle([x0, 60, x0 + gw, 70], radius=5, fill=(255, 255, 255, 80))
            pr = 1 if j < i else ((t - starts[i]) / (ends[i] - starts[i]) if j == i else 0)
            if pr > 0: d.rounded_rectangle([x0, 60, x0 + gw * min(pr, 1), 70], radius=5, fill=V.WHITE)
        d.text((60, 90), "Vice City Times", font=V.F(V.SCRIPT, 62), fill=V.WHITE)
        if opts.get("num"):
            lab = f"SECRET #{opts['num']:02d}"; tw = d.textlength(lab, font=V.F(V.ANTON, 48))
            d.rounded_rectangle([V.W - 90 - tw, 92, V.W - 50, 160], radius=16, fill=L["accent"]); d.text((V.W - 70 - tw, 96), lab, font=V.F(V.ANTON, 48), fill=L["accent_ink"])
        if i == n - 1 and opts.get("num"):
            k = min(1, st / 0.35); ease = 1 - (1 - k) ** 3
            im.alpha_composite(mascot, (V.W - 360, int(V.H - 560 * ease + 8 * math.sin(t * 5)) - 10))
        pill = Image.new("RGBA", (V.W, V.H), (0, 0, 0, 0)); ImageDraw.Draw(pill).rounded_rectangle([40, 1335, 760, 1450], radius=24, fill=(14, 4, 26, 190)); im.alpha_composite(pill)
        d = ImageDraw.Draw(im); d.text((62, 1345), V.HANDLE, font=V.F(V.POPB, 40), fill=V.WHITE); d.text((62, 1397), credit, font=V.F(V.POP, 27), fill=(255, 225, 240))
        rgb = im.convert("RGB")
        bp = (t % beat) / beat; punch = 0.025 * max(0, 1 - bp / 0.25) if (music != "mystery" and int(t / beat) % 2 == 0) else 0
        if i == 0 and t < 0.25: punch = 0.08 * (1 - t / 0.25)  # petit zoom d'entrée
        if punch > 0.001:
            z = 1 + punch; big = rgb.resize((int(V.W * z), int(V.H * z)), Image.BILINEAR); ox, oy = (big.width - V.W) // 2, (big.height - V.H) // 2
            rgb = big.crop((ox, oy, ox + V.W, oy + V.H))
        if i > 0: rgb = V.transition(L, rgb, st)
        p.stdin.write(rgb.tobytes())
    p.stdin.close(); p.wait(); os.remove(wav); return total

# Étapes calées sur les pauses de la voix : (début en s, étiquette, texte dit)
SHORTS = {
 "vct5-01-portal-voice": ("portal", "SECRET *PORTAL* TO *VICE CITY*", [
   (0.0, None, "GTA 6 HAS A SECRET PORTAL TO THE ORIGINAL VICE CITY."),
   (3.8, "STEP 1", "GO TO THE *BADGER RADIO TOWER* ON KEY LENTO."),
   (6.8, "STEP 2", "A *MALIBU CLUB* LOGO APPEARS ON A TV."),
   (9.5, "STEP 3", "NOW FIND *TWELVE POWER SUBSTATIONS* AND FLIP THEIR SWITCHES IN ORDER."),
   (13.5, "THE CODE", "THEIR LETTERS SPELL A CLASSIC VICE CITY CHEAT: *LIFE IS PASSING ME BY*"),
   (18.3, "THE REWARD", "YOUR REWARD? A TRIP TO *2002 VICE CITY*, PLUS *TOMMY'S SHIRT AND BIKE*."),
   (23.6, None, "*FOLLOW* FOR MORE.")], "Found by Memeio · via Forbes / Dot Esports"),
 "vct5-02-house-voice": ("suburb", "GTA 6 WAS HIDDEN IN *2021*", [
   (0.0, None, "ROCKSTAR SHOWED US GTA 6 IN 2021, AND NOBODY NOTICED."),
   (4.55, "2021", "THAT YEAR, A *PHOTO OF A HOUSE* WAS ADDED TO THE *SAN ANDREAS* REMASTER."),
   (8.8, "THE THEORY", "FANS CALLED IT A *SECRET FIRST LOOK* AT GTA 6."),
   (12.25, "NOW", "NOW PLAYERS FOUND THE *EXACT SAME HOUSE* IN GTA 6, IN *BELVILLE*."),
   (17.0, "BONUS", "AND ITS GARAGE HIDES A *CONSPIRACY* EASTER EGG."),
   (20.1, None, "*FOLLOW* FOR MORE HIDDEN DETAILS.")], "Found by the GTA Wiki mapping project · via VGC / Dexerto"),
 "vct6-01-cooldog": ("ocean", "A *DOG* WILL SAVE YOUR LIFE", [
   (0.0, None, "IN GTA 6, A DOG ON A JET SKI CAN SAVE YOUR LIFE."),
   (4.0, "STEP 1", "SWIM FAR OUT IN *GAMBIT BAY*, WITH NO BOAT AROUND."),
   (7.3, "STEP 2", "WAIT ABOUT *FIVE MINUTES*, AND LISTEN FOR *BARKING*."),
   (10.35, "COOL DOG", "COOL DOG SHOWS UP, WITH *GOGGLES* AND A *LIFE JACKET*."),
   (13.5, "STEP 3", "CLIMB ON, AND *DON'T JUMP OFF* AT THE BEACH."),
   (16.3, "SECRET", "HE TAKES YOU TO A *SECRET ISLAND* FULL OF DOGS."),
   (19.25, "REWARD", "THROW HIM A BALL, AND HE DIGS UP *$1,200*."),
   (22.65, None, "*FOLLOW* FOR MORE.")], "Via Insider Gaming / Gfinity / Windows Central"),
 "vct6-02-realegg": ("tower", "A *REAL* EASTER *EGG*", [
   (0.0, None, "ROCKSTAR HID A REAL EASTER EGG IN GTA 6. LITERALLY, AN EGG."),
   (4.94, "STEP 1", "FIND THE GIANT *RADIO TOWER* IN *SOUTH VICE-DALE COUNTY*."),
   (8.41, "STEP 2", "CLIMB ALL THE WAY UP. IT TAKES ABOUT *SIX MINUTES*."),
   (11.58, "THE NEST", "AT THE TOP, THERE'S A *NEST* FULL OF *COLORED EGGS*."),
   (14.6, "STEP 3", "GRAB ONE, AND *THROW IT* OFF THE TOWER."),
   (16.77, "CUTSCENE", "A *SECRET CUTSCENE* SHOWS WHERE IT LANDS."),
   (19.27, "SPLAT", "RIGHT ON A *CAR'S WINDSHIELD*."),
   (21.04, "2002", "THE ORIGINAL VICE CITY ALSO HID AN EGG, ON A *ROOFTOP HELIPAD*."),
   (25.1, None, "*FOLLOW* FOR MORE.")], "Found by xGarbett · via IBTimes / Games.gg"),
 # Nouveau format : série numérotée, bonus à la fin, teaser du prochain épisode, mascotte
 "vct7-08-paulwalker": ("garage", "PAUL WALKER'S CAR IS IN *GTA 6*", [
   (0.0, None, "ROCKSTAR HID PAUL WALKER'S CAR IN GTA 6."),
   (3.49, "THE CAR", "THE *GREEN TUNER* FROM THE FIRST *FAST AND FURIOUS*."),
   (6.28, "STEP 1", "DRIVE TO *VESPUCCI ISLAND*, IN VICE CITY."),
   (8.67, "STEP 2", "FIND THE *VILLA*, AND BREAK INTO THE *GARAGE*."),
   (11.04, "FOUND IT", "THERE IT IS. *BRIGHT GREEN*, WITH *NEON UNDERGLOW*."),
   (14.5, "STEP 3", "STEAL IT, AND *REGISTER IT* AS YOURS."),
   (16.83, "BONUS", "BUT FIRST, *OPEN THE TRUNK*."),
   (18.52, "WAIT...", "A *SNAKE* JUMPS OUT. BECAUSE IN ENGLAND, A TRUNK IS A *BOOT*."),
   (22.53, "TOY STORY", "*THERE'S A SNAKE IN MY BOOT!* TOY STORY."),
   (25.32, "TOMORROW", "TOMORROW: A DOG THAT RIDES A JET SKI *IN REAL LIFE*.")], "Via Games.gg / Gfinity / Insider Gaming", {"num": 8}),
 "vct7-09-realdog": ("realdog", "COOL DOG IS *REAL*?", [
   (0.0, None, "THE JET SKI DOG FROM GTA 6 HAS A REAL-LIFE TWIN."),
   (3.8, "FLORIDA", "IN FLORIDA, A MAN *FILMED A DOG* RIDING A JET SKI."),
   (7.39, "HIS WORDS", "HE SAID HE THOUGHT HE WAS *HALLUCINATING*."),
   (9.56, "SINCE 2024", "THE VIDEOS GO BACK TO *2024*. THE DOG EVEN MADE THE *LOCAL NEWS*."),
   (14.17, "IN GTA 6", "IN GTA 6, A DOG ON A JET SKI *SAVES YOU AT SEA*."),
   (18.17, "COPY?", "DID ROCKSTAR COPY HIM? *THEY NEVER SAID*."),
   (20.97, "LEONIDA", "BUT LEONIDA IS FULL OF *REAL FLORIDA STORIES*."),
   (24.3, "NEXT", "FOLLOW FOR *SECRET #10*.")], "Story via Miami New Times (video: Aldo Hafez) · illustration", {"num": 9}),
 "vct8-10-ufo": ("ufo", "AN *ALIEN* QUEST NOBODY FINISHES", [
   (0.0, None, "GTA 6 HIDES AN ALIEN QUEST, AND ALMOST NOBODY FINISHES IT."),
   (4.62, "STEP 1", "GO TO *KELLY COUNTY* AT *2 AM*, NEAR THE *STARLET MOTEL*."),
   (8.32, "STEP 2", "FIND A CAR WITH *FLICKERING LIGHTS* ON THE SIDE OF THE ROAD."),
   (11.3, "STEP 3", "FOLLOW THE *SCATTERED CLOTHES*, AND A *UFO* BEAMS YOU UP."),
   (14.8, "WAIT...", "YOU WAKE UP. YOU'VE BEEN *MISSING FOR DAYS*."),
   (17.61, "THE CODE", "REMEMBER THIS CODE: *2314*."),
   (20.7, "STEP 4", "IT OPENS A *SECRET BASE* IN *MARIANA COUNTY*."),
   (23.3, "REWARD", "RESCUE THE ALIEN, AND YOUR *HEALTH, STAMINA AND FOCUS* GET A *PERMANENT BOOST*."),
   (28.04, "TOMORROW", "TOMORROW: *DEXTER'S APARTMENT* IS IN GTA 6.")], "Via VGC / Dexerto / Beebom", {"num": 10}),
 "vct8-11-dexter": ("dexter", "A TV *SERIAL KILLER* LIVES HERE", [
   (0.0, None, "A TV SERIAL KILLER LIVES IN GTA 6."),
   (3.2, "STEP 1", "GO TO *WASHINGTON ISLAND*, IN VICE CITY."),
   (5.76, "STEP 2", "FIND THE LIGHT-BLUE BUILDING CALLED *TRINITY APARTMENTS*."),
   (8.93, "FOUND IT", "SECOND FLOOR, THE *CORNER UNIT*. THAT'S *DEXTER MORGAN'S* APARTMENT."),
   (12.91, "STEP 3", "NOW CLIMB THE *LADDER* AT THE BACK, UP TO THE *ROOF*."),
   (15.75, "THE ROOF", "HIS *KILL KIT* IS WAITING THERE."),
   (17.57, "BONUS", "AND HIS *BOAT* IS AT THE DOCK."),
   (19.51, "THE ACTOR", "THE ACTOR WHO PLAYS DEXTER SAID *NOBODY ASKED HIM*. BUT IT *FELT GOOD*."),
   (23.65, "TOMORROW", "TOMORROW: *BIGFOOT* IS HIDING IN LEONIDA.")], "Via Dexerto / Insider Gaming / GTABoom", {"num": 11}),
 "vct8-12-bigfoot": ("swamp", "*BIGFOOT* IS REAL IN GTA 6", [
   (0.0, None, "BIGFOOT IS REAL IN GTA 6. HERE, THEY CALL HIM THE SKUNK APE."),
   (4.69, "STEP 1", "LOOK FOR THE *FLYERS* AROUND *KEY LENTO* AND *HAMLET*."),
   (7.5, "STEP 2", "THEN GO TO THE *SWAMP* SOUTH OF *COTTONMOUTH LAKE*."),
   (10.31, "STEP 3", "LISTEN FOR *GROWLS*, AND USE *FOCUS MODE* TO TRACK HIM."),
   (13.41, "CAREFUL", "GET TOO CLOSE, AND YOU *BLACK OUT*."),
   (15.64, "KIRK", "LATER, A MAN NAMED *KIRK* ASKS FOR YOUR HELP TO *HUNT HIM*."),
   (18.98, "REWARD", "FINISH HIS MISSIONS FOR A *CASH REWARD*."),
   (21.16, "NEXT", "FOLLOW FOR *SECRET NUMBER 13*.")], "Via PowerPyx / Gfinity / Dexerto", {"num": 12}),
}

if __name__ == "__main__":
    if sys.argv[1] == "pauses":
        sp = speech_intervals(load_voice(sys.argv[2])); print([(round(a, 2), round(b, 2)) for a, b in sp]); sys.exit()
    out, nm, vp = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True)
    look, hook, segs, credit, *rest = SHORTS[nm]
    print("ok", nm, round(render(nm, look, segs, credit, vp, out, hook, rest[0] if rest else None), 1), "s", flush=True)
