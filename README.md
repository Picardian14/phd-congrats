# Congratulations videos

A page of congratulations videos: hover a tile (or tap it on a phone) to play it.
Plain HTML/CSS/JS, served by GitHub Pages.

## Adding videos

1. Download the clips from the Drive folder into a folder, e.g. `raw/` (ignored by git).
   Name each file after the person in it, e.g. `Anna Schmidt.mov`: that becomes the tile's caption.
2. Run `python prepare_videos.py raw` (needs ffmpeg). Clips already on the page are skipped;
   new ones are converted to 720p MP4s with poster images in `videos/` and added at the end
   of `videos.js`. Captions you edited and the order of existing entries are kept.
3. Commit and push. The site updates in a minute or two.

## Letting friends upload from their phone

`add.html` is an upload page with a big + button that sends videos straight to the Drive
folder. It needs a one-time Google Apps Script setup: see `upload/README.md`.

## Removing a video

Delete its block in `videos.js` and its `.mp4` and `.jpg` in `videos/`. Also remove the raw
clip from `raw/`, otherwise the next run of `prepare_videos.py` on your computer adds it again.
The GitHub Action below never brings it back: it remembers every Drive file it has seen.

## Automatic publishing from Drive (GitHub Action)

`.github/workflows/sync-drive.yml` runs `sync_drive.py` every hour. It lists the Drive folder
(subfolders included), downloads clips it has not seen before, converts each with
`prepare_videos.py`, and commits them to `main`. New tiles go at the end of `videos.js` with
the file name as caption; captions you edited and the order are kept.

- Drive files it has handled are recorded by id in `.github/drive_seen.json` (with their status:
  added, duplicate, conversion failed). To have it retry a file, delete its entry there.
- Exact copies of a clip it has already seen are skipped. Raw clips are never committed.
- If two clips would get the same file name in `videos/`, the second becomes `name-2.mp4`.
- It stops without publishing if the site would pass 950 MB or a video 95 MB.
- Run it right away: Actions tab, "Publish new Drive videos", "Run workflow". Each run's page
  lists what it added or skipped.
- Once it runs, add Drive clips through it rather than by hand, or a clip can appear twice.

One-time setup (free, about 10 minutes):

1. Go to https://console.cloud.google.com/, sign in with the Google account that owns the
   Drive folder, and create a project (any name, e.g. `phd-congrats`). No billing is needed.
2. In that project, open "APIs & Services" > "Library", search "Google Drive API", click Enable.
3. "IAM & Admin" > "Service Accounts" > "Create service account". Any name, e.g. `drive-reader`.
   Skip the optional role and user steps. Copy its email (`drive-reader@<project>.iam.gserviceaccount.com`).
4. Open the service account > "Keys" > "Add key" > "Create new key" > JSON. A `.json` file downloads.
   Treat it like a password: never commit it.
5. In Google Drive, share the contributions folder with the service account's email as Viewer
   (untick "Notify people").
6. On GitHub: repository Settings > Secrets and variables > Actions > "New repository secret".
   Name: `GDRIVE_SERVICE_ACCOUNT_JSON`. Value: paste the whole content of the `.json` file.
7. Actions tab > "Publish new Drive videos" > "Run workflow" to test it.

Settings: the title is in `index.html`, colours and column width at the top of `style.css`,
and the rewind delay at the top of `script.js`.
