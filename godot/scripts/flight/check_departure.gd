class_name WfDepartureCheck
extends Node
## #250 headless check of the departure watched from the helm, the lookout, the drone and the Yard (res://scenes/helm.tscn -- --check-departure):
## changing places leaves the flight bit for bit alone, a skip equals the wait, the drone is home before the engine lights, steering works
## from every place, the ship shrinks and its signal takes longer, and a calm picture stands still. Prints one WF_GODOT_DEPARTURE line and quits.

const PLACES := ["lookout", "drone", "yard"]
const FLOWN_WITHIN_S := 90.0
const SAME_PLACE_M := 0.001

var fails := []
var notes := {}
var voyage: WfVoyage

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run()

func expect(held: bool, what: String) -> void:
	if not held:
		fails.append(what)

func _run() -> void:
	get_tree().root.size = Vector2i(1280, 720)
	WfInput.touch_intro_done = true
	WfSession.fly("voyage")
	get_tree().reload_current_scene()
	await _ticks(10)
	var helm = get_tree().current_scene
	voyage = WfSession.flight
	_light_and_shadow()
	await _every_place(helm, "MOORED", PLACES)
	voyage.command_helm("go", "MARS")
	await _ticks(3)
	expect(voyage.phase == "TOW", "the tugs pull (%s)" % voyage.phase)
	await _every_place(helm, "TOW", PLACES)
	await _calm_picture(helm)
	await _skip_to(helm, "CLEAR")
	await _every_place(helm, "CLEAR", PLACES)
	await _steered_from_every_place(helm)
	await _drone_comes_home(helm)
	await _every_place(helm, "TURN", ["lookout"])
	await _skip_to(helm, "BURN")
	await _every_place(helm, "BURN", ["lookout"])
	await _ship_grows_small(helm)
	print("WF_GODOT_DEPARTURE ", JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	get_tree().quit(0 if fails.is_empty() else 1)

func _every_place(helm, phase: String, expected: Array) -> void:
	voyage.paused = true
	await _ticks(2)
	expect(voyage.phase == phase, "%s is watched (%s)" % [phase, voyage.phase])
	var before := voyage.state_hash()
	var met := voyage.met
	var seen := []
	var said := {}
	for i in expected.size():
		await _press(helm, "helm.view")
		var place: String = helm.watch.place
		seen.append(place)
		said[place] = helm.hud.text
		var hud: String = helm.hud.text
		expect((hud.contains("At its berth") if phase == "MOORED" else hud.contains("Yard to ship") and hud.contains("signal")) and (hud.contains("Sunlight") or hud.contains("shadow")), "%s in %s tells distance, signal and light" % [place, phase])
		expect(hud.contains("Prototype"), "%s in %s names its prototype assumptions" % [place, phase])
		expect(helm.voyage_helm.yard.tugs().visible == voyage.under_tow(), "%s in %s shows the tugs of the flight" % [place, phase])
		if place == "drone":
			_drone_is_clear(helm, phase)
		if place != "yard":
			expect(helm.ship.visible and helm.ship.scale == Vector3.ONE, "%s in %s shows the ship at full size" % [place, phase])
		if place == "yard":
			await _press(helm, "helm.camera")
			expect(helm.watch.telescope_i == 1 and helm.watch.from_the_yard(), "the camera button is the Yard's telescope")
		expect(not helm.cam.position.is_zero_approx() and helm.cam.transform.is_finite(), "%s in %s has a camera" % [place, phase])
	expect(seen == expected, "%s offers its places in order (%s)" % [phase, seen])
	await _press(helm, "helm.view")
	expect(helm.watch.place == WfDepartureWatch.FOLLOW and helm.ship.visible and helm.ship.scale == Vector3.ONE and helm.engine_glow.scale == Vector3.ONE
		and helm.cam.fov == WfDepartureWatch.FOLLOW_FOV_DEG and helm.cam.near == WfDepartureWatch.FOLLOW_NEAR_M, "the last press gives the following camera back in %s" % phase)
	expect(voyage.state_hash() == before and voyage.met == met, "looking from everywhere in %s leaves ship and clock alone" % phase)
	notes[phase] = {"yard": said.get("yard", "").split("\n").slice(3, 6)}
	voyage.paused = false

func _light_and_shadow() -> void:
	var moon := voyage.body_place("MOON", voyage.t)
	var sun_way := Vector3(moon[0], moon[1], moon[2]).normalized()
	var behind := _sample_beside(moon, sun_way * 4.0e6)
	var before := _sample_beside(moon, sun_way * -4.0e6)
	expect(voyage.sunlight(behind)["lit"] == 0.0 and voyage.sunlight(behind)["shaded_by"] == "the Moon", "it is dark behind the Moon")
	expect(voyage.sunlight(before)["lit"] == 1.0, "and light before it")
	var here := voyage.yard_state(voyage.t)
	var to_yard := Vector3(here[0] - moon[0], here[1] - moon[1], here[2] - moon[2])
	expect(voyage.hides_the_ship_from_the_yard(_sample_beside(moon, -to_yard)) == "the Moon", "the Moon hides a ship on its far side")
	expect(voyage.hides_the_ship_from_the_yard(_sample_beside(moon, to_yard * 1.2)) == "", "a ship on the near side is seen")

func _sample_beside(body: PackedFloat64Array, away: Vector3) -> Dictionary:
	return {"t": voyage.t, "r": [body[0] + away.x, body[1] + away.y, body[2] + away.z]}

func _drone_is_clear(helm, phase: String) -> void:
	var hull: AABB = helm.voyage_helm._ship_box
	var watch: WfDepartureWatch = helm.watch
	var nearest := INF
	for k in 200:
		watch.look(Vector2(0.11, sin(k * 0.7) * 0.4))
		watch.place_camera(1.0 if not watch.calm else 0.0, helm.cam)
		var beside: Vector3 = helm.cam.position.clamp(hull.position, hull.end)
		nearest = minf(nearest, helm.cam.position.distance_to(beside))
		if phase == "MOORED":
			expect(helm.cam.position.z > hull.position.z and helm.cam.position.y > hull.position.y, "the drone stays out of the cradle (%s)" % helm.cam.position)
	expect(nearest >= WfDepartureWatch.DRONE_CLEARANCE_M - 0.01, "the drone keeps its distance in %s (%.1f m)" % [phase, nearest])

## The same tow, once watched to its end and once skipped.
func _skip_to(helm, next: String) -> void:
	voyage.paused = true
	await _ticks(2)
	var waited: WfVoyage = voyage.copy()
	var before := waited.phase
	var steps := 0
	while waited.phase == before and steps < WfVoyage.MOST_SKIPPED_STEPS:
		waited.step()
		steps += 1
	await _press(helm, "helm.skip", "helm.onward")
	expect(voyage.phase == next, "skip leads to %s (%s)" % [next, voyage.phase])
	expect(voyage.t == waited.t and voyage.s == waited.s and voyage.phase == waited.phase, "a skip to %s ends where the wait ends" % next)
	expect(voyage.warp() == 1.0, "after a skip time runs normally")
	voyage.paused = false

func _calm_picture(helm) -> void:
	await _press(helm, "helm.view")
	await _press(helm, "helm.view")
	expect(helm.watch.place == "drone", "the drone flies under tow (%s)" % helm.watch.place)
	helm.watch.calm = false
	var before: Vector3 = helm.cam.position
	await _ticks(60)
	expect(helm.cam.position.distance_to(before) > 0.01, "the drone moves along the hull")
	helm.watch.calm = true
	await _ticks(2)
	before = helm.cam.position
	await _ticks(60)
	expect(helm.cam.position.distance_to(before) < SAME_PLACE_M, "with reduced motion the drone stands still")
	await _back_to_follow(helm)
	helm.view.calm = true
	helm.view.film()
	await _ticks(5)
	before = helm.cam.position
	await _ticks(60)
	expect(helm.cam.position.distance_to(before) < SAME_PLACE_M, "with reduced motion the following camera stands still under tow")

func _steered_from_every_place(helm) -> void:
	var kept := voyage.save()
	for place in PLACES:
		voyage.paused = false
		helm.watch.go_to(place)
		await _press(helm, "helm.yaw_left", "helm.steer")
		expect(voyage.phase == "HAND" and helm.watch.place == (place if place != "drone" else WfDepartureWatch.FOLLOW), "steering works from the place %s (%s, %s)" % [place, voyage.phase, helm.watch.place])
		await _press(helm, "helm.guide")
		expect(voyage.phase in ["CLEAR", "TURN"], "the autopilot takes over again (%s)" % voyage.phase)
	voyage.restore(kept)
	await _back_to_follow(helm)

func _drone_comes_home(helm) -> void:
	helm.watch.go_to("yard")
	await _ticks(3)
	helm.watch.go_to("drone")
	await _ticks(3)
	expect(helm.ship.visible and helm.ship.scale == Vector3.ONE, "straight from the Yard to the drone the ship is at full size")
	await _press(helm, "helm.skip", "helm.onward")
	expect(voyage.phase == "TURN" and helm.watch.place == WfDepartureWatch.FOLLOW, "the drone is home before the ship turns for its burn (%s, %s)" % [voyage.phase, helm.watch.place])

func _ship_grows_small(helm) -> void:
	helm.watch.go_to("yard")
	voyage.paused = false
	var far := []
	var seen_deg := []
	for k in 4:
		await _ticks(5)
		far.append(voyage.yard_distance_m(voyage.sample()))
		var scaled: float = helm.ship.scale.x * helm.voyage_helm._ship_box.size.x
		seen_deg.append(rad_to_deg(2.0 * atan(0.5 * scaled / helm.cam.position.length())))
		var true_deg := rad_to_deg(2.0 * atan(0.5 * helm.voyage_helm._ship_box.size.x / float(far[-1])))
		expect(absf(seen_deg[-1] / true_deg - 1.0) < 0.01, "the ship is drawn at its true size (%f of %f deg)" % [seen_deg[-1], true_deg])
		await _press(helm, "helm.warp_up")
		await _ticks(60)
	for k in 3:
		expect(far[k + 1] > far[k] and seen_deg[k + 1] < seen_deg[k], "the ship goes away and grows small")
	await _press(helm, "helm.warp_up")
	await _until(func(): return voyage.yard_distance_m(voyage.sample()) > 10.0 * voyage.c_light, FLOWN_WITHIN_S)
	await _ticks(2)
	expect(helm.hud.text.contains("light arrives") or helm.hud.text.contains("hides"), "far away the picture says that light takes time")
	notes["leaving"] = {"far_km": far.map(func(m): return m / 1000.0), "wide_deg": seen_deg, "last": helm.hud.text.split("\n").slice(3)}

func _back_to_follow(helm) -> void:
	helm.watch.go_to(WfDepartureWatch.FOLLOW)
	await _ticks(3)

func _press(helm, id: String, offered_as := "") -> void:
	var state: Dictionary = helm.touch_state()
	var offered: Array = (["actions", "left", "time", "menu"].reduce(func(all, group): return all + state.get(group, []), [state["close"]] if "close" in state else [])).map(func(entry): return entry[0]) + (["helm.warp_up", "helm.warp_down", "helm.pause"] if helm.voyage_helm.stages.visible else [])
	expect((id if offered_as == "" else offered_as) in offered, "a touch button offers %s in %s" % [id, voyage.phase])
	WfInput.trigger(id)
	await _ticks(3)

func _until(done: Callable, wall_s: float) -> void:
	for i in int(wall_s * 60.0):
		if done.call():
			return
		await get_tree().physics_frame

func _ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame
