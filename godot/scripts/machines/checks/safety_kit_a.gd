extends RefCounted
## The safety kit as a visitor uses it: make a practice hole, listen at a wrong wall and at the right one, let the air go until time waits, foam it,
## see that the lost air stays lost, let new air in and send a plate out.

func touch(check: WfMachinesCheck, points: WfMachinePoints, kit: WfSafetyKit) -> void:
	var host := check.host
	var leak := kit.leak
	var door: String = leak.kit["doors"][0]
	var plates := int(leak.state["plates"])
	check._expect(points.holds_shut(door) == "", "a door is held while nothing leaks")
	host.use()
	check._expect(leak.state["phase"] == "LEAKING" and kit.is_searching(), "the kit makes no practice hole")
	var hole := int(leak.state["hole_at"])
	check._expect(range(int(leak.p["wall_panels"])).all(func(wall): return _place("Wall %d" % (wall + 1), points) != null), "the walls cannot be pressed")
	await check.player.shot("searching_" + kit._kit, points.centre(points.open))
	_press("Wall %d" % ((hole + 1) % int(leak.p["wall_panels"]) + 1), points, check)
	check._expect(kit.is_searching(), "a wrong wall counts as the hole")
	_press("Wall %d" % (hole + 1), points, check)
	check._expect(not kit.is_searching() and kit.lever_name() == "Foam it", "the right wall does not show the hole")
	await check._until(func(): return kit.waits())
	check._expect(leak.oxygen_kpa() >= float(leak.p["low_oxygen_kpa"]) * 0.999, "the air falls below what people can stand")
	_doors(check, points, kit, door)
	await check.player.shot("found_" + kit._kit, points.centre(points.open))
	host.use()
	await check._until(func(): return leak.state["phase"] == "SEALED")
	var left_kg := float(leak.state["gas_kg"])
	await check._frames(120)
	check._expect(is_equal_approx(float(leak.state["gas_kg"]), left_kg), "the air changes behind the foam")
	check._expect(points.holds_shut(door) != "", "foam alone opens the doors")
	points.sheet.show_state()
	host.use()
	await check._until(func(): return leak.state["phase"] == "PATCHED")
	check._expect(is_equal_approx(float(leak.state["spent_kg"]), leak.full_kg - left_kg), "the new air is not what was lost")
	check._expect(leak.has_hole() and points.holds_shut(door) == "", "the doors stay shut although the air is back, or the foam mended the hole")
	WfSession.habitat = JSON.parse_string(JSON.stringify(WfSession.habitat))
	var again := WfRingLeak.load_package(kit._kit)
	check._expect(again.state["phase"] == "PATCHED" and is_equal_approx(float(again.state["spent_kg"]), float(leak.state["spent_kg"])), "the session does not keep the foamed hole")
	WfSession.habitat[WfRingLeak.KEPT_AS][kit._kit] = leak.state
	await check._frames(3)
	await check.player.shot("patched_" + kit._kit, points.centre(points.open))
	host.use()
	check._expect(not leak.has_hole() and int(leak.state["plates"]) == plates + 1, "the plate does not close the hole")
	check.notes["air_lost_kg"] = snappedf(leak.full_kg - left_kg, 0.01)

func _press(named: String, points: WfMachinePoints, check: WfMachinesCheck) -> void:
	var place := _place(named, points)
	check._expect(place != null, "there is no %s to press" % named)
	if place != null:
		place.pressed.emit()

func _place(named: String, points: WfMachinePoints) -> WfMenuPlace:
	var at := points.sheet._choices.find_custom(func(place): return place.text == named)
	return points.sheet._choices[at] if at >= 0 else null

## From outside the section its doors stay shut, by hand and by themselves; whoever is inside gets out.
func _doors(check: WfMachinesCheck, points: WfMachinePoints, kit: WfSafetyKit, door: String) -> void:
	var host := check.host
	check._expect(points.holds_shut(door) != "" and host._toggle_door(door) == "" and host.circ_doors[door]["target"] < 1.0, "a door opens into thin air")
	var stood := host.actor.global_position
	var middle := (float(kit.leak.kit["t_rad"][0]) + float(kit.leak.kit["t_rad"][1])) * 0.5
	check._expect(kit.is_behind_the_doors(middle) and not kit.is_behind_the_doors(points._turned_rad()), "the kit stands in the section it mends")
	host.actor.global_position = stood.rotated(Vector3.RIGHT, middle - points._turned_rad())
	check._expect(points.holds_shut(door) == "", "a visitor inside the section is locked in")
	host.actor.global_position = stood
