#version 440
// The show when Clawd changes into an effort look (ClawdOverlay.qml, js/effort.mjs shift()), on his pixel grid, behind him.
// Normal: a glow, shock rings in the new and the old colour, beams and pixel sparks; their number, reach and life grow
// with uPower (low: one small ring; ultracode: a screen flash, four rings, a full sunburst, forty sparks).
// Super (Codex "persistent"): the screen darkens and stardust spirals into him while he charges; at 0.9 s the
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
};

const float PI = 3.14159265;
const float TAU = 6.2831853;
const float BANG = 0.9;   // the super show's detonation, s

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

void normalShow(inout vec4 acc, vec2 g, float t) {
    float P = clamp(uPower, 0.0, 1.0);
    float R = max(uRadius, 8.0);
    vec2 p = g - uOrigin;
    float d = length(p);
    vec3 col = uColor.rgb, old = uFrom.rgb, white = vec3(1.0, 0.99, 0.95);
    float reach = R * (1.4 + 7.0 * P * P);
    // the top efforts flash the whole screen
    if (P > 0.6) over(acc, mix(col, white, 0.4), 0.2 * (P - 0.6) / 0.4 * exp(-t / 0.07));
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

void superShow(inout vec4 acc, vec2 g, float t) {
    float R = max(uRadius, 8.0);
    vec2 p = g - uOrigin;
    float d = length(p);
    float S = length(uSize);
    vec3 white = vec3(1.0, 0.99, 0.95);
    float u = t - BANG;

    // the screen dims around him while he charges, and lifts after the blast
    float dark = 0.45 * ease(t / 0.8) * (1.0 - ease((t - BANG - 0.15) / 1.4));
    over(acc, vec3(0.03, 0.02, 0.10), dark * smoothstep(R * 1.5, R * 7.0, d));

    if (u < 0.05) {
        // stardust spiralling into him from all over the screen, faster and faster
        for (int i = 0; i < 48; i++) {
            float f = float(i), h1 = hash1(f * 1.93 + 2.0), h2 = hash1(f * 4.37 + 7.0), h3 = hash1(f * 8.11 + 3.0);
            float t0 = 0.35 * h3;
            float k = (t - t0) / (BANG - t0);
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
        float c = ease(t / BANG);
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
        else normalShow(acc, g, uTime);
    }
    fragColor = acc * qt_Opacity;
}
