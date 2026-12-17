"""Bobo and the Rainbow - video 3D 9:16 + narasi suara (gTTS).

Dijalankan otomatis di GitHub Actions (lihat .github/workflows/bobo-video.yml),
atau manual: python bobo/make_bobo_with_voice.py

Env opsional:
  BOBO_LANG  = en (default) atau id  -> bahasa narasi gTTS
  OUT_DIR    = folder hasil (default: bobo/out)
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bobo_3d_9x16 as m  # noqa: E402  (scene, render, dan kamera ada di sini)
from gtts import gTTS  # noqa: E402

LANG = os.environ.get("BOBO_LANG", "en")
OUT = os.environ.get("OUT_DIR", os.path.join(HERE, "out"))
PAD = 0.5  # jeda setelah narasi, dalam detik
os.makedirs(OUT, exist_ok=True)
VO_DIR = os.path.join(OUT, "vo")
os.makedirs(VO_DIR, exist_ok=True)


def audio_len(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


# 1) Narasi per adegan, lalu durasi adegan menyesuaikan panjang suara
clips = []
for i, sc in enumerate(m.SCENES):
    p = os.path.join(VO_DIR, f"scene_{i + 1:02d}.mp3")
    gTTS(sc["teks"], lang=LANG, slow=False).save(p)
    length = audio_len(p)
    sc["dur"] = max(3.0, round(length + PAD, 2))
    clips.append((p, length))

starts, total = [], 0.0
for sc in m.SCENES:
    starts.append(total)
    total += sc["dur"]
print(f"Total durasi: {total:.1f} detik, bahasa: {LANG}")

# 2) Render video tanpa suara
silent = os.path.join(OUT, "bobo_3d_silent.mp4")
m.OUT_MP4 = silent
m.OUT_BOARD = os.path.join(OUT, "storyboard_bobo_3d.png")
m.main()

# 3) Gabungkan narasi di waktu yang tepat
final = os.path.join(OUT, f"bobo_3d_with_voice_{LANG}.mp4")
inputs = ["-i", silent]
filters = []
for i, (p, _) in enumerate(clips):
    inputs += ["-i", p]
    filters.append(f"[{i + 1}:a]adelay={int(starts[i] * 1000)}:all=1[a{i}]")
mix = "".join(f"[a{i}]" for i in range(len(clips)))
filters.append(f"{mix}amix=inputs={len(clips)}:normalize=0,apad[aout]")

subprocess.run(
    ["ffmpeg", "-y", "-loglevel", "error", *inputs,
     "-filter_complex", ";".join(filters),
     "-map", "0:v", "-map", "[aout]",
     "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
     "-t", f"{total:.2f}", final],
    check=True)
print(f"Selesai: {final} ({os.path.getsize(final) / 1024 / 1024:.2f} MB)")
