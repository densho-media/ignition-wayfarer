extends SceneTree
## Trainee and engineer check (docs/CHARACTERS.md "Trainee and engineer"): both figures in both variants against the joint ranges, with hands on
## rails and panels, planted feet, gaze, weightless holds and attachment points.
##   godot --headless --path godot --fixed-fps 60 --script res://scripts/check_crew.gd -- --dir=/abs/path [--bake]
## --bake first writes the reduced mobile models (crew_<role>_mobile.glb) into the folder. Prints one WF_GODOT_CREW JSON line; exits 1 on any
## failure.

const HAND_ERROR_M := 0.005
const FOOT_SLIP_M := 0.010
const JOINT_OVER_DEG := 3.0
const GAZE_ERROR_DEG := 3.0
const HAND_SPEED_MAX_M_S := 2.2
const HOLD_TURN_DEG_S := 4.0
const GLOVE_GIVE_M := 0.006           # how deep a gloved hand's drawn surface may sink into what it holds
const GLOVE_TOUCH_M := 0.004
const PARTS_TOUCHING := {WfCrewMotion.Kind.GRIP: 5, WfCrewMotion.Kind.PALM: 5, WfCrewMotion.Kind.TOUCH: 1}
const MOBILE_SHARE := 0.30
const MOBILE_TEXTURE_PX := 1024
const FRAME_S := 1.0 / 60.0

var dir := "res://generated/characters"
var records := {}
var fails: Array[String] = []
var seen := {}                       # what the last drawn frame showed: angles, contacts, feet

var skin_side := ""                   # the hand whose drawn surface the next frame records
var skin_parts := {}

func _initialize() -> void:
	await process_frame
	var bake := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--dir="):
			dir = a.substr(6)
		bake = bake or a == "--bake"
	var text := FileAccess.get_file_as_string(dir.path_join("characters.json"))
	if text.is_empty():
		_finish({"result": "FAIL", "reason": "no characters.json in " + dir})
		return
	records = JSON.parse_string(text)["characters"]
	var out := {}
	for role in WfCrewFigure.ROLES:
		out[role] = {}
		if bake:
			out[role]["baked"] = WfCrewMobile.bake(role, dir, MOBILE_SHARE, MOBILE_TEXTURE_PX)
		for variant in WfCrewFigure.VARIANTS:
			out[role][variant] = await _check(role, variant)
	_told_apart(out)
	out["fail"] = fails
	out["result"] = "PASS" if fails.is_empty() else "FAIL"
	_finish(out)

func _expect(good: bool, what: String) -> void:
	if not good:
		fails.append(what)

func _figure(role: String, variant: String) -> WfCrewFigure:
	var figure := WfCrewFigure.new()
	root.add_child(figure)
	if not figure.setup(role, records, dir, variant):
		return null
	figure.hands.modification_processed.connect(_record.bind(figure))
	return figure

func _record(figure: WfCrewFigure) -> void:
	var at := figure.skeleton.global_transform
	seen = {"angles": figure.anatomy.angles(), "neutral": figure.anatomy.neutral_angles(),
		"l": figure.hands.contact("l"), "r": figure.hands.contact("r"),
		"foot_l": at * figure.anatomy.pose("foot_l"), "foot_r": at * figure.anatomy.pose("foot_r"),
		"lowerarm_l": at * figure.anatomy.pose("lowerarm_l")}

	if skin_side != "":
		seen["skin"] = {}
		for part in skin_parts:
			seen["skin"][part] = at * WfCrewMesh.skinned(figure.body, figure.skeleton, skin_parts[part])

## Distance of each part of the drawn hand from what it holds: [nearest vertex, deepest vertex], negative inside, in m.
func _surface_gaps(figure: WfCrewFigure, side: String, surface: Transform3D, radius_m: float) -> Dictionary:
	skin_parts = WfCrewMesh.hand_parts(figure.body, figure.skeleton, side)
	skin_side = side
	await process_frame
	await process_frame
	skin_side = ""
	var into := surface.affine_inverse()
	var out := {}
	for part in seen["skin"]:
		var least := INF
		for v in seen["skin"][part]:
			var p: Vector3 = into * (v as Vector3)
			least = minf(least, Vector2(p.y, p.z - radius_m).length() - radius_m if radius_m > 0.0 else -p.z)
		out[part] = least
	return out

func _run(seconds: float, each := Callable()) -> void:
	for i in int(ceil(seconds / FRAME_S)):
		await process_frame
		if each.is_valid() and not seen.is_empty():
			each.call()

func _check(role: String, variant: String) -> Dictionary:
	var name := "%s %s" % [role, variant]
	var figure := _figure(role, variant)
	if figure == null:
		fails.append(name + ": model missing")
		return {}
	var r := {"triangles": _triangles(figure), "vertices": figure.body.mesh.surface_get_array_len(0)}
	r["clips"] = await _clips(figure, name)
	r["stand"] = await _standing(figure, name)
	r["gaze"] = await _gaze(figure, name)
	r["weightless"] = await _weightless(figure, name)
	r["sockets"] = await _sockets(figure, name)
	figure.queue_free()
	await process_frame
	return r

static func _triangles(figure: WfCrewFigure) -> int:
	return (figure.body.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3

class Worst:
	var over := {}
	func take(angles: Dictionary) -> void:
		for joint in angles:
			var e := WfCrewAnatomy.excess(angles[joint])
			if e > float(over.get(joint, 0.0)):
				over[joint] = e
	func beyond(limit: float) -> Dictionary:
		var out := {}
		for joint in over:
			if over[joint] > limit:
				out[joint] = snappedf(over[joint], 0.1)
		return out

func _clips(figure: WfCrewFigure, name: String) -> Dictionary:
	var out := {}
	for clip in figure.rig.anim.get_animation_list():
		if clip.begins_with("stage_"):
			continue
		var worst := Worst.new()
		figure.rig.play(clip, 1.0, 0.0)
		await process_frame
		await _run(figure.rig.length(clip), func() -> void: worst.take(seen["angles"]))
		var beyond := worst.beyond(JOINT_OVER_DEG)
		if not beyond.is_empty():
			out[clip] = beyond
	_expect(out.is_empty(), "%s: joints beyond their range %s" % [name, out])
	figure.rig.play("idle", 1.0, 0.0)
	return out

## Reaches from standing on a floor, in the figure's axes: what, side, kind, place, fingers, palm, rail radius.
static func reaches(stature: float) -> Array:
	var k := stature / 1.75
	var G := WfCrewMotion.Kind.GRIP
	var T := WfCrewMotion.Kind.TOUCH
	var P := WfCrewMotion.Kind.PALM
	return [
		["rail beside, waist high", "l", G, Vector3(0.42, 1.02, 0.28) * k, Vector3(0.1, 0.0, 1.0), Vector3(0.0, -1.0, 0.0), 0.016],
		["upright rail ahead", "r", G, Vector3(-0.20, 1.28, 0.50) * k, Vector3(0.55, 0.15, 0.85), Vector3(0.80, 0.0, -0.45), 0.016],
		["rail overhead", "r", G, Vector3(-0.22, 1.86, 0.24) * k, Vector3(0.5, 1.0, 0.1), Vector3(0.0, -0.1, 1.0), 0.016],
		["switch at the chest", "r", T, Vector3(-0.12, 1.30, 0.55) * k, Vector3(0.1, 0.25, 1.0), Vector3(0.0, -1.0, 0.25), 0.0],
		["panel, palm flat", "l", P, Vector3(0.24, 1.42, 0.50) * k, Vector3(0.0, 0.95, 0.35), Vector3(0.0, 0.0, 1.0), 0.0],
		["low valve, trunk helping", "r", G, Vector3(-0.24, 0.78, 0.50) * k, Vector3(0.1, -0.55, 0.8), Vector3(0.5, -0.8, -0.3), 0.020],
		["far shelf, trunk helping", "l", G, Vector3(0.22, 1.42, 0.78) * k, Vector3(-0.2, 0.0, 1.0), Vector3(0.0, -1.0, 0.0), 0.016]]

static func target_frame(place: Vector3, fingers: Vector3, palm: Vector3) -> Transform3D:
	var z := palm.normalized()
	var y := (fingers - z * fingers.dot(z)).normalized()
	return Transform3D(Basis(y.cross(z), y, z), place)

func _standing(figure: WfCrewFigure, name: String) -> Dictionary:
	var out := {}
	var floor_node := Node3D.new()
	root.add_child(floor_node)
	figure.stand(floor_node)
	await _run(1.2)
	var feet := {"foot_l": seen["foot_l"].origin, "foot_r": seen["foot_r"].origin}
	for job in reaches(float(records[WfCrewFigure.ROLES[figure.role]["model"]]["stature_m"])):
		var side: String = job[1]
		var target := target_frame(job[3], job[4], job[5])
		var surface := target.translated_local(Vector3(0.0, 0.0, -float(job[6])))
		var worst := Worst.new()
		var state := {"slip": 0.0, "speed": 0.0, "was": seen[side].origin, "elbow": 0.0, "elbow_was": seen["lowerarm_l"].origin}
		var watch := func() -> void:
			worst.take(seen["angles"])
			for f in feet:
				state["slip"] = maxf(state["slip"], (feet[f] as Vector3).distance_to(seen[f].origin))
			state["speed"] = maxf(state["speed"], (state["was"] as Vector3).distance_to(seen[side].origin) / FRAME_S)
			state["was"] = seen[side].origin
		figure.reach(side, target, job[2], job[6])
		await process_frame
		state["was"] = seen[side].origin
		await _run(2.6, watch)
		var error: float = seen[side].origin.distance_to(surface.origin)
		var off := rad_to_deg((seen[side] as Transform3D).basis.get_rotation_quaternion().angle_to(surface.basis.get_rotation_quaternion()))
		var trunk := figure.hands.trunk_help_deg
		var gaps: Dictionary = await _surface_gaps(figure, side, surface, job[6])
		var touching := gaps.keys().filter(func(part: String) -> bool: return gaps[part] <= GLOVE_TOUCH_M)
		var deepest: float = gaps.values().min()
		figure.release(side)
		await process_frame
		state["was"] = seen[side].origin
		await _run(2.0, watch)
		var r := {"glove_gap_mm": _in_mm(gaps), "hand_error_mm": snappedf(error * 1000.0, 0.1), "hand_turn_error_deg": snappedf(off, 0.1), "trunk_help_deg": snappedf(trunk, 0.1),
			"foot_slip_mm": snappedf(state["slip"] * 1000.0, 0.1), "peak_hand_speed_m_s": snappedf(state["speed"], 0.01), "over_deg": worst.beyond(JOINT_OVER_DEG)}
		out[job[0]] = r
		_expect(error <= HAND_ERROR_M, "%s, %s: hand %.1f mm off" % [name, job[0], error * 1000.0])
		_expect(-deepest <= GLOVE_GIVE_M, "%s, %s: the glove sinks in %.1f mm" % [name, job[0], -deepest * 1000.0])
		_expect(touching.size() >= PARTS_TOUCHING[job[2]], "%s, %s: only %s touch" % [name, job[0], touching])
		_expect(state["slip"] <= FOOT_SLIP_M, "%s, %s: foot moved %.1f mm" % [name, job[0], state["slip"] * 1000.0])
		_expect(state["speed"] <= HAND_SPEED_MAX_M_S, "%s, %s: hand at %.2f m/s" % [name, job[0], state["speed"]])
		_expect(r["over_deg"].is_empty(), "%s, %s: joints beyond their range %s" % [name, job[0], r["over_deg"]])
	out["out of reach"] = await _too_far(figure, name)
	out["gestures"] = await _gestures(figure, name)
	return out

static func _in_mm(gaps: Dictionary) -> Dictionary:
	var out := {}
	for part in gaps:
		out[part] = snappedf(gaps[part] * 1000.0, 0.1)
	return out

func _too_far(figure: WfCrewFigure, name: String) -> Dictionary:
	figure.reach("r", target_frame(Vector3(-0.2, 1.3, 1.9), Vector3.BACK, Vector3.DOWN))
	await _run(3.2)
	var told := figure.hands.miss_m("r")
	var truly: float = seen["r"].origin.distance_to(Vector3(-0.2, 1.3, 1.9))
	figure.release("r")
	await _run(1.6)
	_expect(told > 0.3 and absf(told - truly) < 0.08, "%s: a place out of reach reports %.2f m short, the hand is %.2f m away" % [name, told, truly])
	return {"reported_m": snappedf(told, 0.01), "measured_m": snappedf(truly, 0.01)}

func _gestures(figure: WfCrewFigure, name: String) -> Dictionary:
	var worst := Worst.new()
	var take := func() -> void: worst.take(seen["angles"])
	var place := Vector3(-0.9, 1.5, 2.4)
	figure.point_at("r", place)
	await _run(2.2, take)
	var aim := rad_to_deg((seen["r"] as Transform3D).basis.y.angle_to(place - (seen["r"] as Transform3D).origin))
	figure.present("r", Vector3(-0.4, 1.1, 1.2))
	await _run(2.0, take)
	figure.release("r")
	await _run(1.6, take)
	_expect(aim < 12.0, "%s: pointing is %.1f deg off" % [name, aim])
	_expect(worst.beyond(JOINT_OVER_DEG).is_empty(), "%s, gestures: joints beyond their range %s" % [name, worst.beyond(JOINT_OVER_DEG)])
	return {"pointing_error_deg": snappedf(aim, 0.1), "over_deg": worst.beyond(JOINT_OVER_DEG)}

func _gaze(figure: WfCrewFigure, name: String) -> Dictionary:
	var out := {}
	for place in [Vector3(0.0, 1.55, 2.0), Vector3(1.2, 1.2, 1.0), Vector3(-1.6, 2.1, 1.2), Vector3(0.35, 1.05, 0.55), Vector3(-0.1, 1.6, 6.0)]:
		figure.watch(place)
		await _run(1.6)
		var error := rad_to_deg(figure.gaze_direction().angle_to((place as Vector3) - figure.eyes_position()))
		out[str(place)] = snappedf(error, 0.1)
		_expect(error <= GAZE_ERROR_DEG, "%s: eyes %.1f deg off %s" % [name, error, place])
	figure.watch(null)
	return out

func _weightless(figure: WfCrewFigure, name: String) -> Dictionary:
	var out := {}
	figure.drift()
	await _run(2.0)
	out["neutral_posture_deg"] = {}
	var sums := {}
	var frames := [0]
	await _run(4.0, func() -> void:
		frames[0] += 1
		for a in seen["neutral"]:
			sums[a] = float(sums.get(a, 0.0)) + float(seen["neutral"][a]))
	for a in sums:
		var mean: float = sums[a] / frames[0]
		var band: Vector3 = WfCrewAnatomy.NEUTRAL_POSTURE[a]
		out["neutral_posture_deg"][a] = snappedf(mean, 0.1)
		_expect(mean >= band.y and mean <= band.z, "%s: neutral posture %s %.1f deg, measured crews %.0f to %.0f" % [name, a, mean, band.y, band.z])
	out["one_hand_hold"] = await _hold(figure, name)
	out["foot_restraint"] = await _restraint(figure, name)
	return out

## A handhold carried round by a slow turn, as on a ring, while the body is nudged.
func _hold(figure: WfCrewFigure, name: String) -> Dictionary:
	var hold := Node3D.new()
	root.add_child(hold)
	var rail := target_frame(Vector3(0.6, 1.4, 0.8), Vector3(0.0, 0.25, 1.0), Vector3(0.0, -1.0, 0.25))
	hold.global_transform = rail
	figure.hold_on("l", hold, Basis.IDENTITY, 0.016)
	await _run(2.4)
	figure.nudge(Vector3(0.35, 0.2, -0.25))
	var state := {"worst": 0.0, "t": 0.0, "swing": 0.0}
	var worst := Worst.new()
	await _run(5.0, func() -> void:
		worst.take(seen["angles"])
		var surface := hold.global_transform.translated_local(Vector3(0.0, 0.0, -0.016)).origin
		state["worst"] = maxf(state["worst"], surface.distance_to(seen["l"].origin))
		state["swing"] = maxf(state["swing"], rad_to_deg(figure.rig.global_basis.get_rotation_quaternion().angle_to(Quaternion.IDENTITY)))
		hold.global_transform = Transform3D(Basis(Vector3.BACK, deg_to_rad(HOLD_TURN_DEG_S) * FRAME_S), Vector3.ZERO) * hold.global_transform)
	figure.release("l")
	_expect(state["worst"] <= HAND_ERROR_M, "%s: the holding hand slips %.1f mm" % [name, state["worst"] * 1000.0])
	_expect(worst.beyond(JOINT_OVER_DEG).is_empty(), "%s, one-hand hold: joints beyond their range %s" % [name, worst.beyond(JOINT_OVER_DEG)])
	return {"hand_error_mm": snappedf(state["worst"] * 1000.0, 0.1), "body_swing_deg": snappedf(state["swing"], 0.1), "over_deg": worst.beyond(JOINT_OVER_DEG)}

func _restraint(figure: WfCrewFigure, name: String) -> Dictionary:
	var loops := Transform3D(Basis(Vector3.UP, 0.5), Vector3(0.0, 0.2, 0.0))
	figure.stand_in_restraint(loops)
	await _run(2.0)
	figure.nudge(Vector3(0.3, 0.0, 0.2))
	var worst := Worst.new()
	var state := {"slip": 0.0}
	await _run(4.0, func() -> void:
		worst.take(seen["angles"])
		for f in ["foot_l", "foot_r"]:
			state["slip"] = maxf(state["slip"], (seen[f] as Transform3D).origin.distance_to(loops * figure.anatomy.rest(f).origin)))
	_expect(state["slip"] <= HAND_ERROR_M, "%s: feet leave the restraint by %.1f mm" % [name, state["slip"] * 1000.0])
	_expect(worst.beyond(JOINT_OVER_DEG).is_empty(), "%s, foot restraint: joints beyond their range %s" % [name, worst.beyond(JOINT_OVER_DEG)])
	var floor_node := Node3D.new()
	root.add_child(floor_node)
	figure.stand(floor_node)
	await _run(1.0)
	return {"foot_error_mm": snappedf(state["slip"] * 1000.0, 0.1), "over_deg": worst.beyond(JOINT_OVER_DEG)}

func _sockets(figure: WfCrewFigure, name: String) -> Dictionary:
	var out := {}
	for place in WfCrewFigure.SOCKETS:
		var node := figure.socket(place)
		var spec: Array = WfCrewFigure.SOCKETS[place]
		var at := figure.anatomy.rest(spec[0]) * node.transform
		var reach: float = at.origin.distance_to(figure.anatomy.rest(spec[0]).origin)
		out[place] = [snappedf(at.origin.x, 0.001), snappedf(at.origin.y, 0.001), snappedf(at.origin.z, 0.001)]
		_expect(at.basis.determinant() > 0.99 and reach < 0.35, "%s: attachment %s is not on its body part" % [name, place])
	var before: Vector3 = figure.socket("palm_r").global_position
	figure.reach("r", target_frame(Vector3(-0.2, 1.3, 0.5), Vector3.BACK, Vector3.DOWN), WfCrewMotion.Kind.PALM)
	await _run(2.0)
	var carried := figure.socket("palm_r").global_position.distance_to(Vector3(-0.2, 1.3, 0.5))
	figure.release("r")
	_expect(before.distance_to(figure.socket("palm_r").global_position) > 0.1 and carried < 0.01, "%s: the palm attachment stays %.0f mm from the hand's target" % [name, carried * 1000.0])
	return out

func _told_apart(out: Dictionary) -> void:
	var trainee: float = records[WfCrewFigure.ROLES["trainee"]["model"]]["stature_m"]
	var engineer: float = records[WfCrewFigure.ROLES["engineer"]["model"]]["stature_m"]
	out["stature_m"] = {"trainee": trainee, "engineer": engineer}
	_expect(engineer - trainee > 0.05, "the two figures are equally tall")

func _finish(out: Dictionary) -> void:
	print("WF_GODOT_CREW ", JSON.stringify(out))
	quit(0 if out["result"] == "PASS" else 1)
