"""The public name and one-sentence summary of every lab record (issue 08 of the 2026-12-23 visitor review).

lab/README.md and the NOTES.md files keep their working wording and codes; visitors read these. A record without a line here falls back
to its NOTES.md heading, so a new entry still publishes. Records in SITE study this website and its simulations, not the ship.
"""
import cabin_air


def hours_of_air(people):
    """Hours from the target carbon dioxide level to its limit in one sealed ring with its air cleaner stopped."""
    ring = {**cabin_air.params(), 'occupants': people}
    return cabin_air.hours_between(ring, ring['co2_target'], ring['co2_max'])


RECORDS = {
    'fiji-drive-architecture': ('The four-engine Fiji Drive', 'How the Fiji Drive fits a 356 m ship with a limit of 390 m, and why it became four engines in a crown.'),
    'fdp1': ('A single pulsed fusion drive', 'An earlier drive with one large magnetic nozzle that burns fuel pellets behind the ship.'),
    'fortress': ('The braced ship for hard burns', 'A carbon-fibre core inside the ship that could carry far harder pushes.'),
    'acceleration-couch/variant': ('The acceleration couch in its berth', 'The couch placed in a crew berth, checked for room and access.'),
    'acceleration-couch/study': ('Designing the acceleration couch', 'How a couch holds a body through a hard burn: position, harness, displays, care and getting out.'),
    'fiji-exhaust-modes': ('An engine nozzle with two shapes', 'The last nozzle ring slides between a narrow exhaust for pushing and a wide one for braking.'),
    'eye-lance-modes': ('Turrets that look past the shield', 'Telescope turrets that swing out past the bow, and a dust lance that extends from the stern.'),
    'mission-replay': ('One leg at 0.016 c, minute by minute', 'Speed up, coast, turn round and brake on one clock, with the dust each face meets.'),
    'brow-eye-closure': ('Closing the bow shield', 'The telescopes move out of the bow shield into turrets, so the shield has almost no openings left.'),
    'habitat-crown-bracing': ('Bracing the engines', 'A girder that spreads the push of four engines over the hull, and more room around the habitat rings.'),
    'dpa-integration': ('Do the dust defences fit together?', 'They fit the ship, but they do not yet protect it well enough to adopt.'),
    'dust-protection-system': ('One plan for dust protection', 'Layers of passive armour first, and nothing counted that nobody has shown to work.'),
    'whole-ship-dust-protection': ('Dust protection on the whole ship', 'Shields, skirts, engine armour and a detection net placed on the actual ship.'),
    'dust-protection-engine-thermal': ('Can the stern shield live beside the engines?', 'It sits in the light of the exhaust and survives only while the engine curtain works.'),
    'crown-structural-reverification': ('Checking the engine frame again', 'The engine frame carries its loads, but it has to be heavier than first planned.'),
    'reconciled-wayfarer': ('All candidate changes in one ship', 'The closed bow, the engine girder and the dust protection combined into one consistent ship.'),
    'fiji-drive': ('The first Fiji Drive designs', 'Early versions of the drive, replaced by later work.'),
    'redesign-layout': ('A ship with split fuel storage', 'A 343.5 m layout with its tanks in two groups, replaced by the present tank farm.'),
    'four-burn-mission': ('What it takes to go and come back', 'Which drive and which ship could fly four burns at 0.016 c.'),
    'graded-thermal-blade': ('The radiator blades', 'How much sky each part of a radiator blade really sees.'),
    'fdp1-requirements': ('Eleven open problems of a fusion drive', 'Where the single-nozzle drive fails, and by how much.'),
    'breakthrough-lab': ('Which breakthroughs would be enough?', 'The smallest sets of assumed breakthroughs that make the drive work.'),
    'assembly-sequence': ('How the ship is assembled', 'The order in which the ship could be built at Luna Yard, and one part followed from the Moon to service.'),
    'deadship': ('Restarting a dead ship', f'Everything stops. With all twelve people in one habitat ring the air stays good for {hours_of_air(12):.1f} hours. The training scenario has six people there, which gives {hours_of_air(6):.1f} hours.'),
    'ignition-failures': ('What breaks at ignition', 'The compact engine switched on with measured physics, and the order in which it fails.'),
    'dust-impacts': ('What dust does at speed', 'Single grains and whole trips through the dust of the solar system.'),
    'fuel-propellant': ('Fuel and propellant lines', 'Whether tanks, lines and engines connect, and come apart again for engine removal.'),
    'external-pulse': ('Pushing the ship from outside', 'Pusher plates and remote fields compared for a trip at 0.016 c. None is worth building.'),
    'halo-vertex': ('Engines on rings far behind the ship', 'Four magnetic rings about two kilometres aft. Rejected: still too heavy.'),
    'vertex-closure': ('Can the compact engine fly the mission?', 'No: every consistent version comes out far heavier than the target.'),
    'accelerator-fusion': ('Fusion with a particle accelerator', 'Could beams of single nuclei replace the hot plasma? No: scattering, crowding and heat rule it out.'),
    'selective-fusion': ('A cleaner fusion burn', 'How far fuel mix, aligned nuclei and hot ions can cut neutrons and X-rays.'),
    'fusion-ignition': ('From one nucleus to a running engine', 'The models behind the end-to-end fusion drive simulation.'),
    'vertex-compact-engine': ('The compact engine and its heat', 'Can it reject its heat and reach the exhaust speed? Not yet.'),
    'human-acceleration': ('How much acceleration a body can take', 'Limits from centrifuge tests, and what the seven Burnmods, changes to the body, would have to do.'),
    'fortress-envelopes': ('What holds the ship back today?', 'The acceleration limit of the structure, the drive, the radiators and the crew, side by side.'),
    'fortress-architecture': ('What a 10 g ship costs', 'The extra mass of a ship laid out for hard burns, load by load.'),
    'fortress-propulsion': ('A drive for hard burns', 'What the drive and the radiators must do for cruising, short surges and days of thrust.'),
    'wsi-architecture': ('The ship as a whole', 'How systems and structure were brought together into the ship shown today.'),
    'ship-systems-architecture': ('Which systems does the ship need?', 'Missing ship systems, and where they fit.'),
    'primary-structural-architecture': ('The load-carrying structure', 'The main frame of the ship: materials, members and margins.'),
    'fortress-manoeuvre': ('Dodging at 0.016 c', 'What an emergency push buys a ship of this size, and whether the crew keeps control.'),
    'fortress-wsi': ('Hard burns on today\'s ship', 'Which kind of structure would carry surge and emergency loads best.'),
    'fortress-sprint': ('Three g for days', 'What it would take to hold 3 g for days, and what it would cost elsewhere.'),
    'fortress-flight': ('Ship, body and pilot in one loop', 'Does the pilot decide the outcome of an emergency?'),
    'sustained-burn': ('Living under thrust', 'The load at which a crew can live and work for days on end.'),
    'first-ignition': ('How a fusion drive could run away', 'A drive that heats itself until its lattice saturates, without breaking physics.'),
    'burn-campaign': ('When one manoeuvre is not enough', 'Several burns and a repair by hand: where the body decides, and where the ship does.'),
    'fortress-topology': ('A lighter braced core', 'The same strength with less mass, by a better layout of struts.'),
    'fortress-qualification': ('Does the braced ship hold?', 'Yes, with conditions: joints, tanks and engine trips checked together.'),
    'first-ignition-d': ('A runaway on the four-engine ship', 'What a runaway drive would do to the ship shown today, and how long there is to stop it.'),
    'fortress-s': ('Is 3 g for days worth it?', 'No: power and heat rule it out, and it would shorten the trip by less than one percent.'),
    'human-sensitivity': ('How sure are the body limits?', 'Every estimated number moved up and down to see which statements survive.'),
    'mat2-evidence': ('Testing a mixed-material frame', 'Whether carbon fibre and metal together save the mass they promise.'),
    'hardening-reconcile': ('Strengthening the drawn ship', 'The frame as drawn now carries the push of its own engines.'),
    'mat2-integration': ('A lighter frame for the ship', 'What the mixed-material frame would save, and what it still cannot carry.'),
    'directional-protection': ('Dust from the wrong side', 'How the ship should protect itself when it flies engine first to brake.'),
    'production-integration': ('Drawing the combined ship', 'How the candidate changes were built into the 3D model behind this site.'),
    'mobile-runtime': ('The walk on a phone', 'Two ways of running the walk through the ship in a mobile browser, compared.'),
    'flight-state': ('The flight computer behind the simulations', 'One flight from Earth to Mars, with an earlier and heavier design of the ship, calculated without pictures to prove that the site\'s flight model is exact.'),
    'connected-experience': ('One path through the site', 'Overview, construction, walk, spacewalk and flight checked as one visit.'),
    'route-lighting': ('Lamps along the walk', 'The way from the habitat ring to the work station, lit by its own lamps.'),
    'apprenticeship-acceptance': ('The trainee route on a phone', 'From the Moon through Luna Yard and the ship to the helm, with a lost network and an impatient thumb.'),
    'viewer-performance': ('A faster Ship 3D', 'Where the 3D ship spends its time, and what takes that work away without changing the picture.'),
    'journey-streaming': ('Shorter waits between the experiences', 'Where a visit waits on the way from the walk to the spacewalk and the helm.'),
    'wayfarer-science-coherence': ('Do the science pages agree?', 'Every number on the site checked against the ship\'s formulas and public sources.'),
    'neutron-energy': ('How much energy leaves as neutrons?', 'Why two shares were shown for one drive, and which one counts for the heat.'),
    'dust-shield-validity': ('How far tests support the dust shield', 'Shields are tested at speeds hundreds of times lower than the cruise, so the counts at cruise speed are open.'),
}
PICTURES = {       # record: the project picture that shows its subject (web/thumbs/)
    'fiji-drive-architecture': 'sim-fiji', 'fdp1': 'sim-compare', 'fortress': 'sim-fortress', 'acceleration-couch': 'sim-burn',
    'fiji-exhaust-modes': 'sim-fiji', 'eye-lance-modes': 'sim-protection', 'mission-replay': 'sim-mission', 'brow-eye-closure': 'exterior',
    'habitat-crown-bracing': 'engines', 'dpa-integration': 'sim-protection', 'dust-protection-system': 'sim-protection',
    'whole-ship-dust-protection': 'ship-3d', 'dust-protection-engine-thermal': 'sim-protection', 'crown-structural-reverification': 'engines',
    'reconciled-wayfarer': 'ship-3d', 'fiji-drive': 'sim-fiji', 'redesign-layout': 'ship-side', 'four-burn-mission': 'sim-mission',
    'graded-thermal-blade': 'radiators', 'fdp1-requirements': 'sim-compare', 'breakthrough-lab': 'sim-lab', 'assembly-sequence': 'sim-build',
    'deadship': 'aboard-inside', 'ignition-failures': 'sim-ignition', 'dust-impacts': 'sim-dust', 'fuel-propellant': 'ship-3d',
    'external-pulse': 'ship-side', 'halo-vertex': 'ship-side', 'vertex-closure': 'sim-ignition', 'accelerator-fusion': 'sim-fusion',
    'selective-fusion': 'sim-fusion', 'fusion-ignition': 'sim-fusion-ignition', 'vertex-compact-engine': 'sim-ignition',
    'human-acceleration': 'sim-human-g', 'fortress-envelopes': 'sim-fortress', 'fortress-architecture': 'sim-fortress',
    'fortress-propulsion': 'sim-fiji', 'wsi-architecture': 'ship-3d', 'ship-systems-architecture': 'aboard-inside',
    'primary-structural-architecture': 'sim-build', 'fortress-manoeuvre': 'sim-flight', 'fortress-wsi': 'sim-fortress',
    'fortress-sprint': 'sim-human-g', 'fortress-flight': 'sim-flight', 'sustained-burn': 'sim-human-g', 'first-ignition': 'sim-first-ignition',
    'burn-campaign': 'sim-flight', 'fortress-topology': 'sim-fortress', 'fortress-qualification': 'sim-fortress',
    'first-ignition-d': 'sim-first-ignition', 'fortress-s': 'sim-fortress', 'human-sensitivity': 'sim-human-g', 'mat2-evidence': 'sim-build',
    'hardening-reconcile': 'sim-build', 'mat2-integration': 'sim-build', 'directional-protection': 'sim-protection',
    'production-integration': 'ship-3d', 'mobile-runtime': 'aboard-inside', 'flight-state': 'sim-mission', 'connected-experience': 'aboard-inside',
    'route-lighting': 'aboard-inside', 'apprenticeship-acceptance': 'luna-yard', 'neutron-energy': 'sim-fusion', 'dust-shield-validity': 'first-look',
}
SITE = {'production-integration', 'mobile-runtime', 'flight-state', 'connected-experience', 'route-lighting', 'apprenticeship-acceptance',
        'viewer-performance', 'journey-streaming'}
STATUS = {'ACTIVE': 'open', 'PARKED': 'parked', 'SUPERSEDED': 'replaced', 'PROMOTED': 'in the ship'}


def record(entry):
    """(title, summary) of a lab entry for visitors, or None where it has no line yet."""
    name = entry['folder'].name
    return RECORDS.get(f'{name}/{entry["kind"].lower()}') or RECORDS.get(name)


def picture(entry):
    return PICTURES.get(entry['folder'].name, 'ship-3d')


def status(entry):
    return STATUS.get(entry['status'].split()[0], entry['status'].split()[0].lower())
