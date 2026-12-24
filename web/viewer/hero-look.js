// The hero look's light for the three.js pages (build.json hero, from data/wayfarer_3d.toml [look.hero]): key light, fill light, starry
// background, soft surround and tone mapping, the same record and sky text the Godot scenes use (hero_look.gd).

const DIRECTION_VERTEX = `
varying vec3 vDirection;
void main() { vDirection = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const BEHIND_EVERYTHING_VERTEX = `
varying vec3 vDirection;
void main() { vDirection = position; gl_Position = (projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0)).xyww; }`;

const SURROUND_AS_IN_GODOT = 0.7;      // measured on the comparison sheet (tools/hero_sheet.py): the same surround lights foil brighter here
export const HERO_SKY = 'hero-sky';

export function applyHeroLook(THREE, renderer, scene, hero) {
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = hero.exposure;
  scene.add(
    directionalLight(THREE, hero.sun_runtime, hero.sun_color, hero.sun_energy),
    directionalLight(THREE, hero.fill_runtime, hero.fill_color, hero.fill_energy),
  );
  const surround = new THREE.Scene();
  surround.add(skyMesh(THREE, hero, DIRECTION_VERTEX, 'gl_FragColor = vec4(hero_surround(d, sun, fill, fillColor, surroundEnergy), 1.0);'));
  const generator = new THREE.PMREMGenerator(renderer);
  scene.environment = generator.fromScene(surround).texture;
  scene.environmentIntensity = SURROUND_AS_IN_GODOT;
  generator.dispose();
  scene.add(starrySky(THREE, hero));
}

function directionalLight(THREE, towardLight, linearColor, energy) {
  const light = new THREE.DirectionalLight(new THREE.Color().setRGB(...linearColor), energy * Math.PI);
  light.position.fromArray(towardLight);
  return light;
}

function starrySky(THREE, hero) {
  const sky = skyMesh(THREE, hero, BEHIND_EVERYTHING_VERTEX, `gl_FragColor = vec4(background + hero_stars(d, starCells, starRadius, starEnergy), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>`);
  sky.name = HERO_SKY;
  sky.material.depthTest = false;
  sky.frustumCulled = false;
  sky.renderOrder = -1000;
  sky.raycast = () => {};
  return sky;
}

function skyMesh(THREE, hero, vertexShader, output) {
  const vector = (a) => ({ value: new THREE.Vector3(...a) });
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, vertexShader,
    uniforms: {
      sun: vector(hero.sun_runtime), fill: vector(hero.fill_runtime), fillColor: vector(hero.fill_color), background: vector(hero.background),
      surroundEnergy: { value: hero.sky_energy }, starCells: { value: hero.star_cells },
      starRadius: { value: hero.star_radius_rad }, starEnergy: { value: hero.star_energy },
    },
    fragmentShader: `${hero.sky_glsl}
varying vec3 vDirection;
uniform vec3 sun, fill, fillColor, background;
uniform float surroundEnergy, starCells, starRadius, starEnergy;
void main() {
  vec3 d = normalize(vDirection);
  ${output}
}`,
  });
  return new THREE.Mesh(new THREE.SphereGeometry(10, 48, 24), material);
}
