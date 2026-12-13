# Congratulations videos

A page of congratulations videos: hover a tile (or tap it on a phone) to play it.
Plain HTML/CSS/JS, served by GitHub Pages.

## Adding videos

1. Download the clips from the Drive folder into a folder, e.g. `raw/` (ignored by git).
   Name each file after the person in it, e.g. `Anna Schmidt.mov`: that becomes the tile's caption.
2. Run `python prepare_videos.py raw` (needs ffmpeg). It writes 720p MP4s and poster images
   into `videos/` and rewrites `videos.js`.
3. Commit and push. The site updates in a minute or two.

Settings: the title is in `index.html`, colours and column width at the top of `style.css`,
and the rewind delay at the top of `script.js`.
