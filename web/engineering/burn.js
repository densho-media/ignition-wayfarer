// Experience · The Burn (engineering/burn/): the first Burn Cascade chapter, lung and Breath Mod, as one loop:
// experience the load in a Wayfarer couch, reach the limit, look inside the chest, meet the Burnmod, fly again, compare.
// The body is human-model.js (mirror of lab/studies/human-acceleration/model.py, parameters from ../human-g/human_g.json);
// what is seen and heard comes from senses.js. three.js loads when the page starts the scene; the page text reads without it.
// The 3D station and the anatomy are generated here (no model file): ILLUSTRATIVE geometry, SIM numbers.
import { createViewControls } from '../viewer/view-controls.js';
import { init, params, newState, step, hold, envelope, column } from './human-model.js';
import { couchParts, panoTurn, couchEye, archGroup, stationFov, trimRoom, crewFigure, drawWeightScreen } from './couch-scene.js';
import { perceive, applyVision, Sound, Voice } from './senses.js';
import { buildAnatomy } from './anatomy.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const ease = t => t * t * (3 - 2 * t);
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const DATA = '../human-g/human_g.json', ENG = '../human-g/';
const PANO = '../couch_pano.webp';   // MODEL: the berth room of ring A seen from its burn couch, rendered from the saved ship (couch_view.py)   // relative to the page (engineering/burn/), not to this script
const RUN = { g: 6, theta: 90, base: 0.6, onset: 0.5, lead: 4 };  // the research load of the chapter being flown: cruise, then 0.5 g/s up to its load
// The Burn Cascade, one chapter per Burnmod. Each chapter: fly a burn with the body as it is, reach its limit, look inside, meet the
// discovery, fit it, fly again. All numbers come from the model; the chapter only chooses the load, the posture and the words.
const CH = {
  breath: { n: 1, mod: 'breath', base: [], g: 6, posture: 'couch', anat: 'lung', views: 'side', title: 'the first thing that fails is your breathing',
    before: 'Natural lung', after: 'With the Breath Mod', chipBefore: 'Natural', chipAfter: 'Breath', stopBefore: 'stopped by breathing', load: 'load: chest to back', lever: 'Load on the chest', leverMax: 10,
    intro: 'You are on couch 4 of the burn deck. Bow is above you, the engine is far below your back, and the drive is at cruise. I want to see what a hard burn does to an unmodified body. I will hold the run when you reach a limit.',
    start: 'Drive is lit. The load is coming on. Breathe normally.', again: 'Same couch, same burn. This time your lungs are built for it.',
    tile: (R, r) => { const f = R ? R.s.F.breath : 0; return ['Breathing-muscle reserve', Math.round(100 * (1 - clamp(f))), 'index', f > 0.6, 1 - f]; },
    lines(R, held, r, g) {
      if (g >= 3 && g < RUN.g) once('3g', `Three g. Try to lift your arm. You can't: it weighs ${Math.round(4 * g)} kilograms. Wrist and fingers still work.`);
      if (!R.second) {
        if (held > 2) once('6g', `${RUN.g} g. Your eyes are clear and your heart is keeping up. Listen to your breathing.`);
        if (r.sat < 91) once('sat', 'Blood oxygen is dropping. You are breathing faster and getting less out of it.');
        if (R.s.F.breath > 0.45) once('fat', `Every breath lifts ${RUN.g} times the weight of your chest. Those muscles are running out.`);
      } else {
        if (held > 2) once('6g2', `${RUN.g} g again. Look at your oxygen: it is holding.`);
        if (R.prev && R.s.t > R.prev) once('past', `This is where you stopped last time, at ${mmss(R.prev)}. Keep going.`);
      }
    },
    limit: o => `I'm holding the run at ${mmss(o.t)}. You are awake and you can see, but you can no longer do your job, and in two more minutes you would pass out. Nothing failed in your eyes or your heart. Let me show you where it failed.`,
    steps: () => [
      ['This is your chest, lying on the couch, at rest. Blue is air, red is blood. They meet across the whole lung, and the blood leaves bright.', 1],
      [`Now the burn. The load pushes everything toward your back. Blood sinks to the back of the lung, and the back of the lung is squeezed shut. The blood goes where the air isn't, and leaves dark.`, RUN.g],
      [`And the muscles that breathe for you are lifting a chest wall that weighs ${RUN.g} times as much, twice as often. That is what gave out. Drag the load yourself, then tell me what you would change.`, RUN.g]],
    hint: 'Blue: air. Bright red: blood that met air. Dark: blood that passed closed lung.',
    cards: M => [['Nature already does half of it', 'MEASURED', `A bird's lung does not inflate. It is a rigid block of fine tubes; air sacs around it do the pumping, and air flows through in one direction. Bar-headed geese cross the Himalaya on it. A racehorse's lung capillaries take pressures that would burst ours.`],
      [`${M.source}, about year ${M.year}`, 'FICTION', `The first Burnmod came out of the ${M.source} Wild Zone: Seed-grown tissue that builds partitions inside a living lung and keeps them alive. It is grown, not implanted. There is no metal in it.`]],
    discover: 'Birds solved half of this long ago: a lung that stays open because it is stiff, with the pumping done elsewhere. We learned to grow that into a person.',
    fit: 'Watch the lung. Small stiff compartments, each with its own blood supply and a valve. A second sheet of slow muscle under the diaphragm. Blood is now sent only where there is air. Compare the two yourself, then fly the same burn again.',
    trust: g => `Minutes of useful work at ${g} g, lying on the couch, in the model. The breathing clock is fitted to centrifuge runs; the heart clock is an estimate; the Breath Mod is fiction.`,
    close: (a, b) => `${mmss(b.t)}. Last time you stopped at ${mmss(a.t)}. Your lungs are no longer the problem. Now it is your heart that is tiring: it has been pushing blood through a loaded body for ${Math.round(b.t / 60)} minutes. That was the second discovery. It is the next chapter.`,
    next: 'heart' },
  heart: { n: 2, mod: 'heart', base: ['breath'], g: 4.5, posture: 'upright', anat: 'column', views: 'head', title: 'sitting up, your eyes go before you do',
    before: 'Natural heart', after: 'With the Burn Heart', chipBefore: 'Breath', chipAfter: 'Heart', stopBefore: 'stopped by loss of sight', linger: 7, load: 'load: head to feet', lever: 'Load down the spine', leverMax: 8,
    intro: 'Couch 4 again, but I have raised it: you are sitting up, the way every pilot before you flew. The bow is now over your head and the load will run from your head to your feet. Keep your eyes on the display. Lying down, the model says your heart would tire next, after about fifty minutes. History did not wait for that: crews had to sit up and work, and sitting up, something else goes first.',
    start: 'Drive is lit. Watch the edges of the display.', again: 'Sitting up again, same burn. This time your heart is built for the climb.',
    tile: (R, r) => { const v = r ? r.vision : 1; return ['Field of view', Math.round(100 * v), 'index', v < 0.6, v]; },
    lines(R, held, r, g) {
      if (!R.second) {
        if (g >= 2.2) once('col', 'Your heart is pumping uphill now. The blood has thirty centimetres to climb to your eyes, and every g makes that column heavier.');
        if (r.vision < 0.85) once('grey', 'The edges are going grey. That is your retina. It sits at the top of the column and it needs pressure to stay fed.');
        if (r.vision < 0.45) once('tunnel', 'Tunnel. You are awake, you can think, you can hear me. You can no longer read the panel.');
      } else {
        if (held > 2) once('see', `${RUN.g} g, sitting up. Look at the display. All of it.`);
        if (R.prev && R.s.t > R.prev + 8) once('past', `Last time you could not read the panel by now. Your heart answered the load in under a second.`);
        if (R.s.F.bone > 0.5) once('frame', `What you feel now is your own frame. Your spine and your muscles are holding ${RUN.g} times your weight.`);
      }
    },
    limit: o => `I'm holding the run at ${mmss(o.t)}. You never lost consciousness. Your sight closed to a keyhole seconds after the load came on, and a pilot who cannot read the panel is a passenger. Let me show you why.`,
    steps: () => [
      ['This is you, sitting up, at rest. Your heart pushes blood out at about 120. By the time it has climbed to your eyes, about 100 is left. Plenty.', 1],
      [`Now ${RUN.g} g. The same column of blood weighs ${RUN.g} times as much. Follow the colour up your neck: the pressure runs out before it reaches your eyes. The retina goes first, because the eye pushes back with a pressure of its own.`, RUN.g],
      ['Your brain sits beside your eyes and is a little luckier: the veins on the way down pull on it like a siphon. That is why you stayed awake. Push the load higher yourself and find where it takes your mind too.', RUN.g]],
    hint: 'The colour in the neck is the pressure left at that height: red is enough, dark is none.',
    cards: M => [['Nature already does it', 'MEASURED', `A giraffe's head is two metres above its heart. Its heart has a thick wall and runs at about twice our blood pressure for life, and the animal does not faint when it lifts its head from drinking.`],
      [`${M.source}, about year ${M.year}`, 'FICTION', `The second Burnmod came out of the ${M.source} Wild Zone: Seed-grown heart muscle with its own dense blood supply, and pressure sensors in the neck that answer in under a second. It is grown, not implanted.`]],
    discover: 'A giraffe does this every time it lifts its head. Its heart is built for the column. We grew one for a person.',
    fit: 'Watch your neck. The sensors feel the pressure fall and the heart answers within a second, with more than twice the pressure. Now the colour reaches your eyes. Compare the two yourself, then sit through the same burn again.',
    trust: g => `Useful work at ${g} g, sitting upright, in the model. The pressure column is physics and the grey-out threshold is fitted to centrifuge data; the clock for the body's frame is an estimate; the Burn Heart is fiction.`,
    close: (a, b) => { const w = hold(params(['breath', 'heart']), 6, 90).operate, wo = hold(params(['breath']), 6, 90).operate;
      return `${mmss(b.t)}. Last time your sight was gone at ${mmss(a.t)}. Your eyes are no longer the problem. Two new things are. Sitting up, your frame is carrying ${RUN.g} body weights, and that is what stopped you. And the new pressure runs through vessels that were never built for it: lying down at 6 g you now last ${Math.round(w / 60)} minutes, where the Breath Mod alone gave you ${Math.round(wo / 60)}. The heart came with a price. The next discovery pays it.`; },
    next: 'vascular' },
  vascular: { n: 3, mod: 'vascular', base: ['breath', 'heart'], g: 6, posture: 'couch', anat: 'pool', views: 'side', show: ['pool', 'heart', 'mod'], title: 'the pressure you asked for is in your veins',
    before: 'Natural vessels', after: 'With Vascular Flow', chipBefore: 'Heart', chipAfter: 'Vascular', stopBefore: 'stopped by the blood vessels', load: 'load: chest to back', lever: 'Load on the chest', leverMax: 10,
    intro: 'Lying down again, 6 g, with the lung and the heart you now have. With the lung alone you worked for fifty minutes. Watch how long you get now.',
    start: 'Drive is lit. Breathe. This one will feel fine for a long time.', again: 'Same burn. Your vessels now hold their own shape.',
    tile: R => { const f = R ? R.s.F.vascular : 0; return ['Vessel reserve', Math.round(100 * (1 - clamp(f))), 'index', f > 0.6, 1 - f]; },
    lines(R, held, r) {
      if (!R.second) {
        if (held > 2) once('ok', `${RUN.g} g. Oxygen is holding and your sight is clear. Your heart is doing exactly what we built it to do.`);
        if (R.s.F.vascular > 0.3) once('ache', 'Your back and your calves are starting to ache. That is blood, pressed into the low side of you and staying there.');
        if (R.s.F.vascular > 0.6) once('leak', 'Small vessels in the skin of your back are giving way. You will see the marks tomorrow.');
      } else {
        if (held > 2) once('ok2', `${RUN.g} g again. Feel your legs: the veins are squeezing the blood back up.`);
        if (R.prev && R.s.t > R.prev) once('past', `This is where you stopped last time, at ${mmss(R.prev)}. Keep going.`);
      }
    },
    limit: o => `I'm holding the run at ${mmss(o.t)}. Nothing is wrong with your lungs, your heart or your eyes. Your vessels are full on the low side and starting to leak. With the Breath Mod alone you had ${Math.round(hold(params(['breath']), 6, 90).operate / 60)} minutes. The Burn Heart did this.`,
    steps: () => [
      ['This is the blood in your body, at rest, spread evenly. Every dot is inside a vessel with a soft wall.', 1],
      [`At ${RUN.g} g everything liquid in you weighs ${RUN.g} times as much. It settles on your back and stays there, and your new heart is pushing it at twice the old pressure. The soft walls stretch. The smallest ones burst.`, RUN.g],
      ['Bright dots are leaks. In the skin they are bruises. In the lung they are fluid where air should be. Drag the load and watch where it starts.', RUN.g]],
    hint: 'Each dot is blood. Dark dots have settled on the low side; bright dots have left their vessel.',
    cards: M => [['Nature already does it', 'MEASURED', `A giraffe's legs carry a column of blood two metres tall and do not swell. The skin is as tight as a pressure suit and the artery walls are thick. Under its brain a net of fine vessels evens out the pressure when it lowers its head.`],
      [`${M.source}, about year ${M.year}`, 'FICTION', `The third Burnmod came out of the ${M.source} Wild Zone: Seed-grown muscle in the vein walls that squeezes in waves, and a tight living sleeve round the smallest vessels. It is grown, not implanted.`]],
    discover: 'The giraffe again, but this time its legs: vessels that keep their shape under a tall column of blood, in skin as tight as a suit. We grew that through a whole body.',
    fit: 'Watch the low side. The veins squeeze in waves and push the blood back toward the heart, and the small vessels are sleeved. The blood stays spread. Compare the two yourself, then fly it again.',
    trust: g => `Useful work at ${g} g, lying on the couch, in the model. That blood settles under load is physics; how long vessels last is an estimate scaled from burst skin capillaries in centrifuge runs; Vascular Flow is fiction.`,
    close: (a, b, capped) => capped ? `An hour at ${RUN.g} g and you are still working. Before, you stopped at ${mmss(a.t)}. The blood is where it belongs. What is not is everything else: at 8 g your liver weighs twelve kilograms and hangs from a few soft folds. That is the next discovery.`
      : `${mmss(b.t)}. Before, you stopped at ${mmss(a.t)}. Your vessels hold. What stopped you now is ${stopped(b.why)}. That is the next discovery.`,
    next: 'web' },
  web: { n: 4, mod: 'web', base: ['breath', 'heart', 'vascular'], g: 8, posture: 'couch', anat: 'organs', views: 'belly', show: ['organs', 'bone', 'mod'], title: 'at 8 g your liver weighs twelve kilograms',
    before: 'Natural attachments', after: 'With the Web', chipBefore: 'Vascular', chipAfter: 'Web', stopBefore: 'stopped by organs and skin under load', load: 'load: chest to back', lever: 'Load on the chest', leverMax: 10,
    intro: 'Eight g this time, lying down. Lung, heart and vessels are all rebuilt. What is left is the oldest problem there is: weight.',
    start: 'Drive is lit. It will come on harder than before.', again: 'Eight g again. This time everything inside you is slung.',
    tile: R => { const f = R ? R.s.F.web : 0; return ['Attachment reserve', Math.round(100 * (1 - clamp(f))), 'index', f > 0.6, 1 - f]; },
    lines(R, held, r) {
      if (!R.second) {
        if (held > 2) once('liver', `${RUN.g} g. Your liver now weighs twelve kilograms. It is hanging from folds of tissue as thin as a glove.`);
        if (R.s.F.web > 0.35) once('pull', 'The ache under your ribs is your organs pulling on their attachments. The burning in your back is skin with no blood in it.');
      } else {
        if (held > 2) once('ok2', `${RUN.g} g again. The pull under your ribs is gone.`);
        if (R.prev && R.s.t > R.prev) once('past', `This is where you stopped last time, at ${mmss(R.prev)}. Keep going.`);
      }
    },
    limit: o => `I'm holding the run at ${mmss(o.t)}. Your organs have been hanging at eight times their weight, and the skin of your back has been pressed bloodless against the couch. Nothing in you is built to be this heavy for this long.`,
    steps: () => [
      ['Your organs at rest: liver, stomach, kidneys, gut. None of them is bolted down. They hang from sheets of soft tissue and rest on each other.', 1],
      [`At ${RUN.g} g each of them weighs ${RUN.g} times as much. They sink toward your back, flatten, and drag on what holds them. The red under you is your own skin, squeezed between your skeleton and the couch until no blood gets in.`, RUN.g],
      ['At ordinary weight, skin dies after about two hours without blood. Under load it is much sooner. Drag the load and watch both.', RUN.g]],
    hint: 'The organs sink toward the couch with the load; the red patch is skin without a blood supply.',
    cards: M => [['Nature already makes the material', 'MEASURED', `Spider silk is tougher than steel for its weight. A kangaroo's tendon gives back most of the energy of every hop, so the animal goes faster without spending more.`],
      [`${M.source}, about year ${M.year}`, 'FICTION', `The fourth Burnmod came out of the ${M.source} Wild Zone: a second net of connective tissue with silk-like fibres, grown through the whole body. It is grown, not implanted.`]],
    discover: 'Two animals had the parts. A spider makes the fibre. A kangaroo shows how to hang weight on it and get the energy back. We wove both through a person.',
    fit: 'Watch the organs. Each one is now slung from the skeleton by a net of silk-like fibre, and the same net spreads the load through the skin of your back. They weigh the same. They no longer hang by a fold. Compare, then fly it again.',
    trust: g => `Useful work at ${g} g, lying on the couch, in the model. The weights are physics; the clock for organs and skin is an estimate scaled from pressure sores at 1 g; the Web is fiction.`,
    close: (a, b, capped) => capped ? `An hour at ${RUN.g} g. Before, you stopped at ${mmss(a.t)}. Lying down, nothing stops you inside the hour any more. Sit up, and something does: your skeleton. That is next.`
      : `${mmss(b.t)}. Before, you stopped at ${mmss(a.t)}. Your organs hold. What stopped you now is ${stopped(b.why)}.`,
    next: 'bone' },
  bone: { n: 5, mod: 'bone', base: ['breath', 'heart', 'vascular', 'web'], g: 4.5, posture: 'upright', anat: 'frame', views: 'spine', show: ['bone', 'mod'], title: 'four and a half times your weight, on your spine',
    before: 'Natural skeleton', after: 'With the Bone mod', chipBefore: 'Web', chipAfter: 'Bone', stopBefore: 'stopped by the load on spine and muscles', load: 'load: head to feet', lever: 'Load down the spine', leverMax: 8,
    intro: 'Sitting up again, 4.5 g, as in the second chapter. Your heart keeps your sight now. Your frame stopped you after four minutes then, and it still will.',
    start: 'Drive is lit. Sit straight. Feel where the weight goes.', again: 'Sitting up, 4.5 g. Your skeleton has grown to the load.',
    tile: R => { const f = R ? R.s.F.bone : 0; return ['Frame reserve', Math.round(100 * (1 - clamp(f))), 'index', f > 0.6, 1 - f]; },
    lines(R, held, r) {
      if (!R.second) {
        if (held > 2) once('head', `${RUN.g} g. You can see and you can think. Your head weighs twenty kilograms and your neck is holding it.`);
        if (R.s.F.bone > 0.35) once('disc', `That pain low in your back is the lowest disc of your spine. It is carrying about ${Math.round(45 * RUN.g / 10) * 10} kilograms.`);
        if (R.s.F.bone > 0.7) once('shake', 'Your back muscles are shaking. They are what keeps the column straight.');
      } else {
        if (held > 2) once('ok2', `${RUN.g} g. Sit as you like.`);
        if (R.prev && R.s.t > R.prev) once('past', `This is where your frame gave out last time, at ${mmss(R.prev)}. Keep going.`);
      }
    },
    limit: o => `I'm holding the run at ${mmss(o.t)}. Your eyes and your blood were fine. Your spine, your joints and the muscles that hold you upright gave out. This is why, without Bone, a burn crew lies down.`,
    steps: () => [
      ['Your spine at rest: twenty-four bones with a soft disc between each pair. Sitting up, everything above a disc rests on it.', 1],
      [`At ${RUN.g} g the lowest disc carries about ${Math.round(45 * RUN.g / 10) * 10} kilograms. The discs flatten, and the muscles along the spine work without pause to keep the column from buckling.`, RUN.g],
      ['Red discs are overloaded. Drag the load: sitting up, an unmodified spine is in trouble long before the rest of you.', RUN.g]],
    hint: 'The discs between the vertebrae flatten and turn red as the load on them grows.',
    cards: M => [['Your own bones already do it', 'MEASURED', `Bone grows where it is loaded. The serving arm of a tennis player has visibly thicker bone than the other arm, and astronauts lose bone within months without load.`],
      [`${M.source}, about year ${M.year}`, 'FICTION', `The fifth Burnmod came out of the ${M.source} Wild Zone: Seed-grown bone that lays itself down denser and winds its own outer layer in fibre, with thicker discs and joints that stay wet under pressure. There is no metal in it.`]],
    discover: 'Bone already answers load. Every athlete proves it. We let it go much further, and wound it in fibre the way a pressure tank is wound.',
    fit: 'Watch the spine. Denser bone, a fibre winding round each vertebra, thicker discs. The same weight is on it. It no longer notices. Compare, then sit through it again.',
    trust: g => `Useful work at ${g} g, sitting upright, in the model. The weights are physics; the clock for the frame is an estimate from load-carrying and centrifuge walking studies; the Bone mod is fiction.`,
    close: (a, b, capped) => capped ? `An hour sitting up at ${RUN.g} g. Before, your frame gave out at ${mmss(a.t)}. With five Burnmods your body no longer limits a burn of minutes or hours. Two limits remain, the ones that matter in an emergency and on a voyage: the seconds of oxygen in your brain, and the brain and eyes themselves. Those are the last two discoveries.`
      : `${mmss(b.t)}. Before, your frame gave out at ${mmss(a.t)}. What stopped you now is ${stopped(b.why)}.`,
    next: 'metabolic' },
  metabolic: { n: 6, mod: 'metabolic', base: ['breath', 'heart', 'vascular', 'web', 'bone'], g: 12, posture: 'upright', anat: 'brain', views: 'head', show: ['head', 'heart', 'mod'], until: 'conscious', onset: 2, title: 'twelve G, sitting up: how long you stay awake',
    before: 'Natural reserve', after: 'With Deep Blood', chipBefore: 'Bone', chipAfter: 'Blood', name: 'Deep Blood', stopBefore: 'unconscious: the brain ran out of oxygen', stopAfter: 'unconscious: the brain ran out of oxygen', load: 'load: head to feet', lever: 'Load down the spine', leverMax: 14,
    intro: 'This one is not a burn you plan. It is the one that catches you sitting up: 12 g, with no warning. We do not measure how long you can work. We measure how long you stay awake.',
    start: 'Emergency burn. Stay with me as long as you can.', again: 'The same emergency. This time your blood carries a reserve.',
    tile: R => { const v = R ? clamp(R.s.reserve) : 1; return ['Oxygen in the brain', Math.round(100 * v), 'index', v < 0.4, v]; },
    lines(R, held, r) {
      if (!R.second) {
        if (held > 1) once('dark', `${RUN.g} g. Even your new heart cannot lift blood to your head against this. Your sight is going.`);
        if (r.vision < 0.1) once('count', 'You are blind now and still awake. Your brain is living on the oxygen already in it. Count with me.');
        if (R.s.reserve < 0.35) once('last', 'A few seconds left.');
      } else {
        if (held > 1) once('dark2', `${RUN.g} g. Your sight goes as before. Listen to my voice instead.`);
        if (R.prev && R.s.t > R.prev) once('past', `Last time you were gone by now, at ${mmss(R.prev)}. You are still here. You could reach the couch release. You could speak.`);
        if (R.s.reserve < 0.3) once('last2', 'Now the reserve is running out too.');
      }
    },
    limit: o => `You were unconscious ${Math.round(o.t)} seconds after the burn began. I have cut the drive. Your heart was beating and your lungs were full. No blood was reaching your brain, and a brain stores almost no oxygen of its own.`,
    steps: () => [
      ['Your heart, your neck and your brain. Even with the Burn Heart there is a load at which blood no longer reaches the top.', 1],
      [`At ${RUN.g} g that column of blood weighs ${RUN.g} times as much. The pressure at your eyes falls to nothing, and the flow to the brain stops with it.`, RUN.g],
      ['What happens next is a count. An unmodified brain has about five seconds of oxygen in it. Then it switches off, to protect itself. Drag the load and find where the count starts.', RUN.g]],
    hint: 'The vessel colour shows blood pressure on the way up; the brain dims as its oxygen runs out.',
    cards: M => [['Nature already does it', 'MEASURED', `A Weddell seal stays under the ice for over an hour on one breath. Its muscles are almost black with myoglobin, a protein that stores oxygen, and its body shuts down what it does not need.`],
      [`${M.source}, about year ${M.year}`, 'FICTION', `The sixth Burnmod came out of the ${M.source} Wild Zone, from life that never sees the surface: Seed-grown oxygen stores in the brain and blood, and a low-power state the brain can drop into and come back from.`]],
    discover: 'Seals and whales solved this long ago. They do not breathe more. They store more, and they spend it slowly. We gave a human brain a store of its own.',
    fit: 'Watch the brain. It now holds its own oxygen, bound in the tissue, and it spends it slowly. The blood still stops. The lights stay on. Compare, then take the emergency again.',
    trust: g => `Time awake at ${g} g, sitting upright, in the model. That the brain holds about five seconds of oxygen is measured in centrifuges; the pressure in the column is physics; Deep Blood is fiction.`,
    close: (a, b) => `${Math.round(a.t)} seconds became ${mmss(b.t)}. You were blind for most of it, but awake: long enough to hit a release, call a name, finish one action. Deep Blood does not let you work at ${RUN.g} g. It buys the time that saves a ship. The last limit is the one behind your eyes.`,
    next: 'neural' },
  neural: { n: 7, mod: 'neural', base: ['breath', 'heart', 'vascular', 'web', 'bone', 'metabolic'], g: 10, posture: 'upright', anat: 'column', views: 'head', show: ['head', 'heart', 'mod'], linger: 7, title: 'ten G, sitting up, and you have to see',
    before: 'Natural eyes and brain', after: 'With the Neural Cradle', chipBefore: 'Blood', chipAfter: 'Cradle', stopBefore: 'sight closed to a keyhole', load: 'load: head to feet', lever: 'Load down the spine', leverMax: 14,
    intro: 'Six Burnmods fitted. Sitting up at 10 g you will stay awake for a long time now. Try to fly the ship.',
    start: 'Drive is lit. Keep your eyes on the panel.', again: 'Ten g, sitting up. Keep your eyes on the panel.',
    tile: R => { const v = R && R.r ? R.r.vision : 1; return ['Field of view', Math.round(100 * v), '%', v < 0.5, v]; },
    lines(R, held, r) {
      if (!R.second) {
        if (r.vision < 0.85) once('grey', 'The edges are going grey again. Your retina needs more pressure than your brain does, so it goes first.');
        if (r.vision < 0.3) once('tunnel', 'You are awake, you are thinking, and you cannot read the panel. A pilot who cannot see is a passenger.');
      } else {
        if (held > 2) once('ok2', `${RUN.g} g. Look around you. All of it.`);
        if (R.prev && R.s.t > R.prev) once('past', `Last time the panel was gone by now, at ${mmss(R.prev)}.`);
      }
    },
    limit: o => `I'm holding the run. ${Math.round(o.t)} seconds, and your sight closed to a keyhole. Your brain was fine: Deep Blood saw to that. Your eyes were not. The eye is the hardest place in the body to keep supplied.`,
    steps: () => [
      ['Your eye is a ball of fluid at a pressure of its own, about 15 to 20 mmHg. Blood has to arrive with more pressure than that, or it cannot get in.', 1],
      [`At ${RUN.g} g, sitting up, the pressure arriving at the eye drops below what the retina needs. The brain, a little lower and better protected, is still supplied. So you are awake and blind.`, RUN.g],
      ['Drag the load. Sight fades first at the edges, then closes to a tunnel, long before you pass out.', RUN.g]],
    hint: 'The vessel colour shows blood pressure on the way up; the eyes dim as it falls below what the retina needs.',
    cards: M => [['Nature already does it', 'MEASURED', `A woodpecker strikes a tree at around a thousand g and does not concuss itself: its brain sits tight in a skull that spreads the blow. Deep-diving mammals keep seeing while their heart rate drops to a few beats a minute.`],
      [`A composite, about year ${M.year}`, 'FICTION', `The seventh Burnmod is the newest and the least understood. It was assembled from several Wild Zone finds: a retina that works at a third of the normal pressure, and a brain held firm in its fluid. Where exactly it came from is still an open question.`]],
    discover: 'There was no single animal this time. A woodpecker for the cradle, a diving mammal for the eye, and work we do not fully understand between them.',
    fit: 'Watch the eyes and the brain. The retina now works on far less pressure, and the brain is held in a cradle so that it does not shift under load. The pressure is the same. You can see. Compare, then fly it again.',
    trust: g => `Useful work at ${g} g, sitting upright, in the model. The pressure in the column is physics; the eye's need for pressure is measured; the Neural Cradle is fiction, and in the lore itself its source is open.`,
    close: (a, b, capped) => `${Math.round(a.t)} seconds became ${capped ? 'over an hour' : mmss(b.t)}${capped ? '' : `, and what stops you now is ${stopped(b.why)}`}. That is all seven. None of them removed a limit. Each one moved it and showed the next. The body you have now can sit up through a burn that would kill the one you started with in under a minute, and it pays for that every day of its life. Open the engineering view to see the whole envelope, and what the ship can actually deliver.`,
    next: null },
};
let C = CH.breath;
const stopped = why => why === 'heart' ? 'the heart' : why === 'bone' ? 'the load on spine and muscles' : why === 'vascular' ? 'the blood vessels' : D.channels[why] ? D.channels[why].limit.toLowerCase() : 'the load';
const mmss = t => `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(Math.floor(t % 60)).padStart(2, '0')}`;

let D, K, THREE, OrbitControls, renderer, station, anatomy, controls;
const ui = { stage: 'intro', sound: false, voice: false, vision: true, trim: false, motion: !matchMedia('(prefers-reduced-motion: reduce)').matches,
  run: null, results: {}, mods: [], view: 'station', raf: 0, last: 0, said: new Set(), anat: { load: 1, mod: 0, t: 0 }, phases: { beat: 0, breath: 0 }, trace: [] };
const sound = new Sound(), voice = new Voice();

// ---- the guide ----
function say(html, actions = []) {
  $('#b-line').innerHTML = html; voice.say(html);
  const box = $('#b-actions'); box.innerHTML = '';
  for (const [label, fn, kind] of actions) { const b = document.createElement('button'); b.className = kind === 'quiet' ? 'secondary' : 'button'; b.textContent = label; b.onclick = fn; box.append(b); }
}
function once(key, html) { if (ui.said.has(key)) return; ui.said.add(key); say(html, [['Skip ahead', skip, 'quiet']]); }
function setStage(s) {
  ui.stage = s; $('#burn').dataset.stage = s;
  const order = ['intro', 'burn1', 'limit', 'anatomy', 'discovery', 'fit', 'burn2', 'compare', 'stack'], step = { intro: 0, burn1: 0, limit: 1, anatomy: 1, discovery: 2, fit: 2, burn2: 3, compare: 4, stack: 4 }[s];
  $$('#b-steps li').forEach((li, i) => { li.dataset.on = i === step ? 'now' : i < step ? 'done' : ''; });
  if (window.wos && window.wos.scenario) window.wos.scenario({ label: `${ui.mods.includes(C.mod) ? C.chipAfter : C.chipBefore} · ${RUN.g} g`, class: 'SIM' });
  return order.indexOf(s);
}

// ---- three.js helpers ----
const mat = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.75, metalness: 0.05, ...o });
function limb(a, b, r, m) {                                      // a capsule from point a to point b
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), g = new THREE.CapsuleGeometry(r, d.length(), 6, 14);
  const o = new THREE.Mesh(g, m); o.position.copy(A).addScaledVector(d, 0.5); o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); return o;
}
function box(w, h, d, m, x, y, z) { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); return o; }
function ball(rx, ry, rz, m, x, y, z, seg = 28) { const o = new THREE.Mesh(new THREE.SphereGeometry(1, seg, Math.round(seg * 0.7)), m); o.scale.set(rx, ry, rz); o.position.set(x, y, z); return o; }

// ---- the burn station: you lie on couch 4, bow above you, the load presses you into the couch (y = toward the bow, feet toward +z) ----
function buildStation() {
  const S = { scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(74, 1, 0.03, 40), t: 0 };
  const sc = S.scene; sc.background = new THREE.Color('#0A1018'); sc.fog = new THREE.Fog('#0A1018', 7, 18);
  const trim = mat(css('--accent') || '#8C83C5', { roughness: 0.6 });
  const pad = mat('#1C2530', { roughness: 0.95 }), frame = mat('#3A4654', { roughness: 0.55, metalness: 0.5 }), hull = mat('#27313D', { roughness: 0.8, metalness: 0.2, side: THREE.BackSide });
  const strap = mat('#D8A24A', { roughness: 0.8 });
  sc.add(new THREE.HemisphereLight('#B9CCE2', '#1A222C', 1.5));
  S.key = new THREE.PointLight('#E6EEF8', 22, 12, 1.4); S.key.position.set(0.4, 2.2, 0.1); sc.add(S.key);
  S.warn = new THREE.PointLight('#FFB14A', 0, 7, 1.6); S.warn.position.set(-0.6, 1.4, 1.0); sc.add(S.warn);
  const fill = new THREE.PointLight('#8FA6C8', 8, 8, 1.6); fill.position.set(-1.2, 0.9, 0.9); const lap = new THREE.PointLight('#FFE9CF', 2.2, 2.5, 1.5); lap.position.set(0, 0.75, 0.25); sc.add(lap); sc.add(fill);
  // the body you are in
  const me = S.me = new THREE.Group(); sc.add(me);
  S.crew = crewFigure(THREE); S.breathe = () => {}; S.hands = [];
  S.crew.add(me, true, figure => { S.breathe = figure.breathe; S.hands = figure.hands; });
  if (!D.couch) for (const sx of [-1, 1]) {
    const stick = new THREE.Group(); stick.position.set(sx * 0.31, 0.07, 0.44); stick.add(limb([0, 0, 0], [0, 0.12, 0], 0.017, frame), ball(0.026, 0.026, 0.026, trim, 0, 0.14, 0, 12)); sc.add(stick);
    sc.add(box(0.17, 0.09, 0.66, pad, sx * 0.37, 0.01, 0.18), box(0.2, 0.05, 0.4, frame, sx * 0.39, -0.05, 0.3));
  }
  // the couch: the acceleration couch of lab/studies/acceleration-couch, from the same part list the Blender variant draws (MODEL)
  if (D.couch) S.couch = couchParts(THREE, D.couch.parts, { shell: mat('#C9CED4', { roughness: 0.5 }), gel: mat('#29384A', { roughness: 0.9 }), pad, frame, accent: trim, strap,
    sensor: mat('#4FB8B2', { roughness: 0.6 }), screen: null });
  else {
    sc.add(box(0.62, 0.08, 1.05, pad, 0, -0.07, 0.0), box(0.5, 0.08, 0.5, pad, 0, 0.12, 1.2), box(0.74, 0.1, 1.9, frame, 0, -0.17, 0.35));
    for (const sx of [-1, 1]) sc.add(box(0.06, 0.2, 0.34, pad, sx * 0.17, 0.3, -0.52));
  }
  if (S.couch) sc.add(S.couch);
  // the instrument arch above the chest
  S.screen = document.createElement('canvas'); S.screen.width = 1024; S.screen.height = 448;
  S.tex = new THREE.CanvasTexture(S.screen); S.tex.colorSpace = THREE.SRGBColorSpace;
  const panel = new THREE.Mesh(new THREE.PlaneGeometry(0.96, 0.42), new THREE.MeshBasicMaterial({ map: S.tex, toneMapped: false }));
  const V = couchEye(THREE, D.couch), arch = D.couch ? archGroup(THREE, D.couch, V.eye) : new THREE.Group();
  if (!D.couch) { arch.position.set(0, 0.84, 0.3); arch.up.set(0, 0.25, -1); arch.lookAt(0, 0.3, -0.5); }
  sc.add(arch);
  const aw = D.couch ? (D.couch.arch ? D.couch.arch.size[0] : 0.70) : 0.96, ah = D.couch ? (D.couch.arch ? D.couch.arch.size[1] : 0.36) : 0.42;
  if (D.couch) panel.scale.set(aw / 0.96, ah / 0.42, 1);          // the couch's arch panel between its legs, inside the 15 degree gaze cone
  arch.add(panel); if (!D.couch || !D.couch.arch) arch.add(box(aw + 0.04, ah + 0.04, 0.05, frame, 0, 0, -0.04));
  if (!D.couch) for (const sx of [-1, 1]) { sc.add(limb([sx * 0.47, -0.05, 0.5], [sx * 0.56, 0.84, 0.36], 0.028, frame)); arch.add(box(0.12, 0.34, 0.04, pad, sx * 0.62, 0, 0.0)); }
  for (let i = 0; i < 5; i++) { const led = new THREE.Mesh(new THREE.CircleGeometry(0.012, 12), new THREE.MeshBasicMaterial({ color: i < 3 ? '#7FD39B' : '#3A4654' })); led.position.set(-0.62, 0.12 - i * 0.06, 0.022); arch.add(led); }
  // the plumb tag: a card on a cord. It hangs along the load, straight toward the engine, and swings faster as the load rises
  S.tag = new THREE.Group(); S.tag.position.set(0.62, 0.8, 0.42); sc.add(S.tag);
  S.tag.add(limb([0, 0, 0], [0, -0.2, 0], 0.003, frame), box(0.07, 0.1, 0.004, mat('#E7EDF4', { roughness: 0.9 }), 0, -0.25, 0)); S.swing = { a: 0.5, v: 0 };
  // the deck: a round compartment, ribs, the bow bulkhead and hatch above, a ladder that runs along the thrust axis
  const room = S.room = new THREE.Group(); sc.add(room);        // everything fixed to the hull: it turns round the couch when the couch is raised
  const wall = new THREE.Mesh(new THREE.CylinderGeometry(2.7, 2.7, 4.4, 40, 1, true), hull); wall.position.set(0, 1.5, 0.4); room.add(wall);
  for (let i = 0; i < 6; i++) { const rib = new THREE.Mesh(new THREE.TorusGeometry(2.66, 0.05, 8, 48), frame); rib.rotation.x = Math.PI / 2; rib.position.set(0, -0.5 + i * 0.75, 0.4); room.add(rib); }
  const top = new THREE.Mesh(new THREE.CircleGeometry(2.7, 40), mat('#222B36', { roughness: 0.85 })); top.rotation.x = Math.PI / 2; top.position.set(0, 3.35, 0.4); room.add(top);
  const hatch = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.045, 10, 36), frame); hatch.rotation.x = Math.PI / 2; hatch.position.set(0, 3.33, 1.1); room.add(hatch);
  const lid = new THREE.Mesh(new THREE.CircleGeometry(0.4, 30), mat('#303C4A', { roughness: 0.6, metalness: 0.4 })); lid.rotation.x = Math.PI / 2; lid.position.set(0, 3.335, 1.1); room.add(lid);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(2.7, 40), mat('#151B23')); floor.rotation.x = -Math.PI / 2; floor.position.set(0, -0.6, 0.4); room.add(floor);
  for (const sx of [-1, 1]) room.add(limb([sx * 0.2, -0.6, 2.95], [sx * 0.2, 3.3, 2.95], 0.02, frame));
  for (let i = 0; i < 12; i++) room.add(limb([-0.2, -0.4 + i * 0.32, 2.95], [0.2, -0.4 + i * 0.32, 2.95], 0.014, frame));
  for (let i = 0; i < 4; i++) { const a = Math.PI * (0.25 + 0.5 * i), strip = box(0.07, 2.6, 0.03, new THREE.MeshBasicMaterial({ color: '#BFD4EA' }), 2.62 * Math.cos(a), 1.6, 0.4 + 2.62 * Math.sin(a)); strip.lookAt(0, 1.6, 0.4); room.add(strip); (S.strips ||= []).push(strip); }
  // the neighbours: five more couches round the deck, crew lying the same way (the generated room only)
  for (const a of [-1.15, -0.55, 0.55, 1.15, 2.2]) {
    const g = new THREE.Group(), r = 1.55; g.position.set(r * Math.sin(a), 0, 0.4 + r * Math.cos(a) - 0.4); g.rotation.y = a;
    g.add(box(0.6, 0.08, 1.7, pad, 0, -0.07, 0.3)); S.crew.add(g);
    room.add(g);
  }
  // the real room: the berth sector's burn couch, rendered from the built ship. Its panorama looks at the bow with the head end up;
  // here the bow is +y and the head -z, so the background turns the panorama's (bow, head, right) = (+x, +y, +z) onto (+y, -z, -x).
  new THREE.TextureLoader().load(PANO, tex => {
    tex.mapping = THREE.EquirectangularReflectionMapping; tex.colorSpace = THREE.SRGBColorSpace; S.pano = tex; S.useShip = true;
    sc.background = tex; sc.backgroundIntensity = 0.85; sc.fog = null; room.visible = false; S.panoTurn(false);
  }, undefined, () => {});
  S.panoTurn = (upright, trim = 0) => panoTurn(THREE, sc, upright, trim);
  S.eye = V.eye; S.look = V.look; S.camera.position.copy(S.eye); S.camera.up.copy(V.up); S.camera.lookAt(S.look); S.trim = 0;
  return S;
}
function drawScreen(S, R) {
  const c = S.screen.getContext('2d'), w = 1024, h = 448, r = R && R.r, g = R ? R.gNow : RUN.base;
  c.fillStyle = '#081019'; c.fillRect(0, 0, w, h);
  c.strokeStyle = '#27405A'; c.lineWidth = 2; c.strokeRect(8, 8, w - 16, h - 16);
  c.fillStyle = '#7F93AA'; c.font = '600 26px system-ui, sans-serif'; c.textBaseline = 'top'; c.fillText('ACCELERATION', 36, 30); c.fillText(C.posture === 'upright' ? 'COUCH 4 · RAISED' : S.trim > 0.05 ? `COUCH 4 · TRIM ${S.trim.toFixed(0)}° HEAD-DOWN` : 'COUCH 4 · BURN DECK', 600, 30);
  c.fillStyle = g > 0.75 * RUN.g ? '#FFB14A' : '#DCE8F5'; c.font = '700 150px ui-monospace, monospace'; c.fillText(g.toFixed(1), 30, 70); const gw = c.measureText(g.toFixed(1)).width;
  c.font = '600 54px system-ui, sans-serif'; c.fillText('g', 46 + gw, 150);
  // load bar with the canon ship's own ceiling marked
  const bx = 36, by = 250, bw = 500, bh = 26, top = 8; c.fillStyle = '#16222F'; c.fillRect(bx, by, bw, bh); c.fillStyle = g > 0.75 * RUN.g ? '#FFB14A' : '#6FB6E8'; c.fillRect(bx, by, bw * clamp(g / top), bh);
  c.fillStyle = '#DCE8F5'; c.fillRect(bx + bw * 0.37 / top - 1, by - 8, 3, bh + 16); c.font = '500 20px system-ui, sans-serif'; c.fillStyle = '#7F93AA'; c.fillText("Wayfarer's own drive 0.37 g", bx + bw * 0.37 / top + 10, by + bh + 8);
  // the load vector against the body
  const vx = 780, vy = 190, al = 26 + 60 * clamp(g / top), hot = g > 0.75 * RUN.g ? '#FFB14A' : '#6FB6E8'; c.strokeStyle = '#7F93AA'; c.lineWidth = 6; c.lineCap = 'round';
  if (C.posture === 'upright') {                                   // sitting up: the load runs from head to feet
    c.beginPath(); c.arc(vx - 40, vy - 62, 16, 0, 7); c.moveTo(vx - 40, vy - 44); c.lineTo(vx - 40, vy + 10); c.lineTo(vx + 10, vy + 10); c.lineTo(vx + 10, vy + 44); c.moveTo(vx - 64, vy - 70); c.lineTo(vx - 64, vy + 44); c.stroke();
    c.strokeStyle = c.fillStyle = hot; c.beginPath(); c.moveTo(vx + 60, vy - 30 - al); c.lineTo(vx + 60, vy + 20); c.stroke(); c.beginPath(); c.moveTo(vx + 46, vy + 12); c.lineTo(vx + 74, vy + 12); c.lineTo(vx + 60, vy + 34); c.fill();
  } else {
    c.beginPath(); c.moveTo(vx - 90, vy + 40); c.lineTo(vx + 90, vy + 40); c.stroke();
    c.beginPath(); c.arc(vx - 70, vy + 18, 16, 0, 7); c.moveTo(vx - 50, vy + 22); c.lineTo(vx + 20, vy + 22); c.lineTo(vx + 45, vy - 14); c.lineTo(vx + 80, vy + 22); c.stroke();
    c.strokeStyle = c.fillStyle = hot; c.beginPath(); c.moveTo(vx, vy - 30 - al); c.lineTo(vx, vy - 10); c.stroke(); c.beginPath(); c.moveTo(vx - 14, vy - 22); c.lineTo(vx + 14, vy - 22); c.lineTo(vx, vy); c.fill();
  }
  c.fillStyle = '#7F93AA'; c.font = '500 20px system-ui, sans-serif'; c.fillText(C.load, vx - 86, vy + 58);
  c.font = '600 30px system-ui, sans-serif'; c.fillStyle = '#DCE8F5';
  c.fillText(R ? (R.over ? 'RUN HELD' : g < RUN.g - 0.05 ? 'DRIVE LIT · LOAD RISING' : `HOLDING ${RUN.g} g`) : 'DRIVE AT CRUISE', 36, 330);
  c.fillStyle = '#7F93AA'; c.font = '500 24px ui-monospace, monospace'; c.fillText(R ? `T+ ${mmss(R.s.t)}   clock ×${R.speed}` : 'T+ 00:00', 36, 378);
  if (r && r.capability < 0.62) { c.fillStyle = '#FF6B5E'; c.font = '700 30px system-ui, sans-serif'; c.fillText('CREW CAPABILITY LOW', 600, 330); }
  c.fillStyle = '#5B6E84'; c.font = '500 20px system-ui, sans-serif'; c.fillText('TRAINING SIMULATION · research load', 600, 378);
  const SH = D.ship, mn = v => (v / 1e6).toFixed(v < 1e8 ? 1 : 0), need = SH.mass_kg * G0 * g, t = R ? (R.prop || 0) / 1e3 : 0;
  c.fillStyle = need > 2 * SH.jet_power_W / SH.ve * 1.02 ? '#FFB14A' : '#7F93AA'; c.font = '600 27px ui-monospace, monospace';
  c.fillText(`SHIP needs ${mn(need)} MN · has ${mn(2 * SH.jet_power_W / SH.ve)} MN · burned ${t < 100 ? t.toFixed(1) : Math.round(t).toLocaleString('en')} t`, 36, 408);
  const tag = `Training simulation · needs ${mn(need)} MN, the ship has ${mn(2 * SH.jet_power_W / SH.ve)}`, el = $('.b-tag');
  if (el && el.textContent !== tag) el.textContent = tag;                  // the same statement where it can be read at any size
  S.tex.needsUpdate = true;
}
function updateStation(S, R, P, dt) {
  S.t += dt; const g = R ? R.gNow : RUN.base, thrust = clamp(g / RUN.g), ph = ui.phases;
  const depth = P ? P.breath.depth : 1, lift = Math.sin(2 * Math.PI * ph.breath - 0.6);
  S.breathe(clamp(0.5 + 0.5 * depth * lift - 0.35 * clamp((g - 1) / 9)));        // your own chest: shallower and faster under load
  const sink = ui.motion ? 0.022 * clamp((g - 1) / 8) : 0, shake = ui.motion ? 0.0012 * thrust : 0;   // the couch pad gives; the structure hums
  S.camera.position.set(S.eye.x + shake * Math.sin(S.t * 71), S.eye.y - sink + shake * Math.sin(S.t * 93), S.eye.z); S.camera.lookAt(S.look);
  S.me.position.y = -sink * 0.8;
  const k = 9.81 * Math.max(0.05, g) / 0.25; S.swing.v += (-k * Math.sin(S.swing.a) - 0.9 * S.swing.v) * Math.min(dt, 0.03); S.swing.a += S.swing.v * Math.min(dt, 0.03);
  if (ui.motion) S.swing.v += 0.6 * thrust * (Math.sin(S.t * 31) * 0.5) * dt;
  S.tag.rotation.z = S.swing.a; S.tag.rotation.x = C.posture === 'upright' ? -Math.PI / 2 : trimRoom(S.trim || 0);
  // the emergency trim (FX-C1 study): the couch turns head-down on its trunnions at about 2 degrees a second; lying only
  const want = ui.trim && C.posture !== 'upright' ? (D.couch && D.couch.trim_deg) || 6 : 0, was = S.trim;
  S.trim += Math.sign(want - S.trim) * Math.min(Math.abs(want - S.trim), (ui.motion ? 2 : 90) * dt);
  if (S.pano && (S.upright !== (C.posture === 'upright') || S.trim !== was)) { S.upright = C.posture === 'upright'; S.panoTurn(S.upright, trimRoom(S.trim)); }
  S.room.rotation.x = C.posture === 'upright' ? -Math.PI / 2 : trimRoom(S.trim); S.room.position.set(0, C.posture === 'upright' ? 0.75 : 0, C.posture === 'upright' ? 1.75 : 0);
  const heavy = P ? P.heavy : 0; S.hands.forEach((h, i) => { h.rotation.z = ui.motion ? 0.03 * heavy * Math.sin(S.t * 17 + i) : 0; });
  const alarm = R && R.r ? clamp((0.7 - R.r.capability) / 0.25) : 0; S.warn.intensity = 9 * alarm * (0.6 + 0.4 * Math.sin(S.t * 5)); S.key.intensity = 22 - 8 * alarm;
  if ((S.n = (S.n || 0) + 1) % 4 === 0) (told ? drawPlainScreen : drawScreen)(S, R);
}

// ---- the anatomy (anatomy.js): your chest on the couch. The numbers (oxygen, breathing) are the model's; the geometry is ILLUSTRATIVE ----
// closed share of the lung and steady oxygen at load g, from the model's own saturation law (step(): satSS)
function lungState(g, modded) {
  const b = params(modded ? ['breath'] : []).body, gCh = Math.max(1, g), sat = Math.max(20, b.sat_rest - b.sat_a * Math.pow(gCh - 1, b.sat_n));
  return { sat, closed: clamp((b.sat_rest - sat) / 38), vc: clamp(1 - (gCh - 1) / b.vc_k), rr: b.rr_rest + 3.2 * (gCh - 1) };
}
function updateAnatomy(A, dt) {
  const a = ui.anat, modded = ui.mods.includes(C.mod); a.t += dt; a.mod += ((modded ? 1 : 0) - a.mod) * Math.min(1, dt * 1.6);
  const mix = (x, y) => lerp(x, y, a.mod), base = { t: a.t, cut: a.cut || 0, explode: a.explode || 0 };
  const lvl = m => C.base.includes(m) ? 1 : m === C.mod ? a.mod : 0, mods = { vascular: lvl('vascular'), web: lvl('web'), bone: lvl('bone'), metabolic: lvl('metabolic'), neural: lvl('neural') };
  if (C.anat === 'pool' || C.anat === 'organs' || C.anat === 'frame') {
    const up = C.posture === 'upright', th = RUN.theta, p = params(ui.mods), k = clamp((a.load - 1) / (up ? 5 : 8)), T = workFor(ui.mods, a.load, th);
    const L = lungState(up ? 1 : a.load, true), x = { mods, pool: C.anat === 'pool' ? clamp((a.load - 1) / 6) : 0, leak: clamp((a.load - 2.5) / 7) * 0.6, sag: C.anat === 'organs' ? k : 0.3 * k, press: C.anat === 'pool' ? 0 : k };
    A.update({ ...base, load: up ? 1 : a.load, mod: lvl('breath'), closed: L.closed, vc: L.vc, rr: L.rr, hr: 60 + 12 * (a.load - 1), sat: L.sat, heartMod: lvl('heart'), x }, dt, controls);
    const hold4 = Number.isFinite(T) ? (T > 86400 ? `${(T / 86400).toFixed(1)} days` : T > 3600 ? `${(T / 3600).toFixed(1)} h` : mmss(T)) : 'no limit';
    if (C.anat === 'pool') { $('#a-v0').textContent = `${Math.round(15.5 * a.load)} mmHg`; $('#a-v1').textContent = hold4; $('#a-v2').textContent = `× ${p.gain.vascular.toFixed(1)}`; }
    if (C.anat === 'organs') { $('#a-v0').textContent = `${(1.5 * a.load).toFixed(1)} kg`; $('#a-v1').textContent = hold4; $('#a-v2').textContent = `${Math.round(30 * a.load)} mmHg`; }
    if (C.anat === 'frame') { $('#a-v0').textContent = `${Math.round(45 * a.load)} kg`; $('#a-v1').textContent = hold4; $('#a-v2').textContent = `${p.body.motor_g0.toFixed(1)} g`; }
  } else if (C.anat === 'lung') {
    const L0 = lungState(a.load, false), L1 = lungState(a.load, true), closed = mix(L0.closed, L1.closed);
    a.sat = mix(L0.sat, L1.sat); a.rr = L0.rr; a.closed = closed;
    A.update({ ...base, load: a.load, mod: a.mod, closed, vc: mix(L0.vc, L1.vc), rr: a.rr, hr: 60 + 15 * (a.load - 1), sat: a.sat, x: { mods } }, dt, controls);
    $('#a-v0').textContent = `${Math.round(a.sat)} %`; $('#a-v1').textContent = `${Math.round(closed * 100)} %`; $('#a-v2').textContent = `${Math.round(a.rr)} a minute`;
  } else {
    const c0 = columnState(a.load, false), c1 = columnState(a.load, true), pE = mix(c0.pEye, c1.pEye), pH = mix(c0.pHeart, c1.pHeart), vis = mix(c0.vision, c1.vision);
    A.update({ ...base, load: 1, mod: lvl('breath'), closed: 0, vc: 1, rr: 14, hr: mix(c0.hr, c1.hr), sat: 97, pHeart: pH, pEye: pE, vision: vis, think: mix(c0.think, c1.think), heartMod: lvl('heart'), x: { mods } }, dt, controls);
    $('#a-v0').textContent = `${Math.round(pH)} mmHg`; $('#a-v1').textContent = `${Math.round(Math.max(0, pE))} mmHg`; if (C.anat === 'brain') { const T = awakeFor(ui.mods, a.load, 0); $('#a-v0').textContent = `${Math.round(Math.max(0, pE))} mmHg`; $('#a-v1').textContent = `${Math.round(vis * 100)} %`; $('#a-v2').textContent = !Number.isFinite(T) ? 'no limit' : T > 3600 ? `${(T / 3600).toFixed(1)} h` : T > 120 ? mmss(T) : `${Math.round(T)} s`; }
    else $('#a-v2').textContent = `${Math.round(vis * 100)} %${(a.mod > 0.5 ? c1 : c0).awake ? '' : ' · unconscious'}`;
  }
  $('#a-load-o').textContent = `${a.load.toFixed(1)} g`;
}

// ---- living instruments: one strip of traces drawn from the same state the sound plays ----
function drawInstruments(R, P) {
  const cv = $('#b-inst'), box = cv.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1); if (!box.width) return;
  if (cv.width !== Math.round(box.width * dpr)) { cv.width = Math.round(box.width * dpr); cv.height = Math.round(box.height * dpr); }
  const c = cv.getContext('2d'), w = box.width, h = box.height; c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, w, h);
  const r = R && R.r, b = R ? R.p.body : D.body, cols = w < 560 ? 2 : 6, rows = Math.ceil(6 / cols), cw = w / cols, chh = h / rows;
  const font = css('--font') || 'system-ui', ink = css('--ink-strong') || '#E7EDF4', muted = css('--muted') || '#8A9BB0', bad = css('--bad') || '#FF6B5E', good = css('--good') || '#7FD39B', info = css('--info') || '#6FB6E8';
  ui.trace.push({ beat: ui.phases.beat, breath: ui.phases.breath, depth: P ? P.breath.depth : 1, hr: r ? r.hr : b.hr_rest }); if (ui.trace.length > 160) ui.trace.shift();
  const tile = (i, label, value, unit, kind, warn, drawFn) => {
    const x = (i % cols) * cw, y = Math.floor(i / cols) * chh; c.save(); c.translate(x, y);
    c.fillStyle = muted; c.font = `500 11px ${font}`; c.textBaseline = 'top'; c.textAlign = 'left'; c.fillText(label, 10, 6);
    c.fillStyle = warn ? bad : ink; c.font = `600 22px ${css('--mono') || 'ui-monospace'}`; c.fillText(value, 10, 20); const vw = c.measureText(value).width;
    c.fillStyle = muted; c.font = `500 11px ${font}`; c.fillText(unit, 14 + vw, 30);
    c.fillStyle = kind === 'index' ? '#A99BE0' : muted; c.fillText(kind === 'index' ? 'model index' : 'modelled quantity', 10, chh - 16);
    if (drawFn) { c.beginPath(); c.rect(cw * 0.5, 4, cw * 0.5 - 8, chh - 22); c.clip(); drawFn(cw * 0.5, 6, cw * 0.5 - 10, chh - 28); }
    c.restore();
  };
  const wave = (key, shape, color) => (x, y, ww, hh) => { c.strokeStyle = color; c.lineWidth = 1.6; c.beginPath(); ui.trace.forEach((q, i) => { const px = x + ww * i / 160, py = y + hh / 2 - hh * 0.42 * shape(q); i ? c.lineTo(px, py) : c.moveTo(px, py); }); c.stroke(); };
  const pulse = q => { const p = q.beat; return p < 0.06 ? p / 0.06 : p < 0.12 ? 1 - (p - 0.06) / 0.03 : p < 0.2 ? -0.35 + (p - 0.12) * 4.4 : p > 0.32 && p < 0.5 ? 0.22 * Math.sin(Math.PI * (p - 0.32) / 0.18) : 0; };
  const bar = (v, color) => (x, y, ww, hh) => { c.fillStyle = css('--line') || '#223040'; c.fillRect(x, y + hh / 2 - 4, ww, 8); c.fillStyle = color; c.fillRect(x, y + hh / 2 - 4, ww * clamp(v), 8); };
  const sat = r ? r.sat : b.sat_rest, cap = r ? r.capability : 1;
  tile(0, 'Heart rate', String(Math.round(r ? r.hr : b.hr_rest)), '/min', 'q', r && r.hr > 0.9 * b.hr_max, wave('beat', pulse, bad));
  tile(1, 'Breathing', String(Math.round(r ? r.rr : b.rr_rest)), '/min', 'q', r && r.vc < 0.5, wave('breath', q => q.depth * Math.sin(2 * Math.PI * q.breath - 0.6), info));
  tile(2, 'Blood oxygen', String(Math.round(sat)), '%', 'q', sat < 90, bar((sat - 50) / 50, sat < 90 ? bad : good));
  tile(3, 'Pressure at the eye', String(Math.round(r ? r.p_eye : 115)), 'mmHg', 'q', r && r.p_eye < b.p_greyout, bar((r ? r.p_eye : 115) / 130, info));
  const [tl, tv, tk, tw, tf] = C.tile(R, r); tile(4, tl, String(tv), '%', tk, tw, bar(tf, tw ? bad : good));
  tile(5, 'Can do the job', String(Math.round(cap * 100)), '%', 'index', cap < K.OPERATE_CAP + 0.1, bar(cap, cap < K.OPERATE_CAP + 0.1 ? bad : good));
}

// ---- the run ----
function startRun(second) {
  ui.mods = second ? [...C.base, C.mod] : [...C.base]; ui.said.clear();
  const p = params(ui.mods), h = hold(p, RUN.g, RUN.theta);
  ui.run = { p, s: newState(), r: null, gNow: RUN.base, over: null, speed: 1, second, limit: h.operate, prev: ui.results.first ? ui.results.first.t : null };
  setStage(second ? 'burn2' : 'burn1'); show('station');
  say(second ? C.again : C.start, [['Skip ahead', skip, 'quiet']]);
}
const G0 = 9.80665;
// the ship beside the body: thrust for this load on the departure mass, and the reaction mass it burns (jet power fixed, exhaust slowed in a surge)
function shipStep(R, d) { const S = D.ship, F = S.mass_kg * G0 * R.gNow; R.thrust = F; R.prop = (R.prop || 0) + Math.max(F / S.ve, F * F / (2 * S.jet_power_W)) * d; }
function gAt(t) { return t < RUN.lead ? RUN.base : Math.min(RUN.g, RUN.base + (t - RUN.lead) * RUN.onset); }
const done = R => { if (C.until === 'conscious') return !R.s.conscious || R.s.t >= 3600;
  if (R.r.capability < K.OPERATE_CAP && R.lostAt == null) R.lostAt = R.s.t;     // the limit is the moment the work stops; a chapter may show a few seconds more
  return !R.s.conscious || R.s.t >= 3600 || (R.lostAt != null && (R.second || R.s.t >= R.lostAt + (C.linger || 0))); };
function advance(dtReal) {
  const R = ui.run; if (!R || R.over) return;
  const held = R.s.t - (RUN.lead + (RUN.g - RUN.base) / RUN.onset);             // seconds at full load
  R.speed = held < 6 ? 1 : R.second && R.prev && R.s.t > R.prev + 20 ? (C.posture === 'upright' ? 16 : 96) : (C.posture === 'upright' ? 4 : 16);   // real time through the onset, then a compressed clock, always shown
  let dt = dtReal * R.speed; const sub = Math.max(0.1, dt / 30);
  while (dt > 1e-6 && !R.over) {
    const d = Math.min(sub, dt); dt -= d; R.gNow = gAt(R.s.t); R.r = step(R.p, R.s, R.gNow, RUN.theta, d); shipStep(R, d);
    if (done(R)) R.over = { t: R.lostAt ?? R.s.t, why: R.r.worst_channel, conscious: R.s.conscious };
  }
  C.lines(R, held, R.r, R.gNow);
  if (R.over) endRun();
}
function endRun() {
  const R = ui.run; sound.quiet(); ui.results[R.second ? 'second' : 'first'] = { prop: R.prop || 0, t: R.over.t, why: R.over.why, sat: R.r.sat, hr: R.r.hr, vision: R.r.vision };
  if (!R.second) { setStage('limit'); say(C.limit(R.over), [['Look inside', toAnatomy]]); }
  else { setStage('compare'); compare(); }
}
function skip() { const R = ui.run; if (!R || R.over) return; let n = 0; while (!R.over && n++ < 400000) { R.gNow = gAt(R.s.t); const d = R.s.t < 40 ? 0.1 : 0.5; R.r = step(R.p, R.s, R.gNow, RUN.theta, d); shipStep(R, d); if (done(R)) R.over = { t: R.lostAt ?? R.s.t, why: R.r.worst_channel, conscious: R.s.conscious }; } endRun(); }

// ---- the steps of the page: one burn played from one moment to another, or the chest under a chosen load ----
let told = null, nameParts = null;
const CLOSE_LOOK = 0.6;
function tell({ from = 0, to = 0, seconds = 5, rebuilt = false }) {
  startRun(rebuilt); sound.quiet();
  const R = ui.run, until = t => {
    while (R.s.t < t - 1e-9) { const d = Math.min(R.s.t < 40 ? 0.1 : 0.5, t - R.s.t); R.gNow = gAt(R.s.t); R.r = step(R.p, R.s, R.gNow, RUN.theta, d); shipStep(R, d); }
  };
  told = { R, until, at: from, to, rate: (to - from) / seconds };
  until(ui.motion ? from : (told.at = to));
}
function tellInside({ load, rebuilt = false }) {
  told = { inside: true };
  ui.mods = rebuilt ? [...C.base, C.mod] : [...C.base];
  toAnatomy(); ui.anat.goal = load; ui.anat.mod = 0;
}
const workTime = rebuilt => hold(params(rebuilt ? [...C.base, C.mod] : C.base), RUN.g, RUN.theta).operate;
function drawPlainScreen(S, R) {
  const able = !R?.r || R.r.capability >= K.OPERATE_CAP, minutes = Math.floor((R?.s.t ?? 0) / 60);
  drawWeightScreen(S.screen, { g: R ? R.gNow : RUN.base, good: able, status: able ? 'You can do your job' : 'Too tired for your job', time: minutes ? `${minutes} min` : '' });
  S.tex.needsUpdate = true;
}
function look(close) { ui.close = close; if (!close && ui.view === 'anatomy') anatomy.view(C.views, controls); resize(); }
const NAMED = { lung: 'Lungs', heart: 'Heart', head: 'Head' };
function placeNames() {
  const box = $('#b-stage').getBoundingClientRect(), inside = ui.view === 'anatomy';
  nameParts(!inside ? [] : Object.entries(NAMED).map(([layer, name]) => {
    const at = new THREE.Box3().setFromObject(anatomy.layers[layer]).getCenter(new THREE.Vector3()).project(anatomy.camera);
    return { name, x: (at.x + 1) / 2 * box.width, y: (1 - at.y) / 2 * box.height };
  }));
}

// ---- understand, engineer ----
const workCache = new Map();
// how long useful work lasts at a steady load with the Burnmods fitted: the model's own answer (hold()), cached per load step
function awakeFor(mods, g, thetaDeg) {
  const key = `c|${mods.join()}|${g.toFixed(1)}|${thetaDeg}`;
  if (!workCache.has(key)) workCache.set(key, g < 1.05 ? Infinity : hold(params(mods), +g.toFixed(1), thetaDeg).conscious ?? Infinity);
  return workCache.get(key);
}
function workFor(mods, g, thetaDeg) {
  const key = `${mods.join()}|${g.toFixed(1)}|${thetaDeg}`;
  if (!workCache.has(key)) workCache.set(key, g < 1.05 ? Infinity : hold(params(mods), +g.toFixed(1), thetaDeg).operate);
  return workCache.get(key);
}
// the steady state of the head-to-feet blood column at load g: the model stepped for 40 s
const colCache = new Map();
function columnState(g, modded) {
  const key = `${modded ? 1 : 0}:${g.toFixed(1)}`; if (colCache.has(key)) return colCache.get(key);
  const p = params(modded ? [...C.base, C.mod] : [...C.base]), st = newState(); let r;
  for (let i = 0; i < 400; i++) r = step(p, st, Math.min(g, 1 + 0.5 * i * 0.1), 0, 0.1);
  const out = { pEye: r.p_eye, pHeart: r.p_eye + (g > 0 ? column(p.body, g, 0) : 0), vision: r.vision, think: st.conscious ? r.think : 0, hr: r.hr, awake: st.conscious };
  colCache.set(key, out); return out;
}
function toAnatomy() {
  setStage('anatomy'); show('anatomy'); ui.anat.load = 1; ui.anat.step = 0; ui.anat.cut = 0; ui.anat.explode = 0;
  const lv = $('#a-load'); lv.max = C.leverMax; lv.value = 1; $('#a-cut').value = 0; $('#a-explode').value = 0; $('#a-lever').textContent = C.lever; $('#a-hint').textContent = C.hint;
  $('#a-dl').innerHTML = { lung: [['Blood oxygen', 'a-v0', 'ESTIMATE'], ['Lung closed', 'a-v1'], ['Breaths', 'a-v2']], column: [['Pressure at the heart', 'a-v0'], ['Pressure at the eye', 'a-v1'], ['Field of view', 'a-v2']],
    brain: [['Pressure at the eye', 'a-v0'], ['Field of view', 'a-v1'], ['You stay awake for', 'a-v2', 'ESTIMATE']],
    pool: [['Pressure added at your back', 'a-v0', 'DERIVED'], ['You can work for', 'a-v1', 'ESTIMATE'], ['Wear on the vessels', 'a-v2']],
    organs: [['Your liver weighs', 'a-v0', 'DERIVED'], ['You can work for', 'a-v1', 'ESTIMATE'], ['Pressure under your back', 'a-v2', 'ESTIMATE']],
    frame: [['Load on your lowest disc', 'a-v0', 'ESTIMATE'], ['You can work for', 'a-v1', 'ESTIMATE'], ['Arms usable up to', 'a-v2', 'ESTIMATE']] }[C.anat]
    .map(([l, id, cl]) => `<div><dt>${l}${cl ? ` <span class="cls ${cl}">${cl}</span>` : ''}</dt><dd id="${id}"></dd></div>`).join('');
  anatomy.setAxis(C.posture === 'upright' ? 'spine' : 'chest'); anatomy.view(C.views, controls);
  const up = C.posture === 'upright'; $('#a-cut').disabled = up; $('#a-views button[value=slice]').disabled = up;     // the slice plane is fixed to the couch
  anatomy.focus(C.show || ['bone', 'lung', 'heart', 'head', 'flow', 'mod']); $$('#a-layers input').forEach(i => { i.checked = anatomy.layers[i.value].userData.on !== false && anatomy.layers[i.value].visible; });
  ui.steps = C.steps(); anatomyStep();
}
function anatomyStep() {
  const i = ui.anat.step, [text, load] = ui.steps[i]; ui.anat.goal = load;
  say(text, i < ui.steps.length - 1 ? [['Next', () => { ui.anat.step++; anatomyStep(); }]] : [['What do we do about it?', toDiscovery]]);
}
function toDiscovery() {
  setStage('discovery'); const M = D.mods[C.mod];
  $('#b-cards').innerHTML = C.cards(M).map(([h, cl, t]) => `<article><p class="eyebrow">${h} <span class="cls ${cl}">${cl}</span></p><p>${t}</p></article>`).join('') +
    `<article><p class="eyebrow">What changes <span class="cls FICTION">FICTION</span></p><p>${M.how}</p><p class="meta">Price: ${M.cost}</p></article>`;
  say(C.discover, [[`Fit the ${M.name === 'Breath' ? 'Breath Mod' : M.name}`, fit]]);
}
// the journey's body: the Burnmods fitted here travel to the next steps (High-g flight reads them); per browser, never required
function keepStack(mods) { try { const old = JSON.parse(localStorage.getItem('wf-burnstack') || '[]'); localStorage.setItem('wf-burnstack', JSON.stringify([...new Set([...old, ...mods])])); } catch { /* storage blocked */ } }
function fit() {
  setStage('fit'); ui.mods = [...C.base, C.mod]; ui.anat.goal = RUN.g; keepStack(ui.mods);
  say(C.fit, [['Fly the same burn again', () => startRun(true)], [C.before, () => { ui.mods = [...C.base]; }, 'quiet'], [C.after.replace('With the ', ''), () => { ui.mods = [...C.base, C.mod]; }, 'quiet']]);
}
function compare() {
  const a = ui.results.first, b = ui.results.second, M = D.mods[C.mod], capped = b.t >= 3599;
  $('#b-compare').innerHTML = `<h3>The same ${RUN.g} g burn, twice</h3>
<div class="cmp"><div><span>${C.before}</span><b>${mmss(a.t)}</b><i style="width:${Math.max(4, 100 * a.t / b.t)}%"></i><small>${C.stopBefore} · oxygen ${Math.round(a.sat)} %</small></div>
<div><span>${C.after}</span><b>${capped ? 'over 60:00' : mmss(b.t)}</b><i class="mod" style="width:100%"></i><small>${capped ? 'no limit inside the hour' : C.stopAfter || `stopped by ${stopped(b.why)}`} · oxygen ${Math.round(b.sat)} %</small></div></div>
<p class="meta">The ship: holding ${RUN.g} g on the departure mass takes ${Math.round(D.ship.mass_kg * G0 * RUN.g / 1e6).toLocaleString('en')} MN, and today's drive gives ${(2 * D.ship.jet_power_W / D.ship.ve / 1e6).toFixed(1)} MN at its full exhaust velocity. The second run would have burned ${Math.round(b.prop / 1e3).toLocaleString('en')} t of reaction mass. This is a research load, not a Wayfarer flight.</p>
<p class="meta">${C.trust(RUN.g)} Price of the Mod: ${M.cost.toLowerCase()}</p>
<canvas id="b-env" aria-label="Chart: load against the time a person can keep working, before and after the Burnmod"></canvas>
<p>${C.next ? `<button id="b-next">Next chapter: ${CH[C.next].title}</button> ` : '<button id="b-stack">See all seven on one body</button> '}<a class="button${C.next ? ' secondary' : ''}" href="${ENG}">Open the engineering view</a> <button class="secondary" id="b-again">Start this chapter over</button></p>`;
  $('#b-again').onclick = () => chapter(C.mod); if (C.next) $('#b-next').onclick = () => chapter(C.next); else $('#b-stack').onclick = stack;
  say(C.close.length > 2 || !capped ? C.close(a, b, capped) : `An hour, and you are still working. Before, you lasted ${mmss(a.t)}.`);
  requestAnimationFrame(drawEnvelope);
}
// ---- the closing page: all seven on one body, each chapter's limit before and after its Burnmod (the model's hold(), not the flown runs) ----
const fmtT = T => T == null || !Number.isFinite(T) || T >= 3600 ? 'over an hour' : T > 120 ? mmss(T) : `${Math.round(T)} s`;
function stack() {
  const all = [...CH.neural.base, 'neural']; ui.mods = all; ui.run = null; keepStack(all);
  setStage('stack'); show('anatomy'); anatomy.setAxis('chest'); anatomy.view('side', controls); anatomy.focus(['bone', 'lung', 'heart', 'head', 'organs', 'pool', 'flow', 'mod']);
  $$('#a-layers input').forEach(i => { i.checked = anatomy.layers[i.value].visible; }); ui.anat.goal = 6;
  const rows = Object.values(CH).map(c => {
    const th = D.postures[c.posture].theta_deg, f = c.until === 'conscious' ? awakeFor : workFor, a = f([...c.base], c.g, th), b = f([...c.base, c.mod], c.g, th);
    return `<tr><td>${c.n}</td><td><b>${D.mods[c.mod].name}</b></td><td>${c.g} g ${c.posture === 'upright' ? 'sitting up' : 'lying'}</td><td class="num">${fmtT(a)}</td><td class="num">${fmtT(b)}</td></tr>`; }).join('');
  const H = (mods, th, sec) => { let lo = 1.0, hi = 40; for (let i = 0; i < 18; i++) { const m = (lo + hi) / 2, T = hold(params(mods), +m.toFixed(2), th).operate; if (T == null || T >= sec) lo = m; else hi = m; } return lo.toFixed(1); };
  $('#b-compare').innerHTML = `<h3>The Burn Stack: all seven, on one body</h3>
<p>Each Burnmod moved one limit and showed the next. Together they change what a body can fly: lying on a couch, useful work for a minute up to about ${H(all, 90, 60)} g instead of ${H([], 90, 60)} g, and for an hour about ${H(all, 90, 3600)} g instead of ${H([], 90, 3600)} g. Sitting up, a minute at about ${H(all, 0, 60)} g instead of ${H([], 0, 60)} g.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Ch.</th><th>Burnmod</th><th>The burn</th><th>Before it</th><th>With it</th></tr></thead><tbody>${rows}</tbody></table></div>
<p class="meta">Times are the model's working time at each chapter's load and posture (Deep Blood: time awake), with the Burnmods of the earlier chapters fitted and the full load from the first second (the chapters ramp up to it, so their runs last longer). <span class="cls FICTION">FICTION</span> the Burn Stack does not exist; the loads are research loads, not what Wayfarer flies (its cruise burns stay under 0.4 g).</p>
<canvas id="b-env" aria-label="Chart: load against the time a person can keep working, natural human and full Burn Stack"></canvas>
<p><a class="button" href="${ENG}">The whole envelope on Human limits</a> <button class="secondary" id="b-restart">Start again from chapter 1</button></p>`;
  $('#b-restart').onclick = () => chapter('breath');
  say('That is the whole Burn Stack, on one body. Turn it, peel the layers, and pull the load. Every system you met is still there, and so is every limit: they have only moved.');
  requestAnimationFrame(() => drawEnvelope(true));
}
function drawEnvelope(whole) {
  const cv = $('#b-env'); if (!cv) return; const box = cv.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1); cv.width = box.width * dpr; cv.height = box.height * dpr;
  const c = cv.getContext('2d'), w = box.width, h = box.height; c.setTransform(dpr, 0, 0, dpr, 0, 0);
  const L = 44, B = 26, X = t => L + (w - L - 10) * Math.log(clamp(t, 10, 86400) / 10) / Math.log(8640), Y = g => 8 + (h - B - 8) * (1 - Math.log(g / 1.5) / Math.log(20 / 1.5));
  c.font = `11px ${css('--font') || 'system-ui'}`; c.textBaseline = 'middle';
  for (const [t, l] of [[10, '10 s'], [60, '1 min'], [600, '10 min'], [3600, '1 h'], [86400, '1 day']]) { c.strokeStyle = css('--line') || '#223040'; c.beginPath(); c.moveTo(X(t), 8); c.lineTo(X(t), h - B); c.stroke(); c.fillStyle = css('--muted'); c.textAlign = 'center'; c.fillText(l, X(t), h - 12); }
  for (const g of [2, 3, 6, 10, 20]) { c.strokeStyle = css('--line') || '#223040'; c.beginPath(); c.moveTo(L, Y(g)); c.lineTo(w - 10, Y(g)); c.stroke(); c.fillStyle = css('--muted'); c.textAlign = 'right'; c.fillText(g + ' g', L - 6, Y(g)); }
  const curve = (mods, color, width) => { const e = envelope(mods, C.posture); c.strokeStyle = color; c.lineWidth = width; c.beginPath(); let on = false; for (const q of e) { if (q.g < 1.5 || q.g > 20) continue; const t = q.operate ?? 86400 * 60; if (t <= 0) continue; on ? c.lineTo(X(t), Y(q.g)) : c.moveTo(X(t), Y(q.g)); on = true; } c.stroke(); };
  if (whole === true) {
    const all = [...CH.neural.base, 'neural'], P = C.posture; C.posture = 'couch'; curve([], css('--muted') || '#8A9BB0', 2); curve(all, css('--accent') || '#8C83C5', 2.5); C.posture = P;
    c.textAlign = 'left'; c.fillStyle = css('--muted'); c.fillText('natural human, lying', X(14), Y(4)); c.fillStyle = css('--accent'); c.fillText('full Burn Stack, lying', X(700), Y(13)); return;
  }
  curve([...C.base], css('--muted') || '#8A9BB0', 2); curve([...C.base, C.mod], css('--accent') || '#8C83C5', 2.5);
  for (const [k, color] of [['first', css('--muted')], ['second', css('--accent')]]) { const q = ui.results[k]; if (!q) continue; c.fillStyle = color; c.beginPath(); c.arc(X(q.t), Y(RUN.g), 5, 0, 7); c.fill(); }
  c.textAlign = 'left'; c.fillStyle = css('--muted'); c.fillText(C.before.toLowerCase(), X(14), Y(13)); c.fillStyle = css('--accent'); c.fillText(C.after.toLowerCase(), X(700), Y(13)); c.fillStyle = css('--ink'); c.fillText('your two runs', X(Math.max(12, ui.results.first.t)) + 8, Y(RUN.g) - 12);
}

// ---- stage plumbing ----
function show(view) {
  ui.view = view; $('#burn').dataset.view = view; if (controls) controls.enabled = view === 'anatomy';
  applyVision($('#b-gl'), $('#b-veil'), null, false);
}
function chapter(id) {
  C = CH[id] || CH.breath; RUN.g = C.g; RUN.theta = D.postures[C.posture].theta_deg; RUN.onset = C.onset || 0.5; ui.results = {}; colCache.clear();
  $('#b-chapter').textContent = `Chapter ${C.n} of 7: ${C.title}`; $('#b-chap').open = false; $$('#b-chap button').forEach(b => b.setAttribute('aria-pressed', String(b.value === C.mod)));
  ui.anat.mod = 0;
  if ($('#q')?.dataset.mode !== 'steps') try { history.replaceState(null, '', C.n > 1 ? `#${C.mod}` : location.pathname); } catch { /* file preview */ }
  intro();
}
function intro() {
  ui.run = null; ui.mods = [...C.base]; setStage('intro'); show('station'); $('#b-compare').innerHTML = ''; $('#b-cards').innerHTML = '';
  say(C.intro, [['Begin the burn', () => startRun(false)]]);
}
function resize() {
  const cv = $('#b-gl'), box = $('#b-stage').getBoundingClientRect(); if (!renderer || !box.width) return;
  renderer.setPixelRatio(Math.min(box.width < 600 ? 1.5 : 1.75, devicePixelRatio || 1)); renderer.setSize(box.width, box.height, false);
  for (const S of [station, anatomy]) { S.camera.aspect = box.width / box.height; S.camera.fov = (S === station ? stationFov(box.width / box.height) : (box.width < box.height ? 58 : 38)) * (ui.close ? CLOSE_LOOK : 1); S.camera.updateProjectionMatrix(); }
  cv.style.width = '100%'; cv.style.height = '100%';
}
function frame(now) {
  ui.raf = requestAnimationFrame(frame);
  const dt = Math.min(0.1, (now - ui.last) / 1000 || 0); ui.last = now;
  if (told) { if (told.R) { told.at = Math.min(told.to, told.at + dt * told.rate); told.until(told.at); } }
  else if (ui.stage === 'burn1' || ui.stage === 'burn2') advance(dt);
  const R = ui.run, live = R && R.r, P = live ? perceive(R.r, R.s, R.p.body) : null, burning = ui.stage === 'burn1' || ui.stage === 'burn2';
  ui.phases = sound.update(burning ? P : null, burning && R ? clamp(R.gNow / RUN.g) : 0, dt);
  if (ui.view === 'station') { updateStation(station, R, P, dt); applyVision($('#b-gl'), $('#b-veil'), burning || ui.stage === 'limit' ? P : null, ui.vision); renderer.render(station.scene, station.camera); }
  else {
    const a = ui.anat; if (a.goal !== undefined && Math.abs(a.goal - a.load) > 0.01) { a.load += Math.sign(a.goal - a.load) * Math.min(Math.abs(a.goal - a.load), dt * 2.2); $('#a-load').value = a.load; } else a.goal = undefined;
    updateAnatomy(anatomy, dt); controls.update(); renderer.render(anatomy.scene, anatomy.camera);
  }
  if (told && nameParts) placeNames();
  drawInstruments(R, P);
  const fx = $('#b-fx'); if (fx) fx.innerHTML = P && burning ? P.active.map(e => `<li><b>${e.label}</b> <span class="cls ${e.cls}">${e.cls}</span><br><span>${e.why}</span></li>`).join('') : '';
  $('#b-clock').textContent = R ? `Simulated time ${mmss(R.s.t)} · clock ×${R.over ? 0 : R.speed}${R.speed > 1 && !R.over ? ' (sound stays in real time)' : ''}` : 'Simulated time 00:00 · clock ×1';
}
async function boot() {
  D = init(await (await fetch(DATA)).json()); K = D.const;
  try {
    [THREE, { OrbitControls }] = await Promise.all([import('three'), import('three/addons/controls/OrbitControls.js')]);
    renderer = new THREE.WebGLRenderer({ canvas: $('#b-gl'), antialias: true, powerPreference: 'high-performance' });
  } catch (e) { $('#burn').dataset.view = 'none'; $('#b-line').innerHTML = `This device could not start the 3D view. The same model, without the scene, is on the <a href="${ENG}">engineering page</a>.`; window.__burn = { ready: true, failed: String(e) }; return; }
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.15;
  station = buildStation(); anatomy = buildAnatomy(THREE, css('--accent') || '#8C83C5'); renderer.localClippingEnabled = true;
  controls = new OrbitControls(anatomy.camera, $('#b-gl')); controls.target.copy(anatomy.target); controls.minDistance = 0.35; controls.maxDistance = 2.2; controls.enableDamping = true; controls.enabled = false;
  const bodyBounds = new THREE.Box3();
  const view = createViewControls({ THREE, camera: anatomy.camera, controls, canvas: $('#b-gl'), bounds: () => bodyBounds.setFromObject(anatomy.root),
    whole: () => anatomy.view(C.views, controls), meshes: () => [anatomy.root] });
  $('#a-views').before(view.controlRow());
  const tog = (id, key, fn) => { const b = $(id); b.setAttribute('aria-pressed', String(ui[key])); b.onclick = () => { ui[key] = !ui[key]; if (fn) ui[key] = fn(ui[key]); b.setAttribute('aria-pressed', String(ui[key])); }; };
  tog('#t-sound', 'sound', on => sound.enable(on)); tog('#t-voice', 'voice', on => voice.enable(on)); tog('#t-vision', 'vision'); tog('#t-motion', 'motion'); tog('#t-trim', 'trim');
  $('#a-load').oninput = e => { ui.anat.load = +e.target.value; ui.anat.goal = undefined; };
  $$('#a-layers input').forEach(i => { i.onchange = () => anatomy.show(i.value, i.checked); });
  $('#a-cut').oninput = e => { ui.anat.cut = +e.target.value; }; $('#a-explode').oninput = e => { ui.anat.explode = +e.target.value; };
  $$('#a-views button').forEach(b => { b.onclick = () => { anatomy.view(b.value, controls); const c = b.value === 'slice' ? 0.85 : 0; ui.anat.cut = c; $('#a-cut').value = c; }; });
  $('.b-chapters').innerHTML = Object.values(CH).map(c => `<button class="secondary" value="${c.mod}" aria-pressed="false">${c.n}. ${c.title[0].toUpperCase()}${c.title.slice(1)}</button>`).join('');
  $$('#b-chap button').forEach(b => { b.onclick = () => chapter(b.value); });
  addEventListener('resize', resize); resize(); chapter(location.hash.slice(1)); drawScreen(station, null);
  ui.last = performance.now(); ui.raf = requestAnimationFrame(frame);
  window.__burn = { ready: true, ui, skip, startRun, toAnatomy, toDiscovery, fit, chapter, stack, RUN, station, tell, tellInside, workTime, look, drag: view.modeButtons,
    named: place => { nameParts = place; }, tellFreely: () => { told = null; look(false); chapter(C.mod); } };
}
boot();
