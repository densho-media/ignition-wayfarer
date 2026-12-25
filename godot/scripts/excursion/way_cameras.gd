class_name WfWayCameras
extends RefCounted
## The third-person views on the way between the trunk and a ring, and the view while the rings start or stop (docs/LOCOMOTION.md "Camera").
## Display only, PROTOTYPE distances.

const SIDE_VIEW_FROM_M := 5.0
const SIDE_CUT_BEFORE_BODY_M := 0.5
const DRUM_VIEW_FROM_M := 5.6
const DRUM_CUT_FROM_MIDDLE_M := 0.45
const HEIGHT_OF_VIEW_DEG := 46.0
const BEFORE_THE_GATE_M := 0.9
const PAST_THE_BENDS_M := 1.2
const KEEP_VIEW_M := 0.4
const BESIDE_THE_PATH_M := 0.25
const BACK_ON_THE_PATH_M := 0.12
const OUT_OF_THE_DRUM_M := 2.5
const ROLL_CATCHES_UP_PER_S := 2.0
const LOOK_ROUND_RAD := 0.6
const LOOK_REST_S := 1.2
const LOOK_RETURNS_PER_S := 2.5
const DOCK_VIEW_OUT_M := 60.0
const DOCK_VIEW_ACROSS_M := -30.0
const DOCK_VIEW_ALONG_M := -45.0
const DOCK_LOOK_OUT_M := 18.0
const DOCK_LOOK_ALONG_M := -10.0
const DOCK_VIEW_DRIFT_RAD_S := 0.006
const DOCK_VIEW_FITS_ASPECT := 0.7
const TAKES_A_STEP := 0.3

var host: WfExcursion
var on_the_way := false
var along_the_axis := false
var _axis_roll := 0.0
var _looked := Vector2.ZERO
var _look_rest_s := INF
var _outside_for_s := -1.0
var _stays_inside := false

func _init(of: WfExcursion) -> void:
	host = of

func turn(by: Vector2) -> void:
	_looked = (_looked - by).clamp(Vector2(-LOOK_ROUND_RAD, -LOOK_ROUND_RAD), Vector2(LOOK_ROUND_RAD, LOOK_ROUND_RAD))
	_look_rest_s = 0.0

func step(dt: float) -> void:
	var was := on_the_way
	on_the_way = _is_on_the_way()
	if not on_the_way:
		along_the_axis = false
		return
	if not was:
		_looked = Vector2.ZERO
	_look_rest_s += dt
	if _look_rest_s > LOOK_REST_S:
		_looked *= exp(-dt * LOOK_RETURNS_PER_S)
	_step_axis_view(dt)

func _is_on_the_way() -> bool:
	if host.move != "LINE" or host.line.zone == "SHIP" or not host.view_out:
		return false
	var kept := KEEP_VIEW_M if on_the_way else 0.0
	var marks: Dictionary = host.line.marks
	return host.ls > float(marks["port"]) - BEFORE_THE_GATE_M - kept and host.ls < float(marks["run"]) + PAST_THE_BENDS_M + kept

func _ring() -> int:
	return WfFrames.ring_index(host.line.zone)

func _hold_s() -> float:
	return float(host.line.marks["hold"])

func _toward_ring() -> Vector3:
	var way: Vector3 = host.line.p[-1] - host.line.p[0]
	return (way - Vector3.RIGHT * way.x).normalized()

func _step_axis_view(dt: float) -> void:
	var beside := absf(host.actor.global_position.dot(_toward_ring().cross(Vector3.RIGHT)))
	var was := along_the_axis
	along_the_axis = beside > (BACK_ON_THE_PATH_M if was else BESIDE_THE_PATH_M) and host.ls < _hold_s() + OUT_OF_THE_DRUM_M
	if not along_the_axis:
		return
	var ring: Dictionary = host.frames[host.ring_ids[_ring()]]
	var drum: Dictionary = host.drum[_ring()]
	var turns_with_ring: bool = drum["mode"] == "SYNCED" or drum["mode"] == "OPENING" and drum["to"] == "RING" \
		or drum["mode"] in ["CLOSING", "WAIT"] and drum["to"] == "STATIONARY"
	var wanted: float = ring["angle"] if turns_with_ring else 0.0
	if not was:
		_axis_roll = wanted
		return
	if turns_with_ring:
		_axis_roll += float(ring["rate"]) * host.ctl.spin_frac * dt
	_axis_roll += wrapf(wanted - _axis_roll, -PI, PI) * (1.0 - exp(-dt * ROLL_CATCHES_UP_PER_S))

## The camera in the vehicle's index pose: {place, near_m, fov_deg}, for the view root riding `frame`.
func view(frame: Dictionary) -> Dictionary:
	var up := -_toward_ring()
	var fov := host.field_of_view_now if host._upright() else HEIGHT_OF_VIEW_DEG
	if along_the_axis:
		var drum_middle := Vector3.RIGHT * (host.line.at(_hold_s())[0] as Vector3).x
		var place := _looking_round(drum_middle, DRUM_VIEW_FROM_M, Vector3.LEFT, up)
		var relative_roll := Basis(Vector3.RIGHT, _axis_roll - float(frame["angle"]))
		return {"place": Transform3D(relative_roll, Vector3.ZERO) * place, "near_m": DRUM_VIEW_FROM_M - DRUM_CUT_FROM_MIDDLE_M, "fov_deg": fov}
	var across := Vector3.RIGHT.cross(up)
	var place := _looking_round(host.actor.global_position, SIDE_VIEW_FROM_M, across, up)
	return {"place": place, "near_m": SIDE_VIEW_FROM_M - SIDE_CUT_BEFORE_BODY_M, "fov_deg": fov}

func _looking_round(at: Vector3, from_m: float, ahead: Vector3, up: Vector3) -> Transform3D:
	var turned := Basis.looking_at(ahead, up) * Basis.from_euler(Vector3(_looked.y, _looked.x, 0))
	return Transform3D(turned, at + turned.z * from_m)

## The outside view while the station leaves or returns and the rings start or stop; the first step the visitor takes brings them back inside.
func step_outside_view(dt: float) -> void:
	var changing := host.ctl.busy() or host.station_offset != host.station_target
	if not changing:
		_outside_for_s = -1.0
		_stays_inside = false
		return
	if host.move_input().length() > TAKES_A_STEP or host.move != "LINE" or host.line.zone != "SHIP":
		_stays_inside = true
	_outside_for_s = -1.0 if _stays_inside else maxf(_outside_for_s, 0.0) + dt

func remote_camera() -> Dictionary:
	if _outside_for_s < 0.0:
		return {}
	var axis: Dictionary = host.stages["boarding"]["axis"]
	var dock := WfLine.g(axis["origin_m"])
	var out := WfLine.g(axis["radial"]).normalized()
	var across := WfLine.g(axis["tangent"]).normalized()
	var target := dock + out * DOCK_LOOK_OUT_M + Vector3.RIGHT * DOCK_LOOK_ALONG_M
	var eye := dock + out * DOCK_VIEW_OUT_M + across * DOCK_VIEW_ACROSS_M + Vector3.RIGHT * DOCK_VIEW_ALONG_M
	var further := maxf(1.0, DOCK_VIEW_FITS_ASPECT / host.get_viewport().get_visible_rect().size.aspect())
	var from_target := ((eye - target) * further).rotated(Vector3.RIGHT, _outside_for_s * DOCK_VIEW_DRIFT_RAD_S)
	return {"eye": WfLine.vehicle(target + from_target), "target": WfLine.vehicle(target), "fov_deg": HEIGHT_OF_VIEW_DEG}
