extends WfMachine
## The air unit of ring A in its life-support bay: the fan, and what the CO2 of the people in the ring does with it and without it.

const EQUIPMENT := "CO2"

func _init() -> void:
	name = "Air unit"
	icon = "fan"
	bay = "Prod_RA3_GDN_ECLSS"

func _is_switched_on() -> bool:
	return live.is_on(letter(), EQUIPMENT)

func runs() -> bool:
	return not live.ready() or live.has_power(letter(), EQUIPMENT)

func throw_the_lever() -> void:
	live.switch(letter(), EQUIPMENT, not _is_switched_on())

func dial() -> Dictionary:
	return WfRingDials.air(live, letter())

func also() -> Array:
	return [WfRingDials.heat(live, letter())]

func said() -> String:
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
