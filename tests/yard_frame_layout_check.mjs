import { copyFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const folder = mkdtempSync(join(tmpdir(), 'yard-frame-'));
const copy = join(folder, 'yard-frame.mjs');
copyFileSync(fileURLToPath(new URL('../web/engineering/yard-frame.js', import.meta.url)), copy);
const { yardFrameLayout, yardFraming } = await import(pathToFileURL(copy));
rmSync(folder, { recursive: true });

const SAMPLES = {
  wayfarer: { bounds: { min: [-200, -45.1, -45.1], max: [190, 45.1, 45.1] }, brow: { min: [171.4, -45, -45], max: [180.1, 45, 45] },
    focus: { min: [175.4, 8.5, -27.7], max: [177.4, 31.3, -6.5] } },
  tender: { bounds: { min: [-30, -8, -11], max: [34, 12, 11] } },
};
const PHONE = { fov_deg: 35, aspect: 390 / 844 };
const FULL_ARM_REACH = 1;

const subtract = (a, b) => a.map((v, i) => v - b[i]);
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const boxGap = (p, { min, max }) => Math.hypot(...p.map((v, i) => Math.max(min[i] - v, 0, v - max[i])));
function segmentBoxGap(from, to, box) {
  let low = 0, high = 1;
  for (let i = 0; i < 60; i++) {
    const a = low + (high - low) / 3, b = high - (high - low) / 3;
    if (boxGap(mix(from, to, a), box) <= boxGap(mix(from, to, b), box)) high = b; else low = a;
  }
  return Math.min(boxGap(from, box), boxGap(to, box), boxGap(mix(from, to, (low + high) / 2), box));
}
function segmentGap(p1, q1, p2, q2) {
  const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0), clamp = v => Math.min(1, Math.max(0, v));
  const d1 = subtract(q1, p1), d2 = subtract(q2, p2), r = subtract(p1, p2);
  const a = dot(d1, d1), e = dot(d2, d2), f = dot(d2, r), c = dot(d1, r), b = dot(d1, d2), denominator = a * e - b * b;
  let s = denominator > 1e-9 ? clamp((b * f - c * e) / denominator) : 0;
  let t = (b * s + f) / e;
  if (t < 0 || t > 1) { t = clamp(t); s = clamp((b * t - c) / a); }
  return Math.hypot(...subtract(mix(p1, q1, s), mix(p2, q2, t)));
}
const boxesGap = (a, b) => Math.hypot(...[0, 1, 2].map(i => Math.max(a.min[i] - b.max[i], 0, b.min[i] - a.max[i])));
const asBox = ({ center, size }) => ({ min: center.map((v, i) => v - size[i] / 2), max: center.map((v, i) => v + size[i] / 2) });

const report = {};
for (const [name, ship] of Object.entries(SAMPLES)) {
  const layout = yardFrameLayout(ship);
  const { gallery } = layout;
  const hullAxis = [-1, 1].map(side => [gallery.center[0] + side * (gallery.length_m / 2 - gallery.radius_m), gallery.center[1], gallery.center[2]]);
  const gaps_m = {
    structure: Math.min(...layout.structure.map(s => segmentBoxGap(s.from, s.to, ship.bounds) - s.radius_m)),
    decks: Math.min(...layout.decks.map(d => boxesGap(asBox(d), ship.bounds))),
    arms: Math.min(...layout.arms.map(a => boxGap(a.root.map((v, i) => v + a.inward[i] * a.reach_m * FULL_ARM_REACH), ship.bounds))),
    gallery: segmentBoxGap(...hullAxis, ship.bounds) - gallery.radius_m,
    ports: Math.min(...layout.ports.map(p => boxGap(p.center, ship.bounds) - p.radius_m - p.tube_m)),
  };

  const { gallery: { position: galleryEye }, walkway, worksite } = layout.anchors.observation;
  const visitors = [walkway.position, galleryEye];
  const focusCorners = Array.from({ length: 8 }, (_, c) => [0, 1, 2].map(axis => (c >> axis & 1 ? layout.focus.max : layout.focus.min)[axis]));
  const browCentre = mix(layout.brow.min, layout.brow.max, 0.5);
  const browRadius = Math.min(layout.brow.max[1] - browCentre[1], layout.brow.max[2] - browCentre[2]);
  const browPoints = x => [[x, browCentre[1], browCentre[2]], ...[0.5, 0.97].flatMap(share => Array.from({ length: 24 }, (_, i) => {
    const angle = i / 24 * 2 * Math.PI;
    return [x, browCentre[1] + share * browRadius * Math.cos(angle), browCentre[2] + share * browRadius * Math.sin(angle)];
  }))];
  const hidden = (eye, points) => points.filter(p =>
    layout.structure.some(s => segmentGap(eye, p, s.from, s.to) < s.radius_m)
    || (eye !== galleryEye && segmentGap(eye, p, ...hullAxis) < gallery.radius_m)
    || layout.arms.some(a => segmentGap(eye, p, a.root, a.root.map((v, i) => v + a.inward[i] * a.reach_m)) < 0.3)).length;
  const behindDeck = (eye, points) => points.filter(p => layout.decks.some(d => segmentBoxGap(eye, p, asBox(d)) < 0.01)).length;
  const phone = yardFraming(layout, PHONE);
  const depth = Math.hypot(...subtract(phone.position, browCentre));
  const pixelsPerMetre = 844 / (2 * depth * Math.tan(PHONE.fov_deg * Math.PI / 360));
  report[name] = {
    clearance_m: layout.clearance_m, gaps_m,
    brow_points_hidden: {
      phone: hidden(phone.position, browPoints(layout.brow.max[0])),
      observation: Math.max(...visitors.map(eye => hidden(eye, browPoints(layout.brow.min[0])))),
    },
    followed_part_corners_hidden_from_worksite: hidden(worksite.position, focusCorners) + behindDeck(worksite.position, focusCorners),
    worksite_to_part_m: boxGap(worksite.position, layout.focus),
    visitor_gap_m: Math.min(...visitors.map(eye => boxGap(eye, ship.bounds))),
    phone_px: { brow_diameter: 2 * browRadius * pixelsPerMetre },
    struts: layout.structure.length,
    deterministic: JSON.stringify(layout) === JSON.stringify(yardFrameLayout(ship)),
  };
}
let rejects = false;
try { yardFrameLayout({ bounds: { min: [0, 0, 0], max: [1, NaN, 1] } }); } catch (error) { rejects = error instanceof RangeError; }
console.log(JSON.stringify({ ...report, rejects_unusable_bounds: rejects }, null, 1));
