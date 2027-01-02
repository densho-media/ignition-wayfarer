class_name WfGlanceState
extends RefCounted
## What a glance at the whole ship says of each of its parts: how the part is, its icon, one short line and the places that can help. It reads
## the shape of Ship.glance() (src/wayfarer/ship_state.py, #440) and reckons nothing itself. Until a visit carries a ship state it reads one of
## the sample moments of wf_ship_glances.json. A null is a value nobody knows, and so is a value that is not there.

enum How {RUNS, RESTS, SHORT, BROKEN, UNKNOWN}

const FILE := "res://generated/wf_ship_glances.json"
const IN_A_CHECKOUT := "res://../data/simulations/wf_ship_glances.json"
const ASKED_MOMENT := "--glance-moment="
const FIRST_MOMENT := "burn"
const PARTS := ["engine", "blades", "power", "tanks", "ring_a", "ring_b", "stores", "bow"]
const NAMES := {"engine": "Engine", "blades": "Radiators", "power": "Power plant", "tanks": "Tanks", "ring_a": "Ring A", "ring_b": "Ring B", "stores": "Stores", "bow": "Bow"}
const ICONS := {"engine": "flame", "blades": "cooler", "power": "atom", "tanks": "tank", "ring_a": "people", "ring_b": "people", "stores": "shelf", "bow": "grain"}
const RING_MACHINES := {
	"CO2.FAN": ["fan", "The air unit's fan", "Air bay", "FAN_ECLSS"],
	"CHX.FAN": ["fan", "The cooler's fan", "Heat bay", "FAN_ECLSS"],
	"P1.PUMP": ["pump", "Cooling pump 1", "Heat bay", "PUMP_ITCS"],
	"P2.PUMP": ["pump", "Cooling pump 2", "Heat bay", "PUMP_ITCS"],
	"BC": ["converter", "The power converter", "Power bay", "CONVERTER"],
}
const PEOPLE_LACK := {"AIR": ["lungs", "Bad air", "Air bay"], "COOLING": ["heat_pump", "Too warm", "Heat bay"], "WATER": ["drop", "Hardly any water", "Water bay"]}
const SPARE_NAMES := {"FAN_ECLSS": "fans", "PUMP_ITCS": "pumps", "CONVERTER": "converters", "MEMBRANES": "water filters", "LITHIUM_PUMPS": "blade pumps"}
const SHORT_BELOW_TIMES_THE_LEAST := 2.0      # PROTOTYPE: stocks are told as short before the ship has to wait for them
const AT_REST_IN := ["MOORED"]

static var _samples := {}
static var _moment := ""

var glance: Dictionary
var limits: Dictionary
var is_sample: bool

static func of(seen: Dictionary, limits_of_the_ship: Dictionary, sample := false) -> WfGlanceState:
	var state := WfGlanceState.new()
	state.glance = seen
	state.limits = limits_of_the_ship
	state.is_sample = sample
	return state

static func now() -> WfGlanceState:
	var samples := read_samples()
	return of(samples["moments"][moment()], samples, true) if not samples.is_empty() else of({}, {})

static func read_samples() -> Dictionary:
	if _samples.is_empty():
		for path in [FILE, IN_A_CHECKOUT]:
			if FileAccess.file_exists(path):
				_samples = JSON.parse_string(FileAccess.get_file_as_string(path))
				break
	return _samples

static func moment() -> String:
	if _moment == "":
		_moment = FIRST_MOMENT
		for argument in OS.get_cmdline_user_args():
			if argument.begins_with(ASKED_MOMENT) and read_samples()["moments"].has(argument.trim_prefix(ASKED_MOMENT)):
				_moment = argument.trim_prefix(ASKED_MOMENT)
	return _moment

static func show_moment(name: String) -> void:
	_moment = name

static func show_the_next_moment() -> void:
	var all: Array = read_samples()["moments"].keys()
	_moment = all[(all.find(moment()) + 1) % all.size()]

## A value along a path of names, null where nobody knows it.
func known(path: String) -> Variant:
	var at: Variant = glance
	for step in path.split("."):
		if not at is Dictionary:
			return null
		at = at.get(step)
	return at

func share(path: String, of_path: String) -> float:
	var part = known(path)
	var whole = known(of_path)
	return clampf(float(part) / float(whole), 0.0, 1.0) if part != null and whole != null and float(whole) > 0.0 else 0.0

func people_wait() -> bool:
	return str(glance.get("waits_for", "")) != ""

## {"how", "icon", "says", "helps": [[place, name of the button, icon]], "left": what share is there of what runs short, -1 where none is told}
func part(id: String) -> Dictionary:
	match id:
		"engine": return _engine()
		"blades": return _blades()
		"power": return _power()
		"tanks": return _tanks()
		"stores": return _stores()
		"bow": return _bow()
	return _ring(id.right(1).to_upper())

func _told(id: String, how: How, says: String, helps: Array, icon := "", left := -1.0) -> Dictionary:
	return {"how": how, "icon": icon if icon != "" else ICONS[id], "says": says, "helps": helps.filter(func(help): return not help.is_empty()), "left": left}

func _not_known(id: String, helps: Array) -> Dictionary:
	return _told(id, How.UNKNOWN, "Nobody knows how it is.", helps)

func _is_off(what: String) -> bool:
	return known("power.switched_off") is Array and what in known("power.switched_off")

# the ship -----------------------------------------------------------------------------------------------------------------------------------------

func _engine() -> Dictionary:
	var helm := [_place(WfShipPlan.HELM)]
	if known("engine.thrust_N") == null or known("engine.limit_share") == null:
		return _not_known("engine", helm)
	var limit := float(known("engine.limit_share"))
	if float(known("engine.thrust_N")) <= 0.0:
		return _told("engine", How.RESTS, "It rests.", helm)
	if limit < 1.0:
		return _told("engine", How.SHORT, "It runs at %d %%, so that the radiators can keep up." % roundi(limit * 100.0), helm, "", limit)
	return _told("engine", How.RUNS, "It pushes the ship.", helm)

func _blades() -> Dictionary:
	var there := [_place("RADIATORS")]
	if known("hot_loop.blades_fed") == null or known("hot_loop.blades") == null:
		return _not_known("blades", there)
	var still := blades_still()
	if still.is_empty():
		return _told("blades", How.RUNS, "All %d blades send the engine's heat away." % int(known("hot_loop.blades")), there)
	var which := "Blade %s stands still" % " and ".join(still.map(func(blade): return str(blade)))
	return _told("blades", How.BROKEN, which + (", frozen. How to thaw it, nobody knows yet." if known("hot_loop.frozen") else ". The others carry the heat."), there + [_place(WfShipPlan.HELM)])

## The blades without coolant, numbered from 1: the pumps give up from the last one on.
func blades_still() -> Array:
	if known("hot_loop.blades_fed") == null or known("hot_loop.blades") == null:
		return []
	return range(int(known("hot_loop.blades_fed")) + 1, int(known("hot_loop.blades")) + 1)

func _power() -> Dictionary:
	var there := [_bay("Power bay", "A")]
	if known("power.needed_W") == null or known("power.available_W") == null:
		return _not_known("power", there)
	var off: Array = known("power.switched_off") if known("power.switched_off") is Array else []
	var enough := float(known("power.needed_W")) <= float(known("power.available_W"))
	if off.is_empty() and enough:
		return _told("power", How.RUNS, "Enough for everything aboard.", there)
	var names := off.map(func(step): return {"COMFORT": "lamps and galley", "COOLERS": "tank coolers", "DUST_FIELD": "dust field"}.get(step, str(step).to_lower()))
	return _told("power", How.SHORT, "Not enough for everything." + (" Off: %s." % ", ".join(names) if not names.is_empty() else ""), there, "plug")

func _tanks() -> Dictionary:
	if known("power.switched_off") == null:
		return _not_known("tanks", [_place("TANKS")])
	if _is_off("COOLERS"):
		return _told("tanks", How.SHORT, "Their coolers are off. They warm up.", [_bay("Power bay", "A"), _place("TANKS")], "cold")
	return _told("tanks", How.RUNS, "Kept cold.", [_place("TANKS")])

func _bow() -> Dictionary:
	var there := [_place("RAM_FACE")]
	if known("power.switched_off") == null or known("phase") == null:
		return _not_known("bow", there)
	if _is_off("DUST_FIELD"):
		return _told("bow", How.SHORT, "The dust field is off. The shield still stands.", [_bay("Power bay", "A")] + there)
	if known("phase") in AT_REST_IN:
		return _told("bow", How.RESTS, "No dust field needed in the yard.", there)
	return _told("bow", How.RUNS, "The dust field is on.", there)

func _stores() -> Dictionary:
	var there := [_store()]
	if not known("spares") is Dictionary or known("food_days") == null:
		return _not_known("stores", there)
	var spares: Dictionary = known("spares")
	var gone := spares.keys().filter(func(family): return spares[family] != null and int(spares[family]) == 0).map(_spare_name)
	var not_known := spares.keys().filter(func(family): return spares[family] == null).map(_spare_name)
	var open := " Spare %s: nobody knows." % ", ".join(not_known) if not not_known.is_empty() else ""
	var food := "Food for %d days." % int(known("food_days"))
	if glance.get("waits_for", "") == "FOOD":
		return _told("stores", How.BROKEN, "Hardly any food. The ship waits for you.", there, "plate")
	if _is_little("food_days", "food_short_days"):
		return _told("stores", How.SHORT, food + open, there, "plate")
	if not gone.is_empty():
		return _told("stores", How.SHORT, "No spare %s left." % ", ".join(gone) + open, there)
	return _told("stores", How.RUNS, food + " Spare parts are there." + open, there)

static func _spare_name(family: String) -> String:
	return SPARE_NAMES.get(family, family.to_lower())

func _is_little(path: String, least: String) -> bool:
	return known(path) != null and float(known(path)) < SHORT_BELOW_TIMES_THE_LEAST * float(limits[least])

# the rings ----------------------------------------------------------------------------------------------------------------------------------------

func _ring(ring: String) -> Dictionary:
	var id := "ring_" + ring.to_lower()
	var seen = known("rings." + ring)
	if not seen is Dictionary or ["people", "temperature_C", "co2"].any(func(value): return seen.get(value) == null):
		return _not_known(id, [_bay("Air bay", ring)])
	var broken := faults_of(ring)
	var lack := _people_lack(ring)
	if not broken.is_empty():
		var machine: Array = machine_of(broken[0])
		var spares = known("spares.%s" % machine[3])
		var fetch := [_store("Fetch the spare")] if spares != null and int(spares) > 0 else []
		return _told(id, How.BROKEN, ("%s: " % lack[1] if not lack.is_empty() else "") + machine[1] + " stands still." + ("" if not fetch.is_empty() else " No spare aboard."),
			[_bay(machine[2], ring)] + fetch, machine[0])
	if not lack.is_empty():
		return _told(id, How.BROKEN, lack[1] + ". The ship waits for you.", [_bay(lack[2], ring)], lack[0])
	if float(seen["temperature_C"]) > float(limits["warm_limit_C"]):
		return _told(id, How.SHORT, "Too warm: %d °C." % roundi(seen["temperature_C"]), [_bay("Heat bay", ring)], "heat_pump")
	if _is_little("rings.%s.water_days" % ring, "water_short_days"):
		return _told(id, How.SHORT, "Water for %.1f days." % float(seen["water_days"]), [_bay("Water bay", ring)], "drop")
	return _told(id, How.RUNS, "%d people, %d °C, good air." % [int(seen["people"]), roundi(seen["temperature_C"])], [_bay("Air bay", ring)])

func faults_of(ring: String) -> Array:
	var faults: Array = known("faults") if known("faults") is Array else []
	return faults.filter(func(fault): return fault["kind"] == "PART" and (str(fault["what"]).begins_with(ring + ".") or str(fault["what"]) == "BC-" + ring)).map(
		func(fault): return str(fault["what"]))

static func machine_of(what: String) -> Array:
	return RING_MACHINES["BC"] if what.begins_with("BC") else RING_MACHINES.get(what.substr(2), ["machines", "A machine", "Air bay", ""])

func _people_lack(ring: String) -> Array:
	var waits := str(glance.get("waits_for", "")).split(".")
	return PEOPLE_LACK.get(waits[0], []) if waits.size() == 2 and waits[1] == ring else []

func suffers(ring: String) -> bool:
	return not _people_lack(ring).is_empty()

func people_in(ring: String) -> int:
	var people = known("rings.%s.people" % ring)
	return int(people) if people != null else 0

# the places that help -----------------------------------------------------------------------------------------------------------------------------

static func _place(id: String, says := "") -> Array:
	var place := WfShipPlaces.by_id(id)
	if place.is_empty():
		return []
	return [place, says if says != "" else WfShipPlaces.title_in_full(place), "outside" if WfShipPlaces.is_outside(place) else "helm" if id == WfShipPlan.HELM else "walk"]

static func _bay(title: String, ring: String) -> Array:
	for place in WfShipPlaces.all():
		if place["title"] == title and place["zone"] == "RING_" + ring:
			return _place(place["id"])
	return []

static func _store(says := "") -> Array:
	var room := _place("STOREROOM", says)
	return room if not room.is_empty() else _place(_bay("Pantry", "B")[0]["id"], says)
