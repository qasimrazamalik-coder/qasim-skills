# Procedural noise replacements — use ONLY when replacing an `iChannel*` noise texture

**Do not include these functions in the output file speculatively.** They exist for one specific case: the original Shadertoy source sampled an `iChannel*` slot whose content was a precomputed noise/dither/random texture, and the shader can't ship that texture in Flutter. If the original shader has its own procedural noise (`sin(x) * sin(y)`, a hand-rolled `hash(vec2)`, a Worley implementation, whatever) — leave it alone. If the original doesn't sample any channels — leave it alone.

Only when you've diagnosed an `iChannel*` lookup as "this is a baked noise texture we can't ship" do you reach for the functions below.

## Which replacement to use

Look at how the Shadertoy `noise` function is used:

- **Returns a single float in roughly [−1, 1], used for clouds/terrain/displacement** → use `noise3D` below.
- **Returns a single float in [0, 1], used for stippling/grain/dither** → use `hash11` or the `random(vec2)` pattern.
- **Returns a 2-vector (two-channel noise sampled with `.yx`)** → use `hash22`.
- **Used inside fbm** → the underlying single-sample call just needs swapping; the fbm scaffolding stays identical.

## Hash functions (no period; great for dither, stars, grain)

```glsl
// Single float in [0, 1] from a 2D position.
float hash11(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

// Two floats in [-1, 1] from a 2D position.
vec2 hash22(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.xx + p3.yz) * p3.zy) * 2.0 - 1.0;
}

// Single float in [0, 1] from a 3D position.
float hash13(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}
```

## 2D value noise (drop-in for 2D `texture(iChannel0, uv).x` noise lookups)

```glsl
float noise2D(vec2 x) {
    vec2 p = floor(x);
    vec2 f = fract(x);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash11(p);
    float b = hash11(p + vec2(1.0, 0.0));
    float c = hash11(p + vec2(0.0, 1.0));
    float d = hash11(p + vec2(1.0, 1.0));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y) * 2.0 - 1.0;
}
```

## 3D value noise (drop-in for 3D cloud/terrain noise where `noise(vec3)` is expected)

This replaces Inigo Quilez's classic 2D-texture-lookup trick (`texture(iChannel0, (uv + 0.5) / 256.0).yx`) that synthesizes 3D value noise from a 2D channel.

```glsl
float noise3D(vec3 x) {
    vec3 p = floor(x);
    vec3 f = fract(x);
    f = f * f * (3.0 - 2.0 * f);

    float n = p.x + p.y * 57.0 + 113.0 * p.z;
    float a = hash11(vec2(n,         0.0));
    float b = hash11(vec2(n + 1.0,   0.0));
    float c = hash11(vec2(n + 57.0,  0.0));
    float d = hash11(vec2(n + 58.0,  0.0));
    float e = hash11(vec2(n + 113.0, 0.0));
    float f1 = hash11(vec2(n + 114.0, 0.0));
    float g = hash11(vec2(n + 170.0, 0.0));
    float h = hash11(vec2(n + 171.0, 0.0));

    return mix(
        mix(mix(a, b, f.x), mix(c, d, f.x), f.y),
        mix(mix(e, f1, f.x), mix(g, h, f.x), f.y),
        f.z
    ) * 2.0 - 1.0;
}
```

## Perlin noise (when value noise feels too blocky)

```glsl
float perlin2D(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    float a = dot(hash22(i),                f);
    float b = dot(hash22(i + vec2(1.0, 0.0)), f - vec2(1.0, 0.0));
    float c = dot(hash22(i + vec2(0.0, 1.0)), f - vec2(0.0, 1.0));
    float d = dot(hash22(i + vec2(1.0, 1.0)), f - vec2(1.0, 1.0));
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y) * 0.5 + 0.5;
}
```

## fbm scaffolding (keep the original, just swap the noise call)

When a Shadertoy shader uses `f = 0.5*noise(q); q*=2.02; f += 0.25*noise(q); ...`, leave that scaffolding intact — just make sure the `noise(q)` it calls is now one of the procedural functions above. The outer structure of the shader stays the same.

## When the shader uses `texelFetch` for 2-channel lookups

Pattern like:
```glsl
vec2 rg = mix(mix(texelFetch(iChannel0, (uv          ) & 255, 0),
                  texelFetch(iChannel0, (uv+ivec2(1,0)) & 255, 0), f.x),
              mix(texelFetch(iChannel0, (uv+ivec2(0,1)) & 255, 0),
                  texelFetch(iChannel0, (uv+ivec2(1,1)) & 255, 0), f.x), f.y).yx;
```

This is hand-rolled 2D bilinear filtering of a 2-channel noise tile. Replace the entire construction with a pair of `hash22` lookups and a manual bilerp — or just collapse the whole thing to `noise3D` if the outer context is 3D noise. Don't try to preserve the `texelFetch` structure.

## Notes on visual fidelity

Procedural replacements will look slightly different from the baked textures Shadertoy uses. If the user cares about exact visual parity, the alternative is to pre-render a noise texture as a PNG, ship it as a Flutter asset, load it into a `dart:ui` Image, and pass it via `FragmentShader.setImageSampler(0, noiseImage)` — but that forces a wrap-shader structure and uses up the texture slot. For nearly all cases the procedural approach is the right trade.
