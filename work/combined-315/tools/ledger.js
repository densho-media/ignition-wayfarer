(() => {
  const M = window.wfMemory = { gl: { live: {}, peak: 0, total: 0, uploads: 0, uploadedBytes: 0 }, wasm: null, wasmCompile: 0, fetched: [] };
  const grab = r => { const inst = r.instance || r; for (const v of Object.values(inst.exports)) if (v instanceof WebAssembly.Memory) M.wasm = v; return r; };
  for (const f of ['instantiate', 'instantiateStreaming']) { const o = WebAssembly[f]; WebAssembly[f] = async function (...a) { return grab(await o.apply(this, a)); }; }
  // ---- GL ledger: bytes requested from the driver per live object
  const P = WebGL2RenderingContext.prototype, S = new WeakMap();
  const G = WebGL2RenderingContext;
  const BPP = { [G.RGBA8]: 4, [G.SRGB8_ALPHA8]: 4, [G.RGB8]: 3, [G.R8]: 1, [G.RG8]: 2, [G.RGBA16F]: 8, [G.RG16F]: 4, [G.R16F]: 2, [G.RGBA32F]: 16, [G.R32F]: 4, [G.RG32F]: 8, [G.RGB10_A2]: 4,
    [G.R11F_G11F_B10F]: 4, [G.RGB9_E5]: 4, [G.DEPTH_COMPONENT16]: 2, [G.DEPTH_COMPONENT24]: 4, [G.DEPTH_COMPONENT32F]: 4, [G.DEPTH24_STENCIL8]: 4, [G.DEPTH32F_STENCIL8]: 8, [G.RGBA]: 4, [G.RGB]: 3, [G.RGBA32UI]: 16, [G.RGBA16UI]: 8, [G.R32UI]: 4, [G.RED]: 1, [G.RG]: 2, [G.DEPTH_COMPONENT]: 4, [G.DEPTH_STENCIL]: 4, [G.RGBA4]: 2, [G.LUMINANCE]: 1 };
  const st = gl => { if (!S.has(gl)) S.set(gl, { tex: {}, unit: 0, rb: null, buf: {}, id: 0 }); return S.get(gl); };
  const live = new Map();
  let next = 1;
  const set = (o, kind, bytes, info) => { if (!o) return; o.__k ||= next++; const e = live.get(o.__k) || { bytes: 0, kind, levels: {} }; M.gl.total += bytes - e.bytes; e.bytes = bytes; e.kind = kind; Object.assign(e, info); live.set(o.__k, e); if (M.gl.total > M.gl.peak) M.gl.peak = M.gl.total; return e; };
  const drop = o => { if (o && o.__k && live.has(o.__k)) { M.gl.total -= live.get(o.__k).bytes; live.delete(o.__k); } };
  const wrap = (n, f) => { const o = P[n]; if (!o) return; P[n] = function (...a) { const r = o.apply(this, a); try { f.call(this, a, r); } catch (e) { M.err = String(e); } return r; }; };
  wrap('activeTexture', function (a) { st(this).unit = a[0]; });
  wrap('bindTexture', function (a) { st(this).tex[st(this).unit + ':' + a[0]] = a[1]; });
  wrap('bindRenderbuffer', function (a) { st(this).rb = a[1]; });
  wrap('bindBuffer', function (a) { if (a[0] !== this.ELEMENT_ARRAY_BUFFER) st(this).buf[a[0]] = a[1]; });
  wrap('bindBufferBase', function (a) { st(this).buf[a[0]] = a[2]; });
  wrap('bindBufferRange', function (a) { st(this).buf[a[0]] = a[2]; });
  const faces = t => t >= G.TEXTURE_CUBE_MAP_POSITIVE_X && t <= G.TEXTURE_CUBE_MAP_NEGATIVE_Z ? G.TEXTURE_CUBE_MAP : t;
  const tex = (gl, t) => st(gl).tex[st(gl).unit + ':' + faces(t)];
  const unknown = M.unknownFormats = {};
  const bpp = f => { if (!(f in BPP)) unknown[f] = (unknown[f] || 0) + 1; return BPP[f] || 4; };
  // content fingerprints of uploads, to look for the same bytes still in the WASM heap or in a JS buffer
  const prints = M.prints = new Map();
  const words = v => (v.byteOffset & 3) === 0 ? new Uint32Array(v.buffer, v.byteOffset, v.byteLength >> 2) : new Uint32Array(v.buffer.slice(v.byteOffset, v.byteOffset + (v.byteLength & ~3)));
  const hash = w => { let a = 0x811c9dc5, b = 5381; for (let i = 0; i < w.length; i++) { a = Math.imul(a ^ w[i], 16777619); b = (Math.imul(b, 33) ^ w[i]) | 0; } return (a >>> 0) + ':' + (b >>> 0); };
  M.hash = hash;
  const print = (v, label, o) => { M.gl.uploads++; M.gl.uploadedBytes += v?.byteLength || 0; return; if (!v || !v.byteLength || v.byteLength < 2048) return; M.gl.uploads++; M.gl.uploadedBytes += v.byteLength; const w = words(v); let k = 0; while (k < w.length - 4 && (w[k] === 0 || w[k] === w[k + 1] || w[k + 1] === 0)) k++; if (k > w.length - 4 || k > 4096) return; const at = [], n = w.length; for (let i = 1; i <= 24; i++) { const q = Math.floor(n * i / 25); at.push(q, w[q]); } prints.set(o.__k + ':' + label, { at24: at, bytes: w.length * 4, k, w0: w[k], w1: w[k + 1], h: hash(w), kind: label, o: o.__k }); };
  const view = (d, off, len) => ArrayBuffer.isView(d) ? (off || len ? new Uint8Array(d.buffer, d.byteOffset + (off || 0) * d.BYTES_PER_ELEMENT, len ? len * d.BYTES_PER_ELEMENT : d.byteLength - (off || 0) * d.BYTES_PER_ELEMENT) : d) : null;
  wrap('bufferData', function (a) { const t = a[0], o = t === this.ELEMENT_ARRAY_BUFFER ? this.getParameter(this.ELEMENT_ARRAY_BUFFER_BINDING) : st(this).buf[t]; const v = view(a[1], a[3], a[4]); const n = typeof a[1] === 'number' ? a[1] : v ? v.byteLength : a[1]?.byteLength || 0;
    set(o, t === this.ELEMENT_ARRAY_BUFFER ? 'index' : t === this.UNIFORM_BUFFER ? 'uniform' : 'vertex', n, { usage: a[2] }); print(v, 'buffer', o); });
  wrap('texImage2D', function (a) { const t = a[0], o = tex(this, t); if (a.length < 9) { const s = a[5]; const e = live.get(o?.__k) || { levels: {} }; e.levels[t + ':' + a[1]] = (s.width || 0) * (s.height || 0) * bpp(a[2]); return set(o, 'texture', sum(e.levels), { levels: e.levels, w: s.width, h: s.height, f: a[2] }); }
    const e = live.get(o?.__k) || { levels: {} }; e.levels[t + ':' + a[1]] = a[3] * a[4] * bpp(a[2]); set(o, 'texture', sum(e.levels), { levels: e.levels, ...(a[1] === 0 ? { w: a[3], h: a[4], f: a[2], data: !!a[8] } : {}) }); if (a[1] === 0) print(view(a[8], a[9], ArrayBuffer.isView(a[8]) ? Math.min(a[8].length - (a[9] || 0), Math.floor(a[3] * a[4] * bpp(a[2]) / a[8].BYTES_PER_ELEMENT)) : 0), 'texture', o); });
  wrap('texImage3D', function (a) { const o = tex(this, a[0]); const e = live.get(o?.__k) || { levels: {} }; e.levels[a[1]] = a[3] * a[4] * a[5] * bpp(a[2]); set(o, 'texture', sum(e.levels), { levels: e.levels, w: a[3], h: a[4], d: a[5], f: a[2] }); });
  wrap('compressedTexImage2D', function (a) { const o = tex(this, a[0]); const e = live.get(o?.__k) || { levels: {} }; const v = view(a[6], a[7], a[8]); e.levels[a[0] + ':' + a[1]] = typeof a[6] === 'number' ? a[6] : v.byteLength; set(o, 'texture', sum(e.levels), { levels: e.levels, compressed: true, ...(a[1] === 0 ? { w: a[3], h: a[4], f: a[2], data: true } : {}) }); if (a[1] === 0) print(v, 'texture', o); });
  wrap('texStorage2D', function (a) { const o = tex(this, a[0]); let n = 0; for (let i = 0; i < a[1]; i++) n += Math.max(1, a[3] >> i) * Math.max(1, a[4] >> i) * bpp(a[2]); set(o, 'texture', n * (a[0] === this.TEXTURE_CUBE_MAP ? 6 : 1), { w: a[3], h: a[4], f: a[2] }); });
  wrap('texStorage3D', function (a) { const o = tex(this, a[0]); set(o, 'texture', a[3] * a[4] * a[5] * bpp(a[2]) * (a[1] > 1 ? 4 / 3 : 1), { w: a[3], h: a[4], d: a[5], f: a[2] }); });
  const mips = P.generateMipmap; P.generateMipmap = function (t) { mips.call(this, t); const o = tex(this, t), e = live.get(o?.__k); if (e && !e.mips && e.w) { e.mips = true; set(o, 'texture', e.bytes * 4 / 3, {}); } };
  wrap('renderbufferStorage', function (a) { set(st(this).rb, 'renderbuffer', a[2] * a[3] * bpp(a[1]), { w: a[2], h: a[3], f: a[1] }); });
  const rbms = function (a) { set(st(this).rb, 'renderbuffer', a[1] * a[3] * a[4] * bpp(a[2]), { w: a[3], h: a[4], f: a[2], samples: a[1] }); };
  wrap('renderbufferStorageMultisample', rbms);
  for (const [n, k] of [['deleteBuffer'], ['deleteTexture'], ['deleteRenderbuffer']]) { const o = P[n]; P[n] = function (x) { drop(x); return o.call(this, x); }; }
  let programs = 0, shaders = 0; M.programs = () => ({ programs, shaders });
  wrap('createProgram', () => { programs++; M.made = (M.made || 0) + 1; }); wrap('createShader', () => shaders++); wrap('deleteProgram', a => a[0] && programs--); wrap('deleteShader', a => a[0] && shaders--);
  const sum = o => Object.values(o).reduce((a, b) => a + b, 0);
  M.ledger = () => { const by = {}, big = []; for (const [k, e] of live) { const target = e.kind === 'texture' ? (e.compressed ? 'texture:compressed' : e.data ? 'texture:uploaded' : e.w ? 'texture:target_or_empty' : 'texture') : e.kind; (by[target] ||= [0, 0]); by[target][0]++; by[target][1] += e.bytes; big.push([k, target, Math.round(e.bytes), e.w, e.h, e.d, e.f, e.samples]); }
    big.sort((a, b) => b[2] - a[2]); return { total: Math.round(M.gl.total), peak: Math.round(M.gl.peak), uploads: M.gl.uploads, uploadedBytes: M.gl.uploadedBytes, by, big: big.slice(0, 40), ...M.programs(), unknown }; };
  // ---- dlmalloc walk from __heap_base (the stack pointer's start value in this template)
  M.heap = (base = 11301392) => {
    if (!M.wasm) return null; const u = new Uint32Array(M.wasm.buffer); const end = M.wasm.buffer.byteLength;
    let p = base; const out = { capacity: end, inUse: 0, chunks: 0, free: 0, freeChunks: 0, largestFree: 0, sizes: {}, big: [], stop: '' };
    while (p + 8 < end) { const head = u[(p + 4) >> 2], size = head & ~7; if (size < 8 || p + size > end) { out.stop = `bad ${p} ${head}`; break; }
      if (head & 2) { out.inUse += size; out.chunks++; const b = 1 << (31 - Math.clz32(size)); const s = out.sizes[b] ||= [0, 0]; s[0]++; s[1] += size; if (size >= 262144) out.big.push([size, p + 8]); }
      else { out.free += size; out.freeChunks++; if (size > out.largestFree) { out.largestFree = size; out.largestFreeAt = p; } }
      p += size; if (end - p < 64) { out.stop = 'end'; break; } }
    out.walkedTo = p; out.big.sort((a, b) => b[0] - a[0]); out.bigCount = out.big.length; out.bigBytes = out.big.reduce((a, b) => a + b[0], 0); out.big = out.big.slice(0, 60); return out; };
  // ---- which live GL uploads still have an identical copy in the WASM heap
  M.duplicates = () => { if (!M.wasm) return null; const u = new Uint32Array(M.wasm.buffer), want = new Map(), filter = new Uint8Array(1 << 20); let sought = 0, n = 0, tried = 0;
    for (const [key, f] of prints) { if (!live.has(f.o)) { prints.delete(key); continue; } n++; sought += f.bytes; const h = (f.w0 ^ (f.w0 >>> 12)) & 0xfffff; filter[h] = 1; (want.get(f.w0) || want.set(f.w0, []).get(f.w0)).push(f); f.at = 0; }
    let found = 0, bytes = 0; const kinds = {}; const copies = [];
    for (let i = 0; i < u.length - 1; i++) { const w = u[i]; if (w === 0 || !filter[(w ^ (w >>> 12)) & 0xfffff]) continue; const l = want.get(w); if (!l) continue; for (const f of l) if (!f.at && u[i + 1] === f.w1) { const s = i - f.k; if (s < 0 || s + f.bytes / 4 > u.length) continue; let same = true; for (let q = 0; q < 48; q += 2) if (u[s + f.at24[q]] !== f.at24[q + 1]) { same = false; break; } if (!same) continue; if (tried++ < 200000 && hash(u.subarray(s, s + f.bytes / 4)) === f.h) { f.at = s * 4; found++; bytes += f.bytes; (kinds[f.kind] ||= [0, 0]); kinds[f.kind][0]++; kinds[f.kind][1] += f.bytes; copies.push([f.bytes, f.kind, f.at]); } } }
    copies.sort((a, b) => b[0] - a[0]); return { uploadsLive: n, soughtBytes: sought, found, bytes, tried, kinds, copies: copies.slice(0, 20) }; };
  // identical GL uploads among themselves
  M.sameUploads = () => { const seen = new Map(); let extra = 0, count = 0; for (const f of prints.values()) { if (!live.has(f.o)) continue; const k = f.kind + f.bytes + f.h; if (seen.has(k)) { extra += f.bytes; count++; } else seen.set(k, 1); } return { count, extra }; };
})();
