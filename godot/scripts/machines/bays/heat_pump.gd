extends WfMachine
## The cooling of ring A in its heat bay: two loops, the heat pump and the rim that sends the heat off as light.

const LOOPS := ["P1", "P2"]
const COOLER := "CHX"
const HEAT_PUMP := "HP"

func _init() -> void:
	name = "Cooling"
	icon = "cooler"
	bay = "Prod_RA_HEAT_Frame"
	stops_with = [0, 1]
	stands_in = "Ring_1_Circ_Light_2_07"
	reach_m = 2.4
	sign_above_deck_m = 2.03
	sign_turns = false

func _is_open(loop: int) -> bool:
	return live.is_on(letter(), LOOPS[loop])

func _moves(loop: int) -> bool:
	return live.has_power(letter(), LOOPS[loop])

func _moving() -> int:
	return range(LOOPS.size()).filter(_moves).size()

func _is_cooled() -> bool:
	return live.has_power(letter(), COOLER) and live.has_power(letter(), HEAT_PUMP)

func _leaves_kw() -> float:
	return live.rate(letter(), WfLiveRing.REJECTED) * 0.001

func runs() -> bool:
	return not live.ready() or _moving() > 0 and _is_cooled()

func in_ink() -> Color:
	return WfMachineLook.ink_of_heat(0.75)

func out_ink() -> Color:
	return WfMachineLook.ink_of_heat(0.0) if runs() else WfMenuLook.SHUT

func dial() -> Dictionary:
	return WfRingDials.heat(live, letter())

func also() -> Array:
	return [WfRingDials.air(live, letter())]

func levers() -> Array:
	return range(LOOPS.size()).map(func(loop): return [
		WfMenuPlace.make("%s loop %d" % ["Shut" if _is_open(loop) else "Open", loop + 1], "shut" if _is_open(loop) else "run", "", "", WfMenuPlace.Tone.MAIN if loop == 0 else WfMenuPlace.Tone.PLAIN), _turn.bind(loop)])

func _turn(loop: int) -> void:
	live.switch(letter(), LOOPS[loop], not _is_open(loop))

func state_now() -> String:
	return str(range(LOOPS.size()).map(func(loop): return [_is_open(loop), _moves(loop)]))

func said() -> String:
	match live.waits():
		WfLiveRing.Waits.FOR_AIR: return "Headaches. Time waits until the air unit runs."
		WfLiveRing.Waits.FOR_COOLING: return "Too hot for people. Time waits until %s." % ("a loop runs" if _is_cooled() else "the heat pump has power")
	if not _is_cooled():
		return "The heat pump has no power. The heat stays in the ring."
	if _moving() == 0:
		return "Both loops stand still. The heat stays in the ring."
	var is_warm := float(dial()["now"]) > float(dial()["good_to"])
	if _moving() == 1:
		return "One loop alone. The ring stays a little warmer."
	return "Both loops run. The ring cools down." if is_warm else "Two loops carry the heat to the rim. There it leaves as light."

func touch_picture() -> WfMenuPicture:
	return WfHeatLoops.new(self, _moves, _leaves_kw)

func parts() -> Array:
	return [
		WfMachinePart.make("Cabin cooler", "cooler", "People and lamps warm the air. Cold pipes take the heat.", WfMachineLook.ink_of_heat(0.4), WfHeatReasons.cabin_cooler),
		WfMachinePart.make("Two loops", "pump", "Water carries the heat away. One loop can stand in for the other.", WfMachineLook.ink_of_heat(0.4), WfHeatReasons.pumps),
		WfMachinePart.make("Heat pump", "heat_pump", "Heat does not climb by itself. The pump lifts it to a hot rim.", WfMachineLook.ink_of_heat(0.9), WfHeatReasons.heat_pump),
		WfMachinePart.make("Rim radiator", "sunlight", "Vacuum does not cool. Heat only leaves as light, from the rim.", WfMachineLook.ink_of_heat(0.9), WfHeatReasons.rim),
	]
