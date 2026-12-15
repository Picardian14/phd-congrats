# Upload page (add.html)

`add.html` lets friends send a video from their phone with one tap on a big **+**. The video
lands in the Drive contributions folder, named after the person ("Anna Schmidt.mov"), so
`prepare_videos.py` gives it the right caption. Uploaders need no Google account and can't
see the folder.

The page can't write to Drive by itself (GitHub Pages only serves files), so a small free
Google Apps Script (`Code.gs`) does it, running as you. One-time setup, about 10 minutes:

1. Go to <https://script.google.com>, signed in as the owner of the Drive folder, and click
   **New project**. Name it e.g. "Dr Lao uploads".
2. Replace the editor's contents with all of `upload/Code.gs` and save (Ctrl/Cmd+S).
   `FOLDER_ID` at the top is already the contributions folder.
3. Click **Deploy > New deployment**, gear icon > **Web app**, then set
   - Execute as: **Me**
   - Who has access: **Anyone**

   and click **Deploy**. Google asks you to authorise Drive and external requests: click
   through (on "Google hasn't verified this app", choose Advanced > Go to … (unsafe); it is
   your own script).
4. Copy the **Web app URL** (ends in `/exec`) and paste it into `SCRIPT_URL` near the top
   of the `<script>` in `add.html`. Commit and push.
5. Test: open `https://picardian14.github.io/phd-congrats/add.html` on your phone and send a
   short clip. It should appear in the Drive folder.

Share that `add.html` link with friends. The main page doesn't link to it, so Dr. Lao won't
see a + button.

## Notes

- If you change `Code.gs` later, use **Deploy > Manage deployments > edit (pencil) > Version:
  New version**, so the URL stays the same.
- Videos go up in 8 MB pieces through the script, with retries, so long phone videos work
  on a shaky connection. The phone must stay on the page until it says "sent".
- Anyone with the link can upload (limit 4 GB per file, videos only). To stop uploads,
  archive the deployment in Manage deployments.
- Free Apps Script quotas (about 20,000 forwarded pieces a day) are far above what this needs.
