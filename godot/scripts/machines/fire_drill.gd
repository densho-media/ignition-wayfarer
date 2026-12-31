class_name WfFireDrill
extends WfMachine
## Fire practice in a machine bay, on the panel of its machine: the front of this one bay closes, its machine stops on the live ring, carbon dioxide
## floods it, new air follows and the front opens again (WfBayFire). The other bays stay open and show what is missing.

const PACE_H_S := 1.0 / 60.0
const LABELS := {"OPEN": "Close and flood", "CLOSING": "Front closes ...", "FLOODING": "Gas flows in ...", "WAITING": "Parts cool ...", "AIRING": "New air flows in ..."}
const ICONS := {"OPEN": "flame", "CLOSING": "shut", "FLOODING": "tank", "WAITING": "cold", "AIRING": "run"}

var fire: WfBayFire = null
var _machine: WeakRef                   # it holds its practice, so the practice does not hold it
var _front: Dictionary
var _fronts: WfBayFronts
var _now_s := NAN
var _closes_once_empty := false

static func in_the_bay_of(machine: WfMachine, front: Dictionary, fronts: WfBayFronts) -> WfFireDrill:
	var model := WfBayFire.load_package(front["id"]) if not front.is_empty() else null
	return WfFireDrill.new(machine, front, fronts, model) if model != null else null

func _init(machine: WfMachine, front: Dictionary, fronts: WfBayFronts, model: WfBayFire) -> void:
	name = "Fire practice"
	icon = "flame"
	_machine = weakref(machine)
	ring = machine.ring
	bay = machine.bay
	reach_m = machine.reach_m
	live = machine.live
	fire = model
	_front = front
	_fronts = fronts
	if is_on():
		_fronts.seal(_front, true)
		if _phase() != "CLOSING":
			_fronts.set_shut(_front, WfBayFronts.LATCHED)

func of_machine() -> WfMachine:
	return _machine.get_ref()

func _phase() -> String:
	return fire.state["phase"]

func is_on() -> bool:
	return fire.is_on()

func runs() -> bool:
	return not is_on()

func turns_to() -> Array:
	return [] if is_on() else [WfMenuPlace.make("Back to the machine", of_machine().icon), of_machine()]

## Why nobody can practise now, "" when they can.
func _in_the_way() -> String:
	if _fronts.somebody_else_stands_in(_front):
		return "Somebody is in the bay. In this gas nobody can breathe."
	if stops_something() and not of_machine().runs():
		return "Start the machine again first."
	if WfRingDials.felt(live, letter()) > 0.0:
		return "The ring needs good air and cooling first."
	return ""

func throw_the_lever() -> void:
	if is_on() or _in_the_way() != "":
		return
	if _fronts.visitor_stands_in(_front):
		_fronts.walk_out_of(_front)
		_closes_once_empty = true
	else:
		_close_the_bay()

func _close_the_bay() -> void:
	_closes_once_empty = false
	fire.close_the_bay(_equipment().filter(func(id): return live.is_on(letter(), id)))
	_fronts.seal(_front, true)
	_keep_it_stopped()

## Some bays hold nothing that the ring's power model knows, so nothing stands still while they are shut.
func stops_something() -> bool:
	return not _equipment().is_empty() or fire.bay.has("line") or fire.bay.has("pumps")

func _equipment() -> Array:
	return fire.bay.get("equipment", [])

func _balance() -> WfRingTrim:
	return of_machine().get("trim") if fire.bay.has("pumps") else null

func _keep_it_stopped() -> void:
	for id in _equipment():
		if live.is_on(letter(), id):
			live.switch(letter(), id, false)
	if fire.bay.has("line") and live.line_is_closed(fire.bay["line"]):
		live.operate("open", [fire.bay["line"]])
	if _balance() != null and _balance().state["by_itself"]:
		_balance().leave_it_to_the_visitor()

func _start_it_again() -> void:
	for id in fire.state["stopped"]:
		live.switch(letter(), id, true)
	if fire.bay.has("line"):
		live.operate("reset", [fire.bay["line"]])
	if _balance() != null:
		_balance().mind_itself()

func step(frame_s: float) -> void:
	if _closes_once_empty and not _fronts.is_being_left(_front):
		if _fronts.is_occupied(_front):
			_closes_once_empty = false
		else:
			_close_the_bay()
	if not is_on() or not live.ready():
		_now_s = NAN
		return
	_keep_it_stopped()
	if _phase() == "CLOSING":
		if _fronts.is_occupied(_front):
			fire.call_off()
			_open_the_front()
		elif _front["shut"] == WfBayFronts.LATCHED:
			fire.flood()
	else:
		fire.pass_time(_ship_time_gone_s(frame_s))
		if not is_on():
			fire.state["practices"] = int(fire.state["practices"]) + 1
			live.provide(["release", letter(), fire.co2_left_kg()])
			_open_the_front()
	_now_s = live.log.now_s

func _open_the_front() -> void:
	_fronts.seal(_front, false)
	_start_it_again()

## The practice ends by itself, so it goes on even while the ring's time waits for a machine that stands still because of it.
func _ship_time_gone_s(frame_s: float) -> float:
	if live.waits() != WfLiveRing.Waits.FOR_NOTHING:
		return minf(frame_s, WfLiveRing.LONGEST_FRAME_S) * PACE_H_S * WfLiveRing.HOUR_S
	return 0.0 if is_nan(_now_s) else live.log.now_s - _now_s

func pace_h_s() -> float:
	return PACE_H_S if is_on() else SHIP_TIME_H_S

func pace_in_words() -> String:
	return "1 s = %d min" % roundi(PACE_H_S * 60.0) if is_on() else ""

func state_now() -> String:
	return str([_phase(), _in_the_way(), _closes_once_empty])

func lever_name() -> String:
	return "You step out ..." if _closes_once_empty else LABELS[_phase()]

func lever_icon() -> String:
	return ICONS[_phase()]

func levers() -> Array:
	var can_go := not is_on() and not _closes_once_empty and _in_the_way() == ""
	return [[WfMenuPlace.make(lever_name(), lever_icon(), WfMachineLoop.LEVER, "", WfMenuPlace.Tone.MAIN if can_go else WfMenuPlace.Tone.PLAIN), throw_the_lever]]

func people_feel() -> float:
	return WfRingDials.felt(live, letter())

func said() -> String:
	match _phase():
		"CLOSING": return "This bay closes and its machine stops. The others go on." if stops_something() else "Only this bay closes. The others go on."
		"FLOODING": return "CO₂ pushes the air out. The fire gets no more oxygen."
		"WAITING": return "The fire is out. Hot parts must cool, or it starts again."
		"AIRING": return "New air pushes the CO₂ overboard."
	if _in_the_way() != "":
		return _in_the_way()
	if _closes_once_empty:
		return "Everybody leaves first. In this gas nobody can breathe."
	if int(fire.state["practices"]) > 0:
		return "It took %.0f kg of CO₂ and %.0f kg of new air." % [float(fire.state["co2_kg"]), float(fire.state["new_air_kg"])]
	return "Only this bay closes and fills with gas. A practice, no real fire."

## How far the bay's air is from what people can breathe.
func dial() -> Dictionary:
	var full := float(fire.p["oxygen_share"])
	return {"now": full - fire.oxygen_share(), "good_to": full - float(fire.p["masks_on_oxygen_share"]), "bad_from": full - float(fire.p["low_oxygen_share"]),
		"ends_at": full - 0.9 * float(fire.p["fire_dies_at_oxygen_share"]), "says": "O₂ %.0f %%" % (100.0 * fire.oxygen_share())}

func is_shut() -> bool:
	return is_on()

func burns() -> bool:
	return is_on() and fire.fire_can_burn()

func touch_picture() -> WfMenuPicture:
	return WfFirePicture.new(self)

func opened_says() -> String:
	return "Press a part to see why it is there. Amounts are calculated for a practice; the ship's own store is OPEN."

func parts() -> Array:
	return [
		WfMachinePart.make("Front", "shut", "It keeps fire and smoke in one bay.", WfMenuLook.EDGE, WfFireReasons.front),
		WfMachinePart.make("Own switch", "plug", "Power off first, or a spark lights it again.", WfMenuLook.CHOSEN, WfFireReasons.own_switch),
		WfMachinePart.make("CO₂ bottles", "tank", "Fire needs oxygen. The gas pushes it out.", WfMachineLook.CARBON, WfFireReasons.bottles),
		WfMachinePart.make("New air", "fan", "In the gas you would faint. Air comes first, then people.", WfMenuLook.AIR, WfFireReasons.new_air),
	]
