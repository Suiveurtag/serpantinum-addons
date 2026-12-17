import assert from 'node:assert/strict';
import { NAMES, STYLES, landing, pick, spinRate, tilt } from '../../payload/clawd/js/flights.mjs';
import { readFileSync } from 'node:fs';

const manifest = JSON.parse(readFileSync(new URL('../../payload/clawd/sprites/clawd.json', import.meta.url))).animations;
let seed = 7;
const rnd = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;

// a pose loops for as long as he flies, a landing ends by itself; all on the pet's own canvas and default grip: he never jumps
for (const [name, s] of Object.entries(STYLES)) {
  assert.ok(manifest[s.clip] && manifest[s.clip].loop, `${name}: ${s.clip}`);
  assert.ok(Object.keys(s.lands).length > 1, name);
  for (const clip of [s.clip, ...Object.keys(s.lands)]) assert.ok(!manifest[clip].w && !manifest[clip].grip, clip);
  for (const clip of Object.keys(s.lands)) assert.equal(manifest[clip].loop, false, clip);
}

// every speed has several styles, none twice in a row, all of them in range; every style is reachable
const seen = new Set();
for (const speed of [250, 600, 1000, 1500, 3000]) {
  let prev = '';
  const here = new Set();
  for (let i = 0; i < 1000; i++) {
    const n = pick(speed, { mood: '', prev }, rnd);
    assert.notEqual(n, prev);
    assert.ok(speed >= STYLES[n].min && speed < STYLES[n].max, `${n} at ${speed}`);
    here.add(n); seen.add(n); prev = n;
  }
  assert.ok(here.size >= 3, `${speed}: ${[...here]}`);
}
assert.equal(seen.size, NAMES.length);
for (let i = 0; i < 200; i++) assert.ok(['tumble', 'flail'].includes(pick(2000, { mood: 'exhausted' }, rnd)));
assert.equal(pick(100, {}, rnd), '');
assert.equal(pick(1000, {}, rnd, () => false), '');

// landings: its own ones, not the last one again; a plain land when there is none
for (let i = 0; i < 200; i++) assert.ok(!['land_roll'].includes(landing('ball', 'land_roll', rnd)));
assert.equal(landing('', '', rnd), 'land');
assert.equal(landing('ball', '', rnd, () => false), 'land');

// he turns the way he is thrown; leaning stays bounded
assert.equal(spinRate('ball', -500, 0), -spinRate('ball', 500, 0));
assert.equal(spinRate('joy', 500, 0), 0);
for (const n of NAMES) for (const vx of [-3600, 0, 3600]) for (const vy of [-3600, 0, 2400]) assert.ok(Math.abs(tilt(n, vx, vy, 1.3)) <= 50, n);
assert.ok(tilt('super', 500, 500, 0) > 0 && tilt('super', -500, 500, 0) < 0);
console.log('CLAWD_FLIGHTS_PASS');
