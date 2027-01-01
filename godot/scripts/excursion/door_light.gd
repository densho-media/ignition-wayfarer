class_name WfDoorLight
extends OmniLight3D
## A light over the next door on the tour's way, or on the deck ahead while the door is far, so a corridor shows where it goes on. Display only, PROTOTYPE values.

const SEEN_FROM_M := 14.0
const AHEAD_M := 11.0
const ABOVE_ITS_MIDDLE_M := 0.8
const ON_THIS_SIDE_M := 0.7
const BRIGHT := 1.6

var _host: WfExcursion

func _init(host: WfExcursion) -> void:
	_host = host
	light_color = Color(1.0, 0.90, 0.72)
	omni_range = 3.2
	light_energy = 0.0
	host.world.add_child(self)

func step(dt: float) -> void:
	var door := _next_place()
	light_energy = move_toward(light_energy, BRIGHT if door != Vector3.INF else 0.0, dt * BRIGHT)
	visible = light_energy > 0.0
	if door != Vector3.INF:
		var up := _host.actor.up_now
		var back := (_host.actor.global_position - door).slide(up).normalized()
		global_position = door + up * ABOVE_ITS_MIDDLE_M + back * ON_THIS_SIDE_M

func _next_place() -> Vector3:
	var leader = _host.map_goal if _host.map_goal.leads() else _host.tour
	var towards: Dictionary = leader.waypoint() if _host.move == "WALK" else {}
	if towards.is_empty():
		return Vector3.INF
	var here := _host.actor.global_position
	var ahead := (leader.waypoint_world(towards) - here).slide(_host.actor.up_now)
	var nearest := Vector3.INF
	for id in _host.circ_doors:
		var door: Dictionary = _host.circ_doors[id]
		if door["collider"] == null or door["ring"] != WfFrames.ring_index(_host.walk_zone):
			continue
		var at := (door["collider"] as Node3D).global_position
		if (at - here).dot(ahead) > 0.0 and at.distance_to(here) < minf(SEEN_FROM_M, nearest.distance_to(here)):
			nearest = at
	return nearest if nearest != Vector3.INF else _ahead_on_the_deck(here, ahead)

func _ahead_on_the_deck(here: Vector3, ahead: Vector3) -> Vector3:
	if ahead.length() < AHEAD_M:
		return Vector3.INF
	var angle := AHEAD_M / Vector2(here.y, here.z).length()
	var onward := here.rotated(Vector3.RIGHT, angle)
	return onward if (onward - here).dot(ahead) > 0.0 else here.rotated(Vector3.RIGHT, -angle)
