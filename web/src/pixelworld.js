// pixelworld.js (A-051): the pixel forest behind every fight and the pixel card pictures, from
// art/pixel/forest_sheet.png (5 stages of the night, 120x86 each) and art/pixel/cards_sheet.png + .json (32x24 each),
// made by art/pixel/world_pixel.py. Drawn with smoothing off. Set PIXEL_WORLD = false to go back to the paper art.
export const PIXEL_WORLD = true;

const FW = 120, FH = 86, CW = 32, CH = 24;
const forest = new Image(), cards = new Image(), floor = new Image();
let cardRows = null;
if (PIXEL_WORLD) {
  forest.onload = () => { forest.ok = true; };
  forest.src = "art/pixel/forest_sheet.png";
  floor.onload = () => { floor.ok = true; };
  floor.src = "art/pixel/floor_sheet.png";
  cards.onload = () => { cards.ok = true; };
  cards.src = "art/pixel/cards_sheet.png";
  fetch("art/pixel/cards_sheet.json").then((r) => (r.ok ? r.json() : null)).then((j) => { cardRows = j; }).catch(() => {});
}
export const pixelCardsReady = () => PIXEL_WORLD && cards.ok && !!cardRows;

// band 0-4 (scenes.js bandOfRound): dusk, night, deep night, witching hour, Grandmother's cottage
export function drawPixelForest(g, band, x = 0, y = 0, s = 1.5) {
  if (!PIXEL_WORLD || !forest.ok) return false;
  const b = Math.max(0, Math.min(4, band | 0));
  g.save();
  g.imageSmoothingEnabled = false;
  g.drawImage(forest, 0, b * FH, FW, FH, x, y, FW * s, FH * s);
  g.restore();
  return true;
}

// The forest floor under Red and the hand (120 x 128 per stage), drawn at 1.5x from y = 128 of a fight.
export function drawPixelFloor(g, band, x = 0, y = 128, s = 1.5) {
  if (!PIXEL_WORLD || !floor.ok) return false;
  const b = Math.max(0, Math.min(4, band | 0));
  g.save(); g.imageSmoothingEnabled = false;
  g.drawImage(floor, 0, b * 128, 120, 128, x, y, 120 * s, 128 * s);
  g.restore();
  return true;
}

// The pixel picture for a card: its own (Pebble, Splinter, Poison Vial), else curse / ritual / its tag. null = none.
// A-054: the class mechanics get their own pictures (a bow for Shots, a cauldron for Brews, an axe for Grit, ...).
// They win over a card's older picture, because a rewritten card (Pocket Knife -> Loose an Arrow) kept its id.
export function mechArtKey(info) {
  if (!pixelCardsReady() || info.type === "curse" || info.type === "ritual") return null;
  const t = String(info.text || "");
  const k = info.arrows ? "shot" : info.brew ? "brew" : /Grit/.test(t) ? "grit" : /Aim/.test(t) ? "aim"
    : /Arrows?/.test(t) ? "fletch" : null;
  return k && cardRows[k] !== undefined ? k : null;
}
export function pixelCardArt(info) {
  if (!pixelCardsReady()) return null;
  const mech = mechArtKey(info);
  for (const k of [info.id, info.type === "curse" ? "curse" : null, info.type === "ritual" ? "ritual" : null, mech, info.tag]) {
    if (k && cardRows[k] !== undefined) return k;
  }
  return null;
}
export function drawPixelCardArt(g, key, x, y, s) {
  if (!pixelCardsReady() || cardRows[key] === undefined) return false;
  g.save();
  g.imageSmoothingEnabled = false;
  g.drawImage(cards, 0, cardRows[key] * CH, CW, CH, x, y, CW * s, CH * s);
  g.restore();
  return true;
}
