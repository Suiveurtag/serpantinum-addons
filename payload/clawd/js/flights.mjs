// How Clawd takes a throw, pure: pick() chooses his style in the air, landing() how he comes down.
// A style: clip (the strip played in the air), min / max (release speed, px/s), weight, spin (how he turns: 'lean' into the motion,
// 'tumble' with the hand's speed, 'nose' along his path, 'wobble', 'back' lying against the motion, or a fixed rate in deg/s),
// bounces (off the ground, like a ball), apex (he may stop at the top, look down and panic), lands ({landing strip: weight}).
export const STYLES = {
  tumble: { clip: 'fall', min: 1400, max: Infinity, weight: 2, spin: 'tumble', lands: { stumble: 2, land_face: 2, land_sit: 2, land_roll: 1 } },
  super: { clip: 'fly_super', min: 700, max: Infinity, weight: 3, spin: 'nose', lands: { land_hero: 4, land_face: 1 } },
  ball: { clip: 'fly_ball', min: 700, max: Infinity, weight: 3, spin: 1100, bounces: 3, lands: { land_roll: 3, land_tada: 1 } },
  star: { clip: 'fly_star', min: 500, max: Infinity, weight: 2, spin: 480, lands: { land_tada: 3, land_face: 1, land_sit: 1 } },
  flail: { clip: 'fly_flail', min: 250, max: Infinity, weight: 3, spin: 'wobble', lands: { stumble: 2, land_face: 2, land_sit: 2 } },
  joy: { clip: 'fly_joy', min: 250, max: 1800, weight: 3, spin: 'lean', apex: true, lands: { land_tada: 3, land_sit: 1, land: 1 } },
  swim: { clip: 'fly_swim', min: 250, max: 1200, weight: 2, spin: 'lean', apex: true, lands: { land_face: 2, land_sit: 1, land: 1 } },
  chill: { clip: 'fly_chill', min: 250, max: 1200, weight: 1.5, spin: 'back', apex: true, lands: { land_sit: 2, land_tada: 1, land: 1 } },
};
export const NAMES = Object.keys(STYLES);
// Worn out, he does not play: he flails or tumbles.
const TIRED = ['tumble', 'flail'];

function draw(weights, prev, rnd) {
  let names = Object.keys(weights);
  if (names.length > 1) names = names.filter(n => n !== prev);
  let r = rnd() * names.reduce((a, n) => a + weights[n], 0);
  for (const n of names) { r -= weights[n]; if (r < 0) return n; }
  return names.length ? names[names.length - 1] : '';
}

// His style for a throw at `speed` px/s (never state.prev when there is another); `ok(clip)` filters out what the manifest lacks. '' = a plain fall.
export function pick(speed, state, rnd, ok) {
  const tired = !!state && (state.mood === 'drowsy' || state.mood === 'exhausted'), weights = {};
  for (const [name, s] of Object.entries(STYLES))
    if (speed >= s.min && speed < s.max && (!tired || TIRED.includes(name)) && (!ok || ok(s.clip))) weights[name] = s.weight;
  return draw(weights, state && state.prev, rnd);
}

// The strip he lands with, not `prev` again; 'land' for an unknown style or when none of its own exists.
export function landing(style, prev, rnd, ok) {
  const lands = Object.prototype.hasOwnProperty.call(STYLES, style) ? STYLES[style].lands : {}, weights = {};
  for (const [clip, w] of Object.entries(lands)) if (!ok || ok(clip)) weights[clip] = w;
  return draw(weights, prev, rnd) || 'land';
}

// Degrees/s he starts turning at, signed by the throw's side; 0 for the styles that only lean (see tilt).
export function spinRate(style, vx, vy) {
  const s = STYLES[style], dir = vx >= 0 ? 1 : -1;
  if (!s) return 0;
  return typeof s.spin === 'number' ? dir * s.spin : s.spin === 'tumble' ? dir * Math.min(900, Math.hypot(vx, vy) * 0.4) : 0;
}

// The angle (deg) of a style that does not turn, at `t` seconds into the flight.
export function tilt(style, vx, vy, t) {
  const spin = STYLES[style] ? STYLES[style].spin : 'lean', dir = Math.sign(vx), clamp = (v, m) => Math.max(-m, Math.min(m, v));
  if (spin === 'nose') return dir * clamp(Math.atan2(vy, Math.max(200, Math.abs(vx))) * 180 / Math.PI, 50);
  if (spin === 'wobble') return Math.sin(t * 11) * 20;
  if (spin === 'back') return -dir * 14 + Math.sin(t * 3) * 5;
  return clamp(vx / 45 + vy / 160 * dir, 22);
}
