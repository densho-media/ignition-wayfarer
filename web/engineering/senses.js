// The sensory layer: what a body state of the human model (human-model.js step()) looks, sounds and feels like.
// Reusable by every experience. Each effect is tied to one mechanism of the model and carries its evidence class; nothing here
// feeds back into the model. Four independent switches: sound, voice, vision (the simulated impairment of the view) and motion
// (camera movement and vibration). Sound is synthesised (WebAudio): no audio files. Sound plays in real time even when the
// simulation clock is compressed.
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));

// ---- perception: model read-outs -> effect strengths (0 none .. 1 full), each with the mechanism that produces it ----
export function perceive(r, s, body) {
  const gx = Math.abs(r.gx), sat = r.sat;
  const tunnel = 1 - r.vision;                                   // retina: pressure at the eye below the greyout threshold
  const grey = clamp(tunnel * 1.6);                              // colour goes before the field narrows
  const hypoxic = clamp((91 - sat) / (91 - body.sat_loc));       // blood oxygen: dimmer, flatter vision and slower thought
  const fade = s.conscious ? clamp(1 - r.think * 1.25) : 1;      // the brain's supply: the last seconds before consciousness is lost
  const blur = clamp((gx - 6) / 10);                             // the eye itself is loaded chest-to-back: focus and tears (ESTIMATE)
  const heavy = 1 - r.motor;                                     // limb weight against muscle strength
  const fatigue = clamp(r.worst);                                // the most loaded endurance clock
  const active = [];
  if (tunnel > 0.03) active.push({ k: 'tunnel', label: 'Vision narrows', why: `pressure at the eye ${Math.round(r.p_eye)} mmHg; the rim of the retina loses its blood first`, cls: 'MEASURED' });
  if (hypoxic > 0.05) active.push({ k: 'hypoxic', label: 'Vision dims, thinking slows', why: `blood oxygen ${Math.round(sat)} %; part of the lung is closed by the load`, cls: 'MEASURED' });
  if (blur > 0.03) active.push({ k: 'blur', label: 'Focus blurs', why: 'the eye and its tear film are pressed back into the orbit', cls: 'ESTIMATE' });
  if (heavy > 0.05) active.push({ k: 'heavy', label: 'Arms too heavy to lift', why: `each arm weighs ${Math.round(4 * Math.hypot(r.gx, r.gz))} kg; only wrist and fingers still move`, cls: 'MEASURED' });
  if (fatigue > 0.25 && r.worst_channel) active.push({ k: 'fatigue', label: 'Exhaustion builds', why: `${r.worst_channel === 'breath' ? 'the breathing muscles lift the loaded chest wall on every breath' : 'the ' + r.worst_channel + ' system is working past what it can sustain'}`, cls: 'ESTIMATE' });
  if (fade > 0.05) active.push({ k: 'fade', label: 'Consciousness fading', why: 'the brain is getting less oxygen than it uses', cls: 'MEASURED' });
  return { tunnel, grey, hypoxic, fade, blur, heavy, fatigue, active,
    heart: { rate: r.hr, strength: clamp((r.hr - body.hr_rest) / (body.hr_max - body.hr_rest)) },
    breath: { rate: r.rr, depth: r.vc, effort: clamp(Math.max((r.rr - body.rr_rest) / 30, r.worst_channel === 'breath' ? r.worst : 0)) } };
}

// ---- the view: CSS on the stage element, never on the controls around it ----
export function applyVision(stageEl, veilEl, P, on) {
  if (!on || !P) { stageEl.style.filter = ''; veilEl.style.background = 'none'; veilEl.style.opacity = 0; return; }
  const bright = 1 - 0.45 * P.hypoxic - 0.9 * P.fade, sat = 1 - Math.max(P.grey, 0.7 * P.hypoxic);
  stageEl.style.filter = `blur(${(3.5 * P.blur + 1.5 * P.fade).toFixed(2)}px) saturate(${clamp(sat).toFixed(2)}) brightness(${clamp(bright, 0.02, 1).toFixed(2)})`;
  const open = Math.max(2, 78 * (1 - P.tunnel));                  // radius of the clear field, % of the stage diagonal
  veilEl.style.opacity = P.tunnel > 0.01 ? 1 : 0;
  veilEl.style.background = `radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) ${open.toFixed(1)}%, rgba(0,0,0,0.96) ${(open + 22).toFixed(1)}%)`;
}

// ---- sound: heartbeat, breathing, the drive heard through the structure ----
export class Sound {
  constructor() { this.ctx = null; this.on = false; this.beat = 0; this.breath = 0; this.lastBeat = 0; this.beatPhase = 0; this.breathPhase = 0; }
  enable(on) {
    this.on = on;
    if (on && !this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext; if (!AC) { this.on = false; return false; }
      const c = this.ctx = new AC(); this.master = c.createGain(); this.master.gain.value = 0.9; this.master.connect(c.destination);
      const len = 2 * c.sampleRate, buf = c.createBuffer(1, len, c.sampleRate), d = buf.getChannelData(0);
      let last = 0; for (let i = 0; i < len; i++) { const w = Math.random() * 2 - 1; last = (last + 0.02 * w) / 1.02; d[i] = 0.5 * w + 3.5 * last * 0.5; }
      const noise = () => { const n = c.createBufferSource(); n.buffer = buf; n.loop = true; n.start(); return n; };
      // breathing: noise through a band-pass, opened and closed by the breath cycle
      this.bF = c.createBiquadFilter(); this.bF.type = 'bandpass'; this.bF.Q.value = 0.9; this.bG = c.createGain(); this.bG.gain.value = 0;
      noise().connect(this.bF).connect(this.bG).connect(this.master);
      // the drive: there is no sound in vacuum; what the crew hears is the structure carrying the engine's vibration into the couch
      this.eF = c.createBiquadFilter(); this.eF.type = 'lowpass'; this.eF.frequency.value = 85; this.eG = c.createGain(); this.eG.gain.value = 0;
      noise().connect(this.eF).connect(this.eG).connect(this.master);
      this.eO = c.createOscillator(); this.eO.type = 'sine'; this.eO.frequency.value = 37; this.eOG = c.createGain(); this.eOG.gain.value = 0;
      this.eO.connect(this.eOG).connect(this.master); this.eO.start();
    }
    if (this.ctx) { on ? this.ctx.resume() : this.ctx.suspend(); }
    return this.on;
  }
  thump(when, f, dur, vol) {
    const c = this.ctx, o = c.createOscillator(), g = c.createGain();
    o.type = 'sine'; o.frequency.setValueAtTime(f, when); o.frequency.exponentialRampToValueAtTime(f * 0.55, when + dur);
    g.gain.setValueAtTime(0.0001, when); g.gain.exponentialRampToValueAtTime(vol, when + 0.012); g.gain.exponentialRampToValueAtTime(0.0001, when + dur);
    o.connect(g).connect(this.master); o.start(when); o.stop(when + dur + 0.02);
  }
  // called every frame with the perception and the real seconds since the last frame; returns the phases the instruments draw from
  update(P, thrust, dtReal) {
    const hr = P ? P.heart.rate : 60, rr = P ? P.breath.rate : 13;
    this.beatPhase += dtReal * hr / 60; this.breathPhase = (this.breathPhase + dtReal * rr / 60) % 1;
    let beatNow = false;
    if (this.beatPhase >= 1) { this.beatPhase -= Math.floor(this.beatPhase); beatNow = true; }
    if (this.on && this.ctx && P) {
      const t = this.ctx.currentTime;
      if (beatNow && P.fade < 0.98) { const v = 0.22 + 0.5 * P.heart.strength; this.thump(t, 62, 0.11, v); this.thump(t + Math.min(0.3, 18 / hr), 84, 0.08, v * 0.7); }
      const ph = this.breathPhase, inhale = ph < 0.42, env = inhale ? Math.sin(Math.PI * ph / 0.42) : Math.sin(Math.PI * (ph - 0.42) / 0.58) * 0.75;
      const loud = (0.035 + 0.22 * P.breath.effort) * (0.5 + 0.5 * P.breath.depth) * (1 - P.fade);
      this.bG.gain.setTargetAtTime(Math.max(0, env) * loud, t, 0.03);
      this.bF.frequency.setTargetAtTime((inhale ? 1500 : 700) + 900 * P.breath.effort, t, 0.05);
      this.eG.gain.setTargetAtTime(0.5 * clamp(thrust) ** 0.6, t, 0.25); this.eOG.gain.setTargetAtTime(0.16 * clamp(thrust) ** 0.6, t, 0.25);
      this.eO.frequency.setTargetAtTime(31 + 14 * clamp(thrust), t, 0.4);
    } else if (this.ctx && this.on) { const t = this.ctx.currentTime; this.bG.gain.setTargetAtTime(0, t, 0.1); this.eG.gain.setTargetAtTime(0, t, 0.2); this.eOG.gain.setTargetAtTime(0, t, 0.2); }
    return { beat: this.beatPhase, breath: this.breathPhase, beatNow };
  }
  quiet() { if (this.ctx && this.on) { const t = this.ctx.currentTime; for (const g of [this.bG, this.eG, this.eOG]) g.gain.setTargetAtTime(0, t, 0.15); } }
}

// ---- voice: the guide's lines through the browser's speech synthesis, when the visitor switches it on ----
export class Voice {
  constructor() { this.on = false; this.ok = 'speechSynthesis' in window; }
  enable(on) { this.on = on && this.ok; if (!on && this.ok) speechSynthesis.cancel(); return this.on; }
  say(text) {
    if (!this.on) return;
    speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(text.replace(/<[^>]+>/g, '')); u.rate = 0.98; u.pitch = 0.95;
    const v = speechSynthesis.getVoices().find(x => /en[-_](GB|AU|NZ)/i.test(x.lang) && /female|samantha|karen|serena|moira|tessa|libby|sonia|natasha/i.test(x.name)) || speechSynthesis.getVoices().find(x => /^en/i.test(x.lang));
    if (v) u.voice = v; speechSynthesis.speak(u);
  }
}
