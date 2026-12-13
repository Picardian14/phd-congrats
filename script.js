// How long a video waits after the cursor leaves before jumping back to the start.
// Set to null to keep the position (so the visitor can resume where they stopped).
const REWIND_DELAY_MS = 1500;

const grid = document.getElementById("grid");
const splash = document.getElementById("splash");

// Touch screens have no hover: there a tap starts and stops a video instead.
const canHover = window.matchMedia("(hover: hover)").matches;
if (!canHover) document.querySelector(".hint").textContent = "Tap a video to play it.";

// ---------- Build one tile per entry in videos.js ----------
VIDEOS.forEach((v, i) => {
  const tile = document.createElement("figure");
  tile.className = "tile";
  tile.style.setProperty("--delay", `${i * 0.08}s`);

  const video = document.createElement("video");
  video.src = v.src;
  video.poster = v.poster;
  video.width = v.width;          // lets the browser reserve the right shape before loading
  video.height = v.height;
  video.preload = "none";         // load a clip only when someone plays it
  video.playsInline = true;       // iPhone: play inside the tile, not fullscreen

  const name = document.createElement("figcaption");
  name.className = "name";
  name.textContent = v.name;

  tile.append(video, name);
  grid.append(tile);

  let rewindTimer = null;

  function play() {
    clearTimeout(rewindTimer);
    stopAllExcept(video);         // only one person talks at a time
    tile.classList.add("playing");
    video.play().catch(() => {}); // ignore the error if play is interrupted by a quick pause
  }

  function stop() {
    tile.classList.remove("playing");
    video.pause();
    if (REWIND_DELAY_MS !== null) {
      rewindTimer = setTimeout(() => { video.currentTime = 0; video.load(); }, REWIND_DELAY_MS);
    }
  }

  if (canHover) {
    tile.addEventListener("mouseenter", play);
    tile.addEventListener("mouseleave", stop);
  } else {
    tile.addEventListener("click", () => (video.paused ? play() : stop()));
  }
  video.addEventListener("ended", () => tile.classList.remove("playing"));
  // If the file is missing (e.g. deleted but still listed), drop the tile instead of showing a dead poster
  video.addEventListener("error", () => tile.remove());
});

function stopAllExcept(current) {
  document.querySelectorAll(".tile video").forEach((other) => {
    if (other !== current && !other.paused) {
      other.pause();
      other.parentElement.classList.remove("playing");
    }
  });
}

// ---------- Splash: the click here is what unlocks sound for the rest of the visit ----------
document.getElementById("open-button").addEventListener("click", () => {
  splash.classList.add("hidden");
  document.body.classList.add("opened");
});
