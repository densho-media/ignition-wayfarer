extends RefCounted
## The air unit as a visitor uses it: stop the fan and start it again, then lend a fan to the other ring step by step, and live in one ring alone.

const SHOWN_H := 3.0
const ALONE_H := 36.0

func touch(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	await check._touch(points, machine)
	check._expect(machine.lending != null and machine.lending.offers().size() == 2, "the air unit offers no help to the other ring")
	if machine.lending != null:
		await _lend(check, points, machine)
		await _live_alone(check, points, machine)

func _lend(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	var live := points.live
	var help: WfRingLending = machine.lending
	var home := [live.people("A"), live.people("B")]
	points.sheet.pull(1)
	check._expect(help.beat() == WfRingLending.Beat.BROKEN and not live.has_power(help.theirs, "CO2") and live.has_power(help.mine, "CO2"), "the other ring's fan does not break")
	var before := live.co2_share(help.theirs)
	await _hours(check, live, SHOWN_H)
	check._expect(live.co2_share(help.theirs) > before, "no CO2 gathers in the other ring")
	await check.player.shot("lend_1_broken_" + help.mine, points.centre(points.open))
	check.host.use()
	check._expect(live.has_power(help.theirs, "CO2") and not live.has_power(help.mine, "CO2"), "the lent fan does not run in the other ring")
	before = live.co2_share(help.mine)
	await _hours(check, live, SHOWN_H)
	check._expect(live.co2_share(help.mine) > before and live.co2_share(help.theirs) < live.headache_share(), "the lent fan does not clear the other ring")
	await check.player.shot("lend_2_lent_" + help.mine, points.centre(points.open))
	_kept(check, live)
	check.host.use()
	check._expect(live.people(help.theirs) == WfRingLending.CREW and live.people(help.mine) == 0, "not all twelve go over")
	await _hours(check, live, SHOWN_H * 4.0)
	check._expect(machine.people_feel() < 1.0 and live.co2_share(help.theirs) < live.headache_share(), "one fan does not clear the breath of twelve")
	await check.player.shot("lend_3_together_" + help.mine, points.centre(points.open))
	check.host.use()
	check._expect(help.beat() == WfRingLending.Beat.NONE and [live.people("A"), live.people("B")] == home, "not everybody is home again")
	check._expect(WfRingServices.RINGS.all(func(ring): return live.has_power(ring, "CO2")), "a ring is left without its fan")

func _live_alone(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	var live := points.live
	var help: WfRingLending = machine.lending
	var equipment: Array = live.model.equipment.map(func(e): return e["id"])
	var running := func(): return equipment.filter(func(id): return live.is_on(help.theirs, id) and not id in live.provisions.q["lamp_W"])
	var lamps := func(): return live.stocks(help.theirs)["beds"].values().map(func(bed): return int(bed["level"]))
	var left := [running.call(), lamps.call()]
	points.sheet.pull(2)
	await _hours(check, live, SHOWN_H)
	check._expect(help.beat() == WfRingLending.Beat.ALONE and not equipment.any(func(id): return live.is_on(help.theirs, id)), "the other ring is not shut down")
	var water_kg := float(live.stocks(help.mine)["potable"])
	var began_s := live.log.now_s
	await _hours(check, live, ALONE_H)
	var lost_kg_a_day := (water_kg - float(live.stocks(help.mine)["potable"])) / (live.log.now_s - began_s) * WfRingProvisions.DAY_S
	check._expect(live.waits() == WfLiveRing.Waits.FOR_NOTHING and live.co2_share(help.mine) < live.headache_share(), "one ring alone does not keep twelve people well")
	check._expect(help.water_lasts_days() >= 5, "the clean water of one ring lasts only %d days" % help.water_lasts_days())
	check.notes["ring %s alone" % help.mine] = {"hours": snappedf((live.log.now_s - began_s) / WfLiveRing.HOUR_S, 0.1), "co2_percent": snappedf(100.0 * live.co2_share(help.mine), 0.01), "celsius": snappedf(live.celsius(help.mine), 0.1),
		"water_kg": snappedf(float(live.stocks(help.mine)["potable"]), 0.1), "water_lost_kg_a_day": snappedf(lost_kg_a_day, 0.1), "water_lasts_days": help.water_lasts_days()}
	await check.player.shot("alone_" + help.mine, points.centre(points.open))
	_kept(check, live)
	check.host.use()
	check._expect(help.beat() == WfRingLending.Beat.NONE and [running.call(), lamps.call()] == left, "the other ring does not come back as it was")
	await _hours(check, live, SHOWN_H)
	check._expect(live.waits() == WfLiveRing.Waits.FOR_NOTHING, "the reopened ring harms its people")

func _kept(check: WfMachinesCheck, live: WfLiveRing) -> void:
	var beat := int(WfSession.habitat[WfRingLending.KEPT_AS]["beat"])
	live.keep_in_session()
	WfSession.habitat = JSON.parse_string(JSON.stringify(WfSession.habitat))
	var again := WfLiveRing.new()
	check._expect(again.load_once() and again.log.save() == live.log.save() and int(WfSession.habitat[WfRingLending.KEPT_AS]["beat"]) == beat, "the session does not keep how one ring helps the other")

func _hours(check: WfMachinesCheck, live: WfLiveRing, hours: float) -> void:
	var until := live.log.now_s + hours * WfLiveRing.HOUR_S
	await check._until(func(): return live.log.now_s >= until or live.waits() != WfLiveRing.Waits.FOR_NOTHING)
