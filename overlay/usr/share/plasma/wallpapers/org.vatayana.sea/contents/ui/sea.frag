#version 440
// The sea of Vatayana's wallpaper, worked out anew for every picture: the same light as in tools/make-wallpaper.py.
// Ten big waves, and two sizes of the same tile of small ones (tools/make-waves.py), each laid down twice, travel towards us.
// After a change:  qsb --glsl "300 es,330,150" --hlsl 50 --msl 12 -o sea.frag.qsb sea.frag
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float time;         // seconds, from 0 to 7200: then every tile is back where it began
    float across;       // how many dots wide the picture is
    float night;        // 0 or 1
};
layout(binding = 1) uniform sampler2D picture;
layout(binding = 2) uniform sampler2D waves;

const float EYE = 2.6, HORIZON = 0.40, FIELD = 1.15;    // as in make-wallpaper.py
const vec3 SUN = vec3(0.15249, 0.09641, 0.98359);
const float SIZE[2] = float[2](37.7, 6.13), STEEP[2] = float[2](0.125, 0.095);           // of the tiles, in metres
const vec2 GO[2] = vec2[2](vec2(75.0, 210.0), vec2(150.0, 380.0));                     // whole tiles in 7200 seconds
const vec4 SWELL[10] = vec4[10](                     // the biggest waves: how close together, right and ahead; how quick; how high
    vec4(0.02821, 0.20071, 0.7051130, 0.08881), vec4(-0.13317, 0.22164, 0.7967428, 0.08508),
    vec4(0.20501, 0.24432, 0.8840093, 0.07525), vec4(-0.08651, 0.40701, 1.0096730, 0.06729),
    vec4(0.23191, 0.45515, 1.1196287, 0.05873), vec4(-0.51043, 0.39880, 1.2601277, 0.05249),
    vec4(0.19241, 0.77171, 1.3971361, 0.04526), vec4(0.84578, 0.52850, 1.5638150, 0.03810),
    vec4(-0.58580, 1.05681, 1.7217673, 0.03310), vec4(0.83465, 1.28525, 1.9381881, 0.02741));

vec4 water(int i, vec2 at, float dot_)                  // slope right, slope ahead, height, roughness too small to see
{
    float size = SIZE[i], steep = STEEP[i];
    float level = clamp(log2(max(dot_ * 512.0 / size, 1.0)), 0.0, 9.0);
    vec2 go = GO[i] * (time / 7200.0);
    vec3 a = textureLod(waves, at / size + go, level).rgb - 0.5;
    vec3 b = textureLod(waves, vec2(-at.x, at.y) / size + go * vec2(0.8, 1.0) + vec2(0.37, 0.61), level).rgb - 0.5;
    vec3 both = (a + b * vec3(-1.0, 1.0, 1.0)) * 0.7071;
    float kept = 1.0 - smoothstep(-0.6, 6.4, level) * step(0.001, level);
    return vec4(both.xy * 6.0 * steep, both.z * 8.0 * 0.01284 * steep * size, steep * steep * (1.0 - kept * kept));
}

vec3 swell(vec2 at)                                     // slope right, slope ahead, height
{
    vec3 all = vec3(0.0);
    for (int i = 0; i < 10; i++) {
        vec4 w = SWELL[i];
        float where = dot(w.xy, at) + w.z * time + float(i * i) * 1.7;
        all += w.w * vec3(w.xy * cos(where), sin(where));
    }
    return all;
}

float above(vec3 ray, float t, float one)               // how far above the waves the line of sight is after t metres
{
    vec2 at = ray.xz * t;
    return EYE + ray.y * t - swell(at).z - water(0, at, t * one * 2.0).z;
}

vec3 sky(vec3 d)
{
    float t = sqrt(clamp(d.y, 0.0, 1.0)), toward = clamp(dot(d, SUN), 0.0, 1.0);
    vec3 low = mix(vec3(1.25, 0.76, 0.32), vec3(0.150, 0.185, 0.270), night);
    vec3 high = mix(vec3(0.30, 0.21, 0.17), vec3(0.010, 0.017, 0.042), night);
    vec3 glow = mix(vec3(1.5, 0.90, 0.36), vec3(0.52, 0.43, 0.27), night);
    vec3 all = mix(high, low, exp(-3.1 * t)) * (0.55 + 0.75 * pow(toward, 6.0));
    all = mix(all, vec3(0.22, 0.50, 0.90), smoothstep(0.08, 0.50, d.y) * (1.0 - night));        // by day it's blue high up, and so is the water
    return all + glow * (pow(toward, 90.0) * 0.55 + pow(toward, 900.0) * 1.6);
}

void main()
{
    vec2 at = qt_TexCoord0;
    vec3 colour = texture(picture, at).rgb;
    float below = at.y - HORIZON;
    if (below > 0.0008) {
        vec3 ray = normalize(vec3((at.x - 0.5) * FIELD, -below * FIELD * 9.0 / 16.0, 1.0));
        float one = FIELD / across;                     // how wide one dot is, a metre away
        // Walk along the line of sight until it dips below the waves, then home in.
        float near = (EYE - 0.7) / -ray.y, far = (EYE + 0.7) / -ray.y, before = near, high = 1.0, t = far;
        for (int s = 0; s <= 12; s++) {
            float now = mix(near, far, float(s) / 12.0), here = above(ray, now, one);
            if (here < 0.0) {
                t = now;
                for (int again = 0; again < 4 && s > 0; again++) {
                    t = mix(before, now, clamp(high / (high - here), 0.1, 0.9));
                    float there = above(ray, t, one);
                    if (there < 0.0) { now = t; here = there; } else { before = t; high = there; }
                }
                break;
            }
            before = now;
            high = here;
        }
        vec2 place = ray.xz * t;
        // A dot covers a long thin strip of distant water; use a size in between.
        float foot = t * one / sqrt(clamp(-ray.y, 0.004, 1.0)) * 1.5;
        vec4 w = vec4(swell(place), 0.0) + water(0, place, foot) + water(1, place, foot);
        float rough = w.w + 0.0006;

        vec3 n = normalize(vec3(-w.x, 1.0, -w.y));
        // Wave backs we can't really see turn gently towards us, without an edge where that begins
        float turned = -dot(ray, n), facing = 0.5 * (turned + sqrt(turned * turned + 0.030));
        n = normalize(n - ray * (facing - turned));
        float mirror = 0.02 + 0.98 * pow(1.0 - facing, 5.0) / (1.0 + 9.0 * rough);
        vec3 bounce = ray + 2.0 * facing * n;
        bounce.y = abs(bounce.y) + sqrt(rough) * 0.35;

        // Glints: how many of the tiny facets in this dot point the sun at us?
        vec3 between = normalize(SUN - ray);
        float c = clamp(dot(between, n), 0.01, 1.0), spread = rough + 0.0009;
        float glint = exp(-(1.0 / (c * c) - 1.0) / spread) / (3.14159 * spread * c * c * c * c);
        glint = min(glint * (0.02 + 0.98 * pow(1.0 - clamp(dot(between, SUN), 0.0, 1.0), 5.0)) / (4.0 * max(facing, 0.09)) * 0.16, 14.0);

        // Light from inside the water, glowing where the sun shines through a crest
        float through = clamp(w.z * 0.9 + 0.28, 0.0, 1.2) * pow(clamp(dot(ray, SUN), 0.0, 1.0), 4.0) * clamp(0.35 + w.y * 1.6, 0.0, 1.0);
        vec3 light = mix(vec3(0.012, 0.075, 0.135), vec3(0.0030, 0.0060, 0.0130), night)
                   + mix(vec3(0.10, 0.30, 0.36), vec3(0.030, 0.042, 0.060), night) * through;
        light = mix(light, sky(normalize(bounce)), mirror) + mix(vec3(3.1, 2.1, 1.0), vec3(1.45, 1.20, 0.76), night) * glint;
        light = mix(sky(normalize(vec3(ray.x, 0.012, ray.z))) * 0.86, light, exp(-t / 900.0));

        light *= mix(vec3(0.60, 0.55, 0.50), vec3(0.80, 0.755, 0.74), night);
        light = light * (2.51 * light + 0.03) / (light * (2.43 * light + 0.59) + 0.14);         // film-like response
        colour = mix(colour, pow(clamp(light, 0.0, 1.0), vec3(1.0 / 2.2)), smoothstep(0.0008, 0.006, below));
    }
    fragColor = vec4(colour, 1.0) * qt_Opacity;
}
