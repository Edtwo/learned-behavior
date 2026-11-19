// pixelwolf.js: Greymaw as pixel art (art/pixel/wolf_sheet.png, made by art/pixel/wolf_pixel.py).
//
// One row of 64x64 frames: idle 1, idle 2, jaws, then layers drawn on top: eyes open / half / closed, nightcap.
// While the sheet is loaded, drawWolf() in screens.js draws these instead of the paper Wolf, at 1.5x (the same
// 96x96 box, so the eyes, the Pounce glow and the habit eyes in the trees all line up as before).
// Set PIXEL_WOLF = false to go back to the paper Wolf.
export const PIXEL_WOLF = true;

const N = 64;
const COL = { idle1: 0, idle2: 1, jaws: 2, eyes_open: 3, eyes_half: 4, eyes_closed: 5, nightcap: 6 };

const sheet = new Image();
let ready = false;
if (PIXEL_WOLF) {
  sheet.onload = () => { ready = true; };
  sheet.src = "art/pixel/wolf_sheet.png";
}
export const pixelWolfReady = () => PIXEL_WOLF && ready;

// the white flash when he is hit: body + cap as one silhouette, cached per pose
const flashes = new Map();
function flashOf(layers) {
  const k = layers.join(",");
  if (flashes.has(k)) return flashes.get(k);
  const c = document.createElement("canvas");
  c.width = c.height = N;
  const q = c.getContext("2d");
  for (const l of layers) q.drawImage(sheet, COL[l] * N, 0, N, N, 0, 0, N, N);
  q.globalCompositeOperation = "source-in";
  q.fillStyle = "#ffffff";
  q.fillRect(0, 0, N, N);
  flashes.set(k, c);
  return c;
}

// layers: e.g. ["idle1", "eyes_open", "nightcap"], drawn in order with the top-left at (x, y), s units per pixel.
export function drawPixelWolf(g, layers, x, y, s = 1.5, o = {}) {
  if (!pixelWolfReady()) return false;
  g.save();
  g.imageSmoothingEnabled = false;
  for (const l of layers) g.drawImage(sheet, COL[l] * N, 0, N, N, x, y, N * s, N * s);
  if (o.flash) { g.globalAlpha *= o.flash; g.drawImage(flashOf(layers.filter((l) => !l.startsWith("eyes"))), x, y, N * s, N * s); }
  g.restore();
  return true;
}
