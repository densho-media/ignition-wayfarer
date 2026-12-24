class_name WfHelmLookoutCheck
extends RefCounted
## HELM-001 and LOOK-001 (-- --check-helm): from the trunk into the helm room and back, and from ring A's corridor into the lookout bay and out
## of it, with the walk's own controls. Prints one WF_GODOT_HELM line and quits.

const LEG_S := 40.0

var h: WfExcursion
var fails: Array = []
var notes := {}

func run(host: WfExcursion) -> void:
	h = host
	await _ticks(20)
	await _helm()
	await _lookout()
	print("WF_GODOT_HELM " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	h.get_tree().quit(0 if fails.is_empty() else 1)

func _ticks(n: int) -> void:
	for i in n:
		await h.get_tree().physics_frame

func _until(done: Callable, seconds: float) -> bool:
	for i in int(seconds * Engine.physics_ticks_per_second):
		if done.call():
			return true
		await h.get_tree().physics_frame
	return done.call()

func _helm() -> void:
	var visit := h.helm_visit
	var board: WfLine = h.lines["BOARD"]
	h.enter_line("BOARD", float(board.marks["HELM"]) + 0.8)
	if h.use_label() != "Use · into the helm room" or h.use() != "branch HELM":
		fails.append("the helm hatch cannot be used from the trunk: '%s'" % h.use_label())
		return
	if not await _until(visit.on_the_way, LEG_S):
		fails.append("the body did not turn into the helm hatch")
		return
	h.max_jump = 0.0
	h.cmd_override = 1.0
	if not await _until(visit.seated, LEG_S):
		fails.append("the seat is not reached: s %.2f of %.2f" % [h.ls, h.line.length()])
	h.cmd_override = 0.0
	await _ticks(10)
	var eye := h.actor.global_position + h.actor.ladder_up * 0.2
	notes["eye_off_seat_m"] = snappedf(eye.distance_to(WfLine.g(h.stages["helm"]["eye_m"])), 0.001)
	if notes["eye_off_seat_m"] > 0.08:
		fails.append("the eye ends %.2f m from the helm seat's" % notes["eye_off_seat_m"])
	if h.where() != "helm" or h.use_label() != "Use · fly the ship":
		fails.append("seated at the helm: '%s', '%s'" % [h.where(), h.use_label()])
	h.cmd_override = -1.0
	if not await _until(func(): return h.line.id == "BOARD", LEG_S):
		fails.append("the way back to the trunk ends at s %.2f" % h.ls)
	h.cmd_override = 0.0
	notes["helm_jump_m"] = snappedf(h.max_jump, 0.001)
	if h.max_jump > 0.08:
		fails.append("the body jumped %.2f m on the way: %s" % [h.max_jump, h.max_jump_at])
	await _until(func(): return not visit.hatch_open(), 6.0)
	if visit.hatch_open():
		fails.append("the helm hatch stays open behind the visitor")
	h.cmd_override = INF

func _walk_to(target: Vector3, within: float) -> bool:
	var arrived := func():
		var d := target - h.actor.global_position
		d -= h.actor.up_now * d.dot(h.actor.up_now)
		h.walk_override = d.normalized()
		return d.length() < within
	var ok := await _until(arrived, LEG_S)
	h.walk_override = Vector3.INF
	return ok

func _lookout() -> void:
	var circuit: Dictionary = h.stages["circuit"]["RING_A"]
	var runs: Array = circuit["segments"].filter(func(q): return q["kind"] == "corridor")
	var narrow: float = runs.map(func(q): return float(q["u_m"][1])).min()
	var bay: Dictionary = runs.filter(func(q): return float(q["u_m"][1]) > narrow + 0.5)[0]
	var at := func(u: float, t: float) -> Vector3:
		var a := t + float(circuit["phase_rad"])
		var r := float(circuit["floor_radius_m"]) - 0.9
		return Vector3(float(circuit["centre_x_m"]) + u, r * sin(a), -r * cos(a))
	var t0: float = bay["t_rad"][0]
	var t1: float = bay["t_rad"][1]
	var lane := (float(bay["u_m"][0]) + narrow) * 0.5
	var line: WfLine = h.lines["ACCESS_A"]
	h.enter_line("ACCESS_A", line.length())
	h.enter_walk("RING_A")
	h.actor.global_position = at.call(lane, t0 - 0.05)
	await _ticks(30)
	if not await _walk_to(at.call(lane, (t0 + t1) * 0.5), 0.25):
		fails.append("the corridor beside the lookout is blocked at %s" % str(h.actor.global_position))
	if not await _walk_to(at.call(narrow + 0.12, (t0 + t1) * 0.5), 0.2):
		fails.append("the floor under the skylight cannot be stood on")
	h.walk_override = Vector3(1, 0, 0)
	await _ticks(120)
	h.walk_override = Vector3.INF
	notes["against_the_recliners_u_m"] = snappedf(h.actor.global_position.x - float(circuit["centre_x_m"]), 0.01)
	if notes["against_the_recliners_u_m"] > float(bay["u_m"][1]):
		fails.append("the visitor walked through the lookout's wall")
	if not await _walk_to(at.call(lane, t1 + 0.05), 0.3):
		fails.append("the corridor beyond the lookout is not reached")
