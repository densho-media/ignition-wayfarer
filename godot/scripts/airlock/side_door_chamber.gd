class_name WfSideDoorChamber
extends WfAirlockChamber
## The EVA airlock with the suit room's passage in its side (WfSuitRoomPlan). The cycle's inner hatch is then the door of that passage; the
## old hatch to the trunk stays shut as the second way out.

const RAIL_CLEAR_OF_THE_OPENING_R_M := 3.25
const SIGN_R_M := 3.45

func _draw_walls() -> void:
	super()
	var passage: Dictionary = WfSuitRoomPlan.plan()["lock_passage"]
	for wall: MeshInstance3D in find_children("*", "MeshInstance3D", false, false):
		WfMeshOpening.cut(wall, WfSuitRoomPlan.junction(), WfSuitRoomPlan.from_the_lock(), float(passage["clear_m"]) * 0.5 - WfSuitRoom.LIP_M, 0.2, float(passage["door_from_junction_m"]) + 0.4)

func _draw_gauges() -> void:
	super()
	_label("SUIT ROOM", at(SIGN_R_M, 0.75, 0.45), 30, Color.WHITE)

func _show(dt: float) -> void:
	super(dt)
	_inner_leaf.basis = _upright()

func _rail_from_u() -> float:
	return path.first_u + RAIL_CLEAR_OF_THE_OPENING_R_M - (path.point(path.first_u) - foot).dot(out)

func _rail_posts_r() -> Array:
	return [RAIL_CLEAR_OF_THE_OPENING_R_M + 0.05, 4.3, 5.2]
