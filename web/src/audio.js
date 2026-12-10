// audio.js: every sound and the music. Sound effects are made in code with the Web Audio API; the music is two
// recorded tracks (web/src/music/, see CREDITS.md), each with a generated loop as a fallback.
//
//   audio.init(settings)        settings = S.settings ({music 0..1, sfx 0..1, mute})
//   audio.unlock()              call on the first tap (browsers only allow sound after a touch)
//   audio.sfx("hit")            play a sound effect by name (see SFX below)
//   audio.music("forest")       "forest" (calm, between fights) | "fight" (tenser) | "none"
//   audio.apply()               call after a volume setting changes
let ctx = null, master = null, sfxBus = null, musBus = null, settings = { music: 0.5, sfx: 0.7, mute: false };
let noiseBuf = null, mode = "none", wanted = "none", timer = null, nextBeat = 0, beat = 0;
const layers = {};          // mode -> GainNode (so the two loops can cross-fade)
// Recorded tracks (web/src/music/). A mode with a track plays the file in a loop; if the file is missing or
// fails to load, that mode falls back to the generated loop below, so the game never goes silent.
const TRACKS = {
  forest: "music/forest.mp3",   // title screen, the map and every screen between fights
  fight: "music/fight.mp3",     // every fight
};
const tracks = {};          // mode -> { el: HTMLAudioElement, ok: bool }

function ensure() {
  if (ctx) return true;
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return false;
  try {
    ctx = new AC();
    master = ctx.createGain(); master.connect(ctx.destination);
    const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -16; comp.ratio.value = 4; comp.connect(master);
    sfxBus = ctx.createGain(); sfxBus.connect(comp);
    musBus = ctx.createGain(); musBus.connect(comp);
    for (const m of ["forest", "fight"]) { layers[m] = ctx.createGain(); layers[m].gain.value = 0; layers[m].connect(musBus); }
    for (const [m, src] of Object.entries(TRACKS)) {
      try {
        const el = new Audio(src), tr = { el, ok: true };
        el.loop = true; el.preload = "auto";
        el.addEventListener("error", () => { tr.ok = false; });           // fall back to the generated loop
        ctx.createMediaElementSource(el).connect(layers[m]);             // so the volume slider and fades apply
        tracks[m] = tr;
      } catch (e) { /* no track: the generated loop plays */ }
    }
    noiseBuf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const d = noiseBuf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    apply();
  } catch (e) { ctx = null; return false; }
  return true;
}
function apply() {
  if (!ctx) return;
  const t = ctx.currentTime;
  master.gain.setTargetAtTime(settings.mute ? 0 : 1, t, 0.03);
  sfxBus.gain.setTargetAtTime(settings.sfx ?? 0.7, t, 0.03);
  musBus.gain.setTargetAtTime((settings.music ?? 0.5) * 0.55, t, 0.05);
}

// --- tiny synth voices ----------------------------------------------------------------
function env(g, t, a, peak, d) { g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + d); }
function tone(out, t, f0, f1, dur, peak = 0.3, type = "sine", attack = 0.005) {
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type; o.frequency.setValueAtTime(f0, t);
  if (f1 !== f0) o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur);
  env(g, t, attack, peak, dur);
  o.connect(g); g.connect(out); o.start(t); o.stop(t + dur + attack + 0.05);
}
function noise(out, t, dur, peak, type, f0, f1, q = 1) {
  const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  s.buffer = noiseBuf; s.loop = true;
  f.type = type; f.Q.value = q; f.frequency.setValueAtTime(f0, t);
  if (f1 && f1 !== f0) f.frequency.exponentialRampToValueAtTime(f1, t + dur);
  env(g, t, 0.004, peak, dur);
  s.connect(f); f.connect(g); g.connect(out); s.start(t, Math.random() * 0.5); s.stop(t + dur + 0.05);
}
// a music-box / plucked-string note
function pluck(out, t, f, peak = 0.2, dur = 1.2) {
  tone(out, t, f, f, dur, peak, "sine", 0.004);
  tone(out, t, f * 2.01, f * 2.01, dur * 0.5, peak * 0.3, "sine", 0.003);
  tone(out, t, f * 3.02, f * 3.02, dur * 0.22, peak * 0.12, "triangle", 0.002);
}
function pad(out, t, freqs, dur, peak = 0.05) {
  const lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 900; lp.connect(out);
  for (const f of freqs) for (const det of [-4, 4]) {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = "triangle"; o.frequency.value = f; o.detune.value = det;
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(peak, t + dur * 0.35); g.gain.linearRampToValueAtTime(0.0001, t + dur * 1.1);
    o.connect(g); g.connect(lp); o.start(t); o.stop(t + dur * 1.15);
  }
}
const N = (semi) => 146.83 * Math.pow(2, semi / 12);      // semitones above D3

// --- sound effects ---------------------------------------------------------------------
const SFX = {
  click: (o, t) => { noise(o, t, 0.03, 0.14, "highpass", 2400); tone(o, t, 660, 520, 0.05, 0.1, "triangle"); },
  nope: (o, t) => { tone(o, t, 190, 150, 0.09, 0.16, "triangle"); tone(o, t + 0.09, 160, 120, 0.1, 0.14, "triangle"); },
  card: (o, t) => { noise(o, t, 0.11, 0.2, "bandpass", 1400, 4200, 0.8); tone(o, t + 0.06, 150, 90, 0.09, 0.22); },                  // paper slides, then lands
  hit: (o, t) => { tone(o, t, 170, 50, 0.16, 0.5); noise(o, t, 0.09, 0.3, "lowpass", 1800, 500); },
  bighit: (o, t) => { tone(o, t, 150, 36, 0.3, 0.7); noise(o, t, 0.2, 0.42, "lowpass", 2600, 300); tone(o, t + 0.02, 420, 120, 0.12, 0.12, "sawtooth"); },
  hurt: (o, t) => { tone(o, t, 240, 80, 0.2, 0.42, "triangle"); noise(o, t, 0.12, 0.26, "bandpass", 900, 400, 1.4); },
  block: (o, t) => { tone(o, t, 260, 180, 0.07, 0.3, "triangle"); noise(o, t, 0.05, 0.2, "bandpass", 700, 500, 3); },                 // a knock on wood
  heal: (o, t) => { [12, 16, 19].forEach((s, i) => tone(o, t + i * 0.08, N(s + 12), N(s + 12), 0.4, 0.14, "sine", 0.02)); },
  poison: (o, t) => { tone(o, t, 420, 260, 0.1, 0.16); tone(o, t + 0.09, 360, 210, 0.13, 0.14); noise(o, t, 0.2, 0.05, "bandpass", 1800, 900, 6); },
  status: (o, t) => { tone(o, t, 520, 390, 0.12, 0.12, "triangle"); },
  charge: (o, t) => {                                                                                                          // the Pounce is coming
    for (const d of [0, 7, 12]) tone(o, t, N(d) * 0.5, N(d + 12) * 0.5, 0.7, 0.07, "sawtooth", 0.3);
    noise(o, t, 0.8, 0.07, "bandpass", 500, 3200, 5);
  },
  pounce_hit: (o, t) => { noise(o, t, 0.28, 0.5, "bandpass", 2400, 300, 0.9); tone(o, t, 220, 40, 0.4, 0.6, "sawtooth"); tone(o, t + 0.05, 110, 30, 0.45, 0.5); },
  pounce_miss: (o, t) => { noise(o, t, 0.34, 0.3, "bandpass", 3000, 500, 1.6); tone(o, t + 0.3, 700, 640, 0.07, 0.2, "triangle"); tone(o, t + 0.4, 520, 470, 0.09, 0.16, "triangle"); },
  predicted: (o, t) => { tone(o, t, 120, 60, 0.18, 0.6); noise(o, t, 0.06, 0.3, "lowpass", 900); for (const f of [N(24), N(31), N(36) * 1.003]) tone(o, t + 0.06, f, f, 1.1, 0.1, "sine", 0.004); },
  eye: (o, t) => { pluck(o, t, N(17), 0.2, 0.9); tone(o, t + 0.12, N(36), N(36), 0.8, 0.05, "sine", 0.05); },
  jaws: (o, t) => { tone(o, t, 90, 44, 0.9, 0.5, "sawtooth", 0.08); noise(o, t, 0.8, 0.2, "lowpass", 500, 200); },
  step: (o, t) => { tone(o, t, 130, 70, 0.06, 0.13, "triangle"); noise(o, t, 0.05, 0.1, "lowpass", 800, 300); },                 // a footstep on the trail
  page: (o, t) => { noise(o, t, 0.2, 0.12, "bandpass", 900, 3800, 0.7); noise(o, t + 0.1, 0.14, 0.07, "highpass", 3000); },
  begin: (o, t) => { [0, 7, 12, 15].forEach((s, i) => pluck(o, t + i * 0.11, N(s + 12), 0.16, 1)); },
  victory: (o, t) => { [0, 4, 7, 12, 16, 19, 24].forEach((s, i) => pluck(o, t + i * 0.13, N(s + 5), 0.2, 1.6)); pad(o, t + 0.2, [N(5), N(9), N(12)], 2.4, 0.05); },
  defeat: (o, t) => { [15, 12, 8, 7, 3, 0].forEach((s, i) => pluck(o, t + i * 0.24, N(s), 0.2, 1.8)); tone(o, t + 1.2, 73.4, 55, 1.6, 0.3, "triangle", 0.2); },
};
let lastAt = {};
function sfx(name, delay = 0) {
  if (!ctx || ctx.state !== "running" || settings.mute || !(settings.sfx > 0) || !SFX[name]) return;
  const t = ctx.currentTime + delay + 0.005;
  if (lastAt[name] && Math.abs(t - lastAt[name]) < 0.03) return;        // the same sound twice at once is just louder
  lastAt[name] = t;
  try { SFX[name](sfxBus, t); } catch (e) { /* never let a sound break the game */ }
}

// --- music: two short generated loops in D minor ------------------------------------------
// forest: 66 bpm, a slow pad and a sparse music-box tune.   fight: 100 bpm, a heartbeat, a low pulse and a restless figure.
const FOREST = {
  bpm: 66, bars: 8,
  chords: [[0, 3, 7], [0, 3, 7], [-4, 0, 3], [-4, 0, 3], [-7, -4, 0], [-7, -4, 0], [-2, 2, 5], [-2, 1, 5]],
  tune: { 0: 12, 3: 15, 4: 19, 8: 17, 11: 15, 12: 12, 16: 8, 19: 12, 20: 15, 24: 14, 28: 12, 32: 5, 35: 8, 36: 12, 40: 15, 43: 12, 44: 8, 48: 10, 51: 14, 52: 17, 56: 13, 60: 9 },
};
const FIGHT = {
  bpm: 100, bars: 8,
  chords: [[0, 3, 7], [0, 3, 7], [5, 8, 12], [5, 8, 12], [-4, 0, 3], [-4, 0, 3], [-5, -1, 2], [-5, -1, 4]],
  riff: [0, 7, 3, 7, 0, 8, 3, 7],
};
function schedule() {
  if (!ctx || mode === "none") return;
  if (tracks[mode] && tracks[mode].ok) return;                                                          // a recorded track is playing
  const song = mode === "fight" ? FIGHT : FOREST, out = layers[mode], step = 60 / song.bpm / 2;       // eighth notes
  while (nextBeat < ctx.currentTime + 0.35) {
    const t = Math.max(nextBeat, ctx.currentTime + 0.02), i = beat % (song.bars * 8), bar = Math.floor(i / 8), e = i % 8, ch = song.chords[bar];
    if (mode === "forest") {
      if (e === 0 && bar % 2 === 0) pad(out, t, ch.map((s) => N(s)), step * 16, 0.05);
      if (e === 0) tone(out, t, N(ch[0] - 12), N(ch[0] - 12), step * 7, 0.12, "sine", 0.3);
      const n = song.tune[i];
      if (n !== undefined) pluck(out, t, N(n + 12), 0.1, 1.6);
      if (i === 30 || i === 62) noise(out, t, 1.6, 0.012, "bandpass", 500, 1400, 2);            // wind in the trees
    } else {
      if (e === 0) pad(out, t, ch.map((s) => N(s - 12)), step * 8, 0.055);
      tone(out, t, N(ch[0] - 24), N(ch[0] - 24), step * 0.8, e % 2 ? 0.07 : 0.13, "triangle", 0.01);       // the low pulse
      if (e === 0 || e === 3) { tone(out, t, 90, 42, 0.16, 0.3); }                                         // heartbeat
      if (e === 4) noise(out, t, 0.05, 0.05, "highpass", 5000);
      const r = song.riff[e];
      if (bar % 2 === 1 || e % 2 === 0) pluck(out, t, N(ch[0] + r + (bar >= 6 && e === 7 ? 1 : 0)), 0.06, 0.5);
    }
    nextBeat = t + step; beat++;
  }
}
function music(m) {
  wanted = m;
  if (!ctx || ctx.state !== "running" || m === mode) return;
  const t = ctx.currentTime;
  for (const k of Object.keys(layers)) { layers[k].gain.cancelScheduledValues(t); layers[k].gain.setTargetAtTime(k === m ? 1 : 0, t, k === m ? 0.5 : 0.35); }
  mode = m; beat = 0; nextBeat = t + 0.12;
  for (const [k, tr] of Object.entries(tracks)) {
    if (k === m && tr.ok) tr.el.play().catch(() => { tr.ok = false; });   // carries on where it left off
    else if (!tr.el.paused) setTimeout(() => { if (mode !== k) tr.el.pause(); }, 1500);   // after the fade-out
  }
  if (!timer) timer = setInterval(schedule, 110);
}
function unlock() {
  if (!ensure()) return;
  if (ctx.state !== "running") ctx.resume().then(() => { if (wanted !== mode) music(wanted); }).catch(() => {});
  else if (wanted !== mode) music(wanted);
}
function init(s) { settings = s; }
if (typeof document !== "undefined") document.addEventListener("visibilitychange", () => {
  if (!ctx) return;
  const tr = tracks[mode];
  if (document.hidden) { ctx.suspend(); if (tr) tr.el.pause(); }
  else if (wanted !== "none") { ctx.resume(); if (tr && tr.ok) tr.el.play().catch(() => {}); }
});

export const audio = { init, unlock, sfx, music, apply, names: () => Object.keys(SFX) };
