"""
Publish new clips from the contributions Google Drive folder to the site.
Run by the GitHub Action in .github/workflows/sync-drive.yml (hourly); you can also run it by hand.

    python sync_drive.py --check    only say whether Drive has clips the site has not seen yet
    python sync_drive.py            download those clips and run prepare_videos.py on each

Every Drive file it has ever looked at is recorded, by its Drive id, in .github/drive_seen.json.
A file listed there is never downloaded again. That is what keeps videos you removed from
the page from coming back: removing a video from videos.js and videos/ is enough.
Exact copies of a clip already seen (same MD5 checksum in Drive) are skipped.

Needs the environment variable GDRIVE_SERVICE_ACCOUNT_JSON: the JSON key of a Google service
account that the Drive folder is shared with (Viewer is enough). See README.md.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from google.auth.transport.requests import AuthorizedSession
from google.oauth2 import service_account

FOLDER_ID = "1Sqc_IaCU0oT3jVOGQoPE0XrYIJyG-ehC"
ROOT = Path(__file__).parent
SEEN_FILE = ROOT / ".github" / "drive_seen.json"
LIST_FILE = ROOT / "videos.js"
OUT_DIR = ROOT / "videos"
SITE_LIMIT_MB = 950   # GitHub Pages allows 1 GB per site; stop a bit before that
FILE_LIMIT_MB = 95    # GitHub refuses files over 100 MB
EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}
API = "https://www.googleapis.com/drive/v3/files"


def list_videos(session, folder_id):
    """All video files in the folder and its subfolders (not in the trash)."""
    found, pending = [], [folder_id]
    while pending:
        parent = pending.pop()
        page_token = None
        while True:
            params = {"q": f"'{parent}' in parents and trashed = false",
                      "fields": "nextPageToken, files(id, name, mimeType, md5Checksum, size)",
                      "pageSize": 1000, "supportsAllDrives": "true", "includeItemsFromAllDrives": "true"}
            if page_token:
                params["pageToken"] = page_token
            r = session.get(API, params=params)
            r.raise_for_status()
            data = r.json()
            for f in data["files"]:
                if f["mimeType"] == "application/vnd.google-apps.folder":
                    pending.append(f["id"])
                elif f["mimeType"].startswith("video/") or Path(f["name"]).suffix.lower() in EXTENSIONS:
                    found.append(f)
            page_token = data.get("nextPageToken")
            if not page_token:
                break
    return found


def download(session, file_id, dest):
    with session.get(f"{API}/{file_id}", params={"alt": "media", "supportsAllDrives": "true"},
                     stream=True) as r:
        r.raise_for_status()
        with open(dest, "wb") as out:
            for chunk in r.iter_content(chunk_size=8 * 1024 * 1024):
                out.write(chunk)


def read_videos_js():
    text = LIST_FILE.read_text(encoding="utf-8")
    return json.loads(text[text.index("["):text.rindex("]") + 1])


def caption_and_slug(stem):
    # Same rule as prepare_videos.py: "Anna_Schmidt" -> caption "Anna Schmidt", slug "anna-schmidt"
    name = re.sub(r"[_\-]+", " ", stem).strip()
    return name, re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


# ---- Load: credentials, what we have seen before, what is in Drive now
if not os.environ.get("GDRIVE_SERVICE_ACCOUNT_JSON"):
    # Not set up yet (see README.md): do nothing rather than fail every hour
    print("GDRIVE_SERVICE_ACCOUNT_JSON is not set; nothing to do.")
    sys.exit(0)
key = json.loads(os.environ["GDRIVE_SERVICE_ACCOUNT_JSON"])
creds = service_account.Credentials.from_service_account_info(
    key, scopes=["https://www.googleapis.com/auth/drive.readonly"])
session = AuthorizedSession(creds)

seen = json.loads(SEEN_FILE.read_text(encoding="utf-8"))
drive_files = list_videos(session, FOLDER_ID)

# Fill in checksums for files recorded before we knew them (the hand-made first list)
for f in drive_files:
    if f["id"] in seen and not seen[f["id"]].get("md5") and f.get("md5Checksum"):
        seen[f["id"]]["md5"] = f["md5Checksum"]
new_files = [f for f in drive_files if f["id"] not in seen]

if "--check" in sys.argv:
    print(f"{len(drive_files)} videos in Drive, {len(new_files)} new")
    for f in new_files:
        print("  new:", f["name"])
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            out.write(f"new={'true' if new_files else 'false'}\n")
    sys.exit(0)

# ---- Convert each new clip with the existing prepare_videos.py, one at a time
known_md5 = {v["md5"] for v in seen.values() if v.get("md5")}
added, skipped = [], []
for f in new_files:
    md5 = f.get("md5Checksum")
    if md5 and md5 in known_md5:
        seen[f["id"]] = {"name": f["name"], "md5": md5, "status": "duplicate, skipped"}
        skipped.append(f"{f['name']} (exact copy of a clip already seen)")
        continue

    # If the slug is taken (two people sending "IMG_1234.MOV"), rename to "IMG_1234 2" etc.
    # so prepare_videos.py does not mistake it for the clip already on the page.
    stem, ext = Path(f["name"]).stem, Path(f["name"]).suffix or ".mp4"
    caption, slug = caption_and_slug(stem)
    taken = {Path(v["src"]).stem for v in read_videos_js()} | {p.stem for p in OUT_DIR.glob("*.mp4")}
    file_stem, n = stem, 2
    while caption_and_slug(file_stem)[1] in taken or not caption_and_slug(file_stem)[1]:
        file_stem, n = f"{stem} {n}", n + 1
    final_slug = caption_and_slug(file_stem)[1]

    with tempfile.TemporaryDirectory() as raw_dir:
        raw = Path(raw_dir) / f"{file_stem}{ext}"
        print(f"Downloading {f['name']} ({int(f.get('size', 0)) / 1e6:.0f} MB)", flush=True)
        download(session, f["id"], raw)
        result = subprocess.run([sys.executable, str(ROOT / "prepare_videos.py"), raw_dir])

    if result.returncode != 0:
        # A broken or unsupported file: drop any half-written output and do not try it again
        for p in OUT_DIR.glob(f"{final_slug}.*"):
            p.unlink()
        seen[f["id"]] = {"name": f["name"], "md5": md5, "status": "conversion failed, skipped"}
        skipped.append(f"{f['name']} (ffmpeg could not convert it)")
        continue

    # Keep the caption the person gave the file, without the " 2" added above
    videos = read_videos_js()
    for v in videos:
        if v["src"] == f"videos/{final_slug}.mp4":
            v["name"] = caption
    LIST_FILE.write_text("const VIDEOS = " + json.dumps(videos, indent=2, ensure_ascii=False) + ";\n",
                         encoding="utf-8")

    seen[f["id"]] = {"name": f["name"], "md5": md5, "status": f"added as videos/{final_slug}.mp4"}
    if md5:
        known_md5.add(md5)
    added.append(caption)

# ---- Check the GitHub limits before anything is committed
too_big = [p.name for p in OUT_DIR.glob("*.mp4") if p.stat().st_size / 1e6 > FILE_LIMIT_MB]
total_mb = sum(p.stat().st_size for p in OUT_DIR.iterdir()) / 1e6
if too_big or total_mb > SITE_LIMIT_MB:
    sys.exit(f"Not publishing: site would be {total_mb:.0f} MB (limit {SITE_LIMIT_MB}), "
             f"files over {FILE_LIMIT_MB} MB: {too_big}")

SEEN_FILE.write_text(json.dumps(seen, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

# ---- Report: commit message for the workflow, and a summary on the Actions run page
message = f"Add {len(added)} video{'s' if len(added) != 1 else ''} from Drive" if added else "Record Drive files"
body = "".join(f"\n- {c}" for c in added) + "".join(f"\n- skipped: {s}" for s in skipped)
(ROOT / ".git" / "SYNC_COMMIT_MSG").write_text(message + "\n" + body + "\n", encoding="utf-8")
print(f"\n{message}{body}\nSite size: {total_mb:.0f} MB")
if "GITHUB_STEP_SUMMARY" in os.environ:
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
        out.write(f"### {message}\n{body}\n\nSite size: {total_mb:.0f} MB\n")
