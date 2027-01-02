class_name WfAssignments
extends RefCounted
## Short assignments aboard and outside (#252), taken in any order and as often as the visitor likes. Each runs on a practice ship of its own
## that starts the same way every time: the visitor's own visit is set aside whole and given back whole. Nothing is locked and an assignment
## counts for nothing but its own tick. SIMULATION_ONLY.

const ARGUMENT := "--assignment="
const IN_THE_ADDRESS := "-assignment-"
const PANEL := "ui.assignments"
const LEADS_AWAY := ["exc.eva", "exc.helm", "evaops.exit", "evaops.helm", "evaops.scenario", "evaops.backpack", "helm.outside", "helm.inside", "helm.practice"]
const STARTS_AGAIN := ["exc.reset", "evaops.reset", "helm.reset"]
const RESULT_READ_FOR_S := 4.0

const DISTANCE := "distance"

const LIST := [
	{"id": "ball", "icon": "ball", "at": "ring_a", "perspective": "interior", "lesson": "weight", "title": "Drop a ball", "asks": "Where does it land when the floor turns?",
		"why": "The ball keeps the speed the ring gave it and flies straight on. The floor is farther out and moves faster, so its mark runs ahead of the ball.",
		"certainty": "Physics. The ring's size and speed are this ship's design.", "science": ["engineering/human-g/", "Human limits"]},
	{"id": "air", "icon": "leaf", "at": "ring_b", "perspective": "interior", "lesson": "life", "title": "Stop the air unit", "asks": "How long does the garden ring stay fit to live in?",
		"why": "A ring full of air takes our breath for hours before it matters. Heat has no way out but the cooling, so it is felt within minutes.",
		"certainty": "Model: the ring's air as one well mixed room, on a training copy with this ship's design values. Open: how large the surfaces that give the heat off must be."},
	{"id": "fixture", "icon": "inspect", "at": "fixture", "perspective": "exterior", "title": "Check a fixture", "asks": "Is a mount of the Bow Shield sound? The drone looks behind it.",
		"why": "The Bow Shield meets the dust first, and its fixtures carry the panels. A drone gets behind them while you keep hold of the rail.",
		"certainty": "A look, not a load test. The fixtures are this ship's design; the way the work is done is made up for practice.", "science": ["engineering/dust/", "Dust impacts"]},
	{"id": "drone", "icon": "drone_home", "at": "HOME", "perspective": "exterior", "title": "Bring the drone back", "asks": "It drifts away. What does it cost to stop it and bring it home?",
		"why": "Nothing slows the drone but its own gas. Every bit of speed is paid for twice, once to start and once to stop, so a slow way home is a cheap one.",
		"certainty": "Physics: cold gas and momentum. The drone's tank and thrusters are this ship's design.", "science": ["engineering/mission/", "The 0.016 c leg"]},
	{"id": "cooling", "icon": "cold", "at": "blade", "perspective": "helm", "title": "Find the cold blade", "asks": "One of three blades stops cooling. Fly on slower, or go and look?",
		"why": "The drive's heat can only leave as light from the blades. With one blade less the engine has to run slower, or the lithium gets too hot.",
		"certainty": "Simple model, made-up fault. Design target: how little of the drive's heat reaches the ship. Research has not shown this yet.",
		"science": ["engineering/fusion/", "Energy budget"]},
	{"id": "burn", "icon": "flame", "at": "burn", "perspective": "helm", "group": DISTANCE, "title": "A first burn", "asks": "How much speed does an hour of the engine buy?",
		"why": "The engine throws out little matter, very fast. The push is soft but lasts, so speed comes from time. In space nothing slows the ship: stopping costs a burn as well.",
		"certainty": "Our flight model with this ship's masses and thrust. Design target: the exhaust speed, which no engine has shown. A training burn, not the ship's First Ignition.",
		"science": ["engineering/burn/", "The Burn"]},
	{"id": "delay", "icon": "dish", "at": "delay", "perspective": "helm", "group": DISTANCE, "title": "Ask the Earth", "asks": "Does the answer come before it is too late?",
		"why": "A radio call travels at the speed of light and not a bit faster. Beyond the Moon nobody can steer the ship from the Earth, so it needs a crew that may decide.",
		"certainty": "Physics: the light time. The places are where this model has the planets on the day the ship leaves. The faults are made up; how long each may last comes from the ship's own models, in which the ring's air is one well mixed room."},
	{"id": "sunlight", "icon": "sunlight", "at": "sunlight", "perspective": "helm", "group": DISTANCE, "title": "Live on sunlight", "asks": "How large would the solar panels have to be out there?",
		"why": "Sunlight spreads over a larger and larger sphere. Twice as far out, a quarter is left; at 3,000 times the Earth's distance, a nine millionth. So the ship carries its own fire.",
		"certainty": "Measured: the sunlight near the Earth. Physics: how it thins. Estimates: solar cells that keep 30 %, though real ones do worse in faint light, and the power the coasting ship needs."},
	{"id": "return", "icon": "return", "at": "return", "perspective": "helm", "group": DISTANCE, "title": "Come home again", "asks": "How fast may we fly out and still come back?",
		"why": "The first burn has to push the propellant of all the later ones. Fly out twice as fast, and the tanks are empty where the way home begins.",
		"certainty": "Physics: the rocket equation, on a straight way at full thrust. Design targets: the exhaust speed and the tanks. Left out: any reserve, food, wear, repairs and dust. A trip that closes here is not yet a trip that can be flown.",
		"science": ["engineering/mission/", "The 0.016 c leg"]},
	{"id": "dust", "icon": "grain", "at": "dust", "perspective": "helm", "group": DISTANCE, "title": "A grain of dust", "asks": "What does a grain do at the speed of our cruise?",
		"why": "Energy grows with the square of the speed. Ten times faster means a hundred times the energy, so a grain nobody would feel becomes a blow.",
		"certainty": "Physics: the energy. Walls of this kind have been tested to about 10 km/s, and the ship cruises 480 times faster. Beyond the tests every rule is a guess, in both directions. How much dust there is on the way is an estimate as well.",
		"science": ["engineering/dust/", "Dust impacts"]},
]

static func of(id: String) -> Dictionary:
	for job in LIST:
		if job["id"] == id:
			return job
	return WfStormPractice.of(id)

static func offered(group := "") -> Array:
	return LIST.filter(func(job): return job.get("group", "") == group and _can_be_done(job))

static func _can_be_done(job: Dictionary) -> bool:
	match job["perspective"]:
		"interior": return WfHabitatMentor.available()
		"helm": return WfFlightExercise.available() if job.get("group", "") == DISTANCE else WfCoolingExercise.available()
	return true

static func under_way() -> String:
	return str(WfSession.assignments.get("under_way", ""))

static func running(id: String) -> bool:
	return under_way() == id

static func at_the_helm() -> bool:
	return of(under_way()).get("perspective", "") == "helm"

static func group() -> String:
	return of(under_way()).get("group", "")

static func finished() -> bool:
	return under_way() != "" and WfSession.assignments.has("seen")

static func lesson() -> String:
	return of(under_way()).get("lesson", "")

static func times_done(id: String) -> int:
	return int((WfSession.assignments.get("done", {}) as Dictionary).get(id, 0))

# Beginning, starting again, ending ----------------------------------------------------------------------------------------------------------

static func begin(id: String) -> void:
	WfSession.leave_for(of(id)["perspective"], _set_up.bind(id))

static func begin_again() -> void:
	begin(under_way())

static func end() -> void:
	WfSession.leave_for(WfSession.assignments["free"]["perspective"], _give_back)

static func _set_up(id: String) -> void:
	var all := WfSession.assignments
	if not all.has("free"):
		all["free"] = WfSession.visit()
		if all["free"]["perspective"] == "":
			all["free"]["perspective"] = of(id)["perspective"]
	all["under_way"] = id
	all.erase("seen")
	all.erase(WfStormPractice.KEPT_AS)
	WfSession.take_up_visit(_practice_visit(id))
	if WfStormPractice.under_way():
		WfStormPractice.begin()

static func _give_back() -> void:
	var all := WfSession.assignments
	WfSession.take_up_visit(all["free"])
	WfSession.assignments = {"done": all.get("done", {})}

# A spacewalk while the visitor's own ship is under power --------------------------------------------------------------------------------------

## The page's start buttons outside open the spacewalk also when the visitor's voyage has its engine on: it goes out from a ship at rest,
## and the voyage waits whole until the visitor goes inside or opens another start.
static func go_out_from_a_ship_at_rest() -> void:
	var spacewalk := WfSession.spacewalk
	WfSession.assignments["free"] = WfSession.visit().merged({"perspective": "interior"}, true)
	WfSession.take_up_visit({"spacewalk": spacewalk})

static func goes_out_from_a_ship_at_rest() -> bool:
	return under_way() == "" and WfSession.assignments.has("free")

static func _back_to_the_voyage() -> void:
	WfSession.assignments["free"]["spacewalk"] = WfSession.spacewalk
	_give_back()

static func _practice_visit(id: String) -> Dictionary:
	match id:
		"air": return {"walk": _beside_the_levers()}
		"fixture": return {"inspection": {"steps": {"select": 0.0, "suit": 0.0}, "egress": true}}
		"cooling": return {"practice": {"runs": times_done(id)}}
	return WfStormPractice.practice_visit(id) if of(id).get("group", "") == WfStormPractice.GROUP else {}

const BESIDE_THE_ENGINEER_M := 1.6

static func _beside_the_levers() -> Dictionary:
	var places: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(WfHabitatMentor.PLACES))
	var engineer: Vector3 = WfDeckPerson.stand_in(places, "life")["at"]
	var at := engineer.rotated(Vector3.RIGHT, BESIDE_THE_ENGINEER_M / Vector2(engineer.y, engineer.z).length())
	var toward := engineer - at
	return {"on": "RING_A", "at": [at.x, at.y, at.z], "heading": [toward.x, toward.y, toward.z]}

## The page or the command line opened the ship: the assignment it names begins, or goes on after a reload; without one the visit goes on.
static func opened_by_the_page(left_from: String) -> void:
	var asked := _requested()
	if goes_out_from_a_ship_at_rest():
		_back_to_the_voyage()
	if asked == under_way() and (asked == "" or WfWebPage.reloaded() and not finished()):
		return
	if asked == "":
		var own_visit_left_from: String = WfSession.assignments["free"]["perspective"]
		_give_back()
		WfSession.goes_on_in = own_visit_left_from if WfWebPage.goes_on(own_visit_left_from) else ""
		if WfSession.goes_on_in == "":
			WfSession.airlock = {}
		return
	if left_from != "" and not WfSession.assignments.has("free"):
		WfSession.assignments["free"] = WfSession.visit().merged({"perspective": left_from}, true)
	_set_up(asked)

static func _requested() -> String:
	var asked := WfWebPage.assignment()
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with(ARGUMENT):
			asked = argument.trim_prefix(ARGUMENT)
	var opens_in := ["", of(asked).get("perspective", "none")] + (["interior"] if of(asked).get("group", "") == WfStormPractice.GROUP else [])
	return asked if WfWebPage.requested() in opens_in else ""

static func address(start_variant: String) -> String:
	return IN_THE_ADDRESS.trim_prefix("-") + under_way() if under_way() != "" else start_variant

# While one is under way ---------------------------------------------------------------------------------------------------------------------

## What the visitor has just brought about, in words; the first time in a run it counts as done.
static func finish(seen: String) -> void:
	if not finished():
		var done: Dictionary = WfSession.assignments.get_or_add("done", {})
		done[under_way()] = times_done(under_way()) + 1
	WfSession.assignments["seen"] = seen
	WfSession.publish()

## Outside there is no card to answer: the panel comes by itself once the result has been read on the display.
static func finish_outside(seen: String) -> void:
	finish(seen)
	await WfSession.get_tree().create_timer(RESULT_READ_FOR_S, false).timeout
	if finished():
		WfInput.touch.open_assignments()

## An act that would leave the assignment or its start asks first.
static func takes(id: String) -> bool:
	if under_way() == "" or WfStormPractice.is_on_the_way(id):
		return false
	if id in STARTS_AGAIN:
		begin_again()
	elif id in LEADS_AWAY:
		WfInput.touch.open_assignments()
	return id in STARTS_AGAIN + LEADS_AWAY

static func on_screen(state: Dictionary) -> Dictionary:
	if under_way() == "" or state.is_empty():
		return state
	var stays := func(row): return not row[0] in LEADS_AWAY or WfStormPractice.is_on_the_way(row[0])
	if state.has("menu"):
		state["menu"] = state["menu"].filter(stays)
	return state

# Words --------------------------------------------------------------------------------------------------------------------------------------

static func title() -> String:
	return of(under_way()).get("title", "")

static func goal_line() -> String:
	if WfStormPractice.under_way():
		return WfStormPractice.goal_line()
	return "%s · %s   %s" % [title(), "done" if finished() else of(under_way())["asks"], "[" + WfInput.label(PANEL) + "]"]

static func arrival_line() -> String:
	if goes_out_from_a_ship_at_rest():
		return "Your voyage waits with its engine on. This spacewalk goes out from a ship at rest."
	return "%s. This is a practice ship; your own visit waits." % title() if under_way() != "" else "Your own visit goes on where you left it."

static func list_words(of_group := "") -> String:
	return "A few minutes each, in any order, on a practice ship. Your own visit waits as it is." if of_group == "" else "Set one thing, see what follows, try again. On a practice ship at the helm; your own flight waits."

static func words() -> String:
	return WfSession.assignments["seen"] if finished() else of(under_way())["asks"]

static func science() -> Array:
	return of(under_way()).get("science", [])

static func explanation() -> String:
	return "%s\n\n%s" % [of(under_way())["why"], of(under_way())["certainty"]]
