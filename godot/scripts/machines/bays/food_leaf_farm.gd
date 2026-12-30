extends WfFoodMachine
## The leaf and fruit farm of a ring: one lever dims the lamps over salad and tomatoes, and power, water in the air and oxygen follow.

const BEDS := ["farm_leaf", "farm_fruit"]

func _init() -> void:
	name = "Leaf and fruit farm"
	icon = "leaf"
	bay = "Prod_RA_LEAF_Control_Board"
	stands_in = "Ring_1_Circ_Light_3_02"

func prepare() -> bool:
	WfFoodBeds.join(live, letter())
	return true

func level() -> int:
	return WfFoodBeds.level(live, BEDS[0], letter()) if live.ready() else WfFoodBeds.FULL_LEVEL

func throw_the_lever() -> void:
	var next := level() - 1 if level() > 0 else WfFoodBeds.FULL_LEVEL
	for bed in BEDS:
		WfFoodBeds.set_level(live, bed, next, letter())

func runs() -> bool:
	return level() > 0

func lever_name() -> String:
	return "Dim the lamps" if runs() else "Light the lamps"

func lever_icon() -> String:
	return "light"

func _of_all_beds(amount: Callable, full: bool) -> float:
	return BEDS.reduce(func(sum, bed): return sum + amount.call(live, bed, 1.0 if full else WfFoodBeds.lit(live, bed, letter()), letter()), 0.0)

func power_w(full := false) -> float:
	return _of_all_beds(WfFoodBeds.lamp_w, full)

func vapour_kg_s(full := false) -> float:
	return _of_all_beds(WfFoodBeds.vapour_kg_s, full)

func oxygen_people(full := false) -> float:
	return WfFoodBeds.people_in_oxygen(live, _of_all_beds(WfFoodBeds.oxygen_kg_s, full))

func oxygen_people_a_day() -> float:
	return BEDS.reduce(func(sum, bed): return sum + WfFoodBeds.people_in_oxygen_a_day(live, bed, letter()), 0.0)

func tells() -> String:
	if not runs():
		return "In the dark plants stand still. They breathe oxygen in, like you."
	if WfFoodBeds.lamps_rest(live, letter()):
		return "The ring is too warm. The lamps rest until it cools."
	var asleep := BEDS.filter(func(bed): return not WfFoodBeds.is_day(live, bed, letter()))
	if asleep.size() == BEDS.size():
		return "Night in the farm. The lamps rest, the plants breathe."
	if asleep.size() == 1:
		return "Night for the %s. The other lamps burn on." % ("salad" if asleep[0] == BEDS[0] else "tomatoes")
	if level() == WfFoodBeds.FULL_LEVEL:
		return "Full light. Plants drink, breathe out oxygen and grow."
	return "Less light, less power. Plants and air slow down too."

func touch_picture() -> WfMenuPicture:
	return WfFoodLampPicture.new(self)

func in_ink() -> Color:
	return WfFoodLook.LAMP

func out_ink() -> Color:
	return WfMachineLook.GOOD

func parts() -> Array:
	return [
		WfMachinePart.make("Lamps", "light", "No sun gets in here. Lamps are the biggest load on the ring.", WfFoodLook.LAMP, WfFoodReasons.lamps),
		WfMachinePart.make("Trays", "bed", "A lid holds the roots, whichever way is down.", WfFoodLook.SALAD, WfFoodReasons.tray_lid),
		WfMachinePart.make("Water pipe", "tank", "Plants drink a lot and sweat it out. The ring wins it back.", WfMachineLook.WATER, WfFoodReasons.water_pipe),
		WfMachinePart.make("Latches", "shut", "When the engine pushes, aft is down. Latches keep the trays in.", WfMenuLook.CHOSEN, WfFoodReasons.latch),
	]
