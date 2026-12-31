/**
 * cinematicKit.ts: tested reference code for the Wrath of the Gods graphics upgrade.
 * Three.js r180, WebGL 2. No other dependency.
 *
 *   ProbeGrid        bounced light, one 3D texture, one texture unit
 *   PrivateShadow    tight sun shadow map for one fighter
 *   patchMaterial    adds probes, box-corrected reflections, private shadow, skin data, hair hash
 *   SkinScatter      subsurface blur driven by the alpha channel
 *   VelocityPass     motion of camera, moving meshes and skinned meshes
 *   TemporalAA       resolve with variance clipping and Catmull-Rom history
 *   GpuTimer         non-nested GPU timing
 */
import * as THREE from 'three';

type R = THREE.WebGLRenderer;
const LUMA = 'vec3( 0.2126, 0.7152, 0.0722 )';

/* ---------- full-screen helper ---------- */
const FS_VERT = /* glsl */`varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }`;
class FullScreen {
  private scene = new THREE.Scene();
  private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private mesh: THREE.Mesh;
  constructor() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
    this.mesh = new THREE.Mesh(g);
    this.mesh.frustumCulled = false;
    this.scene.add(this.mesh);
  }
  draw(r: R, mat: THREE.Material, target: THREE.WebGLRenderTarget | null) {
    const oldTarget = r.getRenderTarget(), oldAuto = r.autoClear;
    this.mesh.material = mat;
    r.autoClear = false;
    r.setRenderTarget(target);
    r.render(this.scene, this.cam);
    r.setRenderTarget(oldTarget);
    r.autoClear = oldAuto;
  }
}
const fs = new FullScreen();
const fsMaterial = (fragmentShader: string, uniforms: any) => new THREE.ShaderMaterial({
  vertexShader: FS_VERT, fragmentShader, uniforms, depthTest: false, depthWrite: false, blending: THREE.NoBlending, toneMapped: false,
});
export const hdrTarget = (w: number, h: number, filter: THREE.MagnificationTextureFilter = THREE.LinearFilter) =>
  new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, minFilter: filter as any, magFilter: filter, depthBuffer: false });

/* ---------- 1. probe grid ---------- */
export class ProbeGrid {
  readonly data: Uint16Array;
  readonly texture: THREE.Data3DTexture;
  readonly uniforms: any;
  constructor(readonly min: THREE.Vector3, readonly size: THREE.Vector3, readonly count: THREE.Vector3) {
    const { x, y, z } = count;
    this.data = new Uint16Array(x * y * z * 3 * 4);
    this.texture = new THREE.Data3DTexture(this.data, x, y, z * 3);      // red, green, blue slabs
    this.texture.format = THREE.RGBAFormat;
    this.texture.type = THREE.HalfFloatType;
    this.texture.minFilter = this.texture.magFilter = THREE.LinearFilter;
    this.texture.unpackAlignment = 8;
    this.uniforms = {
      kitProbes: { value: this.texture }, kitProbeMin: { value: min },
      kitProbeSize: { value: size }, kitProbeCount: { value: count }, kitProbeGain: { value: 1 },
    };
  }
  position(i: number, j: number, k: number, out = new THREE.Vector3()) {
    const c = this.count;
    return out.set(this.min.x + this.size.x * i / (c.x - 1), this.min.y + this.size.y * j / (c.y - 1), this.min.z + this.size.z * k / (c.z - 1));
  }
  /**
   * Offline bake. Call it again for each extra bounce: each pass sees the previous result.
   * HIDE before baking: fighters, particles and the SUN DISC (the direct light already covers it).
   * isInside marks probes buried in blocks; they are filled from their neighbours.
   */
  bake(r: R, scene: THREE.Scene, isInside: (p: THREE.Vector3) => boolean = () => false, res = 16, far = 2000) {
    const { x: nx, y: ny, z: nz } = this.count, n = nx * ny * nz;
    const rt = new THREE.WebGLCubeRenderTarget(res, { type: THREE.HalfFloatType, generateMipmaps: false });
    const cam = new THREE.CubeCamera(0.05, far, rt);
    const dirs = cubeDirections(r, res);
    const oldAuto = r.shadowMap.autoUpdate;                               // otherwise the sun shadow is redrawn for every probe face
    r.shadowMap.autoUpdate = false; r.shadowMap.needsUpdate = true;
    const out = new Float32Array(n * 12), valid = new Uint8Array(n), px = new Uint16Array(res * res * 4), p = new THREE.Vector3();
    for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const id = i + nx * (j + ny * k);
      this.position(i, j, k, p);
      if (isInside(p)) continue;
      valid[id] = 1;
      cam.position.copy(p); cam.updateMatrixWorld(true); cam.update(r, scene);
      for (let f = 0; f < 6; f++) {
        r.readRenderTargetPixels(rt as any, 0, 0, res, res, px, f);
        for (let q = 0; q < res * res; q++) {
          const d = dirs, o = (f * res * res + q) * 4;
          for (let c = 0; c < 3; c++) {
            const L = THREE.DataUtils.fromHalfFloat(px[q * 4 + c]) * d[o + 3];
            const b = id * 12 + c * 4;
            out[b] += 0.25 * L; out[b + 1] += 0.5 * L * d[o]; out[b + 2] += 0.5 * L * d[o + 1]; out[b + 3] += 0.5 * L * d[o + 2];
          }
        }
      }
    }
    for (let pass = 0; pass < nx + ny + nz; pass++) {                      // fill buried probes
      let left = 0; const add: number[] = [];
      for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
        const id = i + nx * (j + ny * k); if (valid[id]) continue;
        let w = 0; const s = new Float32Array(12);
        for (const [a, b, c] of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) {
          const x = i + a, y = j + b, z = k + c;
          if (x < 0 || y < 0 || z < 0 || x >= nx || y >= ny || z >= nz) continue;
          const m = x + nx * (y + ny * z); if (!valid[m]) continue;
          w++; for (let t = 0; t < 12; t++) s[t] += out[m * 12 + t];
        }
        if (w) { for (let t = 0; t < 12; t++) out[id * 12 + t] = s[t] / w; add.push(id); } else left++;
      }
      add.forEach(id => valid[id] = 1); if (!left) break;
    }
    for (let id = 0; id < n; id++) for (let c = 0; c < 3; c++) for (let t = 0; t < 4; t++)
      this.data[(id + c * n) * 4 + t] = THREE.DataUtils.toHalfFloat(out[id * 12 + c * 4 + t]);
    this.texture.needsUpdate = true;
    r.shadowMap.autoUpdate = oldAuto; rt.dispose();
  }
}
/** World direction and solid angle for each cube texel, read back from the GPU so face order can never be wrong. */
function cubeDirections(r: R, res: number) {
  const s = new THREE.Scene();
  s.add(new THREE.Mesh(new THREE.SphereGeometry(10, 64, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide, vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }',
    fragmentShader: 'varying vec3 d; void main(){ gl_FragColor = vec4( normalize( d ), 1.0 ); }' })));
  const rt = new THREE.WebGLCubeRenderTarget(res, { type: THREE.HalfFloatType, generateMipmaps: false });
  new THREE.CubeCamera(0.1, 100, rt).update(r, s);
  const out = new Float32Array(6 * res * res * 4), px = new Uint16Array(res * res * 4); let sum = 0;
  for (let f = 0; f < 6; f++) {
    r.readRenderTargetPixels(rt as any, 0, 0, res, res, px, f);
    for (let q = 0; q < res * res; q++) {
      const u = ((q % res) + 0.5) / res * 2 - 1, v = (Math.floor(q / res) + 0.5) / res * 2 - 1;
      const w = Math.pow(1 + u * u + v * v, -1.5), o = (f * res * res + q) * 4; sum += w;
      const a = [0, 1, 2].map(c => THREE.DataUtils.fromHalfFloat(px[q * 4 + c])), l = Math.hypot(a[0], a[1], a[2]);
      out[o] = a[0] / l; out[o + 1] = a[1] / l; out[o + 2] = a[2] / l; out[o + 3] = w;
    }
  }
  for (let i = 3; i < out.length; i += 4) out[i] *= 4 * Math.PI / sum;
  rt.dispose(); return out;
}

/* ---------- 2. private shadow ---------- */
export class PrivateShadow {
  readonly camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 10);
  readonly target: THREE.WebGLRenderTarget;
  readonly uniforms: any;
  private depthMat = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide });
  constructor(readonly layer: number, res = 2048) {
    this.target = new THREE.WebGLRenderTarget(res, res, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.target.depthTexture = new THREE.DepthTexture(res, res, THREE.UnsignedIntType);
    this.uniforms = {
      kitShadow: { value: this.target.depthTexture }, kitShadowMatrix: { value: new THREE.Matrix4() },
      kitShadowTexel: { value: 0 }, kitShadowRange: { value: 1 }, kitSunRadius: { value: 0.02 }, kitShadowSpin: { value: 0 },
    };
  }
  /** toSun: unit vector from the fighter toward the sun. radius: half the fighter's size in metres. */
  render(r: R, scene: THREE.Scene, centre: THREE.Vector3, radius: number, toSun: THREE.Vector3) {
    const c = this.camera, res = this.target.width, texel = 2 * radius / res;
    c.left = c.bottom = -radius; c.right = c.top = radius; c.near = 0.01; c.far = radius * 4;
    c.up.set(0, 1, 0); if (Math.abs(toSun.y) > 0.99) c.up.set(0, 0, 1);
    c.position.copy(toSun).multiplyScalar(radius * 2).add(centre); c.lookAt(centre); c.updateMatrixWorld(true);
    const rgt = new THREE.Vector3().setFromMatrixColumn(c.matrixWorld, 0), up = new THREE.Vector3().setFromMatrixColumn(c.matrixWorld, 1);
    const x = centre.dot(rgt), y = centre.dot(up);                         // snap to whole texels: no crawling
    c.position.addScaledVector(rgt, Math.round(x / texel) * texel - x).addScaledVector(up, Math.round(y / texel) * texel - y);
    c.updateProjectionMatrix(); c.updateMatrixWorld(true);
    c.layers.set(this.layer);
    const o = scene.overrideMaterial, bg = scene.background, t = r.getRenderTarget(), sm = r.shadowMap.autoUpdate;
    scene.overrideMaterial = this.depthMat; scene.background = null; r.shadowMap.autoUpdate = false;
    r.setRenderTarget(this.target); r.clear(); r.render(scene, c); r.setRenderTarget(t);
    scene.overrideMaterial = o; scene.background = bg; r.shadowMap.autoUpdate = sm;
    this.uniforms.kitShadowMatrix.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
    this.uniforms.kitShadowTexel.value = texel; this.uniforms.kitShadowRange.value = c.far - c.near;
  }
}

/* ---------- 3. material patch ---------- */
export interface PatchOptions {
  probes?: ProbeGrid; shadow?: PrivateShadow;
  box?: { min: THREE.Vector3; max: THREE.Vector3; centre: THREE.Vector3 };
  skin?: boolean; hair?: boolean;
}
/** Shared by every hair material. Advance once per displayed frame. */
export const hairFrame = { value: 0 };

export function patchMaterial(m: THREE.MeshStandardMaterial, o: PatchOptions) {
  const key = `kit${o.probes ? 'P' : ''}${o.shadow ? 'S' : ''}${o.box ? 'B' : ''}${o.skin ? 'K' : ''}${o.hair ? 'H' : ''}`;
  const before = m.onBeforeCompile, oldKey = m.customProgramCacheKey();
  const swap = (s: string, a: string, b: string) => { if (!s.includes(a)) throw new Error('cinematicKit: shader text not found: ' + a); return s.replace(a, b); };
  m.onBeforeCompile = (s, r) => {
    before.call(m, s, r);
    const C = THREE.ShaderChunk as any;
    Object.assign(s.uniforms, o.probes?.uniforms, o.shadow?.uniforms, o.hair ? { kitHairFrame: hairFrame } : {},
      o.box ? { kitBoxMin: { value: o.box.min }, kitBoxMax: { value: o.box.max }, kitBoxCentre: { value: o.box.centre } } : {});
    s.vertexShader = swap(s.vertexShader, '#include <common>', '#include <common>\nvarying vec3 vKitWorld;');
    s.vertexShader = swap(s.vertexShader, '#include <project_vertex>', /* glsl */`#include <project_vertex>
      { vec4 kw = vec4( transformed, 1.0 );
        #ifdef USE_INSTANCING
          kw = instanceMatrix * kw;
        #endif
        vKitWorld = ( modelMatrix * kw ).xyz; }`);
    let f = swap(s.fragmentShader, '#include <common>', '#include <common>\nvarying vec3 vKitWorld;\nfloat kitThickness = 1.0;\n' +
      (o.probes ? PROBE_GLSL : '') + (o.shadow ? SHADOW_GLSL : '') + (o.box ? BOX_GLSL : ''));
    if (o.probes) f = swap(f, '#include <lights_fragment_maps>', `#include <lights_fragment_maps>
      iblIrradiance = kitProbeIrradiance( vKitWorld, inverseTransformDirection( geometryNormal, viewMatrix ) );
      irradiance = vec3( 0.0 );   // replaces hemisphere and sky diffuse; never add both`);
    if (o.box) f = swap(f, '#include <envmap_physical_pars_fragment>', swap(C.envmap_physical_pars_fragment,
      'reflectVec = inverseTransformDirection( reflectVec, viewMatrix );',
      'reflectVec = kitBoxProject( inverseTransformDirection( reflectVec, viewMatrix ), vKitWorld );'));
    if (o.shadow) {
      const call = 'getDirectionalLightInfo( directionalLight, directLight );';
      f = swap(f, '#include <lights_fragment_begin>', swap(C.lights_fragment_begin, call, call + /* glsl */`
        { vec3 kN = inverseTransformDirection( nonPerturbedNormal, viewMatrix );
          vec3 kL = inverseTransformDirection( directLight.direction, viewMatrix );
          ${o.skin ? /* glsl */`
          // light passing through thin parts (ears, nostrils) when lit from behind
          float kBack = saturate( - dot( kN, kL ) * 0.8 + 0.2 );
          float kMm = kitDepthInside( vKitWorld, kN ) * 1000.0;
          vec3 kThrough = exp( - kMm / vec3( 3.7, 1.4, 0.7 ) ) * kBack;
          reflectedLight.directDiffuse += kThrough * directLight.color * BRDF_Lambert( material.diffuseColor );` : ''}
          directLight.color *= kitPrivateShadow( vKitWorld, kN, kL ); }`));
    }
    if (o.skin) {
      f = swap(f, '#include <lights_physical_pars_fragment>', swap(C.lights_physical_pars_fragment,
        'reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );', /* glsl */`
        PhysicalMaterial kitOil = material; kitOil.roughness = max( material.roughness * 0.6, 0.0525 );
        reflectedLight.directSpecular += irradiance * mix(
          BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material ),
          BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, kitOil ), 0.2 );`));
      // Alpha carries the specular luminance. Written last, after fog, so it matches what is on screen.
      f = swap(f, '#include <dithering_fragment>', /* glsl */`#include <dithering_fragment>
        { float kFog = 0.0;
          #ifdef USE_FOG
            kFog = fogFactor;
          #endif
          gl_FragColor.a = 2.0 + dot( totalSpecular, ${LUMA} ) * ( 1.0 - kFog ); }`);
    }
    if (o.hair) {
      f = swap(f, '#include <common>', '#include <common>\nuniform float kitHairFrame;');
      f = swap(f, '#include <alphahash_fragment>', /* glsl */`
        #ifdef USE_ALPHAHASH
          // The built-in hash is fixed to the surface, so temporal AA cannot smooth it.
          // Screen noise stepped by the golden ratio averages out in a few frames.
          { float kn = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) + kitHairFrame * 0.61803399 );
            if ( diffuseColor.a < clamp( kn, 0.004, 1.0 ) ) discard; }
        #endif`);
    }
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => oldKey + key;
  m.needsUpdate = true;
  return m;
}
const PROBE_GLSL = /* glsl */`
uniform highp sampler3D kitProbes; uniform vec3 kitProbeMin, kitProbeSize, kitProbeCount; uniform float kitProbeGain;
vec3 kitProbeIrradiance( vec3 p, vec3 N ){
  vec3 cell = kitProbeSize / ( kitProbeCount - 1.0 );
  vec3 g = clamp( ( p + N * 0.25 * min( cell.x, min( cell.y, cell.z ) ) - kitProbeMin ) / kitProbeSize, 0.0, 1.0 );
  vec3 t = g * ( kitProbeCount - 1.0 ) + 0.5;                 // stays on texel centres, so colour slabs never mix
  vec2 xy = t.xy / kitProbeCount.xy; float n = kitProbeCount.z; vec4 b = vec4( 1.0, N );
  return max( vec3( dot( texture( kitProbes, vec3( xy, t.z / ( 3.0 * n ) ) ), b ),
                    dot( texture( kitProbes, vec3( xy, ( t.z + n ) / ( 3.0 * n ) ) ), b ),
                    dot( texture( kitProbes, vec3( xy, ( t.z + 2.0 * n ) / ( 3.0 * n ) ) ), b ) ), 0.0 ) * kitProbeGain;
}
`;
const BOX_GLSL = /* glsl */`
uniform vec3 kitBoxMin, kitBoxMax, kitBoxCentre;
vec3 kitBoxProject( vec3 R, vec3 p ){
  vec3 d = mix( R, vec3( 1e-5 ), vec3( equal( R, vec3( 0.0 ) ) ) );
  vec3 t = max( ( kitBoxMin - p ) / d, ( kitBoxMax - p ) / d );
  return normalize( p + d * min( min( t.x, t.y ), t.z ) - kitBoxCentre );
}
`;
const SHADOW_GLSL = /* glsl */`
uniform highp sampler2D kitShadow; uniform mat4 kitShadowMatrix;
uniform float kitShadowTexel, kitShadowRange, kitSunRadius, kitShadowSpin;
float kitIGN( vec2 p ){ return fract( 52.9829189 * fract( dot( p, vec2( 0.06711056, 0.00583715 ) ) ) ); }
vec2 kitSpiral( int i, float n, float a ){ float r = sqrt( ( float( i ) + 0.5 ) / n ), t = float( i ) * 2.39996323 + a; return r * vec2( cos( t ), sin( t ) ); }
float kitPrivateShadow( vec3 p, vec3 N, vec3 L ){
  float slope = sqrt( max( 1.0 - dot( N, L ) * dot( N, L ), 0.0 ) );
  vec4 c = kitShadowMatrix * vec4( p + N * kitShadowTexel * ( 1.0 + 2.0 * slope ), 1.0 );
  if ( any( lessThan( c.xyz, vec3( 0.0 ) ) ) || any( greaterThan( c.xyz, vec3( 1.0 ) ) ) ) return 1.0;
  float a = kitIGN( gl_FragCoord.xy + kitShadowSpin * 5.588238 ) * 6.2831853;
  float width = kitShadowTexel * float( textureSize( kitShadow, 0 ).x );   // map width in metres
  float sum = 0.0, hits = 0.0;
  for ( int i = 0; i < 8; i ++ ) {                                          // how far away is the blocker?
    float d = texture( kitShadow, c.xy + kitSpiral( i, 8.0, a ) * 0.03 / width ).r;
    if ( d < c.z ) { sum += d; hits += 1.0; }
  }
  if ( hits < 0.5 ) return 1.0;
  float gap = ( c.z - sum / hits ) * kitShadowRange;                        // metres
  float radius = clamp( gap * kitSunRadius, kitShadowTexel * 1.2, 0.03 ) / width, lit = 0.0;
  float bias = kitShadowTexel * 0.5 / kitShadowRange;
  for ( int i = 0; i < 14; i ++ ) lit += step( c.z - bias, texture( kitShadow, c.xy + kitSpiral( i, 14.0, a ) * radius ).r );
  return lit / 14.0;
}
float kitDepthInside( vec3 p, vec3 N ){                                     // metres of body between here and the sun side
  vec4 c = kitShadowMatrix * vec4( p - N * 0.001, 1.0 );
  float s = 0.0, a = kitIGN( gl_FragCoord.xy ) * 6.2831853;
  for ( int i = 0; i < 4; i ++ ) s += texture( kitShadow, c.xy + kitSpiral( i, 4.0, a ) * 2.0 / vec2( textureSize( kitShadow, 0 ) ) ).r;
  return max( ( c.z - s * 0.25 ) * kitShadowRange, 0.0 );
}
`;

/* ---------- 4. skin scattering ---------- */
export class SkinScatter {
  /** Set to the sun colour divided by its own luminance, or orange suns stain the skin. */
  readonly specTint = new THREE.Color(1, 1, 1);
  /** 1 is the full physical width. */
  strength = 1;
  private a: THREE.WebGLRenderTarget; private mat: THREE.ShaderMaterial;
  constructor(w: number, h: number) {
    this.a = hdrTarget(w, h, THREE.NearestFilter);
    this.mat = fsMaterial(/* glsl */`
      varying vec2 vUv; uniform sampler2D tColor; uniform highp sampler2D tDepth, tAlbedo;
      uniform vec2 uAxis, uClip; uniform float uHasAlbedo; uniform vec3 uTint; uniform float uPx, uStrength, uShine;
      float linZ( vec2 u ){ float d = texture2D( tDepth, u ).r * 2.0 - 1.0; return 2.0 * uClip.x * uClip.y / ( uClip.y + uClip.x - d * ( uClip.y - uClip.x ) ); }
      float alb( vec2 u ){ return texture2D( tAlbedo, u ).b; }
      void main(){
        vec4 c = texture2D( tColor, vUv ); gl_FragColor = c;
        float here = alb( vUv ); if ( here < 0.01 ) return;
        float z = linZ( vUv ), px = uPx / z * 0.001 * uStrength;            // pixels per millimetre
        if ( px < 0.15 ) return;
        vec3 sigma = vec3( 2.6, 1.1, 0.6 ), spec = max( c.rgb - here * uTint * uShine, 0.0 );
        vec3 sum = ( c.rgb - spec ) / here, w = vec3( 1.0 );  // blur the light, not the painted colour
        for ( int i = - 6; i <= 6; i ++ ) {
          if ( i == 0 ) continue;
          float mm = float( i ) * 1.2; vec2 q = vUv + uAxis * mm * px;
          vec4 s = texture2D( tColor, q ); float sa = alb( q ); if ( sa < 0.01 ) continue;
          float dz = ( linZ( q ) - z ) * 1000.0;
          vec3 k = exp( - ( mm * mm + dz * dz ) / ( 2.0 * sigma * sigma ) );
          sum += min( s.rgb, sa * uTint * uShine ) / sa * k; w += k;
        }
        gl_FragColor = vec4( sum / w * here + spec, c.a );
      }`, { tColor: { value: null }, tDepth: { value: null }, uAxis: { value: new THREE.Vector2() }, uClip: { value: new THREE.Vector2() },
      uTint: { value: this.specTint }, uPx: { value: 1 }, uStrength: { value: 1 }, tAlbedo: { value: null }, uHasAlbedo: { value: 0 }, uShine: { value: 2.2 } });
  }
  setSunColor(c: THREE.Color) { const l = c.r * .2126 + c.g * .7152 + c.b * .0722; this.specTint.copy(c).multiplyScalar(1 / Math.max(l, 1e-4)); }
  setSize(w: number, h: number) { this.a.setSize(w, h); }
  /** 'brightest the light on skin can be before it counts as shine': keeps highlights crisp without a separate buffer */
  set shine(v: number) { this.mat.uniforms.uShine.value = v; }
  /** Reads source, writes output (they must differ). velocity: the VelocityPass texture, whose blue channel keeps brows and stubble sharp. */
  render(r: R, source: THREE.WebGLRenderTarget, depth: THREE.Texture, cam: THREE.PerspectiveCamera, output: THREE.WebGLRenderTarget, velocity?: THREE.Texture) {
    const u = this.mat.uniforms, w = source.width, h = source.height;
    u.tDepth.value = depth; u.uClip.value.set(cam.near, cam.far); u.uStrength.value = this.strength; u.tAlbedo.value = velocity ?? null; u.uHasAlbedo.value = velocity ? 1 : 0; u.uPx.value = 0.5 * h * cam.projectionMatrix.elements[5];
    u.tColor.value = source.texture; u.uAxis.value.set(1 / w, 0); fs.draw(r, this.mat, this.a);
    u.tColor.value = this.a.texture; u.uAxis.value.set(0, 1 / h); fs.draw(r, this.mat, output);
  }
}

/* ---------- 5. velocity ---------- */
const shown = (o: THREE.Object3D | null) => { while (o) { if (!o.visible) return false; o = o.parent; } return true; };
export class VelocityPass {
  /** set by the game when a fighter is near enough for skin to show */
  close = false;
  readonly target: THREE.WebGLRenderTarget;
  private prevVP = new THREE.Matrix4(); private curVP = new THREE.Matrix4(); private first = true;
  private cameraMat: THREE.ShaderMaterial;
  private items = new Map<THREE.Mesh, { mat: THREE.ShaderMaterial; prevWorld: THREE.Matrix4; prevBones?: THREE.DataTexture }>();
  private scene = new THREE.Scene();
  constructor(w: number, h: number) {
    this.target = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.scene.matrixWorldAutoUpdate = false;
    this.cameraMat = fsMaterial(/* glsl */`varying vec2 vUv; uniform highp sampler2D tDepth; uniform mat4 uInv, uPrev; uniform vec2 uJitter;
      void main(){ vec4 p = uInv * vec4( ( vUv - uJitter ) * 2.0 - 1.0, texture2D( tDepth, vUv ).r * 2.0 - 1.0, 1.0 );
        vec4 q = uPrev * vec4( p.xyz / p.w, 1.0 ); gl_FragColor = vec4( ( vUv - uJitter ) - ( q.xy / q.w * 0.5 + 0.5 ), 0.0, 1.0 ); }`,
      { tDepth: { value: null }, uInv: { value: new THREE.Matrix4() }, uPrev: { value: this.prevVP }, uJitter: { value: new THREE.Vector2() } });
  }
  /** Pass skinMap for skin meshes. Register fighters, weapons, doors and other moving meshes once. Any vertex deformation the visible shader adds must be added here too. */
  track(mesh: THREE.Mesh, skinMap?: THREE.Texture, metalMap?: THREE.Texture) {
    const sk = (mesh as THREE.SkinnedMesh).isSkinnedMesh ? (mesh as THREE.SkinnedMesh) : null;
    const mat = new THREE.ShaderMaterial({
      uniforms: { uPrevWorld: { value: new THREE.Matrix4() }, uCurVP: { value: this.curVP }, uPrevVP: { value: this.prevVP }, uPrevBones: { value: null }, tDepth: { value: null }, tSkin: { value: skinMap ?? null }, tRm: { value: metalMap ?? null } },
      defines: skinMap ? { KIT_SKIN: '' } : {}, side: THREE.DoubleSide, blending: THREE.NoBlending, toneMapped: false,
      vertexShader: /* glsl */`
        #include <common>
        #include <skinning_pars_vertex>
        uniform mat4 uPrevWorld, uCurVP, uPrevVP; varying vec4 vCur, vPrev; varying vec2 vSkinUv;
        #ifdef USE_SKINNING
          uniform highp sampler2D uPrevBones;
          mat4 prevBone( float i ){ int s = textureSize( uPrevBones, 0 ).x, j = int( i ) * 4, x = j % s, y = j / s;
            return mat4( texelFetch( uPrevBones, ivec2( x, y ), 0 ), texelFetch( uPrevBones, ivec2( x + 1, y ), 0 ), texelFetch( uPrevBones, ivec2( x + 2, y ), 0 ), texelFetch( uPrevBones, ivec2( x + 3, y ), 0 ) ); }
        #endif
        void main(){
          vec3 transformed = position; vec4 old = vec4( position, 1.0 ); vSkinUv = uv;
          #include <skinbase_vertex>
          #include <skinning_vertex>
          #ifdef USE_SKINNING
            vec4 b = bindMatrix * vec4( position, 1.0 );
            old = bindMatrixInverse * ( prevBone( skinIndex.x ) * b * skinWeight.x + prevBone( skinIndex.y ) * b * skinWeight.y + prevBone( skinIndex.z ) * b * skinWeight.z + prevBone( skinIndex.w ) * b * skinWeight.w );
          #endif
          vCur = uCurVP * modelMatrix * vec4( transformed, 1.0 ); vPrev = uPrevVP * uPrevWorld * vec4( old.xyz, 1.0 );
          gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4( transformed, 1.0 );
        }`,
      fragmentShader: /* glsl */`uniform highp sampler2D tDepth; varying vec4 vCur, vPrev; varying vec2 vSkinUv; uniform sampler2D tSkin, tRm;
        void main(){ if ( gl_FragCoord.z > texelFetch( tDepth, ivec2( gl_FragCoord.xy ), 0 ).r + 2e-6 ) discard;
          float a = 0.0;
          #ifdef KIT_SKIN
            vec3 k = texture2D( tSkin, vSkinUv ).rgb; float m = smoothstep( .09, .24, k.r - k.b ) * smoothstep( .10, .26, k.r ) * smoothstep( .40, .10, texture2D( tRm, vSkinUv ).b );
            a = m > 0.35 ? max( dot( k, ${LUMA} ), 0.02 ) : 0.0;   // skin colour brightness where there is skin, for SkinScatter. Adapted: the figure is one mesh, so skin is told by colour and by not being metal
          #endif
          gl_FragColor = vec4( ( vCur.xy / vCur.w - vPrev.xy / vPrev.w ) * 0.5, a, 1.0 ); }`,
    });
    const it: any = { mat, prevWorld: mat.uniforms.uPrevWorld.value };
    it.prevWorld.copy(mesh.matrixWorld);
    if (sk) {
      if (!sk.skeleton.boneTexture) sk.skeleton.computeBoneTexture();
      const t = sk.skeleton.boneTexture!, d = new THREE.DataTexture(new Float32Array(sk.skeleton.boneMatrices!), t.image.width, t.image.height, THREE.RGBAFormat, THREE.FloatType);
      d.needsUpdate = true; it.prevBones = d; mat.uniforms.uPrevBones.value = d;
    }
    this.items.set(mesh, it);
  }
  untrack(mesh: THREE.Mesh) { const it = this.items.get(mesh); if (it) { it.mat.dispose(); it.prevBones?.dispose(); this.items.delete(mesh); } }
  clear() { for (const m of [...this.items.keys()]) this.untrack(m); }
  has(mesh: THREE.Mesh) { return this.items.has(mesh); }
  setSize(w: number, h: number) { this.target.setSize(w, h); }
  /** Call AFTER the main picture. cam must still hold its jittered projection; cleanProjection is the unjittered one. */
  render(r: R, cam: THREE.PerspectiveCamera, cleanProjection: THREE.Matrix4, jitterUv: THREE.Vector2, depth: THREE.Texture) {
    this.curVP.multiplyMatrices(cleanProjection, cam.matrixWorldInverse);
    if (this.first) { this.prevVP.copy(this.curVP); this.first = false; }
    const u = this.cameraMat.uniforms; u.tDepth.value = depth; u.uInv.value.copy(this.curVP).invert(); u.uJitter.value.copy(jitterUv);
    fs.draw(r, this.cameraMat, this.target);
    const t = r.getRenderTarget(), a = r.autoClear; r.autoClear = false; r.setRenderTarget(this.target); r.clearDepth();
    const put: [THREE.Mesh, THREE.Material | THREE.Material[]][] = [];   // all in one go: starting a picture for each piece costs more than the piece
    for (const [mesh, it] of this.items) {
      if (!mesh.visible || !shown(mesh)) continue;
      it.mat.uniforms.tDepth.value = depth; put.push([mesh, mesh.material]); mesh.material = it.mat;
    }
    const all = new Set(put.map(q => q[0])), kids = put.map(q => q[0].children);
    for (const [mesh] of put) if (mesh.children.length) mesh.children = [];   // a piece hung on another is in the list itself
    (this.scene as any).children = [...all]; r.render(this.scene, cam); (this.scene as any).children = [];
    put.forEach(([mesh, old], i) => { mesh.material = old; mesh.children = kids[i]; });
    r.setRenderTarget(t); r.autoClear = a;
  }
  /** Call once at the end of every DISPLAYED frame, after everything has been drawn. */
  endFrame() {
    this.prevVP.copy(this.curVP);
    for (const [mesh, it] of this.items) {
      it.prevWorld.copy(mesh.matrixWorld);
      if (it.prevBones) { (it.prevBones.image.data as Float32Array).set((mesh as THREE.SkinnedMesh).skeleton.boneMatrices!); it.prevBones.needsUpdate = true; }
    }
  }
}

/* ---------- 6. temporal anti-aliasing ---------- */
const halton = (i: number, b: number) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
export class TemporalAA {
  /** Set true on hard cuts, resize, sky change, teleport and quality change. Clears itself. */
  reset = true;
  /** Share of the new frame when still, share when moving, and the speed in pixels at which the second applies. */
  readonly blend = new THREE.Vector3(0.1, 0.35, 2);
  readonly jitterUv = new THREE.Vector2();
  readonly cleanProjection = new THREE.Matrix4();
  private n = 0; private a: THREE.WebGLRenderTarget; private b: THREE.WebGLRenderTarget; private mat: THREE.ShaderMaterial;
  constructor(private w: number, private h: number) {
    this.a = hdrTarget(w, h); this.b = hdrTarget(w, h);
    this.mat = fsMaterial(/* glsl */`
      varying vec2 vUv; uniform sampler2D tNow, tOld; uniform highp sampler2D tVel, tDepth; uniform vec2 uTexel; uniform vec3 uBlend; uniform float uReset;
      vec3 enc( vec3 c ){ c = max( c, 0.0 ); c /= 1.0 + max( c.r, max( c.g, c.b ) ); return vec3( dot( c, vec3( .25, .5, .25 ) ), dot( c, vec3( .5, 0., -.5 ) ), dot( c, vec3( -.25, .5, -.25 ) ) ); }
      vec3 dec( vec3 y ){ vec3 c = max( vec3( y.x + y.y - y.z, y.x + y.z, y.x - y.y - y.z ), 0.0 ); return c / max( 1.0 - max( c.r, max( c.g, c.b ) ), 1e-3 ); }
      vec3 catmull( vec2 uv ){                                              // 5 taps: keeps history sharp while moving
        vec2 p = uv / uTexel, c = floor( p - 0.5 ) + 0.5, f = p - c;
        vec2 w0 = f * ( -0.5 + f * ( 1.0 - 0.5 * f ) ), w1 = 1.0 + f * f * ( -2.5 + 1.5 * f ), w2 = f * ( 0.5 + f * ( 2.0 - 1.5 * f ) ), w3 = f * f * ( -0.5 + 0.5 * f );
        vec2 w12 = w1 + w2, t12 = ( c + w2 / w12 ) * uTexel, t0 = ( c - 1.0 ) * uTexel, t3 = ( c + 2.0 ) * uTexel;
        vec4 s = vec4( enc( texture2D( tOld, vec2( t12.x, t0.y ) ).rgb ), 1.0 ) * w12.x * w0.y + vec4( enc( texture2D( tOld, vec2( t0.x, t12.y ) ).rgb ), 1.0 ) * w0.x * w12.y
               + vec4( enc( texture2D( tOld, t12 ).rgb ), 1.0 ) * w12.x * w12.y + vec4( enc( texture2D( tOld, vec2( t3.x, t12.y ) ).rgb ), 1.0 ) * w3.x * w12.y + vec4( enc( texture2D( tOld, vec2( t12.x, t3.y ) ).rgb ), 1.0 ) * w12.x * w3.y;
        return s.rgb / s.a; }
      void main(){
        vec3 m1 = vec3( 0.0 ), m2 = vec3( 0.0 ), now = vec3( 0.0 ); float near = 2.0; vec2 nuv = vUv;
        for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) {
          vec2 q = vUv + vec2( x, y ) * uTexel; vec3 c = enc( texture2D( tNow, q ).rgb ); m1 += c; m2 += c * c; if ( x == 0 && y == 0 ) now = c;
          if ( ( ( x + y ) & 1 ) == 0 ) { float d = texture2D( tDepth, q ).r; if ( d < near ) { near = d; nuv = q; } } }   // corners and middle are enough to find the front edge
        vec2 v = texture2D( tVel, nuv ).xy, old = vUv - v;
        if ( uReset > 0.5 || any( lessThan( old, vec2( 0.0 ) ) ) || any( greaterThan( old, vec2( 1.0 ) ) ) ) { gl_FragColor = vec4( dec( now ), 1.0 ); return; }
        vec3 mean = m1 / 9.0, dev = sqrt( max( m2 / 9.0 - mean * mean, 0.0 ) ), h = catmull( old );
        vec3 off = h - mean, e = abs( off ) / max( dev * 1.25, vec3( 1e-4 ) ); float k = max( e.x, max( e.y, e.z ) ); if ( k > 1.0 ) h = mean + off / k;
        float speed = length( v / uTexel );
        gl_FragColor = vec4( dec( mix( h, now, mix( uBlend.x, uBlend.y, clamp( speed / uBlend.z, 0.0, 1.0 ) ) ) ), 1.0 );
      }`, { tNow: { value: null }, tOld: { value: null }, tVel: { value: null }, tDepth: { value: null }, uTexel: { value: new THREE.Vector2(1 / w, 1 / h) }, uReset: { value: 1 }, uBlend: { value: this.blend } });
  }
  setSize(w: number, h: number) { this.w = w; this.h = h; this.a.setSize(w, h); this.b.setSize(w, h); this.mat.uniforms.uTexel.value.set(1 / w, 1 / h); this.reset = true; }
  /** Before the main picture. Shadow and mirror cameras must never be jittered. */
  jitter(cam: THREE.PerspectiveCamera) {
    this.cleanProjection.copy(cam.projectionMatrix);
    const i = (this.n++ % 8) + 1; this.jitterUv.set((halton(i, 2) - .5) / this.w, (halton(i, 3) - .5) / this.h);
    const e = cam.projectionMatrix.elements; e[8] -= this.jitterUv.x * 2; e[9] -= this.jitterUv.y * 2;
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
  }
  unjitter(cam: THREE.PerspectiveCamera) { cam.projectionMatrix.copy(this.cleanProjection); cam.projectionMatrixInverse.copy(this.cleanProjection).invert(); }
  resolve(r: R, now: THREE.Texture, velocity: THREE.Texture, depth: THREE.Texture) {
    const u = this.mat.uniforms; u.tNow.value = now; u.tOld.value = this.a.texture; u.tVel.value = velocity; u.tDepth.value = depth; u.uReset.value = this.reset ? 1 : 0;
    fs.draw(r, this.mat, this.b); [this.a, this.b] = [this.b, this.a]; this.reset = false; return this.a;
  }
}

/* ---------- 7. GPU timing ---------- */
/** Only one TIME_ELAPSED query may run at once, so passes are timed one after another, never nested. Results arrive a few frames late. */
export class GpuTimer {
  readonly ms: Record<string, number[]> = {};
  private gl: WebGL2RenderingContext; private ext: any; private open: { name: string; q: WebGLQuery }[] = []; private live: WebGLQuery | null = null; private name = '';
  constructor(r: R) { this.gl = r.getContext() as WebGL2RenderingContext; this.ext = this.gl.getExtension('EXT_disjoint_timer_query_webgl2'); }
  get supported() { return !!this.ext; }
  begin(name: string) { if (!this.ext) return; if (this.live) throw new Error('GpuTimer: passes cannot nest'); this.live = this.gl.createQuery(); this.name = name; this.gl.beginQuery(this.ext.TIME_ELAPSED_EXT, this.live!); }
  end() { if (!this.ext || !this.live) return; this.gl.endQuery(this.ext.TIME_ELAPSED_EXT); this.open.push({ name: this.name, q: this.live }); this.live = null; }
  poll() {
    if (!this.ext) return; const bad = this.gl.getParameter(this.ext.GPU_DISJOINT_EXT);
    while (this.open.length && this.gl.getQueryParameter(this.open[0].q, this.gl.QUERY_RESULT_AVAILABLE)) {
      const { name, q } = this.open.shift()!; if (!bad) (this.ms[name] ??= []).push(this.gl.getQueryParameter(q, this.gl.QUERY_RESULT) / 1e6); this.gl.deleteQuery(q);
    }
  }
}