extends RefCounted
## The culture bay as a visitor uses it: lay each tank's jar on the plate, eat only that, and add the meal again.

func touch(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	for i in machine.TANKS.size():
		points.sheet._choices[i].pressed.emit()
		check.expect(machine.chosen == i and machine.said() == machine.TANKS[i][2], "%s is not chosen" % machine.TANKS[i][0])
		await check.player.shot(machine.TANKS[i][0], points.centre(points.open))
	points.sheet.throw_the_lever()
	check.expect(not machine.with_a_meal, "the meal stays on the plate")
	await check.player.shot("only a jar", points.centre(points.open))
	points.sheet.throw_the_lever()
	check.expect(machine.with_a_meal, "the meal does not come back")
	points.sheet._choices[0].pressed.emit()
