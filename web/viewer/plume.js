// The exhaust plume as a glowing volume instead of a painted cone: each pixel marches a ray through the plume's own frame (engine axis = local x,
// the L4 exit at x = 0, exhaust toward -x) and adds up a bright core inside a soft halo that thins out along the way.
// A display, not a plasma simulation; its length and width are those of the exported FX_PLUME mesh, whose place a closed hull of the same profile takes.
import * as THREE from 'three';

const STEPS = { fine: 32, coarse: 18 };
const CORE = new THREE.Color(0.85, 0.92, 1.0);

const VERTEX = `
#include <common>
#include <logdepthbuf_pars_vertex>
varying vec3 vLocal;
varying vec3 vCamera;
void main() {
  vLocal = position;
  vCamera = (inverse(modelMatrix) * vec4(cameraPosition, 1.0)).xyz;
  gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.0);
  #include <logdepthbuf_vertex>
}`;

const FRAGMENT = `
#include <common>
#include <logdepthbuf_pars_fragment>
uniform vec3 halo; uniform vec3 core; uniform float level;
uniform float xFront; uniform float xEnd; uniform float rFront; uniform float rExit; uniform float rEnd;
varying vec3 vLocal;
varying vec3 vCamera;

float radiusAt(float x) {
  return x > 0.0 ? mix(rExit, rFront, x / xFront) : mix(rExit, rEnd, pow(x / xEnd, FLARE));
}
vec2 glow(vec3 p) {
  if (p.x > xFront || p.x < xEnd) return vec2(0.0);
  float r = length(p.yz) / radiusAt(p.x);
  if (r >= 1.0) return vec2(0.0);
  float along = max(p.x / xEnd, 0.0);
  float edge = (1.0 - r * r) * (1.0 - r * r);
  float fade = exp(-2.6 * along) * (1.0 - smoothstep(0.35, 1.0, along)) * smoothstep(xFront, 0.0, p.x);
  return vec2(edge * exp(-5.0 * r * r), exp(-70.0 * r * r) * exp(-2.2 * along)) * fade;
}
bool slab(vec3 o, vec3 d, out float near, out float far) {
  float a = dot(d.yz, d.yz), b = dot(o.yz, d.yz), c = dot(o.yz, o.yz) - rEnd * rEnd;
  float disc = b * b - a * c;
  if (disc <= 0.0) return false;
  float s = sqrt(disc);
  a = max(a, 1e-6);
  near = (-b - s) / a; far = (-b + s) / a;
  float dx = abs(d.x) < 1e-5 ? 1e-5 : d.x;
  float x0 = (xEnd - o.x) / dx, x1 = (xFront - o.x) / dx;
  near = max(near, min(x0, x1)); far = min(far, max(x0, x1));
  return far > max(near, 0.0);
}
void main() {
  #include <logdepthbuf_fragment>
  vec3 inside = vec3(vCamera);
  bool cameraInside = inside.x < xFront && inside.x > xEnd && length(inside.yz) < radiusAt(inside.x);
  if (gl_FrontFacing == cameraInside) discard;
  vec3 dir = normalize(vLocal - vCamera);
  float near, far;
  if (!slab(vCamera, dir, near, far)) discard;
  near = cameraInside ? 0.0 : max(length(vLocal - vCamera), 0.0);
  float ds = (far - near) / float(STEPS);
  if (ds <= 0.0) discard;
  float jitter = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  vec2 sum = vec2(0.0);
  for (int i = 0; i < STEPS; i++) sum += glow(vCamera + dir * (near + ds * (float(i) + jitter)));
  sum *= ds * level;
  vec3 light = 1.25 * halo * halo * (1.0 - exp(-0.11 * sum.x)) + core * (1.0 - exp(-0.55 * sum.y));
  gl_FragColor = vec4(light, 1.0);
  #include <colorspace_fragment>
}`;

const EXIT_OF_END = 0.42, FRONT_OF_END = 0.18, FLARE = 0.8;      // the exported profile's radii as shares of its end radius
function hull(xFront, xEnd, rEnd) {
  const points = [new THREE.Vector2(0, xEnd)];
  for (let i = 0; i <= 12; i++) {
    const along = 1 - i / 12;
    points.push(new THREE.Vector2(rEnd * (EXIT_OF_END + (1 - EXIT_OF_END) * along ** FLARE), xEnd * along));
  }
  points.push(new THREE.Vector2(rEnd * FRONT_OF_END, xFront), new THREE.Vector2(0, xFront));
  return new THREE.LatheGeometry(points, 40).rotateZ(-Math.PI / 2);
}

export function volumePlume(mesh, rgb) {
  mesh.geometry.computeBoundingBox();
  const { min, max } = mesh.geometry.boundingBox;
  const rEnd = Math.max(max.y, max.z);
  const steps = matchMedia('(pointer: coarse)').matches ? STEPS.coarse : STEPS.fine;
  const material = new THREE.ShaderMaterial({
    uniforms: { halo: { value: new THREE.Color(...rgb) }, core: { value: CORE }, level: { value: 0 },
                xFront: { value: max.x }, xEnd: { value: min.x }, rEnd: { value: rEnd }, rExit: { value: EXIT_OF_END * rEnd }, rFront: { value: FRONT_OF_END * rEnd } },
    defines: { STEPS: steps, FLARE },
    vertexShader: VERTEX, fragmentShader: FRAGMENT,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false,
  });
  material.forceSinglePass = true;
  mesh.geometry = hull(max.x, min.x, rEnd);
  return material;
}
