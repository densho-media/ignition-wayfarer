class_name WfRefugeMachine
extends WfMachine
## A machine of the storm refuge. Its panel is that of the rings' machines; its time is the stay's (WfRefugeStay) and not the rings'.

const LONGEST_FRAME_S := 0.1

var stay: WfRefugeStay = null

func _init() -> void:
	ring = ""

func is_loaded() -> bool:
	return stay != null

func goes_its_own_pace(frame_s: float) -> bool:
	pass_frame(minf(frame_s, LONGEST_FRAME_S))
	return true

func pass_frame(_frame_s: float) -> void:
	pass

func lever_after(_pulled: int) -> int:
	return 0

func let_go() -> void:
	stay.begin()

func pace_h_s() -> float:
	return 0.0

func pace_in_words() -> String:
	return "1 s = %d min" % roundi(pace_h_s() * 60.0) if pace_h_s() < 1.0 else "1 s = %d h" % roundi(pace_h_s())

func people_feel() -> float:
	return stay.people_feel()
