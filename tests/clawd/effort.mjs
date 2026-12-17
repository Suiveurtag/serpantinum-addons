import assert from 'node:assert/strict';
import { style, textColor, sparks, power, shift, smash, RAINBOW, INFINITY } from '../../payload/clawd/js/effort.mjs';

// Claude: the surge helpers' colours
assert.deepEqual(style('claude', 'low', 0), { mode: 0, color: '#FFC107' });
assert.deepEqual(style('claude', 'medium', 0), { mode: 0, color: '#4EBA65' });
assert.deepEqual(style('claude', 'high', 0), { mode: 0, color: '#B1B9F9' });
assert.deepEqual(style('claude', 'xhigh', 0), { mode: 1, color: '#AF87FF' });
assert.equal(style('claude', 'max', 0).mode, 2);
assert.deepEqual(style('claude', 'ultracode', 0), { mode: 3, color: '#9BF6FF' });
// fake ultracode: 2+ sub-agents, same effects in #EB83FF; the real one wins; one sub-agent changes nothing
assert.deepEqual(style('claude', 'medium', 2), { mode: 3, color: '#EB83FF' });
assert.deepEqual(style('claude', 'low', 5), { mode: 3, color: '#EB83FF' });
assert.deepEqual(style('claude', 'ultracode', 3), { mode: 3, color: '#9BF6FF' });
assert.deepEqual(style('claude', 'medium', 1), { mode: 0, color: '#4EBA65' });
// Codex
assert.equal(style('codex', 'low', 0).color, '#FFFFFF');
assert.equal(style('codex', 'light', 0).color, '#FFFFFF');
assert.equal(style('codex', 'medium', 0).color, '#ACFFD8');
assert.equal(style('codex', 'high', 0).color, '#0093FF');
assert.equal(style('codex', 'xhigh', 0).color, '#FF6363');
assert.equal(style('codex', 'max', 0).mode, 4);
assert.equal(style('codex', 'ultra', 0).mode, 5);
assert.deepEqual(style('codex', 'persistent', 0), { mode: 6, color: '#B48CFF' });
assert.equal(style('codex', 'PERSISTENT', 0).mode, 6);
assert.equal(style('codex', 'persist', 0).mode, 6);
assert.equal(style('claude', 'persistent', 0), null);   // Codex only
assert.equal(style('codex', 'medium', 4).color, '#ACFFD8');   // sub-agents only matter for Claude
// unknown: nothing
assert.equal(style('claude', '', 0), null);
assert.equal(style('claude', undefined, 0), null);
assert.equal(style('claude', 'turbo', 0), null);
assert.equal(style('codex', 'turbo', 0), null);
assert.equal(style('gemini', 'high', 0), null);
assert.equal(style('claude', 'HIGH', 0).color, '#B1B9F9');
// spinner colour
assert.equal(textColor(null, 0), '');
assert.equal(textColor(style('claude', 'high', 0), 7), '#B1B9F9');
assert.equal(textColor(style('claude', 'max', 0), 0), RAINBOW[0]);
assert.equal(textColor(style('claude', 'max', 0), 7), RAINBOW[1]);
assert.notEqual(textColor(style('codex', 'max', 0), 0), textColor(style('codex', 'max', 0), 1));
assert.notEqual(textColor(style('codex', 'ultra', 0), 0), textColor(style('codex', 'ultra', 0), 1));
for (let i = 0; i < 8; i++) assert.equal(textColor(style('codex', 'persistent', 0), i), INFINITY[i % INFINITY.length]);
// particles
assert.equal(sparks(style('claude', 'high', 0)), false);
assert.equal(sparks(style('claude', 'xhigh', 0)), false);
assert.equal(sparks(style('claude', 'ultracode', 0)), true);
assert.equal(sparks(style('codex', 'max', 0)), true);
assert.equal(sparks(style('codex', 'persistent', 0)), true);
assert.equal(sparks(null), false);
// the colour-change show grows with the effort; persistent gets the super show
const order = [style('claude', 'low', 0), style('claude', 'medium', 0), style('claude', 'high', 0), style('claude', 'xhigh', 0),
  style('claude', 'max', 0), style('claude', 'medium', 2), style('claude', 'ultracode', 0), style('codex', 'persistent', 0)];
for (let i = 1; i < order.length; i++) assert.ok(power(order[i]) > power(order[i - 1]), 'power rises at ' + i);
assert.ok(power(style('codex', 'ultra', 0)) > power(style('codex', 'max', 0)));
assert.equal(power(null), 0);
assert.equal(shift(null), null);
assert.equal(shift(style('claude', 'max', 0)).super, false);
assert.ok(shift(style('claude', 'max', 0)).life > shift(style('claude', 'low', 0)).life);
assert.equal(shift(style('codex', 'persistent', 0)).super, true);
assert.ok(shift(style('codex', 'persistent', 0)).life > shift(style('codex', 'ultra', 0)).life);
assert.equal(shift(style('claude', 'high', 0)).theme, 0);
// xhigh has its own glint, both agents, and still bursts at once
for (const agent of ['claude', 'codex']) {
  assert.equal(shift(style(agent, 'xhigh', 0)).theme, 1);
  assert.equal(shift(style(agent, 'xhigh', 0)).bang, 0);
}
// max, ultracode and ultra charge then detonate, shorter than persistent; the new colour washes in across the blast
for (const st of [style('claude', 'max', 0), style('claude', 'ultracode', 0), style('claude', 'medium', 2), style('codex', 'max', 0), style('codex', 'ultra', 0)]) {
  const sh = shift(st), top = shift(style('codex', 'persistent', 0));
  assert.ok(sh.bang > 0 && sh.bang < top.bang && sh.kick < top.kick && sh.life < top.life);
  assert.ok(sh.wipeFrom < sh.bang && sh.wipeTo > sh.bang);
}
assert.equal(shift(style('claude', 'max', 0)).theme, 2);
assert.equal(shift(style('claude', 'ultracode', 0)).theme, 3);
assert.equal(shift(style('claude', 'medium', 2)).theme, 3);
assert.equal(shift(style('codex', 'max', 0)).theme, 4);
assert.equal(shift(style('codex', 'ultra', 0)).theme, 5);
// the blast off a screen edge: his own up to high, a bit more at xhigh, one of their own for the top efforts
const blasts = [[null, 0], [style('claude', 'low', 0), 0], [style('claude', 'high', 0), 0], [style('codex', 'high', 0), 0],
  [style('claude', 'xhigh', 0), 1], [style('codex', 'xhigh', 0), 1], [style('claude', 'max', 0), 2], [style('claude', 'ultracode', 0), 3],
  [style('claude', 'medium', 2), 3], [style('codex', 'max', 0), 4], [style('codex', 'ultra', 0), 5], [style('codex', 'persistent', 0), 6]];
for (const [st, theme] of blasts) {
  assert.equal(smash(st).theme, theme);
  assert.ok(smash(st).life > smash(st).shake && smash(st).scale >= 1);
}
// each look blasts in a colour of its own; without one, his own fire
assert.equal(smash(null).color, '');
const tints = [['claude', 'low'], ['claude', 'medium'], ['claude', 'high'], ['claude', 'xhigh'], ['claude', 'ultracode'],
  ['codex', 'low'], ['codex', 'medium'], ['codex', 'high'], ['codex', 'xhigh']].map(([a, e]) => smash(style(a, e, 0)).color);
tints.push(smash(style('claude', 'medium', 2)).color);
assert.equal(new Set(tints).size, tints.length);
assert.ok(tints.every(c => /^#[0-9A-F]{6}$/.test(c)));
console.log('CLAWD_EFFORT_PASS');
