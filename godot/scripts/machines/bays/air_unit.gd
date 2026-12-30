extends WfMachine
## The air unit of ring A in its life-support bay: the fan, and what the CO2 of the people in the ring does with it and without it.

const EQUIPMENT := "CO2"
const RING_NAME := "A"
const PEOPLE_UNWELL := "DEGRADED"
const DIAL_ENDS_AT := 1.25              # of the share at which people feel unwell

func _init() -> void:
	name = "Air unit"
	icon = "fan"
	bay = "Prod_RA3_GDN_ECLSS"

func runs() -> bool:
	return not live.ready() or live.is_on(RING_NAME, EQUIPMENT)

func set_running(on: bool) -> void:
	live.switch(RING_NAME, EQUIPMENT, on)

func dial() -> Dictionary:
	if not live.ready():
		return {}
	var now := live.co2_share(RING_NAME)
	var unwell := live.share_at_kpa(live.cabin.band_kpa(PEOPLE_UNWELL))
	return {"now": now, "good_to": float(live.model.p["co2_max"]), "bad_from": unwell, "ends_at": DIAL_ENDS_AT * unwell, "says": "CO₂ %.2f %%" % (100.0 * now)}

func time_waits() -> bool:
	var reads := dial()
	return not runs() and not reads.is_empty() and float(reads["now"]) >= float(reads["bad_from"])

func said() -> String:
	var reads := dial()
	var good := float(reads["now"]) <= float(reads["good_to"])
	if runs():
		return "People breathe out CO₂. The fan draws it away." if good else "The fan runs. The air clears."
	if time_waits():
		return "Headaches. Time waits until the fan runs."
	return "The fan stands still. CO₂ gathers." if good else "Too much CO₂. People get tired."

func lever_name() -> String:
	return "Stop the fan" if runs() else "Start the fan"

func parts() -> Array:
	return [
		WfMachinePart.make("Fan", "fan", "Breath would hang around you. The fan carries it off.", WfMenuLook.CHOSEN, WfAirReasons.fan),
		WfMachinePart.make("Trace filter", "filter", "Charcoal holds smells and vapours.", WfMenuLook.CHOSEN, WfAirReasons.trace_filter),
		WfMachinePart.make("CO₂ trap", "bed", "Small beads hold the CO₂. Clean air goes on.", WfMachineLook.CARBON, WfAirReasons.co2_trap),
		WfMachinePart.make("Water maker", "tank", "CO₂ and hydrogen become water. Methane goes overboard.", WfMachineLook.WATER, WfAirReasons.water_maker),
		WfMachinePart.make("Oxygen maker", "atom", "Power splits water. The oxygen is for breathing.", WfMenuLook.AIR, WfAirReasons.oxygen_maker),
	]
