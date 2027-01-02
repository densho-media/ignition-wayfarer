extends WfRefugeMachine
## The refuge's air unit: stop its fan and twelve people breathe the small room full within hours; shut the oxygen and nobody notices.

const PACE_H_S := 0.25

var _stopped_h := 0.0
var _shut_h := 0.0

func _init() -> void:
	super()
	name = "Air unit"
	icon = "fan"
	bay = "Prod_SPINE_REFUGE_Air_Fan"
	stops_with = [0]

func runs() -> bool:
	return not is_loaded() or stay.runs("FAN")

func valve_is_open() -> bool:
	return not stay.st["failed"]["OXYGEN"]

func throw_the_lever() -> void:
	stay.apply([0.0, "switch", "FAN", not stay.st["on"]["FAN"]])
	_stopped_h = stay.hours()

func turn_the_valve() -> void:
	stay.apply([0.0, "failed", "OXYGEN", valve_is_open()])
	_shut_h = stay.hours()

func pass_frame(frame_s: float) -> void:
	if not (runs() and valve_is_open() and is_well()):
		stay.pass_hours(frame_s * PACE_H_S)

func is_well() -> bool:
	return stay.people_feel() <= 0.0 and stay.air()["now"] <= 0.5 * stay.air()["good_to"]

func pace_h_s() -> float:
	return PACE_H_S

func pace_in_words() -> String:
	return "waits" if stay.harms() else super()

func levers() -> Array:
	return [
		[WfMenuPlace.make("Stop the fan" if runs() else "Start the fan", "shut" if runs() else "run", WfMachineLoop.LEVER, "", WfMenuPlace.Tone.MAIN), throw_the_lever],
		[WfMenuPlace.make("Shut the oxygen" if valve_is_open() else "Open the oxygen", "shut" if valve_is_open() else "run", WfRefugeAirPicture.VALVE), turn_the_valve]]

func state_now() -> String:
	return str([runs(), valve_is_open()])

func dial() -> Dictionary:
	return stay.air() if is_loaded() else {}

func also() -> Array:
	return [stay.oxygen_lost()]

func said() -> String:
	var air := stay.air()
	if not runs():
		var still_h := stay.hours() - _stopped_h
		if stay.harms() and air["now"] >= air["bad_from"]:
			return "After %.1f hours they gasp and get confused. Time waits until the fan runs." % still_h
		return "Headaches. The fan has stood still for %.1f hours." % still_h if air["now"] > air["good_to"] else "The fan stands still. Twelve people breathe the room full."
	if not valve_is_open():
		var shut_h := stay.hours() - _shut_h
		if stay.harms():
			return "After %.1f hours they fail, and nobody felt it coming. Time waits until the oxygen flows." % shut_h
		return "No new oxygen for %.1f hours. Nobody notices it." % shut_h
	return "Twelve people behind a shut door. All they breathe out goes through here." if is_well() else "The fan runs and oxygen flows. The air gets better."

func touch_picture() -> WfMenuPicture:
	return WfRefugeAirPicture.new(self)

func opened_says() -> String:
	return "The rings make oxygen again and again. In here it is only used up: 72 hours for twelve people, PROTOTYPE. A store of nitrogen is OPEN."

func parts() -> Array:
	return [
		WfMachinePart.make("Fan", "fan", "Without weight, breath hangs around your face. The fan carries it off.", WfMachineLook.CARBON, WfAirReasons.fan),
		WfMachinePart.make("Cartridge", "filter", "White powder binds the CO₂ for good. Then a fresh one goes in.", WfMenuLook.AIR, WfRefugeReasons.cartridge),
		WfMachinePart.make("Oxygen bottles", "tank", "They need no power. The valve lets in what people use up.", WfMachineLook.OXYGEN, WfRefugeReasons.bottles),
		WfMachinePart.make("Nozzle at each place", "drift", "Fresh air for every sleeper. It is there so that no used air stays.", WfMenuLook.AIR, WfRefugeReasons.nozzle),
	]
