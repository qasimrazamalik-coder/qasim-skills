# Shadertoy → Flutter uniform mapping

Use this as your lookup table when converting. Most Shadertoy shaders only touch a handful of these.

## Always-mapped

| Shadertoy | Flutter | Notes |
|-----------|---------|-------|
| `iResolution` (`vec3`) | `uSize` (`vec2`) | Shadertoy's `iResolution.xy` is the viewport size in pixels; `.z` is pixel aspect, always 1.0 in practice. Flutter's `uSize` holds the same logical size. Rewrite `iResolution.xy` → `uSize`, `iResolution.z` → `1.0`. |
| `iTime` (`float`) | `uTime` (`float`) | Direct swap. Seconds since shader start. The Flutter user sets this from Dart each frame. |
| `fragCoord` (param of `mainImage`) | local `vec2 fragCoord = FlutterFragCoord().xy;` | First line of `main()`. |

## Usually hardcoded (don't expose as uniforms by default)

| Shadertoy | Suggested replacement | When to expose as a uniform |
|-----------|----------------------|------------------------------|
| `iMouse.xy` | `vec2(0.0)` (as if unclicked) — or `uSize * 0.5` if the shader uses it as a view center | Only if the shader is clearly an interactive demo where the Flutter user will want pointer control. Then add `uniform float uMouseX;` and `uniform float uMouseY;` between `uTime` and any sampler, and reconstruct `iMouse.xy = vec2(uMouseX, uMouseY) * uSize`. |
| `iMouse.zw` | `vec2(0.0)` | Rarely used; represents click position. Usually safe to drop. |
| `iTimeDelta` | `0.016` (60 fps) or drop usage | If the shader does per-frame integration or temporal filtering, expose as `uTimeDelta`. |
| `iFrameRate` | `60.0` or drop | Almost never needed. |
| `iFrame` (`int`) | `int(uTime * 60.0)` | If the shader uses `iFrame` for deterministic hashing, this substitution works well. If it uses `iFrame == 0` for init, that's a multi-pass pattern and won't port. |
| `iDate` (`vec4` y/m/d/sec) | `vec4(2024.0, 1.0, 1.0, uTime)` | Almost always just used decoratively; pick any sensible constant. |
| `iSampleRate` | `44100.0` | Only appears in audio-reactive shaders, which can't be ported anyway. |
| `iChannelTime[N]` (`float[4]`) | `uTime` | Usually just another name for `iTime`. |
| `iChannelResolution[N]` (`vec3[4]`) | `vec3(256.0, 256.0, 1.0)` or whatever dimension the replacement procedural/texture has | Shader-specific. If the shader divides `fragCoord` by `iChannelResolution[0].xy` to normalize, just substitute the texture size it's assuming (often 256 or 1024). |

## Channel samplers (the most shader-specific decision)

Shadertoy lets users bind any of four channels (`iChannel0..3`) to essentially anything the platform supports: built-in noise textures, arbitrary images, cubemaps, previous buffers, the webcam, audio, keyboard state, video, or a pattern pack. Your job is to **diagnose what the channel likely is from how it's sampled**, then substitute accordingly — or acknowledge that you can't.

### Patterns that signal a confident classification

| Pattern in the shader | Likely meaning | Flutter replacement |
|-----------------------|----------------|---------------------|
| `texture(iChannelN, uv).x * 2.0 - 1.0` with a 256-aligned tile | RGBA/greyscale noise texture | Procedural hash — see `noise_library.md`. |
| `texture(iChannelN, uv)` with lookups like `uv/256.0` or `(uv+0.5)/256.0` | Noise lookup table | Procedural hash. |
| `texelFetch(iChannelN, ivec2(...) & 255, 0)` | Noise tile indexing | Procedural hash. |
| `.xy`/`.yx` swizzle on result, often mixing two channels | 2-channel noise (classic iq pattern) | Procedural 2D hash returning `vec2`. |
| Single lookup per pixel used for jitter, ray-start offset, or dither threshold | Blue-noise / dither tile | `hash11(fragCoord)` or `hash11(vec2(ivec_coord))`. |
| Straight `texture(iChannelN, uv)` at the fragment UV, composited with other colors | Scene / framebuffer (wrap case) | `texture(uTexture, uv)` — wrap shader. |

### Patterns that don't resolve cleanly

When the sampling pattern doesn't match anything above — custom UV math, multiple unrelated lookups, coordinate transforms that suggest an image asset — don't force a procedural substitution. The most common realistic answer is that the channel held an image the user will want to supply themselves. Produce a wrap shader, route the sampler to `uTexture`, and tell the user in the summary that they need to load the image and pass it via `FragmentShader.setImageSampler(0, image)`.

If there are multiple image-like channels, only one can map to `uTexture`. For the others, substitute a visually neutral placeholder (`vec4(0.5)`, `vec4(0.0, 0.0, 0.0, 1.0)`) with a clear TODO comment at the call site. Surface this in the summary.

### Patterns that can't port

| Pattern / channel type | Note |
|------------------------|------|
| `iChannelN` is "Buffer A" / "Buffer B" | Multi-pass feedback. Not portable in a single `.frag`. Substitute a placeholder and explain. |
| `textureCube(iChannelN, ...)` | Cubemap. Not portable. Suggest approximating with a gradient or procedural skybox in the summary. |
| Audio-reactive (`iChannelN` is audio/FFT) | Not portable via Flutter's shader runtime directly. Substitute `0.0` at sampling sites. |
| Microphone / webcam / keyboard state | Not portable. |

**Heuristic principle**: a wrong confident substitution is worse than an honest placeholder with a TODO. If you can't classify a channel, say so and produce the most neutral port you can manage — don't fabricate.

## Order matters in the output

When declaring uniforms in the Flutter `.frag`, stick to this exact order:

1. `uniform vec2 uSize;`
2. `uniform float uTime;`
3. Any additional non-sampler uniforms you added (vec2, vec3, vec4, float, int, mat2/3/4) — declaration order here is free, but it determines the offset each value gets when the user wires it up from Dart, so keep it stable and logical.
4. `uniform sampler2D uTexture;` — **only** for wrap shaders, **always** last.

Don't interleave samplers with other uniforms — Flutter assumes samplers are grouped at the end.

### Pairing with the Dart side

Flutter binds uniforms by **index, not name**. In a material_palette setup, the `UniformLayout([...])` list in `shader_definitions.dart` has to match the `.frag`'s uniform order exactly — same count, same types, same sequence. A mismatch doesn't crash; it just slides every subsequent uniform's float offset by the wrong amount, and the shader renders with garbage values.

Two specific gotchas when generating Dart-side entries alongside a shader:

- `UniformField.color` is a `vec3`. `UniformField.colorRgba` is a `vec4`. Don't cross the streams — a Dart `UniformField.colorRgba` paired with a GLSL `uniform vec3` misaligns every uniform after it.
- Samplers are auto-bound at index 0 of the sampler list, separate from the float-uniform buffer. You don't enumerate `uTexture` in `UniformLayout`; it's wired up via `FragmentShader.setImageSampler(0, image)` from Dart.
