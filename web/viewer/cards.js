// Painted lettering (src/wayfarer/export/ship3d_surface.py): flat pieces whose texture holds the distance to the letter's edge in alpha. Without this
// file they show as cut-out letters; with it their edge stays one pixel soft at every distance, and a click between two strokes goes to the
// panel behind. They lie on opaque plates, so they are drawn before every other transparent surface.
const NEARER_SHARE = 0.0004, MIP_SHARPNESS = 0.25, DISTANCE_RANGE_TEXELS = 16;
export const CARD_ORDER = -10;
export const isCard = material => !!material?.userData.card;

const tints = new Map();
/** The card with its letters in the colour of the viewer's selection. */
export function tintedCard(card, { color, emissive }) {
  if (!tints.has(card)) {
    const tint = Object.assign(card.clone(), { onBeforeCompile: softenEdge, customProgramCacheKey: card.customProgramCacheKey });
    tint.color.copy(color);
    tint.emissive.copy(emissive);
    tints.set(card, tint);
  }
  return tints.get(card);
}

function softenEdge(shader) {
  shader.vertexShader = shader.vertexShader.replace('#include <project_vertex>',
    `#include <project_vertex>\n  gl_Position = projectionMatrix * vec4(mvPosition.xyz * (1.0 - ${NEARER_SHARE}), 1.0);`);
  shader.fragmentShader = shader.fragmentShader.replace('#include <map_fragment>', `
  vec2 atPixel = vMapUv * vec2(textureSize(map, 0));
  float texelsPerPixel = max(length(dFdx(atPixel)), length(dFdy(atPixel)));
  float edgeDistance = textureLod(map, vMapUv, log2(max(texelsPerPixel * ${MIP_SHARPNESS}, 1.0))).a - 0.5;
  diffuseColor.a *= clamp(edgeDistance * ${DISTANCE_RANGE_TEXELS.toFixed(1)} / max(texelsPerPixel, 1e-6) + 0.5, 0.0, 1.0);`);
}

function alphaOf(image) {
  const canvas = document.createElement('canvas');
  Object.assign(canvas, { width: image.width, height: image.height });
  const pen = canvas.getContext('2d', { willReadFrequently: true });
  pen.drawImage(image, 0, 0);
  const { data, width, height } = pen.getImageData(0, 0, image.width, image.height);
  return ({ x, y }) => data[(Math.min(height - 1, Math.floor(y * height)) * width + Math.min(width - 1, Math.floor(x * width))) * 4 + 3];
}

export function dressCards(model, THREE) {
  const alphas = new Map();
  model.traverse(mesh => {
    if (!mesh.isMesh || !/_card$/.test(mesh.material.name)) return;
    const { material } = mesh;
    if (!alphas.has(material)) {
      alphas.set(material, alphaOf(material.map.image));
      Object.assign(material, { transparent: true, depthWrite: false, alphaTest: 0, onBeforeCompile: softenEdge, customProgramCacheKey: () => 'wf-card' });
      material.userData.card = true;
    }
    mesh.raycast = function (ray, hits) {
      const onQuad = [];
      THREE.Mesh.prototype.raycast.call(this, ray, onQuad);
      hits.push(...onQuad.filter(hit => alphas.get(material)(hit.uv) >= 128));
    };
  });
}
