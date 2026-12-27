// The surface of the ship's materials on the three.js pages (build.json skin): blankets, foils, plates, cloth and heat-tinted metal, drawn by
// the GLSL the Godot scenes include (godot/shaders/ship_skin.gdshaderinc) from one small repeating tile. The materials are patched in place
// and keep their colour, roughness and metalness; one shader program serves every family. Presentation only: no geometry, pick or fact changes.

const NAME = /^Runtime_WF_MAT_(.+)_\d+(?:_trim)?$/;
const GRAIN_PX = 256;

export async function loadSkin(THREE, block, from = '') {
  if (!block) return null;
  const [glsl, grain] = await Promise.all([
    fetch(from + block.glsl_file).then(r => (r.ok ? r.text() : null)),
    new THREE.TextureLoader().loadAsync(from + block.grain_file),
  ]).catch(() => []);
  if (!glsl || !grain) return null;
  grain.wrapS = grain.wrapT = THREE.RepeatWrapping;
  grain.minFilter = THREE.LinearMipmapNearestFilter;
  grain.flipY = false;
  return { ...block, glsl, grain };
}

export function patchSkins(model, skin) {
  if (!skin) return 0;
  const done = new Set();
  model.traverse(o => {
    if (!o.isMesh) return;
    for (const m of [].concat(o.material)) {
      const family = skin.materials[NAME.exec(m.name || '')?.[1]];
      if (!family || done.has(m) || !m.isMeshStandardMaterial || m.userData.fractalShield) continue;
      done.add(m);
      wear(m, family, skin);
    }
  });
  return done.size;
}

function wear(material, family, { families, glsl, grain }) {
  const names = Object.keys(families[family]);
  material.userData.skin = family;
  material.customProgramCacheKey = () => 'wf-ship-skin';
  material.onBeforeCompile = shader => {
    shader.uniforms.sk_grain = { value: grain };
    for (const name of names) shader.uniforms[`sk_${name}`] = { value: families[family][name] };
    shader.vertexShader = 'varying vec3 vSkinPlace;\nvarying vec3 vSkinNormal;\n' + shader.vertexShader.replace('#include <fog_vertex>', `#include <fog_vertex>
  vec4 skinPlace = vec4(transformed, 1.0);
  vec3 skinNormal = objectNormal;
  #ifdef USE_BATCHING
    skinPlace = batchingMatrix * skinPlace;
  #endif
  vSkinPlace = (modelMatrix * skinPlace).xyz;
  vSkinNormal = mat3(modelMatrix) * skinNormal;`);
    shader.fragmentShader = `varying vec3 vSkinPlace;
varying vec3 vSkinNormal;
uniform highp sampler2D sk_grain;
${names.map(name => `uniform float sk_${name};`).join('\n')}
#define SK_GRAIN(u, v, footprint) (2.0 * textureLod(sk_grain, vec2(u, v), log2(max((footprint) * ${GRAIN_PX}.0, 1.0))).rgb - 1.0)
${glsl}
${shader.fragmentShader
    .replace('#include <color_fragment>', `#include <color_fragment>
  vec3 skinTint;
  float skinRougher;
  vec3 skinLean;
  vec3 skinFacing = normalize(vSkinNormal) * (gl_FrontFacing ? 1.0 : -1.0);
  float skinFootprint = max(max(length(dFdx(vSkinPlace)), length(dFdy(vSkinPlace))), 1e-5);
  sk_skin(vSkinPlace, skinFacing, skinFootprint, skinTint, skinRougher, skinLean);
  diffuseColor.rgb *= skinTint;`)
    .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
  roughnessFactor = clamp(roughnessFactor + skinRougher, 0.05, 1.0);`)
    .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
  normal = normalize(normal + mat3(viewMatrix) * skinLean);`)}`;
  };
  material.needsUpdate = true;
}
