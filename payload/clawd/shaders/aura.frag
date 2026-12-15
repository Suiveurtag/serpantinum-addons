#version 440
// What floats around Clawd while an agent works at the top efforts (ClawdOverlay.qml), drawn on his pixel grid over a
// rectangle that extends his sprite by a margin. Mode 3 electric: jagged lightning bolts leaping from his body, flying sparks;
// 4 gold: four-point glints popping on and around him, golden dust rising; 5 space: twinkling stars of two sizes,
// drifting dust, a shooting star; 6 infinity (Codex "persistent"): a glowing figure eight floating over his head like a
// halo, its colours flowing round it forever and two comets chasing each other along it, rings of light leaving him one after
// another, stardust spiralling into him, little infinity signs rising at his sides, stars twinkling. uBody = his sprite's cells inside the grid (x, y, w, h); uColor = the look's colour.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 uColor;
    vec4 uBody;
    float uMode;
    float uTime;
    vec2 uGrid;
};

float hash(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

// a cell on a glint: a plus of arm length l, with diagonal sparkle at the full size
float plusAt(vec2 d, float l) {
    float on = 0.0;
    if (d.x == 0.0 && abs(d.y) <= l) on = 1.0;
    if (d.y == 0.0 && abs(d.x) <= l) on = 1.0;
    
    return on;
}

// the infinity palette (tint.frag): cyan, violet, pink, pale gold, looping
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
vec2 lemniscate(float t) {
    float s = sin(t);
    return vec2(cos(t), s * cos(t)) / (1.0 + s * s);
}
// a 7x4 infinity sign: .##.##. / #..#..# / #..#..# / .##.##.
float glyph(vec2 d) {
    if (d.x < 0.0 || d.y < 0.0 || d.x > 6.0 || d.y > 3.0) return 0.0;
    bool edge = d.y < 0.5 || d.y > 2.5;
    if (edge) return (d.x == 1.0 || d.x == 2.0 || d.x == 4.0 || d.x == 5.0) ? 1.0 : 0.0;
    return (d.x == 0.0 || d.x == 3.0 || d.x == 6.0) ? 1.0 : 0.0;
}
// a over b, premultiplied
vec4 over(vec4 a, vec4 b) { return a + b * (1.0 - a.a); }

vec4 electric(vec2 cell) {
    vec2 ctr = uBody.xy + uBody.zw * 0.5;
    vec2 hext = uBody.zw * 0.5;
    vec3 white = mix(uColor.rgb, vec3(1.0), 0.85);
    float core = 0.0;
    float glow = 0.0;
    for (int i = 0; i < 5; i++) {
        float fi = float(i);
        float slot = floor(uTime * 11.0 + fi * 3.0);          // each bolt re-forms about 11 times a second, staggered
        if (hash(vec2(fi, slot)) < 0.35) continue;              // and some slots are dark: it flickers
        float a = hash(vec2(fi * 5.0, slot * 0.37)) * 6.2831853;
        vec2 dir = vec2(cos(a), sin(a));
        vec2 stepv = abs(dir.x) > abs(dir.y) ? vec2(sign(dir.x), 0.0) : vec2(0.0, sign(dir.y));
        vec2 side = vec2(abs(stepv.y), abs(stepv.x));
        vec2 pos = floor(ctr + dir * hext * 0.8);
        float len = 3.0 + floor(hash(vec2(slot, fi + 9.0)) * 4.0);
        for (int s = 0; s < 8; s++) {
            if (float(s) > len) break;
            vec2 d = abs(cell - pos);
            float dist = max(d.x, d.y);
            if (dist < 0.5) core = 1.0;
            else if (dist < 1.5) glow = max(glow, step(0.82, hash(cell + slot)));
            pos += stepv;
            pos += side * (floor(hash(vec2(fi * 13.0 + float(s), slot)) * 3.0) - 1.0);
            // a short fork off the middle of the bolt
            if (float(s) == floor(len * 0.5)) {
                vec2 fork = pos;
                for (int f = 0; f < 2; f++) {
                    fork += side * (hash(vec2(slot, fi)) < 0.5 ? 1.0 : -1.0) + stepv * step(0.4, hash(vec2(float(f), slot + fi)));
                    vec2 e = abs(cell - fork);
                    if (max(e.x, e.y) < 0.5) core = 1.0;
                }
            }
        }
        // a spark thrown off by the bolt
        float sp = fract(uTime * 4.0 + fi * 0.37);
        vec2 spark = floor(ctr + dir * (hext * 0.8 + vec2(1.0) + sp * 5.0));
        if (spark == cell) core = max(core, 1.0 - sp);
    }
    vec3 rgb = white * core + mix(uColor.rgb, vec3(1.0), 0.3) * glow * (1.0 - core);
    float a = max(core, glow * 0.9);
    return vec4(rgb * a, a);
}

vec4 gold(vec2 cell) {
    vec3 gold = vec3(1.0, 0.83, 0.30);
    vec3 pale = vec3(1.0, 0.95, 0.70);
    vec3 col = vec3(0.0);
    float a = 0.0;
    for (int i = 0; i < 6; i++) {
        float fi = float(i);
        float cyc = uTime * 0.85 + hash(vec2(fi, 1.0)) * 7.0;
        float slot = floor(cyc);
        float p = fract(cyc);
        vec2 pos = floor(uBody.xy + vec2(hash(vec2(fi, slot)) * uBody.z, hash(vec2(slot, fi + 4.0)) * uBody.w));
        float l = floor(sin(p * 3.14159) * 1.99);
        vec2 d = cell - pos;
        if (plusAt(d, l) > 0.5) {
            col = (d.x == 0.0 && d.y == 0.0) ? vec3(1.0) : gold;
            a = 1.0;
        }
    }
    for (int j = 0; j < 7; j++) {
        float fj = float(j);
        float k = fract(uTime * (0.25 + 0.2 * hash(vec2(fj, 2.0))) + hash(vec2(fj, 3.0)));
        vec2 dust = floor(vec2(uBody.x + hash(vec2(fj, 4.0)) * uBody.z, uBody.y + uBody.w * 1.0 - k * uBody.w * 1.2));
        if (dust == cell) { col = mod(fj, 2.0) < 1.0 ? gold : pale; a = 1.0; }
    }
    return vec4(col * a, a);
}

vec4 space(vec2 cell) {
    vec3 col = vec3(0.0);
    float a = 0.0;
    for (int i = 0; i < 9; i++) {
        float fi = float(i);
        vec2 pos = floor(vec2(hash(vec2(fi, 5.0)), hash(vec2(fi, 6.0))) * uGrid);
        float ph = fract(uTime * (0.3 + 0.4 * hash(vec2(fi, 7.0))) + hash(vec2(fi, 8.0)));
        if (ph > 0.75) continue;                                   // dark part of its twinkle
        float big = step(0.25, ph) * step(ph, 0.45) * step(0.75, hash(vec2(fi, 9.0)));
        vec2 d = cell - pos;
        float on = (d.x == 0.0 && d.y == 0.0) ? 1.0 : 0.0;
        if (big > 0.5 && abs(d.x) + abs(d.y) == 1.0) on = 1.0;
        if (on > 0.5) {
            float c = hash(vec2(fi, 10.0));
            col = c < 0.4 ? vec3(1.0) : c < 0.7 ? vec3(0.62, 0.85, 1.0) : vec3(0.72, 0.61, 1.0);
            a = 1.0;
        }
    }
    // a shooting star across the whole rectangle every few seconds
    float cyc = uTime * 0.33;
    float slot = floor(cyc);
    float p = fract(cyc) * 2.2;
    if (p < 1.0) {
        float top = floor(hash(vec2(slot, 1.0)) * uGrid.y * 0.4);
        vec2 head = vec2(p * (uGrid.x + 8.0) - 4.0, top + p * (uGrid.x + 8.0) * 0.45);
        vec2 t = head - cell;
        if (t.x >= 0.0 && t.x < 4.0 && abs(t.y - t.x * 0.45) < 0.55) {
            float f = 1.0 - t.x / 4.0;
            col = mix(vec3(0.62, 0.7, 1.0), vec3(1.0), f);
            a = f;
        }
    }
    return vec4(col * a, a);
}

vec4 infinity(vec2 cell) {
    vec2 bctr = uBody.xy + uBody.zw * 0.5;
    bool inside = cell.x >= uBody.x && cell.x < uBody.x + uBody.z && cell.y >= uBody.y && cell.y < uBody.y + uBody.w;
    vec4 o = vec4(0.0);
    // stars around him, in the palette
    for (int i = 0; i < 10; i++) {
        float fi = float(i);
        vec2 pos = floor(vec2(hash(vec2(fi, 15.0)), hash(vec2(fi, 16.0))) * uGrid);
        float ph = fract(uTime * (0.35 + 0.4 * hash(vec2(fi, 17.0))) + hash(vec2(fi, 18.0)));
        if (ph > 0.7 || inside) continue;
        vec2 d = cell - pos;
        float on = (d.x == 0.0 && d.y == 0.0) ? 1.0 : 0.0;
        if (ph > 0.25 && ph < 0.45 && abs(d.x) + abs(d.y) == 1.0) on = 0.8;
        if (on > 0.0) o = over(vec4(cosmic(hash(vec2(fi, 19.0))) * on, on), o);
    }
    // rings of light leaving him, one after another, forever
    float reach = length(vec2(uGrid.x, uGrid.y)) * 0.5;
    for (int r = 0; r < 2; r++) {
        float k = fract(uTime * 0.32 + float(r) * 0.5);
        float rad = mix(length(uBody.zw) * 0.45, reach, k);
        vec2 e = (cell + 0.5 - bctr) * vec2(1.0, 1.35);
        if (!inside && abs(length(e) - rad) < 0.55) {
            float a = (1.0 - k) * 0.75;
            o = over(vec4(cosmic(k * 0.8 + uTime * 0.1) * a, a), o);
        }
    }
    // stardust spiralling into him
    for (int i = 0; i < 8; i++) {
        float fi = float(i);
        float k = fract(uTime * (0.22 + 0.08 * hash(vec2(fi, 21.0))) + hash(vec2(fi, 22.0)));
        float ang = hash(vec2(fi, 23.0)) * 6.2831853 + k * 7.0;
        vec2 rad = mix(uBody.zw * 0.5, uGrid * 0.5, 1.0 - k);
        vec2 pos = floor(bctr + vec2(cos(ang), sin(ang)) * rad);
        if (pos == cell && !inside) { float a = 0.4 + 0.6 * k; o = over(vec4(cosmic(fi * 0.13 + k) * a, a), o); }
    }
    // little infinity signs rising at his sides
    for (int g = 0; g < 2; g++) {
        float fg = float(g);
        float k = fract(uTime * 0.2 + fg * 0.5);
        float x0 = fg < 0.5 ? floor(uBody.x * 0.5 - 3.5) : uBody.x + uBody.z + floor(uBody.x * 0.5 - 3.5);
        float y0 = floor(uBody.y + uBody.w - 2.0 - k * (uBody.w + 2.0));
        float on = glyph(cell - vec2(x0, y0));
        if (on > 0.0 && !inside) { float a = sin(k * 3.14159265); o = over(vec4(cosmic(k + fg * 0.5) * a, a), o); }
    }
    // the halo: a figure eight floating over his head, its colours flowing round it, two comets chasing each other on it
    vec2 hctr = vec2(bctr.x, uBody.y - 3.5 + floor(sin(uTime * 1.6) * 0.9 + 0.5));
    vec2 hs = vec2(uBody.z * 0.48, 8.0);
    // the figure eight only reaches this box (lemniscate |y| <= 0.3536): everywhere else skips its ~100 samples
    vec2 hd = abs(cell + 0.5 - hctr);
    if (hd.x < hs.x + 2.0 && hd.y < hs.y * 0.3536 + 2.0) {
        float track = 0.0;
        float tpos = 0.0;
        for (int j = 0; j < 56; j++) {
            float t = float(j) / 56.0 * 6.2831853;
            vec2 at = hctr + lemniscate(t) * hs;
            if (length(cell + 0.5 - at) < 0.62) { track = 1.0; tpos = t; }
        }
        float glowT = 0.0;
        if (track < 0.5) {
            for (int j = 0; j < 28; j++) {
                float t = float(j) / 28.0 * 6.2831853;
                vec2 at = hctr + lemniscate(t) * hs;
                if (length(cell + 0.5 - at) < 1.5) glowT = 1.0;
            }
            if (glowT > 0.5 && !inside) { float a = 0.22; o = over(vec4(cosmic(uTime * 0.15) * a, a), o); }
        } else {
            float a = 0.85;
            o = over(vec4(cosmic(tpos / 6.2831853 - uTime * 0.35) * a, a), o);
        }
        float best = 0.0;
        vec3 lc = vec3(1.0);
        for (int k = 0; k < 2; k++) {
            float t0 = uTime * 2.0 + float(k) * 3.14159265;
            for (int j = 0; j < 12; j++) {
                float fj = float(j);
                vec2 at = hctr + lemniscate(t0 - fj * 0.12) * hs;
                float w = 1.0 - fj / 12.0;
                if (length(cell + 0.5 - at) < (j < 2 ? 1.05 : 0.7) && w > best) { best = w; lc = j < 2 ? vec3(1.0) : cosmic(float(k) * 0.5 - fj * 0.05); }
            }
        }
        if (best > 0.0) o = over(vec4(lc * best, best), o);
    }
    return o;
}

void main() {
    vec2 cell = floor(qt_TexCoord0 * uGrid);
    vec4 o = vec4(0.0);
    if (uMode > 5.5) o = infinity(cell);
    else if (uMode > 4.5) o = space(cell);
    else if (uMode > 3.5) o = gold(cell);
    else if (uMode > 2.5) o = electric(cell);
    fragColor = o * qt_Opacity;
}
