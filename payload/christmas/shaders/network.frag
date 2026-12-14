#version 440
// One garland of the Christmas network panel, from a hub to a card: its C9 bulbs hang from a quadratic curve and
// chase outward while connected (only breathe otherwise), in one pass for the whole strand. The bulb is drawn as in
// lights.frag, its glow faded out round it. Sizes are in pixels, points in this item's coordinates; the wire
// itself is a Shape under it. Redraws only when the shared twinkle clock moves.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 extent;
    vec2 from;
    vec2 control;
    vec2 to;
    float unit;
    float count;     // bulbs on the strand
    float lit;       // how far along the strand the bulbs are on, 0..1
    float phase;     // twinkle clock, seconds
    float mode;      // 0 steady, 1 connected chase, 2 breathing
    float strandIndex; // the strand's index
    float lights;    // 0 classic, 1 warm white, 2 candy cane, 3 nordic; < 0 a random style per bulb
    float glow;
};

float hash(float n, float seed) { return fract(sin(n * 12.9898 + seed * 78.233) * 43758.5453); }

vec3 bulbColor(float seed, float style) {
    if (style < 0.5) {
        int i = int(mod(floor(seed * 4.0), 4.0));
        return i == 0 ? vec3(1.0, 0.27, 0.22) : i == 1 ? vec3(1.0, 0.74, 0.22) : i == 2 ? vec3(0.22, 0.85, 0.45) : vec3(0.27, 0.62, 1.0);
    }
    if (style < 1.5) return mix(vec3(1.0, 0.78, 0.45), vec3(1.0, 0.88, 0.66), hash(0.0, seed));
    if (style < 2.5) return vec3(1.0, 0.2, 0.28);
    return vec3(0.6, 0.85, 1.0);
}

vec4 over(vec4 top, vec4 under) { return top + under * (1.0 - top.a); }

// One lit bulb hanging from its socket at the origin of d; its glow reaches `reach` around the glass.
vec4 bulbAt(vec2 d, float bulb, float seed, float style, float reach) {
    vec2 hc = vec2(0.0, bulb * 2.4);
    float r = length(d - hc);
    if (r > reach) return vec4(0.0);
    vec3 tint = bulbColor(seed, style);
    float g = (exp(-pow(r / (bulb * 2.1), 2.0)) * 0.85 + exp(-r / (bulb * 3.2)) * 0.15) * glow;
    // the faint wide bloom fades out round the bulb instead of being cut square
    g *= 1.0 - smoothstep(reach * 0.55, reach, r);
    vec4 color = vec4(tint * g, min(1.0, g * 0.55));

    float tilt = (hash(11.0, seed) - 0.5) * 0.5;
    float cs = cos(tilt), sn = sin(tilt);
    d = vec2(cs * d.x + sn * d.y, -sn * d.x + cs * d.y);
    float sock = (1.0 - smoothstep(bulb * 0.5, bulb * 0.5 + 0.8, abs(d.x)))
               * (1.0 - smoothstep(bulb * 1.05, bulb * 1.05 + 0.8, d.y)) * step(-0.6, d.y);
    vec3 sockColor = vec3(0.08, 0.11, 0.085) + 0.08 * (1.0 - abs(d.x) / bulb);
    color = over(vec4(sockColor * sock, sock), color);

    float ry = bulb * 1.5;
    vec2 q = d - vec2(0.0, bulb + ry * 0.92);
    float rx = bulb * (1.0 - 0.38 * clamp(q.y / ry, 0.0, 1.0));
    float sd = (length(vec2(q.x / rx, q.y / ry)) - 1.0) * min(rx, ry);
    float body = 1.0 - smoothstep(-0.7, 0.5, sd);
    if (body > 0.0) {
        float core = exp(-dot(q / vec2(rx, ry), q / vec2(rx, ry)) * 2.2);
        vec3 glass = mix(tint * 1.05, vec3(1.0, 0.98, 0.9), core * 0.6);
        vec2 s = q - vec2(-rx * 0.35, -ry * 0.4);
        glass += vec3(exp(-dot(s, s) / (bulb * bulb * 0.08)) * 0.65);
        color = over(vec4(glass * body, body), color);
    }
    return color;
}

void main() {
    vec2 px = qt_TexCoord0 * extent;
    vec4 color = vec4(0.0);
    float bulb = unit * 3.5;
    for (int k = 0; k < 14; k++) {
        float i = float(k);
        if (i >= count) break;
        float p = (i + 0.5) / max(1.0, count);
        if (lit <= p) continue;
        float q = 1.0 - p;
        vec2 at = q * q * from + 2.0 * q * p * control + p * p * to;
        vec2 d = px - at;
        if (abs(d.x) > unit * 13.0 || d.y < -unit * 5.0 || d.y > unit * 22.0) continue;
        float wave = mode < 0.5 ? 1.0
            : mode < 1.5 ? pow(0.5 + 0.5 * sin(phase * 6.0 - i * 1.1 + strandIndex), 3.0)
            : 0.3 + 0.2 * sin(phase * 1.4 + i + strandIndex * 2.0);
        float power = 0.3 + 0.7 * wave;
        float seed = (i + strandIndex) / 4.0;
        float style = lights < 0.0 ? floor(hash(5.0, seed) * 4.0) : lights;
        color = over(bulbAt(d, bulb, seed, style, unit * 12.0) * power, color);
    }
    fragColor = color * qt_Opacity;
}
