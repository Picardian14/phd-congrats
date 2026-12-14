"""
Convert the raw clips (as downloaded from the Google Drive folder) into
web-friendly files for the site, and write the list of videos to videos.js.

Usage:
    python prepare_videos.py path/to/raw_clips

Clips that are already converted and listed in videos.js are skipped, so you can
rerun it whenever new clips arrive. Existing entries in videos.js (captions you
edited, their order) are kept; new clips are added at the end.

For each new clip it makes, inside ./videos/:
    <slug>.mp4  720p (short side), H.264 + AAC, "faststart" so it starts playing before fully downloaded
    <slug>.jpg  poster frame shown before the video plays
Needs ffmpeg and ffprobe on the PATH.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

RAW_DIR = Path(sys.argv[1])
OUT_DIR = Path(__file__).parent / "videos"
LIST_FILE = Path(__file__).parent / "videos.js"

SHORT_SIDE = 720      # 720p for landscape, 720 wide for vertical phone clips
CRF = 26              # quality: lower = better and bigger (23 is ffmpeg's default)
POSTER_TIME = 1.0     # seconds into the clip for the poster frame
EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}

OUT_DIR.mkdir(exist_ok=True)
raw_files = sorted(p for p in RAW_DIR.iterdir() if p.suffix.lower() in EXTENSIONS)

# Start from the current list, so hand-edited captions and order survive a rerun
videos = []
if LIST_FILE.exists():
    text = LIST_FILE.read_text(encoding="utf-8")
    videos = json.loads(text[text.index("["):text.rindex("]") + 1])
listed_srcs = {v["src"] for v in videos}
for raw in raw_files:
    # The display name comes from the file name: "Anna_Schmidt.mov" -> "Anna Schmidt"
    name = re.sub(r"[_\-]+", " ", raw.stem).strip()
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    mp4 = OUT_DIR / f"{slug}.mp4"
    jpg = OUT_DIR / f"{slug}.jpg"
    if f"videos/{mp4.name}" in listed_srcs and mp4.exists():
        print(f"{raw.name:40s}    already on the page, skipped")
        continue

    # Scale so the shorter side is SHORT_SIDE (never upscale), keep even dimensions for H.264.
    # ffmpeg applies phone rotation metadata automatically, so vertical clips stay vertical.
    scale = (f"scale='if(gt(iw,ih),-2,min({SHORT_SIDE},iw))':"
             f"'if(gt(iw,ih),min({SHORT_SIDE},ih),-2)'")
    # Newer iPhones record HDR (HLG or PQ). Converted naively to normal video it looks grey and
    # washed out, so map it down to standard range first (tone mapping), then scale.
    transfer = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                               "-show_entries", "stream=color_transfer", "-of", "csv=p=0", str(raw)],
                              capture_output=True, text=True).stdout.strip()
    if transfer in ("arib-std-b67", "smpte2084"):
        scale = (f"zscale=tin={transfer}:pin=bt2020:min=bt2020nc:t=linear:npl=100,format=gbrpf32le,"
                 "zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"
                 + scale)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw),
                    "-vf", scale, "-c:v", "libx264", "-crf", str(CRF), "-preset", "slow",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart", str(mp4)], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(POSTER_TIME), "-i", str(mp4),
                    "-frames:v", "1", "-q:v", "4", str(jpg)], check=True)

    # Read back the final size so the page can reserve the right space before loading
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=width,height", "-of", "json", str(mp4)],
                           capture_output=True, text=True, check=True)
    stream = json.loads(probe.stdout)["streams"][0]
    size_mb = mp4.stat().st_size / 1e6
    print(f"{raw.name:40s} -> {mp4.name:30s} {stream['width']}x{stream['height']}  {size_mb:.1f} MB")

    videos.append({"name": name, "src": f"videos/{mp4.name}", "poster": f"videos/{jpg.name}",
                   "width": stream["width"], "height": stream["height"]})

# A plain JS file (not JSON) so index.html also works when opened directly from disk.
# Edit names or reorder entries here by hand if you like.
LIST_FILE.write_text("const VIDEOS = " + json.dumps(videos, indent=2, ensure_ascii=False) + ";\n",
                     encoding="utf-8")
total_mb = sum(f.stat().st_size for f in OUT_DIR.iterdir()) / 1e6
print(f"\n{len(videos)} videos, {total_mb:.0f} MB in total (GitHub Pages limit: 1000 MB, 100 MB per file)")
