class_name WfLapCheck
extends RefCounted
## A full lap through every room of a ring (-- --check-lap [--ring=B]) with the visible figure, going up to the furniture on both sides on the
## way: fails when a limb is inside a drawn fitting (WfNearbyFittings) or behind a collision surface, when the body gets stuck, or when the
## camera comes closer to a surface than its own ball. Prints one WF_GODOT_LAP line and quits.

const LIMBS := [["head", "spine_03"], ["spine_03", "pelvis"], ["upperarm_l", "lowerarm_l"], ["lowerarm_l", "hand_l"], ["upperarm_r", "lowerarm_r"],
	["lowerarm_r", "hand_r"], ["thigh_l", "calf_l"], ["calf_l", "foot_l"], ["thigh_r", "calf_r"], ["calf_r", "foot_r"]]
const LOOK_EVERY_TICKS := 4
const STUCK_S := 6.0
const GRAZE_M := 0.04
const STRIDE_GRAZE_M := 0.10
const ANKLE_M := 0.08
const SIDE_STEP_TICKS := 75

var h: WfExcursion
var fails: Array = []
var notes := {}
var inside := {}
var behind := {}
var looks := 0
var grazes := 0
var camera_nearest_m := INF
var figure_out_of_view := 0
var arm_turned_deg := 0.0
var ticks := 0

func run(host: WfExcursion) -> void:
	h = host
	var started := Time.get_ticks_msec()
	var ring := "RING_A"
	for a in OS.get_cmdline_user_args():
		if a == "--ring=B":
			ring = "RING_B"
	await _ticks(20)
	if not h.char_rig.ok:
		fails.append("the figure is missing, so no limb can be tested")
	if ring == "RING_B":
		var line: WfLine = h.lines["ACCESS_B"]
		h.enter_line("ACCESS_B", line.length())
		h.enter_walk("RING_B")
	h.view_out = true
	await _lap(ring)
	if not inside.is_empty():
		fails.append("the figure reached into %d drawn objects: %s" % [inside.size(), inside.keys().slice(0, 12)])
	if not behind.is_empty():
		fails.append("limbs behind a collision surface: %s" % str(behind))
	if camera_nearest_m < WfFollowCamera.SURFACE_GAP_M - 0.05:
		fails.append("the camera came within %.2f m of a surface" % camera_nearest_m)
	notes.merge({"ring": ring, "looks": looks, "grazes": grazes, "inside": inside, "behind": behind, "camera_nearest_m": camera_nearest_m,
		"figure_hidden_looks": figure_out_of_view, "arm_turned_most_deg": snappedf(arm_turned_deg, 0.1)})
	print("WF_GODOT_LAP " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - started) / 1000.0, 0.1), "physics_frames": Engine.get_physics_frames()}))
	h.get_tree().quit(0 if fails.is_empty() else 1)

func _ticks(n: int) -> void:
	for i in n:
		await h.get_tree().physics_frame
		ticks += 1
		if ticks % LOOK_EVERY_TICKS == 0 and h.move == "WALK":
			_look()

func _lap(ring: String) -> void:
	var circuit: Dictionary = h.stages["circuit"][ring]
	await _walk_to(WfLine.g(circuit["landing_m"][1]), 0.35)
	var points: Array = circuit["circuit_m"].map(func(q): return WfLine.g(q))
	var nearest := 0
	for i in points.size():
		if h.actor.global_position.distance_to(points[i]) < h.actor.global_position.distance_to(points[nearest]):
			nearest = i
	for i in points.size() + 1:
		if not await _walk_to(points[(nearest + i) % points.size()], 0.45):
			return
		if h._room_here() != "":
			await _touch_both_sides()
	notes["bins"] = h.progress[ring]["bins"].count(1)
	if not h.progress[ring]["circuit"]:
		fails.append("the lap of %s is not complete" % ring)

func _flat(target: Vector3) -> Vector3:
	var d := target - h.actor.global_position
	return d - h.actor.up_now * d.dot(h.actor.up_now)

func _touch_both_sides() -> void:
	var here := h.actor.global_position
	var side := h.actor.up_now.cross(h.loco.heading).normalized()
	for way: float in [1.0, -1.0]:
		h.walk_override = side * way
		await _ticks(SIDE_STEP_TICKS)
		await _walk_to(here, 0.35)

func _walk_to(target: Vector3, within_m: float) -> bool:
	var best := INF
	var waited := 0
	while _flat(target).length() > within_m:
		var door := h._door_in_reach()
		if door != "" and h.circ_doors[door]["target"] < 1.0:
			h.walk_override = Vector3.ZERO
			h._toggle_door(door)
			await _ticks(int(WfExcursion.CLOSURE_S * 60.0) + 2)
		h.walk_override = _flat(target).normalized()
		await _ticks(1)
		waited += 1
		if _flat(target).length() < best - 0.05:
			best = _flat(target).length()
			waited = 0
		if waited > STUCK_S * 60.0:
			fails.append("stuck in %s at %s on the way to %s" % [h._room_here(), h._vec(h.actor.global_position), h._vec(target)])
			h.walk_override = Vector3.ZERO
			return false
	h.walk_override = Vector3.ZERO
	return true

func _look() -> void:
	looks += 1
	camera_nearest_m = minf(camera_nearest_m, WfLocomotionCheck.camera_gap(h))
	if h.camera.transform.origin.distance_to(h.follow_cam.pivot) < WfSeeThrough.FIGURE_GONE_M or not h.body_vis.visible:
		figure_out_of_view += 1
	if h.arm_clearance == null:
		return
	arm_turned_deg = maxf(arm_turned_deg, rad_to_deg(maxf(h.arm_clearance.turned_rad[0], h.arm_clearance.turned_rad[1])))
	var skeleton := h.arm_clearance.get_skeleton()
	var space := h.get_world_3d().direct_space_state
	var to_index := h.view_root.global_transform.affine_inverse()
	var up := h.loco.deck_up()
	var middle := h.view_root.global_transform * h.actor.global_position
	for limb in LIMBS:
		var foot: bool = str(limb[1]).begins_with("foot")
		var allowed_m: float = STRIDE_GRAZE_M if foot else GRAZE_M
		var a: Vector3 = skeleton.global_transform * h.arm_clearance.posed(limb[0])
		var b: Vector3 = skeleton.global_transform * h.arm_clearance.posed(limb[1])
		for mesh in h.fittings.around(h.view_root.get_parent(), middle):
			var met := h.fittings.hit(mesh, a, b)
			if not met.is_empty():
				_count(inside, "%s in %s" % [limb[1], h.source_name(mesh)], minf(_depth(met, b), mesh.get_aabb().get_shortest_axis_size()), allowed_m)
		var tip := to_index * b + (up * ANKLE_M if foot else Vector3.ZERO)
		var q := PhysicsRayQueryParameters3D.create(h.actor.global_position, tip, WfExcursion.LAYER | WfExcursion.OBSTACLE_LAYER, [h.actor.get_rid()])
		var wall := space.intersect_ray(q)
		if not wall.is_empty():
			_count(behind, "%s in %s" % [limb[1], h._room_here()], _depth(wall, tip), allowed_m)

static func _depth(surface: Dictionary, tip: Vector3) -> float:
	return absf((tip - (surface["position"] as Vector3)).dot(surface["normal"]))

func _count(into: Dictionary, what: String, depth_m: float, allowed_m: float) -> void:
	if depth_m <= allowed_m:
		grazes += 1
		return
	if not into.has(what):
		into[what] = {"looks": 0, "deepest_m": 0.0, "at": h._vec(h.actor.global_position)}
	into[what]["looks"] += 1
	into[what]["deepest_m"] = maxf(into[what]["deepest_m"], snappedf(depth_m, 0.01))
