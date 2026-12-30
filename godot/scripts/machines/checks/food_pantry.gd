extends RefCounted
## The pantry as a visitor uses it: count the days with the farms and without them, and let a week go by.

const SAME_KG := 1.0

func touch(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	var live := points.live
	var with_farms: float = machine.days()
	await check.player.shot("with the farms", points.centre(points.open))
	points.sheet.throw_the_lever()
	var boxes_only: float = machine.days()
	await check.player.shot("boxes only", points.centre(points.open))
	check.expect(with_farms > boxes_only and with_farms < 1.2 * boxes_only, "the farms add %s days to %s" % [with_farms - boxes_only, boxes_only])
	var stored := WfFoodBeds.stored_kg(live)
	points.sheet._choices[0].pressed.emit()
	await check.frames(90)
	var at_most: float = WfFoodBeds.CREW * float(live.provisions.q["food_kg_d"]) * machine.GOES_BY_DAYS
	var eaten := stored - WfFoodBeds.stored_kg(live)
	check.expect(eaten > 0.5 * at_most and eaten < at_most + SAME_KG, "in a week twelve people take %s kg of at most %s" % [eaten, at_most])
	points.sheet.throw_the_lever()
	check.expect(machine.with_the_farms, "the count stays without the farms")
	check.notes["pantry_days"] = {"with_farms": int(with_farms), "boxes_only": int(boxes_only)}
