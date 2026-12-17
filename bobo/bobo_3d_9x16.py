"""Bobo and the Rainbow - versi 3D / full-frame, 9:16, 60 detik.

Efek "3D" dibuat dengan teknik 2.5D yang ringan di CPU:
- Parallax 4 lapisan (gunung, pohon, semak, tanah) yang bergerak dengan kecepatan berbeda
- Kamera mengikuti Bobo (Bobo tetap di tengah layar, dunia yang bergerak)
- Tanah dengan perspektif (rumput mengecil ke arah cakrawala)
- Bayangan Bobo yang mengecil saat melompat, plus efek highlight pada tubuhnya
- Hujan dengan kedalaman (tetesan dekat lebih besar dan lebih cepat)
- Full-frame: tidak ada kotak putih, teks berada di pita gelap transparan
"""
import math, random, textwrap, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/tmp/claude-0/-home-claude/e5ffe54e-afa6-5275-8cc7-b92b78735974/scratchpad"
W, H = 360, 640
FPS = 12
HORIZON = int(H * 0.60)
GROUND_BUNNY_Y = int(H * 0.80)
BUNNY_X = W // 2
OUT_MP4 = os.path.join(OUT_DIR, "bobo_3d_9x16.mp4")
OUT_BOARD = os.path.join(OUT_DIR, "storyboard_bobo_3d_9x16.png")

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
try:
    FONT = ImageFont.truetype(FONT_PATH, 16)
    FONT_LABEL = ImageFont.truetype(FONT_PATH, 13)
except OSError:
    FONT = ImageFont.load_default()
    FONT_LABEL = FONT

# Palet langit (atas, bawah)
PAL = {
    "day": ((120, 200, 240), (205, 240, 250)),
    "rain": ((100, 116, 132), (170, 186, 198)),
    "rainbow": ((150, 200, 245), (222, 240, 255)),
    "evening": ((255, 140, 105), (255, 214, 160)),
}
GRASS = {"day": (110, 185, 100), "rain": (88, 146, 84), "rainbow": (118, 190, 106), "evening": (150, 180, 96)}
MOUNT = {"day": (140, 178, 205), "rain": (98, 118, 130), "rainbow": (150, 186, 214), "evening": (196, 140, 150)}

# 20 adegan x 3 detik = 60 detik
SCENES = [
    {"pal": "day", "cuaca": "cerah", "dur": 3, "bx0": 0, "bx1": 0, "mood": "senang", "lompat": "kecil",
     "teks": "In a green forest lived a little bunny named Bobo."},
    {"pal": "day", "cuaca": "cerah", "dur": 3, "bx0": 0, "bx1": 120, "mood": "senang", "lompat": "jalan",
     "teks": "Every morning, Bobo hopped around looking for carrots."},
    {"pal": "day", "cuaca": "cerah", "dur": 3, "bx0": 120, "bx1": 190, "mood": "senang", "lompat": "jalan",
     "teks": "One day, he wanted to go to the big tree to play."},
    {"pal": "day", "cuaca": "cerah", "dur": 3, "bx0": 190, "bx1": 190, "mood": "senang", "lompat": "tinggi",
     "teks": "He jumped up and down, so excited to play!"},
    {"pal": "rain", "cuaca": "hujan", "dur": 3, "bx0": 190, "bx1": 190, "mood": "senang", "lompat": "kecil",
     "teks": "Dark clouds came, and then the rain began to fall."},
    {"pal": "rain", "cuaca": "hujan", "dur": 3, "bx0": 190, "bx1": 190, "mood": "sedih", "lompat": "pelan",
     "teks": "Bobo was sad because he could not play outside."},
    {"pal": "rain", "cuaca": "hujan", "dur": 3, "bx0": 190, "bx1": 130, "mood": "sedih", "lompat": "jalan",
     "teks": "He hurried under a big leaf to stay dry."},
    {"pal": "rain", "cuaca": "hujan", "dur": 3, "bx0": 130, "bx1": 130, "mood": "sedih", "lompat": "pelan",
     "teks": "He sat and waited, feeling lonely."},
    {"pal": "rain", "cuaca": "hujan", "dur": 3, "bx0": 130, "bx1": 130, "mood": "sedih", "lompat": "pelan",
     "teks": "The rain kept falling. Drip, drop, drip, drop."},
    {"pal": "rain", "cuaca": "hujan", "dur": 3, "bx0": 130, "bx1": 130, "mood": "sedih", "lompat": "pelan",
     "teks": "Bobo wished the rain would stop soon."},
    {"pal": "rainbow", "cuaca": "pelangi", "dur": 3, "bx0": 130, "bx1": 130, "mood": "senang", "lompat": "tinggi",
     "teks": "Then the rain stopped and a beautiful rainbow appeared!"},
    {"pal": "rainbow", "cuaca": "pelangi", "dur": 3, "bx0": 130, "bx1": 130, "mood": "senang", "lompat": "tinggi",
     "teks": "Bobo jumped with joy and called all his friends."},
    {"pal": "rainbow", "cuaca": "pelangi", "dur": 3, "bx0": 130, "bx1": 130, "mood": "senang", "lompat": "tinggi",
     "teks": "The rainbow shone in every color."},
    {"pal": "day", "cuaca": "cerah", "dur": 3, "bx0": 130, "bx1": -60, "mood": "senang", "lompat": "jalan",
     "teks": "The forest was bright and warm again."},
    {"pal": "day", "cuaca": "cerah", "dur": 3, "bx0": -60, "bx1": 80, "mood": "senang", "lompat": "jalan",
     "teks": "Bobo hopped along the path toward the tree."},
    {"pal": "day", "cuaca": "cerah", "dur": 3, "bx0": 80, "bx1": 80, "mood": "senang", "lompat": "tinggi",
     "teks": "He played under the tree with a big smile."},
    {"pal": "evening", "cuaca": "cerah", "dur": 3, "bx0": 80, "bx1": 180, "mood": "senang", "lompat": "jalan",
     "teks": "Then the sun began to set, and the sky turned orange."},
    {"pal": "evening", "cuaca": "cerah", "dur": 3, "bx0": 180, "bx1": 260, "mood": "senang", "lompat": "jalan",
     "teks": "It was time to go home. Bobo walked slowly."},
    {"pal": "evening", "cuaca": "cerah", "dur": 3, "bx0": 260, "bx1": 260, "mood": "senang", "lompat": "kecil",
     "teks": "Bobo hopped happily all the way home."},
    {"pal": "evening", "cuaca": "cerah", "dur": 3, "bx0": 260, "bx1": 260, "mood": "senang", "lompat": "kecil",
     "teks": "Bobo went home smiling. The end!"},
]

# Kamera: posisi dunia di awal tiap adegan (Bobo tetap di tengah layar)
CAM_START = []
_c = 0
for _sc in SCENES:
    CAM_START.append(_c)
    _c += _sc["bx1"] - _sc["bx0"]


def smooth(t):
    return t * t * (3 - 2 * t)


def make_background(pal):
    top, bot = PAL[pal]
    arr = np.zeros((H, W, 3), dtype=np.float32)
    k = np.linspace(0, 1, H)[:, None]
    for c in range(3):
        arr[:, :, c] = (top[c] * (1 - k) + bot[c] * k)
    return Image.fromarray(arr.astype(np.uint8))


BG_CACHE = {p: make_background(p) for p in PAL}

# Vignette (gelap di tepi layar) - dibuat sekali
_yy, _xx = np.mgrid[0:H, 0:W]
_d = np.sqrt(((_xx - W / 2) / (W / 2)) ** 2 + ((_yy - H / 2) / (H / 2)) ** 2)
VIGNETTE = Image.fromarray((np.clip((_d - 0.75) * 180, 0, 110)).astype(np.uint8)).convert("L")
VIG_LAYER = Image.new("RGBA", (W, H), (0, 0, 0, 0))
VIG_LAYER.putalpha(VIGNETTE)

# Objek dunia (tetap). x dalam satuan "periode" tiap lapisan.
rng = random.Random(11)
MOUNTAINS = [(rng.uniform(0, 480), rng.uniform(40, 95), rng.uniform(60, 110)) for _ in range(6)]
TREES = [(rng.uniform(0, 200), rng.uniform(46, 80)) for _ in range(7)]
BUSHES = [(rng.uniform(0, 120), rng.uniform(22, 36)) for _ in range(6)]


def draw_layer_repeat(draw, period, factor, cam, x_world, draw_fn):
    """Gambar objek periodik dengan parallax."""
    offset = (cam * factor) % period
    for k in (-1, 0, 1, 2):
        sx = x_world - offset + k * period
        if -150 < sx < W + 150:
            draw_fn(sx)


def draw_mountains(d, cam, pal):
    col = MOUNT[pal]
    for mx, mh, mw in MOUNTAINS:
        def f(sx, mh=mh, mw=mw):
            base = HORIZON + 4
            d.polygon([(sx - mw, base), (sx, base - mh), (sx + mw, base)], fill=col)
            d.polygon([(sx, base - mh), (sx + mw * 0.35, base - mh * 0.55), (sx - mw * 0.2, base - mh * 0.5)],
                      fill=tuple(min(255, c + 22) for c in col))
        draw_layer_repeat(d, 480, 0.15, cam, mx, f)


def draw_trees(d, cam, pal):
    trunk = (110, 80, 62)
    canopy = {"day": (60, 140, 70), "rain": (50, 95, 60), "rainbow": (70, 150, 80), "evening": (120, 120, 70)}[pal]
    for tx, th in TREES:
        def f(sx, th=th):
            base = HORIZON + 12
            d.rectangle([sx - 4, base - th * 0.5, sx + 4, base], fill=trunk)
            d.ellipse([sx - th * 0.45, base - th, sx + th * 0.45, base - th * 0.35], fill=canopy)
        draw_layer_repeat(d, 200, 0.40, cam, tx, f)


def draw_bushes(d, cam, pal):
    col = tuple(max(0, c - 10) for c in GRASS[pal])
    for bx_, br in BUSHES:
        def f(sx, br=br):
            y = HORIZON + 40
            d.ellipse([sx - br, y - br * 0.8, sx + br, y + br * 0.5], fill=col)
            d.ellipse([sx - br * 0.6, y - br * 1.1, sx + br * 0.4, y], fill=tuple(min(255, c + 12) for c in col))
        draw_layer_repeat(d, 120, 0.75, cam, bx_, f)


def draw_ground(d, cam, pal):
    base = GRASS[pal]
    d.rectangle([0, HORIZON, W, H], fill=base)
    # Pita rumput bergelombang + tuft yang mengecil ke cakrawala (perspektif)
    for y in range(HORIZON, H, 6):
        s = (y - HORIZON + 8) / (H - HORIZON + 8)
        spacing = 14 + 70 * s
        shade = tuple(max(0, c - int(18 * (1 - s))) for c in base)
        off = (cam * (0.3 + 1.6 * s)) % spacing
        x = -spacing + off
        while x < W + spacing:
            d.line([(x, y), (x - 3 * s - 1, y + 3 * s + 1)], fill=shade, width=1 + int(s > 0.6))
            x += spacing
    # Jalan tanah di tengah (lebih cepat dari parallax lain)
    path_col = (200, 170, 120) if pal != "rain" else (150, 130, 100)
    for y in range(HORIZON + 30, H, 4):
        s = (y - HORIZON) / (H - HORIZON)
        half = 10 + 110 * s
        d.line([(W / 2 - half, y), (W / 2 + half, y)], fill=path_col)


def draw_sun(d, x, y, r=24):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 220, 90))


def draw_glow(overlay, x, y, r, col, steps=8, max_alpha=60):
    od = ImageDraw.Draw(overlay)
    for i in range(steps):
        rr = r + i * (r * 0.35)
        a = int(max_alpha * (1 - i / steps))
        od.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col + (a,))


def draw_clouds_3d(d, cam, t, pal):
    cloud_col = (250, 250, 250) if pal != "rain" else (120, 130, 140)
    shade_col = (205, 215, 225) if pal != "rain" else (92, 100, 110)
    for i, (fx, fy, sz, depth) in enumerate([(0.2, 0.12, 1.0, 0.1), (0.7, 0.08, 1.3, 0.15), (0.45, 0.20, 0.8, 0.07)]):
        x = (fx * W + t * 80 * depth * 3 - cam * depth) % (W + 160) - 80
        y = fy * H
        for dx, dy, r in [(0, 0, 16), (16, -7, 22), (38, 0, 16), (22, 5, 14)]:
            r2 = r * sz
            d.ellipse([x + dx * sz - r2, y + dy * sz - r2 + 3, x + dx * sz + r2, y + dy * sz + r2 + 3], fill=shade_col)
            d.ellipse([x + dx * sz - r2, y + dy * sz - r2, x + dx * sz + r2, y + dy * sz + r2], fill=cloud_col)


def draw_rainbow(overlay, p):
    cols = [(255, 80, 80), (255, 165, 0), (255, 235, 59), (102, 204, 102), (66, 165, 245), (156, 39, 176)]
    od = ImageDraw.Draw(overlay)
    cx, cy = W // 2, HORIZON + 30
    for i, c in enumerate(cols):
        r = 200 - i * 9
        od.arc([cx - r, cy - r, cx + r, cy + r], start=180, end=180 + 180 * p, fill=c + (235,), width=8)


def draw_bunny(d, x, y, mood):
    putih, abu, pink, hitam = (252, 252, 252), (120, 120, 120), (255, 170, 190), (0, 0, 0)
    # Badan + highlight 3D
    d.ellipse([x - 16, y - 24, x + 22, y + 2], fill=putih, outline=abu, width=2)
    d.ellipse([x - 10, y - 20, x + 4, y - 8], fill=(255, 255, 255, 255))
    d.ellipse([x - 2, y - 54, x + 30, y - 22], fill=putih, outline=abu, width=2)
    d.ellipse([x + 2, y - 90, x + 12, y - 48], fill=putih, outline=abu, width=2)
    d.ellipse([x + 14, y - 90, x + 24, y - 48], fill=putih, outline=abu, width=2)
    d.ellipse([x - 12, y - 4, x + 6, y + 5], fill=putih, outline=abu, width=2)
    d.ellipse([x + 4, y - 4, x + 22, y + 5], fill=putih, outline=abu, width=2)
    d.ellipse([x + 7, y - 40, x + 11, y - 36], fill=hitam)
    d.ellipse([x + 18, y - 40, x + 22, y - 36], fill=hitam)
    d.ellipse([x + 2, y - 33, x + 8, y - 27], fill=pink)
    d.ellipse([x + 21, y - 33, x + 27, y - 27], fill=pink)
    d.ellipse([x + 12, y - 33, x + 17, y - 30], fill=(240, 120, 140))
    if mood == "senang":
        d.arc([x + 9, y - 31, x + 20, y - 21], 0, 180, fill=hitam, width=2)
    else:
        d.arc([x + 9, y - 25, x + 20, y - 15], 180, 360, fill=hitam, width=2)
        d.ellipse([x + 5, y - 35, x + 8, y - 28], fill=(100, 180, 255))


def bunny_bounce(sc, t):
    mode = sc["lompat"]
    if mode == "tinggi":
        return abs(math.sin(t * math.pi * 3)) * 26
    if mode == "jalan":
        return abs(math.sin(t * math.pi * 8)) * 9
    if mode == "kecil":
        return abs(math.sin(t * math.pi * 4)) * 8
    return abs(math.sin(t * math.pi * 2)) * 3


def draw_caption(overlay, text):
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle([14, H - 132, W - 14, H - 26], radius=14, fill=(10, 14, 24, 165))
    lines = textwrap.wrap(text, 26)
    for i, line in enumerate(lines):
        od.text((30, H - 122 + i * 24), line, fill=(255, 255, 255, 255), font=FONT)


def render_frame(sc, idx, t):
    pal = sc["pal"]
    cam = CAM_START[idx] + (sc["bx1"] - sc["bx0"]) * smooth(t)
    img = BG_CACHE[pal].copy()
    d = ImageDraw.Draw(img)

    # Matahari dan awan (latar belakang)
    if sc["cuaca"] != "hujan":
        draw_sun(d, W - 64, 92)
    draw_clouds_3d(d, cam, t, pal)

    # Dunia 3D: parallax berlapis
    draw_mountains(d, cam, pal)
    draw_trees(d, cam, pal)
    draw_bushes(d, cam, pal)
    draw_ground(d, cam, pal)

    # Layer transparan: cahaya, pelangi, bayangan, Bobo, hujan
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if sc["cuaca"] != "hujan":
        draw_glow(ov, W - 64, 92, 24, (255, 230, 120), steps=7, max_alpha=55)
    if sc["cuaca"] == "pelangi":
        draw_rainbow(ov, smooth(t))

    bounce = bunny_bounce(sc, t)
    od = ImageDraw.Draw(ov)
    shadow_w = 26 - bounce * 0.5
    od.ellipse([BUNNY_X - shadow_w, GROUND_BUNNY_Y - 4, BUNNY_X + shadow_w, GROUND_BUNNY_Y + 6],
               fill=(0, 0, 0, 90))
    draw_bunny(od, BUNNY_X, GROUND_BUNNY_Y - bounce, sc["mood"])

    if sc["cuaca"] == "hujan":
        # Hujan dengan kedalaman: tetesan dekat lebih besar dan lebih cepat
        drops = 110
        for i in range(drops):
            r = random.Random(i * 7919)
            z = r.uniform(0.4, 1.0)
            x0 = r.uniform(0, W)
            y0 = r.uniform(0, H)
            y = (y0 + t * H * (2.5 + 2.5 * z) * 1.6) % H
            x = (x0 - 0.15 * (y0 - y)) % W
            ln = 8 + 12 * z
            od.line([(x, y), (x - 2 * z - 1, y + ln)], fill=(200, 220, 240, int(120 + 110 * z)), width=1 + int(z > 0.75))

    img = Image.alpha_composite(img.convert("RGBA"), ov)
    img = Image.alpha_composite(img, VIG_LAYER)

    cap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_caption(cap, sc["teks"])
    img = Image.alpha_composite(img, cap)
    return img.convert("RGB")


def main():
    total = sum(sc["dur"] for sc in SCENES)
    print(f"Total durasi: {total} detik")

    out = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
         "-movflags", "+faststart", OUT_MP4],
        stdin=subprocess.PIPE)

    thumbs = []
    frames_written = 0
    prev = None
    motion = []
    for idx, sc in enumerate(SCENES):
        n = int(sc["dur"] * FPS)
        scene_motion = []
        for i in range(n):
            t = i / max(n - 1, 1)
            fr = render_frame(sc, idx, t)
            out.stdin.write(fr.tobytes())
            frames_written += 1
            arr = np.asarray(fr, dtype=np.int16)
            if prev is not None:
                scene_motion.append(np.abs(arr - prev).mean())
            prev = arr
            if i == n // 2:
                thumbs.append(fr)
        motion.append(np.mean(scene_motion) if scene_motion else 0)
    out.stdin.close()
    out.wait()
    print(f"Frame: {frames_written}")
    print("Gerak rata-rata per adegan:", " ".join(f"{m:.1f}" for m in motion))
    print(f"MP4 -> {OUT_MP4} ({os.path.getsize(OUT_MP4)/1024/1024:.2f} MB)")

    TW, TH = 144, 256
    COLS, ROWS = 5, 4
    board = Image.new("RGB", (COLS * (TW + 10) + 10, ROWS * (TH + 30) + 10), (245, 245, 245))
    bd = ImageDraw.Draw(board)
    for idx, sc in enumerate(SCENES):
        col, row = idx % COLS, idx // COLS
        x = 10 + col * (TW + 10)
        y = 10 + row * (TH + 30)
        bd.text((x, y), f"Scene {idx + 1}", fill=(30, 30, 30), font=FONT_LABEL)
        board.paste(thumbs[idx].resize((TW, TH), Image.LANCZOS), (x, y + 18))
    board.save(OUT_BOARD)
    print(f"Storyboard -> {OUT_BOARD}")


if __name__ == "__main__":
    main()
