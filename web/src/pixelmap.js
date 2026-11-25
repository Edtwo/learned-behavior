// pixelmap.js (2026-11-25): pixel art for the forest map (art/pixel/map_*.png, made by art/pixel/map_pixel.py):
// ground tiles that darken with depth, 16 x 16 stop icons, the swaying pines at the sides, the starting cottage.
// trail.js asks pixelMapReady() and falls back to the paper map when it is false (or PIXEL_MAP = false).
export const PIXEL_MAP = true;

const img = (src) => { const im = new Image(); im.onload = () => { im.ok = true; }; if (PIXEL_MAP) im.src = src; return im; };
const tiles = img("art/pixel/map_tiles.png"), icons = img("art/pixel/map_icons.png");
const pines = img("art/pixel/map_pines.png"), cottage = img("art/pixel/map_cottage.png");
let iconRows = null;
if (PIXEL_MAP) fetch("art/pixel/map_icons.json").then((r) => (r.ok ? r.json() : null)).then((j) => { iconRows = j; }).catch(() => {});
export const pixelMapReady = () => PIXEL_MAP && tiles.ok && icons.ok && pines.ok && cottage.ok && !!iconRows;

const crisp = (g, fn) => { g.save(); g.imageSmoothingEnabled = false; fn(); g.restore(); };
// depth 0-3 (lighter near the village, darker toward the Wolf); a 180 x 150 tile with its top-left at (x, y)
export function drawMapTile(g, depth, x, y) {
  const d = Math.max(0, Math.min(3, depth | 0));
  crisp(g, () => g.drawImage(tiles, 0, d * 150, 180, 150, x, y, 180, 150));
}
export function hasMapIcon(kind) { return !!iconRows && iconRows[kind === "relic" ? "keepsake" : kind] !== undefined; }
export function drawMapIcon(g, kind, x, y, s = 1) {
  const k = kind === "relic" ? "keepsake" : kind;
  if (!iconRows || iconRows[k] === undefined) return false;
  crisp(g, () => g.drawImage(icons, 0, iconRows[k] * 16, 16, 16, x, y, 16 * s, 16 * s));
  return true;
}
// tone 0-3 = depth, v 0/1 = variant; drawn with its foot at (x + 11, y + 34) like the paper pine
export function drawMapPine(g, tone, v, x, y) {
  const i = Math.max(0, Math.min(3, tone)) * 2 + (v ? 1 : 0);
  crisp(g, () => g.drawImage(pines, i * 22, 0, 22, 34, x, y, 22, 34));
}
export function drawMapCottage(g, x, y) { crisp(g, () => g.drawImage(cottage, x, y, 34, 28)); }
