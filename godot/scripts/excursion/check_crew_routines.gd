class_name WfCrewRoutinesCheck
extends RefCounted
## The crew's rounds in both rings (-- --check-crew-routines [--ring=A|B] [--shots=DIR]): every round repeats exactly and stays clear of the
## ship's surfaces, every hand reaches what it should touch, and the visitor's own Use and Ops talk to somebody, watch the hands, walk along
## and let go, after which the round goes on from the same place. Crew out of sight cost no figure. Prints one WF_GODOT_CREW_ROUNDS line and quits.

const HAND_ON_TARGET_M := 0.06
const BODY_RADIUS_M := 0.17
const KNEE_M := 0.45
const CHEST_M := 1.45
const SEAT_HOLDS_WITHIN_M := 0.50
const LOOK_EVERY_M := 0.25
const VISITOR_BESIDE_M := 1.5
const PAST_THE_VISITOR_RAD := 0.45
const FIGURES_AT_MOST := 3
const COST_FRAMES := 600

var h: WfExcursion
var crew: WfRingCrew
var fails: Array = []
var notes := {}
var walker := WfLapCheck.new()
var shots_dir := ""
var shot_count := 0
var _hands_off_m := {}

func run(host: WfExcursion) -> void:
	h = host
	walker.h = host
	var started := Time.get_ticks_msec()
	var rings := [0, 1]
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			shots_dir = a.trim_prefix("--shots=")
		if a.begins_with("--ring="):
			rings = [WfFrames.ring_index("RING_" + a.trim_prefix("--ring="))]
	RenderingServer.render_loop_enabled = shots_dir == ""
	h.mentor.kept["met"] = true
	WfExcursionCheck.count_rooms_as_seen(h.tour)
	await _ticks(30)
	if h.mentor.crew == null or h.mentor.engineer == null:
		_fail("the crew is not in the walk")
	else:
		crew = h.mentor.crew
		h.mentor._back_to_work_when_idle(0.0)
		await _until(func(): return crew.member("engineer").on_shift, 150.0, "the engineer's round")
		for m in crew.members:
			if m.ring in rings:
				_repeats(m)
				_clear_ways(m)
		for ring in rings:
			for m in crew.members:
				if m.ring == ring:
					await _hands_and_rest(m)
			await _talk_and_walk_along(crew.members.filter(func(m): return m.ring == ring)[1])
			await _use_stays_with_the_talk(ring)
		await _out_of_sight()
	fails.append_array(walker.fails)
	print("WF_GODOT_CREW_ROUNDS " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - started) / 1000.0, 0.1), "physics_frames": Engine.get_physics_frames()}))
	h.get_tree().quit(0 if fails.is_empty() else 1)

# The round itself -------------------------------------------------------------------------------------------------------------------------

func _repeats(m: WfRingCrew.Member) -> void:
	var tick_s := 1.0 / 60.0
	var before := m.shift.moment_at(0.0)
	var widest_step_m := 0.0
	var off_m := 0.0
	for i in range(1, ceili(m.shift.round_s / tick_s) + 1):
		var now := m.shift.moment_at(i * tick_s)
		var later := m.shift.moment_at(i * tick_s + 40.0 * m.shift.round_s)
		widest_step_m = maxf(widest_step_m, _apart(m, before.deck, now.deck))
		if later.duty == now.duty and later.walking == now.walking:
			off_m = maxf(off_m, _apart(m, now.deck, later.deck))
		before = now
	notes[m.id] = {"round_s": snappedf(m.shift.round_s, 0.1), "duties": m.shift.duties.size(), "fortieth_round_off_mm": snappedf(off_m * 1000.0, 0.001)}
	_expect(widest_step_m < m.shift.pace_m_s * tick_s * 1.01, "%s jumps %.3f m between two frames" % [m.id, widest_step_m])
	_expect(off_m < 1e-4, "%s is %.4f m off in the fortieth round" % [m.id, off_m])

func _apart(m: WfRingCrew.Member, a: Vector2, b: Vector2) -> float:
	return Vector2(a.x - b.x, m.body.round_the_ring(a.y, b.y)).length()

func _clear_ways(m: WfRingCrew.Member) -> void:
	var capsule := CapsuleShape3D.new()
	capsule.radius = BODY_RADIUS_M
	capsule.height = CHEST_M - KNEE_M
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = capsule
	query.collision_mask = WfExcursion.LAYER | WfExcursion.OBSTACLE_LAYER
	query.exclude = [h.actor.get_rid()]
	for door in h.circ_doors.values():
		if door["collider"] != null:
			query.exclude += [(door["collider"] as CollisionObject3D).get_rid()]
	var met := {}
	for i in m.shift.ways.size():
		var way := m.shift.ways[i]
		for k in way.size() - 1:
			var n := maxi(1, ceili(way[k].distance_to(way[k + 1]) / LOOK_EVERY_M))
			for j in n + 1:
				var place := way[k].lerp(way[k + 1], float(j) / n)
				if _in_a_seat(m, i, way, place):
					continue
				var up := m.body.up_at(m.body.place_of(place))
				query.transform = Transform3D(Basis(Vector3.RIGHT, up, Vector3.RIGHT.cross(up)), m.body.place_of(place, (KNEE_M + CHEST_M) * 0.5))
				for hit in h.get_world_3d().direct_space_state.intersect_shape(query, 4):
					met["%s after %s at (%.2f, %.2f)" % [hit["collider"].name, m.shift.duties[i]["id"], place.x, place.y]] = true
	_expect(met.is_empty(), "%s walks into %s" % [m.id, str(met.keys().slice(0, 6))])

# Beside somebody --------------------------------------------------------------------------------------------------------------------------

func _in_a_seat(m: WfRingCrew.Member, leaves: int, way: Array, place: Vector2) -> bool:
	var from_seat: bool = m.shift.duties[leaves]["sits"] and place.distance_to(way[0]) < SEAT_HOLDS_WITHIN_M
	var to_seat: bool = m.shift.duties[m.shift.after(leaves)]["sits"] and place.distance_to(way[-1]) < SEAT_HOLDS_WITHIN_M
	return from_seat or to_seat

func _put_at_work(m: WfRingCrew.Member, duty: int) -> void:
	for i in m.shift.duties.size() * 2:
		if not m.now.walking and m.now.duty == duty:
			break
		crew._put_forward(m, m.now.left_s + 1e-3)

func _visitor_beside(m: WfRingCrew.Member) -> void:
	var duty: Dictionary = m.duty()
	var at: Vector2 = m.now.deck
	var lane := m.body.on_deck(WfLine.g(duty["from_passage_m"][0]))
	lane.y = at.y + m.body.round_the_ring(at.y, lane.y)
	var place := at + Vector2(-VISITOR_BESIDE_M if not duty["sits"] else 0.0, (0.35 - lane.y + at.y) if not duty["sits"] else -1.5)
	place.x = clampf(place.x, m.body.lane_x, INF)
	if h.ring_index() != m.ring or h.move != "WALK":
		var id := "ACCESS_" + "AB"[m.ring]
		h.enter_line(id, h.lines[id].length())
		h.enter_walk(m.body.zone())
	h._stand_at(h._feet_on(m.body.place_of(place)))
	h._last_pos = Vector3.ZERO

func _look_at(m: WfRingCrew.Member) -> void:
	h.draw_the_eye_to(crew.face(m))

func _hands_and_rest(m: WfRingCrew.Member) -> void:
	for d in m.shift.duties.size():
		_put_at_work(m, d)
		_visitor_beside(m)
		await _ticks(3)
		_look_at(m)
		_expect(m.in_sight and m.body.figure != null, "%s has no figure beside the visitor at %s" % [m.id, m.duty()["id"]])
		if m.body.figure == null:
			return
		_hands_off_m = {}
		var measure := _measure.bind(m)
		m.body.figure.hands.modification_processed.connect(measure)
		await _ticks(60 * 7)
		m.body.figure.hands.modification_processed.disconnect(measure)
		for side in _hands_off_m:
			notes[m.id]["%s_%s" % [m.duty()["id"], side]] = snappedf(_hands_off_m[side], 0.001)
			_expect(_hands_off_m[side] < HAND_ON_TARGET_M, "%s's hand %s is %.3f m off at %s" % [m.id, side, _hands_off_m[side], m.duty()["id"]])
		_expect(m.duty()["acts"].is_empty() or not _hands_off_m.is_empty(), "%s touches nothing at %s" % [m.id, m.duty()["id"]])
		h.yaw += PAST_THE_VISITOR_RAD
		await _ticks(30)
		await _shot("%s_%s" % [m.id, m.duty()["id"]])
		if not m.duty()["acts"].is_empty():
			crew.with = m
			crew._show_the_hands()
			await _ticks(40)
			await _shot("%s_%s_hands" % [m.id, m.duty()["id"]])
			crew._end_the_talk()

## The farthest a settled hand was from its target, read while the pose is the drawn one.
func _measure(m: WfRingCrew.Member) -> void:
	for side in ["l", "r"]:
		var act: Dictionary = m.body.hands_at[side]
		if not act.is_empty() and m.body.figure.hands.arrived(side):
			_hands_off_m[side] = maxf(_hands_off_m.get(side, 0.0), m.body.figure.hands.miss_m(side))
			if not act.has("sweep_m") and not act.has("wrench_m") and act["kind"] != "TOUCH":
				var hand := m.body.pivot.global_transform.affine_inverse() * m.body.figure.hands.contact(side)
				_hands_off_m[side] = maxf(_hands_off_m[side], hand.origin.distance_to(WfLine.g(act["at_m"]) - m.body.rest))

func _talk_and_walk_along(m: WfRingCrew.Member) -> void:
	_put_at_work(m, 0)
	_visitor_beside(m)
	await _ticks(60 * 4)
	h._stand_at(h._feet_on(m.body.place_of(m.now.deck + Vector2(-1.2, -0.3))))
	await _ticks(10)
	_expect(h._walk_target() == "mentor" and h.use_label().begins_with("Use · Talk"), "beside the %s Use says '%s'" % [m.role, h.use_label()])
	await _press("exc.use")
	_expect(crew.with == m and h.mentor.card.visible, "Use beside the %s does not start a talk" % m.role)
	await _ticks(60)
	await _shot(m.id + "_talks")
	var stopped := m.now
	await _ticks(120)
	_expect(is_equal_approx(m.now.into_s, stopped.into_s), "the %s's work goes on while they talk" % m.role)
	await _press("exc.use")
	_expect(crew.beat == "hands", "the hands are not shown (%s)" % crew.beat)
	await _ticks(60 * 3)
	_expect(h.mentor.remote_camera().has("eye"), "no close view of the hands")
	await _shot(m.id + "_hands")
	await _until(func(): return crew.beat == "why", 10.0, "the end of the close view")
	_expect(h.mentor.remote_camera().is_empty(), "the close view stays")
	await _press("exc.use")
	_expect(crew.beat == "along" and m.now.walking, "the %s does not set off" % m.role)
	var from := m.now.duty
	var widest := 0.0
	for i in 60 * 120:
		if crew.beat != "along":
			break
		widest = maxf(widest, m.body.apart_m(h.actor.global_position))
		if i == 60 * 9:
			await _shot(m.id + "_walks")
		await _follow(m)
	h.walk_override = Vector3.ZERO
	notes[m.id]["walked_along_widest_gap_m"] = snappedf(widest, 0.1)
	_expect(crew.beat == "there" and m.now.duty == m.shift.after(from), "the visitor does not arrive with the %s (%s)" % [m.role, str(crew.record())])
	await _ticks(60 * 3)
	await _shot(m.id + "_arrived")
	await _press("exc.ops")
	_expect(not crew.talks() and not h.mentor.card.visible, "Ops does not let the %s work" % m.role)
	var alone := float(crew.stood_still_s[m.id])
	var t0 := WfSession.clock_s
	await _ticks(300)
	_expect(is_equal_approx(float(crew.stood_still_s[m.id]), alone), "the %s's round does not go on after the talk" % m.role)
	_expect(_apart(m, m.now.deck, m.shift.moment_at(WfSession.clock_s - alone).deck) < 1e-3 and WfSession.clock_s > t0, "the %s is not where the round has them" % m.role)

func _follow(m: WfRingCrew.Member) -> void:
	var body := m.body
	var here := h.actor.global_position
	var gap := body.round_the_ring(body.on_deck(here).y, m.now.deck.y)
	if absf(gap) > 2.0:
		var way := body.spinward_at(here) * signf(gap) + Vector3.RIGHT * clampf((body.lane_x - here.x) * 2.0, -1.0, 1.0)
		h.walk_override = way.normalized()
	else:
		var d := walker._flat(body.here())
		h.walk_override = d.normalized() if d.length() > 1.5 else Vector3.ZERO
	await _ticks(1)

## Near a door or the ladder, Use answers the talk and nothing else.
func _use_stays_with_the_talk(ring: int) -> void:
	var m: WfRingCrew.Member = crew.members.filter(func(q): return q.ring == ring)[1]
	_put_at_work(m, 0)
	_visitor_beside(m)
	await _ticks(20)
	h._stand_at(h._feet_on(m.body.place_of(m.now.deck + Vector2(-1.2, -0.3))))
	await _ticks(10)
	await _press("exc.use")
	await _press("exc.use")
	_expect(crew.beat == "hands" and h._walk_target() == "mentor" and h.use_label() == "", "Use does something else while the hands are shown (%s)" % h.use_label())
	await _press("exc.ops")
	await _press("exc.ops")
	_expect(not crew.talks(), "two Ops do not end the talk")

# Nobody looks -----------------------------------------------------------------------------------------------------------------------------

func _out_of_sight() -> void:
	var ring := h.ring_index()
	await _ticks(5)
	var drawn := 0
	for m in crew.members:
		if m.body.figure != null and m.body.figure.visible:
			drawn += 1
		_expect(m.body.figure == null or m.body.figure.visible == m.in_sight and m.body.figure.can_process() == m.in_sight, "the %s's figure works out of sight" % m.role)
		_expect(m.ring == ring or not m.in_sight, "the %s is drawn in the other ring" % m.role)
	_expect(drawn <= FIGURES_AT_MOST, "%d figures at once" % drawn)
	var spent := 0
	for i in COST_FRAMES:
		await _ticks(1)
		for m in crew.members:
			m.in_sight = false
		var from := Time.get_ticks_usec()
		for m in crew.members:
			m.now = m.shift.moment_at(crew.own_time_s(m))
		spent += Time.get_ticks_usec() - from
	notes["out_of_sight_us_per_frame"] = {"everybody": snappedf(float(spent) / COST_FRAMES, 0.1), "figures_drawn": drawn}

# Tools ------------------------------------------------------------------------------------------------------------------------------------

func _expect(yes: bool, otherwise: String) -> void:
	if not yes:
		_fail(otherwise)

func _fail(what: String) -> void:
	fails.append(what)
	push_warning("CREW check: " + what)

func _press(id: String) -> void:
	WfInput.trigger(id)
	await _ticks(3)

func _until(met: Callable, at_most_s: float, what: String) -> void:
	for i in int(at_most_s * 60.0):
		if met.call():
			return
		await _ticks(1)
	_fail("%s did not come within %.0f s (%s)" % [what, at_most_s, str(h.mentor.record())])

func _ticks(n: int) -> void:
	for i in n:
		await h.get_tree().physics_frame

func _shot(name: String) -> void:
	if shots_dir == "":
		return
	RenderingServer.render_loop_enabled = true
	for i in 3:
		await h.get_tree().process_frame
	await RenderingServer.frame_post_draw
	h.get_viewport().get_texture().get_image().save_png("%s/%02d_%s.png" % [shots_dir, shot_count, name])
	shot_count += 1
	RenderingServer.render_loop_enabled = false
