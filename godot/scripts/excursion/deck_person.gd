class_name WfDeckPerson
extends Node3D
## A crew member on a ring's deck (docs/CHARACTERS.md): stands where asked, walks round the ring through its doors, works with the hands and
## keeps an eye on the visitor. Rides the ring's node, so spin and door positions are the walk's own. Nobody collides with them. The figure
## is made when they are first seen; without one the place is still known.

const WALK_M_S := 1.18                 # PROTOTYPE: the walk clip's own pace
const BRISK_M_S := 1.55
const TURN_RATE_S := 6.0
const LANE_AFTER_M := 0.7
const DOOR_OPENS_FROM_M := 2.4           # a door takes 1.5 s, so it is open when they get there
const DOOR_STOPS_AT_M := 0.7
const DOOR_CLEARED := 0.98
const DOOR_LEFT_BEHIND_M := 1.2
const VISITOR_PAST_THE_DOOR_M := 4.0
const WAITS_BEHIND_M := 6.0
const WAITS_AT_MOST_S := 8.0
const NEAR_VISITOR_M := 7.0
const VISITOR_EYES_M := 0.62
const GLANCES_FROM_M := 4.5
const WRENCH_PROUD_M := 0.05
const WRENCH_COLOR := Color(0.62, 0.64, 0.67)

var host: WfExcursion
var ring := 0
var figure: WfCrewFigure = null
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
var leaves_by: Array[Vector3] = []       # the floor places to pass before walking off, from a stand between the equipment
var walking := false
var hands_at := {"l": {}, "r": {}}       # the act of the duty each hand is at
var opened: Array = []
var _work := Node3D.new()                # what the eyes are on while working
var _wrench: Node3D = null
var _sitting := false
var _eyes_wander := false

func setup(of: WfExcursion, on_ring: int) -> void:
	host = of
	ring = on_ring
	var frame: Dictionary = host.frames[host.ring_ids[ring]]
	pivot = frame["node"]
	rest = frame["rest"]
	var circuit: Dictionary = host.stages["circuit"][zone()]
	centre = Vector3(float(circuit["centre_x_m"]), 0.0, 0.0)
	floor_m = float(circuit["floor_radius_m"])
	lane_x = float(circuit["circuit_m"][0][0])
	for q in circuit["circuit_m"]:
		var on_it := WfLine.g(q)
		deck_line.append(Vector2(on_it.y, on_it.z))
	pivot.add_child(self)
	pivot.add_child(regard)
	pivot.add_child(_work)

## The body in sight, dressed for the role ({"figure", "colour", "kit"}); false when its model is missing.
func embody(look: Dictionary, records: Dictionary, dir: String) -> bool:
	var body := WfCrewFigure.new()
	add_child(body)
	if not body.setup(look["figure"], records, dir, "mobile", look.get("kit", [])):
		body.queue_free()
		return false
	figure = body
	if look.has("colour"):
		WfCrewKit.recolour(figure, look["colour"])
	figure.stand(pivot)
	_let_the_eyes_wander(true)
	return true

func zone() -> String:
	return "RING_" + "AB"[ring]

func show_figure(seen: bool) -> void:
	if figure == null or figure.visible == seen:
		return
	figure.visible = seen
	figure.process_mode = Node.PROCESS_MODE_INHERIT if seen else Node.PROCESS_MODE_DISABLED
	if not seen:
		let_go()

func give_way_to_the_camera(eye: Vector3) -> void:
	if figure != null and figure.visible:
		figure.rig.visible = WfSeeThrough.stands_clear(figure, eye, figure.rig.visible)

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
	for place in leaves_by:
		path.append(on_deck(place))
		path[-1].y = deck.y + round_the_ring(deck.y, path[-1].y)
	leaves_by.clear()
	if absf(way) > 2.0 * LANE_AFTER_M:
		path.append(Vector2(lane_x, deck.y + signf(way) * LANE_AFTER_M))
		path.append(Vector2(lane_x, deck.y + way - signf(way) * LANE_AFTER_M))
	path.append(Vector2(to.x, deck.y + way))
	let_go()

## Walks to the last of these floor places by way of the others.
func walk_through(places: Array, facing: Vector3) -> void:
	walk_to(places[0], facing, false)
	for i in range(1, places.size()):
		var to := on_deck(places[i])
		to.y = path[-1].y + round_the_ring(path[-1].y, to.y)
		path.append(to)

## Where they are and where they are going on foot, for the page's store.
func on_foot() -> Dictionary:
	return {"deck": _pair(deck), "heading": _triple(heading), "path": path.map(_pair), "leaves_by": leaves_by.map(_triple),
		"arrives_facing": _triple(arrives_facing), "escorting": escorting}

func take_up(on_foot_then: Dictionary) -> void:
	deck = _from_pair(on_foot_then["deck"])
	heading = _from_triple(on_foot_then["heading"])
	path.assign(on_foot_then["path"].map(_from_pair))
	leaves_by.assign(on_foot_then["leaves_by"].map(_from_triple))
	arrives_facing = _from_triple(on_foot_then["arrives_facing"])
	escorting = on_foot_then["escorting"]
	_pose()

## Goes on along the way for the time nobody was there to see it; returns what is left of that time after arriving.
func walk_unseen(for_s: float) -> float:
	var left_m := for_s * WALK_M_S
	while not path.is_empty():
		var way := path[0] - deck
		if way.length() > left_m:
			deck += way.normalized() * left_m
			heading = Vector3.RIGHT * way.x + spinward_at(here()) * way.y
			_pose()
			return 0.0
		left_m -= way.length()
		deck = path.pop_front()
	if arrives_facing != Vector3.ZERO:
		heading = arrives_facing
	_pose()
	_stand()
	return left_m / WALK_M_S

static func _pair(v: Vector2) -> Array:
	return [v.x, v.y]

static func _from_pair(a: Array) -> Vector2:
	return Vector2(a[0], a[1])

static func _triple(v: Vector3) -> Array:
	return [v.x, v.y, v.z]

static func _from_triple(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])

func hands_at_work() -> bool:
	return not hands_at["l"].is_empty() or not hands_at["r"].is_empty()

func let_go() -> void:
	hands_at = {"l": {}, "r": {}}
	if _wrench != null:
		_wrench.visible = false
	if figure != null:
		figure.watch(null)
		for side in ["l", "r"]:
			figure.release(side)

func arrived() -> bool:
	return path.is_empty()

func _stand() -> void:
	walking = false
	_sitting = false
	if figure != null:
		figure.stand(pivot)

func _look_out_for_the_visitor() -> void:
	var up := up_at(host.actor.global_position)
	regard.position = host.actor.global_position + up * VISITOR_EYES_M - rest

func step(dt: float) -> void:
	_look_out_for_the_visitor()
	_let_the_eyes_wander(true)
	if path.is_empty():
		if walking:
			_stand()
		_turn(arrives_facing if arrives_facing != Vector3.ZERO else heading, dt)
	else:
		_walk(dt)
	_pose()

func visitor_near() -> bool:
	return host.move == "WALK" and host.walk_zone == zone() and apart_m(host.actor.global_position) < NEAR_VISITOR_M

func _walk(dt: float) -> void:
	var next := path[0]
	var way := next - deck
	var held := door_ahead_shut(path[-1].y - deck.y) or _waits_for_the_visitor(dt)
	if held:
		if walking:
			_stand()
		return
	var pace := BRISK_M_S if escorting and _visitor_ahead() else WALK_M_S
	_stride(pace)
	var stride := pace * dt
	if way.length() <= stride:
		deck = next
		path.pop_front()
	else:
		deck += way.normalized() * stride
	if way.length() > 1e-3:
		_turn(Vector3.RIGHT * way.x + spinward_at(here()) * way.y, dt)

func _stride(pace_m_s: float) -> void:
	if figure == null:
		return
	if not walking:
		walking = true
		_sitting = false
		figure.rig.stand_on(null, false)
	figure.rig.play("walk", figure.rig.rate_for("walk", pace_m_s), 0.3)

func _door_gap_m(door: Dictionary) -> float:
	return round_the_ring(deck.y, on_deck((door["collider"] as Node3D).global_position).y)

## Opens the next door on the way (metres round the ring still to go, signed) and says whether they have to stop for it.
func door_ahead_shut(way_m: float) -> bool:
	for id in host.circ_doors:
		var door: Dictionary = host.circ_doors[id]
		if door["ring"] != ring or door["collider"] == null:
			continue
		var gap := _door_gap_m(door) * signf(way_m)
		if gap > 0.0 and gap < minf(DOOR_OPENS_FROM_M, absf(way_m)):
			if float(door["target"]) < 1.0 and host.learning.holds_shut(id) == "":
				door["target"] = 1.0
				opened.append(id)
			return gap < DOOR_STOPS_AT_M and float(door["value"]) < DOOR_CLEARED
	return false

## Shuts the doors they opened, once they and the visitor are through.
func shut_doors_behind() -> void:
	for id in opened.duplicate():
		var door: Dictionary = host.circ_doors[id]
		var visitor_past: bool = host.move != "WALK" or host.walk_zone != zone() \
			or apart_from_visitor_m((door["collider"] as Node3D).global_position) > VISITOR_PAST_THE_DOOR_M
		if absf(_door_gap_m(door)) > DOOR_LEFT_BEHIND_M and visitor_past:
			door["target"] = 0.0
			opened.erase(id)

func apart_from_visitor_m(at: Vector3) -> float:
	return between_m(host.actor.global_position, at)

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
	if flat == Vector3.ZERO:
		return
	var now := (heading - up * heading.dot(up)).normalized()
	var angle := now.signed_angle_to(flat, up)
	heading = now.rotated(up, angle * (1.0 - exp(-dt * TURN_RATE_S)))

func _pose() -> void:
	var up := up_at(here())
	var ahead := (heading - up * heading.dot(up)).normalized()
	transform = Transform3D(Basis(up.cross(ahead), up, ahead), here() - rest)

# On the round ---------------------------------------------------------------------------------------------------------------------------

## Shows a moment of the round (WfCrewShift). `at_once` takes the place without turning into it, when they come into sight.
func follow_round(shift: WfCrewShift, now: WfCrewShift.Moment, dt: float, at_once: bool) -> void:
	_look_out_for_the_visitor()
	path.clear()
	deck = now.deck
	var duty: Dictionary = shift.duties[now.duty]
	var toward := WfLine.g(duty["faces"])
	if now.walking:
		toward = Vector3.RIGHT * now.ahead.x + spinward_at(here()) * now.ahead.y
		if hands_at_work():
			let_go()
		_stride(shift.pace_m_s)
	elif duty["sits"]:
		_sit(now, at_once)
	else:
		if walking or _sitting:
			_stand()
		_work_with_the_hands(duty, now)
	arrives_facing = toward
	if at_once:
		heading = toward
	_turn(toward, dt)
	_pose()
	_glance()

## Stopped for the visitor: hands off the work, facing them; whoever sits stays seated.
func attend(dt: float) -> void:
	_look_out_for_the_visitor()
	if hands_at_work():
		let_go()
	if walking:
		_stand()
	if not _sitting:
		_turn(host.actor.global_position - here(), dt)
		arrives_facing = heading
	_pose()
	_glance()

func _glance() -> void:
	if figure == null:
		return
	figure.watch(_work if hands_at_work() else (regard if apart_m(host.actor.global_position) < GLANCES_FROM_M and host.move == "WALK" else null))
	_let_the_eyes_wander(false)

func _let_the_eyes_wander(to_the_visitor: bool) -> void:
	if figure != null and _eyes_wander != to_the_visitor:
		_eyes_wander = to_the_visitor
		figure.interests([regard] if to_the_visitor else [])

func _sit(now: WfCrewShift.Moment, at_once: bool) -> void:
	if figure == null:
		return
	if hands_at_work():
		let_go()
	var rises_s := figure.rig.length("sit")
	if not _sitting:
		_stand()
		_sitting = true
		figure.rig.stand_on(pivot, true)
	figure.rig.play("sit", 1.0 if now.left_s > rises_s else -1.0, 0.3)
	if at_once and now.into_s > rises_s and now.left_s > rises_s:
		figure.rig.anim.seek(rises_s, true)

func _work_with_the_hands(duty: Dictionary, now: WfCrewShift.Moment) -> void:
	if figure == null:
		return
	for side in ["l", "r"]:
		var act := {}
		for a: Dictionary in duty["acts"]:
			if a["hand"] == side and now.into_s >= float(a["from_s"]) and now.into_s < float(a["to_s"]):
				act = a
		if act.is_empty() and not hands_at[side].is_empty():
			figure.release(side)
		elif not act.is_empty():
			act["now_s"] = now.into_s
			if not is_same(act, hands_at[side]):
				_put_the_hand_to(side, act)
		hands_at[side] = act
		if not act.is_empty():
			_work.position = contact_of(act).origin - rest
			if act.has("wrench_m"):
				_show_the_wrench(act, figure.hands.arrived(side))
	if _wrench != null and not hands_at_work():
		_wrench.visible = false

func _put_the_hand_to(side: String, act: Dictionary) -> void:
	figure.reach(side, func() -> Transform3D:
		var at := contact_of(act)
		return Transform3D(pivot.global_basis * at.basis, in_world(at.origin)),
		WfCrewMotion.Kind[act["kind"]] as WfCrewMotion.Kind, float(act["radius_m"]))

## Where a hand belongs at this moment of its act, in the index pose: the way the palm and fingers point and what they touch.
func contact_of(act: Dictionary) -> Transform3D:
	var fingers := WfLine.g(act["fingers"])
	var palm := WfLine.g(act["palm"])
	var basis := Basis(fingers.cross(palm), fingers, palm).orthonormalized()
	var at := WfLine.g(act["at_m"])
	var beat := sin(TAU * float(act.get("now_s", 0.0)) / float(act.get("every_s", 1.0)))
	if act.has("sweep_m"):
		at += WfLine.g(act["sweep_m"]) * beat
	if act.has("wrench_m"):
		var turn := _wrench_turn(act, beat)
		at += turn.y * float(act["wrench_m"]) - turn.z * WRENCH_PROUD_M
		basis = Basis(turn.z, deg_to_rad(float(act["swing_deg"]) * beat)) * basis
	return Transform3D(basis, at)

## The wrench on its fastener: +Y along the handle, +Z into the panel.
func _wrench_turn(act: Dictionary, beat: float) -> Basis:
	var into := arrives_facing.normalized()
	var up := up_at(WfLine.g(act["at_m"]))
	var side := 1.0 if act["hand"] == "r" else -1.0
	var along := up.cross(into).normalized().rotated(into, deg_to_rad(float(act["swing_deg"]) * beat)) * side
	return Basis(along.cross(into), along, into)

func _show_the_wrench(act: Dictionary, in_hand: bool) -> void:
	if _wrench == null:
		_wrench = WfCrewKit.wrench(float(act["wrench_m"]), WRENCH_PROUD_M, WRENCH_COLOR)
		pivot.add_child(_wrench)
	var beat := sin(TAU * float(act["now_s"]) / float(act["every_s"]))
	_wrench.transform = Transform3D(_wrench_turn(act, beat), WfLine.g(act["at_m"]) - rest)
	_wrench.visible = in_hand
