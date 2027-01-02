extends WfRefugeMachine
## The refuge's store of power: choose what runs and what sleeps, let three days pass, and see who is well at the end. One of the two stores can fail.

enum Goes {NOT_YET, ON, HALTED}

const PACE_H_S := 6.0
const STORES := 2
const LOADS := ["FAN", "WATCH", "PUMP", "LIGHT", "RADIO", "HEATER"]
const NAMES := {"FAN": "Fan", "WATCH": "Air watch", "PUMP": "Wall pump", "LIGHT": "Lights", "RADIO": "Radio", "HEATER": "Heater"}
const ICONS := {"FAN": "fan", "WATCH": "inspect", "PUMP": "pump", "LIGHT": "light", "RADIO": "voice", "HEATER": "flame"}

var dark_since_h := INF
var _goes := Goes.NOT_YET
var _one_failed := false
var _asleep := {}

func _init() -> void:
	super()
	name = "Store of power"
	icon = "battery"
	bay = "Survival_Refuge_Energy_Store_Aft"
	sign_turns = false

func runs() -> bool:
	return not is_loaded() or not is_dark()

func is_dark() -> bool:
	return stay.seen()["runs"].is_empty()

func is_asleep(load_id: String) -> bool:
	return _asleep.has(load_id)

func one_has_failed() -> bool:
	return _one_failed

func is_over() -> bool:
	return has_held() or stay.harms()

func has_held() -> bool:
	return stay.hours() >= stay.planned_h()

func let_go() -> void:
	_asleep.clear()
	_one_failed = false
	_begin_again()

func _begin_again() -> void:
	stay.begin()
	_goes = Goes.NOT_YET
	dark_since_h = INF
	stay.apply([0.0, "failed", "MODULE_1", _one_failed])
	for load_id in LOADS:
		stay.apply([0.0, "switch", load_id, not is_asleep(load_id)])

func throw_the_lever() -> void:
	if is_over():
		_begin_again()
	else:
		_goes = Goes.HALTED if _goes == Goes.ON else Goes.ON

func _break_or_mend() -> void:
	_one_failed = not _one_failed
	_begin_again()

func put_to_sleep_or_wake(load_id: String) -> void:
	if is_asleep(load_id):
		_asleep.erase(load_id)
	else:
		_asleep[load_id] = true
	if is_over():
		_begin_again()
	else:
		stay.apply([0.0, "switch", load_id, not is_asleep(load_id)])

func pass_frame(frame_s: float) -> void:
	if _goes != Goes.ON or is_over():
		return
	stay.pass_hours(frame_s * PACE_H_S, stay.planned_h())
	if is_dark() and dark_since_h == INF and not stay.st["on"].values().all(func(on): return not on):
		dark_since_h = stay.hours()

func pace_h_s() -> float:
	return PACE_H_S

func draws_W() -> float:
	return LOADS.filter(func(load_id): return not is_asleep(load_id)).reduce(func(sum, load_id): return sum + stay.life.p["loads_W"][load_id], 0.0)

func at_least_h() -> float:
	return stay.life.usable_J(stay.st) / draws_W() / WfRefugeLife.HOUR_S if draws_W() > 0.0 else INF

func kwh_left() -> float:
	return stay.life.usable_J(stay.st) / 3.6e6

func store_share(i: int) -> float:
	return stay.st["energy"][i] / stay.life.p["stores"]["energy"][i]

func lever_name() -> String:
	if is_over():
		return "Try again"
	return {Goes.NOT_YET: "Let three days pass", Goes.ON: "Wait", Goes.HALTED: "Go on"}[_goes]

func lever_icon() -> String:
	return "again" if is_over() else "pause" if _goes == Goes.ON else "run"

func levers() -> Array:
	return [
		[WfMenuPlace.make(lever_name(), lever_icon(), "", "", WfMenuPlace.Tone.MAIN), throw_the_lever],
		[WfMenuPlace.make("Mend the store" if _one_failed else "One store fails", "workshop" if _one_failed else "alert"), _break_or_mend],
	] + LOADS.map(func(load_id): return [_place_of(load_id), put_to_sleep_or_wake.bind(load_id)])

func _place_of(load_id: String) -> WfMenuPlace:
	var note := "asleep" if is_asleep(load_id) else "no power" if is_dark() else "warm enough" if not stay.runs(load_id) else "%d W" % roundi(stay.life.p["loads_W"][load_id])
	var tone := WfMenuPlace.Tone.OFF if is_asleep(load_id) else WfMenuPlace.Tone.BAD if is_dark() else WfMenuPlace.Tone.PLAIN
	return WfMenuPlace.make(NAMES[load_id], ICONS[load_id], load_id, note, tone)

func state_now() -> String:
	return str([_goes, _one_failed, _asleep.keys(), is_dark(), is_over()])

func said() -> String:
	if has_held():
		return "Three days later all twelve are well. %d kWh are left." % int(kwh_left())
	if stay.harms():
		if is_asleep("FAN"):
			return "After %d hours the air is bad. The fan must run." % int(stay.hours())
		return "Dark after %d hours. The fan stood still, and by hour %d the air was bad. Put something to sleep." % [int(dark_since_h), int(stay.hours())]
	if is_dark() and not is_asleep("FAN"):
		return "Dark. The fan stands still, and the air gets worse."
	if _goes != Goes.NOT_YET:
		return "Hour %d of %d." % [int(stay.hours()), int(stay.planned_h())]
	if is_asleep("FAN"):
		return "Without the fan the air lasts twelve people about %d hours." % int(stay.without_fan_h())
	if at_least_h() >= stay.planned_h():
		return "%d W. That is enough for three days." % roundi(draws_W())
	return "What must run, what may sleep? All this may be dark after %d hours. Three days are %d." % [int(at_least_h()), int(stay.planned_h())]

func in_ink() -> Color:
	return WfMenuLook.CHOSEN

func out_ink() -> Color:
	return WfMenuLook.CHOSEN if runs() else WfMenuLook.SHUT

func touch_picture() -> WfMenuPicture:
	return WfRefugePowerPicture.new(self)

func opened_says() -> String:
	return "The ship is dark, so nothing is charged. 72 kWh, 61 of them usable: PROTOTYPE, like what each thing draws."

func parts() -> Array:
	return [
		WfMachinePart.make("Two stores", "battery", "If one fails, the other carries on.", WfMenuLook.CHOSEN, WfRefugeReasons.two_stores),
		WfMachinePart.make("A switch for each", "plug", "What nobody needs now can sleep. The rest lasts longer.", WfMenuLook.CHOSEN, WfRefugeReasons.switches),
		WfMachinePart.make("Air watch", "inspect", "Nobody can feel that oxygen is missing. This can.", WfMenuLook.AIR, WfRefugeReasons.air_watch),
	]
