// pixelred.js: Red as pixel art (art/pixel/red_sheet.png, made by art/pixel/red_pixel.py).
//
// The sheet has one row per upbringing and one 32x32 column per frame. While it is loaded, drawRed() in screens.js
// draws these frames instead of the stitched-paper Red. Set PIXEL_RED = false to go back to the paper Red.
//
// Pixel art must stay sharp: every draw turns image smoothing off, so each sprite pixel is a crisp block.
export const PIXEL_RED = true;

const ROWS = { bastion: 0, hexweaver: 1, trickster: 2 };
export const FRAME = { idle1: 0, idle2: 1, attack: 2, block: 3, hurt: 4, heal: 5 };
const N = 32;

const sheet = new Image();
let ready = false;
if (PIXEL_RED) {
  sheet.onload = () => { ready = true; };
  sheet.src = "art/pixel/red_sheet.png";
}
export const pixelRedReady = () => PIXEL_RED && ready;

// a white silhouette of each frame, for the hit flash
const flashes = new Map();
function flashOf(row, col) {
  const k = row * 10 + col;
  if (flashes.has(k)) return flashes.get(k);
  const c = document.createElement("canvas");
  c.width = c.height = N;
  const q = c.getContext("2d");
  q.drawImage(sheet, col * N, row * N, N, N, 0, 0, N, N);
  q.globalCompositeOperation = "source-in";
  q.fillStyle = "#ffffff";
  q.fillRect(0, 0, N, N);
  flashes.set(k, c);
  return c;
}

// Draw frame `frame` of upbringing `cls` with its top-left at (x, y), each sprite pixel s units wide.
export function drawPixelRed(g, cls, frame, x, y, s = 1, o = {}) {
  if (!pixelRedReady()) return false;
  const row = ROWS[cls] ?? 0, col = FRAME[frame] ?? 0;
  const px = Math.round(x / s) * s, py = Math.round(y / s) * s;      // snap to whole sprite pixels
  g.save();
  g.imageSmoothingEnabled = false;
  if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
  g.drawImage(sheet, col * N, row * N, N, N, px, py, N * s, N * s);
  if (o.flash) { g.globalAlpha *= o.flash; g.drawImage(flashOf(row, col), px, py, N * s, N * s); }
  g.restore();
  return true;
}
