class_name WfDroneWay
extends RefCounted
## The drone's flight along the package's clear way between the handrail and the Bow Shield fixture (`brow_inspection`,
## src/wayfarer/eva_ops.py). It joins and leaves that way where a straight flight is free, and flies any long straight stretch the same
## way. Every move is thrust through the drone's own control.

const LONG_M := 8.0
const OWN_CONTROL_FROM_M := 2.5
const BODY_SPHERES_M := [0.55, 0.35]
const JOIN_EVERY_M := 4.0
const REPLAN_EVERY_S := 1.0
const GOAL_MOVED_M := 1.5
const HAZARD_SAMPLE_M := 3.0
const TRACK_TIME_S := 3.0
const TRACK_SPEED_MAX_M_S := 0.25
const STRAIGHT_ON_RAD := 0.15

var ops
var ctl: WfEvaControl
var cruise_m_s := 1.0
var corner_m_s := 0.35
var path: Array = []
var leg := 1
var _joints: Array = []
var _planned_goal := Vector3.INF
var _wait_s := 0.0

func _init(o, c: WfEvaControl) -> void:
	ops = o
	ctl = c
	var site: Dictionary = ops.pkg.get("brow_inspection", {})
	cruise_m_s = float(site.get("cruise_m_s", ctl.g["autopilot_speed_m_s"]))
	corner_m_s = float(site.get("corner_m_s", cruise_m_s))
	var way: Array = site.get("way", []).map(func(p): return WfEvaPkg.v(p))
	for i in way.size() - 1:
		var pieces := maxi(1, ceili((way[i] as Vector3).distance_to(way[i + 1]) / JOIN_EVERY_M))
		for k in pieces:
			_joints.append({"p": (way[i] as Vector3).lerp(way[i + 1], float(k) / pieces), "bend": k == 0})
	if not way.is_empty():
		_joints.append({"p": way[-1], "bend": true})

func clear() -> void:
	path = []
	_planned_goal = Vector3.INF
	_wait_s = 0.0

func flying() -> bool:
	return not path.is_empty()

func left_m() -> float:
	if path.is_empty():
		return 0.0
	var d: float = ops.drone.global_position.distance_to(path[leg])
	for i in range(leg, path.size() - 1):
		d += (path[i] as Vector3).distance_to(path[i + 1])
	return d

## One step toward the goal; false when the goal is near and free, or no clear way is known: then the drone's direct flight takes over.
func step(goal: Vector3, dt: float, speed_limit_m_s: float) -> bool:
	_wait_s = maxf(0.0, _wait_s - dt)
	var here: Vector3 = ops.drone.global_position
	if flying() and goal.distance_to(_planned_goal) > GOAL_MOVED_M:
		clear()
	if not flying():
		if _wait_s > 0.0 or here.distance_to(goal) < OWN_CONTROL_FROM_M:
			return false
		_wait_s = REPLAN_EVERY_S
		if here.distance_to(goal) < LONG_M and _free(here, goal):
			return false
		path = _plan(here, goal)
		leg = 1
		_planned_goal = goal
	if not flying() or (leg == path.size() - 1 and here.distance_to(goal) < OWN_CONTROL_FROM_M):
		clear()
		_wait_s = REPLAN_EVERY_S
		return false
	_fly(here, speed_limit_m_s)
	return true

func _fly(here: Vector3, speed_limit_m_s: float) -> void:
	var body: WfEvaBody = ops.drone
	var along := ((path[leg] as Vector3) - (path[leg - 1] as Vector3)).normalized()
	var to_go := ((path[leg] as Vector3) - here).dot(along)
	if leg < path.size() - 1 and to_go < 0.1 + body.linear_velocity.length():
		leg += 1
		along = ((path[leg] as Vector3) - (path[leg - 1] as Vector3)).normalized()
		to_go = ((path[leg] as Vector3) - here).dot(along)
	var off_line := (path[leg] as Vector3) - here - along * to_go
	var correction := (off_line / TRACK_TIME_S).limit_length(TRACK_SPEED_MAX_M_S)
	ctl.track(along * _speed_m_s(maxf(to_go, 0.0), speed_limit_m_s) + correction, along, ops.world.rail_up)

func _speed_m_s(to_go: float, speed_limit_m_s: float) -> float:
	var brake := ctl.braking_m_s2()
	var v := 0.0
	for i in range(path.size() - 2, leg - 1, -1):
		v = minf(_corner_speed_m_s(i), sqrt(v * v + 2.0 * brake * (path[i] as Vector3).distance_to(path[i + 1])))
	return minf(minf(cruise_m_s, speed_limit_m_s), sqrt(v * v + 2.0 * brake * to_go))

func _corner_speed_m_s(i: int) -> float:
	var turn := ((path[i] as Vector3) - (path[i - 1] as Vector3)).angle_to((path[i + 1] as Vector3) - (path[i] as Vector3))
	return cruise_m_s if turn < STRAIGHT_ON_RAD else corner_m_s

func _plan(from: Vector3, goal: Vector3) -> Array:
	if _free(from, goal):
		return [from, goal]
	var enter := _nearest_free(from)
	var leave := _nearest_free(goal)
	if enter < 0 or leave < 0:
		return []
	var between := range(enter, leave + 1) if enter <= leave else range(enter, leave - 1, -1)
	var points := [from]
	for i in between:
		if i == enter or i == leave or _joints[i]["bend"]:
			points.append(_joints[i]["p"])
	points.append(goal)
	return points

func _nearest_free(p: Vector3) -> int:
	var order := range(_joints.size())
	order.sort_custom(func(a, b): return p.distance_squared_to(_joints[a]["p"]) < p.distance_squared_to(_joints[b]["p"]))
	for i in order:
		if _free(p, _joints[i]["p"]):
			return i
	return -1

func _free(a: Vector3, b: Vector3) -> bool:
	if a.distance_to(b) < 0.05:
		return true
	if not ops.ray(a, b).is_empty():
		return false
	var samples := ceili(a.distance_to(b) / HAZARD_SAMPLE_M)
	for i in range(1, samples + 1):
		if ops.world.hazard_at(a.lerp(b, float(i) / samples), 0.0, false).get("inside", false):
			return false
	return BODY_SPHERES_M.any(func(radius): return _sweep_is_free(a, b, radius))

func _sweep_is_free(a: Vector3, b: Vector3, radius: float) -> bool:
	var sphere := SphereShape3D.new()
	sphere.radius = radius
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = sphere
	query.transform = Transform3D(Basis.IDENTITY, a)
	query.motion = b - a
	query.collision_mask = WfEvaWorld.LAYER_WORLD
	var space: PhysicsDirectSpaceState3D = ops.get_world_3d().direct_space_state
	return space.cast_motion(query)[0] >= 1.0 and space.intersect_shape(query, 1).is_empty()
