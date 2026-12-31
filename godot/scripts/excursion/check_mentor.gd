class_name WfMentorCheck
extends RefCounted
## The engineer on ring A (-- --check-mentor [--only=weight|life] [--shots=DIR]), driven by the touch buttons' own actions and the walking command: greeting, the
## ball, the walk, the climb, the way to the life-support bay, the air and heat levers; then wandering off mid-lesson, starting alone at a
## lever and coming back. The taught numbers are held against the field on the body and the ring services' limits, and the hands against
## what they should touch. Prints one WF_GODOT_MENTOR line and quits.

const HAND_ON_TARGET_M := 0.06
const ANKLE_ABOVE_DECK_MOST_M := 0.09
const G_TOLERANCE := 0.01
const AWAY_S := 5.0

var h: WfExcursion
var fails: Array = []
var notes := {}
var walker := WfLapCheck.new()
var ladder := WfExcursionCheck.new()
var shots_dir := ""
var shot_count := 0

func beside(host: WfExcursion) -> WfMentorCheck:
	h = host
	walker.h = host
	ladder.h = host
	return self

func run(host: WfExcursion) -> void:
	beside(host)
	var started := Time.get_ticks_msec()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			shots_dir = a.trim_prefix("--shots=")
	RenderingServer.render_loop_enabled = shots_dir == ""
	await _ticks(20)
	if h.mentor == null or h.mentor.engineer == null:
		_fail("the engineer is not in the walk")
	else:
		if not "--only=life" in OS.get_cmdline_user_args():
			await weigh()
			await _back_down_to_the_deck()
		if not "--only=weight" in OS.get_cmdline_user_args():
			await _life()
			await _wander()
			await _walk_closed_and_opened_again()
	if h.max_jump > WfExcursionCheck.MAX_JUMP_M:
		_fail("the visitor's body jumped %.3f m (%s)" % [h.max_jump, h.max_jump_at])
	fails.append_array(walker.fails)
	print("WF_GODOT_MENTOR " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - started) / 1000.0, 0.1), "physics_frames": Engine.get_physics_frames()}))
	h.get_tree().quit(0 if fails.is_empty() else 1)

func weigh() -> void:
	var m := h.mentor
	m.engineer.figure.socket("sole_l")
	await _until(func(): return m.talk == "greeting", 20.0, "the greeting")
	await _ticks(60)
	await _shot("greeting")
	await _press("exc.use")
	_expect(m.topic == "weight", "Use did not start the ball")
	var lesson: WfWeightLesson = m.lessons["weight"]
	await _until(func(): return m.use_label() != "", 5.0, "the ball held out")
	await _ticks(60)
	_hand_at("r", m.engineer.in_world(lesson.held_at), WfWeightLesson.BALL_RADIUS_M, "holds the ball")
	_feet_on_the_deck()
	await _shot("ball_held")
	await _press("exc.use")
	await _ticks(25)
	await _shot("ball_falling")
	await _until(func(): return lesson.beat == "landed", 5.0, "the ball's landing")
	notes["ball"] = {"falls_s": snappedf(lesson.fall.falls_for_s, 0.001), "beside_m": snappedf(lesson.fall.lands_beside_m(), 0.001),
		"against_free_flight_m": snappedf(_simulated_landing().distance_to(lesson.fall.landing()), 0.0001)}
	_expect(notes["ball"]["against_free_flight_m"] < 0.01, "the ball's path does not match a body in the walk's own field")
	await _shot("ball_landed")
	await _press("exc.ops")
	_expect(lesson.beat == "hold", "Ops did not hold the ball again")
	await _until(func(): return m.use_label() != "", 5.0, "the ball held again")
	await _press("exc.use")
	await _until(func(): return lesson.beat == "landed", 5.0, "the second landing")
	await _press("exc.use")
	await _ticks(60)
	var field_g := h.actor.field_now.length() / float(h.dyn["standard_gravity_m_s2"])
	_expect(absf(field_g - lesson.standing_g) < G_TOLERANCE, "standing weight %.3f g, field %.3f g" % [lesson.standing_g, field_g])
	var here := h.actor.global_position
	for way in [1.0, -1.0]:
		h.walk_override = m.engineer.spinward_at(here) * way
		await _ticks(110)
	h.walk_override = Vector3.ZERO
	await _ticks(30)
	notes["weight"] = {"standing": snappedf(lesson.standing_g, 0.001), "with": snappedf(lesson.walked_g["with"], 0.001), "against": snappedf(lesson.walked_g["against"], 0.001),
		"feet": snappedf(lesson.felt_g(lesson.floor_radius_m), 0.001)}
	_expect(lesson.walked_g["with"] > lesson.standing_g + 0.03 and lesson.walked_g["against"] < lesson.standing_g - 0.03 and lesson.walked_g["against"] > 0.0,
		"the walk was not read: %s" % str(lesson.walked_g))
	await _shot("walked")
	await _press("exc.use")
	_expect(lesson.beat == "climb", "the climb is not offered")
	await _to_the_ladder()
	await _press("exc.use")
	_expect(h.move == "LINE", "Use at the ladder did not climb with the card open (%s)" % h.use_label())
	WfInput.set_virtual("player.move_forward", 1.0)
	await _until(func(): return lesson.climbed_g.size() == 1, 60.0, "the first tube mark")
	await _shot("climbing")
	await _until(func(): return lesson.beat == "climbed", 90.0, "the last tube mark")
	WfInput.set_virtual("player.move_forward", 0.0)
	await _ticks(20)
	notes["climb"] = {}
	for radius in lesson.climbed_g:
		notes["climb"]["%.0f" % radius] = snappedf(lesson.climbed_g[radius], 0.001)
	await _shot("climbed")
	await _press("exc.use")
	_expect(m.kept["done"].has("weight") and m.topic == "", "the weight lesson does not end")

func _back_down_to_the_deck() -> void:
	await ladder.line_to(h.line.length())
	await _until(func(): return h.move == "WALK", 60.0, "stepping off the ladder")

func _to_the_ladder() -> void:
	var c: Dictionary = h.stages["circuit"]["RING_A"]
	await walker._walk_to(WfLine.g(c["landing_m"][1]), 0.3)
	await walker._walk_to(h.lines["ACCESS_A"].p[-1], 0.8)

func _life() -> void:
	var m := h.mentor
	var body := m.engineer
	m.kept["done"]["weight"] = true
	body.figure.socket("sole_l")
	WfExcursionCheck.count_rooms_as_seen(h.tour)
	m.kept["met"] = true
	await walker._walk_to(WfLine.g(h.stages["circuit"]["RING_A"]["landing_m"][1]), 0.3)
	await _until(func(): return m.crew.member("engineer").on_shift, 150.0, "the engineer back at work")
	await _at_the_engineers_work("fab_filter")
	await _press("exc.use")
	_expect(m.crew.beat == "doing", "the engineer at work does not answer: Use says '%s', target %s (%s)" % [h.use_label(), h._walk_target(), str(m.record())])
	await _press("exc.use")
	await _press("exc.ops")
	await _press("exc.use")
	_expect(m.talk == "menu", "the engineer has nothing more to offer (%s)" % str(m.record()))
	await _press("exc.use")
	_expect(m.heading_for == "life", "the engineer does not lead the way")
	await _ticks(180)
	await _shot("leading")
	var widest := 0.0
	var ticks := 0
	while m.heading_for != "" and ticks < 60 * 120:
		var ahead := body.here()
		var d := walker._flat(ahead)
		widest = maxf(widest, body.apart_m(h.actor.global_position))
		var along := body.round_the_ring(body.on_deck(h.actor.global_position).y, body.deck.y)
		if absf(along) > 1.8:
			await _step_round(signf(along))
		else:
			h.walk_override = Vector3.ZERO if d.length() < 1.6 else d.normalized()
			await _ticks(1)
		ticks += 1
	h.walk_override = Vector3.ZERO
	notes["led"] = {"widest_gap_m": snappedf(widest, 0.1), "arrived_apart_m": snappedf(body.apart_m(h.actor.global_position), 0.01)}
	_expect(m.topic == "life", "the visitor did not arrive with the engineer")
	await _ticks(90)
	_feet_on_the_deck()
	await _shot("life_arrived")
	var lesson: WfLifeLesson = m.lessons["life"]
	_expect(m.use_label() == "", "the CO2 unit can be switched from outside its reach")
	await _to_lever("air")
	await _shot("air_lever")
	_expect(lesson.at_lever(), "the CO2 lever cannot be reached")
	await _press("exc.use")
	_expect(m.remote_camera().has("frame"), "the moving CO2 lever is not shown close by")
	await _ticks(30)
	await _shot("air_lever_moves")
	await _until(func(): return lesson.beat == "air_limit", 30.0, "the CO2 limit")
	notes["air_hours"] = snappedf(lesson.limit_after_s / 3600.0, 0.01)
	await _shot("air_limit")
	await _press("exc.use")
	await _until(func(): return lesson.beat == "air_clear", 40.0, "clean air")
	body.figure.socket("palm_r")
	await _press("exc.use")
	await _ticks(120)
	_hand_at("r", body.in_world(WfLine.g(m.places["warm_hand_m"])), 0.0, "under the lamp")
	await _to_lever("cooling")
	await _shot("heat_lever")
	await _press("exc.use")
	await _ticks(30)
	await _shot("cooling_lever_moves")
	await _until(func(): return lesson.beat == "heat_limit", 40.0, "the cabin's warmth limit")
	notes["heat_minutes"] = snappedf(lesson.limit_after_s / 60.0, 0.1)
	await _shot("heat_limit")
	await _press("exc.use")
	await _until(func(): return lesson.beat == "heat_cool", 60.0, "the cool cabin")
	await _press("exc.use")
	await _shot("heat_chain")
	await _press("exc.use")
	await _ticks(10)
	_expect(not m.remote_camera().is_empty(), "the outside view does not open")
	_expect(lesson.heat_view.shown() and lesson.heat_view.surfaces() > 0, "no surface is coloured in the outside view")
	await _shot("outside")
	await _press("exc.use")
	_expect(not lesson.heat_view.shown(), "the heat colours stay on after the outside view")
	_expect(m.remote_camera().is_empty() and m.kept["done"].has("life") and m.talk == "menu", "the heat lesson does not end (%s)" % str(m.record()))
	notes["heat_kw"] = lesson.leaves_w.values().map(func(w): return snappedf(w / 1000.0, 0.01))
	await _ticks(10)
	await _shot("menu")

## Walking off mid-sentence closes the page; the visitor's own controls answer as if nobody had spoken; a lever alone starts it again.
func _wander() -> void:
	var m := h.mentor
	await _press("exc.ops")
	_expect(m.topic == "life" or m.heading_for == "life", "the air lesson is not offered again")
	for i in 60 * 40:
		if m.topic == "":
			break
		await _step_round(1.0)
	h.walk_override = Vector3.ZERO
	await _ticks(5)
	_expect(m.topic == "" and not m.card.visible and m.ops_label() == "", "the engineer keeps talking to an absent visitor (%s)" % str(m.record()))
	_expect(h.touch_state()["move"] == "2d", "the visitor cannot walk")
	m.engineer.stand_at(m._stand_of("weight")["at"], m._stand_of("weight")["faces"])
	await _to_lever("air")
	_expect(m.use_label().begins_with("Try"), "a visitor alone at the lever is offered nothing (%s)" % m.use_label())
	await _press("exc.use")
	_expect(m.topic == "life", "the lever alone does not start the lesson")
	await _ticks(5)
	await _shot("alone_at_the_lever")

## The store of the page gives the training copy back to the last bit, and the engineer on the way is as far on as the time away took them.
func _walk_closed_and_opened_again() -> void:
	var m := h.mentor
	var lesson: WfLifeLesson = m.lessons["life"]
	await _press("exc.use")
	await _ticks(200)
	m.keep_in_session()
	var stored: Dictionary = JSON.parse_string(JSON.stringify(m.kept, "", true, true))
	var again := WfLifeLesson.new(h, m.engineer, m.places, stored["life"])
	again.resume()
	_expect(again.beat == lesson.beat and again.clock_s == lesson.clock_s and var_to_bytes(again.log.state()) == var_to_bytes(lesson.log.state()),
		"the lesson taken up again is another one (%s %s, %s %s)" % [lesson.beat, lesson.clock_s, again.beat, again.clock_s])
	m.topic = ""
	m._go_to("life")
	await _ticks(60)
	m.keep_in_session()
	m.kept["off_the_round"]["at_s"] -= AWAY_S
	var from := m.engineer.here()
	m.come_back()
	notes["walked_unseen_m"] = snappedf(m.engineer.apart_m(from), 0.01)
	_expect(absf(m.engineer.apart_m(from) - AWAY_S * WfDeckPerson.WALK_M_S) < 0.5 and m.heading_for == "life", "the engineer did not walk on while the walk was closed (%s)" % notes["walked_unseen_m"])

# Moving -----------------------------------------------------------------------------------------------------------------------------------

func _step_round(sense: float) -> void:
	var body := h.mentor.engineer
	var here := h.actor.global_position
	var door := h._door_in_reach()
	if door != "" and h.circ_doors[door]["target"] < 1.0:
		h.walk_override = Vector3.ZERO
		h._toggle_door(door)
		await _ticks(int(WfExcursion.CLOSURE_S * 60.0) + 2)
	h.walk_override = (body.spinward_at(here) * sense + Vector3.RIGHT * clampf((body.lane_x - here.x) * 2.0, -1.0, 1.0)).normalized()
	await _ticks(1)

func _go_round_to(at: Vector3, within_m: float) -> void:
	var body := h.mentor.engineer
	for i in 60 * 90:
		var left := body.round_the_ring(body.on_deck(h.actor.global_position).y, body.on_deck(at).y)
		if absf(left) < within_m:
			break
		await _step_round(signf(left))
	h.walk_override = Vector3.ZERO

func _at_the_engineers_work(duty: String) -> void:
	var engineer: WfRingCrew.Member = h.mentor.crew.member("engineer")
	while engineer.now.walking or engineer.duty()["id"] != duty:
		h.mentor.crew._put_forward(engineer, engineer.now.left_s + 1e-3)
	h._stand_at(h._feet_on(WfLine.g(engineer.duty()["from_passage_m"][1])))
	h._last_pos = Vector3.ZERO
	await _ticks(20)

func _to_lever(name: String) -> void:
	var body := h.mentor.engineer
	var at: Vector3 = h.mentor.lessons["life"].levers[name]["at"]
	var aisle := body.on_deck(h.mentor._stand_of("life")["at"]).y
	await _go_round_to(body.place_of(Vector2(body.lane_x, aisle)), 0.15)
	var strip_x := at.x - 0.40
	await walker._walk_to(body.place_of(Vector2(strip_x, aisle)), 0.12)
	await walker._walk_to(body.place_of(Vector2(strip_x, body.on_deck(at).y)), 0.45 if name == "air" else 0.15)
	var toward := walker._flat(at).normalized()
	h.loco.heading = toward
	var seen := h.ref_basis().inverse() * toward
	h.yaw = atan2(-seen.x, -seen.z)
	await _ticks(40)

# Holding to account -----------------------------------------------------------------------------------------------------------------------

## The ball's landing from small steps of the acceleration a free body has in the walk's own frame.
func _simulated_landing() -> Vector3:
	var lesson: WfWeightLesson = h.mentor.lessons["weight"]
	var spin := lesson.fall.spin_rad_s
	var at := lesson.held_at
	var speed := Vector3.ZERO
	var dt := 1.0 / 2000.0
	while Vector2(at.y, at.z).length() < lesson.fall.floor_radius_m:
		var from_axis := Vector3(0.0, at.y, at.z)
		speed += (-spin.cross(spin.cross(from_axis)) - 2.0 * spin.cross(speed)) * dt
		at += speed * dt
	return at

func _hand_at(side: String, place: Vector3, gap_m: float, what: String) -> void:
	var off := absf(h.mentor.engineer.figure.socket("palm_" + side).global_position.distance_to(place) - gap_m)
	notes["hand_" + what] = snappedf(off, 0.001)
	_expect(off < HAND_ON_TARGET_M, "the engineer's hand %s is %.3f m off" % [what, off])

func _expect(yes: bool, otherwise: String) -> void:
	if not yes:
		_fail(otherwise)

func _fail(what: String) -> void:
	fails.append(what)
	push_warning("MENTOR check: " + what)

func _feet_on_the_deck() -> void:
	var body := h.mentor.engineer
	var ankle := body.figure.socket("sole_l").global_position
	var above := body.height_above_deck_m(body.pivot.global_transform.affine_inverse() * ankle + body.rest)
	notes["ankle_above_deck_m"] = snappedf(above, 0.001)
	_expect(above > 0.0 and above < ANKLE_ABOVE_DECK_MOST_M, "the engineer's ankle is %.3f m above the deck" % above)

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
