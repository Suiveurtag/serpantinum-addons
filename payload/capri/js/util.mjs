// capri-desktop src/renderer/js/util.js (licence in ../LICENSE), for QML's JavaScript engine: it has
// no setTimeout, requestAnimationFrame, performance or matchMedia, so they live here, driven by
// pump() from one demand-driven QML Timer (CapriEngine.qml). Only what Capri's body, fx and forms use.

const T0 = Date.now();
export const performance = { now: () => Date.now() - T0 };

const FRAME_MS = 1000 / 60;
let timers = [];
let frames = [];
let frameDue = Infinity;
let wake = null;

// CapriEngine.qml registers its scheduler callback so new work can wake the host timer early.
export function setWake(fn) { wake = fn; }
function notify() { if (wake) wake(); }

export function setTimeout(fn, ms = 0) {
  const t = { at: performance.now() + Math.max(0, Number(ms) || 0), fn };
  timers.push(t);
  notify();
  return t;
}
export function clearTimeout(t) {
  if (!t) return;
  t.cancelled = true;
  const i = timers.indexOf(t);
  if (i >= 0) {
    timers.splice(i, 1);
    notify();
  }
}
export function requestAnimationFrame(fn) {
  frames.push(fn);
  if (frameDue === Infinity) frameDue = performance.now() + FRAME_MS;
  notify();
}

// How long the host timer may sleep before the next timeout or animation frame is due.
export function nextDelay() {
  const now = performance.now();
  let next = Infinity;
  for (let i = 0; i < timers.length; i++) if (timers[i].at < next) next = timers[i].at;
  if (frames.length && frameDue < next) next = frameDue;
  return next === Infinity ? Infinity : Math.max(0, next - now);
}

// One tick of the host clock: due timeouts, then this frame's callbacks.
export function pump() {
  const now = performance.now();
  if (timers.length) {
    const due = [];
    let keep = 0;
    for (let i = 0; i < timers.length; i++) {
      const t = timers[i];
      if (t.at <= now) due.push(t);
      else timers[keep++] = t;
    }
    timers.length = keep;
    for (let i = 0; i < due.length; i++) {
      const t = due[i];
      if (t.interval) {
        t.at = now + t.interval;
        timers.push(t);
      }
      t.fn();
    }
  }
  if (frames.length) {
    const run = frames;
    frames = [];
    frameDue = Infinity;
    for (let i = 0; i < run.length; i++) run[i](now);
  }
}
// Capri turned off: nothing left to call into destroyed QML items.
export function reset() {
  timers = [];
  frames = [];
  frameDue = Infinity;
}

// async/await is missing too: co(generator) runs a generator that yields promises, as an async function would.
export function co(it) {
  return new Promise((resolve, reject) => {
    const step = (ok, value) => {
      let r;
      try {
        r = ok ? it.next(value) : it.throw(value);
      } catch (error) {
        reject(error);
        return;
      }
      if (r.done) resolve(r.value);
      else Promise.resolve(r.value).then((v) => step(true, v), (e) => step(false, e));
    };
    step(true);
  });
}

export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
export const rand = (a, b) => a + Math.random() * (b - a);
export const pick = (list) => list[Math.floor(Math.random() * list.length)];
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;

export const ease = {
  linear: (t) => t,
  out: (t) => 1 - Math.pow(1 - t, 4),               // power4.out
  in: (t) => t * t * t,
  inOut: (t) => (t < 0.5 ? 8 * t * t * t * t : 1 - Math.pow(-2 * t + 2, 4) / 2),
};

// The shell's performance mode stands in for prefers-reduced-motion (set by CapriEngine.qml).
export const reducedMotion = { matches: false };

// localStorage stand-in, backed by the shell's Config (set by CapriEngine.qml).
export const storage = { getItem: () => null, setItem: () => {} };

// the local date, YYYY-MM-DD
export const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

// Tweens a set of numeric props on `target`. Values are read by the stepped render loop,
// so the result lands on whole drawing frames like cel animation.
export function tween(target, to, ms, easing = ease.out) {
  const from = {};
  for (const k of Object.keys(to)) from[k] = target[k];
  const start = performance.now();
  return new Promise((resolve) => {
    if (ms <= 0) {
      Object.assign(target, to);
      resolve();
      return;
    }
    const tick = () => {
      const t = Math.min(1, (performance.now() - start) / ms);
      const e = easing(t);
      for (const k of Object.keys(to)) target[k] = lerp(from[k], to[k], e);
      if (t < 1) requestAnimationFrame(tick);
      else resolve();
    };
    requestAnimationFrame(tick);
  });
}

// Intervals share the existing body clock and are destroyed with it.
export function setInterval(fn, ms) { const t = setTimeout(fn, ms); t.interval = ms; return t; }
export const clearInterval = clearTimeout;
export const fmt = (str, vars = {}) => String(str).replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? '');
export const basename = (p = '') => String(p).replace(/[\\/]+$/, '').split(/[\\/]/).pop() || '';
export function duration(ms, lang = 'en') {
  const s = Math.max(0, Math.round(ms / 1000)), m = Math.floor(s / 60), ss = String(s % 60).padStart(2, '0');
  if (s < 60) return `${s} ${lang === 'ru' ? 'с' : 's'}`;
  if (m < 60) return lang === 'en' ? `${m}m ${ss}s` : lang === 'ru' ? `${m} мин ${ss} с` : `${m} min ${ss}`;
  return `${Math.floor(m / 60)} ${lang === 'ru' ? 'ч' : 'h'} ${String(m % 60).padStart(2, '0')}`;
}
export function pluralCategory(n, lang) {
  if (lang === 'ru') return n % 10 === 1 && n % 100 !== 11 ? 'one' : n % 10 >= 2 && n % 10 <= 4 && !(n % 100 >= 12 && n % 100 <= 14) ? 'few' : 'many';
  return n === 1 || ((lang === 'fr' || lang === 'pt') && n === 0) ? 'one' : 'other';
}
