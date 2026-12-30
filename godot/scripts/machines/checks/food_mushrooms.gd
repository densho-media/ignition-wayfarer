extends RefCounted
## The mushroom bay as a visitor uses it: leave out the steam and lose the bag, then bring the next one to dinner.

func touch(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	check._expect(machine.stage == machine.Stage.LEAVES, "the bay does not start with leaves")
	await check.player.shot("leaves", points.centre(points.open))
	points.sheet._choices[1].pressed.emit()
	check._expect(machine.stage == machine.Stage.MOULD, "a bag without steam does not turn mouldy")
	await check.player.shot("mould", points.centre(points.open))
	check.host.use()
	for reached in [machine.Stage.STEAMED, machine.Stage.THREADS, machine.Stage.FRUIT, machine.Stage.DINNER]:
		check.host.use()
		check._expect(machine.stage == reached, "the bag is at step %d, not %d" % [machine.stage, reached])
		await check.player.shot("step %d" % reached, points.centre(points.open))
	check.host.use()
	check._expect(machine.stage == machine.Stage.LEAVES, "no new bag follows")
	check.notes["leftovers_kg_a_day"] = snappedf(WfFoodBeds.leftovers_kg_a_day(points.live), 0.01)
