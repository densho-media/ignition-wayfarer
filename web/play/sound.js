// The ship's sound, made here by calculation: no recording, sample or music file is used. The game (WfSound) says about sixteen times a
// second what the visitor's ears or suit can sense and where; this page part turns that into sound and forgets a voice that is no longer named.
(() => {
  if (window.wayfarerSound) return;

  const QUIET = 0.0001;
  const FADE_S = 0.12;
  const FORGOTTEN_AFTER_MS = 4000;
  const SUSPEND_AFTER_MS = 700;
  const STRUCTURE_CARRIES_BELOW_HZ = 320;
  const AIR_CARRIES_BELOW_HZ = 16000;
  const CHANNELS = ['ship', 'suit', 'cue'];
  const NOISE_S = 4;

  let ctx = null, master, meter, channels, noises, contextsMade = 0;
  let wanted = { audible: false, still: false }, lastToldAt = 0, suspendTimer = 0;
  const voices = new Map();
  const played = {};
  const cues = new Set();

  function open() {
    if (ctx) return;
    const Context = window.AudioContext || window.webkitAudioContext;
    if (!Context) return;
    ctx = new Context({ latencyHint: 'balanced' });
    contextsMade++;
    master = gain(QUIET);
    const limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = -14;
    limiter.ratio.value = 8;
    meter = ctx.createAnalyser();
    meter.fftSize = 2048;
    master.connect(limiter).connect(meter).connect(ctx.destination);
    channels = Object.fromEntries(CHANNELS.map(name => [name, gain(1, master)]));
    noises = { white: noise(white => white), brown: noise(brown()) };
  }

  function gain(value, into) {
    const node = ctx.createGain();
    node.gain.value = value;
    if (into) node.connect(into);
    return node;
  }

  function noise(shape) {
    const buffer = ctx.createBuffer(1, NOISE_S * ctx.sampleRate, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = shape(Math.random() * 2 - 1);
    const seam = Math.floor(ctx.sampleRate * 0.05);
    for (let i = 0; i < seam; i++) data[data.length - seam + i] = data[data.length - seam + i] * (1 - i / seam) + data[0] * (i / seam);
    return buffer;
  }

  function brown() {
    let last = 0;
    return white => (last = (last + 0.02 * white) / 1.02) * 3.5;
  }

  function glide(param, value, seconds = FADE_S) {
    param.setTargetAtTime(value, ctx.currentTime, seconds / 3);
  }

  function filter(type, hz, q = 0.7) {
    const node = ctx.createBiquadFilter();
    node.type = type;
    node.frequency.value = hz;
    node.Q.value = q;
    return node;
  }

  function hiss(colour, ...chain) {
    const source = ctx.createBufferSource();
    source.buffer = noises[colour];
    source.loop = true;
    source.start(0, Math.random() * (NOISE_S - 1));
    return join(source, chain);
  }

  function hum(type, hz, ...chain) {
    const source = ctx.createOscillator();
    source.type = type;
    source.frequency.value = hz;
    source.start();
    return join(source, chain);
  }

  function join(source, chain) {
    let last = source;
    for (const node of chain) last = last.connect(node);
    return { source, chain };
  }

  function sway(param, depth, hz) {
    const depthNode = gain(depth);
    const { source } = hum('sine', hz, depthNode);
    depthNode.connect(param);
    return source;
  }

  // Each recipe starts its sources into `out` and returns them, with `tune(tone)` where the game's number changes how it sounds.
  const VOICES = {
    air: out => [hiss('brown', filter('lowpass', 420), gain(0.5, out)), hiss('white', filter('bandpass', 1500, 0.4), gain(0.018, out))],
    machine(out) {
      const breathing = gain(0.05, out);
      return [hum('triangle', 98, gain(0.16, out)), hum('sine', 196.6, gain(0.07, out)), hum('sine', 293, gain(0.025, out)),
        hiss('white', filter('bandpass', 850, 0.8), breathing), { source: sway(breathing.gain, 0.02, 0.45) }];
    },
    rumble(out) {
      const turning = gain(0.8, out);
      return [hiss('brown', filter('lowpass', 75), turning), hum('sine', 34, gain(0.12, out)), { source: sway(turning.gain, 0.3, 0.17) }];
    },
    motor(out) {
      const low = hum('sawtooth', 80, filter('lowpass', 520), gain(0.16, out));
      const high = hum('triangle', 160, gain(0.08, out));
      const run = [low, high, hiss('white', filter('bandpass', 1100, 1.2), gain(0.05, out))];
      run.tune = tone => { glide(low.source.frequency, 80 * tone); glide(high.source.frequency, 161 * tone); };
      return run;
    },
    vent(out) {
      const band = filter('bandpass', 2600, 0.5);
      const run = [hiss('white', band, gain(0.4, out)), hiss('brown', filter('lowpass', 240), gain(0.35, out))];
      run.tune = share => glide(band.frequency, 500 + 2900 * share);
      return run;
    },
    fan: out => [hiss('white', filter('bandpass', 640, 0.7), gain(0.07, out)), hum('sine', 238, gain(0.02, out)), hum('sine', 119, gain(0.025, out))],
    breath(out) {
      const mouth = filter('bandpass', 1400, 0.9);
      const flow = gain(0, out);
      const run = [hiss('white', mouth, flow)];
      run.perMinute = 14;
      run.nextAt = ctx.currentTime + 0.3;
      run.tune = perMinute => { run.perMinute = perMinute; };
      run.ahead = () => {
        while (run.nextAt < ctx.currentTime + 1) {
          const at = Math.max(run.nextAt, ctx.currentTime), whole = 60 / run.perMinute, effort = Math.min(1, (run.perMinute - 12) / 16);
          const inhale = whole * 0.38, pause = whole * 0.06, exhale = whole * 0.44, strong = 0.1 + 0.16 * effort;
          mouth.frequency.setValueAtTime(1700 + 500 * effort, at);
          swell(flow.gain, at, inhale, strong);
          mouth.frequency.setValueAtTime(820 + 250 * effort, at + inhale + pause / 2);
          swell(flow.gain, at + inhale + pause, exhale, strong * 0.85);
          run.nextAt = at + whole;
        }
      };
      return run;
    },
    jet: out => [hiss('white', filter('bandpass', 480, 0.6), gain(0.5, out)), hiss('brown', filter('lowpass', 180), gain(0.6, out))],
    engine(out) {
      const deep = hum('sine', 31, gain(0.35, out));
      const run = [hiss('brown', filter('lowpass', 95), gain(1.3, out)), deep, hum('triangle', 62.5, gain(0.08, out))];
      run.tune = thrust => glide(deep.source.frequency, 29 + 12 * thrust, 1);
      return run;
    },
    console: out => [hum('sine', 416, gain(0.012, out)), hum('sine', 419, gain(0.012, out)), hiss('white', filter('bandpass', 2300, 0.8), gain(0.02, out)),
      hum('triangle', 104, gain(0.03, out))],
    strain(out) {
      const pull = gain(0.3, out);
      return [hum('triangle', 47, pull), hum('triangle', 48.3, pull), hiss('brown', filter('bandpass', 210, 3), gain(0.7, out)), { source: sway(pull.gain, 0.2, 0.31) }];
    },
  };

  function swell(param, at, seconds, peak) {
    param.setValueAtTime(QUIET, at);
    param.linearRampToValueAtTime(peak, at + seconds * 0.4);
    param.linearRampToValueAtTime(QUIET, at + seconds);
  }

  function thump(out, at, hz, seconds, peak) {
    const shape = strike(out, at, seconds, peak);
    const source = ctx.createOscillator();
    source.frequency.setValueAtTime(hz, at);
    source.frequency.exponentialRampToValueAtTime(hz * 0.55, at + seconds);
    source.connect(shape);
    source.start(at);
    source.stop(at + seconds + 0.05);
  }

  function ring(out, at, tones, seconds, peak, type = 'sine') {
    tones.forEach((hz, i) => {
      const source = ctx.createOscillator();
      source.type = type;
      source.frequency.value = hz;
      source.connect(strike(out, at, seconds / (1 + i * 0.6), peak / (1 + i)));
      source.start(at);
      source.stop(at + seconds + 0.05);
    });
  }

  function puff(out, at, type, hz, seconds, peak, colour = 'white') {
    const source = ctx.createBufferSource();
    source.buffer = noises[colour];
    source.connect(filter(type, hz, 0.8)).connect(strike(out, at, seconds, peak));
    source.start(at, Math.random() * (NOISE_S - 1.5), seconds + 0.05);
  }

  function strike(out, at, seconds, peak) {
    const shape = gain(QUIET, out);
    shape.gain.setValueAtTime(QUIET, at);
    shape.gain.exponentialRampToValueAtTime(Math.max(peak, QUIET * 2), at + 0.006);
    shape.gain.exponentialRampToValueAtTime(QUIET, at + seconds);
    return shape;
  }

  const EVENTS = {
    step(out, at, run) { thump(out, at, 92 + 20 * run, 0.13, 0.5); puff(out, at, 'bandpass', 900 + 500 * run, 0.05, 0.16); return 0.3; },
    land(out, at) { thump(out, at, 74, 0.24, 0.9); puff(out, at, 'lowpass', 600, 0.12, 0.3); return 0.4; },
    hand(out, at) { puff(out, at, 'bandpass', 700, 0.07, 0.28); ring(out, at, [610, 1370], 0.12, 0.05); return 0.3; },
    latch(out, at) { ring(out, at, [820, 1930], 0.09, 0.14, 'triangle'); puff(out, at, 'bandpass', 2400, 0.03, 0.25); return 0.3; },
    shut(out, at, weight) { thump(out, at, 100 - 45 * weight, 0.2 + 0.25 * weight, 0.9); ring(out, at, [330 - 120 * weight, 910 - 300 * weight], 0.3, 0.1); return 0.8; },
    knock(out, at, hard) { thump(out, at, 120, 0.16, 0.5 + 0.5 * hard); ring(out, at + 0.01, [212, 547], 0.5, 0.12 * (0.4 + hard)); return 0.9; },
    grip(out, at) { thump(out, at, 150, 0.08, 0.35); puff(out, at, 'lowpass', 500, 0.1, 0.35); return 0.3; },
    boot(out, at) { ring(out, at, [260, 742], 0.12, 0.2, 'triangle'); thump(out, at + 0.01, 88, 0.14, 0.8); return 0.4; },
    unboot(out, at) { ring(out, at, [390, 880], 0.07, 0.12, 'triangle'); return 0.3; },
    clip(out, at) { ring(out, at, [1240, 2380], 0.06, 0.2, 'triangle'); ring(out, at + 0.09, [980, 2050], 0.08, 0.22, 'triangle'); return 0.4; },
    radio(out, at) { puff(out, at, 'bandpass', 1900, 0.09, 0.2); ring(out, at + 0.1, [1180], 0.07, 0.07); puff(out, at + 0.2, 'bandpass', 1500, 0.05, 0.12); return 0.5; },
    chime(out, at, tone) { ring(out, at, [523 * tone, 1046 * tone], 0.35, 0.09); ring(out, at + 0.14, [784 * tone], 0.45, 0.08); return 0.8; },
    clamps(out, at) { [0, 0.21, 0.36].forEach((later, i) => { thump(out, at + later, 58 - 6 * i, 0.5, 1); ring(out, at + later, [143, 371], 0.9, 0.16); }); return 1.6; },
    ignition(out, at) { thump(out, at, 44, 1.8, 1); puff(out, at, 'lowpass', 130, 2.6, 0.9, 'brown'); return 3; },
    departure,
  };

  // Written for this ship: open fifths over a slow bass, one higher voice at a time, and no beat.
  function departure(out, at) {
    const bar = 4.6, chords = [[73.4, 110, 146.8], [87.3, 130.8, 174.6], [98, 146.8, 220], [73.4, 146.8, 220], [110, 164.8, 246.9], [73.4, 110, 220]];
    const voice = [293.7, 349.2, 392, 440, 493.9, 587.3];
    const warm = filter('lowpass', 900);
    warm.connect(out);
    chords.forEach((chord, i) => {
      for (const hz of chord) for (const detune of [-5, 4]) pad(warm, at + i * bar, hz, detune, bar * 1.7, 0.06);
      pad(warm, at + i * bar + bar * 0.35, voice[i], 0, bar * 1.2, 0.045);
    });
    return chords.length * bar + bar;
  }

  function pad(out, at, hz, detune, seconds, peak) {
    const source = ctx.createOscillator(), shape = gain(0, out);
    source.type = 'triangle';
    source.frequency.value = hz;
    source.detune.value = detune;
    shape.gain.setValueAtTime(0, at);
    shape.gain.linearRampToValueAtTime(peak, at + seconds * 0.4);
    shape.gain.linearRampToValueAtTime(0, at + seconds);
    source.connect(shape);
    source.start(at);
    source.stop(at + seconds + 0.05);
  }

  // Air brings a sound from its place, the thinner the duller; the structure brings only the low part, from no direction.
  function way(sound) {
    const muffle = filter('lowpass', carriedHz(sound)), loud = gain(0);
    muffle.connect(loud);
    const panner = sound.at ? ctx.createPanner() : null;
    if (panner) {
      panner.panningModel = 'equalpower';
      panner.distanceModel = 'inverse';
      panner.refDistance = 1.5;
      panner.rolloffFactor = 1.1;
      place(panner, sound.at);
      loud.connect(panner).connect(channels[sound.channel]);
    } else loud.connect(channels[sound.channel]);
    return { muffle, loud, panner, last: panner || loud };
  }

  function carriedHz(sound) {
    return sound.by === 'structure' ? STRUCTURE_CARRIES_BELOW_HZ : Math.max(200, AIR_CARRIES_BELOW_HZ * (sound.air ?? 1) ** 1.5);
  }

  function place(panner, [x, y, z]) {
    if (panner.positionX) [panner.positionX, panner.positionY, panner.positionZ].forEach((axis, i) => glide(axis, [x, y, z][i], 0.1));
    else panner.setPosition(x, y, z);
  }

  function keepVoice(sound) {
    let voice = voices.get(sound.id);
    if (voice && voice.kind !== sound.kind) {
      dropVoice(sound.id);
      voice = null;
    }
    if (!voice) {
      const path = way(sound);
      voice = { kind: sound.kind, path, run: VOICES[sound.kind](path.muffle) };
      voices.set(sound.id, voice);
    }
    glide(voice.path.loud.gain, sound.gain);
    glide(voice.path.muffle.frequency, carriedHz(sound));
    if (voice.path.panner) place(voice.path.panner, sound.at);
    voice.run.tune?.(sound.tone);
    voice.run.ahead?.();
  }

  function dropVoice(id) {
    const { path, run } = voices.get(id);
    voices.delete(id);
    glide(path.loud.gain, 0);
    for (const { source } of run) source.stop(ctx.currentTime + FADE_S * 3);
    run[0].source.onended = () => path.last.disconnect();
  }

  function play(sound) {
    if (sound.kind === 'departure' && cues.size) return;
    const path = way(sound);
    path.loud.gain.value = sound.gain;
    const seconds = EVENTS[sound.kind](path.muffle, ctx.currentTime + 0.02, sound.tone);
    played[sound.kind] = (played[sound.kind] || 0) + 1;
    const end = ctx.createConstantSource();
    end.onended = () => { path.last.disconnect(); cues.delete(path); };
    end.start();
    end.stop(ctx.currentTime + seconds + 0.2);
    if (sound.kind === 'departure') cues.add(path);
  }

  const mayRun = () => wanted.audible && !wanted.still && !document.hidden;

  function follow() {
    if (!ctx || ctx.state === 'closed') return;
    if (mayRun()) {
      clearTimeout(suspendTimer);
      suspendTimer = 0;
      if (ctx.state !== 'running') ctx.resume().catch(() => {});
      glide(master.gain, wanted.volume);
    } else {
      glide(master.gain, 0);
      if (document.hidden) ctx.suspend();
      else suspendTimer ||= setTimeout(() => { suspendTimer = 0; if (!mayRun()) ctx.suspend(); }, SUSPEND_AFTER_MS);
    }
  }

  function tell(frame) {
    lastToldAt = performance.now();
    wanted = frame;
    if (frame.audible) open();
    if (ctx) {
      follow();
      for (const name of CHANNELS) glide(channels[name].gain, frame.channels[name] ? 1 : 0);
      if (!frame.channels.cue) stopCues();
      if (!frame.still) {
        const named = new Set(frame.voices.map(sound => sound.id));
        for (const id of [...voices.keys()]) if (!named.has(id)) dropVoice(id);
        if (mayRun()) frame.voices.forEach(keepVoice);
        if (mayRun() && ctx.state === 'running') frame.events.forEach(play);
      }
    }
    return speechState();
  }

  function stopCues() {
    for (const path of cues) {
      glide(path.loud.gain, 0, 0.6);
      setTimeout(() => path.last.disconnect(), 1000);
    }
    cues.clear();
  }

  setInterval(() => {
    if (!ctx || !voices.size || performance.now() - lastToldAt < FORGOTTEN_AFTER_MS) return;
    for (const id of [...voices.keys()]) dropVoice(id);
  }, 1000);

  // Only a voice that is on the device speaks: a voice from the network would send the words away.
  const speech = window.speechSynthesis;
  const NO_VOICE = 2, SPEAKING = 1, SILENT = 0;
  let spoken = null, spokenLines = 0;

  function deviceVoice() {
    const english = (speech?.getVoices() || []).filter(voice => voice.localService && /^en/i.test(voice.lang));
    return english.find(voice => voice.default) || english[0];
  }

  function speechState() {
    if (!deviceVoice()) return NO_VOICE;
    return spoken ? SPEAKING : SILENT;
  }

  function say(text, volume) {
    const voice = deviceVoice();
    if (!voice || document.hidden) return;
    speech.cancel();
    const line = new SpeechSynthesisUtterance(text);
    line.voice = voice;
    line.lang = voice.lang;
    line.volume = volume;
    line.onend = line.onerror = () => { if (spoken === line) spoken = null; };
    spoken = line;
    spokenLines++;
    speech.speak(line);
  }

  function hush() {
    if (!spoken) return;
    spoken = null;
    speech.cancel();
  }

  function level() {
    if (!ctx || ctx.state !== 'running') return 0;
    const wave = new Float32Array(meter.fftSize);
    meter.getFloatTimeDomainData(wave);
    return Math.sqrt(wave.reduce((sum, value) => sum + value * value, 0) / wave.length);
  }

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) hush();
    follow();
  });
  for (const gesture of ['pointerup', 'touchend', 'keydown']) addEventListener(gesture, follow, { capture: true, passive: true });
  addEventListener('pagehide', () => {
    hush();
    ctx?.close();
    ctx = null;
    voices.clear();
    cues.clear();
  });
  speech?.getVoices();

  window.wayfarerSound = {
    tell, say, hush,
    state: () => ({ context: ctx?.state ?? 'none', contextsMade, voices: [...voices].map(([id, { kind }]) => `${id}:${kind}`), played: { ...played },
      cues: cues.size, level: level(), speech: ['silent', 'speaking', 'no voice on this device'][speechState()], spokenLines }),
  };
})();
