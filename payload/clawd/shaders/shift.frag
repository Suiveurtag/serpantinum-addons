#version 440
// The show when Clawd changes into an effort look (ClawdOverlay.qml, js/effort.mjs shift()), on his pixel grid, behind him.
// Normal (low to xhigh): a glow, shock rings in the new and the old colour, beams and pixel sparks; their number, reach
// and life grow with uPower. xhigh adds a four-point glint opening out of him and three comets circling him.
// Grand (max, ultracode, ultra; uBang > 0): a shorter, smaller super show around him. He charges, then at uBang it
// detonates: flash, shock rings, beams, and an emblem blown out of him to uReach, by theme (uTheme = the look's mode):
// 2 Claude max, a rainbow sunburst and confetti; 3 ultracode, a bolt from the sky and a </> of lightning; 4 Codex max, a
// golden crown on turning rays, glints and coins; 5 Codex ultra, a spiral galaxy and a warp jump.
// Super (Codex "persistent"): the screen darkens and stardust spirals into him while he charges; at uBang the
// detonation: a white flash, a screen-wide infinity sign blown out of him with two comets racing round it, shock rings
// in the infinity palette to the screen's edge, a turning sunburst, and stardust that twinkles as it drifts away.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 uSize;     // px
    vec2 uOrigin;   // his centre, px
    vec4 uColor;    // the new look's colour
    vec4 uFrom;     // the colour he leaves
    float uTime;    // s since the change, < 0 = nothing
    float uPixel;   // his pixel, px
    float uSeed;    // 0..1
    float uPower;   // 0..1
    float uSuper;   // 1 = the infinity show
    float uRadius;  // his half-size, px
    float uTheme;   // 1 xhigh, 2..5 the grand shows
    float uBang;    // the detonation, s; 0 = a show without a charge
    float uReach;   // the grand emblem's half-size, px
    vec2 uAim;      // where the grand emblem settles, px: his centre, kept far enough from the screen's edges
};

const float PI = 3.14159265;
const float TAU = 6.2831853;

float hash1(float n) { return fract(sin(n * 127.1 + uSeed * 311.7) * 43758.5453); }
float ease(float x) { x = clamp(x, 0.0, 1.0); return 1.0 - (1.0 - x) * (1.0 - x) * (1.0 - x); }
float fill(float sd) { return clamp(0.5 - sd / max(uPixel, 1.0), 0.0, 1.0); }
void over(inout vec4 acc, vec3 c, float a) { a = clamp(a, 0.0, 1.0); acc = vec4(c * a, a) + acc * (1.0 - a); }
float star(vec2 q, vec2 r) { return sqrt(abs(q.x) / r.x) + sqrt(abs(q.y) / r.y) - 1.0; }
float segment(vec2 p, vec2 a, vec2 b) {
    vec2 ab = b - a;
    return length(p - a - ab * clamp(dot(p - a, ab) / max(dot(ab, ab), 1e-4), 0.0, 1.0));
}
// the infinity palette (tint.frag): cyan, violet, pink, pale gold, looping; no arrays indexed at run time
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
// Claude Code's light colours (tint.frag)
vec3 tone(float i) {
    if (i < 0.5) return vec3(1.0, 0.62, 0.48);
    if (i < 1.5) return vec3(1.0, 0.85, 0.40);
    if (i < 2.5) return vec3(0.56, 0.89, 0.63);
    if (i < 3.5) return vec3(0.61, 0.83, 1.0);
    if (i < 4.5) return vec3(0.79, 0.71, 1.0);
    return vec3(1.0, 0.61, 0.69);
}
vec3 rainbow(float k) {
    k = fract(k) * 6.0;
    float i = floor(k);
    return mix(tone(i), tone(mod(i + 1.0, 6.0)), smoothstep(0.0, 1.0, fract(k)));
}
vec2 lemniscate(float t) { float s = sin(t); return vec2(cos(t), s * cos(t)) / (1.0 + s * s); }
// distance, px, to the lemniscate of half-width a centred on the origin
float lemDist(vec2 p, float a) {
    vec2 q = p / a;
    float x2 = q.x * q.x, y2 = q.y * q.y, s2 = x2 + y2;
    float f = s2 * s2 - (x2 - y2);
    vec2 grad = vec2(4.0 * q.x * s2 - 2.0 * q.x, 4.0 * q.y * s2 + 2.0 * q.y);
    return abs(f) / max(length(grad), 0.05) * a;
}
// beams leaving him: head runs out to len, the tail catches up
void beam(inout vec4 acc, vec2 p, float a, float k, float len, float w0, vec3 c) {
    vec2 dir = vec2(cos(a), sin(a));
    float ru = dot(p, dir), rv = dot(p, vec2(-dir.y, dir.x));
    float head = uRadius * 0.7 + len * ease(k * 1.8), tail = uRadius * 0.7 + len * ease((k - 0.25) * 1.4);
    if (ru < tail || ru > head || head - tail < 1.0) return;
    float w = w0 * (1.0 - (ru - tail) / (head - tail)) * (1.0 - k * 0.5) + uPixel * 0.5;
    over(acc, c, fill(abs(rv) - w));
    over(acc, vec3(1.0, 0.99, 0.95), fill(abs(rv) - w * 0.4));
}


// Claude max: rainbow rings flowing round, rainbow confetti thrown up and fluttering down
void rainbowShow(inout vec4 acc, vec2 g, vec2 p, float d, float t, float R, float reach) {
    float ang = atan(p.y, p.x) / TAU;
    for (int i = 0; i < 3; i++) {
        float f = float(i);
        float k = (t - 0.1 - 0.12 * f) / 0.9;
        if (k <= 0.0 || k >= 1.0) continue;
        float r = R + reach * (0.9 - 0.2 * f) * ease(k);
        float w = max(uPixel * 1.5, R * 0.22 * (1.0 - k));
        over(acc, rainbow(ang * 2.0 + t * 1.5 + f * 0.33), fill(abs(d - r) - w * 0.5) * (1.0 - k * k));
    }
    for (int i = 0; i < 36; i++) {
        float f = float(i), h1 = hash1(f * 1.77 + 3.0), h2 = hash1(f * 6.31 + 2.0), h3 = hash1(f * 4.13 + 8.0);
        float k = (t - 0.04 * h3) / (1.2 + 0.4 * h2);
        if (k <= 0.0 || k >= 1.0) continue;
        float a = -PI * 0.5 + (h1 - 0.5) * 2.6;
        float v = reach * (0.6 + 0.6 * h2);
        vec2 at = uOrigin + vec2(cos(a), sin(a)) * v * ease(k * 1.6) + vec2(sin(t * (6.0 + 6.0 * h3) + f) * R * 0.25, reach * 0.9 * k * k);
        float flip = abs(cos(t * (8.0 + 8.0 * h1) + f));   // fluttering: the paper turns
        vec2 q = abs(g - at);
        float s = uPixel * (1.0 + 1.5 * h3);
        if (q.x < s * (0.3 + 0.7 * flip) && q.y < s * 0.6) over(acc, tone(mod(f, 6.0)), min(1.0, (1.0 - k) * 3.0));
    }
}

// ultracode: bolts leaping out of him, re-struck 20 times a second, the screen flickering
void electricShow(inout vec4 acc, vec2 g, vec2 p, float d, float t, float R, float reach, vec3 col) {
    if (t > 1.3) return;
    float strike = floor(t * 20.0);
    float fade = 1.0 - ease((t - 0.6) / 0.7);
    if (t < 0.7 && hash1(strike * 3.3) > 0.55) over(acc, mix(col, vec3(1.0), 0.5), 0.14);
    for (int i = 0; i < 8; i++) {
        float f = float(i);
        if (hash1(strike * 1.7 + f * 9.0) < 0.35) continue;
        float a = (f + hash1(strike * 2.9 + f)) / 8.0 * TAU;
        vec2 dir = vec2(cos(a), sin(a)), nrm = vec2(-dir.y, dir.x);
        float u = dot(p, dir), v = dot(p, nrm);
        float len = reach * (0.6 + 0.5 * hash1(strike * 5.1 + f * 3.0)) * fade;
        if (u < R * 0.6 || u > len) continue;
        float seg = R * 0.45, x = u / seg, x0 = floor(x);
        float y0 = hash1(x0 * 7.3 + strike * 3.1 + f * 11.0) - 0.5, y1 = hash1((x0 + 1.0) * 7.3 + strike * 3.1 + f * 11.0) - 0.5;
        float amp = R * 0.7 * min(1.0, u / (R * 2.0));
        float zig = mix(y0, y1, fract(x)) * amp;
        float slope = (y1 - y0) * amp / seg;
        float dd = abs(v - zig) / sqrt(1.0 + slope * slope);
        float th = max(uPixel * 0.6, R * 0.05) * (1.0 - u / max(len, 1.0) * 0.7);
        over(acc, col, fill(dd - th * 3.0) * 0.6);
        over(acc, vec3(1.0), fill(dd - th));
    }
    // a crackling ring round him
    float ring = abs(d - R * (1.1 + 0.15 * sin(t * 30.0)));
    float n = step(0.5, hash1(floor(atan(p.y, p.x) * 8.0) + strike));
    over(acc, mix(col, vec3(1.0), n), fill(ring - uPixel * 0.6) * fade * 0.9);
}

// Codex max: golden glints popping all around him and gold coins flung up, spinning
void goldShow(inout vec4 acc, vec2 g, vec2 p, float d, float t, float R, float reach) {
    vec3 gold = vec3(1.0, 0.83, 0.30), pale = vec3(1.0, 0.95, 0.72), deep = vec3(0.78, 0.52, 0.12);
    for (int i = 0; i < 14; i++) {
        float f = float(i), h1 = hash1(f * 2.17 + 5.0), h2 = hash1(f * 3.71 + 1.0), h3 = hash1(f * 8.07 + 4.0);
        float k = (t - 0.08 - 0.9 * h3) / 0.35;
        if (k <= 0.0 || k >= 1.0) continue;
        vec2 at = uOrigin + vec2(cos(h1 * TAU), sin(h1 * TAU)) * (R * 1.2 + reach * 0.75 * h2);
        float r = R * (0.25 + 0.3 * h2) * sin(k * PI);
        if (r > 0.5 && star(g - at, vec2(r * 0.6, r)) < 0.0) over(acc, star(g - at, vec2(r * 0.3, r * 0.5)) < 0.0 ? vec3(1.0) : pale, 1.0);
    }
    for (int i = 0; i < 20; i++) {
        float f = float(i), h1 = hash1(f * 1.41 + 7.0), h2 = hash1(f * 5.93 + 2.0), h3 = hash1(f * 2.77 + 6.0);
        float k = (t - 0.03 * h3) / (1.1 + 0.4 * h2);
        if (k <= 0.0 || k >= 1.0) continue;
        float a = -PI * 0.5 + (h1 - 0.5) * 2.2;
        float v = reach * (0.7 + 0.5 * h2);
        vec2 at = uOrigin + vec2(cos(a) * v * k, sin(a) * v * k * 2.2) + vec2(0.0, reach * 1.6 * k * k);
        float rr = R * (0.13 + 0.06 * h3);
        float spin = abs(cos(t * (9.0 + 6.0 * h1) + f));
        vec2 q = (g - at) / vec2(max(rr * spin, uPixel * 0.5), rr);
        float e = length(q);
        if (e < 1.0) over(acc, e > 0.7 ? deep : (q.x < -0.2 && q.y < -0.1 ? pale : gold), min(1.0, (1.0 - k) * 4.0));
    }
    // a gold shine ring
    float k = t / 0.7;
    if (k < 1.0) over(acc, pale, fill(abs(d - (R + reach * ease(k))) - max(uPixel, R * 0.15 * (1.0 - k))) * (1.0 - k));
}

// Codex ultra: the warp jump, streaks of starlight shooting out, and a nebula ring
void spaceShow(inout vec4 acc, vec2 g, vec2 p, float d, float t, float R, float reach) {
    vec3 blue = vec3(0.43, 0.71, 1.0), violet = vec3(0.61, 0.48, 1.0), white = vec3(0.95, 0.97, 1.0);
    float ang = atan(p.y, p.x);
    for (int i = 0; i < 40; i++) {
        float f = float(i), h1 = hash1(f * 2.53 + 1.0), h2 = hash1(f * 7.77 + 3.0), h3 = hash1(f * 4.41 + 5.0);
        float k = (t - 0.08 * h3) / (0.45 + 0.4 * h2);
        if (k <= 0.0 || k >= 1.0) continue;
        vec2 dir = vec2(cos(h1 * TAU), sin(h1 * TAU));
        float head = R * 0.8 + reach * 1.2 * ease(k), tail = R * 0.8 + reach * 1.2 * ease(k - 0.18 - 0.2 * h2);
        float sd = segment(g, uOrigin + dir * tail, uOrigin + dir * head);
        vec3 c = mod(f, 3.0) < 0.5 ? white : mod(f, 3.0) < 1.5 ? blue : violet;
        over(acc, c, fill(sd - uPixel * (0.35 + 0.4 * h3)) * (1.0 - k));
    }
    // the nebula ring, its edge torn by noise
    float k = t / 1.0;
    if (k < 1.0) {
        float r = R + reach * 1.1 * ease(k);
        float tear = hash1(floor(ang * 10.0) + 3.0) * 0.5 + 0.5;
        float w = R * (0.2 + 0.4 * tear) * (1.0 - k);
        over(acc, mix(violet, blue, tear), fill(abs(d - r) - w) * 0.55 * (1.0 - k));
        over(acc, white, fill(abs(d - r) - uPixel * 0.5) * (1.0 - k));
    }
}

// xhigh: a four-point glint opening out of him, and three comets circling him once as they leave
void glintShow(inout vec4 acc, vec2 g, vec2 p, float t, float R, float reach, vec3 col) {
    float k = (t - 0.04) / 0.75;
    if (k > 0.0 && k < 1.0) {
        float r = mix(R * 0.8, reach * 1.15, ease(k * 1.4)), fade = 1.0 - k * k;
        float out4 = star(p, vec2(r * 1.25, r)), in4 = star(p, vec2(r * 1.25, r) * (0.55 + 0.4 * k));
        if (out4 < 0.0) over(acc, in4 < 0.0 ? mix(col, vec3(1.0), 0.75) : col, (in4 < 0.0 ? 0.55 * (1.0 - k) : 0.9) * fade);
    }
    k = (t - 0.1) / 1.2;
    if (k <= 0.0 || k >= 1.0) return;
    for (int c = 0; c < 3; c++) {
        for (int j = 0; j < 10; j++) {
            float fj = float(j), kj = k - fj * 0.012;
            float a = float(c) / 3.0 * TAU + uSeed * TAU + ease(kj) * TAU;
            vec2 at = uOrigin + vec2(cos(a), sin(a) * 0.75) * (R * 1.15 + reach * 0.55 * ease(kj));
            if (length(g - at) < R * 0.11 * (1.0 - fj / 10.0) + uPixel * 0.4) {
                over(acc, j < 2 ? vec3(1.0) : col, (1.0 - k * k) * (1.0 - fj / 12.0));
                break;
            }
        }
    }
}

void normalShow(inout vec4 acc, vec2 g, float t) {
    float P = clamp(uPower, 0.0, 1.0);
    float R = max(uRadius, 8.0);
    vec2 p = g - uOrigin;
    float d = length(p);
    vec3 col = uColor.rgb, old = uFrom.rgb, white = vec3(1.0, 0.99, 0.95);
    float reach = R * (1.4 + 7.0 * P * P);
    // a glow out of him
    over(acc, col, (0.25 + 0.5 * P) * exp(-max(d - R * 0.6, 0.0) / (R * (0.35 + 0.6 * P))) * exp(-t / (0.12 + 0.2 * P)));
    // the sunburst, from xhigh: more beams the higher
    if (P > 0.5) {
        for (int i = 0; i < 16; i++) {
            float f = float(i), h1 = hash1(f * 3.17 + 1.0), h2 = hash1(f * 5.71 + 3.0);
            if (h1 > (P - 0.45) * 1.8) continue;
            float k = (t - 0.03 * h2) / (0.28 + 0.3 * P);
            if (k <= 0.0 || k >= 1.0) continue;
            beam(acc, p, f / 16.0 * TAU + uSeed * TAU + (h2 - 0.5) * 0.3, k, reach * (0.5 + 0.5 * h2), R * (0.05 + 0.08 * P),
                 mod(f, 2.0) < 0.5 ? col : old);
        }
    }
    // shock rings: one at low, four at the top
    for (int i = 0; i < 4; i++) {
        float f = float(i);
        if (f > P * 3.5) continue;
        float k = (t - 0.06 * f) / (0.3 + 0.5 * P);
        if (k <= 0.0 || k >= 1.0) continue;
        float r = R * 0.8 + reach * (1.0 - 0.15 * f) * ease(k);
        float w = max(uPixel, R * (0.05 + 0.12 * P) * (1.0 - k));
        vec3 c = i == 0 ? white : i == 2 ? old : col;
        over(acc, c, fill(abs(d - r) - w * 0.5) * (1.0 - k * k));
    }
    if (uTheme > 0.5) glintShow(acc, g, p, t, R, reach, col);
    // pixel sparks flying out and falling, every fifth one a twinkling star
    float n = 6.0 + 34.0 * P;
    for (int i = 0; i < 40; i++) {
        float f = float(i);
        if (f >= n) continue;
        float h1 = hash1(f * 2.31 + 4.0), h2 = hash1(f * 6.17 + 8.0), h3 = hash1(f * 9.43 + 1.0), h4 = hash1(f * 3.91 + 6.0);
        float k = (t - 0.05 * h3) / (0.3 + (0.25 + 0.6 * P) * h4 + 0.15);
        if (k <= 0.0 || k >= 1.0) continue;
        float a = h1 * TAU;
        float dist = R * 0.6 + reach * (0.25 + 0.75 * h2) * ease(k);
        vec2 at = uOrigin + vec2(cos(a), sin(a)) * dist + vec2(0.0, R * 0.9 * P * k * k);
        vec3 c = mod(f, 3.0) < 0.5 ? white : mod(f, 3.0) < 1.5 ? col : old;
        float fade = min(1.0, (1.0 - k) * 2.5);
        if (mod(f, 5.0) < 0.5 && P > 0.4) {
            float r = R * (0.12 + 0.12 * P) * (1.0 - k) * (0.7 + 0.3 * sin(t * 40.0 + f));
            if (r > 0.5 && star(g - at, vec2(r, r * 1.35)) < 0.0) over(acc, white, fade);
        } else {
            float s = max(uPixel * 0.5, uPixel * (0.6 + 1.2 * P * h3) * (1.0 - 0.6 * k));
            vec2 q = abs(g - at);
            if (max(q.x, q.y) < s) over(acc, c, fade);
        }
    }
}

// the grand shows' colours, k looping 0..1
vec3 hue(float k) {
    float w = 0.5 + 0.5 * sin(k * TAU);
    if (uTheme < 2.5) return rainbow(k);
    if (uTheme < 3.5) return mix(uColor.rgb, vec3(1.0), w * 0.6);
    if (uTheme < 4.5) return mix(vec3(1.0, 0.76, 0.20), vec3(1.0, 0.95, 0.72), w);
    return mix(vec3(0.43, 0.71, 1.0), vec3(0.66, 0.42, 1.0), w);
}
// a jagged line's sideways offset, -0.5..0.5, at x along it
float jag(float x, float n) {
    float i = floor(x);
    return mix(hash1(i * 7.3 + n), hash1((i + 1.0) * 7.3 + n), fract(x)) - 0.5;
}

// the emblem: q from its centre, a its half-size, both px; u s since the detonation; fade 1..0
void emblem(inout vec4 acc, vec2 q, float a, float u, float fade, float R) {
    vec3 white = vec3(1.0, 0.99, 0.95);
    float r = length(q);
    if (uTheme < 2.5) {
        // a sunburst of twelve uneven rays, turning, the rainbow flowing round it, and its echo further out
        if (r > a * 1.45) return;
        for (int j = 1; j >= 0; j--) {
            float s = a * (j == 0 ? 1.0 : 1.18 + 0.2 * u), shown = j == 0 ? 1.0 : 0.3;
            for (int i = 0; i < 12; i++) {
                float f = float(i), an = f / 12.0 * TAU + u * 0.45 + (hash1(f * 3.3) - 0.5) * 0.16;
                float len = s * (0.78 + 0.24 * hash1(f * 5.9 + 1.0) + 0.05 * sin(u * 9.0 + f * 2.0));
                vec2 dir = vec2(cos(an), sin(an));
                float x = dot(q, dir);
                if (x < 0.0) continue;
                float w = s * 0.062 * (1.0 - 0.45 * clamp(x / len, 0.0, 1.0));
                float sd = segment(q, dir * s * 0.2, dir * len) - w;
                over(acc, rainbow(f / 12.0 + u * 0.5), fill(sd) * fade * shown);
                if (j == 0) over(acc, white, fill(sd + w * 0.68) * fade);
            }
        }
    } else if (uTheme < 3.5) {
        // </> drawn in lightning, re-struck 18 times a second
        float n = floor(u * 18.0) * 3.1, cell = a * 0.13;
        vec2 z = q + vec2(jag(q.y / cell, n), jag(q.x / cell, n + 40.0)) * a * 0.13;
        vec2 m = vec2(abs(z.x), z.y);
        float sd = min(segment(m, vec2(0.72, -0.56) * a, vec2(1.22, 0.0) * a), segment(m, vec2(1.22, 0.0) * a, vec2(0.72, 0.56) * a));
        sd = min(sd, segment(z, vec2(0.26, -0.78) * a, vec2(-0.26, 0.78) * a));
        float w = a * 0.035 + uPixel * 0.5, lit = fade * (0.75 + 0.25 * step(0.3, hash1(n)));
        over(acc, uColor.rgb, exp(-max(sd, 0.0) / (a * 0.09)) * 0.45 * lit);
        over(acc, uColor.rgb, fill(sd - w * 1.7) * lit);
        over(acc, white, fill(sd - w * 0.7) * lit);
    } else if (uTheme < 4.5) {
        // turning rays of glory, and the crown over them
        vec3 gold = vec3(1.0, 0.80, 0.26), deep = vec3(0.80, 0.50, 0.10), pale = vec3(1.0, 0.95, 0.72);
        float ray = step(0.5, fract(atan(q.y, q.x) / TAU * 14.0 + u * 0.35));
        over(acc, pale, ray * 0.28 * fade * (1.0 - smoothstep(a * 0.5, a * 1.5, r)));
        // Keep the golden rays large, but make the crown itself less dominant.
        float crownA = a * 0.72;
        vec2 c = q / crownA;
        c.x /= 1.0 - 0.16 * c.y;
        float x = abs(c.x), top = 0.12 - 0.62 * abs(x - 0.42) / 0.42;
        float sd = max(max(x - 0.84, c.y - 0.5), (top - c.y) * 0.56) * crownA;
        float balls = min(length(c - vec2(0.0, -0.56)), length(vec2(x, c.y) - vec2(0.84, -0.56))) * crownA - crownA * 0.085;
        float line = crownA * 0.03 + uPixel * 0.5;
        float shine = smoothstep(0.16, 0.0, abs(c.x + c.y * 0.5 - (u * 2.2 - 1.3)));
        over(acc, mix(mix(deep, gold, clamp(0.7 - c.y * 0.6, 0.0, 1.0)), vec3(1.0), shine * 0.8), fill(sd) * 0.8 * fade);
        over(acc, pale, fill(abs(sd + line) - line) * fade);
        if (sd < 0.0) over(acc, deep, fill(abs(c.y - 0.2) * crownA - line * 0.6) * fade);
        over(acc, mix(gold, vec3(1.0), shine), fill(balls) * fade);
        float gem = min(abs(c.x) + abs(c.y - 0.35), abs(x - 0.45) + abs(c.y - 0.35)) * crownA - crownA * 0.085;
        over(acc, abs(c.x) < 0.2 ? vec3(1.0, 0.35, 0.40) : vec3(0.40, 0.80, 1.0), fill(gem) * fade);
    } else {
        // a two-armed galaxy seen at a tilt, posterised, its stars twinkling, a bright core
        vec2 c = vec2(q.x * 0.94 + q.y * 0.34, (q.y * 0.94 - q.x * 0.34) / 0.5) / (a * 1.3);
        float rr = length(c);
        if (rr < 1.0) {
            float arm = 0.5 + 0.5 * cos(2.0 * atan(c.y, c.x) - 5.0 * log(rr + 0.06) + u * 4.5);
            float body = floor((arm * arm * (1.0 - rr) * 1.5 + 0.5 * exp(-rr * 5.0)) * 6.0) / 6.0;
            vec3 tint = mix(vec3(0.45, 0.72, 1.0), vec3(0.62, 0.30, 1.0), smoothstep(0.1, 0.8, rr));
            over(acc, vec3(0.06, 0.04, 0.22), 0.55 * fade * (1.0 - smoothstep(0.55, 1.0, rr)));
            over(acc, mix(tint, white, clamp(body - 0.55, 0.0, 1.0)), body * fade);
            vec2 cell = floor(q / uPixel);
            float h = fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453);
            if (h > 0.975 - 0.03 * arm) over(acc, white, fade * (1.0 - rr) * (0.6 + 0.4 * sin(u * 14.0 + h * 900.0)) * 1.3);
            over(acc, white, exp(-rr * 13.0) * 1.3 * fade);
        }
    }
}

void grandShow(inout vec4 acc, vec2 g, float t) {
    float R = max(uRadius, 8.0), E = max(uReach, R);
    vec2 p = g - uOrigin;
    float d = length(p), u = t - uBang;
    vec3 white = vec3(1.0, 0.99, 0.95);
    bool electric = uTheme > 2.5 && uTheme < 3.5;

    // the light dims around him only, melting into the desktop, and comes back after the blast
    float near = 1.0 - smoothstep(E * 0.9, E * 2.3, d);
    over(acc, vec3(0.03, 0.02, 0.08), 0.42 * near * ease(t / uBang) * (1.0 - ease((u - 0.5) / 1.1)) * smoothstep(R, R * 3.0, d));

    if (u < 0.0) {
        float c = t / uBang;
        if (electric) {
            // arcs snapping onto him from all around, more and more of them
            float n = floor(t * 22.0);
            for (int i = 0; i < 9; i++) {
                float f = float(i);
                if (hash1(n * 1.7 + f * 9.0) > 0.25 + 0.65 * c) continue;
                float an = (f + hash1(n * 2.9 + f)) / 9.0 * TAU;
                vec2 dir = vec2(cos(an), sin(an));
                float x = dot(p, dir), len = E * (0.45 + 0.5 * hash1(n + f * 3.0));
                if (x < R * 0.5 || x > len) continue;
                float y = dot(p, vec2(-dir.y, dir.x)) - jag(x / (R * 0.45), n * 3.1 + f * 11.0) * R * 0.8;
                over(acc, uColor.rgb, fill(abs(y) - uPixel * 1.6) * 0.7);
                over(acc, white, fill(abs(y) - uPixel * 0.5));
            }
        } else {
            // streaks of light spiralling into him
            for (int i = 0; i < 30; i++) {
                float f = float(i), h1 = hash1(f * 1.93 + 2.0), h2 = hash1(f * 4.37 + 7.0), h3 = hash1(f * 8.11 + 3.0);
                float t0 = 0.4 * uBang * h3, k = (t - t0) / (uBang - t0);
                if (k <= 0.0 || k >= 1.0) continue;
                float r0 = E * (0.7 + 0.8 * h2), spin = 1.6 + 1.4 * h3, kb = max(0.0, k - 0.1);
                float a1 = h1 * TAU + k * k * spin, a0 = h1 * TAU + kb * kb * spin;
                vec2 at = vec2(cos(a1), sin(a1)) * mix(r0, R * 0.4, k * k), tail = vec2(cos(a0), sin(a0)) * mix(r0, R * 0.4, kb * kb);
                float w = uPixel * (0.4 + 0.7 * h3);
                over(acc, hue(h1 + t * 0.4), fill(segment(p, tail, at) - w) * smoothstep(0.0, 0.2, k));
                over(acc, white, fill(length(p - at) - w * 1.2));
            }
        }
        over(acc, hue(t), 0.75 * c * (0.75 + 0.25 * sin(t * (12.0 + 45.0 * c))) * exp(-max(d - R * 0.3, 0.0) / (R * (0.2 + 0.7 * c))));
        float k = (t - uBang * 0.35) / (uBang * 0.6);
        if (k > 0.0 && k < 1.0) over(acc, hue(t * 2.0), fill(abs(d - mix(R * 4.5, R * 0.8, k * k)) - uPixel) * k);
        return;
    }

    // the blast's flash, around him
    over(acc, mix(hue(0.1), white, 0.6), 0.75 * exp(-u / 0.09) * (1.0 - smoothstep(E * 0.8, E * 2.6, d)));
    over(acc, hue(u), 0.35 * exp(-u / 0.35) * exp(-d / E));

    // shock rings, a thick one then two echoes
    for (int i = 0; i < 3; i++) {
        float f = float(i), k = (u - 0.09 * f) / (0.8 + 0.15 * f);
        if (k <= 0.0 || k >= 1.0) continue;
        float r = R + E * (1.9 - 0.3 * f) * ease(k), w = max(uPixel, R * 0.34 * (1.0 - k));
        vec3 c = uTheme < 2.5 ? rainbow(atan(p.y, p.x) / TAU + u + f * 0.3) : hue(f * 0.3 + u);
        over(acc, c, fill(abs(d - r) - w * 0.5) * (1.0 - k));
        over(acc, white, fill(abs(d - r) - w * 0.15) * (1.0 - k) * 0.8);
    }
    for (int i = 0; i < 16; i++) {
        float f = float(i), h = hash1(f * 5.13 + 2.0), k = (u - 0.04 * h) / (0.5 + 0.3 * h);
        if (k <= 0.0 || k >= 1.0) continue;
        beam(acc, p, f / 16.0 * TAU + u * 0.4 + uSeed * TAU, k, E * (0.9 + 0.8 * h), R * 0.11, hue(f / 16.0));
    }

    // ultracode: the bolt that strikes him from the top of the screen
    if (electric && u < 0.4 && g.y < uOrigin.y) {
        float n = floor(u * 20.0) * 5.3, up = uOrigin.y - g.y;
        float x = p.x - (jag(up / (R * 0.9), n) * 1.7 + jag(up / (R * 0.3), n + 9.0) * 0.5) * R * min(1.0, up / R);
        float w = R * 0.13 * (1.0 - u / 0.4) + uPixel * 0.5;
        over(acc, uColor.rgb, exp(-max(abs(x) - w, 0.0) / (R * 0.35)) * 0.5 * (1.0 - u / 0.4));
        over(acc, uColor.rgb, fill(abs(x) - w * 2.0));
        over(acc, white, fill(abs(x) - w));
    }

    float k = u / 1.7;
    if (k < 1.0) {
        // out of him with an overshoot, then it hangs there growing slowly
        float o = min(u / 0.45, 1.0) - 1.0, grow = 1.0 + 2.4 * o * o * o + 1.4 * o * o;
        emblem(acc, g - mix(uOrigin, uAim, ease(u / 0.4)), mix(R * 0.8, E * 0.95, grow) * (1.0 + 0.08 * k), u, 1.0 - smoothstep(0.55, 1.0, k), R);
    }

    if (uTheme < 2.5) rainbowShow(acc, g, p, d, u, R, E);
    else if (electric) electricShow(acc, g, p, d, u, R, E, uColor.rgb);
    else if (uTheme < 4.5) goldShow(acc, g, p, d, u, R, E);
    else spaceShow(acc, g, p, d, u, R, E);

    // sparks thrown out, then twinkling as they drift
    for (int i = 0; i < 36; i++) {
        float f = float(i), h1 = hash1(f * 2.71 + 9.0), h2 = hash1(f * 7.19 + 4.0), h3 = hash1(f * 3.33 + 1.0);
        float ks = (u - 0.05 * h3) / (1.1 + 0.8 * h2);
        if (ks <= 0.0 || ks >= 1.0) continue;
        vec2 q = p - vec2(cos(h1 * TAU), sin(h1 * TAU)) * (R + E * (0.3 + 1.3 * h2) * ease(ks * 1.5)) - vec2(0.0, R * ks * ks);
        float tw = 0.6 + 0.4 * sin(u * (12.0 + 10.0 * h3) + f), fade = (1.0 - ks) * tw * 1.5;
        if (mod(f, 3.0) < 0.5) {
            float r = R * (0.14 + 0.18 * h3) * (1.0 - 0.6 * ks) * tw;
            if (r > 0.5 && star(q, vec2(r, r * 1.35)) < 0.0) over(acc, mix(hue(h1), white, 0.6), fade);
        } else if (max(abs(q.x), abs(q.y)) < uPixel * (0.6 + 0.8 * h3)) over(acc, hue(h1 + u * 0.2), fade);
    }
}

void superShow(inout vec4 acc, vec2 g, float t) {
    float R = max(uRadius, 8.0);
    vec2 p = g - uOrigin;
    float d = length(p);
    float S = length(uSize);
    vec3 white = vec3(1.0, 0.99, 0.95);
    float u = t - uBang;

    // the screen dims around him while he charges, and lifts after the blast
    float dark = 0.45 * ease(t / 0.8) * (1.0 - ease((t - uBang - 0.15) / 1.4));
    over(acc, vec3(0.03, 0.02, 0.10), dark * smoothstep(R * 1.5, R * 7.0, d));

    if (u < 0.05) {
        // stardust spiralling into him from all over the screen, faster and faster
        for (int i = 0; i < 48; i++) {
            float f = float(i), h1 = hash1(f * 1.93 + 2.0), h2 = hash1(f * 4.37 + 7.0), h3 = hash1(f * 8.11 + 3.0);
            float t0 = 0.35 * h3;
            float k = (t - t0) / (uBang - t0);
            if (k <= 0.0 || k >= 1.0) continue;
            float r0 = S * (0.12 + 0.35 * h2);
            float spin = 2.5 + 2.0 * h3;
            float kb = max(0.0, k - 0.08);
            vec2 at = uOrigin + vec2(cos(h1 * TAU + k * k * spin), sin(h1 * TAU + k * k * spin)) * mix(r0, R * 0.4, k * k);
            vec2 tail = uOrigin + vec2(cos(h1 * TAU + kb * kb * spin), sin(h1 * TAU + kb * kb * spin)) * mix(r0, R * 0.4, kb * kb);
            float w = uPixel * (0.5 + 0.8 * h3);
            vec3 c = cosmic(h1 + t * 0.4);
            over(acc, c, fill(segment(g, tail, at) - w) * smoothstep(0.0, 0.2, k));
            over(acc, white, fill(length(g - at) - w * 1.2));
        }
        // his core charging, pulsing faster
        float c = ease(t / uBang);
        over(acc, cosmic(t * 0.8), 0.75 * c * (0.75 + 0.25 * sin(t * (10.0 + 40.0 * c)))
             * exp(-max(d - R * 0.3, 0.0) / (R * (0.2 + 0.9 * c))));
        // two rings closing in on him
        for (int i = 0; i < 2; i++) {
            float k = (t - 0.3 - 0.2 * float(i)) / 0.6;
            if (k <= 0.0 || k >= 1.0) continue;
            float r = mix(R * 6.0, R * 0.8, k * k);
            over(acc, cosmic(float(i) * 0.5 + t), fill(abs(d - r) - uPixel) * k);
        }
    }
    if (u < 0.0) return;

    // the blast's flash
    over(acc, white, 0.75 * exp(-u / 0.09));
    over(acc, cosmic(0.25 + u * 0.3), 0.3 * exp(-u / 0.35));

    // shock rings in the infinity palette, racing to the screen's edge
    for (int i = 0; i < 5; i++) {
        float f = float(i);
        float k = (u - 0.08 * f) / (1.0 + 0.2 * f);
        if (k <= 0.0 || k >= 1.0) continue;
        float r = R + S * 0.75 * ease(k);
        float w = max(uPixel, R * 0.35 * (1.0 - k));
        over(acc, cosmic(f * 0.25 + u * 0.5), fill(abs(d - r) - w * 0.5) * (1.0 - k));
        over(acc, white, fill(abs(d - r) - w * 0.15) * (1.0 - k) * 0.8);
    }

    // a turning sunburst of 24 beams
    for (int i = 0; i < 24; i++) {
        float f = float(i), h = hash1(f * 5.13 + 2.0);
        float k = (u - 0.04 * h) / (0.8 + 0.4 * h);
        if (k <= 0.0 || k >= 1.0) continue;
        beam(acc, p, f / 24.0 * TAU + u * 0.5 + uSeed * TAU, k, S * (0.25 + 0.3 * h), R * 0.16, cosmic(f / 24.0 + u * 0.4));
    }

    // the infinity sign blown out of him to fill the screen, with two echoes, colours flowing round it
    float big = max(uSize.x, uSize.y) * 0.42;
    for (int j = 0; j < 3; j++) {
        float fj = float(j);
        float k = (u - 0.14 * fj) / 2.0;
        if (k <= 0.0 || k >= 1.0) continue;
        float a = mix(R * 1.2, big * (1.0 - 0.12 * fj), ease(k * 1.3));
        float dist = lemDist(p, a);
        float w = (R * 0.28 + uPixel * 2.0) * (1.0 - 0.7 * k) + uPixel;
        vec3 c = cosmic(atan(p.y, p.x) / TAU + u * 0.6 + fj * 0.25);
        float fade = 1.0 - k * k;
        over(acc, c, fill(dist - w * 2.4) * 0.3 * fade);
        over(acc, c, fill(dist - w) * fade);
        over(acc, white, fill(dist - w * 0.35) * fade * (j == 0 ? 1.0 : 0.5));
    }
    // two comets racing round the main sign
    {
        float k = u / 2.0;
        if (k < 1.0) {
            float a = mix(R * 1.2, big, ease(k * 1.3));
            for (int c = 0; c < 2; c++) {
                for (int j = 0; j < 12; j++) {
                    float fj = float(j);
                    vec2 at = uOrigin + lemniscate(u * 5.0 + float(c) * PI - fj * 0.05) * a;
                    float r = (R * 0.22 + uPixel) * (1.0 - fj / 12.0);
                    if (length(g - at) < r) { over(acc, j < 2 ? white : cosmic(float(c) * 0.5 + fj * 0.05), 1.0 - k * k); break; }
                }
            }
        }
    }

    // stardust thrown out, then twinkling as it drifts
    for (int i = 0; i < 60; i++) {
        float f = float(i), h1 = hash1(f * 2.71 + 9.0), h2 = hash1(f * 7.19 + 4.0), h3 = hash1(f * 3.33 + 1.0), h4 = hash1(f * 5.57 + 6.0);
        float k = (u - 0.05 * h3) / (1.4 + 1.2 * h4);
        if (k <= 0.0 || k >= 1.0) continue;
        float a = h1 * TAU + u * 0.3 * (h2 - 0.5);
        vec2 at = uOrigin + vec2(cos(a), sin(a)) * (R + S * (0.08 + 0.45 * h2) * ease(k * 1.5));
        float tw = 0.6 + 0.4 * sin(u * (12.0 + 10.0 * h3) + f);
        float fade = (1.0 - k) * tw;
        vec3 c = cosmic(h1 + u * 0.2);
        if (mod(f, 3.0) < 0.5) {
            float r = R * (0.15 + 0.2 * h3) * (1.0 - 0.6 * k) * tw;
            if (r > 0.5 && star(g - at, vec2(r, r * 1.35)) < 0.0) over(acc, mix(c, white, 0.6), fade * 1.5);
        } else {
            vec2 q = abs(g - at);
            if (max(q.x, q.y) < uPixel * (0.6 + h3)) over(acc, c, fade * 1.5);
        }
    }
}

void main() {
    vec2 frag = qt_TexCoord0 * uSize;
    vec2 g = uPixel > 1.0 ? (floor(frag / uPixel) + 0.5) * uPixel : frag;
    vec4 acc = vec4(0.0);
    if (uTime >= 0.0) {
        if (uSuper > 0.5) superShow(acc, g, uTime);
        else if (uBang > 0.0) grandShow(acc, g, uTime);
        else normalShow(acc, g, uTime);
    }
    fragColor = acc * qt_Opacity;
}
