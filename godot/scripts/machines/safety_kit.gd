class_name WfSafetyKit
extends WfMachine
## A safety kit beside a door of ring A. It mends the section behind that door, so it stays in reach while the section is shut: the visitor makes a
## practice hole there, finds it by the dust, foams it and lets new air in. The hole and the lost air stay (WfRingLeak).

const RING_NAME := "A"
const LABELS := {"WHOLE": "Practise a leak", "FOAMING": "Foam sets ...", "SEALED": "Let new air in", "REFILLING": "Air flows in ...", "PATCHED": "Send a plate out"}
const ICONS := {"WHOLE": "alert", "FOAMING": "lap", "SEALED": "run", "REFILLING": "lap", "PATCHED": "part_in"}
const WALL := "wall "

var leak: WfRingLeak = null
var _kit := ""
var _quiet := {}                        # the walls where the visitor listened in vain
var _now_s := NAN

func _init(kit: String, own_bay: String, coming_deg: float) -> void:
	name = "Safety kit"
	icon = "bag"
	bay = own_bay
	coming_at_deg = coming_deg
	hours_a_second = 1.0 / 30.0
	_kit = kit

func prepare() -> bool:
	leak = WfRingLeak.load_package(_kit)
	return leak != null

func _phase() -> String:
	if live.ready():
		if not is_nan(_now_s) and live.log.now_s > _now_s:
			leak.pass_time(live.log.now_s - _now_s)
		_now_s = live.log.now_s
	return leak.state["phase"]

func is_searching() -> bool:
	return _phase() == "LEAKING" and not leak.state["found"]

func runs() -> bool:
	return _phase() in ["WHOLE", "PATCHED"]

func set_running(_on: bool) -> void:
	match _phase():
		"WHOLE":
			_quiet.clear()
			leak.make_a_hole()
		"LEAKING":
			if leak.state["found"]:
				leak.foam()
			else:
				leak.state["found"] = true
		"SEALED": leak.let_air_in()
		"PATCHED": leak.plate_over()

func lever_name() -> String:
	if _phase() == "LEAKING":
		return "Foam it" if leak.state["found"] else "Show me"
	return LABELS[_phase()]

func lever_icon() -> String:
	if _phase() == "LEAKING":
		return "bag" if leak.state["found"] else "look"
	return ICONS[_phase()]

func lever_tone() -> WfMenuPlace.Tone:
	return WfMenuPlace.Tone.PLAIN if is_searching() or _phase() in ["FOAMING", "REFILLING"] else WfMenuPlace.Tone.MAIN

func more_places() -> Array:
	if not is_searching():
		return []
	return range(int(leak.p["wall_panels"])).map(func(i):
		var place := WfMenuPlace.make("Wall %d" % (i + 1), "shut" if _quiet.has(i) else "ear", WALL + str(i), "", WfMenuPlace.Tone.OFF if _quiet.has(i) else WfMenuPlace.Tone.PLAIN)
		return [place, _listen_at.bind(i)])

func _listen_at(wall: int) -> void:
	if wall == int(leak.state["hole_at"]):
		leak.state["found"] = true
	else:
		_quiet[wall] = true

func said() -> String:
	match _phase():
		"WHOLE": return "Practise on the empty section next door." if int(leak.state["plates"]) == 0 else "A plate covers the hole from outside. The doors open."
		"FOAMING": return "The foam swells and sets."
		"SEALED": return "The leak has stopped. The lost air stays lost."
		"REFILLING": return "New air comes from the store."
		"PATCHED": return "%.1f kg of new air used. Under the foam the hole is still there." % float(leak.state["spent_kg"])
	if time_waits():
		return "Too thin to breathe. Everyone left in time. Time waits."
	if leak.state["found"]:
		return "Here: a hole of %d mm. The air hisses out." % roundi(float(leak.p["hole_mm"]))
	return "Quiet here. Watch the dust." if not _quiet.is_empty() else "The section leaks. Where does the dust go? Press that wall."

func dial() -> Dictionary:
	_phase()
	var full := leak.full_oxygen_kpa()
	var low := full - float(leak.p["low_oxygen_kpa"])
	return {"now": full - leak.oxygen_kpa(), "good_to": full - float(leak.p["masks_on_oxygen_kpa"]), "bad_from": low, "ends_at": 1.25 * low, "says": "%.0f kPa" % leak.pressure_kpa()}

func time_waits() -> bool:
	return leak.waits()

func holds_the_door(id: String) -> bool:
	return id in leak.kit["doors"] and _phase() != "WHOLE" and leak.presses_the_doors_shut()

func is_behind_the_doors(turned_rad: float) -> bool:
	var middle := (float(leak.kit["t_rad"][0]) + float(leak.kit["t_rad"][1])) * 0.5
	return absf(angle_difference(turned_rad, middle)) < (float(leak.kit["t_rad"][1]) - float(leak.kit["t_rad"][0])) * 0.5

func why_shut() -> String:
	return "Too little air behind this door: it is pressed shut. Mend the leak at the safety kit beside the middle door, or go the other way round."

func in_ink() -> Color:
	return WfMenuLook.AIR

func touch_picture() -> WfMenuPicture:
	return WfLeakPicture.new(self)

func parts() -> Array:
	return [
		WfMachinePart.make("Leak ear", "ear", "A leak hisses too high for us. The ear finds the wall.", WfMenuLook.CHOSEN, WfLeakReasons.ear),
		WfMachinePart.make("Masks", "people", "In thin air you tire without noticing. A mask gives oxygen.", WfMenuLook.AIR, WfLeakReasons.mask),
		WfMachinePart.make("Foam", "bag", "It swells in the hole and sets. It seals and does not mend.", WfMenuLook.CHOSEN, WfLeakReasons.foam),
		WfMachinePart.make("Air bottles", "tank", "Sealing brings no air back. The bottles do.", WfMenuLook.AIR, WfLeakReasons.bottles),
		WfMachinePart.make("Plate", "part_in", "The hole weakens the wall. A plate carries its load again.", WfMenuLook.EDGE, WfLeakReasons.plate),
	]
