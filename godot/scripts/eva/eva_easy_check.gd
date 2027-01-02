class_name WfEvaEasyCheck
extends RefCounted
## The part of the EVA Operations check that flies as a visitor does: stick along the view, easy and real flight, the way down on the boots,
## a touch, the view at a stop, one step of First Flight again and the map's labels. Run by WfEvaCheck (EVA_ONLY=easy_flight).

const STOP_FROM_M_S := 2.2
const AT_REST_M_S := 0.03

var check: WfEvaCheck
var ops

func _init(c: WfEvaCheck) -> void:
	check = c
	ops = c.ops

func run() -> void:
	ops.refill()
	check.flies_by_the_view = true
	WfEasyFlight.on = false
	var real := await _stop(true)
	WfEasyFlight.on = true
	var easy := await _stop(false)
	check._ok("easy_stops_by_itself", easy["s"] > 0.0 and easy["s"] < 6.0 and real["s"] > 15.0, {"easy": easy, "real": real})
	var heated := float(ops.pkg["easy_flight"]["heated_exhaust_times_rated"])
	check._ok("easy_gas_is_not_free", absf(easy["kg"] * heated / real["kg"] - 1.0) < 0.15, {"easy_kg": easy["kg"], "real_kg": real["kg"], "exhaust_times_rated": heated})
	await _pushing_against_the_ship_burns_little()
	await _flies_to_the_middle_of_the_picture()
	await _jets_blow_against_the_push()
	await _drone_flies_along_its_camera()
	await _boots_bring_down()
	await _glides_from_the_hatch()
	await _touch_is_told()
	await _first_push_keeps_the_picture()
	await _turn_stick_turns_the_picture_at_once()
	await _small_turn_settles()
	await _step_again()
	await _labels_apart()
	check._clear()
	check.flies_by_the_view = false
	WfEasyFlight.on = false
	ops.start_free(false)
	await check._steps(5)

func _in_the_open(v := Vector3.ZERO, attitude := Basis.IDENTITY) -> WfEvaBody:
	await check._at_hatch_with_backpack()
	ops.hud.begin()
	ops._release_the_hold()
	ops.suit_ctl.hold_pos = false
	ops.suit_ctl.face(attitude)
	ops._set_body(ops.suit, Transform3D(attitude, check._far()), v, Vector3.ZERO)
	await check._steps(2)
	return ops.suit

func _stop(by_key: bool) -> Dictionary:
	var suit := await _in_the_open(Vector3(0, 0, STOP_FROM_M_S))
	var gas: float = ops.backpack.tank.n2_kg
	check.brake = by_key
	var peak := 0.0
	var began: float = ops.t_sim
	while suit.linear_velocity.length() > AT_REST_M_S and ops.t_sim - began < 60.0:
		peak = maxf(peak, _peak_duty(suit))
		await check._steps(1)
	check.brake = false
	return {"s": snappedf(ops.t_sim - began, 0.1), "kg": gas - ops.backpack.tank.n2_kg, "thrust_times_rated": snappedf(peak, 0.01)}

const PUSHES_FOR_STEPS := 1500
const CLOSED_VALVES_SAVE_SHARE := 0.5
const WALL_AHEAD_M := 1.5

func _pushing_against_the_ship_burns_little() -> void:
	var as_flown: Dictionary = ops.easy.spec
	var closes_kg := await _burnt_against_a_wall()
	ops.easy.spec = as_flown.merged({"in_vain_s": INF}, true)
	var never_closes_kg := await _burnt_against_a_wall()
	ops.easy.spec = as_flown
	check._ok("pushing_against_the_ship_burns_little", closes_kg > 0.0 and closes_kg < CLOSED_VALVES_SAVE_SHARE * never_closes_kg,
		{"closes_kg": snappedf(closes_kg, 0.001), "never_closes_kg": snappedf(never_closes_kg, 0.001)})

func _burnt_against_a_wall() -> float:
	var suit := await _in_the_open()
	ops.backpack.tank.n2_kg = float(ops.pkg["backpack"]["gas"]["n2_kg"])
	var ahead: Vector3 = -ops.cam.global_transform.basis.z
	var wall := _wall(suit.global_position + ahead * WALL_AHEAD_M, ahead)
	check.t_in = Vector3(0, 0, 1)
	await check._steps(PUSHES_FOR_STEPS)
	var before_kg: float = ops.backpack.tank.n2_kg
	await check._steps(PUSHES_FOR_STEPS)
	check.t_in = Vector3.ZERO
	wall.queue_free()
	await check._steps(2)
	return before_kg - ops.backpack.tank.n2_kg

func _wall(at: Vector3, facing: Vector3) -> StaticBody3D:
	var wall := StaticBody3D.new()
	wall.collision_layer = WfEvaWorld.LAYER_WORLD
	var solid := CollisionShape3D.new()
	var slab := BoxShape3D.new()
	slab.size = Vector3(20, 20, 0.2)
	solid.shape = slab
	wall.add_child(solid)
	ops.add_child(wall)
	wall.look_at_from_position(at, at + facing)
	return wall

func _peak_duty(body: WfEvaBody) -> float:
	var peak := 0.0
	for duty in body.alloc.duties:
		peak = maxf(peak, duty)
	return peak

func _jets_blow_against_the_push() -> void:
	var suit := await _in_the_open()
	await check._steps(30)
	var jets: WfBodyJets = suit.get_node("ThrusterJets")
	var before := jets.blows()
	check.t_in = Vector3(0, 0, 1)
	await check._steps(30)
	var blown := Vector3.ZERO
	for nozzle in jets.shown.size():
		blown += suit.alloc.dir[nozzle] * jets.shown[nozzle]
	var against := (suit.global_basis * blown).normalized().dot(-suit.linear_velocity.normalized())
	check.t_in = Vector3.ZERO
	suit.held = true
	await check._steps(60)
	check._ok("jets_blow_against_the_push", not before and against > 0.95 and not jets.blows(), {"against": snappedf(against, 0.001), "before": before, "held": jets.blows()})
	suit.held = false

const HORIZON_RIGHTS_ITSELF_STEPS := 70

func _flies_to_the_middle_of_the_picture() -> void:
	var out := {}
	var good := true
	for easy in [true, false]:
		WfEasyFlight.on = easy
		var suit := await _in_the_open()
		ops.cam_yaw = 0.8
		ops.cam_pitch = -0.4
		await check._steps(HORIZON_RIGHTS_ITSELF_STEPS)
		check.t_in = Vector3(0, 0, 1)
		await check._steps(480)
		var ahead: Vector3 = -ops.cam.global_transform.basis.z
		var off_deg := rad_to_deg(suit.linear_velocity.angle_to(ahead))
		check.t_in = Vector3.ZERO
		out["easy" if easy else "real"] = {"off_deg": off_deg, "v_m_s": suit.linear_velocity.length()}
		good = good and off_deg < 2.0 and suit.linear_velocity.length() <= float(ops.pkg["easy_flight"]["top_speed_m_s"]) + 0.02
	WfEasyFlight.on = true
	check._ok("flies_to_the_middle_of_the_picture", good and out["easy"]["v_m_s"] > 1.8, out)

func _drone_flies_along_its_camera() -> void:
	check._clear()
	ops.start_free(false)
	var out := {}
	var good := true
	for camera in 3:
		await check._free_drone(check._far())
		ops.drone_ctl.mode = WfEvaControl.Mode.ASSIST
		ops.cam_mode["drone"] = camera
		await check._steps(5)
		check.t_in = Vector3(0, 0, 1)
		await check._steps(240)
		var off_deg := rad_to_deg((ops.drone.linear_velocity as Vector3).angle_to(-ops.cam.global_transform.basis.z))
		check.t_in = Vector3.ZERO
		out[ops.CAMS["drone"][camera]] = off_deg
		good = good and off_deg < 3.0
	ops.cam_mode["drone"] = 0
	check._ok("drone_flies_along_its_camera", good, out)

func _boots_bring_down() -> void:
	check._clear()
	ops.start_free(false)
	ops._release_the_hold()
	var plate: Dictionary = ops.pkg["mag_boots"]
	var phi := float(plate["start_phi_rad"])
	var up := Vector3(0, cos(phi), sin(phi))
	var upright := Basis(up.cross(Vector3.RIGHT).normalized(), up, Vector3.RIGHT)
	ops.place_suit(Transform3D(upright.rotated(Vector3.RIGHT, deg_to_rad(20.0)), ops.world.walkway_point(plate, float(plate["start_x_m"]), phi, 1.2)))
	await check._steps(5)
	var gas: float = ops.total_gas()
	ops.toggle_boots()
	var took := await check._until(func(): return ops.suit.boots.count() == 2 and ops.suit.standing, 40.0)
	check._ok("boots_bring_the_astronaut_down", took > 0.0 and ops.total_gas() < gas, {"s": took, "gas_kg": gas - ops.total_gas(), "boots": ops.suit.boots.record()})
	ops.toggle_boots()

const GENTLE_TOUCH_M_S := 0.3
const GLIDE_TURN_MAX_DEG := 15.0

func _glides_from_the_hatch() -> void:
	await check._at_hatch_with_backpack()
	ops.start_tour()
	await check._steps(5)
	ops.feel.last_part = ""
	ops.feel.last_m_s = 0.0
	var from: Vector3 = ops.suit.global_position
	check.t_in = Vector3(0, 0, 1)
	ops.let_go_for_flight()
	var hardest := 0.0
	for i in 480:
		await check._steps(1)
		hardest = maxf(hardest, ops.feel.last_m_s)
	check.t_in = Vector3.ZERO
	var way_m: float = ops.suit.global_position.distance_to(from)
	check._ok("glides_from_the_hatch", hardest < GENTLE_TOUCH_M_S and way_m > 2.0, {"hardest_touch_m_s": hardest, "way_m": way_m})

func _touch_is_told() -> void:
	await _in_the_open()
	var tank: Dictionary = ops.pkg["tank_names"][2]
	var out := WfEvaPkg.v(tank["outward"])
	var middle := WfEvaPkg.v(tank["a"]).lerp(WfEvaPkg.v(tank["b"]), 0.3)
	ops.easy.coasting["suit"] = true
	ops._set_body(ops.suit, Transform3D(Basis.IDENTITY, middle + out * (float(tank["radius_m"]) + 3.0)), -out * 1.5, Vector3.ZERO)
	var said := await check._until(func(): return ops.feel.last_part != "", 10.0)
	check._ok("touch_is_told", said >= 0.0 and ops.feel.last_part == "tank O3" and absf(ops.feel.last_m_s - 1.5) < 0.2,
		{"part": ops.feel.last_part, "m_s": ops.feel.last_m_s, "said": ops.messages[-1]["t"]})

const PICTURE_STAYS_DEG := 3.0

func _first_push_keeps_the_picture() -> void:
	await check._at_hatch_with_backpack()
	ops.start_tour()
	ops.let_go_for_flight()
	ops.tour.stand_at(0)
	ops.cam_yaw = 1.2
	await check._steps(3)
	var picture: Vector3 = -ops.cam.global_transform.basis.z
	check.t_in = Vector3(0, 0, 1)
	await check._steps(20)
	var flies_at_once: float = ops.suit.linear_velocity.length()
	await check._steps(100)
	var ahead: Vector3 = -ops.cam.global_transform.basis.z
	check.t_in = Vector3.ZERO
	var picture_moved_deg := rad_to_deg(picture.angle_to(ahead))
	var off_deg := rad_to_deg((ops.suit.linear_velocity as Vector3).angle_to(ahead))
	check._ok("first_push_keeps_the_picture", flies_at_once > 0.05 and picture_moved_deg < PICTURE_STAYS_DEG and off_deg < GLIDE_TURN_MAX_DEG,
		{"after_20_steps_m_s": flies_at_once, "picture_moved_deg": picture_moved_deg, "off_deg": off_deg})

func _turn_stick_turns_the_picture_at_once() -> void:
	var suit := await _in_the_open()
	await check._steps(5)
	var picture: Vector3 = -ops.cam.global_transform.basis.z
	check.r_in = Vector3(0, -1, 0)
	await check._steps(60)
	var turned_deg := rad_to_deg(picture.angle_to(-ops.cam.global_transform.basis.z))
	check.r_in = Vector3.ZERO
	var picture_let_go: Vector3 = -ops.cam.global_transform.basis.z
	await check._steps(600)
	var runs_on_deg := rad_to_deg(picture_let_go.angle_to(-ops.cam.global_transform.basis.z))
	var body_off_deg := rad_to_deg(suit.global_transform.basis.z.angle_to(ops.stick_view.facing().z))
	check._ok("turn_stick_turns_the_picture_at_once", turned_deg > 15.0 and runs_on_deg < 0.5 and body_off_deg < 2.0,
		{"turned_deg": turned_deg, "runs_on_deg": runs_on_deg, "body_off_deg": body_off_deg})

func _small_turn_settles() -> void:
	check._clear()
	ops.start_free(false)
	var suit: WfEvaBody = ops.suit
	var goal := Transform3D(suit.global_transform.basis.orthonormalized().rotated(Vector3.UP, deg_to_rad(0.45)), suit.global_position)
	ops.rail.drop()
	suit.held = true
	suit.carried_to = goal
	await check._steps(30)
	var left_deg := rad_to_deg(WfEvaBody.rotation_vector(suit.global_transform.basis.orthonormalized(), goal.basis).length())
	suit.carried_to = null
	check._ok("held_small_turn_settles", left_deg < 0.02, {"left_deg": left_deg})

func _step_again() -> void:
	ops.scenario.start()
	await check._steps(2)
	ops.do_action("evaops.interact")
	await check._steps(2)
	var stage: int = ops.scenario.stage
	ops.do_action("evaops.tether")
	ops.rail.take()
	check.t_in = Vector3(0, 0, 1)
	var by_hand := await check._until(func(): return ops.scenario.stage > stage, 60.0)
	check.t_in = Vector3.ZERO
	check._ok("first_goal_by_hand", by_hand > 0.0, {"s": by_hand, "x_m": ops.suit.global_position.x, "contacts": ops.suit.contacts, "with": ops.suit.contact_with})
	ops.scenario.start()
	await check._steps(2)
	ops.do_action("evaops.interact")
	await check._steps(2)
	ops.do_action("evaops.tether")
	ops._release_the_hold()
	var waypoint: Dictionary = ops.tour.waypoint()
	ops.training_vent_reserve(0.0)
	ops._set_body(ops.suit, Transform3D(Basis.IDENTITY, check._far()), Vector3.ZERO, Vector3.ZERO)
	await check._steps(2)
	ops.do_action("evaops.reset")
	await check._steps(2)
	var good: bool = ops.scenario.running and ops.scenario.stage == stage and ops.suit.held and not ops.suit.tether_on and ops.reserve.fraction() > 0.999
	var points := []
	for i in range(stage, WfEvaScenario.STAGES.size()):
		ops.scenario.stage = i
		points.append(ops.tour.waypoint().get("label", ""))
	ops.scenario.stage = 7
	ops.do_action("evaops.dock")
	ops.seat_a_fresh_cartridge()
	ops.scenario._remember_the_start()
	ops.do_action("evaops.reset")
	await check._steps(2)
	var with_cartridge: bool = ops.cartridge_seated != null and not ops.docked and ops.scenario.stage == 7 and ops.suit.feeds.size() == 2
	check._ok("step_starts_again", good and with_cartridge and not waypoint.is_empty() and "" not in points,
		{"stage": stage, "held": ops.suit.held, "points": points, "with_cartridge": with_cartridge})

func _labels_apart() -> void:
	if DisplayServer.get_name() == "headless":
		ops.get_tree().root.size = WfMachinesCheck.HEADLESS_WINDOW
	ops.toggle_map()
	var overlaps := 0
	var looks := 0
	for yaw in 12:
		ops.ship_map.yaw = TAU * yaw / 12.0
		for i in 2:
			await ops.get_tree().process_frame
		looks += 1
		var boxes: Array = ops.ship_map.label_boxes
		for a in boxes.size():
			for b in a:
				overlaps += int((boxes[a] as Rect2).intersects(boxes[b]))
	check._ok("map_labels_apart", overlaps == 0 and ops.ship_map.label_boxes.size() > 5 and not ops.hud.visible,
		{"overlaps": overlaps, "labels": ops.ship_map.label_boxes.size(), "looks": looks, "hud": ops.hud.visible})
	ops.toggle_map()
