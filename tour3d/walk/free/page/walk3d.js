/*
 * Free walk: the visitor walks through one set (an apartment or the rooftop) in the browser. No library.
 *
 *   const walk = new Walk3D(stage, { base: 'media/type-a/', common: 'media/common/' });
 *   await walk.load(share => bar.style.width = share * 100 + '%');
 *   walk.start();
 *
 * The light of every room is worked out beforehand (bake.py) and lies in one picture, so the browser only has to
 * multiply: own colour x stored light, then the reflections on floors, wood, metal and mirrors on top.
 * Places are metres: x to the right of the plan, y up the page, z up. Directions are compass degrees: 0 up the page, 90 right.
 */
(function () {
  'use strict';
  const FT = 0.3048, EYE = 1.6, BODY = 0.2, RAD = Math.PI / 180;
  const PATTERNS = ['noise', 'wood', 'plank', 'tile', 'joint', 'brick', 'granite', 'vein'];
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const near = (h, ref) => h + 360 * Math.round((ref - h) / 360);

  // ---------------------------------------------------------------- shaders
  const HEAD = `#version 300 es
  precision highp float; precision highp int; precision highp sampler2D; precision highp sampler2DArray; precision highp sampler3D;`;

  const COLOUR = `
  uniform sampler3D uLook; uniform vec3 uStops; uniform float uRaw;
  // light -> screen colour, as the camera of the film does it; uRaw = 1 writes plain light for a reflection picture
  vec4 screen(vec3 c, vec2 at) {
    if (uRaw > 0.5) return vec4(sqrt(clamp(c / 6.25, 0.0, 1.0)), 1.0);
    vec3 v = clamp((log2(max(c * uStops, 1e-6)) + 10.0) / 15.0, 0.0, 1.0);
    c = texture(uLook, (v * 31.0 + 0.5) / 32.0).rgb;
    float n = fract(52.9829189 * fract(dot(at, vec2(0.06711056, 0.00583715))));
    return vec4(c + (n - 0.5) / 255.0, 1.0);
  }`;

  // outdoors: the sun shines in every picture. Its shadows come from a picture of the roof as the sun sees it, made once at the start
  const SUN = `
  uniform highp sampler2DShadow uShadow; uniform sampler2D uVeil; uniform mat4 uSunM; uniform vec3 uSun, uSunCol;
  float sunlit(vec3 p) {
    vec3 s = (uSunM * vec4(p, 1.0)).xyz; if (min(s.x, s.y) <= 0.001 || max(s.x, s.y) >= 0.999) return 1.0; s.z = min(s.z, 1.0); vec2 e = 1.0 / vec2(textureSize(uShadow, 0));
    float t = texture(uShadow, s) + texture(uShadow, s + vec3(e.x, e.y * 0.35, 0.0)) + texture(uShadow, s + vec3(-e.x * 0.35, e.y, 0.0)) + texture(uShadow, s + vec3(-e.x, -e.y * 0.35, 0.0)) + texture(uShadow, s + vec3(e.x * 0.35, -e.y, 0.0)); return t * 0.2 * textureLod(uVeil, s.xy, 0.0).r;
  }`;

  const VERT = HEAD + `
  layout(location=0) in vec3 aPos; layout(location=1) in uvec2 aKind; layout(location=2) in vec2 aLm; layout(location=3) in vec2 aNor; layout(location=4) in vec2 aUv; layout(location=5) in uint aSpan;
  uniform mat4 uVP; uniform vec4 uLo; out vec3 vP; out vec3 vN; centroid out vec2 vLm; out vec2 vUv; flat out uvec3 vKind;
  void main() {
    vP = aPos * uLo.w + uLo.xyz; vLm = aLm; vUv = aUv * 8.0; vKind = uvec3(aKind, aSpan);
    vec3 n = vec3(aNor, 1.0 - abs(aNor.x) - abs(aNor.y)); float t = max(-n.z, 0.0); n.xy += vec2(n.x >= 0.0 ? -t : t, n.y >= 0.0 ? -t : t); vN = n;
    gl_Position = uVP * vec4(vP, 1.0);
  }`;

  const SOLID = (sun) => HEAD + (sun ? '\n#define SUN' + SUN : '') + COLOUR + `
  in vec3 vP; in vec3 vN; centroid in vec2 vLm; in vec2 vUv; flat in uvec3 vKind; out vec4 oCol;
  uniform sampler2D uLight, uHue, uMat, uSheet, uRooms, uFloor; uniform sampler2DArray uPat;
  uniform vec3 uCam, uBoxLo, uBoxHi, uAt; uniform vec4 uTile, uCut; uniform vec2 uSize; uniform float uMirrorFloor, uShine;
#ifdef SUN
  uniform vec4 uLawn, uLawnFar;
#endif
  float pat(float layer, vec2 uv, vec2 gx, vec2 gy) { return textureGrad(uPat, vec3(uv, layer), gx, gy).r; }
  float dice(ivec2 p) { uint n = uint(p.x) * 1597334677u ^ uint(p.y) * 3812015801u; n = (n ^ (n >> 15u)) * 2246822519u; n ^= n >> 13u; return float(n & 65535u) / 65535.0; }

  // all-round picture of the room, looked up where the ray meets the walls of the room
  vec3 around(vec3 p, vec3 r, float rough) {
    vec3 s = vec3(r.x >= 0.0 ? 1.0 : -1.0, r.y >= 0.0 ? 1.0 : -1.0, r.z >= 0.0 ? 1.0 : -1.0); r = s * max(abs(r), 1e-4);
    vec3 t = (mix(uBoxLo, uBoxHi, step(0.0, r)) - p) / r; float k = max(min(t.x, min(t.y, t.z)), 0.05); vec3 d = normalize(p + r * k - uAt);
    vec2 uv = vec2(atan(d.x, d.y) / 6.2831853 + 0.5, 0.5 - asin(clamp(d.z, -1.0, 1.0)) / 3.1415927); float lod = clamp(log2(rough * rough * 163.0), 0.0, 4.0), e = exp2(lod) * 0.5;
    vec2 size = vec2(textureSize(uRooms, 0)); uv = clamp(uTile.xy + uv * uTile.zw, uTile.xy + e / size, uTile.xy + uTile.zw - e / size); vec3 c = textureLod(uRooms, uv, lod).rgb; return c * c * 2.5;
  }

  void main() {
    if (dot(uCut, vec4(vP, 1.0)) < 0.0) discard;
    int kind = int(vKind.x); vec4 m0 = texelFetch(uMat, ivec2(0, kind), 0), m1 = texelFetch(uMat, ivec2(1, kind), 0), m2 = texelFetch(uMat, ivec2(2, kind), 0), m3 = texelFetch(uMat, ivec2(3, kind), 0);
    int k = int(m0.w + 0.5); vec3 c1 = m0.rgb, c2 = m1.rgb; vec4 p = m2; float f0 = m1.w, rough = m3.x, metal = m3.y, glow = m3.z;
    vec3 N = normalize(vN), toCam = uCam - vP, V = normalize(toCam); if (!gl_FrontFacing) N = -N;
    vec3 dx = dFdx(vP), dy = dFdy(vP), an = abs(N); vec2 ux = dFdx(vUv), uy = dFdy(vUv);
    int ax = an.x > an.y && an.x > an.z ? 0 : an.y > an.z ? 1 : 2, a = ax == 0 ? 1 : 0, b = ax == 2 ? 1 : 2;      // the surface looks along ax; a and b lie in it
    vec3 own = c1;
    if (k == 1) {                                                   // wood: grain along one axis
      int g = int(p.x + 0.5), q = 3 - ax - g; float l = 0.375; if (ax == g) { q = a; g = b; l = 6.5; } vec2 s = vec2(l, 1.0) * p.y; vec2 off = vec2(vP[ax] * 0.31, vP[ax] * 1.7);
      own = mix(c2, c1, pat(1.0, vec2(vP[g], vP[q]) * s + off, vec2(dx[g], dx[q]) * s, vec2(dy[g], dy[q]) * s));
    } else if (k == 2) {                                            // planks: every board has its own tone
      bool turn = p.z > 0.5; vec2 w = turn ? vec2(-vP.y, vP.x) : vP.xy, wx = turn ? vec2(-dx.y, dx.x) : dx.xy, wy = turn ? vec2(-dy.y, dy.x) : dy.xy; vec2 s = vec2(0.5 / p.x, 1.0 / (12.0 * p.y));
      float row = floor(w.y / p.y); float col = floor(w.x / p.x + 0.37 * mod(row, 2.0)); own = mix(c1, c2, clamp(dice(ivec2(row, col)) - 0.2, 0.0, 1.0)) * 1.12 * pat(2.0, w * s, wx * s, wy * s);
    } else if (k == 3) {                                            // large polished tiles; p.x above 5 m: one slab without joints
      bool slab = p.x > 5.0; float s = slab ? 0.41 : 0.25 / p.x; ivec2 id = ivec2(floor(vP.xy / p.x)); own = mix(c1, c2, dice(id)) * pat(slab ? 7.0 : 3.0, vP.xy * s, dx.xy * s, dy.xy * s);
    } else if (k == 4) {                                            // small tiles
      float s = 0.5 / p.x; own = c1 * pat(4.0, vP.xy * s, dx.xy * s, dy.xy * s);
    } else if (k == 5) {                                            // cladding of the outer walls
      vec2 w = vec2(vP.x + vP.y, -vP.z), wx = vec2(dx.x + dx.y, -dx.z), wy = vec2(dy.x + dy.y, -dy.z), s = vec2(0.5 / p.x, 0.5 / p.y); float row = floor(w.y / p.y); own = mix(c1, c2, dice(ivec2(row, floor(w.x / p.x + 0.5 * mod(row, 2.0))))) * pat(5.0, w * s, wx * s, wy * s);
    } else if (k == 6 || k == 7) {                                  // cloth, leaves, granite
      bool stone = k == 7 && p.x > 50.0; float s = stone ? 1.0 / 0.6 : p.x / 128.0; vec2 off = vP[ax] * s * vec2(0.71, 1.23); float t = pat(stone ? 6.0 : 0.0, vec2(vP[a], vP[b]) * s + off, vec2(dx[a], dx[b]) * s, vec2(dy[a], dy[b]) * s);
      if (k == 7 && !stone) t = clamp((0.3 + 0.4 * t - p.y) / (p.z - p.y), 0.0, 1.0); own = mix(c2, c1, t);
    } else if (k == 8) {                                            // pictures, rugs, kitchen tiles
      vec2 uv = vec2(vUv.x, 1.0 - vUv.y); uv -= floor(uv - 1e-4); own = textureGrad(uSheet, p.xy + uv * p.zw, vec2(ux.x, -ux.y) * p.zw, vec2(uy.x, -uy.y) * p.zw).rgb;
    }
#ifdef SUN
    else if (k == 13) {                                             // rubber, turf, plaster: fine grain, and large soft patches on top
      vec2 w = vec2(vP[a], vP[b]), wx = vec2(dx[a], dx[b]), wy = vec2(dy[a], dy[b]); float s = p.x / 128.0, l = 0.55 / 128.0; own = mix(c2, c1, clamp((0.4 * pat(0.0, w * s, wx * s, wy * s) - 0.04) / 0.32, 0.0, 1.0)); float soft = mix(1.0 - p.y, 1.0 + 0.4 * p.y, pat(0.0, w * l, wx * l, wy * l));
      if (p.z > 0.5) { float d = clamp((length(toCam) - uLawnFar.w) / uLawn.w, 0.0, 1.0); vec3 g = mix(uLawn.rgb, uLawnFar.rgb, d); own = g * (0.72 + 0.56 * pat(0.0, w * 1.3, wx * 1.3, wy * 1.3)); } own *= soft;
    } else if (k == 14) {                                           // pavers: every stone has its own tone; far away a joint is drawn wider and fainter, so it does not flicker
      vec2 f = max(vec2(length(vec2(dx.x, dy.x)), length(vec2(dx.y, dy.y))), 1e-4), w = vP.xy; float row = floor(w.y / p.y); w.x += p.w * p.x * mod(row, 2.0); vec2 q = vec2(w.x - floor(w.x / p.x) * p.x, w.y - row * p.y), e = min(q, p.xy - q), h = max(vec2(p.z), 0.75 * f), j = clamp((h - e) / f + 0.5, 0.0, 1.0) * p.z / h;
      own = mix(c1, c2, mix(dice(ivec2(row, floor(w.x / p.x))), 0.5, clamp(max(f.x, f.y) / p.x - 0.5, 0.0, 1.0))); own *= (0.90 + 0.17 * pat(0.0, vP.xy * 0.203, dx.xy * 0.203, dy.xy * 0.203)) * (1.0 - 0.58 * (1.0 - (1.0 - j.x) * (1.0 - j.y)));
    }
    float sh = -1.0, nl = dot(N, uSun);
#endif
    vec3 col; float ndv = clamp(dot(N, V), 0.0, 1.0);
    if (k == 9) col = c1 * (uRaw > 0.5 ? min(glow, 4.0) : glow);
    else if (k == 11) { col = uMirrorFloor > 1.5 ? textureLod(uFloor, gl_FragCoord.xy / uSize, 0.0).rgb : vec3(0.0); col = (uMirrorFloor > 1.5 ? col * col * 6.25 : around(vP, reflect(-V, N), 0.02)) * c1; }
    else if (k == 10) col = mix(c1, c2, clamp(pow(1.0 - ndv, 1.7) / 0.85, 0.0, 1.0)) * (uRaw > 0.5 ? min(glow, 4.0) : glow);
    else {                                                          // stored light: how bright (steps of equal ratio), and the shares of red and blue
      float y = exp2((float(vKind.y) - 128.0 - float(vKind.z) * (1.0 - texture(uLight, vLm).r)) / 12.0); vec2 h = vec2(texture(uHue, vec2(vLm.x, vLm.y * 0.5)).r, texture(uHue, vec2(vLm.x, vLm.y * 0.5 + 0.5)).r) * 0.5 + 0.1; col = own * y * 3.0 * vec3(h.x, 1.0 - h.x - h.y, h.y);
#ifdef SUN
      if (k == 13 && p.z > 0.5) col *= 2.0 + 0.6 * clamp((length(toCam) - uLawnFar.w) / uLawn.w, 0.0, 1.0);
      if (nl > 0.0) sh = sunlit(vP + N * 0.022 + uSun * 0.008); if (metal < 0.5) { if (nl > 0.0) col += own * uSunCol * (nl * sh * 0.3183); else if (k == 15) col += own * uSunCol * (-nl * p.x * 0.3183 * sunlit(vP - N * 0.022 + uSun * 0.02)); }
#endif
    }
    if (f0 > 0.0 && uShine > 0.5) {
      float F = f0 + (1.0 - f0) * pow(1.0 - ndv, 5.0); if (rough >= 0.15 && metal < 0.5) F = min(F, 0.16); vec3 e;
      if (uMirrorFloor > 0.5 && uMirrorFloor < 1.5 && vP.z < 0.02 && N.z > 0.9) { e = textureLod(uFloor, gl_FragCoord.xy / uSize, clamp(rough * 10.0 + log2(1.0 + length(toCam) * rough), 0.0, 4.0)).rgb; e = e * e * 6.25; }
      else e = around(vP, reflect(-V, N), rough);
#ifdef SUN
      if (nl > 0.0 && sh > 0.0) { float g = max(rough * rough, 0.012), nh = max(dot(N, normalize(uSun + V)), 0.0), d = nh * nh * (g * g - 1.0) + 1.0; e += uSunCol * min(sh * nl * g * g / (3.1416 * d * d) * 0.25 / max(mix(nl, 1.0, g * 0.5) * mix(ndv, 1.0, g * 0.5), 0.05), 4.0); }
#endif
      col = mix(col, e * (metal > 0.5 ? c1 : vec3(1.0)), F);
    }
    oCol = screen(col, gl_FragCoord.xy);
  }`;

  const SKYV = HEAD + `
  out vec2 vAt; void main() { vec2 p = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0); vAt = p; gl_Position = vec4(p, 1.0, 1.0); }`;
  const SKY = HEAD + COLOUR + `
  in vec2 vAt; out vec4 oCol; uniform mat4 uInv; uniform sampler2D uSky; uniform vec4 uSkyMap;
  void main() {
    vec4 f = uInv * vec4(vAt, 1.0, 1.0), n = uInv * vec4(vAt, -1.0, 1.0); vec3 d = normalize(f.xyz / f.w - n.xyz / n.w); float e = asin(clamp(d.z, -1.0, 1.0));
    vec2 uv = vec2(atan(d.x, d.y) / 6.2831853 + 0.5, 0.5 - (atan((e - uSkyMap.x) * uSkyMap.y) - uSkyMap.z) / uSkyMap.w); vec3 c = textureLod(uSky, uv, 0.0).rgb; oCol = screen(c * c * 3.2, gl_FragCoord.xy);
  }`;

  const CLEAR = HEAD + COLOUR + `
  in vec3 vP; in vec3 vN; centroid in vec2 vLm; in vec2 vUv; flat in uvec3 vKind; out vec4 oCol; uniform vec3 uCam; uniform vec4 uCut; uniform sampler2D uMat;
  void main() {
    if (dot(uCut, vec4(vP, 1.0)) < 0.0) discard; vec3 N = normalize(vN), V = normalize(uCam - vP); int kind = int(vKind.x); vec4 m0 = texelFetch(uMat, ivec2(0, kind), 0), p = texelFetch(uMat, ivec2(2, kind), 0);
    if (int(m0.w + 0.5) == 16) {                                    // wire netting: far away a wire is thinner than a dot of the screen, there it is drawn wider and fainter and at last as an even veil, so nothing flickers
      vec2 w = vUv * 4.0, f = max(vec2(length(vec2(dFdx(w.x), dFdy(w.x))), length(vec2(dFdx(w.y), dFdy(w.y)))), 1e-5), a = abs(w - p.x * floor(w / p.x + 0.5)), h = max(f * 1.5, vec2(p.y)) * 0.5, line = clamp((h - a) / f + 0.5, 0.0, 1.0) * p.y * 0.5 / h, t = clamp((f - p.x * 0.12) / (p.x * 0.20), 0.0, 1.0), c = mix(line, vec2(p.y / p.x), t);
      oCol = vec4(screen(m0.rgb, gl_FragCoord.xy).rgb, 1.0 - pow((1.0 - c.x) * (1.0 - c.y), 0.6)); return;
    }
    bool both = vKind.y > 0u; if (!gl_FrontFacing) { if (!both) discard; N = -N; }                                      // clear pane: the view goes through, and the sky is mirrored more at flat angles
    float F = 0.034 + 0.966 * pow(1.0 - clamp(dot(N, V), 0.0, 1.0), 5.0); vec3 r = reflect(-V, N);
    float t = clamp((r.z + 0.12) / 0.42, 0.0, 1.0); vec3 s = t < 0.36 ? mix(vec3(0.34, 0.33, 0.31), vec3(0.78, 0.82, 0.85), t / 0.36) : mix(vec3(0.78, 0.82, 0.85), vec3(0.52, 0.66, 0.84), (t - 0.36) / 0.64);
    F = F * (2.0 - F); float g = (1.0 - F) * (both ? 0.055 : 0.13), a = g + F; oCol = vec4((vec3(0.12, 0.39, 0.315) * g + screen(s * 2.4, gl_FragCoord.xy).rgb * F) / a, a);      // light is added, colours on the screen are not: hence the larger share. Glass is a little green, twice as much where a pane has two sides
  }`;

  // leaves, flowers, blades of grass, trunks. One plant is stored once and drawn in many places. Every leaf has a fixed turn in the row: far away only the first ones are drawn, a little larger, and the last of them shrink away softly
  const LEAFV = HEAD + `
  #define SUN` + SUN + COLOUR + `
  layout(location=0) in vec3 aFoot; layout(location=1) in vec3 aStep; layout(location=2) in vec2 aNor; layout(location=3) in vec4 aCol; layout(location=4) in vec2 aSoft; layout(location=5) in vec4 iAt; layout(location=6) in vec4 iTurn; layout(location=7) in vec2 iFew;
  uniform mat4 uVP; uniform vec4 uLo; uniform vec3 uCam, uAmb; uniform vec2 uRow; uniform float uFlat, uFloorZ; out vec3 vCol; out vec4 vBark;
  void main() {
    float big = 1.0; vec3 st = aStep * uLo.w / 65535.0; if (gl_VertexID >= int(uRow.x)) { float turn = float((gl_VertexID - int(uRow.x)) >> 2) / uRow.y; big = clamp((iFew.x - turn) / (0.2 * iFew.x), 0.0, 1.0) * iFew.y; } st *= uFlat > 0.5 ? vec3(big, big, min(big, 1.0)) : vec3(big);
#ifndef DEPTH
    if (uFlat < 0.5 && gl_VertexID >= int(uRow.x)) { vec3 f = aFoot * uLo.w + uLo.xyz; f = vec3(dot(f.xy, iTurn.xz), dot(f.xy, iTurn.yw), f.z * iAt.w) + iAt.xyz; if (f.z > uCam.z - 0.3) st *= smoothstep(0.5, 1.3, distance(f, uCam)); }      // a twig right before the eyes would only be a dark patch: its leaves shrink away
#endif
    vec3 q = aFoot * uLo.w + uLo.xyz + st; vec3 p = vec3(dot(q.xy, iTurn.xz), dot(q.xy, iTurn.yw), q.z * iAt.w) + iAt.xyz; gl_Position = uVP * vec4(p, 1.0);
#ifndef DEPTH
    vec3 n = vec3(aNor, 1.0 - abs(aNor.x) - abs(aNor.y)); float t = max(-n.z, 0.0); n.xy += vec2(n.x >= 0.0 ? -t : t, n.y >= 0.0 ? -t : t); n = normalize(vec3(dot(n.xy, iTurn.xz), dot(n.xy, iTurn.yw), n.z));
    vec3 V = normalize(uCam - p), C = aCol.rgb * aCol.rgb; if (dot(n, V) < 0.0) n = -n; float l = dot(n, uSun), sh = sunlit(p + n * 0.012 + uSun * 0.02); if (uFlat > 0.5) sh *= uFlat * (0.35 + 0.65 * clamp(st.z / 0.035, 0.0, 1.0));
    vec3 c = C * uAmb * aCol.a + C * uSunCol * sh * 0.3183 * (l > 0.0 ? vec3((1.0 - aSoft.x) * l) : vec3(1.05, 1.0, 0.75) * (-l * aSoft.x));
    if (aSoft.y > 0.0) { float F = min(aSoft.y + (1.0 - aSoft.y) * pow(1.0 - clamp(dot(n, V), 0.0, 1.0), 5.0), 0.16); vec3 r = reflect(-V, n); float h = max(dot(n, normalize(uSun + V)), 0.0), d = h * h * (0.01336 - 1.0) + 1.0; c = mix(c, mix(vec3(0.20, 0.22, 0.16), vec3(0.95, 1.10, 1.35), clamp(r.z * 0.9 + 0.35, 0.0, 1.0)) * aCol.a * aCol.a * 0.85 + (l > 0.0 ? uSunCol * min(sh * l * 0.00425 / (d * d) * 0.5, 3.0) : vec3(0.0)), F); }
    vCol = screen(c, vec2(gl_VertexID & 255, gl_VertexID >> 8)).rgb;
    vBark = vec4(p, aSoft.x == 0.0 && gl_VertexID < int(uRow.x) ? 1.0 : 0.0);
#endif
  }`;
  const LEAF = HEAD + `
  in vec3 vCol; in vec4 vBark; out vec4 oCol; uniform sampler2DArray uPat;
  float cloud(vec2 uv, vec2 gx, vec2 gy, float lo, float hi) { return clamp((0.3 + 0.4 * textureGrad(uPat, vec3(uv, 0.0), gx, gy).r - lo) / (hi - lo), 0.0, 1.0); }
  void main() {
    vec3 c = vCol, dx = dFdx(vBark.xyz), dy = dFdy(vBark.xyz), n = abs(cross(dx, dy));                // bark: fine lines along the trunk, short cracks across it
    vec2 q = n.x > n.y ? vBark.yz : vBark.xz, gx = n.x > n.y ? dx.yz : dx.xz, gy = n.x > n.y ? dy.yz : dy.xz, s = vec2(95.0, 5.0) / 128.0, t = vec2(14.0, 75.0) / 128.0;
    float f = mix(0.50, 1.22, cloud(q * s, gx * s, gy * s, 0.36, 0.64)) * mix(0.58, 1.06, cloud(q * t + 0.37, gx * t, gy * t, 0.30, 0.52)); if (vBark.w > 0.5) c *= pow(f, 0.5);
    oCol = vec4(c, 1.0);
  }`;
  const DARK = HEAD + `
  void main() {}`;
  // what the sun loses in glass and wire netting on its way
  const VEIL = HEAD + `
  flat in uvec3 vKind; out vec4 oCol; uniform sampler2D uMat; void main() { int kind = int(vKind.x); vec4 m = texelFetch(uMat, ivec2(0, kind), 0), p = texelFetch(uMat, ivec2(2, kind), 0); float w = 1.0 - p.y / max(p.x, 1e-4); oCol = vec4(vec3(int(m.w + 0.5) == 16 ? w * w : vKind.y > 0u ? 0.88 : 0.80), 1.0); }`;


  // ---------------------------------------------------------------- small matrix tools (column by column, as WebGL wants them)
  const mul = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
  function invert(m) {
    const o = new Float32Array(16), a = Array.from(m), t = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
    for (let i = 0; i < 4; i++) {
      let p = i; for (let r = i + 1; r < 4; r++) if (Math.abs(a[i * 4 + r]) > Math.abs(a[i * 4 + p])) p = r;
      for (let c = 0; c < 4; c++) { [a[c * 4 + i], a[c * 4 + p]] = [a[c * 4 + p], a[c * 4 + i]]; [t[c * 4 + i], t[c * 4 + p]] = [t[c * 4 + p], t[c * 4 + i]]; }
      const d = a[i * 4 + i]; for (let c = 0; c < 4; c++) { a[c * 4 + i] /= d; t[c * 4 + i] /= d; }
      for (let r = 0; r < 4; r++) if (r !== i) { const f = a[i * 4 + r]; for (let c = 0; c < 4; c++) { a[c * 4 + r] -= f * a[c * 4 + i]; t[c * 4 + r] -= f * t[c * 4 + i]; } }
    }
    o.set(t); return o;
  }
  function view(x, y, z, h, p) {
    const sh = Math.sin(h * RAD), ch = Math.cos(h * RAD), sp = Math.sin(p * RAD), cp = Math.cos(p * RAD), R = [ch, -sh, 0], F = [sh * cp, ch * cp, sp], U = [-sh * sp, -ch * sp, cp], d = (v) => -(v[0] * x + v[1] * y + v[2] * z);
    return new Float32Array([R[0], U[0], -F[0], 0, R[1], U[1], -F[1], 0, R[2], U[2], -F[2], 0, d(R), d(U), -d(F), 1]);
  }
  const lens = (tx, ty, n, f, sy) => new Float32Array([1 / tx, 0, 0, 0, 0, 1 / ty, 0, 0, 0, sy, -(f + n) / (f - n), -1, 0, 0, -2 * f * n / (f - n), 0]);
  /** mirror on the plane n.p = d */
  const flip = (n, d) => new Float32Array([1 - 2 * n[0] * n[0], -2 * n[0] * n[1], -2 * n[0] * n[2], 0, -2 * n[0] * n[1], 1 - 2 * n[1] * n[1], -2 * n[1] * n[2], 0, -2 * n[0] * n[2], -2 * n[1] * n[2], 1 - 2 * n[2] * n[2], 0, 2 * d * n[0], 2 * d * n[1], 2 * d * n[2], 1]);
  /** the five planes that bound the picture (behind the camera, left, right, below, above), for round things: n.p + d > -radius */
  const planes = (m) => [[m[3] + m[2], m[7] + m[6], m[11] + m[10], m[15] + m[14]], ...[0, 1].flatMap((a) => [1, -1].map((k) => [m[3] + k * m[a], m[7] + k * m[4 + a], m[11] + k * m[8 + a], m[15] + k * m[12 + a]]))].map((q) => { const l = Math.hypot(q[0], q[1], q[2]) || 1; return q.map((v) => v / l); });
  /** is a box (lo, hi) in the picture at all? */
  function inView(m, b) {
    for (let s = 0; s < 5; s++) {
      const ax = s >> 1, sg = s & 1 ? -1 : 1, w = s === 4 ? [m[2], m[6], m[10], m[14]] : [m[ax], m[4 + ax], m[8 + ax], m[12 + ax]], k = s === 4 ? 1 : sg, q = [m[3] + k * w[0], m[7] + k * w[1], m[11] + k * w[2], m[15] + k * w[3]];
      if (q[0] * (q[0] > 0 ? b[3] : b[0]) + q[1] * (q[1] > 0 ? b[4] : b[1]) + q[2] * (q[2] > 0 ? b[5] : b[2]) + q[3] < 0) return false;
    }
    return true;
  }

  // ---------------------------------------------------------------- files
  async function unpack(buf, zlibHead) {
    if (self.DecompressionStream) { try { return new Uint8Array(await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream(zlibHead ? 'deflate' : 'deflate-raw'))).arrayBuffer()); } catch (e) { /* older browser: below */ } }
    return inflate(zlibHead ? new Uint8Array(buf).subarray(2) : new Uint8Array(buf));
  }
  /** plain inflate for browsers without DecompressionStream */
  function inflate(s) {
    let out = new Uint8Array(s.length * 8), n = 0, i = 0, bit = 0, hold = 0; const need = (k) => { while (bit < k) { hold |= s[i++] << bit; bit += 8; } }, bits = (k) => { if (!k) return 0; need(k); const v = hold & ((1 << k) - 1); hold >>>= k; bit -= k; return v; };
    const grow = (k) => { if (n + k > out.length) { const o = new Uint8Array(Math.max(out.length * 2, n + k)); o.set(out); out = o; } };
    const tree = (len) => { const c = new Uint16Array(16), o = new Uint16Array(16), sym = new Uint16Array(len.length); for (const l of len) c[l]++; c[0] = 0; for (let k = 1; k < 16; k++) o[k] = o[k - 1] + c[k - 1]; len.forEach((l, k) => { if (l) sym[o[l]++] = k; }); return { c, sym }; };
    const read = (t) => { let code = 0, first = 0, at = 0; for (let k = 1; k < 16; k++) { code |= bits(1); const c = t.c[k]; if (code - c < first) return t.sym[at + code - first]; at += c; first = (first + c) << 1; code <<= 1; } throw new Error('data'); };
    const LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258], LX = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
    const DB = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577], DX = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13];
    for (let last = 0; !last;) {
      last = bits(1); const type = bits(2);
      if (type === 0) { hold = bit = 0; const k = s[i] | s[i + 1] << 8; i += 4; grow(k); out.set(s.subarray(i, i + k), n); n += k; i += k; continue; }
      let L, D;
      if (type === 1) { const l = []; for (let k = 0; k < 288; k++) l.push(k < 144 ? 8 : k < 256 ? 9 : k < 280 ? 7 : 8); L = tree(l); D = tree(new Array(30).fill(5)); }
      else {
        const hl = bits(5) + 257, hd = bits(5) + 1, hc = bits(4) + 4, cl = new Array(19).fill(0); for (let k = 0; k < hc; k++) cl[[16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15][k]] = bits(3);
        const ct = tree(cl), l = []; while (l.length < hl + hd) { const q = read(ct); if (q < 16) l.push(q); else { const v = q === 16 ? l[l.length - 1] : 0; for (let r = q === 16 ? 3 + bits(2) : q === 17 ? 3 + bits(3) : 11 + bits(7); r--;) l.push(v); } }
        L = tree(l.slice(0, hl)); D = tree(l.slice(hl));
      }
      for (;;) { const q = read(L); if (q < 256) { if (n === out.length) grow(1); out[n++] = q; } else if (q === 256) break; else { const k = LB[q - 257] + bits(LX[q - 257]), d = read(D), b = DB[d] + bits(DX[d]); grow(k); for (let r = 0; r < k; r++, n++) out[n] = out[n - b]; } }
    }
    return out.subarray(0, n);
  }
  /** columns of differences (pack.py) back to numbers */
  function column(src, at, n, two, dst, off, step) { let v = 0; for (let i = 0; i < n; i++) { const z = two ? src[at + i] | src[at + n + i] << 8 : src[at + i]; v += z & 1 ? -((z + 1) >> 1) : z >> 1; dst[off + i * step] = v; } return at + (two ? 2 * n : n); }

  async function picture(blob) {
    if (self.createImageBitmap) { try { return await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); } catch (e) { /* below */ } }
    const i = new Image(); i.src = URL.createObjectURL(blob); await i.decode(); return i;
  }

  // ---------------------------------------------------------------- the walk
  class Walk3D {
    constructor(stage, opt) {
      this.stage = stage; this.opt = opt; this.small = opt.small ?? (matchMedia('(pointer: coarse)').matches || Math.min(screen.width, screen.height) < 700);
      this.cam = { x: 0, y: 0, h: 0, p: 0 }; this.v = [0, 0]; this.turn = [0, 0]; this.move = { f: 0, s: 0 }; this.look = { x: 0, y: 0 }; this.keys = new Set(); this.level = this.small ? 1 : 0; this.times = []; this.on = false; this.room = -1; this.listeners = {};
    }
    on_(name, f) { (this.listeners[name] ||= []).push(f); return this; }
    tell(name, v) { for (const f of this.listeners[name] || []) f(v); }

    async load(progress = () => {}) {
      const { base, common, sizes = {} } = this.opt, s = this.small ? '-s' : '', got = {}; let done = 0;
      const files = { scene: base + 'scene.json', model: base + 'model.bin', light: base + `light${s}.webp`, hue: base + 'hue.webp', sky: base + `sky${s}.webp`, rooms: base + 'rooms.webp', sheet: base + 'pictures.webp', look: common + 'look.bin' }; for (const p of PATTERNS) files['p_' + p] = common + p + '.webp'; if (sizes[base + 'plants.bin'] || sizes[base + 'plants.bin.txt']) files.plants = base + 'plants.bin';
      const total = Object.values(files).reduce((t, u) => t + (sizes[u + '.txt'] || sizes[u] || 0), 0);
      await Promise.all(Object.entries(files).map(async ([k, u]) => {
        if (sizes[u + '.txt']) u += '.txt';                             // the same bytes as text, for hosts that only serve well-known kinds of files
        const r = await fetch(u); if (!r.ok) throw new Error(`${u}: ${r.status}`); const parts = []; if (r.body) { const rd = r.body.getReader(); for (;;) { const { done: end, value } = await rd.read(); if (end) break; parts.push(value); done += value.length; if (total) progress(Math.min(0.97, done / total)); } } else parts.push(await r.arrayBuffer());
        got[k] = new Blob(parts, { type: u.endsWith('.webp') ? 'image/webp' : '' }); if (u.endsWith('.txt')) got[k] = new Blob([Uint8Array.from(atob(await got[k].text()), (c) => c.charCodeAt(0))]);
      }));
      this.S = JSON.parse(await got.scene.text()); this.got = got; await this.setup(); progress(1);
      const a = this.S.start; this.place(a.x * FT, -a.y * FT, a.h, -2.5); return this;
    }

    async setup() {
      const S = this.S, got = this.got; if (!this.canvas) { const c = this.canvas = document.createElement('canvas'); c.className = 'w3-canvas'; c.setAttribute('aria-hidden', 'true'); this.stage.prepend(c); c.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.dead = true; this.tell('lost'); }); c.addEventListener('webglcontextrestored', async () => { await this.setup(); this.dead = false; this.dirty = true; this.tell('back'); }); }
      const gl = this.gl = this.canvas.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!this.opt.keep }); if (!gl) throw new Error('webgl2');
      const card = gl.getExtension('WEBGL_debug_renderer_info'), name = String(gl.getParameter(card ? card.UNMASKED_RENDERER_WEBGL : gl.RENDERER)); this.slow = this.opt.slow ?? /swiftshader|llvmpipe|software|basic render/i.test(name); if (this.slow && !this.opt.fixed) this.level = Math.max(this.level, 4);      // no graphics card: start with the light version
      const max = gl.getParameter(gl.MAX_TEXTURE_SIZE), an = gl.getExtension('EXT_texture_filter_anisotropic'), anis = an ? Math.min(8, gl.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT)) : 0; gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      // --- triangles
      const raw = await unpack(await got.model.arrayBuffer()), n = S.verts, m = S.index, buf = new ArrayBuffer(n * 20), u16 = new Uint16Array(buf), u8 = new Uint8Array(buf); let at = 0;
      for (let k = 0; k < 3; k++) at = column(raw, at, n, true, u16, k, 10); for (let k = 0; k < 2; k++) at = column(raw, at, n, true, u16, 4 + k, 10); for (let k = 0; k < 2; k++) at = column(raw, at, n, false, u8, 12 + k, 20);
      at = column(raw, at, n, false, u8, 6, 20); at = column(raw, at, n, false, u8, 7, 20); at = column(raw, at, n, false, u8, 14, 20); for (let k = 0; k < 2; k++) at = column(raw, at, n, true, u16, 8 + k, 10);
      const idx = new Uint32Array(m); for (let i = 0, top = 0; i < m; i++) { const d = raw[at + i] | raw[at + m + i] << 8 | raw[at + 2 * m + i] << 16, v = top - d; idx[i] = v; if (!d) top++; }
      this.vao = gl.createVertexArray(); const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, buf, gl.STATIC_DRAW);
      this.vao2 = gl.createVertexArray(); this.panes = { list: S.glass.map((g) => ({ ...g, idx: idx.slice(g.first, g.first + g.count) })), buf: gl.createBuffer() }; this.panes.out = new Uint32Array(this.panes.list.reduce((t, g) => t + g.count, 0));
      for (const [v, e] of [[this.vao, 0], [this.vao2, this.panes.buf]]) { gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, e || gl.createBuffer()); if (!e) gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
      for (const [l, c, t, nm, o] of [[0, 3, gl.UNSIGNED_SHORT, true, 0], [2, 2, gl.UNSIGNED_SHORT, true, 8], [3, 2, gl.BYTE, true, 12], [4, 2, gl.UNSIGNED_SHORT, true, 16]]) { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, c, t, nm, 20, o); } gl.enableVertexAttribArray(1); gl.vertexAttribIPointer(1, 2, gl.UNSIGNED_BYTE, 20, 6); gl.enableVertexAttribArray(5); gl.vertexAttribIPointer(5, 1, gl.UNSIGNED_BYTE, 20, 14); } gl.bindVertexArray(null); this.none = gl.createVertexArray();
      // --- pictures
      const tex = (target, filter, wrapS, wrapT, mips) => { const t = gl.createTexture(); gl.bindTexture(target, t); gl.texParameteri(target, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : filter); gl.texParameteri(target, gl.TEXTURE_MAG_FILTER, filter); gl.texParameteri(target, gl.TEXTURE_WRAP_S, wrapS); gl.texParameteri(target, gl.TEXTURE_WRAP_T, wrapT); return t; };
      const E = gl.CLAMP_TO_EDGE, T2 = gl.TEXTURE_2D, put = async (blob, o = {}) => { let im = await picture(blob); const t = tex(T2, gl.LINEAR, o.repeat ? gl.REPEAT : E, E, o.mips); if (im.width > max || im.height > max) { const c = document.createElement('canvas'); c.width = Math.min(max, im.width); c.height = Math.min(max, im.height); c.getContext('2d').drawImage(im, 0, 0, c.width, c.height); im = c; } gl.bindTexture(T2, t); gl.texImage2D(T2, 0, o.grey ? gl.R8 : o.srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, o.grey ? gl.RED : gl.RGBA, gl.UNSIGNED_BYTE, im); if (o.mips) { gl.texParameteri(T2, gl.TEXTURE_MAX_LEVEL, o.mips); gl.generateMipmap(T2); } if (o.anis && an) gl.texParameteri(T2, an.TEXTURE_MAX_ANISOTROPY_EXT, anis); im.close && im.close(); return t; };
      this.tex = { light: await put(got.light, { grey: true }), hue: await put(got.hue, { grey: true }), sky: await put(got.sky, { repeat: true }), rooms: await put(got.rooms, { mips: 4 }), sheet: await put(got.sheet, { srgb: true, mips: 3, anis: true }) };
      const px = this.small ? 512 : 1024, A = gl.TEXTURE_2D_ARRAY, pa = this.tex.pat = tex(A, gl.LINEAR, gl.REPEAT, gl.REPEAT, true); gl.texStorage3D(A, Math.log2(px) + 1, gl.R8, px, px, PATTERNS.length);
      for (let i = 0; i < PATTERNS.length; i++) { const im = await picture(got['p_' + PATTERNS[i]]), c = document.createElement('canvas'); c.width = c.height = px; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, px, px); const d = g.getImageData(0, 0, px, px).data, r = new Uint8Array(px * px); for (let k = 0; k < r.length; k++) r[k] = d[k * 4]; gl.bindTexture(A, pa); gl.texSubImage3D(A, 0, 0, 0, i, px, px, 1, gl.RED, gl.UNSIGNED_BYTE, r); im.close && im.close(); }
      gl.bindTexture(A, pa); gl.generateMipmap(A); if (an) gl.texParameteri(A, an.TEXTURE_MAX_ANISOTROPY_EXT, anis);
      const L3 = gl.TEXTURE_3D, lk = await unpack(await got.look.arrayBuffer()), N3 = 32768, rgba = new Uint8Array(N3 * 4); for (let i = 0; i < N3; i++) { rgba[i * 4] = lk[i]; rgba[i * 4 + 1] = lk[N3 + i]; rgba[i * 4 + 2] = lk[2 * N3 + i]; rgba[i * 4 + 3] = 255; } this.tex.look = tex(L3, gl.LINEAR, E, E); gl.texParameteri(L3, gl.TEXTURE_WRAP_R, E); gl.texImage3D(L3, 0, gl.RGBA8, 32, 32, 32, 0, gl.RGBA, gl.UNSIGNED_BYTE, rgba);
      // one row per material: [kind, colour 1, colour 2, four numbers of the pattern, shine, roughness, metal, glow, place on the sheet]
      const M = new Float32Array(S.mats.length * 16); S.mats.forEach((q, i) => { const pic = q[15] && [q[15][0] / S.sheet[0], q[15][1] / S.sheet[1], q[15][2] / S.sheet[0], q[15][3] / S.sheet[1]]; M.set([q[1], q[2], q[3], q[0], q[4], q[5], q[6], q[11], ...(pic || q.slice(7, 11)), q[12], q[13], q[14], 0], i * 16); });
      this.tex.mat = tex(T2, gl.NEAREST, E, E); gl.texImage2D(T2, 0, gl.RGBA32F, 4, S.mats.length, 0, gl.RGBA, gl.FLOAT, M);
      // --- programs
      const prog = (v, f) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const sh = gl.createShader(t); gl.shaderSource(sh, s.trim()); gl.compileShader(sh); if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(sh)); gl.attachShader(p, sh); } gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p)); const u = {}; for (let i = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i--;) { const k = gl.getActiveUniform(p, i).name; u[k] = gl.getUniformLocation(p, k); } gl.useProgram(p); ['uLight', 'uMat', 'uSheet', 'uRooms', 'uFloor', 'uPat', 'uLook', 'uSky', 'uHue', 'uShadow', 'uVeil'].forEach((k, i) => u[k] && gl.uniform1i(u[k], i)); return { p, u }; };
      this.P = { solid: prog(VERT, SOLID(!!S.sun)), sky: prog(SKYV, SKY), clear: prog(VERT, CLEAR) }; this.fbo = {};
      if (S.sun) { if (S.plants) { this.P.leaf = prog(LEAFV, LEAF); this.P.leafdark = prog(LEAFV.replace('#define SUN', '#define SUN\n  #define DEPTH'), DARK); this.green = this.greens(await unpack(await got.plants.arrayBuffer())); } this.P.dark = prog(VERT, DARK); this.P.veil = prog(VERT, VEIL); this.shade(); }
      for (const m of S.mirrors) m.q = m.asked = m.seen = undefined;
      // --- floor map
      const f = S.floor; if (typeof f.data === 'string') { const g = await unpack(Uint8Array.from(atob(f.data), (c) => c.charCodeAt(0)).buffer, true), k = f.nx * f.ny; f.free = g.subarray(0, k); f.room = g.subarray(k, 2 * k); f.stops = g.subarray(2 * k, 3 * k); f.data = 0; }
      this.dirty = true;
    }

    // ------------------------------------------------ plants and sun (rooftop)
    /** plants.bin (pack.py) -> per plant one list of corners: first its wood, then four corners per leaf, the leaves well mixed */
    greens(raw) {
      const gl = this.gl, G = this.S.plants; let at = 0, seed = 11; const dice = () => (seed = seed * 16807 % 2147483647) / 2147483647, sum = (l) => l.reduce((t, q) => t + q.n, 0);
      const read = (k, n, two = true, T = Uint16Array) => Array.from({ length: k }, () => { const a = new T(n); at = column(raw, at, n, two, a, 0, 1); return a; });
      const list = G.list.map((g) => {
        const n = sum(g.leaf), w = sum(g.wood), foot = read(3, n), [l, r, t] = [0, 1, 2].map(() => read(3, n, true, Int16Array)), [tone, sky] = read(2, n, false, Uint8Array), wp = w ? read(3, w) : [], wo = w ? read(4, w, false, Uint8Array) : [], A = new Float32Array(raw.slice(at, at + 28 * g.n).buffer); at += 28 * g.n;
        const buf = new ArrayBuffer((w + 4 * n) * 20), u16 = new Uint16Array(buf), i16 = new Int16Array(buf), u8 = new Uint8Array(buf), i8 = new Int8Array(buf), idx = new Uint32Array(w + 6 * n), dye = (o, m, v, y) => { for (let k = 0; k < 3; k++) u8[o + 16 + k] = Math.round(Math.sqrt(m.dark[k] + (m.light[k] - m.dark[k]) * v / 255) * 255); u8[o + 19] = y; u8[o + 6] = Math.round(m.through * 255); u8[o + 7] = Math.round(m.shine * 255); };
        let v = 0; for (const q of g.wood) for (let i = 0; i < q.n; i++, v++) { for (let k = 0; k < 3; k++) u16[v * 10 + k] = wp[k][v]; u8[v * 20 + 14] = wo[0][v]; u8[v * 20 + 15] = wo[1][v]; dye(v * 20, G.mats[q.mat], wo[2][v], wo[3][v]); idx[v] = v; }
        const mix = new Uint32Array(n); for (let i = 0; i < n; i++) mix[i] = i; for (let i = n - 1; i > 0; i--) { const j = Math.floor(dice() * (i + 1)), q = mix[i]; mix[i] = mix[j]; mix[j] = q; }
        let e = 0; for (const q of g.leaf) for (let i = 0; i < q.n; i++, e++) {
          const o = w + 4 * mix[e], a = [t[0][e], t[1][e], t[2][e]], b = [r[0][e] - l[0][e], r[1][e] - l[1][e], r[2][e] - l[2][e]], c = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], m = Math.abs(c[0]) + Math.abs(c[1]) + Math.abs(c[2]) || 1; let x = c[0] / m, y = c[1] / m; if (c[2] < 0) [x, y] = [(1 - Math.abs(y)) * (x >= 0 ? 1 : -1), (1 - Math.abs(x)) * (y >= 0 ? 1 : -1)];
          for (let k = 0; k < 4; k++) { const p = o + k; for (let d = 0; d < 3; d++) { u16[p * 10 + d] = foot[d][e]; i16[p * 10 + 4 + d] = k ? [l, r, t][k - 1][d][e] : 0; } i8[p * 20 + 14] = Math.round(x * 127); i8[p * 20 + 15] = Math.round(y * 127); dye(p * 20, G.mats[q.mat], tone[e], sky[e]); }
          idx.set([o, o + 2, o + 3, o, o + 3, o + 1], w + 6 * mix[e]);
        }
        const vao = gl.createVertexArray(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, buf, gl.STATIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
        for (const [k, c, ty, nm, o] of [[0, 3, gl.UNSIGNED_SHORT, true, 0], [1, 3, gl.SHORT, false, 8], [2, 2, gl.BYTE, true, 14], [3, 4, gl.UNSIGNED_BYTE, true, 16], [4, 2, gl.UNSIGNED_BYTE, true, 6]]) { gl.enableVertexAttribArray(k); gl.vertexAttribPointer(k, c, ty, nm, 20, o); } for (const k of [5, 6, 7]) { gl.enableVertexAttribArray(k); gl.vertexAttribDivisor(k, 1); }
        // where its copies stand: place, turn and size, and a ball around each
        const N = g.n, flat = g.name.startsWith('turf'), put = new Float32Array(N * 12), m = [0, 1, 2].map((k) => (g.lo[k] + g.hi[k]) / 2), R = Math.hypot(...[0, 1, 2].map((k) => (g.hi[k] - g.lo[k]) / 2));
        for (let i = 0; i < N; i++) { const [x, y, z, a, sx, sy, sz] = [0, 1, 2, 3, 4, 5, 6].map((k) => A[k * N + i]), c = Math.cos(a * RAD), q = Math.sin(a * RAD); put.set([x, y, z, sz, c * sx, q * sx, -q * sy, c * sy, x + c * sx * m[0] - q * sy * m[1], y + q * sx * m[0] + c * sy * m[1], z + sz * m[2], R * Math.max(sx, sy, sz)], i * 12); }
        return { n, w, N, put, flat, vao, lo: g.lo, ext: g.ext, full: g.size * 150, row: new Uint8Array(N), few: new Float32Array(N) };
      });
      gl.bindVertexArray(null); return { list, inst: new Float32Array(list.reduce((t, g) => t + g.N, 0) * 10), buf: gl.createBuffer() };
    }
    /** draws all plants that are in the picture. Near ones with every leaf, far ones with fewer and larger leaves. dark: only their shadow is wanted */
    flora(VP, eye, set, dark) {
      const gl = this.gl, G = this.green, F = planes(VP), L = Walk3D.LEVELS[this.level].green * (this.small ? 0.7 : 1), I = G.inst, jobs = []; let at = 0, tri = 0;
      for (const g of G.list) {
        if (dark && g.flat) continue; const A = g.put, much = new Uint32Array(9);
        for (let i = 0; i < g.N; i++) {
          const o = i * 12, x = A[o + 8], y = A[o + 9], z = A[o + 10], r = A[o + 11]; let f = dark ? 0.5 : 0; g.row[i] = 8;
          if (!dark) { let see = true; for (const q of F) if (q[0] * x + q[1] * y + q[2] * z + q[3] < -r) { see = false; break; } if (!see) continue; const d = Math.max(0.5, Math.hypot(x - eye[0], y - eye[1], z - eye[2]) - r * 0.5); f = g.flat ? 0.42 * L * Math.min(1, (2.6 / d) ** 2) * clamp((12 * Math.sqrt(L) - d) / 4, 0, 1) : Math.min(1, (g.full * L / d) ** 2); if (f < 0.003) { if (g.flat) continue; f = 0.003; } }
          g.few[i] = f; const b = Math.min(7, Math.floor(-Math.log2(f) + 1e-6)); g.row[i] = b; much[b]++;
        }
        for (let b = 0; b < 8; b++) if (much[b]) {
          jobs.push([g, at, much[b], g.w + 6 * Math.min(g.n, Math.ceil(g.n * 1.25 / 2 ** b))]);
          for (let i = 0; i < g.N; i++) if (g.row[i] === b) { const o = at * 10, k = i * 12, f = g.few[i]; for (let j = 0; j < 8; j++) I[o + j] = A[k + j]; I[o + 8] = f * 1.25; I[o + 9] = g.flat ? Math.min(1.7, 0.9 / Math.sqrt(f)) : Math.max(1, 1 / Math.sqrt(1.083 * f)); at++; }
        }
      }
      if (!at) return 0; gl.bindBuffer(gl.ARRAY_BUFFER, G.buf); gl.bufferData(gl.ARRAY_BUFFER, I.subarray(0, at * 10), gl.STREAM_DRAW); const u = set(dark ? this.P.leafdark : this.P.leaf);
      for (const [g, first, n, count] of jobs) { gl.bindVertexArray(g.vao); gl.bindBuffer(gl.ARRAY_BUFFER, G.buf); [[5, 4, 0], [6, 4, 16], [7, 2, 32]].forEach(([k, c, o]) => gl.vertexAttribPointer(k, c, gl.FLOAT, false, 40, first * 40 + o)); gl.uniform4f(u.uLo, ...g.lo, g.ext); gl.uniform2f(u.uRow, g.w, g.n); gl.uniform1f(u.uFlat, g.flat ? 0.8 : 0); gl.drawElementsInstanced(gl.TRIANGLES, count, gl.UNSIGNED_INT, 0, n); tri += count / 3 * n; }
      gl.bindVertexArray(null); return tri;
    }
    /** the roof as the sun sees it, made once: how deep its light goes, and what it loses in glass and netting */
    shade() {
      const gl = this.gl, S = this.S, D = S.sun.dir, h = Math.hypot(D[0], D[1]), U = [-D[1] / h, D[0] / h, 0], V = [-D[2] * U[1], D[2] * U[0], D[0] * U[1] - D[1] * U[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], b = S.sun.box, all = S.draws.filter((d) => d.box[5] > -0.5), top = Math.max(...all.map((d) => d.box[5]));
      const ends = (A, z0, z1) => { const v = [0, 1, 2, 3, 4, 5, 6, 7].map((k) => dot(A, [b[k & 1 ? 2 : 0], b[k & 2 ? 3 : 1], k & 4 ? z1 : z0])); return [Math.min(...v), Math.max(...v)]; }, [u0, u1] = ends(U, -0.3, 4.5), [v0, v1] = ends(V, -0.3, 4.5), [w0, w1] = ends(D, -1, top + 0.5), E = [1 / (u1 - u0), 1 / (v1 - v0), -1 / (w1 - w0)];
      const M = new Float32Array([0, 1, 2].flatMap((k) => [U[k] * E[0], V[k] * E[1], D[k] * E[2], 0]).concat([-u0 * E[0], -v0 * E[1], -w1 * E[2], 1])), VP = mul(new Float32Array([2, 0, 0, 0, 0, 2, 0, 0, 0, 0, 2, 0, -1, -1, -1, 1]), M); this.sunM = M;
      const T = gl.TEXTURE_2D, FB = gl.FRAMEBUFFER, w = Math.min(this.slow ? 2048 : this.small ? 4096 : 8192, gl.getParameter(gl.MAX_TEXTURE_SIZE)), H = Math.round(w * (v1 - v0) / (u1 - u0)), make = (fmt, a, f, c) => { const t = gl.createTexture(), fb = gl.createFramebuffer(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(T, t); gl.texStorage2D(T, 1, fmt, a, f); for (const q of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(T, q, gl.CLAMP_TO_EDGE); for (const q of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(T, q, gl.LINEAR); gl.bindFramebuffer(FB, fb); gl.framebufferTexture2D(FB, c, T, t, 0); gl.viewport(0, 0, a, f); return [t, fb]; };
      const set = (P) => { gl.useProgram(P.p); gl.uniformMatrix4fv(P.u.uVP, false, VP); P.u.uLo && gl.uniform4f(P.u.uLo, ...S.lo, S.ext); return P.u; };
      const [z, f1] = make(gl.DEPTH_COMPONENT16, w, H, gl.DEPTH_ATTACHMENT); gl.texParameteri(T, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texParameteri(T, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(true); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 4); set(this.P.dark); gl.bindVertexArray(this.vao); for (const d of all) gl.drawElements(gl.TRIANGLES, d.count, gl.UNSIGNED_INT, d.first * 4); if (this.green) this.flora(VP, [0, 0, 0], set, true); gl.disable(gl.POLYGON_OFFSET_FILL);
      const [v, f2] = make(gl.R8, Math.min(2048, w >> 1), Math.round(Math.min(2048, w >> 1) * H / w), gl.COLOR_ATTACHMENT0); gl.clearColor(1, 1, 1, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.clearColor(0, 0, 0, 1); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.DST_COLOR, gl.ZERO); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(T, this.tex.mat); set(this.P.veil); gl.bindVertexArray(this.vao);
      for (const g of S.glass) { if (g.both || g.wire) gl.disable(gl.CULL_FACE); else gl.enable(gl.CULL_FACE); gl.drawElements(gl.TRIANGLES, g.count, gl.UNSIGNED_INT, g.first * 4); }
      gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.bindVertexArray(null); gl.bindFramebuffer(FB, null); gl.deleteFramebuffer(f1); gl.deleteFramebuffer(f2); this.tex.shadow = z; this.tex.veil = v;
    }

    // ------------------------------------------------ floor
    cell(x, y) { const f = this.S.floor; return [(x / FT - f.x0) / f.step, (-y / FT - f.y0) / f.step]; }
    sample(a, x, y) { const f = this.S.floor; let [u, v] = this.cell(x, y); u = clamp(u, 0, f.nx - 1.001); v = clamp(v, 0, f.ny - 1.001); const i = u | 0, j = v | 0, s = u - i, t = v - j, k = j * f.nx + i; return (a[k] * (1 - s) + a[k + 1] * s) * (1 - t) + (a[k + f.nx] * (1 - s) + a[k + f.nx + 1] * s) * t; }
    /** metres to the nearest wall or piece of furniture */
    room_(x, y) { return this.sample(this.S.floor.free, x, y) / 200; }
    /** one small step; slides along walls and furniture, never through them */
    go(dx, dy) {
      const c = this.cam, n = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 0.03)), e = this.S.floor.step * FT;
      for (let i = 0; i < n; i++) {
        let x = c.x + dx / n, y = c.y + dy / n;
        for (let k = 0; k < 6; k++) { const d = this.room_(x, y); if (d >= BODY) break; let gx = this.room_(x + e, y) - this.room_(x - e, y), gy = this.room_(x, y + e) - this.room_(x, y - e); const l = Math.hypot(gx, gy); if (l < 1e-5) break; const s = Math.min(0.03, BODY - d + 0.001) / l; x += gx * s; y += gy * s; }
        if (this.room_(x, y) < BODY - 0.012) return; c.x = x; c.y = y;
      }
    }
    place(x, y, h, p) { Object.assign(this.cam, { x, y, h: h ?? this.cam.h, p: p ?? this.cam.p }); this.v = [0, 0]; this.turn = [0, 0]; this.stops = this.cool = undefined; this.dirty = true; this.where(); }
    /** nearest free standing place to a point of the plan; null if there is none near */
    free(x, y, far = 1.2) { const f = this.S.floor, [u, v] = this.cell(x, y); let best = null, bd = far / (f.step * FT); for (let j = 0; j < f.ny; j++) for (let i = 0; i < f.nx; i++) if (f.free[j * f.nx + i] >= (BODY + 0.03) * 200) { const d = Math.hypot(i - u, j - v); if (d < bd) { bd = d; best = [(f.x0 + i * f.step) * FT, -(f.y0 + j * f.step) * FT]; } } return best; }
    where() { const f = this.S.floor, [u, v] = this.cell(this.cam.x, this.cam.y), r = f.room[clamp(Math.round(v), 0, f.ny - 1) * f.nx + clamp(Math.round(u), 0, f.nx - 1)] - 1; if (r !== this.room) { this.room = r; this.tell('room', r < 0 ? null : this.S.rooms[r]); } this.tell('move', this.cam); }

    // ------------------------------------------------ drawing
    target(name, w, h, mips, fine) {                                 // a picture to draw reflections into; fine: smooth edges (drawn with four points per pixel, then put together)
      const gl = this.gl, R = gl.RENDERBUFFER, F = gl.FRAMEBUFFER, T = gl.TEXTURE_2D; let t = this.fbo[name]; if (t && t.w === w && t.h === h && t.fine === fine) return t; if (t) { gl.deleteTexture(t.tex); gl.deleteRenderbuffer(t.z); gl.deleteFramebuffer(t.f); if (t.c) { gl.deleteRenderbuffer(t.c); gl.deleteFramebuffer(t.r); } }
      t = this.fbo[name] = { w, h, mips, fine, tex: gl.createTexture(), z: gl.createRenderbuffer(), f: gl.createFramebuffer() }; gl.activeTexture(gl.TEXTURE4); gl.bindTexture(T, t.tex); gl.texStorage2D(T, mips ? Math.floor(Math.log2(Math.max(w, h))) + 1 : 1, gl.RGBA8, w, h);
      gl.texParameteri(T, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(T, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(T, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(T, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      const room = (b, k) => { gl.bindRenderbuffer(R, b); if (fine) gl.renderbufferStorageMultisample(R, 4, k, w, h); else gl.renderbufferStorage(R, k, w, h); }; room(t.z, gl.DEPTH_COMPONENT24); gl.bindFramebuffer(F, t.f); gl.framebufferRenderbuffer(F, gl.DEPTH_ATTACHMENT, R, t.z);
      if (fine) { t.c = gl.createRenderbuffer(); room(t.c, gl.RGBA8); gl.framebufferRenderbuffer(F, gl.COLOR_ATTACHMENT0, R, t.c); t.r = gl.createFramebuffer(); gl.bindFramebuffer(F, t.r); } gl.framebufferTexture2D(F, gl.COLOR_ATTACHMENT0, T, t.tex, 0); return t;
    }
    /** draws into such a picture */
    into(t, f) { const gl = this.gl; gl.bindFramebuffer(gl.FRAMEBUFFER, t.f); gl.viewport(0, 0, t.w, t.h); gl.clear(gl.DEPTH_BUFFER_BIT); const n = f(); if (t.r) { gl.bindFramebuffer(gl.READ_FRAMEBUFFER, t.f); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, t.r); gl.blitFramebuffer(0, 0, t.w, t.h, 0, 0, t.w, t.h, gl.COLOR_BUFFER_BIT, gl.NEAREST); } return n; }
    frame() { // what the lens sees: wide enough to walk, never fish-eyed
      const w = this.canvas.width, h = this.canvas.height, a = w / h; if (this.opt.film) return { tx: 0.75, ty: 0.75 / a, sy: this.opt.film * 2 * a };
      let tx = Math.tan(40 * RAD), ty = tx / a; const top = Math.tan(38 * RAD); if (ty > top) { ty = top; tx = ty * a; } return { tx, ty, sy: 0 };
    }
    /** draws the set once. VP = camera, cut = plane (nothing behind it is drawn), raw = plain light for a reflection picture */
    scene(VP, eye, cut, raw, o) {
      const gl = this.gl, S = this.S, { solid, sky, clear } = this.P, units = [['light', 0], ['mat', 1], ['sheet', 2], ['rooms', 3], ['pat', 5, gl.TEXTURE_2D_ARRAY], ['look', 6, gl.TEXTURE_3D], ['sky', 7], ['hue', 8], ...(S.sun ? [['shadow', 9], ['veil', 10]] : [])];
      for (const [k, i, t] of units) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(t || gl.TEXTURE_2D, this.tex[k]); }
      gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, o.floor ? o.floor.tex : null); gl.bindVertexArray(this.vao); gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(true); gl.frontFace(raw ? gl.CW : gl.CCW);
      const set = (P) => { gl.useProgram(P.p); const u = P.u; u.uVP && gl.uniformMatrix4fv(u.uVP, false, VP); u.uLo && gl.uniform4f(u.uLo, ...S.lo, S.ext); u.uCam && gl.uniform3f(u.uCam, ...eye); u.uCut && gl.uniform4f(u.uCut, ...cut); u.uStops && gl.uniform3f(u.uStops, 2 ** this.stops * (1 - 0.14 * this.cool), 2 ** this.stops, 2 ** this.stops * (1 + 0.22 * this.cool)); u.uRaw && gl.uniform1f(u.uRaw, raw ? 1 : 0); u.uSize && gl.uniform2f(u.uSize, o.w, o.h); if (u.uSunM) { gl.uniformMatrix4fv(u.uSunM, false, this.sunM); gl.uniform3f(u.uSun, ...S.sun.dir); gl.uniform3f(u.uSunCol, ...S.sun.col); u.uAmb && gl.uniform3f(u.uAmb, ...S.plants.amb); u.uLawn && gl.uniform4f(u.uLawn, ...S.sun.lawn[0]); u.uLawnFar && gl.uniform4f(u.uLawnFar, ...S.sun.lawn[1]); } return u; };
      const u = set(solid); gl.uniform1f(u.uMirrorFloor, o.floor ? 1 : 0); gl.uniform1f(u.uShine, raw ? 0 : 1);
      const mid = (b) => Math.hypot(Math.max(b[0] - eye[0], 0, eye[0] - b[3]), Math.max(b[1] - eye[1], 0, eye[1] - b[4])), list = S.draws.filter((d) => inView(VP, d.box) && (!o.sees || o.sees.has(d.room))).sort((a, b) => mid(a.box) - mid(b.box)); let tri = 0;
      const walls = (i) => { const r = S.at[Math.min(i, S.at.length - 1)]; gl.uniform3f(u.uAt, ...r.at); gl.uniform3f(u.uBoxLo, ...r.lo); gl.uniform3f(u.uBoxHi, ...r.hi); gl.uniform4f(u.uTile, ...r.tile); };
      for (const k of [0, 1, 2]) {                                    // closed bodies without their far side, then cloth and leaves, then what lies hidden between two bodies: pushed back, or it shines through the joints as rows of dots
        if (k === 0) gl.enable(gl.CULL_FACE); else gl.disable(gl.CULL_FACE); if (k === 2) { gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(3, 400); }
        for (const d of list) if (d.sort === k) { walls(d.at); gl.drawElements(gl.TRIANGLES, d.count, gl.UNSIGNED_INT, d.first * 4); tri += d.count / 3; }
      }
      gl.disable(gl.POLYGON_OFFSET_FILL);
      S.mirrors.forEach((m, i) => { // the one that is worth it shows the real reflection, the others the picture of the room
        if (!inView(VP, m.box)) return; const real = o.mirror && o.shown === i; walls(m.at); gl.uniform1f(u.uMirrorFloor, real ? 2 : 0); if (real) gl.bindTexture(gl.TEXTURE_2D, o.mirror.tex);
        const ask = !raw && !m.asked; if (ask) { m.q ||= gl.createQuery(); gl.beginQuery(gl.ANY_SAMPLES_PASSED_CONSERVATIVE, m.q); } gl.drawElements(gl.TRIANGLES, m.count, gl.UNSIGNED_INT, m.first * 4); if (ask) { gl.endQuery(gl.ANY_SAMPLES_PASSED_CONSERVATIVE); m.asked = true; }
      });
      if (this.green) tri += this.flora(VP, eye, set, false);
      const q = set(sky); gl.uniformMatrix4fv(q.uInv, false, invert(VP)); gl.uniform4f(q.uSkyMap, ...S.sky); gl.bindVertexArray(this.none); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(this.vao);
      if (!raw) {                                                     // glass and netting last, the farthest first
        const C = this.panes, far = (b) => Math.hypot((b[0] + b[3]) / 2 - eye[0], (b[1] + b[4]) / 2 - eye[1], (b[2] + b[5]) / 2 - eye[2]), list2 = C.list.filter((g) => inView(VP, g.box)).sort((a, b) => far(b.box) - far(a.box)); let n = 0; for (const g of list2) { C.out.set(g.idx, n); n += g.count; }
        if (n) { set(clear); gl.bindVertexArray(this.vao2); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, C.out.subarray(0, n), gl.STREAM_DRAW); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.drawElements(gl.TRIANGLES, n, gl.UNSIGNED_INT, 0); gl.depthMask(true); gl.disable(gl.BLEND); tri += n / 3; }
      }
      gl.bindVertexArray(null); return tri;
    }
    draw() {
      const gl = this.gl, c = this.cam, S = this.S, W = this.canvas.width, H = this.canvas.height, L = Walk3D.LEVELS[this.level], eye = [c.x, c.y, EYE], f = this.frame(), P = lens(f.tx, f.ty, 0.06, 150, f.sy), VP = mul(P, view(...eye, c.h, c.p)); if (this.dead || gl.isContextLost()) return;
      const want = this.sample(S.floor.stops, c.x, c.y) / 64 - 2 + (this.opt.stops || 0); this.stops = this.stops === undefined ? want : this.stops + (want - this.stops) * 0.12; if (Math.abs(want - this.stops) > 0.004) this.again = true;
      const lamp = S.rooms[this.room] && /^bath/.test(S.rooms[this.room].id) ? 1 : 0; this.cool = this.cool === undefined ? lamp : this.cool + (lamp - this.cool) * 0.08; if (Math.abs(lamp - this.cool) > 0.01) this.again = true;      // the eye gets used to the warm lamps of a room without a window
      const sees = S.sees && this.room >= 0 ? new Set(S.sees[this.room]) : null, o = { w: W, h: H, sees }; let tri = 0;
      if (L.floor && S.shinyFloor !== false) { const w = Math.max(8, Math.round(W * L.floor)), h = Math.max(8, Math.round(H * L.floor)), t = this.target('floor', w, h, true, false); tri += this.into(t, () => this.scene(mul(VP, flip([0, 0, 1], 0)), [c.x, c.y, -EYE], [0, 0, 1, -0.003], true, { w, h, sees })); gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, t.tex); gl.generateMipmap(gl.TEXTURE_2D); o.floor = t; }
      for (const m of S.mirrors) if (m.asked && gl.getQueryParameter(m.q, gl.QUERY_RESULT_AVAILABLE)) { const was = m.seen; m.seen = !!gl.getQueryParameter(m.q, gl.QUERY_RESULT); m.asked = false; if (m.seen && !was) this.again = true; }
      let best = -1, ba = 0; S.mirrors.forEach((m, i) => { const d = m.n[0] * c.x + m.n[1] * c.y + m.n[2] * EYE - m.d; if (d < 0.02 || d > 9 || !m.seen || !inView(VP, m.box)) return; const a = Math.hypot(m.box[3] - m.box[0], m.box[4] - m.box[1], m.box[5] - m.box[2]), x = (m.box[0] + m.box[3]) / 2 - c.x, y = (m.box[1] + m.box[4]) / 2 - c.y, k = a * d / (x * x + y * y + 0.1) ** 1.5; if (k > ba) { ba = k; best = i; } });
      if (best >= 0 && L.mirror) { const m = S.mirrors[best], w = Math.max(8, Math.round(W * L.mirror)), h = Math.max(8, Math.round(H * L.mirror)), t = this.target('mirror', w, h, false, this.level < 2); const k = 2 * (m.n[0] * eye[0] + m.n[1] * eye[1] + m.n[2] * eye[2] - m.d); tri += this.into(t, () => this.scene(mul(VP, flip(m.n, m.d)), [eye[0] - k * m.n[0], eye[1] - k * m.n[1], eye[2] - k * m.n[2]], [...m.n, -m.d - 0.004], true, { w, h, sees: S.sees && S.sees[m.room] ? new Set(S.sees[m.room]) : null })); o.mirror = t; o.shown = best; }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.clear(gl.DEPTH_BUFFER_BIT); tri += this.scene(VP, eye, [0, 0, 0, 1], false, o); this.tri = tri; if (S.mirrors.some((m) => m.asked)) this.again = true;
    }
    size() { const L = Walk3D.LEVELS[this.level], r = this.stage.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, L.dpr) * L.scale, w = Math.max(16, Math.round(r.width * d)), h = Math.max(16, Math.round(r.height * d)); if (this.canvas.width !== w || this.canvas.height !== h) { this.canvas.width = w; this.canvas.height = h; this.dirty = true; } }

    // ------------------------------------------------ time
    start() { if (this.on) return; this.on = true; this.last = 0; this.size(); const tick = (t) => { if (!this.on) return; this.raf = requestAnimationFrame(tick); this.tick(t); }; this.raf = requestAnimationFrame(tick); }
    stop() { this.on = false; cancelAnimationFrame(this.raf); this.keys.clear(); this.move.f = this.move.s = this.look.x = this.look.y = 0; }
    destroy() { this.stop(); this.dead = true; this.gl?.getExtension('WEBGL_lose_context')?.loseContext(); this.canvas?.remove(); this.got = null; this.listeners = {}; }
    tick(t) {
      const dt = Math.min(0.1, this.last ? (t - this.last) / 1000 : 0.016), c = this.cam, K = this.keys; this.last = t; const has = (...k) => k.some((q) => K.has(q)) ? 1 : 0;
      const f = clamp(this.move.f + has('KeyW', 'ArrowUp') - has('KeyS', 'ArrowDown'), -1, 1), s = clamp(this.move.s + has('KeyD') - has('KeyA'), -1, 1), lx = clamp(this.look.x + has('ArrowRight', 'KeyE') - has('ArrowLeft', 'KeyQ'), -1, 1), ly = clamp(this.look.y + has('PageUp', 'KeyR') - has('PageDown', 'KeyF'), -1, 1);
      const sp = (has('ShiftLeft', 'ShiftRight') ? 2.3 : 1.35) * (this.opt.speed || 1), sh = Math.sin(c.h * RAD), ch = Math.cos(c.h * RAD), n = Math.max(1, Math.hypot(f, s)), vx = (f * sh + s * ch) / n * sp, vy = (f * ch - s * sh) / n * sp, k = 1 - Math.exp(-dt / 0.13), q = 1 - Math.exp(-dt / 0.1);
      this.v[0] += (vx - this.v[0]) * k; this.v[1] += (vy - this.v[1]) * k; this.turn[0] += (lx * 82 - this.turn[0]) * q; this.turn[1] += (ly * 55 - this.turn[1]) * q; for (const a of [this.v, this.turn]) for (const i of [0, 1]) if (Math.abs(a[i]) < 0.004 && !(a === this.v ? f || s : lx || ly)) a[i] = 0;
      const x = c.x, y = c.y, h = c.h, p = c.p; if (this.v[0] || this.v[1]) this.go(this.v[0] * dt, this.v[1] * dt); c.h += this.turn[0] * dt; c.p = clamp(c.p + this.turn[1] * dt, -70, 70); if (Math.abs(c.h) > 720) c.h %= 360;
      const moved = Math.abs(c.x - x) + Math.abs(c.y - y) > 1e-5 || c.h !== h || c.p !== p || this.dirty; if (moved) this.where();
      if (moved || this.again) { const busy = this.was; this.again = this.dirty = false; this.was = true; this.draw(); if (busy) this.pace(dt); this.tell('frame', dt); } else { this.was = false; this.times.length = 0; }
    }
    /** slow device: fewer pixels, then simpler floors */
    pace(dt) { const T = this.times; T.push(dt); if (T.length < 24) return; const m = [...T].sort((a, b) => a - b)[12]; T.length = 0; if (this.opt.fixed) return; if (m > 0.030 && this.level < Walk3D.LEVELS.length - 1) { this.level++; this.good = 0; this.size(); this.tell('level', this.level); } }
  }
  Walk3D.LEVELS = [{ dpr: 2, scale: 1, floor: 0.5, mirror: 0.75, green: 1 }, { dpr: 1.75, scale: 1, floor: 0.4, mirror: 0.6, green: 0.8 }, { dpr: 1.25, scale: 1, floor: 0.4, mirror: 0.6, green: 0.65 }, { dpr: 1, scale: 1, floor: 0, mirror: 0.5, green: 0.5 }, { dpr: 1, scale: 0.75, floor: 0, mirror: 0.5, green: 0.4 }, { dpr: 1, scale: 0.55, floor: 0, mirror: 0, green: 0.3 }];
  Walk3D.near = near; self.Walk3D = Walk3D;
})();
