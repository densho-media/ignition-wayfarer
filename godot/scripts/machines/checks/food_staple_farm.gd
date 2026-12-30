extends RefCounted
## The staple farm as a visitor uses it: harvest each crop, weigh it, compare it with a day for twelve, and let ten days go by.

const SAME_KG := 0.05
const HARVEST_TAKES_FRAMES := 90

func touch(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	var live := points.live
	await check.player.shot("sowings", points.centre(points.open))
	var person_days := {}
	for i in machine.CROPS.size():
		points.sheet._choices[i].pressed.emit()
		var before := float(live.counted("A")["harvested"])
		points.sheet.throw_the_lever()
		var kg := float(machine.weighed["kg"])
		person_days[machine.crop_name()] = snappedf(machine.weighed["person_days"], 0.01)
		await check.frames(HARVEST_TAKES_FRAMES)
		check.expect(absf(float(live.counted("A")["harvested"]) - before - kg) <= SAME_KG * maxf(kg, 0.1), "the scale shows %s kg, the model picked %s" % [kg, float(live.counted("A")["harvested"]) - before])
		await check.player.shot(machine.crop_name(), points.centre(points.open))
		var age_days := float(WfFoodBeds.plantings(live, machine.bed())[WfFoodBeds.oldest(live, machine.bed())]["age_days"])
		var began := Time.get_ticks_msec()
		points.sheet.throw_the_lever()
		await check.frames(HARVEST_TAKES_FRAMES)
		check.notes["ten_days_ms"] = Time.get_ticks_msec() - began
		check.expect(machine.weighed.is_empty() and float(WfFoodBeds.plantings(live, machine.bed())[WfFoodBeds.oldest(live, machine.bed())]["age_days"]) != age_days, "ten days change nothing")
	check.expect(person_days["Potatoes"] > 2.0 * person_days["Salad"], "salad feeds as many as potatoes: %s" % person_days)
	points.sheet._choices[0].pressed.emit()
	check.notes["harvest_person_days"] = person_days
	check.notes["potato_bays"] = {"food": WfFoodBeds.bays_for_the_crew(live, "farm_potato", "food"), "oxygen": WfFoodBeds.bays_for_the_crew(live, "farm_potato", "o2")}
