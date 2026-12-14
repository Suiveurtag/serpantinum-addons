#version 440
// The fine fairy lights across the top of the Christmas banner: a copper wire swagged between hooks, with a grain of
// warm light every few pixels that breathes along the string. Sizes are in pixels; the hooks and sags are the
// banner's own (ChristmasBannerGarlands.fairyHooks / fairySags). Redraws only when `phase` or `lit` changes.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 extent;
    float unit;
    float inset;
    float span;
    float phase;     // 0..1, one turn of the chase
    float lit;
    vec4 warm;
};

const float hooks[10] = float[](0.0, 0.07, 0.19, 0.31, 0.445, 0.57, 0.69, 0.81, 0.92, 1.0);
const float sags[9] = float[](4.0, 5.0, 3.5, 6.0, 4.5, 5.5, 4.0, 6.0, 3.5);
const float hookY = 1.6;

float hx(float f) { return inset + f * span; }

// the wire's height at x and its slope there
vec2 swag(float x) {
    for (int i = 0; i < 9; i++) {
        float a = hx(hooks[i]), b = hx(hooks[i + 1]);
        if (x >= a && x <= b) {
            float w = max(1.0, b - a);
            float t = (x - a) / w;
            float s = sags[i] * unit;
            return vec2(hookY * unit + s * 4.0 * t * (1.0 - t), s * 4.0 * (1.0 - 2.0 * t) / w);
        }
    }
    return vec2(hookY * unit, 0.0);
}

vec4 over(vec4 top, vec4 under) { return top + under * (1.0 - top.a); }
vec4 disc(vec2 px, vec2 c, float r, vec3 rgb, float alpha) {
    float a = clamp(r - length(px - c) + 0.5, 0.0, 1.0) * alpha;
    return vec4(rgb * a, a);
}

void main() {
    vec2 px = qt_TexCoord0 * extent;
    vec4 color = vec4(0.0);
    if (span <= 0.0) { fragColor = color; return; }
    float start = hx(0.0), end = hx(1.0);

    if (px.x >= start && px.x <= end) {
        vec2 w = swag(px.x);
        float d = abs(px.y - w.x) / sqrt(1.0 + w.y * w.y);
        float width = max(0.6, 0.45 * unit);
        float a = clamp(width * 0.5 - d + 0.5, 0.0, 1.0) * 0.55;
        color = vec4(vec3(0.72, 0.5, 0.32) * a, a);
    }

    float pitch = 5.2 * unit;
    float first = start + 2.0 * unit;
    float nearest = floor((px.x - first) / pitch + 0.5);
    vec4 halos = vec4(0.0), cores = vec4(0.0);
    for (int j = -1; j <= 1; j++) {
        float i = nearest + float(j);
        float x = first + i * pitch;
        if (i < 0.0 || x >= end) continue;
        vec2 c = vec2(x, swag(x).x + 0.4 * unit);
        if (lit > 0.5) {
            float bri = 0.3 + 0.7 * (0.5 + 0.5 * sin(phase * 6.28318531 * 3.0 - i * 0.55 + mod(i, 7.0) * 0.9));
            halos = over(disc(px, c, 2.3 * unit, warm.rgb, 0.22 * bri), halos);
            cores = over(disc(px, c, 0.75 * unit, vec3(1.0, 0.97, 0.88), 0.35 + 0.65 * bri), cores);
        } else {
            cores = over(disc(px, c, 0.65 * unit, vec3(0.85, 0.78, 0.66), 0.4), cores);
        }
    }
    color = over(cores, over(halos, color));
    fragColor = color * qt_Opacity;
}
