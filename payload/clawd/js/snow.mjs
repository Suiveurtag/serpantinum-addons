// Clawd in Snow Hush's snow (lot 14, Clawd.snowPlay), pure. The engine tells how the snow lies under him (SnowHush.footing: px up
// from what he stands on: surface, the snow's top over his feet; feet, the trodden snow they rest on; drift [x, depth], the deepest
// snow along the ground; snowing 0..1); he tells it where he stands (pose) and what he does in it (the acts his strips' frames call
// for, HOOKS). Global logical px, y down; a cell is one of his pixels (Clawd.unit).

// His games, played like his activities (js/acts.mjs steps): only in snow deep enough for them (NEEDS, cells under him).
export const NAMES = ['snowball', 'angel', 'dive', 'dig'];
export const NEEDS = { snowball: 1.5, angel: 2.5, dive: 5, dig: 3 };
const WEIGHT = { snowball: 4, angel: 2, dive: 2, dig: 2 };

// How he stands in it: give = the share of the fresh snow under him that gives way, sink = how far down he goes at most (cells).
export const STANCES = {
  stand: { give: 0.5, sink: 3 },
  sit: { give: 0.7, sink: 3.5 },
  dig: { give: 0.9, sink: 5 },
  angel: { give: 0.85, sink: 2.5 },
  dive: { give: 1, sink: 7 },
};

export function plan(name, rnd) {
  switch (name) {
  case 'snowball': {  // one, now and then a second at once, and a laugh
    const steps = [{ clip: 'snow_scoop' }, { clip: 'snow_throw' }];
    if (rnd() < 0.35) steps.push({ clip: 'snow_scoop' }, { clip: 'snow_throw' });
    if (rnd() < 0.4) steps.push({ clip: 'xmas_happy' });
    return steps;
  }
  case 'angel': return [{ clip: 'snow_angel_in' }, { clip: 'snow_angel', ms: 3500 + rnd() * 3000 }, { clip: 'snow_angel_out' }];
  case 'dive': return [{ clip: 'snow_dive' }, { clip: 'snow_stuck', ms: 1800 + rnd() * 1800 }, { clip: 'snow_pop' }];
  case 'dig': return [{ clip: 'snow_dig', ms: 2500 + rnd() * 2500 }, { clip: 'shake' }];
  default: return [];
  }
}

// The acts the frames of his strips call for (the pet turns each into one of the engine's, ClawdPet.snowHook):
// scoop = his paws take a ball's worth; throw = the ball leaves his paw (Snow.aim says where to); plunge = head first into it;
// flail = his legs kick powder up; burst = he pops out of it; flop = down on his back; wings = his arms sweep it; rise = up again;
// dig = a pawful flung behind him.
export const HOOKS = {
  snow_scoop: { 3: ['scoop'] },
  snow_throw: { 2: ['throw'] },
  snow_dive: { 5: ['plunge'] },
  snow_stuck: { 1: ['flail'], 3: ['flail'] },
  snow_pop: { 2: ['burst'] },
  snow_angel_in: { 4: ['flop'] },
  snow_angel: { 2: ['wings'] },
  snow_angel_out: { 2: ['rise'] },
  snow_dig: { 0: ['dig'], 2: ['dig'] },
};
export function hooks(clip, frame) {
  const table = Object.prototype.hasOwnProperty.call(HOOKS, clip) ? HOOKS[clip] : null;
  return table && table[frame] || [];
}

// How he stands in the snow for what he plays (mode, the strip and its frame).
export function stanceOf(mode, clip, frame) {
  switch (clip) {
  case 'snow_dive': return frame >= 5 ? 'dive' : 'stand';
  case 'snow_stuck': return 'dive';
  case 'snow_pop': return frame < 2 ? 'dive' : 'stand';
  case 'snow_angel_in': return frame >= 4 ? 'angel' : 'stand';
  case 'snow_angel': return 'angel';
  case 'snow_angel_out': return frame < 2 ? 'angel' : 'stand';
  case 'snow_dig': return 'dig';
  default: return ['sit', 'sleep', 'dream', 'nightmare'].indexOf(mode) >= 0 ? 'sit' : 'stand';
  }
}

// What the engine is told of him: his feet's middle (cx, cy: the level he stands on), how wide they are, whether he stands, how he
// sinks. Standing still a while, he slowly sinks deeper (still: ms since he last moved).
export function pose(output, cx, cy, unit, grounded, stance, still) {
  const s = STANCES[stance] || STANCES.stand;
  const settle = stance === 'stand' || stance === 'sit' ? Math.min(0.3, Math.max(0, still) / 60000) : 0;
  return {
    output, x: Math.round(cx), y: Math.round(cy), w: Math.round((stance === 'angel' ? 15 : 11) * unit), grounded: !!grounded,
    give: Math.round(Math.min(1, s.give + settle) * 100) / 100, sink: Math.round(s.sink * unit),
  };
}

// How high his sprite stands over his support (the trodden snow under him) and how much snow is round his legs, px.
export function lift(footing) { return footing && footing.snow ? Math.max(0, Math.min(400, Number(footing.feet) || 0)) : 0; }
export function depth(footing) { return footing && footing.snow ? Math.max(0, (Number(footing.surface) || 0) - (Number(footing.feet) || 0)) : 0; }
// Snow drawn under his layer cannot hide his legs: the overlay cuts them off instead (px off his frame's bottom).
export function hidden(footing) { return footing && footing.layer && footing.layer !== 'overlay' ? depth(footing) : 0; }
// Deep snow slows his walk (depth in cells).
export function wade(cells) { return 1 - Math.min(0.45, Math.max(0, cells) * 0.08); }

// The game for now, or '' (depth: cells of snow under him; drift: {dx: px from him, depth: cells} along the ground; recent: the
// last ones, newest last). walk: px to the drift first (a dive needs it deep).
export function choose(state, rnd) {
  const here = Number(state && state.depth) || 0, recent = state && state.recent || [], drift = state && state.drift;
  const ok = [];
  for (const name of NAMES) {
    if (recent[recent.length - 1] === name) continue;
    if (here >= NEEDS[name]) ok.push({ name, walk: 0, w: WEIGHT[name] });
    else if (name === 'dive' && drift && drift.depth >= NEEDS.dive + 1 && Math.abs(drift.dx) <= 900) ok.push({ name, walk: drift.dx, w: WEIGHT[name] });
  }
  let total = 0;
  for (const o of ok) total += o.w;
  let r = rnd() * total;
  for (const o of ok) if ((r -= o.w) < 0) return { name: o.name, walk: o.walk };
  return ok.length ? { name: ok[ok.length - 1].name, walk: ok[ok.length - 1].walk } : { name: '', walk: 0 };
}

// Where the next snowball goes. from: the paw; area: his display {x, y, w, floor}; pointer: the cursor (null: elsewhere);
// drift: {x, depth}. At the glass, at the cursor most often (screen: flight s), or lobbed along the ground, into the drift now and
// then (throw: vx, vy px/s; dir, the way he faces to throw it).
export function aim(from, area, pointer, drift, rnd) {
  const near = pointer && pointer.x >= area.x && pointer.x < area.x + area.w && pointer.y >= area.y && pointer.y < area.floor
    && Math.hypot(pointer.x - from.x, pointer.y - from.y) < 900;
  if (rnd() < (near ? 0.55 : 0.25)) {
    const tx = near ? pointer.x : area.x + area.w * (0.2 + rnd() * 0.6), ty = near ? pointer.y : area.y + (area.floor - area.y) * (0.2 + rnd() * 0.4);
    return { what: 'screen', tx: Math.round(tx), ty: Math.round(ty), flight: Math.round((0.5 + Math.min(0.7, Math.hypot(tx - from.x, ty - from.y) / 1800)) * 100) / 100,
             dir: tx < from.x ? -1 : 1 };
  }
  let tx;
  const room = (dir) => dir > 0 ? area.x + area.w - 20 - from.x : from.x - area.x - 20;
  if (drift && drift.depth > 0 && Math.abs(drift.x - from.x) > 150 && Math.abs(drift.x - from.x) < 1100 && rnd() < 0.4) tx = drift.x;
  else {
    const dir = room(1) >= room(-1) ? (rnd() < 0.75 ? 1 : -1) : (rnd() < 0.75 ? -1 : 1);
    tx = from.x + dir * Math.max(60, Math.min(room(dir), 250 + rnd() * 450));
  }
  return Object.assign({ what: 'throw' }, lob(tx - from.x, area.floor - from.y, 0.6 + rnd() * 0.25));
}

// The speed to throw a ball dx px along and dy px down (y down) at `angle` radians up: gravity 2500 px/s², a little more for the drag.
export function lob(dx, dy, angle) {
  const g = 2500, c = Math.cos(angle), t = Math.tan(angle), dist = Math.max(30, Math.abs(dx));
  const drop = Math.max(dy + dist * t, 1);
  const v = Math.max(400, Math.min(1700, Math.sqrt(g * dist * dist / (2 * c * c * drop)) * 1.1));
  const dir = dx < 0 ? -1 : 1;
  return { vx: Math.round(dir * v * c), vy: Math.round(-v * Math.sin(angle)), dir };
}

// The ball in his paw as it leaves it (snow_throw's frame 2: cell 20, 3.5 of 21 x 14, facing right), from his frame's top-left.
export function paw(fx, fy, unit, mirrored) { return { x: fx + (mirrored ? 1 : 20) * unit, y: fy + 3.5 * unit }; }

// Snow settling on his hat: seconds of snowfall to its three looks (snowcap.png), 0 = none.
export function capLevel(seconds) { return seconds >= 75 ? 3 : seconds >= 35 ? 2 : seconds >= 12 ? 1 : 0; }

// How hard he comes down into it, from his speed at touchdown (px/s).
export function landForce(vy) { return Math.round(Math.max(0.15, Math.min(1.4, (Number(vy) || 0) / 1800)) * 100) / 100; }
