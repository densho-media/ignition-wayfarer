// The body in 3D: a chest lying on a burn couch, built from code (no downloaded model). ILLUSTRATIVE geometry: shapes and positions
// are drawn to read clearly, not measured from a person. What moves (closed lung, oxygen, breathing, heartbeat) is given by the
// caller from the human model; nothing here computes physiology. Reusable by every Burn Cascade chapter: layers, a slice plane,
// an exploded view and named camera views.
// Axes: the body lies on its back. +y is the front of the chest (toward the bow), -y the back (toward the engine), the head is at
// -z, the feet at +z, the body's left side is +x.
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const smooth = t => { t = clamp(t); return t * t * (3 - 2 * t); };
const LUNG = { x: 0.086, y: -0.008, z: -0.185, rx: 0.062, ry: 0.078, rz: 0.13 };

// a point of the unit ball -> a point of the lung (relative to the lung's centre): narrow apex, wide hollow base, flat inner face,
// and on the left lung the notch the heart sits in
export function lungWarp(sx, x, y, z) {
  const t = (z + 1) / 2, taper = 0.42 + 0.58 * Math.sin(Math.min(1, t * 1.3) * Math.PI / 2), medial = -sx * x;
  let X = x * LUNG.rx * taper; const Y = y * LUNG.ry * taper;
  if (medial > 0) { X *= 0.62; if (sx > 0 && y > -0.35) X *= 1 - 0.5 * smooth((t - 0.42) / 0.3); }
  const Z = z * LUNG.rz - 0.036 * (1 - Math.min(1, x * x + y * y)) * smooth((t - 0.72) / 0.28);
  return [X, Y, Z];
}

export function buildAnatomy(THREE, accentColor = '#8C83C5') {
  const A = { scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(38, 1, 0.05, 20), layers: {}, lungs: [], cut: new THREE.Plane(new THREE.Vector3(0, 0, 1), 10), tween: null };
  const sc = A.scene; sc.background = new THREE.Color('#070C13');
  sc.add(new THREE.HemisphereLight('#D5E2F2', '#18202A', 1.25));
  const key = new THREE.DirectionalLight('#FFFFFF', 1.9); key.position.set(0.7, 1.6, -0.5); sc.add(key);
  const rim = new THREE.DirectionalLight('#7FB6FF', 0.9); rim.position.set(-0.8, 0.3, 0.9); sc.add(rim);
  const grp = n => { const g = new THREE.Group(); sc.add(g); A.layers[n] = g; return g; };
  const skin = grp('skin'), bone = grp('bone'), lung = grp('lung'), heart = grp('heart'), flow = grp('flow'), modG = grp('mod');
  const planes = [A.cut];
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0.02, clippingPlanes: planes, ...o });
  // the x-ray look: a surface is faint where you look straight through it and bright at its edge
  A.xray = [];
  const xray = (color, base, rimK, pow = 2.2, vertexColors = false) => {
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, vertexColors,
      uniforms: { uColor: { value: new THREE.Color(color) }, uBase: { value: base }, uRim: { value: rimK }, uPow: { value: pow }, uCut: { value: -10 }, uFade: { value: 1 } },
      vertexShader: `varying vec3 vN; varying vec3 vV; varying vec3 vC; varying float vZ;
        void main() { vec4 w = modelMatrix * vec4(position, 1.0); vZ = w.z; vec4 mv = viewMatrix * w; vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz);
          #ifdef USE_COLOR
          vC = color;
          #else
          vC = vec3(1.0);
          #endif
          gl_Position = projectionMatrix * mv; }`,
      fragmentShader: `uniform vec3 uColor; uniform float uBase; uniform float uRim; uniform float uPow; uniform float uCut; uniform float uFade; varying vec3 vN; varying vec3 vV; varying vec3 vC; varying float vZ;
        void main() { if (vZ < uCut) discard; float f = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), uPow);
          gl_FragColor = vec4(uColor * vC * (0.75 + 0.6 * f), (uBase + uRim * f) * uFade); }` });
    A.xray.push(m); return m;
  };
  const tubeOf = (pts, r, m, seg = 40, rad = 8) => new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))), seg, r, rad), m);
  const stick = (a, b, r0, r1, m, rad = 6) => {
    const P = new THREE.Vector3(...a), Q = new THREE.Vector3(...b), d = Q.clone().sub(P), o = new THREE.Mesh(new THREE.CylinderGeometry(r1, r0, d.length(), rad, 1), m);
    o.position.copy(P).addScaledVector(d, 0.5); o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); return o;
  };
  const blob = (seg, warp, m) => {                                  // a sphere pushed into shape
    const g = new THREE.SphereGeometry(1, seg, Math.round(seg * 0.7)), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const q = warp(p.getX(i), p.getY(i), p.getZ(i)); p.setXYZ(i, q[0], q[1], q[2]); }
    g.computeVertexNormals(); return new THREE.Mesh(g, m);
  };

  // ---- body: a lofted torso, head, upper arms, thighs ----
  const skinM = xray('#9DB7D6', 0.035, 0.5, 2.4);
  const S = [[-0.475, 0.052, 0.054], [-0.44, 0.066, 0.06], [-0.4, 0.15, 0.078], [-0.37, 0.2, 0.094], [-0.3, 0.212, 0.116], [-0.2, 0.192, 0.126], [-0.08, 0.176, 0.118], [0.06, 0.156, 0.1], [0.2, 0.17, 0.098], [0.31, 0.186, 0.104], [0.42, 0.172, 0.098]];
  const prof = new THREE.CatmullRomCurve3(S.map(s => new THREE.Vector3(s[1], s[2], s[0])), false, 'catmullrom', 0.3), rows = 44, cols = 48, pos = [], idx = [];
  for (let r = 0; r <= rows; r++) { const q = prof.getPoint(r / rows); for (let c = 0; c <= cols; c++) { const a = 2 * Math.PI * c / cols, sn = Math.sin(a), cs = Math.cos(a);
    pos.push(q.x * Math.sign(cs) * Math.pow(Math.abs(cs), 0.8), -0.005 + q.y * (sn < 0 ? 0.9 : 1) * Math.sign(sn) * Math.pow(Math.abs(sn), 0.8), q.z); } }
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const a = r * (cols + 1) + c, b = a + cols + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); tg.setIndex(idx); tg.computeVertexNormals(); skin.add(new THREE.Mesh(tg, skinM));
  const head = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), skinM); head.scale.set(0.088, 0.104, 0.116); head.position.set(0, 0.0, -0.585); skin.add(head);
  const cap = (a, b, r) => { const P = new THREE.Vector3(...a), Q = new THREE.Vector3(...b), d = Q.clone().sub(P), o = new THREE.Mesh(new THREE.CapsuleGeometry(r, d.length(), 8, 20), skinM);
    o.position.copy(P).addScaledVector(d, 0.5); o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); return o; };
  for (const sx of [-1, 1]) skin.add(cap([sx * 0.235, -0.02, -0.33], [sx * 0.275, -0.045, -0.06], 0.046), cap([sx * 0.28, -0.05, -0.02], [sx * 0.3, -0.05, 0.22], 0.038), cap([sx * 0.092, -0.02, 0.44], [sx * 0.11, -0.02, 0.68], 0.074));
  const pad = new THREE.Mesh(new THREE.BoxGeometry(0.78, 0.03, 1.6), new THREE.MeshBasicMaterial({ color: '#0D141D' })); pad.position.set(0, -0.15, 0); sc.add(pad);
  const edge = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.008, 1.62), new THREE.MeshBasicMaterial({ color: '#1B2633' })); edge.position.set(0, -0.134, 0); sc.add(edge);

  // ---- skeleton: spine, twelve pairs of ribs with their cartilage, breastbone, collarbones ----
  const boneM = std('#E9E1CF', { roughness: 0.55 }), cartM = std('#B9C6CF', { roughness: 0.6 });
  for (let i = 0; i < 24; i++) { const z = -0.47 + i * 0.0345, w = 0.026 + 0.012 * (i / 23);
    const v = new THREE.Mesh(new THREE.CylinderGeometry(w * 0.62, w * 0.62, 0.024, 12), boneM); v.rotation.x = Math.PI / 2; v.position.set(0, -0.078, z); bone.add(v);
    bone.add(stick([0, -0.09, z], [0, -0.112, z + 0.012], 0.006, 0.004, boneM, 5)); }
  const sternumY = 0.088;
  for (let i = 0; i < 12; i++) {
    const z0 = -0.352 + i * 0.0275, k = Math.sin(Math.PI * (i + 1.2) / 13.5), rx = 0.07 + 0.088 * k, ry = 0.062 + 0.036 * k, slope = 0.03 + 0.045 * (i / 11);
    const end = [78, 78, 78, 77, 75, 72, 68, 60, 50, 38, 5, -25][i] * Math.PI / 180;
    for (const sx of [-1, 1]) {
      const pts = []; for (let n = 0; n <= 16; n++) { const a = -Math.PI / 2 + (end + Math.PI / 2) * n / 16, u = (Math.sin(a) + 1) / 2; pts.push([sx * (0.016 + (rx - 0.016) * Math.cos(a) ** 0.85), -0.004 + ry * Math.sin(a), z0 + slope * u]); }
      bone.add(tubeOf(pts, 0.0052 - 0.0012 * (i > 9), boneM, 26, 6));
      if (i < 10) { const e = pts[16], zj = i < 7 ? -0.325 + i * 0.027 : -0.325 + 6 * 0.027 + 0.004 * (i - 6); bone.add(tubeOf([e, [sx * (0.03 + 0.012 * Math.max(0, i - 6)), sternumY - 0.004 * Math.max(0, i - 6), (e[2] + zj) / 2 + 0.006], [sx * 0.014, sternumY, zj]], 0.0042, cartM, 10, 6)); }
    }
  }
  const st = new THREE.Mesh(new THREE.BoxGeometry(0.034, 0.011, 0.19), boneM); st.position.set(0, sternumY, -0.245); bone.add(st);
  for (const sx of [-1, 1]) bone.add(tubeOf([[sx * 0.012, sternumY + 0.002, -0.345], [sx * 0.08, 0.082, -0.362], [sx * 0.15, 0.055, -0.372], [sx * 0.2, 0.03, -0.365]], 0.0065, boneM, 16, 6));

  // ---- lungs: coloured vertex by vertex, open (pink) against closed (dark) ----
  for (const sx of [-1, 1]) {
    const m = blob(52, (x, y, z) => lungWarp(sx, x, y, z), xray('#FFFFFF', 0.34, 0.5, 1.6, true));
    m.geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array(m.geometry.attributes.position.count * 3).fill(1), 3));
    const g = new THREE.Group(); g.position.set(sx * LUNG.x, LUNG.y, LUNG.z); g.add(m); g.userData = { sx }; lung.add(g); A.lungs.push(g); g.userData.mesh = m;
    // the fissures between the lobes, as fine lines on the surface
    const fiss = (ny, nz, d) => { const n = new THREE.Vector3(0, ny, nz).normalize(), e1 = new THREE.Vector3(1, 0, 0), e2 = n.clone().cross(e1), r = Math.sqrt(1 - d * d), pts = [];
      for (let q = 0; q <= 40; q++) { const a = 2 * Math.PI * q / 40, u = n.clone().multiplyScalar(d).addScaledVector(e1, r * Math.cos(a) * 1.01).addScaledVector(e2, r * Math.sin(a) * 1.01); pts.push(lungWarp(sx, u.x, u.y, u.z)); }
      g.add(tubeOf(pts, 0.0011, new THREE.MeshBasicMaterial({ color: '#7A4A55', transparent: true, opacity: 0.7, clippingPlanes: planes }), 80, 4)); };
    fiss(-0.75, 0.66, 0.12); if (sx < 0) fiss(0.1, 1, -0.12);
    // the airways inside: a tree from the root of the lung
    const air = std('#DCE9F2', { roughness: 0.5, transparent: true, opacity: 0.8 }); let seed = sx > 0 ? 11 : 29; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const grow = (p, d, len, r, depth) => { const q = [p[0] + d[0] * len, p[1] + d[1] * len, p[2] + d[2] * len]; if (q[0] * q[0] + q[1] * q[1] + q[2] * q[2] > 0.8) return;
      g.add(stick(lungWarp(sx, ...p), lungWarp(sx, ...q), r, r * 0.78, air, 5)); if (depth <= 0) return;
      for (const s of [-1, 1]) { const j = [d[0] + s * (0.5 + 0.4 * rnd()) * (rnd() < 0.5 ? 1 : -0.3) * sx, d[1] + (rnd() - 0.5) * 1.5, d[2] + s * (0.45 + 0.4 * rnd())], n = Math.hypot(...j); grow(q, j.map(v => v / n), len * 0.76, r * 0.74, depth - 1); } };
    grow([-sx * 0.55, 0.05, -0.28], [sx * 0.8, -0.1, 0.55], 0.36, 0.0052, 5);
    g.userData.hilum = lungWarp(sx, -sx * 0.55, 0.05, -0.28);
  }
  const wind = std('#DCE9F2', { roughness: 0.5 });
  lung.add(tubeOf([[0, 0.012, -0.47], [0, 0.008, -0.36], [0, 0.004, -0.262]], 0.0095, wind, 20, 10));
  for (let i = 0; i < 9; i++) { const t = new THREE.Mesh(new THREE.TorusGeometry(0.0105, 0.0017, 5, 16), std('#B9C6CF')); t.position.set(0, 0.0115 - 0.0008 * i, -0.455 + i * 0.022); lung.add(t); }
  for (const g of A.lungs) { const h = g.userData.hilum; lung.add(tubeOf([[0, 0.004, -0.262], [g.position.x * 0.45 + h[0] * 0.5, 0.0, -0.24], [g.position.x + h[0], g.position.y + h[1], g.position.z + h[2]]], 0.0068, wind, 14, 8)); }
  A.dia = new THREE.Mesh(new THREE.SphereGeometry(1, 40, 16, 0, Math.PI * 2, 0, Math.PI / 2), std('#A8483F', { roughness: 0.7, transparent: true, opacity: 0.78, side: THREE.DoubleSide }));
  A.dia.rotation.x = -Math.PI / 2; A.dia.scale.set(0.16, 0.058, 0.096); A.dia.position.set(0, -0.006, -0.03); lung.add(A.dia);

  // ---- heart and great vessels. The aorta's colour is the oxygen the blood left the lungs with ----
  A.heart = blob(36, (x, y, z) => { const t = (y + 1) / 2, k = 0.62 + 0.38 * Math.sin(Math.min(1, t * 1.25) * Math.PI / 2); return [x * 0.046 * k, y * 0.06, z * 0.04 * k]; }, std('#B4262A', { roughness: 0.42 }));
  A.heart.position.set(0.024, 0.014, -0.15); A.heart.rotation.set(-1.15, 0, -0.55); heart.add(A.heart);
  A.artery = std('#D8392F', { roughness: 0.45 }); const vein = std('#3E4E9B', { roughness: 0.5 }), pulm = std('#6A4FA3', { roughness: 0.5 });
  heart.add(tubeOf([[0.012, 0.022, -0.185], [0.004, 0.03, -0.25], [0.012, 0.012, -0.292], [0.03, -0.04, -0.27], [0.024, -0.058, -0.2], [0.018, -0.06, 0.0], [0.012, -0.06, 0.33]], 0.0115, A.artery, 60, 10));
  heart.add(tubeOf([[0.006, 0.028, -0.268], [-0.02, 0.03, -0.33], [-0.03, 0.02, -0.43]], 0.0048, A.artery, 14, 6), tubeOf([[0.016, 0.02, -0.288], [0.045, 0.025, -0.34], [0.05, 0.02, -0.43]], 0.0048, A.artery, 14, 6));
  heart.add(tubeOf([[-0.022, 0.012, -0.36], [-0.024, 0.006, -0.24], [-0.02, 0.0, -0.17]], 0.0105, vein, 20, 10), tubeOf([[-0.018, -0.02, -0.11], [-0.02, -0.045, 0.05], [-0.018, -0.05, 0.33]], 0.0115, vein, 24, 10));
  heart.add(tubeOf([[0.02, 0.03, -0.185], [0.012, 0.022, -0.222], [0.0, 0.004, -0.232]], 0.0095, pulm, 12, 8));
  for (const g of A.lungs) { const h = g.userData.hilum, e = [g.position.x + h[0], g.position.y + h[1] - 0.012, g.position.z + h[2] + 0.012]; heart.add(tubeOf([[0.0, 0.004, -0.232], [e[0] * 0.5, -0.004, -0.228], e], 0.0062, pulm, 12, 6), tubeOf([[e[0], e[1] - 0.012, e[2] + 0.016], [e[0] * 0.5, -0.016, -0.186], [0.012, -0.008, -0.168]], 0.0052, A.artery, 12, 6)); }

  // ---- air and blood, two clouds of points inside the lungs: gas is exchanged only where both are ----
  const N = 2200, mk = size => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(N * 3), 3));
    const p = new THREE.Points(g, new THREE.PointsMaterial({ size, vertexColors: true, transparent: true, opacity: 0.95, depthWrite: false, clippingPlanes: planes })); p.frustumCulled = false; flow.add(p); return p; };
  A.air = mk(0.0062); A.blood = mk(0.0072); A.seed = []; let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < N; i++) { let x, y, z; do { x = rnd() * 2 - 1; y = rnd() * 2 - 1; z = rnd() * 2 - 1; } while (x * x + y * y + z * z > 0.9); A.seed.push([i % 2 ? 1 : -1, x, y, z, rnd()]); }

  // ---- the load: the direction everything in the body is pressed ----
  A.arrow = new THREE.ArrowHelper(new THREE.Vector3(0, -1, 0), new THREE.Vector3(0, 0.46, -0.19), 0.2, '#FFB14A', 0.07, 0.045); sc.add(A.arrow);

  // ---- the Breath Mod: living partitions that keep small compartments open, a valve at each, a second sheet of slow muscle ----
  A.modShell = xray(accentColor, 0.05, 0.9, 1.4); A.modLine = new THREE.LineBasicMaterial({ color: accentColor, transparent: true, opacity: 0, clippingPlanes: planes });
  A.modSolid = std(accentColor, { emissive: accentColor, emissiveIntensity: 0.7, transparent: true, opacity: 0 }); A.cages = [];
  for (const g of A.lungs) { const sx = g.userData.sx, cage = new THREE.Group(); cage.position.copy(g.position); modG.add(cage); A.cages.push(cage);
    const shell = blob(40, (x, y, z) => lungWarp(sx, x * 1.02, y * 1.02, z * 1.02), A.modShell); cage.add(shell);
    const coarse = blob(14, (x, y, z) => lungWarp(sx, x, y, z), A.modLine); cage.add(new THREE.LineSegments(new THREE.EdgesGeometry(coarse.geometry, 1), A.modLine));
    for (const r of [0.66, 0.33]) { const inner = blob(10, (x, y, z) => lungWarp(sx, x * r, y * r, z * r), A.modLine); cage.add(new THREE.LineSegments(new THREE.EdgesGeometry(inner.geometry, 1), A.modLine)); }
    for (let v = 0; v < 7; v++) { const u = lungWarp(sx, -sx * 0.5, -0.5 + v * 0.16, -0.5 + v * 0.17), b = new THREE.Mesh(new THREE.SphereGeometry(0.0048, 10, 8), A.modSolid); b.position.set(...u); cage.add(b); }
  }
  A.dia2 = new THREE.Mesh(new THREE.SphereGeometry(1, 26, 10, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshBasicMaterial({ color: accentColor, wireframe: true, transparent: true, opacity: 0, clippingPlanes: planes }));
  A.dia2.rotation.x = -Math.PI / 2; A.dia2.scale.set(0.165, 0.062, 0.1); A.dia2.position.set(0, -0.006, -0.018); modG.add(A.dia2);

  A.views = { side: [[0.86, 0.26, -0.34], [0, -0.01, -0.16]], above: [[0.02, 1.02, -0.1], [0, -0.01, -0.14]], slice: [[0.1, 0.34, -1.0], [0, -0.01, -0.2]], front: [[0.0, 0.3, 0.95], [0, 0.0, -0.12]] };
  A.camera.position.set(...A.views.side[0]); A.target = new THREE.Vector3(...A.views.side[1]);
  A.pink = new THREE.Color('#F2A9A2'); A.dark = new THREE.Color('#40203A'); A.tmp = new THREE.Color(); A.bright = new THREE.Color('#E03A2E'); A.dull = new THREE.Color('#5A2148');

  // move the camera to a named view over about a second
  A.view = (name, controls) => { const v = A.views[name]; if (!v) return; A.tween = { t: 0, p0: A.camera.position.clone(), p1: new THREE.Vector3(...v[0]), q0: controls.target.clone(), q1: new THREE.Vector3(...v[1]) }; };

  // state: { t, load (G on the chest), mod (0 natural .. 1 Breath Mod), closed (share of lung closed), vc (breath depth 0..1), rr (breaths a minute),
  //          hr (beats a minute), sat (blood oxygen %), cut (0 whole body .. 1 slice at mid-chest), explode (0..1) }
  A.update = (st, dt, controls) => {
    const load = clamp((st.load - 1) / 9), breath = Math.sin(st.t * 2 * Math.PI * st.rr / 60) * st.vc, squash = 1 - 0.14 * load * (1 - 0.65 * st.mod), ex = smooth(st.explode || 0);
    if (A.tween && controls) { const w = A.tween; w.t = Math.min(1, w.t + dt / 0.9); const e = smooth(w.t); A.camera.position.lerpVectors(w.p0, w.p1, e); controls.target.lerpVectors(w.q0, w.q1, e); if (w.t >= 1) A.tween = null; }
    const cutZ = st.cut > 0.01 ? -0.72 + 0.56 * st.cut : -10; A.cut.constant = st.cut > 0.01 ? -cutZ : 10; for (const m of A.xray) m.uniforms.uCut.value = cutZ;
    bone.position.y = 0.3 * ex; skin.visible = A.layers.skin.userData.on !== false; for (const m of [A.xray[0]]) m.uniforms.uFade.value = 1 - 0.6 * ex;
    heart.position.set(0, 0.12 * ex, 0); A.arrow.visible = ex < 0.05;
    const yShift = -LUNG.ry * (1 - squash);
    for (const g of A.lungs) {
      const sx = g.userData.sx, k = 1 + 0.045 * breath; g.scale.set(k, squash * k, 1 + 0.03 * breath); g.position.set(sx * (LUNG.x + 0.13 * ex), LUNG.y + yShift, LUNG.z);
      const m = g.userData.mesh, pos = m.geometry.attributes.position, col = m.geometry.attributes.color;
      for (let i = 0; i < pos.count; i++) { const h = (pos.getY(i) / LUNG.ry + 1) / 2, f = clamp((h - st.closed) / 0.1 + 0.5); A.tmp.copy(A.dark).lerp(A.pink, f); col.setXYZ(i, A.tmp.r, A.tmp.g, A.tmp.b); }
      col.needsUpdate = true;
    }
    A.cages.forEach((c, i) => { c.position.copy(A.lungs[i].position); c.scale.copy(A.lungs[i].scale); });
    // blood sinks toward the back with the load; air stays where the lung is open. With the Breath Mod the vessels to closed compartments shut.
    const pa = A.air.geometry.attributes.position, ca = A.air.geometry.attributes.color, pb = A.blood.geometry.attributes.position, cb = A.blood.geometry.attributes.color;
    const beatHz = (st.hr || 70) / 60, beat = 0.5 + 0.5 * Math.sin(st.t * 2 * Math.PI * beatHz);
    A.seed.forEach(([sx, x, y, z, r], i) => {
      const cx = sx * (LUNG.x + 0.13 * ex), cy = LUNG.y + yShift, h = (y + 1) / 2;
      const ha = st.closed + (1 - st.closed) * h, wa = lungWarp(sx, x * 0.95, ha * 2 - 1, z * 0.95);
      pa.setXYZ(i, cx + wa[0], cy + wa[1] * squash * 0.95, LUNG.z + wa[2] + 0.004 * breath); ca.setXYZ(i, 0.46, 0.8, 1.0);
      const sink = Math.pow(h, 1 + 2.4 * load), hb = sink + (st.closed + (1 - st.closed) * h - sink) * st.mod, wb = lungWarp(sx, x * 0.97, hb * 2 - 1, z * 0.97), met = hb > st.closed;
      pb.setXYZ(i, cx + wb[0] + 0.0018 * Math.sin(st.t * 3 + r * 9), cy + wb[1] * squash * 0.97, LUNG.z + wb[2] + 0.005 * Math.sin(st.t * 2 + r * 6));
      met ? cb.setXYZ(i, 1.0, 0.34 + 0.12 * beat, 0.28) : cb.setXYZ(i, 0.4, 0.12, 0.36);
    });
    for (const at of [pa, ca, pb, cb]) at.needsUpdate = true;
    A.dia.position.z = -0.03 - 0.014 * breath; A.dia2.position.z = -0.018 - 0.014 * breath;
    const hb = 1 + 0.08 * Math.max(0, Math.sin(st.t * 2 * Math.PI * beatHz)) ** 2; A.heart.scale.setScalar(hb);
    A.artery.color.copy(A.dull).lerp(A.bright, clamp(((st.sat || 97) - 70) / 27));
    A.arrow.setLength(0.07 + 0.22 * clamp(st.load / 10), 0.06, 0.04);
    A.modShell.uniforms.uFade.value = st.mod; A.modLine.opacity = 0.85 * st.mod; A.modSolid.opacity = st.mod; A.dia2.material.opacity = 0.5 * st.mod; modG.visible = st.mod > 0.01 && A.layers.mod.userData.on !== false;
  };
  A.show = (name, on) => { A.layers[name].userData.on = on; A.layers[name].visible = on; };
  return A;
}
