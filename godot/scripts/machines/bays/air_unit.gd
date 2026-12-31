extends WfMachine
## The air unit of a ring in its air bay: the fan, and what the CO2 of the people in the ring does with it and without it. Once both rings
## have one, each can lend the other its fan or carry all twelve alone (WfRingLending).

const EQUIPMENT := "CO2"
const IN_BOTH_RINGS := ["Prod_RA_AIR_Fan", "Prod_RB_AIR_Fan"]

var lending: WfRingLending = null

func _init() -> void:
	name = "Air unit"
	icon = "fan"
	bay = IN_BOTH_RINGS[0]
	reach_m = 2.4
	sign_above_deck_m = 2.09

func settle_in(points: WfMachinePoints) -> void:
	if WfMachinePoints.shows_closed_bays() or IN_BOTH_RINGS.all(func(one): return points.part(one) != null):
		lending = WfRingLending.new(live, letter())

func is_helping() -> bool:
	return lending != null and lending.beat() != WfRingLending.Beat.NONE

func _is_switched_on() -> bool:
	return live.is_on(letter(), EQUIPMENT)

func runs() -> bool:
	return not live.ready() or live.has_power(letter(), EQUIPMENT)

func throw_the_lever() -> void:
	live.switch(letter(), EQUIPMENT, not _is_switched_on())

func levers() -> Array:
	if lending == null:
		return super()
	if is_helping():
		var next := lending.next_step()
		return [[WfMenuPlace.make(next[0], next[1], WfMachineLoop.LEVER, "", WfMenuPlace.Tone.MAIN), next[2]]]
	return super() + lending.offers().map(func(offer): return [WfMenuPlace.make(offer[0], offer[1]), offer[2]])

func lever_after(_pulled: int) -> int:
	return 0

func state_now() -> String:
	return str([super(), lending.beat() if lending != null else 0, lending.offers().size() if lending != null else 0])

func touch_picture() -> WfMenuPicture:
	return WfTwoRingsPicture.new(lending) if is_helping() else super()

func dial() -> Dictionary:
	return WfRingDials.air(live, letter())

func also() -> Array:
	return [WfRingDials.heat(live, letter())]

func said() -> String:
	if is_helping():
		return "Headaches. Time waits until you help." if live.waits() == WfLiveRing.Waits.FOR_AIR else lending.said()
	var reads := dial()
	var good := float(reads["now"]) <= float(reads["good_to"])
	match live.waits():
		WfLiveRing.Waits.FOR_AIR: return "Headaches. Time waits until the fan runs."
		WfLiveRing.Waits.FOR_COOLING: return "The ring is too hot. Time waits until it is cooled."
	if runs():
		return "People breathe out CO₂. The fan draws it away." if good else "The fan runs. The air clears."
	if _is_switched_on():
		return "The fan has no power. CO₂ gathers."
	return "The fan stands still. CO₂ gathers." if good else "Too much CO₂. People get tired."

func lever_name() -> String:
	return "Stop the fan" if _is_switched_on() else "Start the fan"

func lever_icon() -> String:
	return "shut" if _is_switched_on() else "run"

func parts() -> Array:
	return [
		WfMachinePart.make("Fan", "fan", "Breath would hang around you. The fan carries it off.", WfMenuLook.CHOSEN, WfAirReasons.fan),
		WfMachinePart.make("Trace filter", "filter", "Charcoal holds smells and vapours.", WfMenuLook.CHOSEN, WfAirReasons.trace_filter),
		WfMachinePart.make("CO₂ trap", "bed", "Small beads hold the CO₂. Clean air goes on.", WfMachineLook.CARBON, WfAirReasons.co2_trap),
		WfMachinePart.make("Water maker", "tank", "CO₂ and hydrogen become water. Methane goes overboard.", WfMachineLook.WATER, WfAirReasons.water_maker),
		WfMachinePart.make("Oxygen maker", "atom", "Power splits water. The oxygen is for breathing.", WfMenuLook.AIR, WfAirReasons.oxygen_maker),
	]
