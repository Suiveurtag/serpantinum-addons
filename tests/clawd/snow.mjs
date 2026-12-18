import assert from 'node:assert/strict';
import { HOOKS, NAMES, NEEDS, STANCES, aim, capLevel, choose, depth, hidden, hooks, landForce, lift, lob, paw, plan, pose, stanceOf, wade } from '../../payload/clawd/js/snow.mjs';
import { readFileSync } from 'node:fs';

const manifest = JSON.parse(readFileSync(new URL('../../payload/clawd/sprites/clawd.json', import.meta.url))).animations;
let seed = 5;
const rnd = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;

// every game is a sequence of strips the manifest has; loops are held, one-shots end by themselves; each one ends back on his feet
for (const name of NAMES) {
  for (let n = 0; n < 30; n++) {
    const steps = plan(name, rnd);
    assert.ok(steps.length > 0, name);
    for (const s of steps) {
      const clip = manifest[s.clip];
      assert.ok(clip && !clip.w, `${name}: ${s.clip}`);
      if (clip.loop) assert.ok(s.ms > 0, `${name}: loop ${s.clip} needs a hold`);
      else assert.equal(s.ms, undefined, `${name}: ${s.clip} ends by itself`);
    }
    assert.ok(!manifest[steps[steps.length - 1].clip].loop, `${name} ends on a one-shot`);
    // a snowball is made before it is thrown, every time
    const clips = steps.map(s => s.clip);
    clips.forEach((c, i) => { if (c === 'snow_throw') assert.equal(clips[i - 1], 'snow_scoop'); });
  }
}
assert.deepEqual(plan('nope', rnd), []);
// the frames that act on the snow exist, on strips the games play
const played = new Set(NAMES.flatMap(n => [0, 0.99].flatMap(r => plan(n, () => r).map(s => s.clip))));
for (const [clip, frames] of Object.entries(HOOKS)) {
  assert.ok(played.has(clip), clip);
  for (const f of Object.keys(frames)) assert.ok(Number(f) < manifest[clip].frames, `${clip} ${f}`);
}
assert.deepEqual(hooks('snow_throw', 2), ['throw']);
assert.deepEqual(hooks('snow_throw', 1), []);
assert.deepEqual(hooks('idle', 0), []);
assert.deepEqual(hooks('toString', 0), []);

// how he stands: deeper head first, on his back wider, slowly deeper when he stands still
assert.equal(stanceOf('act', 'snow_stuck', 0), 'dive');
assert.equal(stanceOf('act', 'snow_dive', 1), 'stand');
assert.equal(stanceOf('act', 'snow_pop', 3), 'stand');
assert.equal(stanceOf('sit', 'sit', 0), 'sit');
assert.equal(stanceOf('idle', 'idle', 0), 'stand');
assert.ok(STANCES.dive.sink > STANCES.stand.sink && STANCES.dive.give === 1);
const p = pose('eDP-1', 100.4, 1080, 4, true, 'stand', 0);
assert.deepEqual(p, { output: 'eDP-1', x: 100, y: 1080, w: 44, grounded: true, give: 0.5, sink: 12 });
assert.ok(pose('eDP-1', 0, 0, 4, true, 'stand', 30000).give > p.give && pose('eDP-1', 0, 0, 4, true, 'stand', 1e9).give <= 0.8);
assert.equal(pose('eDP-1', 0, 0, 4, true, 'dive', 1e9).give, 1);
assert.ok(pose('eDP-1', 0, 0, 4, true, 'angel', 0).w > p.w && pose('eDP-1', 0, 0, 4, 0, 'nope', 0).grounded === false);

// the footing: he stands on the trodden snow, the rest of it round his legs; cut off only when the snow is drawn under him
const f = { snow: true, surface: 30, feet: 18, layer: 'overlay' };
assert.equal(lift(f), 18);
assert.equal(depth(f), 12);
assert.equal(hidden(f), 0);
assert.equal(hidden({ ...f, layer: 'bottom' }), 12);
assert.equal(lift({ ...f, snow: false }) + depth({ ...f, snow: false }) + lift(null) + depth(null) + hidden(null), 0);
assert.ok(wade(0) === 1 && wade(3) < 1 && wade(100) === 0.55);

// the games the snow allows: none in a dusting, all in a deep drift, never the same twice in a row, a dive walks to the drift
assert.deepEqual(choose({ depth: 0.5, drift: null, recent: [] }, rnd), { name: '', walk: 0 });
const seen = new Set();
for (let i = 0; i < 2000; i++) seen.add(choose({ depth: 10, recent: [] }, rnd).name);
assert.deepEqual([...seen].sort(), [...NAMES].sort());
for (let i = 0; i < 300; i++) assert.notEqual(choose({ depth: 10, recent: ['dive'] }, rnd).name, 'dive');
for (let i = 0; i < 300; i++) assert.ok(['snowball', ''].includes(choose({ depth: NEEDS.snowball, recent: [] }, rnd).name));
let walks = 0;
for (let i = 0; i < 1000; i++) {
  const c = choose({ depth: 2, drift: { dx: -400, depth: 12 }, recent: [] }, rnd);
  if (c.name === 'dive') { assert.equal(c.walk, -400); walks++; }
  else assert.equal(c.walk, 0);
}
assert.ok(walks > 100, `dives: ${walks}`);
assert.ok(!['dive'].includes(choose({ depth: 2, drift: { dx: 2000, depth: 12 }, recent: ['snowball'] }, () => 0.99).name));

// where the snowball goes: at the glass (the cursor when it is near), or lobbed along the ground, always on his display
const area = { x: 0, y: 44, w: 1920, floor: 1080 };
let screen = 0, cursor = 0;
for (let i = 0; i < 2000; i++) {
  const from = { x: 200 + rnd() * 1500, y: 1040 };
  const a = aim(from, area, { x: 900, y: 500 }, { x: 1500, depth: 30 }, rnd);
  assert.ok(a.dir === 1 || a.dir === -1);
  if (a.what === 'screen') {
    screen++;
    const near = Math.hypot(900 - from.x, 500 - from.y) < 900;
    if (near) { assert.deepEqual([a.tx, a.ty], [900, 500]); cursor++; }
    assert.ok(a.flight >= 0.5 && a.flight <= 1.2 && a.tx >= area.x && a.tx < area.x + area.w && a.ty >= area.y && a.ty < area.floor);
  } else {
    assert.equal(a.what, 'throw');
    assert.ok(a.vy < 0 && Math.sign(a.vx) === a.dir && Math.hypot(a.vx, a.vy) <= 1701, JSON.stringify(a));
  }
}
assert.ok(screen > 700 && cursor > 0.9 * screen, `screen: ${screen}, at the cursor: ${cursor}`);
const far = aim({ x: 960, y: 1040 }, area, null, null, () => 0.9);
assert.equal(far.what, 'throw');
// the lob reaches its mark (gravity, no drag; the 10 % extra makes up for the drag)
for (const [dx, dy] of [[300, 40], [-600, 40], [900, 0]]) {
  const v = lob(dx, dy, 0.7), vx = v.vx / 1.1, vy = v.vy / 1.1, t = dx / vx;
  assert.ok(Math.abs(vy * t + 1250 * t * t - dy) < 2, `${dx} ${dy}`);
}
assert.deepEqual(paw(100, 200, 4, false), { x: 180, y: 214 });
assert.deepEqual(paw(100, 200, 4, true), { x: 104, y: 214 });

// snow piles up on his hat while it snows; he lands harder the faster he falls
assert.deepEqual([0, 12, 35, 75, 1e6].map(capLevel), [0, 1, 2, 3, 3]);
assert.ok(landForce(0) === 0.15 && landForce(1800) === 1 && landForce(1e5) === 1.4);
console.log('CLAWD_SNOW_PASS');
