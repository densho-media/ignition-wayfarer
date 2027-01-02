class_name WfRefugeStoreWay
extends WfLine
## A way of wf_refuge_store.json: a loop from the trunk through a room's port, round the room and out again, or the stretch of trunk ladder
## between the two ports. Each pose also says where the eyes look, how fast the hands may go there and whether the storeroom's leaf can turn.

const AT_THE_EDGE_M := 1e-4

var gaze: Array = []
var leaf_clear: Array = []
var _swings: Array = []

static func of(line_id: String, poses: Array, dt: float) -> WfRefugeStoreWay:
	var way := WfRefugeStoreWay.new()
	way.id = line_id
	for q in poses:
		way.add(g(q["p"]), g(q["up"]), q["phase"], float(q["s_m"]))
		way.gaze.append(g(q["gaze"]))
		way.leaf_clear.append(q["leaf_clear"])
	way.finish(dt)
	for k in range(1, poses.size() - 1):
		way.vmax[k] = float(poses[k]["pace_m_s"])
	way._swings = way._stretches_the_leaf_needs()
	return way

func _pose_before(at_s: float) -> int:
	return clampi(s.bsearch(at_s, false) - 1, 0, s.size() - 2)

func phase_at(at_s: float) -> String:
	return phase[_pose_before(at_s) + 1]

func gaze_at(at_s: float) -> Vector3:
	var k := _pose_before(at_s)
	return (gaze[k] as Vector3).slerp(gaze[k + 1], clampf(inverse_lerp(s[k], s[k + 1], at_s), 0.0, 1.0))

## The stretches [from, to] in which the turning leaf would touch the body.
func swings() -> Array:
	return _swings

func _stretches_the_leaf_needs() -> Array:
	var found := []
	for k in range(1, s.size()):
		if leaf_clear[k - 1] and not leaf_clear[k]:
			found.append([s[k - 1], s[-1]])
		elif leaf_clear[k] and not leaf_clear[k - 1]:
			found[-1][1] = s[k]
	return found

func is_clear_of_the_leaf(at_s: float) -> bool:
	return swings().all(func(swing): return at_s < swing[0] + AT_THE_EDGE_M or at_s > swing[1] - AT_THE_EDGE_M)
