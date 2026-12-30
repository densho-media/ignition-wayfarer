extends RefCounted
## The waste bay as a visitor uses it: water comes back while the dryer runs; stop it until the bin is full and time waits, then start it again.

func touch(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	var live := points.live
	await check._until(func(): return machine.wet_kg() <= machine.TIDY_KG and minf(machine.since_opened()["won_back"], machine.since_opened()["pressed"]) > 1.0)
	check._expect(float(machine.since_opened()["pressed"]) > 1.0, "nothing is pressed while the dryer runs")
	await check.player.shot("waste", points.centre(points.open))
	check.host.use()
	check._expect(not machine.runs(), "the lever does not stop the dryer")
	await check._frames(3)
	var back: float = machine.won_back_kg()
	await check._until(machine.waits)
	check._expect(machine.won_back_kg() == back, "a cold dryer wins water back")
	await check.player.shot("full", points.centre(points.open))
	var full: float = machine.wet_kg()
	await check._frames(60)
	check._expect(machine.wet_kg() == full, "waste goes on piling up in a full bin")
	live.keep_in_session()
	var again := WfLiveRing.new()
	check._expect(again.load_once() and again.stocks("A") == live.stocks("A") and not again.is_on("A", "DRYER"), "the session does not keep the waste")
	check.host.use()
	check._expect(machine.runs(), "the lever does not start the dryer again")
	await check._until(func(): return machine.wet_kg() < machine.TIDY_KG)
	check._expect(machine.won_back_kg() > back + 5.0, "the water of the pile does not come back")
