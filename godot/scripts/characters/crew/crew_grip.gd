class_name WfCrewGrip
extends RefCounted
## How one hand of a crew figure closes: finger by finger round a rail, or flat on a panel, until the glove's own surface meets it.
## Places are in the palm's axes (WfCrewAnatomy.palm) with the wrist as origin.

const RAIL_ALONG_PALM := 0.85                                # the rail crosses the palm here, share of the way from wrist to knuckles
const BEND_MAX_DEG := [88.0, 105.0, 72.0]
const STRETCH_MAX_DEG := [-30.0, -20.0, -20.0]
const SWEEP_STEP_DEG := 1.0
const RAIL_REACH_M := 0.3
const FINGER_SKIN_SHARE := 0.95                              # vertices below this share of the thickest ones give a pad's depth
const THUMB_LIMITS_DEG := [Vector2(-25.0, 50.0), Vector2(-45.0, 45.0), Vector2(-40.0, 40.0), Vector2(-5.0, 60.0), Vector2(-10.0, 75.0)]
const THUMB_STARTS_DEG := [[0.0, 0.0, 0.0, 10.0, 10.0], [20.0, 30.0, 0.0, 30.0, 30.0], [20.0, -30.0, 0.0, 30.0, 30.0], [30.0, 0.0, 30.0, 30.0, 30.0], [30.0, 0.0, -30.0, 30.0, 30.0]]
const THUMB_STEPS_DEG := [16.0, 8.0, 4.0, 2.0]

var palm_skin_m := 0.0
var knuckle_m := 0.0
var _rest := {}                                              # finger -> three bone rests, the first in the palm's axes
var _length := {}
var _pad := {}                                               # finger -> depth of each phalanx's palmar skin below its bone
var _closed := {}                                            # what the hand holds -> finger -> three turns after the rest pose

func _init(anatomy: WfCrewAnatomy, mesh: ArrayMesh, side: String) -> void:
	var hand := anatomy.rest("hand_" + side)
	var frame := Transform3D((hand.basis.orthonormalized() * anatomy.palm[side].basis).orthonormalized(), hand.origin)
	knuckle_m = (frame.affine_inverse() * anatomy.rest("middle_01_" + side).origin).y
	var near := PackedVector3Array()
	for v in mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
		if v.distance_to(hand.origin) < 0.28:
			near.append(v)
	palm_skin_m = _depth(near, frame, Vector2(-0.026, 0.026), Vector2(knuckle_m * 0.55, knuckle_m * 0.95), 0.045, 1.0)
	for finger in WfCrewAnatomy.FINGERS:
		var bones := range(1, 4).map(func(k: int) -> Transform3D: return anatomy.rest("%s_0%d_%s" % [finger, k, side]).orthonormalized())
		_rest[finger] = [frame.affine_inverse() * (bones[0] as Transform3D), bones[0].affine_inverse() * bones[1], bones[1].affine_inverse() * bones[2]]
		_length[finger] = [bones[0].origin.distance_to(bones[1].origin), bones[1].origin.distance_to(bones[2].origin), _tip_length(near, bones[2])]
		_pad[finger] = []
		for k in 3:
			var length: float = _length[finger][k]
			_pad[finger].append(_depth(near, bones[k], Vector2(-0.007, 0.007), Vector2(length * 0.15, length * 0.85), 0.024))

static func _depth(points: PackedVector3Array, frame: Transform3D, across: Vector2, along: Vector2, deepest: float, share := FINGER_SKIN_SHARE) -> float:
	var depths := PackedFloat32Array()
	var into := frame.affine_inverse()
	for v in points:
		var p := into * v
		if p.x > across.x and p.x < across.y and p.y > along.x and p.y < along.y and p.z > 0.0 and p.z < deepest:
			depths.append(p.z)
	if depths.is_empty():
		return 0.012
	depths.sort()
	return depths[int((depths.size() - 1) * share)]

static func _tip_length(points: PackedVector3Array, bone: Transform3D) -> float:
	var farthest := 0.0
	for v in points:
		var p := bone.affine_inverse() * v
		if absf(p.x) < 0.010 and absf(p.z) < 0.013 and p.y < 0.05:
			farthest = maxf(farthest, p.y)
	return farthest

func rail_place() -> Vector3:
	return Vector3(0.0, knuckle_m * RAIL_ALONG_PALM, palm_skin_m)

func panel_place() -> Vector3:
	return Vector3(0.0, knuckle_m * 0.8, palm_skin_m)

## The index fingertip's pad with the finger turned by `turns`.
func index_tip(turns: Array) -> Vector3:
	var last: Transform3D = _chain("index", turns)[2]
	return last * Vector3(0.0, float(_length["index"][2]) * 0.9, float(_pad["index"][2]) * 0.7)

func round_rail(radius_m: float) -> Dictionary:
	var key := "rail %d" % roundi(radius_m * 10000.0)
	if not _closed.has(key):
		var centre := rail_place() + Vector3(0.0, 0.0, radius_m)
		var turns := {}
		var gap := func(a: Vector3, b: Vector3, pad: float) -> float: return _rail_gap(a, b, centre, radius_m + pad)
		for finger in ["index", "middle", "ring", "pinky"]:
			turns[finger] = _wrapped(finger, 0.0, gap)
		turns["thumb"] = _thumb_against(gap, turns["index"], centre.z + radius_m * 0.6)
		_closed[key] = turns
	return _closed[key]

func on_panel() -> Dictionary:
	if not _closed.has("panel"):
		var turns := {}
		var gap := func(a: Vector3, b: Vector3, pad: float) -> float: return palm_skin_m - pad - maxf(a.z, b.z)
		for finger in ["index", "middle", "ring", "pinky"]:
			turns[finger] = _wrapped(finger, 1.0, gap)
		turns["thumb"] = _thumb_against(gap, turns["index"], -INF)
		_closed["panel"] = turns
	return _closed["panel"]

## Bends joint after joint until the phalanx behind it meets the surface; `gap` tells how far a phalanx still is.
func _wrapped(finger: String, stretch: float, gap: Callable) -> Array:
	var turns := [Quaternion.IDENTITY, Quaternion.IDENTITY, Quaternion.IDENTITY]
	for k in 3:
		var deg: float = STRETCH_MAX_DEG[k] * stretch
		while deg < BEND_MAX_DEG[k]:
			turns[k] = Quaternion(Vector3.RIGHT, deg_to_rad(deg))
			var bone: Transform3D = _chain(finger, turns)[k]
			if gap.call(bone.origin, bone * Vector3(0.0, _length[finger][k], 0.0), _pad[finger][k]) <= 0.0:
				break
			deg += SWEEP_STEP_DEG
	return turns

func _chain(finger: String, turns: Array) -> Array:
	var out := []
	var at := Transform3D.IDENTITY
	for k in 3:
		at = at * (_rest[finger][k] as Transform3D) * Transform3D(Basis(turns[k] as Quaternion), Vector3.ZERO)
		out.append(at)
	return out

static func _rail_gap(a: Vector3, b: Vector3, centre: Vector3, touching_m: float) -> float:
	var along := Vector3(RAIL_REACH_M, 0.0, 0.0)
	return _segment_distance(a, b, centre - along, centre + along) - touching_m

static func _segment_distance(a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> float:
	var pair := Geometry3D.get_closest_points_between_segments(a, b, c, d)
	return pair[0].distance_to(pair[1])

## The thumb lies beside the index finger: least gap to the held thing without entering it or the finger, its tip at least `tip_out_m` out of
## the palm, so that it closes round a rail from the other side.
func _thumb_against(gap_to: Callable, index_turns: Array, tip_out_m: float) -> Array:
	var index_bones := _chain("index", index_turns)
	var cost := func(deg: Array) -> float:
		var bones := _chain("thumb", _thumb_turns(deg))
		var sum := 0.0
		for k in [1, 2]:
			var a: Vector3 = bones[k].origin
			var b: Vector3 = bones[k] * Vector3(0.0, _length["thumb"][k], 0.0)
			var gap: float = gap_to.call(a, b, float(_pad["thumb"][k]))
			sum += (absf(gap) if k == 2 else 0.3 * absf(gap)) + 8.0 * maxf(0.0, -gap)
			for i in 3:
				var bone: Transform3D = index_bones[i]
				var clear := _segment_distance(a, b, bone.origin, bone * Vector3(0.0, _length["index"][i], 0.0)) - float(_pad["index"][i]) - float(_pad["thumb"][k])
				sum += 8.0 * maxf(0.0, -clear)
		sum += 1.5 * maxf(0.0, tip_out_m - (bones[2] * Vector3(0.0, _length["thumb"][2], 0.0)).z)
		for d in deg:
			sum += absf(d) * 2e-5
		return sum
	var best := []
	var least := INF
	for start in THUMB_STARTS_DEG:
		var found := _descended(cost, start)
		if found[1] < least:
			best = found[0]
			least = found[1]
	return _thumb_turns(best)

static func _descended(cost: Callable, start: Array) -> Array:
	var best := start
	var least: float = cost.call(best)
	for step in THUMB_STEPS_DEG:
		var better := true
		while better:
			better = false
			for i in best.size():
				for way in [step, -step]:
					var tried := best.duplicate()
					tried[i] = clampf(best[i] + way, THUMB_LIMITS_DEG[i].x, THUMB_LIMITS_DEG[i].y)
					var value: float = cost.call(tried)
					if value < least - 1e-6:
						least = value
						best = tried
						better = true
	return [best, least]

static func _thumb_turns(deg: Array) -> Array:
	return [Quaternion.from_euler(Vector3(deg_to_rad(deg[0]), deg_to_rad(deg[1]), deg_to_rad(deg[2]))),
		Quaternion(Vector3.RIGHT, deg_to_rad(deg[3])), Quaternion(Vector3.RIGHT, deg_to_rad(deg[4]))]
