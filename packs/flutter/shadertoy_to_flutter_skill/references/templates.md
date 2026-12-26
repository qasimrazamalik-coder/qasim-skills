# Templates and worked examples

## Minimal fill shader skeleton

```glsl
#include <flutter/runtime_effect.glsl>
precision highp float;

uniform vec2 uSize;
uniform float uTime;
// any additional uniforms go here, sparingly

out vec4 fragColor;

// helper functions (only add noise/hashes if the original sampled iChannel*)

void main() {
    vec2 fragCoord = FlutterFragCoord().xy;
    vec2 uv = fragCoord / uSize;

    // shader body — write to fragColor
    fragColor = vec4(uv, 0.5 + 0.5 * sin(uTime), 1.0);
}
```

## Minimal wrap shader skeleton

```glsl
#include <flutter/runtime_effect.glsl>
precision highp float;

uniform vec2 uSize;
uniform float uTime;
// any additional uniforms go here, sparingly
uniform sampler2D uTexture;  // MUST be the last uniform

out vec4 fragColor;

// helper functions

void main() {
    vec2 fragCoord = FlutterFragCoord().xy;
    vec2 uv = fragCoord / uSize;

    vec4 child = texture(uTexture, uv);
    // modify child.rgba based on uv, uTime, etc.
    fragColor = child;
}
```

---

## Worked example 1: a shader with its own procedural noise (no iChannel)

A lot of Shadertoy shaders don't sample any channel textures — they compute everything from math. These are the easiest to port: swap a couple of uniforms, rewrite the entry point, and you're done. **Do not add any noise/hash helpers**; the shader already has what it needs.

### Before

```glsl
const mat2 m = mat2(0.80, 0.60, -0.60, 0.80);

float noise(in vec2 p) { return sin(p.x) * sin(p.y); }

float fbm4(vec2 p) {
    float f = 0.0;
    f += 0.5000 * noise(p); p = m * p * 2.02;
    f += 0.2500 * noise(p); p = m * p * 2.03;
    f += 0.1250 * noise(p); p = m * p * 2.01;
    f += 0.0625 * noise(p);
    return f / 0.9375;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 p = (2.0 * fragCoord - iResolution.xy) / iResolution.y;
    float t = 0.5 + 0.5 * sin(iTime);
    vec3 col = vec3(fbm4(p * 3.0)) * t;
    fragColor = vec4(col, 1.0);
}
```

### After

```glsl
#include <flutter/runtime_effect.glsl>
precision highp float;

uniform vec2 uSize;
uniform float uTime;

out vec4 fragColor;

const mat2 m = mat2(0.80, 0.60, -0.60, 0.80);

float noise(in vec2 p) { return sin(p.x) * sin(p.y); }

float fbm4(vec2 p) {
    float f = 0.0;
    f += 0.5000 * noise(p); p = m * p * 2.02;
    f += 0.2500 * noise(p); p = m * p * 2.03;
    f += 0.1250 * noise(p); p = m * p * 2.01;
    f += 0.0625 * noise(p);
    return f / 0.9375;
}

void main() {
    vec2 fragCoord = FlutterFragCoord().xy;
    vec2 p = (2.0 * fragCoord - uSize) / uSize.y;
    float t = 0.5 + 0.5 * sin(uTime);
    vec3 col = vec3(fbm4(p * 3.0)) * t;
    fragColor = vec4(col, 1.0);
}
```

Four swaps in the body (`iResolution.xy` → `uSize`, `iResolution.y` → `uSize.y`, `iTime` → `uTime`, entry point), zero changes to the helper functions. That's the whole port.

---

## Worked example 2: a shader with `iChannel0` noise (fill with procedural substitution)

Here the source samples the built-in RGBA noise texture. The channel is clearly a noise tile (divided by 256, `.yx` swizzle, mapped to `[-1, 1]`), so it's a fill shader with a procedural substitution.

### Before

```glsl
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    float n = texture(iChannel0, uv + iTime * 0.1).x * 2.0 - 1.0;
    vec3 col = vec3(0.5 + 0.5 * n);
    fragColor = vec4(col, 1.0);
}
```

### After

```glsl
#include <flutter/runtime_effect.glsl>
precision highp float;

uniform vec2 uSize;
uniform float uTime;

out vec4 fragColor;

// Replaces the iChannel0 noise texture with a procedural hash.
float hash11(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

void main() {
    vec2 fragCoord = FlutterFragCoord().xy;
    vec2 uv = fragCoord / uSize;
    float n = hash11(uv + uTime * 0.1) * 2.0 - 1.0;
    vec3 col = vec3(0.5 + 0.5 * n);
    fragColor = vec4(col, 1.0);
}
```

`hash11` was added because the original needed noise from a channel. In example 1, nothing was added, because the original didn't.

---

## Worked example 3: compact shader with non-standard parameter names

The iq tiny raymarcher uses `c` and `p` as the `mainImage` parameter names. The body is dense and you don't want to rename variables throughout — just rebind at the top of `main()` and assign to `fragColor` at the end.

### Before

```glsl
#define f (length(cos(o) + .05*cos(9.*o.y*o.x) - .1*cos(9.*(.3*o.x-o.y+o.z))) - 1.)
void mainImage(out vec4 c, in vec2 p) {
    vec3 d = .5 - vec3(p, 1) / iResolution.x, o = d;
    for (p.y = 2e2, o.z = iTime; p.y-- > 0.; o += f * d);
    o -= d;    p.x = f;
    o += d - .6; p.y = f;
    c = (p.yxxx + p.yyxx) * exp(.2 * (iTime - o.z));
}
```

### After

```glsl
#include <flutter/runtime_effect.glsl>
precision highp float;

uniform vec2 uSize;
uniform float uTime;

out vec4 fragColor;

#define f (length(cos(o) + .05*cos(9.*o.y*o.x) - .1*cos(9.*(.3*o.x-o.y+o.z))) - 1.)

void main() {
    vec2 p = FlutterFragCoord().xy;
    vec4 c;

    vec3 d = .5 - vec3(p, 1) / uSize.x, o = d;
    for (p.y = 2e2, o.z = uTime; p.y-- > 0.; o += f * d);
    o -= d;    p.x = f;
    o += d - .6; p.y = f;
    c = (p.yxxx + p.yyxx) * exp(.2 * (uTime - o.z));

    fragColor = c;
}
```

The body is byte-for-byte identical to the original except for `iResolution.x` → `uSize.x` and `iTime` → `uTime`. The `#define f` macro is preserved — it captures `o` from the enclosing scope exactly as before. Variable names `c` and `p` stay because the body uses them; `c` is rebound to `fragColor` at the end, and `p` is rebound to `FlutterFragCoord().xy` at the top.

---

## Worked example 4: wrap shader — post-processing effect on iChannel0

When the source samples `iChannel0` as the scene (not as a noise tile), route through `uTexture` and produce a wrap shader. This example is a simple pulsing chromatic aberration centered on the mouse — both `iChannel0` and `iMouse` need handling.

### Before

```glsl
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    vec2 center = iMouse.xy / iResolution.xy;
    if (iMouse.z < 0.5) center = vec2(0.5);
    vec2 dir = uv - center;
    float aberration = 0.02 * (1.0 + 0.5 * sin(iTime));
    vec4 col;
    col.r = texture(iChannel0, uv - dir * aberration).r;
    col.g = texture(iChannel0, uv).g;
    col.b = texture(iChannel0, uv + dir * aberration).b;
    col.a = 1.0;
    fragColor = col;
}
```

### After

```glsl
#include <flutter/runtime_effect.glsl>
precision highp float;

uniform vec2 uSize;
uniform float uTime;
uniform sampler2D uTexture;  // was iChannel0 (scene)

out vec4 fragColor;

void main() {
    vec2 fragCoord = FlutterFragCoord().xy;
    vec2 uv = fragCoord / uSize;

    // iMouse hardcoded to "unclicked" — the original fell back to vec2(0.5)
    // when the mouse wasn't clicked, so we use that directly.
    vec2 center = vec2(0.5);

    vec2 dir = uv - center;
    float aberration = 0.02 * (1.0 + 0.5 * sin(uTime));
    vec4 col;
    col.r = texture(uTexture, uv - dir * aberration).r;
    col.g = texture(uTexture, uv).g;
    col.b = texture(uTexture, uv + dir * aberration).b;
    col.a = 1.0;
    fragColor = col;
}
```

Notes on what changed:
- `iChannel0` → `uTexture`, declared as the last uniform.
- The `iMouse.z < 0.5` branch (which gated between "mouse-clicked" and "fallback" modes) was resolved to just the fallback, because `iMouse` hardcodes to `vec4(0.0)` and the fallback is what the user sees by default. If you wanted to expose mouse interactivity, you'd add `uMouseX`/`uMouseY` uniforms and set `center = vec2(uMouseX, uMouseY);`.
- `iResolution.xy` → `uSize`, `iTime` → `uTime`.
- No Y-flip comment — this shader is radially symmetric around center, so top/bottom-left origins produce identical output.
