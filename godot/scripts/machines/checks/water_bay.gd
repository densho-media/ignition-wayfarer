extends RefCounted
## The water bay as a visitor uses it: let slime grow until the flow no longer keeps up and time waits, look at the session, and swap the membranes.

const SHORT_OF_CAPACITY := 0.02

func touch(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	var live := points.live
	var began: Dictionary = machine.stocks().duplicate(true)
	await check.player.shot("water", points.centre(points.open))
	check.host.use()
	check._expect(not machine.runs(), "the lever does not let slime grow")
	await check._until(machine.is_clogged)
	check.notes["days_until_clogged"] = snappedf(_days(live), 0.1)
	await check._until(machine.waits)
	check.notes["days_until_time_waits"] = snappedf(_days(live), 0.1)
	var held: Dictionary = machine.stocks()
	check._expect(float(held["grey_w"]) > float(began["grey_w"]) + 100.0 and float(held["potable"]) < float(began["potable"]), "clogged membranes leave the tanks as they were")
	check._expect(machine.clean_days() > 2.0, "people run out of water before time waits")
	await check.player.shot("clogged", points.centre(points.open))
	var waits_at := _days(live)
	await check._frames(60)
	check._expect(_days(live) == waits_at, "days go on although the cups run dry")
	live.keep_in_session()
	var loading_us := Time.get_ticks_usec()
	var again := WfLiveRing.new()
	check._expect(again.load_once() and again.stocks(machine.letter()) == live.stocks(machine.letter()), "the session does not keep the slime")
	check.notes["water_reload_ms"] = (Time.get_ticks_usec() - loading_us) / 1000
	check.host.use()
	check._expect(machine.runs() and machine.flow_share() > 1.0 / (1.0 + 3.0 * 0.01) - SHORT_OF_CAPACITY, "fresh membranes do not bring the flow back")
	await check._until(func(): return machine.pace_in_words() != machine.ahead.in_words())
	check._expect(float(machine.stocks()["potable"]) >= float(live.provisions.q["potable_start"]), "the clean tank does not fill again")
	for error in live.provisions.ledgers(live.log.play.st["pv"]).values():
		check._expect(absf(error) < 1e-6, "water appears or vanishes")

func _days(live: WfLiveRing) -> float:
	return float(live.log.play.st["pv"]["t_s"]) / WfRingProvisions.DAY_S
