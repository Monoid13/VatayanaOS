// Renders the picture on the taskbar: a panorama above clouds, with green peaks, planets and a stream of blue magic.
//
//   g++ -O3 -march=native -ffast-math -fopenmp tools/make-taskbar.cpp -o make-taskbar
//   ./make-taskbar 2 bright | convert ppm:- -quality 90 -sampling-factor 4:4:4 tools/taskbar-day.jpg
//   ./make-taskbar 2 night | convert ppm:- -quality 90 -sampling-factor 4:4:4 tools/taskbar-night.jpg; python3 tools/make-theme.py ...
//
// Vatayana's own apps have it behind them too, with higher peaks and more sky, on the desktop's sea. This program paints those five parts of it for
//
//   python3 tools/make-scenes.py
//
// It's calculated like a photograph: light is followed through the clouds and over the mountains. Its left and right
// ends fit together, so it can be repeated on a screen of any width. A taskbar shows the top 48 lines, a taller one more.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
using std::vector;
const int W = 2560, H = 120;
struct V { float x, y, z; };
V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
V operator*(V a, V b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
V operator*(V a, float k) { return {a.x * k, a.y * k, a.z * k}; }
float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
V unit(V a) { return a * (1 / std::sqrt(dot(a, a))); }
V mix(V a, V b, float t) { return a * (1 - t) + b * t; }
float clamp(float x) { return std::min(1.f, std::max(0.f, x)); }
float step(float a, float b, float x) { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); }

float rnd(int x, int y, int z) {
    uint32_t h = uint32_t(x) * 374761393u + uint32_t(y) * 668265263u + uint32_t(z) * 2147483647u;
    h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; h *= 2246822519u; h ^= h >> 13;
    return (h & 0xffffff) / float(0xffffff);
}
// Soft noise. `cells` is how many cells fit across the picture: whole, so that both ends meet.
float noise(float x, float y, float z, int cells) {
    float fx = std::floor(x), fy = std::floor(y), fz = std::floor(z);
    int i = int(fx) % cells, j = int(fy), k = int(fz);
    if (i < 0) i += cells;
    int i1 = (i + 1) % cells;
    x -= fx; y -= fy; z -= fz;
    float u = x * x * x * (x * (x * 6 - 15) + 10), v = y * y * y * (y * (y * 6 - 15) + 10), w = z * z * z * (z * (z * 6 - 15) + 10);
    auto l = [](float a, float b, float t) { return a + (b - a) * t; };
    return l(l(l(rnd(i, j, k), rnd(i1, j, k), u), l(rnd(i, j + 1, k), rnd(i1, j + 1, k), u), v),
             l(l(rnd(i, j, k + 1), rnd(i1, j, k + 1), u), l(rnd(i, j + 1, k + 1), rnd(i1, j + 1, k + 1), u), v), w);
}
// Several sizes of noise on top of each other; x in picture widths. `kind` 0 is plain, 1 billows like a cloud, 2 has ridges like a mountain.
float many(float x, float y, float z, int cells, int octaves, int kind) {
    float sum = 0, size = .5, all = 0, scale = 1, before = 1;
    for (int o = 0; o < octaves; o++) {
        float n = noise(x * cells, y * scale + o * 17.3f, z * scale + o * 9.1f, cells);
        if (kind == 1) n = 1 - std::fabs(2 * n - 1) * 1.15f;
        if (kind == 2) { n = 1 - std::fabs(2 * n - 1); n *= n; float now = n; n *= .35f + .65f * before; before = now; }
        sum += n * size; all += size; size *= kind == 2 ? .5f : .52f; cells *= 2; scale *= 2;
    }
    return sum / all;
}

const float SUN = .5;                                       // where the sun is, in picture widths
const V PALE{1.0, .83, .52};
bool night = false;                                         // the same place by moonlight, for dark mode
bool bright = false;                                        // a clear morning, for light mode's taskbar: pale, with strong colours in it
bool scene = false;                                         // a part of it that fills a window, instead of the whole strip
float LEFT = 0, TOP = 0, WIDE = W, HIGH = H;                // what's painted: from where in picture widths and lines, and how much of it in lines
float round_to(float x, float to) { float d = std::fabs(x - to); return std::min(d, 1 - d); }

struct Planet { float x, y, r, turn; V colour; bool ring; };
const Planet PLANETS[] = {{.112, 15, 12, .5, {.95, .58, .30}, true}, {.335, 9, 4.6, 0, {.80, .86, 1.0}, false}, {.664, 14, 17, .3, {.42, .62, 1.0}, false},
                          {.706, 7, 3.2, 0, {1.0, .8, .5}, false}, {.905, 13, 9, -.35, {.55, .74, 1.0}, true}};

V sky(float x, float y) {
    float up = clamp(1 - (scene ? y + 46 : y) / (scene ? 84 : 34)), sun = round_to(x, SUN);
    V c = mix({1.35, .74, .17}, {.95, .46, .10}, std::pow(up, .8f));
    c = mix(c, {.24, .20, .34}, step(.70, 1.2, up) * step(.10, .35, sun) * .55f);
    c = c + V{1.0, .62, .24} * (1.1f * std::exp(-sun * sun * 260) + .5f * std::exp(-sun * 9));
    if (night) c = mix(V{.075, .060, .10}, V{.018, .026, .085}, std::pow(up, .7f)) + V{.30, .36, .62} * (.55f * std::exp(-sun * sun * 420) + .16f * std::exp(-sun * 11));
    if (bright) c = mix(V{2.7, 1.95, 1.05}, V{.95, 1.55, 2.5}, std::pow(up, .75f)) + V{.9, .6, .2} * std::exp(-sun * 9);
    if (bright && scene) c = mix(mix(V{2.1, 1.12, .30}, V{1.45, .90, .58}, step(.10, .42, up)), V{.10, .40, 1.20}, step(.34, 1.02, up)) + V{1.5, .85, .25} * std::exp(-sun * sun * 700 - std::pow((y + 12) / 34, 2.f));
    float gas = night ? .42f : bright ? scene ? .34f : .12f : 1;
    // A nebula: golden and blue gas, with dark lanes
    float a = many(x + .02f * many(x, y / 60, 3, 9, 3, 0), y / 34, 1.5, 11, 6, 0), b = many(x, y / 26, 7.5, 17, 6, 0), lanes = many(x, y / 20, 4.5, 23, 6, 2);
    c = c + V{1.0, .52, .16} * (1.5f * gas * std::pow(step(.42, .80, a), 1.4f)) + V{.16, .42, 1.0} * (1.5f * (night ? gas : .30f) * std::pow(step(.46, .82, b), 1.4f));
    c = c * (1 - (bright ? .06f : .45f) * step(.25, .7, lanes) * up);
    // High, thin clouds, drawn out by the wind
    float wisps = many(x, y / 5, 2.5, 14, 6, 0);
    c = c + (night ? V{.16, .17, .26} : PALE) * (.55f * step(.50, .82, wisps) * step(2, 16, y));
    // Rays from the sun
    float angle = std::atan2((x - SUN) * W, scene ? y + 22 : 46 - y);
    float rays = std::pow(noise(angle * 9 + 40, .5, .5, 4096) * .6f + noise(angle * 23 + 40, 1.5, .5, 4096) * .4f, 2.f);
    c = c + (night ? V{.12, .16, .30} : V{1.0, .72, .36}) * (rays * (scene ? .5f : 1.1f) * std::exp(-sun * (scene ? 12 : 7)));
    const Planet moon{SUN, 13, 9, .2, {1.0, .93, .78}, false};
    if (bright && scene) c = c + V{9, 6.5, 3} * (1 - step(7.5, 8.6, std::sqrt((x - SUN) * (x - SUN) * W * W + (y + 22) * (y + 22))));     // the sun itself
    for (int who = 0; who < 5 + night; who++) {
        Planet p = who < 5 ? PLANETS[who] : moon;
        if (scene) { p.y = p.y * .9f - 38; p.r *= 1.55f; }
        float dx = x - p.x; dx -= std::round(dx);
        dx *= W; float dy = y - p.y, r2 = (dx * dx + dy * dy) / (p.r * p.r);
        V light = who < 5 ? unit({(SUN - p.x) > 0 ? .8f : -.8f, .25f, .38f}) : unit({-.25, .2, 1});
        float cs = std::cos(p.turn), sn = std::sin(p.turn), rx = dx * cs + dy * sn, ry = -dx * sn + dy * cs;
        auto disc = [&](bool front) {
            if (!p.ring || (ry > 0) != front) return;
            float d = std::sqrt(rx * rx + ry * ry * 14) / p.r;
            float a = step(1.32, 1.38, d) * (1 - step(2.1, 2.2, d)) * (.45f + .55f * noise(d * 26, .5, .5, 4096)) * (1 - .8f * (step(1.70, 1.72, d) - step(1.76, 1.78, d)));
            c = mix(c, bright ? V{.60, .27, .05} : PALE * 1.25f, a * .85f);
        };
        disc(false);
        float edge = std::sqrt(r2);
        c = c + p.colour * ((night ? .20f : .35f) * std::exp(-std::max(0.f, edge - 1) * 5) * (edge > 1));
        if (r2 < 1.1f) {
            V n{dx / p.r, -dy / p.r, std::sqrt(std::max(0.f, 1 - r2))};
            float bands = many(.3f + n.x * .012f + p.x, (n.y * cs + n.x * sn) * 4.5f + many(.5f + n.x * .02f, n.y * 2, p.x * 50, 16, 4, 0) * 1.6f, p.x * 90, 24, 6, 0);
            float craters = many(.4f + n.x * .02f, n.y * 3, n.z * 3 + p.x * 40, 60, 5, 2);
            float lit = clamp(dot(n, light) * 1.15f + .04f);
            V ground = p.colour * (.35f + 1.1f * bands) * (.8f + .4f * craters);
            V ball = ground * (lit * (who < 5 ? night ? 1.1f : bright ? 2.4f : 1.9f : 3.4f)) + p.colour * (std::pow(1 - n.z, 3.f) * (.25f + lit) * 1.1f) + V{.03, .03, .06};
            c = mix(c, ball, 1 - step(1 - 1.2f / p.r, 1 + .4f / p.r, edge));
        }
        disc(true);
    }
    return c;
}

float land(float x, float z) {                             // how high the ground is, about 0 to 1
    float far = z * .6f, chain = many(x, far * .7f, 11.5, 13, 3, 0);
    float rise = step(.02, .40, z) * (1 - step(.70, 1, z));     // hills in front and behind, never a wall
    return many(x + .003f * noise(x * 60, z * 5, .5, 60), far * 3.2f, 21.5, 34, 8, 2) * (.30f + 1.75f * step(.36, .66, chain)) * rise;
}

const V LIGHT = unit({-.55, .62, -.30});                    // from behind, above and the left
struct Clouds { float base, high; int cells; float z; V tint; float haze; };

float cloud(const Clouds &c, float x, float y, float z, int octaves) {
    float px = float(W) / c.cells;                          // one cell of noise, in lines of the picture
    float up = (c.base - y) / c.high;
    if (up > 1.15f) return 0;
    float big = noise(x * c.cells / 4, .5, c.z, c.cells / 4) * .55f + noise(x * c.cells / 2, 2.5, c.z + z / px * .5f, c.cells / 2) * .45f;
    float n = many(x, y / px + c.z, z / px + c.z * 3, c.cells, octaves, 1);
    return clamp((big * 1.15f + n * 1.35f - .98f - std::max(up, -.5f) * 1.05f) * 4.5f);
}

int main(int argc, char **argv) {
    const int S = argc > 1 ? std::atoi(argv[1]) : 1;
    if (argc > 3) { scene = true; WIDE = 320; HIGH = 126; LEFT = std::atof(argv[3]) - WIDE / W / 2; TOP = -72; }
    const int w = int(WIDE * S), h = int(HIGH * S), more = scene ? 2 : 0;       // finer noise for a closer look
    night = argc > 2 && argv[2][0] == 'n'; bright = argc > 2 && argv[2][0] == 'b';
    vector<V> out(w * h);
    vector<float> open(w * h);
    const Clouds LAYERS[] = {{40, 15, 144, 3.5, {1.0, .68, .36}, .34}, {47, 19, 104, 14.5, {1.0, .70, .37}, .16}, {60, 26, 72, 27.5, {1.0, .72, .39}, .05}, {86, 34, 48, 41.5, {1.0, .74, .41}, 0}};
#pragma omp parallel for schedule(dynamic, 8)
    for (int i = 0; i < w; i++) {
        float x = LEFT + (i + .5f) / S / W;
        for (int j = 0; j < h; j++) {
            float y = TOP + (j + .5f) / S, sun = round_to(x, SUN);
            V c = sky(x, y);
            V haze = mix({.95, .58, .28}, {1.25, .85, .45}, std::exp(-sun * 8));
            if (night) haze = mix({.055, .065, .13}, {.20, .22, .34}, std::exp(-sun * 9));
            if (bright) haze = {2.2, 1.95, 1.5};
            // The mountains: the first ground that this line of sight meets, from near to far
            float seen = 1;
            for (int n = 0; n < 150; n++) {
                float z = n / 150.f, t = land(x, z), top = 45 - 12 * z - (scene ? 74 : 41) * (1 - std::exp(-1.35f * t));
                if (y < top) continue;
                const float e = .0016f, k = .35f / W;
                V nrm = unit({-(land(x + k * 3, z) - land(x - k * 3, z)) * 17, 1, -(land(x, z + e * 3) - land(x, z - e * 3)) * 17});
                V sunny = unit({scene ? .72f * (1 - 2 * step(-.035f, .035f, x - SUN)) : x < SUN ? .72f : -.72f, .42f, .30f});
                float lit = clamp(dot(nrm, sunny)), rough = many(x, z * 60, 5.5, 700, 3 + more, 0);
                // Forest below, meadows where it's flatter, rock where it's steep, a little snow on the very highest tips
                float meadow = step(.42, .68, nrm.y + .35f * (rough - .5f)), rock = 1 - step(.22, .40, nrm.y + .25f * (rough - .5f)), snow = step(.95, 1.06, t + .10f * (rough - .5f));
                V ground = mix(V{.035, .13, .045} * (.40f + 1.2f * rough), V{.20, .33, .085} * (.7f + .6f * rough), meadow);
                ground = mix(mix(ground, V{.26, .20, .15} * (.6f + .8f * rough), rock * .75f), {.95, .93, .95}, snow);
                V m = ground * ((night ? V{1.25, 1.75, 2.1} : V{3.4, 2.5, 1.25}) * std::pow(lit, 1.1f) + (night ? V{.12, .22, .42} : V{.26, .38, .52}) * (.45f + .55f * nrm.y));
                c = mix(m * (bright ? 1.2f : 1), haze * .8f, (.02f + .42f * z * z + .16f * step(24, 46, y)) * (bright ? .7f : 1));
                seen = 0;
                break;
            }
            // The clouds, from far to near
            for (Clouds l : LAYERS) {
                if (scene) {
                    if (l.cells < 100) break;               // no wall of cloud: the desktop's sea comes there
                    l.base += 11;
                }
                float through = 1, px = float(W) / l.cells, deep = px * 1.6f;
                V glow{0, 0, 0};
                const int STEPS = 56;
                if (y < l.base - l.high * 1.15f) continue;
                for (int n = 0; n < STEPS && through > .02f; n++) {
                    float z = deep * (n + rnd(i, j, n) * .8f) / STEPS, d = cloud(l, x, y, z, 6 + more);
                    if (d < .01f) continue;
                    float shade = 0, reach = px * .07f;
                    for (int q = 1; q <= 5; q++) {          // how much cloud lies between here and the sun
                        float far = reach * q * q * .45f;
                        shade += cloud(l, x + (x < SUN ? 1 : -1) * .6f * far / W, y - LIGHT.y * far * 1.1f, z + LIGHT.z * far, q < 3 ? 5 : 3) * reach * (q * .9f);
                    }
                    float absorb = 1 - std::exp(-d * deep / STEPS * .85f);
                    float direct = std::exp(-shade * .55f) * .92f + std::exp(-shade * .10f) * .13f, powder = 1 - .55f * std::exp(-d * 5);
                    float up = clamp((l.base - y) / l.high);
                    V lightc = V{2.15, 1.42, .74} * (direct * powder * (1 + .8f * std::exp(-sun * 10))) + mix(V{.30, .13, .05}, V{.26, .22, .30}, up) * .62f;
                    if (night) lightc = V{.98, .66, .34} * (direct * powder * (1 + 1.2f * std::exp(-sun * 10))) + V{.055, .050, .10};
                    if (bright) lightc = V{3.1, 2.75, 2.2} * (direct * powder) + mix(V{1.25, .74, .34}, V{1.15, 1.05, 1.05}, up);
                    if (scene) lightc = lightc + (night ? V{.10, .20, .52} : V{.95, .80, .62}) * step(-.9f, .3f, .4f - up);    // light from the water below
                    glow = glow + (bright ? V{1, .90, .76} : scene ? V{.66, .74, 1.0} : l.tint) * lightc * (absorb * through);
                    through *= 1 - absorb;
                }
                c = c * through + mix(glow, haze * (1 - through), l.haze);
                seen *= through;
            }
            out[j * w + i] = c;
            open[j * w + i] = seen;
        }
    }
    // The stream of magic: fine threads of blue light that wind through the clouds, with stardust around them
    vector<V> shine(w * h, V{0, 0, 0});
    auto path = [](float x, int k) {
        float t = 2 * float(M_PI) * x;
        return 25 + 9 * std::sin(t * 5 + k * 1.9f) + 5 * std::sin(t * 11 + k * 2.7f + 1) + 2.5f * std::sin(t * 23 + k * 4.1f);
    };
#pragma omp parallel for schedule(dynamic, 8)
    for (int i = 0; i < w; i++) {
        float x = LEFT + (i + .5f) / S / W;
        for (int k = 0; k < 3; k++) {
            float here = step(.42, .80, noise(x * 13, k + .5f, 60.5, 13));
            for (int f = 0; f < 11; f++) {
                float drift = (many(x, f * 1.7f, k + 70.5f, 40, 3, 0) - .5f) * 24, y0 = path(x, k) + drift * (.45f + .55f * noise(x * 9, k + 3.5f, .5, 9));
                float bright = here * (.25f + .9f * noise(x * 70, f + .5f, k + 9.5f, 70)), thin = .26f + .40f * rnd(f, k, 5);
                float slope = 1;
                for (int j = 0; j < h && j < (62 - TOP) * S; j++) {
                    float d = (TOP + (j + .5f) / S - y0) / slope;
                    shine[j * w + i] = shine[j * w + i] + V{.05, .36, 1.7} * (bright * (.62f * std::exp(-d * d / (thin * thin)) + .05f * std::exp(-std::fabs(d) / 3.2f)));
                }
            }
        }
    }
    auto spark = [&](float px, float py, float r, V colour, float power, bool cross) {
        px -= LEFT * W; py -= TOP;
        if (scene && (px < -20 || px > WIDE + 20)) return;
        int reach = int(r * (cross ? 9 : 4) * S) + 1;
        for (int j = std::max(0, int(py * S) - reach); j < std::min(h, int(py * S) + reach); j++)
            for (int i = int(px * S) - reach; i < int(px * S) + reach; i++) {
                float dx = (i + .5f) / S - px, dy = (j + .5f) / S - py, d2 = (dx * dx + dy * dy) / (r * r);
                float a = std::exp(-d2 * 2.2f) + .10f * std::exp(-std::sqrt(d2) * 1.3f);
                if (cross) a += .55f * std::exp(-std::fabs(dx) / (r * 2.1f)) * std::exp(-dy * dy / (r * r * .05f)) + .55f * std::exp(-std::fabs(dy) / (r * 2.1f)) * std::exp(-dx * dx / (r * r * .05f));
                if (scene && (i < 0 || i >= w)) continue;
                V &to = shine[j * w + ((i % w) + w) % w];
                to = to + colour * (a * power);
            }
    };
    for (int n = 0; n < 5200; n++) {                        // stardust
        float x = rnd(n, 1, 80), g = rnd(n, 2, 80) + rnd(n, 3, 80) + rnd(n, 4, 80) - 1.5f, here = step(.25, .6, noise(x * 13, n % 3 + .5f, 60.5, 13));
        if (rnd(n, 5, 80) > .2f + .8f * here) continue;
        float size = rnd(n, 6, 80);
        spark(x * W, path(x, n % 3) + g * 15, .28f + .45f * size * size * size, rnd(n, 7, 80) < .55f ? V{.25, .62, 1.7} : V{1.7, 1.05, .35}, .5f + 1.4f * rnd(n, 8, 80), false);
    }
    for (int n = 0; n < 900; n++) {                         // stars, only where the sky is open
        float x = rnd(n, 1, 81), y = 30 * std::pow(rnd(n, 2, 81), 1.4f);
        if (scene) { x = LEFT + x * WIDE / W; y = TOP + 100 * rnd(n, 2, 81); if (bright && n % 5) continue; }
        if (open[std::min(h - 1, int((y - TOP) * S)) * w + int((x - LEFT) * W * S) % w] > .8f) spark(x * W, y, .30f + .25f * rnd(n, 3, 81), {1, .95, .85}, .35f + .9f * rnd(n, 4, 81), false);
    }
    for (int n = 0; n < 34; n++) {                          // a few that sparkle
        float x = (n + rnd(n, 1, 82)) / 34;
        spark(x * W, path(x, n % 3) + 10 * (rnd(n, 2, 82) - .5f), .8f + .7f * rnd(n, 3, 82), n % 2 ? V{.6, .85, 1.5} : V{1.5, 1.1, .55}, 1.3f, true);
    }
    // A golden edge of light along the top, then a camera's way of handling brightness
    std::printf("P6\n%d %d\n255\n", w, h);
    for (int j = 0; j < h; j++)
        for (int i = 0; i < w; i++) {
            float x = LEFT + (i + .5f) / S / W, y = scene ? 99 : (j + .5f) / S, run = .55f + .75f * many(x, .5, 90.5, 16, 4, 0);
            V c = out[j * w + i] + shine[j * w + i] * (night ? 1.05f : .95f) + V{1.7, 1.05, .42} * (run * (1.1f * std::exp(-y * y * 1.1f) + .16f * std::exp(-y / 2.4f)));
            if (bright) {                               // on a pale sky, light has to colour what's behind it: it can't add much
                V s = shine[j * w + i]; float most = std::max(s.x, std::max(s.y, s.z));
                c = out[j * w + i]; c = {c.x * std::exp(-1.5f * (most - s.x)), c.y * std::exp(-1.1f * (most - s.y)), c.z * std::exp(-1.5f * (most - s.z))};
                c = c + s * (scene ? .55f : .25f) + V{3, 3, 3} * std::exp(-y * y * 1.1f);
            }
            c = c * (night ? .62f : .46f); c = c * (1 - .10f * step(30, 48, scene ? 0 : y));
            auto film = [](float v) { v = (v * (2.51f * v + .03f)) / (v * (2.43f * v + .59f) + .14f); return std::pow(clamp(v), 1 / 2.2f); };
            V f{film(c.x), film(c.y), film(c.z)}; float grey = f.x * .3f + f.y * .59f + f.z * .11f;
            f = mix({grey, grey, grey}, f, 1.22f);                  // film colours fade in bright places: bring them back
            for (float v : {clamp(f.x), clamp(f.y), clamp(f.z)}) std::putchar(int(v * 255 + rnd(i, j, 99)));
        }
}
