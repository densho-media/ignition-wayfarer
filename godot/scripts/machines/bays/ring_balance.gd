extends WfMachine
## The balance bay of a ring: pumps that move water between three stores until the ring turns smoothly. Left to the visitor, the people gather on
## one side and the visitor evens the ring out by hand (WfRingTrim). From here the two rings are matched to each other as well (WfRingMatch).

const PACE_H_S := 1.0 / 60.0
const STORE := "store "

var trim: WfRingTrim = null
var rings: WfRingMatch = null
var is_matching := false
var _now_s := NAN

func _init() -> void:
	name = "Balance"
	icon = "tank"
	bay = "Prod_RA_BAL_Pumps"
	reach_m = 2.4
	sign_above_deck_m = 2.09

func prepare() -> bool:
	trim = WfRingTrim.load_package(ring)
	rings = WfRingMatch.load_package()
	return trim != null and rings != null

func _follow() -> void:
	if live.ready():
		if not is_nan(_now_s) and live.log.now_s > _now_s:
			trim.pass_time(live.log.now_s - _now_s)
			if is_matching:
				rings.pass_time(live.log.now_s - _now_s)
		_now_s = live.log.now_s

func runs() -> bool:
	return trim.state["by_itself"]

func throw_the_lever() -> void:
	if runs():
		trim.leave_it_to_the_visitor()
	else:
		trim.mind_itself()

func pace_h_s() -> float:
	return PACE_H_S

func pace_in_words() -> String:
	return "waits" if live.waits() != WfLiveRing.Waits.FOR_NOTHING else "1 s = %d min" % roundi(PACE_H_S * 60.0)

func people_feel() -> float:
	return WfRingDials.felt(live, letter())

func state_now() -> String:
	return str([runs(), trim.into, trim.is_smooth(), is_matching, rings.state()["way"], rings.ship_is_still()])

func let_go() -> void:
	trim.into = WfRingTrim.NOWHERE
	is_matching = false
	rings.back_to_the_pumps()

func match_the_rings() -> void:
	is_matching = true
	rings.leave_them_as_built()

func _finish_matching() -> void:
	is_matching = false
	rings.back_to_the_pumps()

func _ways_to_match() -> Array:
	var tone := func(way: String) -> WfMenuPlace.Tone:
		return WfMenuPlace.Tone.ON if rings.state()["way"] == way else WfMenuPlace.Tone.PLAIN
	return [
		[WfMenuPlace.make("Water into ring %s" % rings.p["lighter"], "tank", "", "", tone.call(WfRingMatch.WATER)), rings.match_by.bind(WfRingMatch.WATER)],
		[WfMenuPlace.make("Turn ring %s slower" % rings.p["heavier"], "lap", "", "", tone.call(WfRingMatch.SPEED)), rings.match_by.bind(WfRingMatch.SPEED)],
		[WfMenuPlace.make("Done" if rings.ship_is_still() else "Back to one ring", "back", WfMachineLoop.LEVER, "", WfMenuPlace.Tone.MAIN if rings.ship_is_still() else WfMenuPlace.Tone.PLAIN), _finish_matching]]

func lever_after(pulled: int) -> int:
	return 0 if is_matching or pulled == 1 and runs() else pulled

func levers() -> Array:
	if is_matching:
		return _ways_to_match()
	var lever := [[WfMenuPlace.make(lever_name(), lever_icon(), WfMachineLoop.LEVER, "", _lever_tone()), throw_the_lever]]
	if runs():
		return lever + [[WfMenuPlace.make("Match the two rings", "lap"), match_the_rings]]
	return lever + range(trim.p["tanks"].size()).map(func(i):
		var place := WfMenuPlace.make(trim.p["tanks"][i]["name"], "tank", STORE + str(i), "", WfMenuPlace.Tone.ON if trim.into == i else WfMenuPlace.Tone.PLAIN)
		return [place, trim.pump_to.bind(i)])

func lever_name() -> String:
	return "Do it by hand" if runs() else "Leave it to the pumps"

func lever_icon() -> String:
	return "hands" if runs() else "run"

func _lever_tone() -> WfMenuPlace.Tone:
	return WfMenuPlace.Tone.MAIN if runs() or trim.is_smooth() else WfMenuPlace.Tone.PLAIN

func said() -> String:
	_follow()
	if live.waits() != WfLiveRing.Waits.FOR_NOTHING:
		return "Time waits until the ring has good air and cooling again."
	if is_matching:
		return _said_of_the_rings()
	if runs():
		return "Evenly spread, the ring turns smoothly. Pumps see to it." if trim.is_smooth() else "The pumps move water. The wobble fades."
	if trim.into != WfRingTrim.NOWHERE:
		return "Water flows to the %s store. Press it again to stop." % trim.p["tanks"][trim.into]["name"]
	if trim.is_smooth():
		return "Smooth again. Water against people, evenly spread."
	return "%s Pump water to the other side." % trim.p["places"][int(trim.state["place"])]["name"]

func _said_of_the_rings() -> String:
	if rings.ship_is_still():
		return "The rings cancel. The ship lies still."
	match rings.state()["way"]:
		WfRingMatch.WATER: return "Water makes ring %s as heavy as ring %s." % [rings.p["lighter"], rings.p["heavier"]]
		WfRingMatch.SPEED: return "The heavier ring slows. Nobody feels it."
	return "Ring %s is heavier. It turns the ship along. Match them." % rings.p["heavier"]

func dial() -> Dictionary:
	_follow()
	if is_matching:
		return {"now": rings.ship_turns_deg_h(), "good_to": rings.still_enough_deg_h(), "bad_from": rings.as_built_deg_h() * 0.5, "ends_at": rings.as_built_deg_h() * 1.2, "says": "%.0f° an hour" % rings.ship_turns_deg_h()}
	return {"now": trim.off_kg_m(), "good_to": float(trim.p["smooth_kg_m"]), "bad_from": float(trim.p["limit_kg_m"]), "ends_at": float(trim.p["shown_to_kg_m"]), "says": "%.1f mm" % trim.wobble_mm()}

func in_ink() -> Color:
	return WfMachineLook.WATER

func out_ink() -> Color:
	return WfMachineLook.WATER if runs() else WfMenuLook.SHUT

func touch_picture() -> WfMenuPicture:
	return WfMatchPicture.new(rings) if is_matching else WfBalancePicture.new(self)

func parts() -> Array:
	return [
		WfMachinePart.make("Water stores", "tank", "Water is heavy and flows anywhere. It balances the people.", WfMachineLook.WATER, WfBalanceReasons.stores),
		WfMachinePart.make("Pumps", "pump", "They lift water from one store to the next.", WfMachineLook.WATER, WfBalanceReasons.pumps),
		WfMachinePart.make("Magnet bearing", "atom", "Magnets hold the ring. Nothing rubs, nothing wears.", WfMenuLook.CHOSEN, WfBalanceReasons.magnet_bearing),
		WfMachinePart.make("Catch bearing", "shut", "If the magnets fail, it catches the ring.", WfMenuLook.EDGE, WfBalanceReasons.catch_bearing),
		WfMachinePart.make("Power gap", "plug", "Power jumps the gap between two coils. No wire twists.", WfMenuLook.CHOSEN, WfBalanceReasons.power_gap),
		WfMachinePart.make("Turning pipe", "converter", "Sealed sleeves let water in while the ring turns.", WfMachineLook.WATER, WfBalanceReasons.turning_pipe),
	]
