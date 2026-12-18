import assert from 'node:assert/strict';
import { NAMES, gap, pick, plan, suits } from '../../payload/clawd/js/acts.mjs';
import { readFileSync } from 'node:fs';

const manifest = JSON.parse(readFileSync(new URL('../../payload/clawd/sprites/clawd.json', import.meta.url))).animations;
let seed = 7;
const rnd = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;

// every special is a non-empty sequence of strips the manifest has; loop strips need a hold or a go, one-shots must end by themselves
for (const name of NAMES) {
  for (let n = 0; n < 20; n++) {
    const steps = plan(name, rnd);
    assert.ok(steps.length > 0, name);
    for (const s of steps) {
      const clip = manifest[s.clip];
      assert.ok(clip, `${name}: ${s.clip} missing`);
      if (s.go) { assert.ok(clip.loop && clip.frames > 1 && s.go.max >= s.go.min && s.go.v.length === 3, `${name}: ${s.clip} go`); continue; }
      if (clip.loop) assert.ok(s.ms > 0, `${name}: loop ${s.clip} needs a hold`);
      else assert.equal(s.ms, undefined, `${name}: one-shot ${s.clip} ends by itself`);
    }
  }
}
assert.deepEqual(plan('nope', rnd), []);
// the long activities last: 30 s at least, two minutes at most, and every strip drawn for them is played by one of them
const LONG = ['camping', 'cook', 'game', 'garden', 'paint', 'guitar', 'gym', 'tower', 'knit', 'movie', 'stars', 'zen', 'sweep', 'tree', 'snowman'];
const played = new Set();
for (const name of LONG) {
  for (let n = 0; n < 200; n++) {
    let s = 0;
    for (const step of plan(name, rnd)) {
      const clip = manifest[step.clip];
      played.add(step.clip);
      s += step.go ? step.go.min / step.go.v[1] : step.ms ? step.ms / 1000 : clip.frames / clip.fps;
    }
    assert.ok(s >= 30 && s <= 120, `${name}: ${s} s`);
  }
}
for (const name of LONG.slice(1)) for (const clip of Object.keys(manifest)) if (clip.startsWith(name + '_')) assert.ok(played.has(clip), `${clip} is never played`);
// pick never repeats the newest one, nor the recent ones while it has a choice, honours the filter, and reaches every activity
const seen = new Set();
for (let i = 0; i < 4000; i++) { const p = pick('book', rnd); assert.notEqual(p, 'book'); seen.add(p); }
assert.equal(seen.size, NAMES.length - 1);
for (let i = 0; i < 400; i++) assert.ok(!['cook', 'game', 'book'].includes(pick(['cook', 'game', 'book'], rnd)));
assert.equal(pick(['nap', 'book'], rnd, n => n === 'nap' || n === 'book'), 'nap');
assert.equal(pick('', rnd, n => n === 'nap'), 'nap');
assert.equal(pick('', rnd, () => false), '');
// the moment: the stars at night only, no garden in the dark, indoors in the rain and the snow, quiet ones when he is tired; always something to do
const left = state => NAMES.filter(n => suits(n, state));
assert.ok(!left({}).includes('stars') && left({}).includes('garden') && left({ night: true }).includes('stars') && !left({ night: true }).includes('garden'));
for (const mood of ['rain', 'snow']) assert.ok(left({ mood }).includes('cook') && !left({ mood }).includes('bike') && !left({ mood, night: true }).includes('stars'));
for (const state of [{ mood: 'drowsy' }, { mood: 'exhausted' }, { sleepy: true }]) assert.ok(left(state).includes('book') && !left(state).includes('gym'));
for (const mood of ['', 'rain', 'snow', 'drowsy', 'exhausted']) for (const sleepy of [false, true]) for (const night of [false, true]) assert.ok(left({ mood, sleepy, night }).length >= 5, `${mood} ${sleepy} ${night}`);
for (let i = 0; i < 200; i++) assert.ok(suits(pick('', rnd, null, { mood: 'rain', night: true }), { mood: 'rain', night: true }));
// Christmas: the fir and the snowman only then; the snowman out in the snow, not in the rain; the fir indoors whatever the weather
for (const state of [{}, { mood: 'snow' }, { night: true }]) assert.ok(!left(state).includes('tree') && !left(state).includes('snowman'));
assert.ok(left({ christmas: true }).includes('tree') && left({ christmas: true }).includes('snowman'));
assert.ok(left({ christmas: true, mood: 'snow' }).includes('snowman') && left({ christmas: true, mood: 'rain' }).includes('tree') && !left({ christmas: true, mood: 'rain' }).includes('snowman'));
assert.ok(!left({ christmas: true, sleepy: true }).includes('tree'));   // too tired for it
let merry = 0;
for (let i = 0; i < 2000; i++) if (['tree', 'snowman'].includes(pick('', rnd, null, { christmas: true }))) merry++;
assert.ok(merry > 150, `Christmas ones: ${merry}`);
// the faster his speed setting, the shorter the wait
const wait = speed => { let t = 0; for (let i = 0; i < 300; i++) t += gap(speed, rnd); return t / 300; };
assert.ok(wait('active') < wait('normal') && wait('normal') < wait('calm') && gap('nope', () => 0) === gap('normal', () => 0));
console.log('CLAWD_ACTS_PASS');
