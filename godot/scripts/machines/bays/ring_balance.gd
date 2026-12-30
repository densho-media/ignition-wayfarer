extends WfMachine
## The balance bay of ring A: pumps that move water between three stores until the ring turns smoothly. Left to the visitor, the people gather on
## one side and the visitor evens the ring out by hand (WfRingTrim).

const STORE := "store "

var trim: WfRingTrim = null
var _now_s := NAN

func _init() -> void:
	name = "Balance"
	icon = "tank"
	bay = "Prod_RA_BAL_MACHINE"
	coming_at_deg = 135.0
	hours_a_second = 1.0 / 60.0

func prepare() -> bool:
	trim = WfRingTrim.load_package()
	return trim != null

func _follow() -> void:
	if live.ready():
		if not is_nan(_now_s) and live.log.now_s > _now_s:
			trim.pass_time(live.log.now_s - _now_s)
		_now_s = live.log.now_s

func runs() -> bool:
	return trim.state["by_itself"]

func set_running(on: bool) -> void:
	if on:
		trim.mind_itself()
	else:
		trim.leave_it_to_the_visitor()

func let_go() -> void:
	trim.into = WfRingTrim.NOWHERE

func more_places() -> Array:
	if runs():
		return []
	return range(trim.p["tanks"].size()).map(func(i):
		var place := WfMenuPlace.make(trim.p["tanks"][i]["name"], "tank", STORE + str(i), "", WfMenuPlace.Tone.ON if trim.into == i else WfMenuPlace.Tone.PLAIN)
		return [place, trim.pump_to.bind(i)])

func lever_name() -> String:
	return "Do it by hand" if runs() else "Leave it to the pumps"

func lever_icon() -> String:
	return "hands" if runs() else "run"

func lever_tone() -> WfMenuPlace.Tone:
	return WfMenuPlace.Tone.MAIN if runs() or trim.is_smooth() else WfMenuPlace.Tone.PLAIN

func said() -> String:
	_follow()
	if runs():
		return "Evenly spread, the ring turns smoothly. Pumps see to it." if trim.is_smooth() else "The pumps move water. The wobble fades."
	if trim.into != WfRingTrim.NOWHERE:
		return "Water flows to the %s store. Press it again to stop." % trim.p["tanks"][trim.into]["name"]
	if trim.is_smooth():
		return "Smooth again. Water against people, evenly spread."
	return "%s Pump water to the other side." % trim.p["places"][int(trim.state["place"])]["name"]

func dial() -> Dictionary:
	_follow()
	return {"now": trim.off_kg_m(), "good_to": float(trim.p["smooth_kg_m"]), "bad_from": float(trim.p["limit_kg_m"]), "ends_at": float(trim.p["shown_to_kg_m"]), "says": "%.1f mm" % trim.wobble_mm()}

func in_ink() -> Color:
	return WfMachineLook.WATER

func out_ink() -> Color:
	return WfMachineLook.WATER if runs() else WfMenuLook.SHUT

func touch_picture() -> WfMenuPicture:
	return WfBalancePicture.new(self)

func parts() -> Array:
	return [
		WfMachinePart.make("Water stores", "tank", "Water is heavy and flows anywhere. It balances the people.", WfMachineLook.WATER, WfBalanceReasons.stores),
		WfMachinePart.make("Pumps", "pump", "They lift water from one store to the next.", WfMachineLook.WATER, WfBalanceReasons.pumps),
		WfMachinePart.make("Magnet bearing", "atom", "Magnets hold the ring. Nothing rubs, nothing wears.", WfMenuLook.CHOSEN, WfBalanceReasons.magnet_bearing),
		WfMachinePart.make("Catch bearing", "shut", "If the magnets fail, it catches the ring.", WfMenuLook.EDGE, WfBalanceReasons.catch_bearing),
		WfMachinePart.make("Power gap", "plug", "Power jumps the gap between two coils. No wire twists.", WfMenuLook.CHOSEN, WfBalanceReasons.power_gap),
		WfMachinePart.make("Turning pipe", "converter", "Sealed sleeves let water in while the ring turns.", WfMachineLook.WATER, WfBalanceReasons.turning_pipe),
	]
