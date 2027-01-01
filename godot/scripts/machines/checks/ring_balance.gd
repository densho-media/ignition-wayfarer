extends RefCounted
## The balance as a visitor uses it: take it over while everybody gathers on one side, pump to the wrong store, then to the right ones until the
## ring turns smoothly, and hand it back to the pumps.

const TRIES := 12
const LOOK_AHEAD_S := 30.0

func touch(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	var trim: WfRingTrim = machine.trim
	var water_kg := _all_water_kg(trim)
	check._expect(trim.is_smooth(), "the ring is not balanced at the start")
	check.host.use()
	check._expect(not machine.runs() and trim.off_kg_m() > float(trim.p["limit_kg_m"]), "the crowd does not push the ring off balance")
	await check.player.shot("crowd", points.centre(points.open))
	var before := trim.off_kg_m()
	_press(points, _best_store(trim, -1.0))
	await check._frames(60)
	check._expect(trim.off_kg_m() > before, "water on the heavy side does not make it worse")
	points.sheet.show_state()
	await check.player.shot("pumping", points.centre(points.open))
	for i in TRIES:
		if trim.is_smooth():
			break
		_press(points, _best_store(trim, 1.0))
		var least := [trim.off_kg_m()]
		await check._until(func():
			var now := trim.off_kg_m()
			var past: bool = now > least[0] + 1.0
			least[0] = minf(least[0], now)
			return past or trim.is_smooth())
	check._expect(trim.is_smooth(), "the ring cannot be balanced by hand")
	check._expect(is_equal_approx(_all_water_kg(trim), water_kg), "water appears or vanishes")
	points.sheet.leave()
	check._expect(trim.into == WfRingTrim.NOWHERE, "the pump runs on after the visitor has left")
	await check._frames(3)
	check.host.use()
	WfSession.habitat = JSON.parse_string(JSON.stringify(WfSession.habitat))
	var again := WfRingTrim.load_package(machine.ring)
	check._expect(not again.state["by_itself"] and is_equal_approx(again.off_kg_m(), trim.off_kg_m()), "the session does not keep the water")
	WfSession.habitat[WfRingTrim.KEPT_AS[machine.ring]] = trim.state
	points.sheet.pull(0)
	check._expect(machine.runs(), "the pumps do not take over again")
	await check._until(func(): return trim.off_kg_m() < 1.0)
	await _match_the_rings(check, points, machine)

## Both ways bring the ship to rest, each undoing the other, and the pumps keep the rings matched afterwards.
func _match_the_rings(check: WfMachinesCheck, points: WfMachinePoints, machine: WfMachine) -> void:
	var rings: WfRingMatch = machine.rings
	check._expect(rings.ship_is_still(), "the rings are not matched at the start")
	points.sheet.pull(1)
	check._expect(machine.is_matching and not rings.ship_is_still(), "rings of unequal mass leave the ship still")
	await check.player.shot("match_1_as_built_" + machine.letter(), points.centre(points.open))
	points.sheet.pull(0)
	await check._until(rings.ship_is_still)
	check._expect(rings.ship_is_still() and rings.rpm("A") == rings.rpm("B"), "water does not match the rings")
	await check.player.shot("match_2_water_" + machine.letter(), points.centre(points.open))
	points.sheet.pull(1)
	await check._until(func(): return rings.water_kg("A") + rings.water_kg("B") <= 0.0 and rings.ship_is_still())
	check._expect(rings.ship_is_still() and rings.rpm("A") != rings.rpm("B"), "speed does not match the rings")
	await check.player.shot("match_3_speed_" + machine.letter(), points.centre(points.open))
	points.sheet.pull(2)
	check._expect(not machine.is_matching and rings.ship_is_still(), "the pumps do not keep the rings matched")

func _all_water_kg(trim: WfRingTrim) -> float:
	return trim.state["kg"].reduce(func(sum, kg): return sum + float(kg), 0.0)

## The store whose filling helps most for now (way 1), or does the most harm (-1).
func _best_store(trim: WfRingTrim, way: float) -> int:
	var kept: Array = trim.state["kg"].duplicate()
	var best := 0
	var best_off := INF
	for i in kept.size():
		trim._fill(i, LOOK_AHEAD_S)
		if way * trim.off_kg_m() < best_off:
			best = i
			best_off = way * trim.off_kg_m()
		trim.state["kg"].assign(kept)
	return best

func _press(points: WfMachinePoints, store: int) -> void:
	if points.machine_at(points.open).trim.into != store:
		points.sheet._choices[store + 1].pressed.emit()
