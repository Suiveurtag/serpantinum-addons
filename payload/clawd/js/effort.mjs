// Clawd's colour by the lead session's effort, pure: which tint his body gets while he works (shaders/tint.frag modes),
// and the colour of the spinner line over his head. Claude's colours are the surge helpers' (ClawdSurge.qml).
// Modes: 0 flat, 1 glint sweeping, 2 flowing rainbow, 3 electric, 4 gold with sparkles, 5 space with stars,
// 6 infinity (Codex's persistent effort, past ultra): a galaxy and endless figure-eight comets, an infinity halo.
// Plain loops only: Qt's JS engine lacks some Array statics.
export const RAINBOW = ['#FF9E7A', '#FFD966', '#8FE3A0', '#9BD3FF', '#C9B5FF', '#FF9CB0'];
const GOLD = ['#FFD34D', '#FFF2B8'];
const SPACE = ['#9B7BFF', '#6FB6FF'];
export const INFINITY = ['#7AF0FF', '#B48CFF', '#FF8AD8', '#FFE29A'];

const CLAUDE = {
  low: { mode: 0, color: '#FFC107' },
  medium: { mode: 0, color: '#4EBA65' },
  high: { mode: 0, color: '#B1B9F9' },
  xhigh: { mode: 1, color: '#AF87FF' },
  max: { mode: 2, color: '#FFB38A' },
  ultracode: { mode: 3, color: '#9BF6FF' },
};
const FAKE_ULTRACODE = { mode: 3, color: '#EB83FF' };     // Claude with 2 or more sub-agents working at once
const CODEX = {
  low: { mode: 0, color: '#FFFFFF' },
  medium: { mode: 0, color: '#ACFFD8' },
  high: { mode: 0, color: '#0093FF' },
  xhigh: { mode: 0, color: '#FF6363' },
  max: { mode: 4, color: '#FFD34D' },
  ultra: { mode: 5, color: '#7A5CFF' },
  persistent: { mode: 6, color: '#B48CFF' },
};
const ALIASES = { light: 'low', extra_high: 'xhigh', 'extra-high': 'xhigh', ultra_code: 'ultracode', persist: 'persistent' };

// {mode, color} for an agent ('claude' | 'codex'), its effort and the number of sub-agents running; null = keep his own colour.
export function style(agent, effort, subCount) {
  let key = String(effort || '').toLowerCase();
  if (ALIASES[key]) key = ALIASES[key];
  if (agent === 'codex') return CODEX[key] || null;
  if (agent !== 'claude') return null;
  if (key !== 'ultracode' && subCount >= 2) return FAKE_ULTRACODE;
  return CLAUDE[key] || null;
}

// The spinner colour for a style at step i (the glyph and the verb): the flowing and sparkling modes cycle.
export function textColor(st, i) {
  if (!st) return '';
  const n = Math.max(0, Math.floor(i || 0));
  if (st.mode === 2) return RAINBOW[n % RAINBOW.length];
  if (st.mode === 4) return GOLD[n % 2];
  if (st.mode === 5) return SPACE[n % 2];
  if (st.mode === 6) return INFINITY[n % INFINITY.length];
  return st.color;
}

// The show when he changes into a look (ClawdOverlay.qml, shaders/shift.frag): power 0..1 grows with the effort, life in s,
// wipeFrom..wipeTo the seconds over which the new colour washes over his body, theme which extras it gets. Three sizes:
// low to xhigh burst at once (xhigh has a glint of its own, theme 1); max, ultracode and ultra charge up, then detonate at
// bang s into their own emblem around him (theme = their mode); infinity (persistent) does it over the whole screen (super).
// kick 0..1 is how hard the detonation shakes and stretches him.
const RANK = { low: 0.15, medium: 0.3, high: 0.45, xhigh: 0.6, max: 0.75, ultracode: 0.9, ultra: 0.9, persistent: 1 };
export function power(st) {
  if (!st) return 0;
  if (st.mode === FAKE_ULTRACODE.mode && st.color === FAKE_ULTRACODE.color) return 0.85;
  for (const table of [CLAUDE, CODEX]) {
    for (const key in table) if (table[key].mode === st.mode && table[key].color === st.color) return RANK[key];
  }
  return 0.3;
}
export function shift(st) {
  if (!st) return null;
  if (st.mode === 6) return { power: 1, super: true, theme: 6, bang: 0.9, kick: 1, life: 3.6, wipeFrom: 0.62, wipeTo: 1.0 };
  const p = power(st);
  if (st.mode >= 2) return { power: p, super: false, theme: st.mode, bang: 0.6, kick: 0.7, life: 1.7 + p, wipeFrom: 0.42, wipeTo: 0.72 };
  const extra = p === RANK.xhigh;
  return { power: p, super: false, theme: extra ? 1 : 0, bang: 0, kick: 0, life: extra ? 1.4 : 0.55 + 1.05 * p, wipeFrom: 0, wipeTo: 0.2 + 0.3 * p };
}

// The blast when a throw sends him off the screen (ClawdSmash.qml, shaders/smash.frag): theme 0 his own, 1 xhigh's, a bit
// more of the same, 2..6 the top looks' own (their mode); life in s, scale of the blast, shake = the camera's, in s.
const BLASTS = {
  1: { theme: 1, life: 1.35, scale: 1.08, shake: 0.5 },
  2: { theme: 2, life: 1.95, scale: 1.1, shake: 0.5 },
  3: { theme: 3, life: 1.5, scale: 1.15, shake: 0.65 },
  4: { theme: 4, life: 1.95, scale: 1.1, shake: 0.55 },
  5: { theme: 5, life: 2.0, scale: 1.15, shake: 0.6 },
  6: { theme: 6, life: 2.9, scale: 1.2, shake: 0.7 },
};
// color = the one hue the whole blast is drawn in: the look's, deepened, as the pastels would all burn to the same white.
// '' without a look: his own fire. The rainbow, gold, space and infinity blasts bring their own palettes.
const BLAST_COLORS = {
  '#FFC107': '#FFC400', '#4EBA65': '#12D84A', '#B1B9F9': '#2E62FF', '#AF87FF': '#A020FF',
  '#9BF6FF': '#00DCFF', '#EB83FF': '#FF1FC0',
  '#FFFFFF': '#D5DEE8', '#ACFFD8': '#00E6AC', '#0093FF': '#0088FF', '#FF6363': '#FF1E2D',
};
export function smash(st) {
  const theme = !st ? 0 : st.mode >= 2 ? st.mode : power(st) === RANK.xhigh ? 1 : 0;
  const blast = BLASTS[theme] || { theme: 0, life: 1.35, scale: 1, shake: 0.45 };
  return Object.assign({ color: st ? BLAST_COLORS[st.color] || st.color : '' }, blast);
}

// Whether the style has particles around him (electric, gold, space, infinity).
export function sparks(st) { return !!st && st.mode >= 3; }

// A readable, continuous miniature of the body shader for the settings labels.
export function labelColor(st, x, time) {
  if (!st) return '#D97757';
  const t = time || 0;
  const mix = (a, b, f) => {
    f = Math.max(0, Math.min(1, f));
    let out = '#';
    for (let i = 1; i < 7; i += 2) {
      const v = Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - f) + parseInt(b.slice(i, i + 2), 16) * f);
      out += ('0' + v.toString(16)).slice(-2);
    }
    return out;
  };
  const palette = (colors, phase) => {
    const p = ((phase % colors.length) + colors.length) % colors.length;
    const i = Math.floor(p), f = p - i;
    return mix(colors[i], colors[(i + 1) % colors.length], f * f * (3 - 2 * f));
  };
  const band = (speed, width) => Math.max(0, 1 - Math.abs(x - ((t * speed) % 1.6 - 0.3)) / width);
  if (st.mode === 1) return mix(st.color, '#FFFFFF', band(0.33, 0.18) * 0.9);
  if (st.mode === 2) return palette(RAINBOW, x * 2 - t * 1.2);
  if (st.mode === 3) return mix(st.color, '#FFFFFF', Math.pow(band(0.8, 0.12), 2) * 0.85);
  if (st.mode === 4) return mix(st.color, '#FFF2B8', band(0.4, 0.2) * 0.8);
  if (st.mode === 5) return palette(['#9B7BFF', '#6FB6FF', '#D6C7FF'], x * 1.5 - t * 0.35);
  if (st.mode === 6) return palette(INFINITY, x * 2 - t * 0.45);
  return st.color;
}
