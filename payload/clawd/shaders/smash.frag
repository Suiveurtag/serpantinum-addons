#version 440
// Clawd's blast KO off a screen edge (ClawdSmash.qml), on his pixel grid, cel-shaded: the contact star, the jet blown
// back into the screen (cel bands from a dark rim in to a white core, all in the hue of his effort, or fire without one) with its crackling bolts, the
// fan of spikes, the shock rings, the sparks, then the smoke that lingers once the jet is gone.
// Local frame: u runs from the exit point into the screen (uDir), v across it.
// uTheme (js/effort.mjs smash()) picks the blast of his effort: 0 the one above; 1 xhigh, the same with two side jets, a
// helix round the jet and one more ring; the top efforts have their own: 2 Claude max, a rainbow jet, a rainbow arch and
// confetti; 3 ultracode, lightning across the screen and arcs crawling along its edge; 4 Codex max, sun rays and gold coins
// bouncing on the floor; 5 Codex ultra, an implosion, then a warp jump, a nebula and planets thrown out; 6 persistent, an
// infinity sign blown out of the edge with comets racing on it, which collapses and pops.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 uSize;     // px
    vec2 uOrigin;   // exit point, px
    vec2 uDir;      // unit, into the screen
    vec4 uColor;    // the hue of his effort's blast (or his own orange)
    float uTime;    // s since the blast, < 0 before it
    float uPixel;   // his pixel, px: everything snaps to it
    float uSeed;    // 0..1, a different blast every time
    float uLow;     // reduced motion: a short glint only
    float uScale;   // blast size, 0.3 (just hard enough for a KO) to 1.2 (thrown as hard as it goes), more for the top efforts
    float uTheme;   // 0..6, see above
    float uFire;    // 1 = no effort: his own fire, crimson to yellow
};

const float PI = 3.14159265;
const float TAU = 6.2831853;
const vec3 WHITE = vec3(1.0, 0.99, 0.93), YELLOW = vec3(1.0, 0.86, 0.36), ORANGE = vec3(1.0, 0.6, 0.2);
const vec3 CRIMSON = vec3(1.0, 0.17, 0.36), INK = vec3(0.16, 0.05, 0.14);

// this pixel and the blast's measures, set once by main()
vec2 g, p, n;                  // the snapped pixel, the same from the exit point, the unit vector across the blast
float u, v, t;
float S, reach, size;          // the screen's short side, how far the blast goes, its thickness (px)

float hash1(float n) { return fract(sin(n * 127.1 + uSeed * 311.7) * 43758.5453); }
float hash(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
float fbm(vec2 p) {
    float v = 0.0, a = 0.5;
    for (int i = 0; i < 3; i++) { v += a * noise(p); p = p * 2.07 + vec2(17.1, 9.2); a *= 0.5; }
    return v / 0.875;
}
float ease(float x) { x = clamp(x, 0.0, 1.0); return 1.0 - (1.0 - x) * (1.0 - x) * (1.0 - x); }
float fill(float sd) { return clamp(0.5 - sd / max(uPixel, 1.0), 0.0, 1.0); }  // signed distance px -> coverage
void over(inout vec4 acc, vec3 c, float a) { a = clamp(a, 0.0, 1.0); acc = vec4(c * a, a) + acc * (1.0 - a); }
vec2 turn(vec2 d, float a) { float c = cos(a), s = sin(a); return vec2(d.x * c - d.y * s, d.x * s + d.y * c); }
// four-point star (astroid) of radii r, < 0 inside
float star(vec2 q, vec2 r) { return sqrt(abs(q.x) / r.x) + sqrt(abs(q.y) / r.y) - 1.0; }
float segment(vec2 p, vec2 a, vec2 b) {
    vec2 ab = b - a;
    return length(p - a - ab * clamp(dot(p - a, ab) / max(dot(ab, ab), 1e-4), 0.0, 1.0));
}
// the jet's half-width at s (0 at the edge, 1 at its tip): flared at the base, then a long taper
float profile(float s) { return pow(max(1.0 - s, 0.0), 0.75) * (1.0 + 0.7 * exp(-s * 6.0)); }

// Claude Code's light colours and the infinity palette (shift.frag)
vec3 tone(float i) {
    if (i < 0.5) return vec3(1.0, 0.62, 0.48);
    if (i < 1.5) return vec3(1.0, 0.85, 0.40);
    if (i < 2.5) return vec3(0.56, 0.89, 0.63);
    if (i < 3.5) return vec3(0.61, 0.83, 1.0);
    if (i < 4.5) return vec3(0.79, 0.71, 1.0);
    return vec3(1.0, 0.61, 0.69);
}
vec3 ctone(float i) {
    if (i < 0.5) return vec3(0.48, 0.94, 1.0);
    if (i < 1.5) return vec3(0.71, 0.55, 1.0);
    if (i < 2.5) return vec3(1.0, 0.54, 0.85);
    return vec3(1.0, 0.89, 0.60);
}
vec3 cosmic(float k) {
    k = fract(k) * 4.0;
    float i = floor(k);
    return mix(ctone(i), ctone(mod(i + 1.0, 4.0)), smoothstep(0.0, 1.0, fract(k)));
}

// uColor from its darkest shade (0) through itself (2) to nearly white (4)
vec3 shadeOf(int i) {
    vec3 c = uColor.rgb;
    return i == 0 ? c * 0.16 : i == 1 ? c * 0.6 : i == 2 ? c : mix(c, vec3(1.0), i == 3 ? 0.35 : 0.72);
}

// smoke: rolls in after the jet, drifts up and away from the edge, lingers
void smoke(inout vec4 acc, float wait) {
    for (int i = 0; i < 12; i++) {
        float f = float(i), h1 = hash1(f * 1.37 + 2.0), h2 = hash1(f * 4.11 + 5.0), h3 = hash1(f * 7.73 + 9.0);
        float k = (t - wait - 0.03 * f) / (0.8 + 0.3 * h3);
        if (k <= 0.0 || k >= 1.0) continue;
        float along = reach * (0.03 + 0.3 * h1 * h1) * (0.6 + 0.4 * ease(k));
        vec2 c = uOrigin + uDir * along + n * (h2 - 0.5) * size * 1.8 + vec2(0.0, -size * 0.9 * k);
        float r = size * (0.3 + 0.3 * h3) * (0.5 + 0.7 * ease(k * 1.8)) * (1.0 - 0.6 * k * k * k);
        vec2 q = g - c;
        float body = fill(length(q) - r);
        if (body <= 0.0) continue;
        float shade = length(q - vec2(0.0, r * 0.3)) > r * 0.95 ? 0.0 : 1.0;          // a darker underside...
        float lit = length(q + vec2(r * 0.3, r * 0.38)) < r * 0.55 ? 1.0 : 0.0;       // ...and a lit cap
        vec3 lo = vec3(0.24, 0.2, 0.28), mid = vec3(0.34, 0.3, 0.38), hi = vec3(0.62, 0.58, 0.64);
        if (uTheme > 1.5 && uTheme < 2.5) { hi = tone(mod(f, 6.0)); mid = hi * 0.82; lo = hi * vec3(0.62, 0.58, 0.72); hi = mix(hi, WHITE, 0.6); }
        else if (uTheme > 3.5 && uTheme < 4.5) { lo = vec3(0.45, 0.27, 0.10); mid = vec3(0.72, 0.48, 0.16); hi = vec3(1.0, 0.86, 0.48); }
        else if (uTheme < 1.5 && uFire < 0.5) { lo = mix(shadeOf(0), vec3(0.2), 0.25); mid = mix(shadeOf(1), vec3(0.34), 0.3); hi = mix(shadeOf(3), vec3(0.62), 0.2); }
        over(acc, mix(mix(lo, mid, shade), hi, lit), body * 0.9 * min(1.0, (1.0 - k) * 2.2));
    }
}

// the fan of spikes behind the jet: shoot out, then their base catches up with their tip
void spikes(inout vec4 acc, vec3 a0, vec3 a1, vec3 c0, vec3 c1) {
    for (int i = 0; i < 9; i++) {
        float f = float(i), h1 = hash1(f * 3.17 + 1.0), h2 = hash1(f * 5.71 + 3.0);
        float k = (t - 0.012 * f) / (0.34 + 0.16 * h2);
        if (k <= 0.0 || k >= 1.0) continue;
        float a = (f / 8.0 - 0.5) * 2.3 + (h1 - 0.5) * 0.25;
        float len = reach * (0.32 + 0.5 * h2) * (1.0 - 0.45 * abs(a) / 1.3);
        float head = len * ease(k * 2.2), tail = len * ease((k - 0.2) * 1.5);
        vec2 d = turn(uDir, a);
        float ru = dot(p, d), rv = dot(p, vec2(-d.y, d.x));
        if (ru < tail || ru > head || head - tail < 1.0) continue;
        float w = size * (0.15 + 0.08 * h1) * (1.0 - (ru - tail) / (head - tail)) * (1.0 - k * 0.6);
        float rim = fill(abs(rv) - w), core = fill(abs(rv) - w * 0.42);
        over(acc, uTheme > 1.5 && uTheme < 2.5 ? tone(mod(f, 6.0)) : mod(f, 2.0) < 0.5 ? a0 : a1, rim);
        over(acc, mod(f, 3.0) < 0.5 ? c0 : c1, core);
    }
}

// shock rings, squashed into the screen as if seen on its glass
void rings(inout vec4 acc, int count, vec3 c0, vec3 c1, vec3 c2) {
    for (int i = 0; i < count; i++) {
        float f = float(i);
        float k = (t - 0.025 - 0.08 * f) / 0.5;
        if (k <= 0.0 || k >= 1.0) continue;
        float r = size * (0.5 + (4.6 + 2.2 * f) * ease(k));
        float e = length(vec2(u * 2.3, v)) - r;
        float w = max(uPixel, size * 0.24 * (1.0 - k));
        over(acc, i == 0 ? c0 : i == 1 ? c1 : c2, fill(abs(e) - w * 0.5) * (1.0 - k * k));
    }
}

// a jet along d, jl long and jb thick: cel bands from the dark rim in to the white core, each shorter than the last, edges boiling
void jet(inout vec4 acc, vec2 d, float jl, float jb, float decay, vec3 glowc, vec3 cols[6]) {
    float ju = dot(p, d), jv = dot(p, vec2(-d.y, d.x));
    if (jb <= uPixel || jl < 1.0 || ju <= -size || ju >= jl) return;
    float s = max(ju, 0.0) / jl;
    float boil = fbm(vec2(s * 6.0 - t * 11.0, jv / (jb + 1.0) * 0.9 + uSeed * 37.0));
    float glow = exp(-max(abs(jv) - jb * profile(s), 0.0) / (size * 0.45)) * (1.0 - s);
    over(acc, glowc, glow * 0.4 * decay);
    float lens[6] = float[6](1.0, 0.96, 0.9, 0.82, 0.74, 0.66);
    float wids[6] = float[6](1.0, 0.88, 0.72, 0.54, 0.38, 0.22);
    for (int j = 0; j < 6; j++) {
        float sl = s / lens[j];
        if (sl >= 1.0) continue;
        float w = jb * wids[j] * profile(sl) * (0.72 + 0.56 * boil);
        over(acc, cols[j], fill(abs(jv) - w) * (j == 0 ? 0.92 : 1.0));
    }
}

// sparks: streaks flying out and falling, every fourth one a twinkling star
void sparks(inout vec4 acc, vec3 c0, vec3 c1, vec3 c2, vec3 c3) {
    for (int i = 0; i < 26; i++) {
        float f = float(i), h1 = hash1(f * 2.31 + 4.0), h2 = hash1(f * 6.17 + 8.0), h3 = hash1(f * 9.43 + 1.0), h4 = hash1(f * 3.91 + 6.0);
        float k = (t - 0.015 - 0.07 * h3) / (0.4 + 0.45 * h4);
        if (k <= 0.0 || k >= 1.0) continue;
        vec2 d = turn(uDir, (h1 - 0.5) * 2.7 * (0.35 + 0.65 * h2));
        float dist = reach * (0.08 + (0.3 + 0.65 * h2) * ease(k));
        vec2 at = uOrigin + d * dist + vec2(0.0, size * 1.6 * k * k);
        vec3 c = mod(f, 3.0) < 0.5 ? c0 : mod(f, 3.0) < 1.5 ? c1 : (mod(f, 2.0) < 0.5 ? c2 : c3);
        if (mod(f, 4.0) < 0.5) {
            float r = size * (0.22 + 0.2 * h1) * (1.0 - k) * (0.75 + 0.25 * sin(t * 40.0 + f));
            if (r > 0.5 && star(g - at, vec2(r, r * 1.35)) < 0.0) over(acc, c0, 1.0);
        } else {
            float len = size * (0.25 + 1.1 * (1.0 - ease(k))) * (0.5 + h2);
            float w = max(uPixel * 0.5, size * 0.07 * (1.0 - k) + 1.0);
            over(acc, c, fill(segment(g, at - d * len, at) - w) * min(1.0, (1.0 - k) * 2.5));
        }
    }
}

// the contact star where he went through, on top of everything for its first frames
void contact(inout vec4 acc, vec3 rim, vec3 mid, vec3 core) {
    if (t >= 0.16) return;
    float k = t / 0.16, r = size * (1.5 - 0.9 * k);
    vec2 q = vec2(u - size * 0.15, v);
    float a = 1.0 - k * k;
    if (star(q, vec2(r * 0.8, r * 1.15) * 1.18) < 0.0) over(acc, rim, a);
    if (star(q, vec2(r * 0.8, r * 1.15)) < 0.0) over(acc, mid, a);
    if (star(q, vec2(r * 0.36, r * 0.55)) < 0.0) over(acc, core, a);
}

// the jet's timing
float jetDecay() { return 1.0 - ease((t - 0.2) / 0.48); }
float jetLength() { return reach * (0.22 + 0.78 * ease(t / 0.085)) * (0.5 + 0.5 * jetDecay()); }
float jetWidth() { return size * (0.45 + 0.55 * ease(t / 0.05)) * jetDecay(); }

// his own blast, and xhigh's: the same with a bit more
void classicBlast(inout vec4 acc) {
    bool fire = uFire > 0.5;
    vec3 player = fire ? vec3(0.92, 0.43, 0.29) : shadeOf(2), white = fire ? WHITE : vec3(1.0);
    vec3 ink = fire ? INK : shadeOf(0), deep = fire ? CRIMSON : shadeOf(1), warm = fire ? ORANGE : shadeOf(3), pale = fire ? YELLOW : shadeOf(4);
    bool more = uTheme > 0.5;
    float decay = jetDecay(), L = jetLength(), B = jetWidth();
    over(acc, mix(white, player, fire ? 0.3 : 0.75), 0.26 * exp(-t / 0.045));  // the hit's flash over the whole screen
    smoke(acc, 0.14);
    spikes(acc, player, deep, pale, white);
    rings(acc, more ? 3 : 2, white, pale, uColor.rgb);
    if (more) {
        vec3 side[6] = vec3[6](ink, uColor.rgb * 0.7, uColor.rgb, uColor.rgb, mix(uColor.rgb, white, 0.6), white);
        float grow = ease((t - 0.04) / 0.1);
        for (int i = 0; i < 2; i++) jet(acc, turn(uDir, i == 0 ? 0.48 : -0.48), L * 0.62 * grow + 1.0, B * 0.42 * grow, decay, uColor.rgb, side);
    }
    vec3 cols[6] = vec3[6](ink, deep, player, warm, pale, white);
    jet(acc, uDir, L, B, decay, player, cols);
    if (more && B > uPixel * 2.0 && u > 0.0 && u < L) {
        // the helix: two strands in his colour winding round the jet, the far half of each turn hidden behind it
        float s = u / L;
        for (int i = 0; i < 2; i++) {
            float ph = s * 15.0 - t * 34.0 + float(i) * PI;
            if (cos(ph) < -0.15) continue;
            float d = abs(v - sin(ph) * B * 1.15 * profile(s)) * 0.8, w = size * 0.07 * (1.0 - 0.6 * s) + uPixel * 0.5;
            over(acc, uColor.rgb, fill(d - w * 1.6) * decay);
            over(acc, white, fill(d - w * 0.6) * decay);
        }
    }

    // bolts crackling along the jet, re-struck 24 times a second
    float strike = floor(t * 24.0);
    if (t > 0.03 && t < 0.45 && u > 0.0 && u < L * 0.9) {
        for (int i = 0; i < 3; i++) {
            float f = float(i);
            if (hash1(strike * 1.7 + f * 9.0) < 0.3) continue;
            float seg = size * 0.8, x = u / seg, x0 = floor(x);
            float y0 = hash1(x0 * 7.3 + strike * 3.1 + f * 11.0) - 0.5, y1 = hash1((x0 + 1.0) * 7.3 + strike * 3.1 + f * 11.0) - 0.5;
            float amp = B * 0.9, zig = B * 0.3 * (f - 1.0) + mix(y0, y1, fract(x)) * amp;
            float slope = (y1 - y0) * amp / seg;
            float d = abs(v - zig) / sqrt(1.0 + slope * slope);
            float th = max(1.5, uPixel * 0.75) * (1.0 - u / L);
            over(acc, player, fill(d - th * 2.5) * 0.8);
            over(acc, white, fill(d - th));
        }
    }
    sparks(acc, white, pale, deep, more ? uColor.rgb : player);
    contact(acc, more ? uColor.rgb : deep, white, pale);
}

// Claude max: the six light colours side by side in one long wavy jet, a rainbow arch growing out of the edge, confetti
void rainbowBlast(inout vec4 acc) {
    over(acc, WHITE, 0.24 * exp(-t / 0.05));
    // the arch: six bands, then it thins and fades
    float ka = (t - 0.04) / 1.25;
    if (ka > 0.0 && ka < 1.0) {
        float w = size * 1.5 * (1.0 - 0.45 * ka), r = size + reach * 0.85 * ease(ka * 1.4);
        float x = (r - length(p)) / w;
        if (x > 0.0 && x < 1.0) over(acc, tone(floor(x * 6.0)), 0.92 * min(1.0, (1.0 - ka) * 1.8));
        else if (abs(x - 0.5) < 0.5 + uPixel / w) over(acc, WHITE, 1.0 - ka);
    }
    smoke(acc, 0.2);
    spikes(acc, WHITE, WHITE, WHITE, WHITE);
    float decay = 1.0 - ease((t - 0.45) / 0.5);
    float L = reach * 1.15 * (0.2 + 0.8 * ease(t / 0.12)) * (0.55 + 0.45 * decay);
    float B = size * 0.95 * ease(t / 0.05) * decay;
    if (B > uPixel && u > -size && u < L) {
        float s = max(u, 0.0) / L;
        float w = B * (0.55 + 0.45 * profile(s)) * (1.0 - s * s * s);
        float x = v + sin(s * 13.0 - t * 22.0) * B * 0.16 * min(1.0, s * 4.0);
        over(acc, INK, fill(abs(x) - w - min(uPixel * 1.5, B * 0.15)) * 0.9 * min(1.0, decay * 4.0));
        if (abs(x) < w) {
            float band = floor((x / w * 0.5 + 0.5) * 6.0);
            over(acc, tone(clamp(band, 0.0, 5.0)), 1.0);
            // glints racing up the bands
            if (fract(s * 3.0 - t * 5.0 + hash1(band + 3.0)) > 0.86) over(acc, WHITE, 0.85);
        }
    }
    // confetti: shot out of the edge, slowed by the air, then fluttering down
    for (int i = 0; i < 56; i++) {
        float f = float(i), h1 = hash1(f * 1.77 + 3.0), h2 = hash1(f * 6.31 + 2.0), h3 = hash1(f * 4.13 + 8.0);
        float k = (t - 0.02 - 0.12 * h3) / (1.35 + 0.45 * h2);
        if (k <= 0.0 || k >= 1.0) continue;
        vec2 at = uOrigin + turn(uDir, (h1 - 0.5) * 2.3) * reach * (0.2 + 0.95 * h2) * ease(k * 1.7)
            + vec2(sin(t * (5.0 + 5.0 * h3) + f) * size * 0.2, S * 0.42 * k * k);
        vec2 q = abs(g - at);
        float s = max(uPixel * 1.5, size * (0.07 + 0.08 * h3));
        float flip = abs(cos(t * (8.0 + 8.0 * h1) + f));   // the paper turns
        if (q.x < s * (0.3 + 0.7 * flip) && q.y < s * 0.6) over(acc, mix(tone(mod(f, 6.0)), WHITE, flip > 0.9 ? 0.5 : 0.0), min(1.0, (1.0 - k) * 3.0));
    }
    contact(acc, tone(5.0), WHITE, tone(1.0));
}

// where a bolt stands across its axis at a: a jagged line with a finer one on top; slope comes back with it
vec2 zigzag(float a, float seg, float amp, float id) {
    vec2 r = vec2(0.0);
    for (int o = 0; o < 2; o++) {
        float x = a / seg, x0 = floor(x);
        float y0 = hash1(x0 * 7.3 + id) - 0.5, y1 = hash1((x0 + 1.0) * 7.3 + id) - 0.5;
        r += vec2(mix(y0, y1, fract(x)) * amp, (y1 - y0) * amp / seg);
        seg *= 0.27; amp *= 0.3; id += 41.7;
    }
    return r;
}
void bolt(inout vec4 acc, vec2 q, vec2 d, float len, float seg, float amp, float th, float id, vec3 c, float a) {
    float bu = dot(q, d), bv = dot(q, vec2(-d.y, d.x));
    if (bu < 0.0 || bu > len || abs(bv) > amp + size) return;
    vec2 z = zigzag(bu, seg, amp, id);
    float e = min(1.0, bu / seg);
    float dist = abs(bv - z.x * e) / sqrt(1.0 + z.y * z.y);
    float w = th * (1.0 - 0.75 * bu / len);
    over(acc, c, exp(-max(dist - w, 0.0) / (size * 0.16)) * 0.45 * a * (1.0 - smoothstep(0.6, 1.0, bu / len)));
    over(acc, c, fill(dist - w * 2.2) * 0.85 * a);
    over(acc, vec3(1.0), fill(dist - w) * a);
}

// ultracode: no fire, lightning. Three strikes, each a trunk and forks across the screen, arcs crawling along the edge, orbs
void lightningBlast(inout vec4 acc) {
    vec3 col = uColor.rgb, deep = col * 0.35, white = vec3(1.0);
    over(acc, col * 0.09, 0.42 * ease(t / 0.06) * (1.0 - ease((t - 0.75) / 0.6)));   // the sky darkens
    // the three strikes: their flash, then the bolts die down; re-drawn 14 times a second
    float since = t < 0.3 ? t : t < 0.62 ? t - 0.3 : t - 0.62;
    float volley = t < 0.3 ? 0.0 : t < 0.62 ? 1.0 : 2.0;
    float live = 1.0 - ease((since - 0.1) / (volley > 1.5 ? 0.45 : 0.25));
    over(acc, mix(col, white, 0.5), (volley < 0.5 ? 0.26 : 0.13) * exp(-since / 0.05));
    float strike = volley * 31.0 + floor(since * 14.0);
    float far = reach * (1.35 - 0.1 * volley) * ease(since / 0.05);
    if (live > 0.02) {
        for (int i = 0; i < 5; i++) {
            float f = float(i), h = hash1(volley * 5.3 + f * 3.1);
            float a = (f - 2.0) * 0.42 + (h - 0.5) * 0.4;
            vec2 d = turn(uDir, a);
            float len = far * (i == 2 ? 1.0 : 0.5 + 0.35 * h), seg = size * 1.15, amp = size * 1.5, id = strike * 3.1 + f * 17.0;
            float th = max(uPixel * 0.5, size * (i == 2 ? 0.085 : 0.05));
            bolt(acc, p, d, len, seg, amp, th, id, col, live);
            // two forks off it, from where it stands at that point
            for (int j = 0; j < 2; j++) {
                float from = len * (j == 0 ? 0.32 : 0.58);
                vec2 root = d * from + vec2(-d.y, d.x) * zigzag(from, seg, amp, id).x * min(1.0, from / seg);
                bolt(acc, p - root, turn(d, (j == 0 ? 0.7 : -0.75) + 0.3 * (h - 0.5)), len * 0.34, size * 0.6, size * 0.7, th * 0.6, id + 5.0 + float(j) * 3.0, col, live * 0.9);
            }
        }
    }
    // the plasma beam of the first strike
    float decay = 1.0 - ease((t - 0.1) / 0.3);
    vec3 cols[6] = vec3[6](deep, col * 0.8, col, mix(col, white, 0.4), mix(col, white, 0.75), white);
    jet(acc, uDir, reach * ease(t / 0.06), size * 0.6 * decay, decay, col, cols);
    // arcs crawling away along the screen's edge, both ways
    vec2 edge = uOrigin.y < 2.0 && uOrigin.x > 2.0 && uOrigin.x < uSize.x - 2.0 ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
    vec2 inward = edge.x > 0.5 ? vec2(0.0, 1.0) : vec2(uOrigin.x < uSize.x * 0.5 ? 1.0 : -1.0, 0.0);
    float ck = t / 1.35;
    if (ck < 1.0) {
        float ev = dot(p, edge), run = abs(ev), front = S * 1.1 * ease(ck), back = S * 1.1 * ease(ck - 0.22);
        if (run > back && run < front) {
            float id = floor(t * 18.0) * 2.3 + (ev > 0.0 ? 0.0 : 50.0);
            vec2 z = zigzag(run, size * 0.5, size * 0.5, id);
            float d = abs(dot(p, inward) - size * 0.2 - z.x) / sqrt(1.0 + z.y * z.y), w = max(uPixel * 0.5, size * 0.045);
            over(acc, col, fill(d - w * 2.4) * (1.0 - ck));
            over(acc, white, fill(d - w) * min(1.0, (1.0 - ck) * 1.6));
        }
    }
    // a broken ring
    float rk = t / 0.55;
    if (rk < 1.0 && hash1(floor(atan(v, u) * 9.0) + floor(t * 20.0) * 7.0) > 0.35)
        over(acc, mix(col, white, 0.5), fill(abs(length(p) - size - reach * 0.8 * ease(rk)) - max(uPixel, size * 0.1 * (1.0 - rk))) * (1.0 - rk));
    // ball lightning: orbs flung out, slowing, each popping into a star
    for (int i = 0; i < 9; i++) {
        float f = float(i), h1 = hash1(f * 2.9 + 1.0), h2 = hash1(f * 7.1 + 4.0);
        float k = (t - 0.04 * f) / (0.75 + 0.4 * h2);
        if (k <= 0.0 || k >= 1.0) continue;
        vec2 at = uOrigin + turn(uDir, (h1 - 0.5) * 2.2) * reach * (0.25 + 0.7 * h2) * ease(k * 1.3) + vec2(0.0, sin(t * 9.0 + f) * size * 0.15);
        float r = size * (0.13 + 0.09 * h1);
        vec2 q = g - at;
        if (k > 0.85) {
            float sr = r * 3.0 * (1.0 - (k - 0.85) / 0.15);
            if (sr > 0.5 && star(q, vec2(sr, sr * 1.3)) < 0.0) over(acc, white, 1.0);
        } else {
            float d = length(q);
            over(acc, col, exp(-max(d - r, 0.0) / (r * 0.8)) * 0.5);
            over(acc, col, fill(d - r));
            over(acc, white, fill(d - r * (0.5 + 0.15 * sin(t * 50.0 + f * 2.0))));
            float spoke = abs(sin(atan(q.y, q.x) * 1.5 + floor(t * 16.0) * 1.9 + f));   // little arcs round it
            if (d > r && d < r * 2.1 && spoke < 0.16) over(acc, white, 0.9);
        }
    }
    contact(acc, col, white, mix(col, white, 0.4));
}

// Codex max: the jackpot. Sun rays out of the edge, a molten gold jet, a shower of coins that bounce on the floor, glints
void goldBlast(inout vec4 acc) {
    vec3 gold = vec3(1.0, 0.83, 0.30), pale = vec3(1.0, 0.95, 0.72), deep = vec3(0.78, 0.50, 0.12), dark = vec3(0.35, 0.18, 0.05);
    over(acc, pale, 0.26 * exp(-t / 0.06));
    // the rays turn slowly, two steps of light
    float rk = t / 1.5;
    if (rk < 1.0) {
        float a = atan(v, u), len = reach * 1.25 * ease(t / 0.25), d = length(p);
        float ray = abs(fract(a * 14.0 / TAU + t * 0.22 + uSeed) - 0.5) * 2.0;
        if (d < len) {
            float fade = (1.0 - d / len) * (1.0 - rk);
            if (ray > 0.5) over(acc, gold, 0.6 * fade);
            if (ray > 0.8) over(acc, pale, 0.55 * fade);
        }
    }
    smoke(acc, 0.16);
    spikes(acc, gold, deep, pale, WHITE);
    rings(acc, 3, WHITE, gold, pale);
    vec3 cols[6] = vec3[6](dark, deep, vec3(0.94, 0.66, 0.18), gold, pale, WHITE);
    jet(acc, uDir, jetLength(), jetWidth(), jetDecay(), gold, cols);
    // the coins: real ballistics, two bounces, a floor shadow each, spinning on their edge, rim and relief, a glint now and then;
    // they slow down once on the floor and melt away at the end
    float G = S * 2.6, floorY = uSize.y, fade = clamp((2.35 - t) * 4.0, 0.0, 1.0);
    for (int i = 0; i < 56; i++) {
        float f = float(i), h1 = hash1(f * 1.41 + 7.0), h2 = hash1(f * 5.93 + 2.0), h3 = hash1(f * 2.77 + 6.0), h4 = hash1(f * 9.13 + 3.0);
        float c = t - 0.015 - 0.16 * h3;
        if (c <= 0.0 || fade <= 0.0) continue;
        float rr = max(uPixel * 1.6, size * (0.17 + 0.12 * h4));
        vec2 vel = turn(uDir, (h1 - 0.5) * 1.7) * reach * (0.45 + 1.5 * h2) + vec2(0.0, -S * 0.5);
        vec2 at = uOrigin + vel * c + vec2(0.0, 0.5 * G * c * c);
        float H = floorY - rr - uOrigin.y;
        float hit = (-vel.y + sqrt(max(0.0, vel.y * vel.y + 2.0 * G * max(H, 0.0)))) / G;
        float rate = 9.0 + 7.0 * h1, phase = rate * c;
        if (c > hit) {
            float after = c - hit, vb = -0.5 * (vel.y + G * hit), tb = -2.0 * vb / G, yy = floorY - rr;
            if (after < tb) yy += vb * after + 0.5 * G * after * after;
            else {
                float a2 = after - tb, vb2 = 0.45 * vb, tb2 = -2.0 * vb2 / G;
                if (a2 < tb2) yy += vb2 * a2 + 0.5 * G * a2 * a2;
            }
            at = vec2(uOrigin.x + vel.x * (hit + 0.6 * (1.0 - exp(-1.6 * after)) / 1.6), yy);
            phase = rate * hit + rate * 0.5 * (1.0 - exp(-2.0 * after));
        }
        // its shadow on the floor: tighter and fainter the higher it is
        float hgt = clamp((floorY - rr - at.y) / (S * 0.5), 0.0, 1.0);
        vec2 sq = (g - vec2(at.x, floorY - uPixel * 1.5)) / vec2(rr * (1.0 - 0.45 * hgt), max(rr * 0.2, uPixel));
        if (dot(sq, sq) < 1.0) over(acc, dark, 0.4 * (1.0 - 0.7 * hgt) * fade);
        float spin = cos(phase + f), as = abs(spin), w = max(rr * as, uPixel * 0.9), th = max(uPixel * 1.5, rr * 0.22);
        if (abs(g.x - at.x) > max(w + th, rr * 1.2) + uPixel || abs(g.y - at.y) > rr * 1.2 + uPixel) continue;
        // the edge of the coin on the side it turns away, then its face
        vec2 qe = (g - at - vec2(th * (1.0 - as) * (spin > 0.0 ? 1.0 : -1.0), 0.0)) / vec2(w, rr);
        if (dot(qe, qe) < 1.0) over(acc, deep * 0.72, fade);
        vec2 q = (g - at) / vec2(w, rr);
        float e = length(q);
        if (e < 1.0) {
            vec3 col = gold;
            if (e > 0.78) col = deep;
            else if (as > 0.3) {
                if (e > 0.52 && e < 0.62) col = deep;
                else if (e <= 0.52 && star(q, vec2(0.3)) < 0.0) col = pale;
                float sweep = fract(t * 1.1 + h2) * 3.2 - 1.6;
                if (abs(q.x + q.y * 0.9 - sweep) < 0.1 && e < 0.74) col = pale;
            } else if (spin > 0.0) col = pale;
            if (spin > 0.0 && e < 0.78 && q.x + q.y < -0.62) col = pale;
            over(acc, col, fade);
        }
        // the odd coin catches the light
        float tw = fract(t * 0.9 + h2 * 3.0) / 0.12;
        if (tw < 1.0 && c > hit * 0.5) {
            float r = rr * 1.15 * sin(tw * PI);
            vec2 gq = g - (at + vec2(rr * 0.4, -rr * 0.45));
            if (r > 0.5 && star(gq, vec2(r * 0.4, r)) < 0.0) over(acc, WHITE, fade);
        }
    }
    // glints popping where the gold has been
    for (int i = 0; i < 18; i++) {
        float f = float(i), h1 = hash1(f * 2.17 + 5.0), h2 = hash1(f * 3.71 + 1.0), h3 = hash1(f * 8.07 + 4.0);
        float k = (t - 0.1 - 1.3 * h3) / 0.4;
        if (k <= 0.0 || k >= 1.0) continue;
        vec2 at = uOrigin + turn(uDir, (h1 - 0.5) * 2.4) * reach * (0.12 + 0.85 * h2);
        float r = size * (0.3 + 0.35 * h2) * sin(k * PI);
        if (r > 0.5 && star(g - at, vec2(r * 0.6, r)) < 0.0) over(acc, star(g - at, vec2(r * 0.3, r * 0.5)) < 0.0 ? vec3(1.0) : pale, 1.0);
    }
    contact(acc, deep, gold, WHITE);
}

// Codex ultra: the stars fall into the hole he left, then the warp jump throws them back with a nebula and small planets
const float WARP = 0.2;
void spaceBlast(inout vec4 acc) {
    vec3 blue = vec3(0.43, 0.71, 1.0), violet = vec3(0.61, 0.48, 1.0), pink = vec3(1.0, 0.54, 0.85), white = vec3(0.95, 0.97, 1.0);
    vec3 night = vec3(0.03, 0.02, 0.12);
    over(acc, night, 0.55 * ease(t / 0.12) * (1.0 - ease((t - 1.1) / 0.9)));
    float d = length(p), w = t - WARP;
    if (w < 0.0) {
        float k = t / WARP;
        for (int i = 0; i < 26; i++) {
            float f = float(i), h1 = hash1(f * 3.9 + 2.0), h2 = hash1(f * 1.3 + 9.0);
            vec2 dir = turn(uDir, (h1 - 0.5) * PI);
            float r0 = reach * (0.35 + 0.75 * h2);
            over(acc, mod(f, 2.0) < 0.5 ? white : blue, fill(segment(p, dir * r0 * (1.0 - k * k), dir * r0 * (1.0 - k * k * 0.75)) - uPixel * 0.5) * k);
        }
        float r = size * 1.6 * (1.0 - k) + size * 0.5;          // the hole, its bright rim closing
        over(acc, violet, fill(abs(d - r) - size * 0.09));
        over(acc, white, fill(abs(d - r) - size * 0.03));
        over(acc, night, fill(d - r + size * 0.09));
        return;
    }
    over(acc, mix(violet, white, 0.6), 0.3 * exp(-w / 0.06));
    // the nebula: a torn cone in three steps of colour that drifts on, with stars in it
    float nk = w / 1.6;
    if (nk < 1.0) {
        float far = reach * 1.05 * ease(w / 0.5), a = abs(atan(v, u));
        if (d < far) {
            float gas = fbm(p / (size * 1.5) - uDir * w * 1.6 + uSeed * 19.0);
            float dens = gas * 1.5 - 0.15 - 0.75 * a * a * 0.55 - 0.35 * d / far - 1.1 * pow(d / far, 5.0) - 0.7 * nk * nk;
            if (dens > 0.0) over(acc, violet * 0.55, 0.72);
            if (dens > 0.14) over(acc, mix(violet, blue, step(0.5, noise(p / (size * 2.2) + 7.0))), 0.78);
            if (dens > 0.34) over(acc, pink, 0.8);
            if (dens > 0.5) over(acc, white, 0.9);
        }
    }
    // the jump: streaks of starlight
    for (int i = 0; i < 40; i++) {
        float f = float(i), h1 = hash1(f * 2.53 + 1.0), h2 = hash1(f * 7.77 + 3.0), h3 = hash1(f * 4.41 + 5.0);
        float k = (w - 0.12 * h3) / (0.4 + 0.4 * h2);
        if (k <= 0.0 || k >= 1.0) continue;
        vec2 dir = turn(uDir, (h1 - 0.5) * 2.9);
        float far = reach * (0.8 + 0.7 * h2);
        vec3 c = mod(f, 3.0) < 0.5 ? white : mod(f, 3.0) < 1.5 ? blue : violet;
        over(acc, c, fill(segment(p, dir * far * ease(k - 0.2 - 0.2 * h2), dir * far * ease(k)) - max(uPixel * 0.4, size * 0.035 * h3)) * (1.0 - k * k));
    }
    // two shock rings, tilted like an accretion disc
    for (int i = 0; i < 2; i++) {
        float k = (w - 0.1 * float(i)) / 0.8;
        if (k <= 0.0 || k >= 1.0) continue;
        float e = length(vec2(u * (i == 0 ? 1.0 : 2.6), v)) - size - reach * 0.8 * ease(k);
        float tear = 0.5 + 0.5 * hash1(floor(atan(v, u) * 10.0) + 3.0);
        over(acc, i == 0 ? violet : blue, fill(abs(e) - size * 0.3 * tear * (1.0 - k)) * 0.75 * (1.0 - k));
        over(acc, white, fill(abs(e) - uPixel * 0.6) * (1.0 - k));
    }
    // the pulsar beam
    float decay = 1.0 - ease((w - 0.15) / 0.45);
    vec3 cols[6] = vec3[6](night, violet * 0.6, violet, blue, white, vec3(1.0));
    jet(acc, uDir, reach * 1.1 * ease(w / 0.07), size * 0.75 * decay, decay, violet, cols);
    // planets: lit from the hole, bands on them, a ring round the first
    for (int i = 0; i < 4; i++) {
        float f = float(i), h1 = hash1(f * 3.3 + 2.0), h2 = hash1(f * 8.9 + 5.0);
        float k = (w - 0.05 * f) / (1.45 + 0.2 * h2);
        if (k <= 0.0 || k >= 1.0) continue;
        vec2 dir = turn(uDir, (f - 1.5) * 0.55 + (h1 - 0.5) * 0.3);
        vec2 q = p - dir * reach * (0.45 + 0.5 * h2) * ease(k * 1.2);
        float r = size * (i == 0 ? 0.42 : 0.16 + 0.16 * h1) * min(1.0, k * 8.0) * (1.0 - smoothstep(0.75, 1.0, k));
        if (r < 1.0) continue;
        vec2 tq = turn(q, -0.4);
        float ring = i == 0 ? abs(length(vec2(tq.x, tq.y * 3.4)) - r * 1.75) - r * 0.2 : 1e5;
        if (tq.y < 0.0) over(acc, vec3(1.0, 0.89, 0.60), fill(ring));
        if (length(q) < r) {
            vec3 c = i == 0 ? pink : i == 1 ? blue : i == 2 ? vec3(1.0, 0.75, 0.45) : vec3(0.55, 0.92, 0.75);
            c = mix(c, c * 0.78, step(0.0, sin(tq.y / r * 8.0 + f)));
            over(acc, length(q + dir * r * 0.4) > r * 0.95 ? c * 0.45 : c, 1.0);
        }
        if (tq.y >= 0.0) over(acc, vec3(1.0, 0.89, 0.60), fill(ring));
    }
    // the stars left behind, twinkling out
    for (int i = 0; i < 24; i++) {
        float f = float(i), h1 = hash1(f * 2.71 + 9.0), h2 = hash1(f * 7.19 + 4.0), h3 = hash1(f * 3.33 + 1.0);
        float k = (w - 0.2 - 0.5 * h3) / 1.0;
        if (k <= 0.0 || k >= 1.0) continue;
        vec2 q = p - turn(uDir, (h1 - 0.5) * 2.6) * reach * (0.15 + 0.9 * h2 + 0.05 * k);
        float r = size * (0.12 + 0.16 * h3) * sin(k * PI) * (0.7 + 0.3 * sin(t * 18.0 + f * 3.0));
        if (r > 0.5 && star(q, vec2(r, r * 1.35)) < 0.0) over(acc, white, 1.0);
    }
}

vec2 lemniscate(float a) { float s = sin(a); return vec2(cos(a), s * cos(a)) / (1.0 + s * s); }
// distance, px, to the lemniscate of half-width a centred on the origin
float lemDist(vec2 q, float a) {
    q /= a;
    float x2 = q.x * q.x, y2 = q.y * q.y, s2 = x2 + y2;
    vec2 grad = vec2(4.0 * q.x * s2 - 2.0 * q.x, 4.0 * q.y * s2 + 2.0 * q.y);
    return abs(s2 * s2 - (x2 - y2)) / max(length(grad), 0.05) * a;
}

// persistent: the whole screen goes dark, the sign is blown out of the edge, its tip where he left, colours and comets
// running round it without end; then it falls into its own centre and pops
const float FOLD = 2.0, POP = 2.35;
void infinityBlast(inout vec4 acc) {
    vec3 white = vec3(1.0, 0.99, 0.97);
    float d = length(p);
    over(acc, vec3(0.03, 0.02, 0.10), 0.6 * ease(t / 0.15) * (1.0 - ease((t - POP) / 0.5)));
    over(acc, white, 0.34 * exp(-t / 0.07));
    over(acc, cosmic(0.2 + t * 0.4), 0.2 * exp(-t / 0.3));
    // rings in the infinity palette to the far side of the screen
    for (int i = 0; i < 5; i++) {
        float f = float(i), k = (t - 0.09 * f) / (0.9 + 0.15 * f);
        if (k <= 0.0 || k >= 1.0) continue;
        float e = abs(d - size - length(uSize) * 0.85 * ease(k) * uScale), w = max(uPixel, size * 0.3 * (1.0 - k));
        over(acc, cosmic(f * 0.25 + t * 0.5 + atan(v, u) / TAU), fill(e - w * 0.5) * (1.0 - k));
        over(acc, white, fill(e - w * 0.14) * (1.0 - k));
    }
    // stardust thrown out, then drawn in when the sign folds
    float A = min(reach * 0.55, S * 0.45), fold = smoothstep(FOLD, POP, t);
    vec2 hub = uOrigin + uDir * A;
    for (int i = 0; i < 50; i++) {
        float f = float(i), h1 = hash1(f * 2.71 + 9.0), h2 = hash1(f * 7.19 + 4.0), h3 = hash1(f * 3.33 + 1.0);
        float k = (t - 0.06 * h3) / POP;
        if (k <= 0.0 || k >= 1.0) continue;
        vec2 at = uOrigin + turn(uDir, (h1 - 0.5) * 2.8 + 0.25 * t * (h2 - 0.5)) * reach * (0.15 + 1.05 * h2) * ease(k * 2.4);
        at = mix(at, hub, fold * fold);
        float tw = 0.55 + 0.45 * sin(t * (9.0 + 9.0 * h3) + f);
        vec2 q = g - at;
        if (mod(f, 3.0) < 0.5) {
            float r = size * (0.14 + 0.2 * h3) * tw;
            if (r > 0.5 && star(q, vec2(r, r * 1.35)) < 0.0) over(acc, mix(cosmic(h1 + t * 0.2), white, 0.6), 1.0);
        } else if (max(abs(q.x), abs(q.y)) < max(uPixel * 0.75, size * 0.05 * h3)) over(acc, cosmic(h1 + t * 0.2), 0.4 + 0.6 * tw);
    }
    // the jet, the palette flowing up it
    float s = u / max(reach, 1.0);
    vec3 cols[6] = vec3[6](vec3(0.08, 0.04, 0.22), cosmic(s - t * 1.6) * 0.75, cosmic(s + 0.2 - t * 1.6), cosmic(s + 0.45 - t * 1.6), mix(cosmic(s + 0.7 - t * 1.6), white, 0.6), white);
    jet(acc, uDir, jetLength() * 1.1, jetWidth() * 1.1, jetDecay(), cosmic(t), cols);
    // the sign, with two echoes swelling out of it
    float grow = 1.0 - pow(1.0 - clamp(t / 0.55, 0.0, 1.0), 4.0);
    vec2 q = vec2(u - A * grow, v);
    float a = A * grow * (1.0 - fold);
    if (t < POP && a > size * 0.1) {
        for (int j = 2; j >= 0; j--) {
            float fj = float(j), k = j == 0 ? 0.0 : (t - 0.3 - 0.25 * fj) / 0.9;
            if (k < 0.0 || k >= 1.0) continue;
            float dist = lemDist(q, a * (1.0 + 0.45 * ease(k)));
            float w = (size * 0.17 + uPixel) * (j == 0 ? 1.0 + 0.12 * sin(t * 12.0) : 0.35);
            vec3 c = cosmic(atan(q.y, q.x) / TAU * 2.0 - t * 0.9 + fj * 0.25);
            over(acc, c, 0.4 * exp(-max(dist - w, 0.0) / (size * 0.3)) * (1.0 - k));
            over(acc, c, fill(dist - w) * (1.0 - k));
            over(acc, white, fill(dist - w * 0.38) * (1.0 - k));
        }
        // the comets: they go faster and faster
        for (int c = 0; c < 2; c++) {
            for (int j = 0; j < 14; j++) {
                float fj = float(j), r = (size * 0.3 + uPixel) * (1.0 - fj / 14.0);
                vec2 at = lemniscate(t * 4.2 + t * t * 1.1 + float(c) * PI - fj * 0.055) * a;
                if (length(q - at) < r) { over(acc, j < 3 ? white : cosmic(float(c) * 0.5 + fj * 0.06), 1.0 - fj / 18.0); break; }
            }
        }
    }
    // the pop
    float k = (t - POP) / 0.5;
    if (k > 0.0 && k < 1.0) {
        vec2 h = g - hub;
        over(acc, white, 0.16 * exp(-(t - POP) / 0.06));
        float e = abs(length(h) - reach * 0.5 * ease(k));
        over(acc, cosmic(atan(h.y, h.x) / TAU + t), fill(e - max(uPixel, size * 0.16 * (1.0 - k))) * (1.0 - k));
        float r = size * 2.0 * (1.0 - k) * (1.0 - k);
        if (r > 0.5 && star(h, vec2(r, r * 1.3)) < 0.0) over(acc, white, 1.0);
        for (int i = 0; i < 12; i++) {
            float f = float(i), h1 = hash1(f * 4.7 + 3.0);
            vec2 at = vec2(cos(f / 12.0 * TAU), sin(f / 12.0 * TAU)) * reach * (0.2 + 0.35 * h1) * ease(k);
            if (length(h - at) < size * 0.11 * (1.0 - k) + uPixel * 0.4) over(acc, cosmic(f / 12.0), 1.0 - k * k);
        }
    }
    contact(acc, cosmic(0.6), white, cosmic(0.05));
}

void main() {
    vec2 frag = qt_TexCoord0 * uSize;
    g = uPixel > 1.0 ? (floor(frag / uPixel) + 0.5) * uPixel : frag;
    t = uTime;
    vec4 acc = vec4(0.0);
    if (t < 0.0) { fragColor = acc; return; }
    n = vec2(-uDir.y, uDir.x);
    p = g - uOrigin;
    u = dot(p, uDir);
    v = dot(p, n);
    S = min(uSize.x, uSize.y);
    reach = min(S * 0.82, 900.0) * uScale;
    size = min(130.0, reach * 0.18);

    if (uLow > 0.5) {
        float k = t / 0.25;
        if (k < 1.0) {
            float r = size * 0.5 * (1.0 - 0.5 * k);
            if (star(vec2(u - r * 0.3, v), vec2(r, r * 0.7)) < 0.0) over(acc, WHITE, 1.0 - k);
        }
    } else if (uTheme < 1.5) classicBlast(acc);
    else if (uTheme < 2.5) rainbowBlast(acc);
    else if (uTheme < 3.5) lightningBlast(acc);
    else if (uTheme < 4.5) goldBlast(acc);
    else if (uTheme < 5.5) spaceBlast(acc);
    else infinityBlast(acc);
    fragColor = acc * qt_Opacity;
}
