class_name WfDeckEngineer
extends Node3D
## The systems engineer on ring A's deck (docs/CHARACTERS.md): stands where asked, walks round the ring through its doors and keeps an eye on
## the visitor. Rides the ring's node, so spin and door positions are the walk's own. Nobody collides with the engineer.

const WALK_M_S := 1.18                 # PROTOTYPE: the walk clip's own pace
const BRISK_M_S := 1.55
const TURN_RATE_S := 6.0
const LANE_AFTER_M := 0.7
const DOOR_OPENS_FROM_M := 1.5
const DOOR_CLEARED := 0.98
const WAITS_BEHIND_M := 6.0
const WAITS_AT_MOST_S := 8.0
const NEAR_VISITOR_M := 7.0
const VISITOR_EYES_M := 0.62

var host: WfExcursion
var figure := WfCrewFigure.new()
var regard := Node3D.new()             # the visitor's eyes
var pivot: Node3D
var rest: Vector3
var centre: Vector3
var floor_m := 0.0                     # the largest radius of the deck: metres round the ring are counted on it
var deck_line: Array[Vector2] = []      # the walking circuit across the ship, round once: the decks are flat, so their radius changes
var lane_x := 0.0
var deck := Vector2.ZERO               # x along the ship, metres round the floor
var heading := Vector3.FORWARD
var path: Array[Vector2] = []
var arrives_facing := Vector3.ZERO
var escorting := false
var waited_s := 0.0
var walking := false

func setup(of: WfExcursion, records: Dictionary, dir: String) -> bool:
	host = of
	var frame: Dictionary = host.frames[host.ring_ids[0]]
	pivot = frame["node"]
	rest = frame["rest"]
	var circuit: Dictionary = host.stages["circuit"]["RING_A"]
	centre = Vector3(float(circuit["centre_x_m"]), 0.0, 0.0)
	floor_m = float(circuit["floor_radius_m"])
	lane_x = float(circuit["circuit_m"][0][0])
	for q in circuit["circuit_m"]:
		var on_it := WfLine.g(q)
		deck_line.append(Vector2(on_it.y, on_it.z))
	pivot.add_child(self)
	pivot.add_child(regard)
	add_child(figure)
	if not figure.setup("engineer", records, dir, "mobile"):
		queue_free()
		return false
	WfSeeThrough.fade_figure_near_camera(figure)
	figure.stand(pivot)
	figure.interests([regard])
	return true

# Deck coordinates ----------------------------------------------------------------------------------------------------------------------

func on_deck(at: Vector3) -> Vector2:
	return Vector2(at.x, atan2(at.y, -at.z) * floor_m)

func place_of(d: Vector2, height_m := 0.0) -> Vector3:
	var a := d.y / floor_m
	var out := Vector2(sin(a), -cos(a))
	var at := out * (deck_radius_m(out) - height_m)
	return Vector3(d.x, at.x, at.y)

## From the axis to the deck along a direction across the ship.
func deck_radius_m(out: Vector2) -> float:
	for i in deck_line.size():
		var met = Geometry2D.segment_intersects_segment(Vector2.ZERO, out * floor_m * 1.1, deck_line[i], deck_line[(i + 1) % deck_line.size()])
		if met != null:
			return (met as Vector2).length()
	return floor_m

func height_above_deck_m(at: Vector3) -> float:
	var across := Vector2(at.y, at.z)
	return deck_radius_m(across.normalized()) - across.length()

func up_at(at: Vector3) -> Vector3:
	return -Vector3(0.0, at.y, at.z).normalized()

func spinward_at(at: Vector3) -> Vector3:
	return Vector3.RIGHT.cross(-up_at(at))

func round_the_ring(from: float, to: float) -> float:
	return wrapf(to - from, -PI * floor_m, PI * floor_m)

func apart_m(at: Vector3) -> float:
	return between_m(at, here())

func between_m(a: Vector3, b: Vector3) -> float:
	var p := on_deck(a)
	var q := on_deck(b)
	return Vector2(p.x - q.x, round_the_ring(p.y, q.y)).length()

func here() -> Vector3:
	return place_of(deck)

## A place of the index pose in the world, where the hands and eyes work.
func in_world(at: Vector3) -> Vector3:
	return pivot.global_transform * (at - rest)

## A standing place of the document: {at, faces}.
static func stand_in(places: Dictionary, which: String) -> Dictionary:
	var place: Dictionary = places["stands"][which]
	return {"at": WfLine.g(place["floor_m"]), "faces": WfLine.g(place["faces"])}

# Standing and walking ------------------------------------------------------------------------------------------------------------------

func stand_at(at: Vector3, facing: Vector3) -> void:
	path.clear()
	deck = on_deck(at)
	heading = facing
	_pose()
	_stand()

func walk_to(at: Vector3, facing: Vector3, with_visitor: bool) -> void:
	var to := on_deck(at)
	var way := round_the_ring(deck.y, to.y)
	arrives_facing = facing
	escorting = with_visitor
	waited_s = 0.0
	path.clear()
	if absf(way) > 2.0 * LANE_AFTER_M:
		path.append(Vector2(lane_x, deck.y + signf(way) * LANE_AFTER_M))
		path.append(Vector2(lane_x, deck.y + way - signf(way) * LANE_AFTER_M))
	path.append(Vector2(to.x, deck.y + way))
	for side in ["l", "r"]:
		figure.release(side)

func arrived() -> bool:
	return path.is_empty()

func _stand() -> void:
	walking = false
	figure.stand(pivot)

func step(dt: float) -> void:
	var up := up_at(host.actor.global_position)
	regard.position = host.actor.global_position + up * VISITOR_EYES_M - rest
	if path.is_empty():
		if walking:
			_stand()
		_turn(arrives_facing if arrives_facing != Vector3.ZERO else heading, dt)
	else:
		_walk(dt)
	_pose()

func visitor_near() -> bool:
	return host.move == "WALK" and host.walk_zone == "RING_A" and apart_m(host.actor.global_position) < NEAR_VISITOR_M

func _walk(dt: float) -> void:
	var next := path[0]
	var way := next - deck
	var held := _door_ahead_shut(signf(path[-1].y - deck.y)) or _waits_for_the_visitor(dt)
	if held:
		if walking:
			_stand()
		return
	var pace := BRISK_M_S if escorting and _visitor_ahead() else WALK_M_S
	if not walking:
		walking = true
		figure.rig.stand_on(null, false)
	figure.rig.play("walk", figure.rig.rate_for("walk", pace), 0.3)
	var stride := pace * dt
	if way.length() <= stride:
		deck = next
		path.pop_front()
	else:
		deck += way.normalized() * stride
	if way.length() > 1e-3:
		_turn(Vector3.RIGHT * way.x + spinward_at(here()) * way.y, dt)

func _door_ahead_shut(sense: float) -> bool:
	for id in host.circ_doors:
		var door: Dictionary = host.circ_doors[id]
		if door["ring"] != 0 or door["collider"] == null:
			continue
		var gap := round_the_ring(deck.y, on_deck((door["collider"] as Node3D).global_position).y) * sense
		if gap > 0.0 and gap < DOOR_OPENS_FROM_M:
			door["target"] = 1.0
			return float(door["value"]) < DOOR_CLEARED
	return false

func _visitor_gap_m() -> float:
	return round_the_ring(on_deck(host.actor.global_position).y, deck.y) * signf(path[-1].y - deck.y)

func _visitor_ahead() -> bool:
	return visitor_near() and _visitor_gap_m() < 1.0

func _waits_for_the_visitor(dt: float) -> bool:
	if not escorting or _visitor_gap_m() < WAITS_BEHIND_M or waited_s > WAITS_AT_MOST_S:
		return false
	waited_s += dt
	return true

func _turn(toward: Vector3, dt: float) -> void:
	var up := up_at(here())
	var flat := (toward - up * toward.dot(up)).normalized()
	var now := (heading - up * heading.dot(up)).normalized()
	var angle := now.signed_angle_to(flat, up)
	heading = now.rotated(up, angle * (1.0 - exp(-dt * TURN_RATE_S)))

func _pose() -> void:
	var up := up_at(here())
	var ahead := (heading - up * heading.dot(up)).normalized()
	transform = Transform3D(Basis(up.cross(ahead), up, ahead), here() - rest)
