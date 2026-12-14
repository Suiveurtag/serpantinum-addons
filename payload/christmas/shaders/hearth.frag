#version 440
// The fireplace along the foot of the system panel's battery box, drawn in one pass: a row of flames (each two
// quadratic tongues, orange with a yellow heart) and, while charging, sparks rising from them. Sizes are in pixels.
// Each pixel looks at its three nearest flames only; the item redraws on the shared twinkle clock (about 12 Hz).
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 extent;
    float unit;
    float corner;    // the box's corner radius: the flames keep clear of it
    float heat;      // 0.22 power saver .. 1 performance
    float phase;     // twinkle clock, seconds
    float sparks;    // 1 while charging
    vec4 sparkColor;
};

// Coverage of a flame tongue at (dx, h): h above its foot, dx from its middle. Its two sides are the quadratic curves
// from the foot corners (+-hw, 0) to the tip (lean, tall), with their control points at (+-hw, 0.45 tall).
float tongue(float dx, float h, float hw, float tall, float lean) {
    if (h < -0.5 || h > tall + 0.5 || tall <= 0.0) return 0.0;
    float s = clamp(h / tall, 0.0, 1.0);
    float t = (sqrt(0.81 + 0.4 * s) - 0.9) / 0.2;
    float w = hw * (1.0 - t * t);
    float edge = w - abs(dx - t * t * lean);
    return clamp(edge + 0.5, 0.0, 1.0) * clamp(h + 0.5, 0.0, 1.0);
}

void main() {
    vec2 px = qt_TexCoord0 * extent;
    float h = extent.y - px.y;
    float pitch = unit * 11.0;
    float count = floor(max(0.0, extent.x - 2.0 * corner) / pitch);
    vec4 color = vec4(0.0);

    float nearest = floor((px.x - corner - unit * 5.0) / pitch + 0.5);
    for (int j = -1; j <= 1; j++) {
        float i = nearest + float(j);
        if (i < 0.0 || i >= count) continue;
        float r = fract(abs(sin(i * 57.31) * 43758.5453));
        float flicker = 0.8 + 0.2 * sin(phase * (7.0 + r * 5.0) + i * 2.7);
        float tall = unit * (3.0 + 11.0 * heat) * (0.55 + 0.45 * r) * flicker;
        float lean = sin(phase * 4.0 + i) * unit * 3.0;
        float hw = unit * 5.0;
        float dx = px.x - (corner + i * pitch + unit * 5.0);
        float outer = tongue(dx, h, hw, tall, lean);
        if (outer <= 0.0) continue;
        float inner = tongue(dx, h, hw * 0.5, tall * 0.55, lean * 0.6);
        vec3 rgb = mix(vec3(1.0, 0.416, 0.102), vec3(1.0, 0.827, 0.353), inner);
        float a = max(outer, inner) * 0.55;
        color = vec4(rgb * a, a) + color * (1.0 - a);
    }

    if (sparks > 0.5) {
        for (int k = 0; k < 12; k++) {
            float fk = float(k);
            float r = fract(abs(sin(fk * 91.17) * 437.5));
            float life = fract(phase * (0.5 + r * 0.6) + fk / 12.0);
            float size = unit * (2.0 + 2.0 * r);
            vec2 c = vec2(extent.x * ((fk + r) / 12.0) + sin(life * 9.0 + fk) * unit * 5.0,
                          extent.y - life * extent.y * 0.4) + size * 0.5;
            float a = clamp(size * 0.5 - length(px - c) + 0.5, 0.0, 1.0) * sin(life * 3.14159265) * sparkColor.a;
            color = vec4(sparkColor.rgb * a, a) + color * (1.0 - a);
        }
    }

    fragColor = color * qt_Opacity;
}
