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
clip from `raw/` (or the Drive folder), otherwise the next run of the script adds it again.

Settings: the title is in `index.html`, colours and column width at the top of `style.css`,
and the rewind delay at the top of `script.js`.
