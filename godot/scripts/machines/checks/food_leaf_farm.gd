extends RefCounted
## The leaf farm as a visitor uses it: dim the lamps step by step until it is dark, see power, water and oxygen follow, light them again.

const SAME_SHARE := 0.05

func touch(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	var live := points.live
	await check.until(func(): return machine.BEDS.all(func(bed): return WfFoodBeds.lit(live, bed) > 0.0))
	await check.until(func(): return live.giving("A")["co2"] != 0.0)
	_compare_with_the_model(check, live)
	var full_w: float = machine.power_w()
	var full_people: float = machine.oxygen_people()
	check.expect(is_equal_approx(full_w, machine.power_w(true)) and full_people > 0.0, "the farm is not in full light at the start")
	await check.player.shot("full light", points.centre(points.open))
	var before_w := full_w
	for level in range(WfFoodBeds.FULL_LEVEL - 1, -1, -1):
		check.host.use()
		await check.until(func(): return machine.power_w() < before_w)
		check.expect(machine.level() == level, "the lever goes to level %d, not %d" % [machine.level(), level])
		before_w = machine.power_w()
		if level == 1:
			await check.player.shot("dim", points.centre(points.open))
	check.expect(machine.power_w() == 0.0 and machine.vapour_kg_s() == 0.0 and machine.oxygen_people() <= 0.0, "in the dark the farm still draws power or gives oxygen")
	await check.player.shot("dark", points.centre(points.open))
	live.keep_in_session()
	var again := WfLiveRing.new()
	check.expect(again.load_once() and again.layout == WfFoodBeds.LAYOUT and WfFoodBeds.level(again, machine.BEDS[0]) == 0, "the session does not keep the lamps")
	check.host.use()
	await check.until(func(): return machine.power_w() > 0.0)
	check.notes["farm"] = {"lamps_kW": snappedf(full_w * 0.001, 0.01), "oxygen_people": snappedf(full_people, 0.01), "air_C": snappedf(live.log.glance("A")[0] - 273.15, 0.1)}

## What the panel reads bed by bed has to add up to what the model takes out of the ring's air.
func _compare_with_the_model(check: WfMachinesCheck, live: WfLiveRing) -> void:
	var carbon_kg_s := 0.0
	for id in WfFoodBeds.farm_beds(live):
		carbon_kg_s += WfFoodBeds.oxygen_kg_s(live, id, WfFoodBeds.lit(live, id)) / live.provisions.O2_PER_C
	var taken := float(live.giving("A")["co2"]) / live.provisions.CO2_PER_C
	check.expect(absf(carbon_kg_s - taken) <= SAME_SHARE * absf(taken), "the beds take %s kg/s of carbon, the model %s" % [carbon_kg_s, taken])
