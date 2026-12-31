class_name WfForwardCheck
extends RefCounted
## The Habitat Tour with the Forward key alone (-- --check-forward --tour): on the rails the check holds Forward, never turns the view, and
## presses Use where the body has come to rest; on the decks it turns the view along the way, as a visitor following the pointer does. Then
## the drum and the tube bends of both rings again from several starting views (--views-only leaves the tour out, --from=A takes one direction). Fails when the body
## stands still for STILL_LIMIT_S or turns round under a held key. Prints one WF_GODOT_FORWARD line and quits.

const START_YAWS_DEG := [0.0, 90.0, 180.0, 270.0]
const START_PITCHES_DEG := [0.0, 60.0, -60.0, 20.0]
const STILL_LIMIT_S := 25.0
const REST_BEFORE_USE_S := 0.4
const TURN_BACK_LIMIT_M := 0.05

var h: WfExcursion
var fails: Array = []
var notes := {"rails": []}
var _still_s := 0.0

func run(host: WfExcursion) -> void:
	h = host
	var started := Time.get_ticks_msec()
	await _ticks(20)
	h.view_out = true
	if not "--views-only" in OS.get_cmdline_user_args():
		await _tour()
	if not "--tour-only" in OS.get_cmdline_user_args():
		await _views()
	_hold(false)
	print("WF_GODOT_FORWARD " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - started) / 1000.0, 0.1), "physics_frames": Engine.get_physics_frames()}))
	h.get_tree().quit(0 if fails.is_empty() else 1)

func _ticks(n: int) -> void:
	for i in n:
		await h.get_tree().physics_frame

func _hold(down: bool) -> void:
	if down:
		Input.action_press("player.move_forward")
	else:
		Input.action_release("player.move_forward")

func _tour() -> void:
	var limit_s := 1500.0
	var clock := 0.0
	while not h.tour.complete() and clock < limit_s and fails.is_empty():
		clock += await _visit_on_deck() if h.move == "WALK" else await _ride_the_rail(-1)
	notes["tour"] = {"done": h.tour.done_count(), "of": h.tour.checkpoints.size(), "game_s": snappedf(clock, 0.1)}
	if not h.tour.complete() and fails.is_empty():
		fails.append("the tour is not complete after %.0f s" % limit_s)
	_hold(false)
	await _ticks(240)
	if fails.is_empty() and not h.ending.showing:
		fails.append("the finished tour does not show the ship from outside (%s)" % h.where())

func _next() -> Dictionary:
	return h.tour.checkpoints[h.tour.suggested]

## A step on a deck: the view turns to the way, Forward walks along it, Use opens the door or takes the ladder at hand.
func _visit_on_deck() -> float:
	var next := _next()
	var goal: String = h.tour._goal_zone(next)
	if h.mentor != null and h.mentor.has_the_word():
		h.ops()
		await _ticks(10)
		return 0.2
	var target := h._walk_target()
	if target == "sight":
		_hold(false)
		await _ticks(10)
		h.use()
		await _ticks(10)
		return 0.4
	if not target in ["", "mentor"] and (target != "ladder" and h.circ_doors[target]["target"] < 1.0 or target == "ladder" and goal != h.walk_zone):
		_hold(false)
		await _ticks(10)
		h.use()
		await _ticks(70)
		return 1.4
	var to := _way_on_deck(next) - h.actor.global_position
	var view := h._look_along(to - h.actor.up_now * to.dot(h.actor.up_now))
	h.yaw = view.x
	h.pitch = -0.1
	_hold(true)
	var before := h.actor.global_position
	await _ticks(15)
	_still_s = _still_s + 0.25 if before.distance_to(h.actor.global_position) < 0.02 else 0.0
	if _still_s > STILL_LIMIT_S:
		fails.append("standing still on %s at %s, next %s" % [h.walk_zone, h._vec(before), next["title"]])
	return 0.25

func _way_on_deck(next: Dictionary) -> Vector3:
	if next["kind"] != "lap":
		var way: Array = h.tour.path_to(next)
		for p: Vector3 in way:
			if _flat_distance(p) > 0.6:
				return p
		return way[-1]
	var points: Array = h.stages["circuit"][h.walk_zone]["circuit_m"].map(func(q): return WfLine.g(q))
	var nearest := 0
	for i in points.size():
		if h.actor.global_position.distance_to(points[i]) < h.actor.global_position.distance_to(points[nearest]):
			nearest = i
	return points[(nearest + 1) % points.size()]

## Forward held on the rails until the body rests, then Use; `view_id` >= 0 turns the view that way at every fresh press.
func _ride_the_rail(view_id: int) -> float:
	var line: WfLine = h.line
	var goal: String = h.tour._goal_zone(_next())
	if view_id >= 0:
		h.yaw = deg_to_rad(START_YAWS_DEG[view_id])
		h.pitch = deg_to_rad(START_PITCHES_DEG[view_id])
	_hold(true)
	var held_ticks := 0
	var rest := 0
	var farthest := h.ls
	var way := 0.0
	while rest < REST_BEFORE_USE_S * 60.0 and h.move == "LINE" and not h.tour.complete():
		await _ticks(1)
		held_ticks += 1
		if h.line != line:
			line = h.line
			way = 0.0
			farthest = h.ls
		if way == 0.0 and absf(h.lv) > 0.05:
			way = signf(h.lv)
		farthest = maxf(farthest, h.ls) if way > 0.0 else minf(farthest, h.ls)
		if way != 0.0 and (farthest - h.ls) * way > TURN_BACK_LIMIT_M:
			fails.append("turned round under a held key on %s at s %.2f" % [line.id, h.ls])
			break
		rest = rest + 1 if absf(h.lv) < 1e-6 else 0
		if view_id >= 0 and way > 0.0 and h.on_ladder() and h.ls > float(line.marks["run"]) + 1.0:
			break
		goal = h.tour._goal_zone(_next())
		if line.id == "BOARD" and goal.ends_with("_B") and absf(h.ls - float(line.marks["RING_B"])) < WfExcursion.BRANCH_REACH_S * 0.5:
			break
	_hold(false)
	var game_s := held_ticks / 60.0
	if h.move != "LINE" or h.tour.complete() or not fails.is_empty():
		_still_s = 0.0
		return game_s
	while absf(h.lv) > 1e-9:
		await _ticks(1)
		game_s += 1.0 / 60.0
	var did := h.use()
	if OS.has_environment("EXC_DEBUG"):
		printerr("rest %s s %.4f hold %s way %.0f rest %d use [%s] drum %s still %.2f" % [line.id, h.ls, line.marks.get("hold"), way, rest, did, str(h.drum.map(func(d): return d["mode"])), _still_s])
	_still_s = _still_s + game_s if did == "" and way == 0.0 else 0.0
	if _still_s > STILL_LIMIT_S * 0.2:
		fails.append("Forward does not move the body on %s at s %.2f (%s), view %d, next %s" % [line.id, h.ls, h.where(), view_id, _next()["title"]] + " " + h.refusal)
	await _ticks(70)
	game_s += 70.0 / 60.0
	while h.drum.any(func(d): return not d["mode"] in ["DESPUN", "SYNCED"]):
		await _ticks(1)
		game_s += 1.0 / 60.0
	return game_s

func _views() -> void:
	for ring: String in ["A", "B"]:
		if "--from=" + ("B" if ring == "A" else "A") in OS.get_cmdline_user_args():
			continue
		for view_id in START_YAWS_DEG.size():
			await _ride_from(ring, view_id)

## From three metres below the top bend of one ring's tube, through both drums and the trunk, to the other ring's ladder.
func _ride_from(ring: String, view_id: int) -> void:
	var there := "B" if ring == "A" else "A"
	for cp in h.tour.checkpoints:
		var walked: bool = cp["id"] != "BACK_A" and (ring == "B" or (cp["ring"] == 0 and cp["kind"] != "drum"))
		cp["done_s"] = 1.0 if walked else -1.0
	h.tour._refresh()
	var k := WfFrames.ring_index("RING_" + ring)
	h.vest[k].drum_w = h.ctl.omega_full(k)
	h.vest[k].closures = {"STATIONARY": true, "RING": false}
	h.drum[k] = {"mode": "SYNCED", "to": "RING", "t": 0.0, "from": 0.0}
	for id in [h._drum_door(k), h._tube_hatch(k), h._sector_leaf(k)]:
		if h.closures.has(id):
			h.closures[id]["value"] = 1.0
			h.closures[id]["target"] = 1.0
	var other := 1 - k
	h.vest[other].drum_w = 0.0
	h.vest[other].closures = {"STATIONARY": true, "RING": true}
	h.drum[other] = {"mode": "DESPUN", "to": "STATIONARY", "t": 0.0, "from": 0.0}
	for id in [h._drum_door(other), h._tube_hatch(other), h._port_gate(other)]:
		h.closures[id]["value"] = 0.0
		h.closures[id]["target"] = 0.0
	var line: WfLine = h.lines["ACCESS_" + ring]
	h.enter_line(line.id, float(line.marks["run"]) + 3.0)
	await _ticks(5)
	var game_s := 0.0
	var arrived := func() -> bool: return h.move == "LINE" and h.line.id == "ACCESS_" + there and h.on_ladder()
	while not arrived.call() and game_s < 400.0 and fails.is_empty():
		game_s += await _ride_the_rail(view_id)
	if not fails.is_empty():
		fails.append("from ring %s, starting view %d" % [ring, view_id])
	elif not arrived.call():
		fails.append("from ring %s, starting view %d: not at ring %s's ladder after %.0f s" % [ring, view_id, there, game_s])
	notes["rails"].append({"from": ring, "view": view_id, "game_s": snappedf(game_s, 0.1)})

func _flat_distance(p: Vector3) -> float:
	var d := p - h.actor.global_position
	return (d - h.actor.up_now * d.dot(h.actor.up_now)).length()
