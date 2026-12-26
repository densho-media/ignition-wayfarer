class_name WfLifeLesson
extends RefCounted
## Breathing and keeping cool on ring A, tried out on a training copy of the ring services (WfRingServices, the model the watch trainings
## run on): the visitor stops the CO2 unit and the cabin's cooling at their own levers, sees how long the air lasts, and starts them again.
## The levers go into one log (WfServiceLog), which stops at the moment a limit is reached and stays in the session, so the copy goes on
## where it was after another view or a reload. The walk's real equipment is never touched.

const PEOPLE := {"A": 6, "B": 0}
const HOUR_S := 3600.0
const MINUTE_S := 60.0
const AIR_RATE := HOUR_S                # ship seconds per second while the air changes
const HEAT_RATE := 2.0 * MINUTE_S
const COOLING_RATE := 10.0 * MINUTE_S
const STEPS_A_TICK := 2
const SETTLE_STEPS := 24
const SETTLE_STEP_S := 600.0
const LEVER_REACH_M := 1.1
const LEVER_THROW_DEG := 55.0
const EQUIPMENT := {"air": "CO2", "cooling": "CHX"}
const STOPPED_IN := {"air": ["air_off", "air_limit"], "cooling": ["heat_off", "heat_limit"]}
const KEPT_NUMBERS := ["stopped_or_started_s", "limit_after_s", "air_lasts_s", "cool_lasts_s", "steady_x", "steady_k"]
const AIR_CLEAR_SHARE := 1.25           # shown as recovered this near to where the unit holds it
const COOL_AGAIN_K := 1.0
const CELSIUS_K := 273.15
const LOOKS_ABOVE_THE_BODY_M := 0.45                      # level with the chest: a steep look down would press the camera against the ceiling
const LEVER_SEEN_FOR_S := 2.4
const LEVER_SEEN_FROM_M := Vector3(0.62, 0.22, 0.80)      # beside, above and in front of the lever
const LEVER_COLOR := Color(1.0, 0.72, 0.16)

var host: WfExcursion
var engineer: WfDeckPerson
var model: WfRingServices = null
var log: WfServiceLog = null
var kept := {}                          # the session's record of this lesson
var places := {}
var levers := {}                        # name -> {node, handle, at}
var beat := ""
var complete := false
var clock_s: float:                      # ship time since the lever was last thrown, as far as the copy has really come
	get:
		return log.now_s - stopped_or_started_s if log != null else 0.0
var stopped_or_started_s := 0.0
var limit_after_s := 0.0
var air_lasts_s := 0.0
var cool_lasts_s := 0.0
var steady_x := 0.0
var steady_k := 0.0
var leaves_w := {}
var heat_view: WfHeatView = null
var _lever_seen := ""
var _lever_seen_left_s := 0.0
var _was_at_lever := false

var _log_kept_as_of := []

func _init(of: WfExcursion, by: WfDeckPerson, doc: Dictionary, record: Dictionary) -> void:
	host = of
	engineer = by
	places = doc
	for name in doc["levers"]:
		levers[name] = _lever(doc["levers"][name], {"air": "CO₂", "cooling": "COOLING"}[name])
	kept = record
	_take_up()

func _take_up() -> void:
	if kept.is_empty():
		return
	beat = kept["beat"]
	complete = kept["complete"]
	leaves_w = kept["leaves_w"]
	for number in KEPT_NUMBERS:
		set(number, float(kept[number]))
	for name in levers:
		if beat in STOPPED_IN[name]:
			levers[name]["handle"].rotation.z = _lever_turn(false)

func keep_in_session() -> void:
	if log == null:
		return
	for number in KEPT_NUMBERS:
		kept[number] = get(number)
	kept.merge({"beat": "chain" if beat == "outside" else beat, "complete": complete, "leaves_w": leaves_w}, true)
	var as_of := [log.now_s, log.entries.size()]
	if as_of != _log_kept_as_of:
		_log_kept_as_of = as_of
		kept["log"] = log.save()

func begin() -> void:
	_load()
	beat = "air"

func resume() -> void:
	_load()
	if beat == "":
		beat = "air"

func pause() -> void:
	_lever_seen_left_s = 0.0
	engineer.figure.release("r")
	if beat == "outside":
		_back_inside()

func _load() -> void:
	if model != null:
		return
	model = WfRingServices.load_package()
	if kept.has("log"):
		log = WfServiceLog.restore(model, kept["log"])
		return
	var state := model.start(PEOPLE)
	for i in SETTLE_STEPS:
		model.step(state, SETTLE_STEP_S)
	log = WfServiceLog.new(model, state)
	stopped_or_started_s = log.now_s
	steady_x = co2_share()
	steady_k = warmth_k()
	var coil := model.coil_now(state, "A")
	leaves_w = {"crew": float(model.p["q_sens"]) * float(PEOPLE["A"]), "machines": 0.0, "pump": float(coil["W_hp"])}
	leaves_w["machines"] = float(coil["Q_s"]) - leaves_w["crew"]

func co2_share() -> float:
	var air := log.glance("A")
	return model.x_co2(air[0], air[2])

func warmth_k() -> float:
	return log.glance("A")[0]

# What to do -------------------------------------------------------------------------------------------------------------------------------

## The lever the visitor's hand has to be at for the next step, "" when none.
func lever_wanted() -> String:
	if beat in ["air", "air_off", "air_limit"]:
		return "air"
	return "cooling" if beat in ["heat", "heat_off", "heat_limit"] else ""

func sends_the_visitor() -> bool:
	return lever_wanted() != "" and not at_lever()

func at_lever() -> bool:
	var name := lever_wanted()
	return name != "" and host.move == "WALK" and engineer.between_m(host.actor.global_position, levers[name]["at"]) < LEVER_REACH_M

func use() -> void:
	match beat:
		"air":
			_throw("air", false)
			beat = "air_off"
		"air_off", "air_limit":
			_throw("air", true)
			beat = "air_back"
		"air_clear":
			beat = "heat"
			_warm_the_hand()
		"heat":
			engineer.figure.release("r")
			_throw("cooling", false)
			beat = "heat_off"
		"heat_off", "heat_limit":
			_throw("cooling", true)
			beat = "heat_back"
		"heat_cool": beat = "chain"
		"chain": _look_from_outside()
		"outside":
			_back_inside()
			complete = true

func ops() -> void:
	match beat:
		"air", "air_back", "air_clear":
			_throw("air", true)
			beat = "heat"
			_warm_the_hand()
		"heat", "heat_back", "chain":
			complete = true

func _look_from_outside() -> void:
	beat = "outside"
	if heat_view == null:
		heat_view = WfHeatView.new(host, places["surfaces_at_most_K"])

func set_aside() -> void:
	if beat == "outside":
		_back_inside()

func _back_inside() -> void:
	beat = "chain"
	heat_view.end()

func _throw(name: String, on: bool) -> void:
	log.add(log.now_s, "switch", ["A", EQUIPMENT[name], on])
	stopped_or_started_s = log.now_s
	_pose_lever(name, on)
	_lever_seen = name
	_lever_seen_left_s = LEVER_SEEN_FOR_S if at_lever() else 0.0

## The ring from outside, or the lever close by while it moves.
func remote_camera() -> Dictionary:
	if beat == "outside":
		return places["outside_view"]
	return _lever_view() if _lever_seen_left_s > 0.0 else {}

func _lever_view() -> Dictionary:
	var lever: Dictionary = levers[_lever_seen]
	var stands: Basis = (lever["node"] as Node3D).transform.basis
	return {"eye": WfLine.vehicle(lever["at"] + stands * LEVER_SEEN_FROM_M), "target": WfLine.vehicle(lever["at"]), "up": stands.y, "frame": host.ring_ids[0]}

func _look_at_the_lever_on_arriving() -> void:
	var there := at_lever()
	if there and not _was_at_lever:
		var at: Vector3 = levers[lever_wanted()]["at"]
		var up := engineer.up_at(at)
		host.draw_the_eye_to(at + up * (up.dot(host.actor.global_position - at) + LOOKS_ABOVE_THE_BODY_M))
	_was_at_lever = there

func card() -> Dictionary:
	match beat:
		"air":
			return {"words": "We breathe out CO₂, and this unit takes it away. How long would the air last without it? Try it: this lever only stops a training copy.",
				"use": "Stop the unit" if at_lever() else "", "ops": "Skip to heat", "bars": [_co2_bar()]}
		"air_off":
			return {"words": "Nobody would notice at first. The ring holds a lot of air, so CO₂ climbs slowly.", "bars": [_co2_bar()], "certainty": _clock("after the stop", HOUR_S, "h", AIR_RATE)}
		"air_limit":
			return {"words": "%d hours to the limit. That is time to repair it, not time to forget it. Start the unit again." % roundi(limit_after_s / HOUR_S), "bars": [_co2_bar()],
				"use": "Start the unit" if at_lever() else ""}
		"air_back":
			return {"words": "It takes the CO₂ out faster than we breathe it out.", "bars": [_co2_bar()], "certainty": _clock("after the start", HOUR_S, "h", AIR_RATE), "ops": "Skip to heat"}
		"air_clear":
			return {"words": "Clean again, %d hours later. Air is slow. Heat is not: shall we try?" % roundi(clock_s / HOUR_S), "bars": [_co2_bar()], "use": "Now the heat", "ops": "Skip to heat",
				"certainty": "Model: the ring's air as one well mixed room, with this ship's design values."}
		"heat":
			return {"words": "Feel how warm these lamps are. All the power we use here ends as heat. Now stop the cabin's cooling.",
				"use": "Stop the cooling" if at_lever() else "", "ops": "Enough for now", "bars": [_warmth_bar()]}
		"heat_off":
			return {"words": "Out here nothing cools us by itself. There is no air outside to carry the heat away.", "bars": [_warmth_bar()], "certainty": _clock("after the stop", MINUTE_S, "min", HEAT_RATE)}
		"heat_limit":
			return {"words": "%d minutes to the limit. The air gave us hours." % roundi(limit_after_s / MINUTE_S), "bars": [_warmth_bar()],
				"use": "Start the cooling" if at_lever() else ""}
		"heat_back":
			return {"words": "Cold water takes the heat out of the air again. It is slow work: we keep making new heat all the while.", "bars": [_warmth_bar()], "certainty": _clock("after the start", MINUTE_S, "min", COOLING_RATE), "ops": "Enough for now"}
		"heat_cool":
			return {"words": "Comfortable again, after %.1f hours. But the heat is still aboard, in the water. Where does it go?" % (clock_s / HOUR_S), "bars": [_warmth_bar()], "use": "Follow the heat"}
		"chain":
			return {"words": "A heat pump warms a second loop to %d °C. That loop runs through surfaces on the ring, and they glow it away as light you cannot see." % roundi(float(model.p["T_rad"]) - CELSIUS_K),
				"bars": _heat_bars(), "use": "See it outside", "ops": "Enough for now"}
		"outside":
			return {"words": "Everything coloured gives off heat as light. Red is the coolest: our own heat leaves the rims and fronts of the rings at %d °C. The paler, the hotter: the long blades cool the engine at up to %d °C." % [
					roundi(float(model.p["T_rad"]) - CELSIUS_K), roundi((float(places["surfaces_at_most_K"]["Blade_Cell_"]) - CELSIUS_K) / 10.0) * 10],
				"use": "Back inside", "certainty": "The colours show temperature, not what your eyes would see. Open: how large the rings' surfaces must be."}
	return {}

## What the assignment brought to light, "" before any limit was reached.
func seen() -> String:
	var found := []
	if air_lasts_s > 0.0:
		found.append("Without the unit the air lasted %d hours." % roundi(air_lasts_s / HOUR_S))
	if cool_lasts_s > 0.0:
		found.append("Without the cooling it was too warm after %d minutes." % roundi(cool_lasts_s / MINUTE_S))
	return " ".join(found)

func _clock(since: String, unit_s: float, unit: String, rate: float) -> String:
	return "%.1f %s %s, shown %d times faster" % [clock_s / unit_s, unit, since, roundi(rate)]

func _co2_bar() -> Array:
	var limit := float(model.p["co2_max"])
	return ["CO₂", co2_share() / (limit * 1.2), "%.2f %%" % (co2_share() * 100.0), 1.0 / 1.2]

func _warmth_bar() -> Array:
	var from := CELSIUS_K + 20.0
	var top := float(model.p["T_max"]) + 1.0
	return ["Cabin", (warmth_k() - from) / (top - from), "%.1f °C" % (warmth_k() - CELSIUS_K), (float(model.p["T_max"]) - from) / (top - from)]

func _heat_bars() -> Array:
	var total: float = leaves_w["crew"] + leaves_w["machines"] + leaves_w["pump"]
	return [["Six people", leaves_w["crew"] / total, "%.1f kW" % (leaves_w["crew"] / 1000.0), -1.0],
		["Lamps, machines", leaves_w["machines"] / total, "%.1f kW" % (leaves_w["machines"] / 1000.0), -1.0],
		["Heat pump", leaves_w["pump"] / total, "%.1f kW" % (leaves_w["pump"] / 1000.0), -1.0],
		["Must leave", 1.0, "%.1f kW" % (total / 1000.0), -1.0]]

# The training copy runs -------------------------------------------------------------------------------------------------------------------

func step(dt: float) -> void:
	_look_at_the_lever_on_arriving()
	_lever_seen_left_s = 0.0 if host.move != "WALK" else maxf(_lever_seen_left_s - dt, 0.0)
	match beat:
		"air_off":
			_run(dt * AIR_RATE)
			if co2_share() >= float(model.p["co2_max"]):
				limit_after_s = clock_s
				air_lasts_s = clock_s
				beat = "air_limit"
		"air_back":
			_run(dt * AIR_RATE)
			if co2_share() <= steady_x * AIR_CLEAR_SHARE:
				beat = "air_clear"
		"heat_off":
			_run(dt * HEAT_RATE)
			if warmth_k() >= float(model.p["T_max"]):
				limit_after_s = clock_s
				cool_lasts_s = clock_s
				beat = "heat_limit"
		"heat_back":
			_run(dt * COOLING_RATE)
			if warmth_k() <= steady_k + COOL_AGAIN_K:
				beat = "heat_cool"
		"outside":
			heat_view.appear(dt)

func _run(ship_s: float) -> void:
	log.advance_to(minf(log.now_s + ship_s, log.next_event_s()), STEPS_A_TICK)

# Hands and levers -------------------------------------------------------------------------------------------------------------------------

## The engineer's open hand under a grow light.
func _warm_the_hand() -> void:
	var lamp := WfLine.g(places["warm_hand_m"])
	engineer.figure.reach("r", func() -> Transform3D:
		var up := engineer.up_at(lamp)
		var away := lamp - engineer.here()
		away = (away - up * away.dot(up)).normalized()
		return Transform3D(engineer.pivot.global_basis * Basis(away.cross(up), away, up), engineer.in_world(lamp)), WfCrewMotion.Kind.PALM)

func _lever(place: Dictionary, name: String) -> Dictionary:
	var at := WfLine.g(place["at_m"])
	var out := WfLine.g(place["out"])
	var up := engineer.up_at(at)
	out = (out - up * out.dot(up)).normalized()
	var root := Node3D.new()
	root.transform = Transform3D(Basis(up.cross(out), up, out), at - engineer.rest)
	var plate := _box(Vector3(0.10, 0.20, 0.012), Color(0.10, 0.12, 0.15))
	root.add_child(plate)
	var handle := Node3D.new()
	handle.position.z = 0.02
	var bar := _box(Vector3(0.022, 0.13, 0.022), LEVER_COLOR)
	bar.position = Vector3(0.0, 0.055, 0.03)
	handle.add_child(bar)
	root.add_child(handle)
	var sign := Label3D.new()
	sign.text = name
	sign.font_size = 40
	sign.pixel_size = 0.0011
	sign.outline_size = 8
	sign.position = Vector3(0.0, 0.16, 0.01)
	root.add_child(sign)
	engineer.pivot.add_child(root)
	return {"node": root, "handle": handle, "at": at}

func _pose_lever(name: String, on: bool) -> void:
	var turn := engineer.create_tween()
	turn.tween_property(levers[name]["handle"], "rotation:z", _lever_turn(on), 0.25)

static func _lever_turn(on: bool) -> float:
	return 0.0 if on else deg_to_rad(-LEVER_THROW_DEG * 2.0)

static func _box(size: Vector3, color: Color) -> MeshInstance3D:
	var box := MeshInstance3D.new()
	var shape := BoxMesh.new()
	shape.size = size
	box.mesh = shape
	var paint := StandardMaterial3D.new()
	paint.albedo_color = color
	paint.roughness = 0.6
	box.material_override = paint
	return box
