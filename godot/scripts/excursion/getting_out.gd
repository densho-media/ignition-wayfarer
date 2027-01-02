class_name WfGettingOut
extends WfTrainingConsole
## Practising the way out of the spine's heart (#458, -- --with-getting-out): four short practices on a cut-open drawing of it. The visitor picks a door, a
## valve or a way on the drawing; the air, the smoke and the weight answer by themselves, and the clock stands while nobody does anything.
## SIMULATION_ONLY: nothing of it reaches the walk, its doors or what is kept of a visit.

const PART := "getting-out"
const DOES := "does"
const PLAYS_TIMES_AS_FAST := 12.0
const MOVES_M_S := 7.0
const FALLS_IN_S := 1.2
const DIMMED := 0.35
const MINUTE_S := 60.0
const PRACTICES := {
	"blocked": {"name": "The trunk is blocked", "icon": "shut", "spot": "H3", "task": "Something is stuck in the hatch ahead. Find the way to the front, and leave the refuge safe behind you."},
	"smoke": {"name": "Smoke next door", "icon": "flame", "spot": "STORE", "task": "The storeroom burns, and its smoke fills the trunk. Get to the front, and keep the others' air clean."},
	"air": {"name": "The trunk loses its air", "icon": "fan", "spot": "MIDDLE", "task": "A hole in the trunk, and the hatch ahead fell shut. Get to the front, and keep the others' air."},
	"carry": {"name": "Bring somebody out", "icon": "people", "spot": "DUMMY", "task": "A practice dummy in a suit, two hands and a line. Bring it to the airlock."}}
const DOORS := {"R": "the refuge door", "H3": "the trunk hatch", "L1": "the first lock door", "L2": "the second lock door"}
const WAYS := {"REFUGE": "Into the refuge", "MIDDLE": "Into the trunk", "LOCK": "Into the lock", "FRONT": "Through the gallery"}
const HANDLING := {
	"tie the line": ["Tie the line to both of you", "tether"], "push gently": ["Push off gently", "float"], "push hard": ["Push off hard", "run"],
	"push on": ["Go on, it is not far", "float"], "hold": ["Hold it with your hand", "hands"], "to the rail": ["Tie it to the rail", "tie"],
	"wait": ["Wait for the engine", "clock"], "untie": ["Untie it and climb on", "ladder"], "ease": ["Ask the helm to ease the engine", "helm"]}

var air: WfGettingOutAir
var carry: WfGettingOutCarry = null
var practice := ""
var carried_m := 0.0
var fallen_share := 0.0
var _plays := false

static func of(layer: CanvasLayer) -> WfGettingOut:
	if not WfTrial.on(PART):
		return null
	var model := WfGettingOutAir.load_package()
	if model == null:
		return null
	var made := WfGettingOut.new(model)
	made.stand_over(layer)
	made.show_the_practices()
	return made

func _init(model: WfGettingOutAir) -> void:
	super()
	air = model
	air.begin("blocked")
	left_by_key.connect(step_back)

func step_back() -> void:
	if practice == "":
		close()
	else:
		show_the_practices()

func press_the_chosen() -> void:
	var chosen := index_in_focus()
	(_choices[maxi(chosen, 0)] as WfMenuPlace).pressed.emit()

func is_playing() -> bool:
	return _plays

func ending() -> String:
	return "" if practice == "" else carry.ending if carry != null else air.state["ending"]

func went_well() -> bool:
	return ending() == WfGettingOutAir.OUT

# ---- the pages ---------------------------------------------------------------------------------------------------------------------------------

func show_the_practices() -> void:
	practice = ""
	carry = null
	_plays = false
	var choices := []
	for id in PRACTICES:
		var one: Dictionary = PRACTICES[id]
		choices.append([WfMenuPlace.make(one["name"], one["icon"], one["spot"]), begin_practice.bind(id)])
	_show_choices("Getting out", "Four ways the heart of the spine can turn against you, on a practice ship. Nothing here touches your visit.", choices)

func begin_practice(id: String) -> void:
	practice = id
	_plays = false
	carried_m = 0.0
	fallen_share = 0.0
	carry = WfGettingOutCarry.new(air.p["carry"]) if id == "carry" else null
	if carry == null:
		air.begin(id)
	_show_the_turn("")

func _show_the_turn(what_happened: String) -> void:
	if ending() != "":
		_show_the_ending()
		return
	var choices := _handling() if carry != null else _doors_and_ways()
	if carry == null and air.danger() != "":
		choices.append(_choice(WfMenuPlace.make("Wait a minute", "clock"), "wait"))
	choices.append([WfMenuPlace.make("Start again", "again"), begin_practice.bind(practice)])
	choices.append([WfMenuPlace.make("Other practices", "back"), show_the_practices])
	var task: String = PRACTICES[practice]["task"]
	_show_choices(PRACTICES[practice]["name"] + _clock(), task if what_happened == "" else what_happened, choices)

func _show_the_ending() -> void:
	var choices := [[WfMenuPlace.make("Try again", "again", "", "", WfMenuPlace.Tone.MAIN), begin_practice.bind(practice)], [WfMenuPlace.make("Other practices", "back"), show_the_practices]]
	_show_choices(("You are out" if carry == null else "At the airlock") + _clock() if went_well() else "Not like this", _why(), choices)
	title.add_theme_color_override("font_color", WfMenuLook.HERE if went_well() else WfMenuLook.WARNING)

func _clock() -> String:
	return "" if carry != null or air.state["clock_s"] == 0.0 else " · %d:%02d" % [int(air.state["clock_s"] / MINUTE_S), int(fmod(air.state["clock_s"], MINUTE_S))]

func _show_choices(head: String, said: String, choices: Array) -> void:
	title.add_theme_color_override("font_color", WfMenuLook.INK)
	show_page(head, said, WfGettingOutPicture.new(self), choices + [[WfMenuPlace.make("Close", "close", CLOSE), close]])
	if not WfInput.uses_touch_labels():
		tell_keys("[Left arrow] [Right arrow] [Up arrow] [Down arrow] choose   [%s] do it   [Esc] %s" % [WfInput.label("exc.use"), "close" if practice == "" else "back"])
	choose(0)

func _doors_and_ways() -> Array:
	var choices := []
	for door in air.doors_of(air.state["at"]):
		if not DOORS.has(door):
			continue
		var named: String = DOORS[door]
		if air.is_open(door):
			var beyond := air.beyond(door, air.state["at"])
			choices.append(_choice(WfMenuPlace.make(WAYS[beyond], "float", beyond), "go " + beyond))
			choices.append(_choice(WfMenuPlace.make("Shut " + named, "shut", door), "shut " + door))
		elif air.is_level(door) or air.is_jammed(door):
			choices.append(_choice(WfMenuPlace.make("Open " + named, "hands", door), "open " + door))
		else:
			choices.append(_choice(WfMenuPlace.make("Let air through " + named, "fan", door, "pressed shut with %s kN" % _small(air.presses_kn(door))), "level " + door))
	return choices

func _handling() -> Array:
	return carry.can_do().map(func(what): return _choice(WfMenuPlace.make(HANDLING[what][0], HANDLING[what][1], "DUMMY"), what))

func _choice(place: WfMenuPlace, what: String) -> Array:
	place.set_meta(DOES, what)
	return [place, act.bind(what)]

static func _small(amount: float) -> String:
	return "%.1f" % amount if amount < 9.95 else str(roundi(amount))

# ---- doing it ----------------------------------------------------------------------------------------------------------------------------------

func act(what: String) -> void:
	if _plays:
		return
	_plays = true
	if carry != null:
		carry.do(what)
	else:
		air.start(what)
	for place in map.places():
		if place.spot != CLOSE:
			place.modulate.a = DIMMED

func _process(dt: float) -> void:
	super(dt)
	if not visible:
		return
	keep_layout()
	if not _plays:
		return
	if carry != null:
		_play_the_carry(dt)
	else:
		air.go_on(maxi(roundi(dt * PLAYS_TIMES_AS_FAST / float(air.p["step_s"])), 1))
		_plays = air.is_busy()
	if not _plays:
		_show_the_turn(_what_happened())

func _play_the_carry(dt: float) -> void:
	var falls: bool = carry.ending != "" and carry.engine == WfGettingOutCarry.Thrust.ON
	var goal_m := carry.stop_m(carry.stop) + (float(carry.c["carried_on_m"]) if carry.ending == "FALLS_ON_THE_WAY" else 0.0)
	carried_m = move_toward(carried_m, goal_m, MOVES_M_S * dt)
	if carried_m == goal_m and falls:
		fallen_share = minf(fallen_share + dt / FALLS_IN_S, 1.0)
	_plays = carried_m != goal_m or falls and fallen_share < 1.0

# ---- what it says ------------------------------------------------------------------------------------------------------------------------------

func _what_happened() -> String:
	if carry != null:
		return _what_the_dummy_does()
	var target := air.target_told()
	match air.verb_told():
		"open":
			return "It opens, because no air presses on it." if air.gives_way else "It does not move: the thing is wedged in from the other side. This is a dead end."
		"shut":
			return "Shut. What is on the other side stays there."
		"level":
			return "Both sides are level now, so a hand can open it." if air.is_level(target) else "Still not level: the air leaves faster than the valve lets it in."
		"go":
			return {"LOCK": "You are in the lock, between its two doors.", "MIDDLE": "You are in the trunk.", "REFUGE": "You are in the refuge, with the others."}.get(target, "")
	return "A minute has passed."

func _what_the_dummy_does() -> String:
	var c := carry.c
	match carry.told:
		"tie the line":
			return "Tied. One hand is for the rail, the other for the dummy."
		"to the rail":
			return "It hangs on the rail by itself. Both your hands are free."
		"wait":
			return "The engine pushes with %s g: the hatch behind you is the floor now, and the dummy weighs %d N. The rail carries it." % [_small(c["thrust_g"]), roundi(c["dummy_weighs_n"])]
		"ease":
			return "The helm has eased the engine. Nothing has weight again."
	if carry.engine == WfGettingOutCarry.Thrust.COMING:
		return "A bell: the engine starts in %d seconds, and %d m are left to the airlock." % [roundi(c["warns_s"]), roundi(carry.stop_m(WfGettingOutCarry.STOPS.size() - 1) - carry.stop_m(carry.stop))]
	return "It follows you slowly and stops within %d cm." % roundi(float(c["gentle_stops_within_m"]) * 100.0)

func _why() -> String:
	if carry != null:
		return _why_the_dummy()
	var others := int(air.p["people"]) - 1
	match ending():
		"LOST_IN_SMOKE":
			return "In here you see no farther than %s m, and every breath is smoke. Shut the door to it and take the lock." % _small(air.sight_m(air.state["at"]))
		"SMOKE_IN_THE_REFUGE":
			return "The smoke came in through the open door, and the refuge is no refuge any more. Shut the refuge door first."
		"THIN_AIR":
			return "Only %d kPa of oxygen are left, and people begin to fail. The hole empties every room that stands open to it%s." % [roundi(float(air.p["low_oxygen_kpa"])),
				", faster than a valve can fill it" if air.verb_told() == "level" else ""]
		"REFUGE_LEFT_OPEN":
			var left := "the smoke drifts to the %d others, and the fire lives on their air for %d minutes" if air.q.has("fire") else "the %d others lose their air to the hole: %d seconds until they begin to fail"
			return "You are at the front, but the refuge door stands open: " + left % [others, roundi(air.danger_lasts_s() / (MINUTE_S if air.q.has("fire") else 1.0))] + ". Shut it before you go."
		"BOTH_DOORS_OPEN":
			return "You are at the front, but both lock doors stand open: refuge and front are one room, and one hole or one fire now reaches all of you. Shut the first door before you open the second."
	match practice:
		"smoke":
			return "The smoke stays behind the refuge door. Shut in, the fire has oxygen for about %d more minutes." % roundi(air.danger_lasts_s() / MINUTE_S)
		"air":
			return "The hole empties the trunk alone. The %d others still have %s kPa of oxygen, and the lock is shut behind you." % [others, _small(air.oxygen_kpa("REFUGE"))]
	return "The lock is shut behind you, the refuge keeps its air, and the next one can come the same way."

func _why_the_dummy() -> String:
	var c := carry.c
	var fall: Dictionary = c["fall_when_carried_on"] if ending() == "FALLS_ON_THE_WAY" else c["fall"]
	var falls := " It falls %d m to the hatch and lands as hard as from %.1f m on Earth." % [roundi(fall["m"]), fall["like_on_earth_m"]]
	match ending():
		"DRIFTS_AWAY":
			return "Without a line it floats away ahead of you: %d kg that one hand does not catch again. Tie the line first." % roundi(c["dummy_kg"])
		"BUMPS":
			return "Weightless is not light: %d kg at %s m/s need %s m to stop with one hand. You both hit the wall at %s m/s." % [roundi(float(c["dummy_kg"]) + float(c["rescuer_kg"])), _small(c["hard_m_s"]), _small(c["hard_stops_within_m"]), _small(c["hard_hits_at_m_s"])]
		"HAND_SLIPS":
			return "The engine pushes, and both of you weigh %d N. One hand holds %d N.%s Tie it to the rail first." % [roundi(c["both_weigh_n"]), roundi(c["hand_n"]), falls]
		"FALLS_ON_THE_WAY":
			return "The engine starts before you are there, and forward is up now.%s Tie it to the rail while there is time." % falls
		"UNTIED_TOO_SOON":
			return "The engine still pushes: nobody is carried while things have weight.%s Ask the helm to ease the engine first." % falls
	return "Secured first, then the engine eased, then moved: the dummy arrives unhurt."
