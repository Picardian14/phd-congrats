/**
 * Upload helper for add.html: puts friends' phone videos straight into the Drive folder.
 *
 * It runs as you (the folder owner), so uploaders need no Google account and never see
 * the folder or each other's clips. Your access token stays here on Google's side: the
 * browser only gets a one-off upload address for the single file it is sending.
 *
 * How an upload goes (Drive "resumable upload"):
 *   1. start : the page sends name/size/type, this script opens an upload session in the
 *              folder and returns the session address.
 *   2. chunk : the page sends the file in 8 MB pieces (base64), this script forwards each
 *              piece to Drive and returns where the next piece should start.
 * Pieces go through this script because a browser on another website is not allowed to talk
 * to Drive's upload address directly (CORS); Apps Script answers any website.
 *
 * Setup: see upload/README.md.
 */

const FOLDER_ID = "1Sqc_IaCU0oT3jVOGQoPE0XrYIJyG-ehC";   // the contributions folder
const MAX_BYTES = 4 * 1024 * 1024 * 1024;                 // refuse anything over 4 GB
const DRIVE_UPLOAD = "https://www.googleapis.com/upload/drive/v3/files";

function doPost(e) {
  let result;
  try {
    const req = JSON.parse(e.postData.contents);
    if (req.action === "start") result = startUpload(req);
    else if (req.action === "chunk") result = sendChunk(req);
    else throw new Error("unknown action");
  } catch (err) {
    result = { error: String(err.message || err) };
  }
  return ContentService.createTextOutput(JSON.stringify(result))
    .setMimeType(ContentService.MimeType.JSON);
}

// A plain visit to the script's address just says it is running.
function doGet() {
  return ContentService.createTextOutput("Upload helper is running.");
}

function startUpload(req) {
  if (!/^video\//.test(req.mimeType || "")) throw new Error("Only video files, please.");
  if (!(req.size > 0) || req.size > MAX_BYTES) throw new Error("File is empty or too big.");

  // Also makes sure the folder exists and is yours (and makes Apps Script ask for Drive access).
  DriveApp.getFolderById(FOLDER_ID);

  // The file name becomes the caption on the site (prepare_videos.py), so use the person's name.
  const name = String(req.name || "video").replace(/[\\/:*?"<>|]+/g, " ").trim().slice(0, 120);

  const response = UrlFetchApp.fetch(DRIVE_UPLOAD + "?uploadType=resumable&supportsAllDrives=true", {
    method: "post",
    contentType: "application/json; charset=UTF-8",
    headers: {
      Authorization: "Bearer " + ScriptApp.getOAuthToken(),
      "X-Upload-Content-Type": req.mimeType,
      "X-Upload-Content-Length": String(req.size),
    },
    payload: JSON.stringify({ name: name, parents: [FOLDER_ID] }),
    muteHttpExceptions: true,
  });
  if (response.getResponseCode() !== 200) {
    throw new Error("Drive refused the upload: " + response.getContentText().slice(0, 200));
  }
  return { session: header(response, "location") };
}

function sendChunk(req) {
  // Only forward to Drive upload sessions, nowhere else.
  if (String(req.session).indexOf(DRIVE_UPLOAD + "?") !== 0) throw new Error("bad session");

  const bytes = Utilities.base64Decode(req.data);
  const end = req.offset + bytes.length - 1;
  const response = UrlFetchApp.fetch(req.session, {
    method: "put",
    contentType: "application/octet-stream",
    headers: { "Content-Range": "bytes " + req.offset + "-" + end + "/" + req.total },
    payload: bytes,
    muteHttpExceptions: true,
  });

  const code = response.getResponseCode();
  if (code === 200 || code === 201) return { done: true };
  if (code === 308) {
    // Drive says how much it has so far ("bytes=0-N"); the next piece starts at N + 1.
    // This also makes a retried piece safe: we continue from what Drive actually stored.
    const range = header(response, "range");
    return { next: range ? Number(range.split("-")[1]) + 1 : 0 };
  }
  throw new Error("Drive error " + code + ": " + response.getContentText().slice(0, 200));
}

// Header names can come back in any letter case.
function header(response, name) {
  const all = response.getAllHeaders();
  const key = Object.keys(all).find((k) => k.toLowerCase() === name);
  return key ? all[key] : null;
}
