# The acceleration couch as a human system (FX-C1)

| Kind | Status | Question | Model base | Open owner questions |
| --- | --- | --- | --- | --- |
| Study | ACTIVE | What couch lets a Wayfarer crew member live, breathe, see, work and get out through the ship's load cases (1.5 G for days, 3 G for an hour, 6 G for ten minutes, 10 G for a minute, the Concept D pair trip)? | main 45ff7f7 (human-acceleration, fortress-qualification) | none blocking |

**Function.** The place where the human limits of `human-acceleration` meet the ship loads of `fortress-qualification`. Each item is
sized against the doctrine levels and ends in a verdict; one part list (couch frame, metres) feeds the Blender variant
`lab/variants/acceleration-couch` and the first-person station on `engineering/burn/`, so the couch is the same object everywhere.
Track F research configuration (Fortress-F); the production berth couches stay as built until a production change.

## Results (`results/couch.json`)

| Item | Verdict | Basis |
| --- | --- | --- |
| Body orientation | QUALIFIED | load straight through the chest; 6 degrees head-down trim for a 10 G emergency (natural crew 55 s of useful work instead of 45 s); bounded at -1 Gz because the model has no head-down harm |
| Load distribution and skin | QUALIFIED with a requirement | moulded shell with gel bladders; 1.5 G for days passes capillary closure under the trunk (42 mmHg against 32), so alternating bladders cycle and the crew turn |
| Head and neck | QUALIFIED | cradle with bolsters; above 2.8 G a 30 degree head turn is not usable, so displays sit in a 15 degree gaze cone |
| Spine | QUALIFIED | carried along its length by the shell; the trim puts it in light traction |
| Limbs and reach | QUALIFIED | whole arm to 1.9 G, forearm to 6.4 G, wrist to 8.5 G; above it a force stick under a resting hand, voice and gaze |
| Restraints and breathing | QUALIFIED | five-point harness off the sternum and belly, 60 mm free chest rise; the 1.4 s shutdown ramp gives no rebound |
| Burn Stack compatibility | QUALIFIED | one couch for every Burnmod; only trim and bladder schedule change |
| Medical access and monitoring | QUALIFIED | fold-down rails, forearm lines through the rests, ECG in the shell, oximetry in the cradle, harness strain for breathing |
| Controls at high G | QUALIFIED | the same three controls at every level |
| Entry, evacuation, recovery | QUALIFIED with a requirement | 40 s strap-in, 52 s burn warning needed; exit under thrust only up to cruise; natural crew recover in 12 to 23 min |
| Couch structure | QUALIFIED | 18.5 kN design load (100 kg + 35 kg at 10 G x 1.4) |
| Medical validation | OPEN (Track R) | model outputs only, nothing tested on people |

## PROTOTYPE and ESTIMATE choices

Segment shares (Dempster, recalled) and contact areas; peak-over-mean factors per surface; the Reswick and Rogers fit (300 mmHg for an
hour); neck, shoulder, elbow and wrist strengths; the -1 Gz trim bound; strap-in and walk times; every part position and size.

## Run

    python3 lab/studies/acceleration-couch/model.py
    python3 -m unittest discover -s lab/studies/acceleration-couch/tests
