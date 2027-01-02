class_name WfStormInside
extends Node3D
## The storm practice in the walk: the refuge's door, drawn where #455 has it (src/wayfarer/spine_ways.py), the visitor's hand on it, and the
## crew on their way to the same place. The door turns only while nobody floats in its swing.

const DOOR_TAKES_S := 2.5
const BODY_CLEAR_OF_THE_LEAF_M := 0.35
const LEAF_COLOUR := Color(0.72, 0.70, 0.66)
const RIM_COLOUR := Color(1.0, 0.74, 0.30)

static var present: WfStormInside = null

var host: WfExcursion
var crew: WfStormCrew
var _hinge := Node3D.new()
var _open_share := 1.0
var _shut_in_m := []
var _was_shown_the_way := false

static func of(host_: WfExcursion) -> WfStormInside:
	return WfStormInside.new(host_) if WfStormPractice.on() else null

func _init(p_host: WfExcursion) -> void:
	host = p_host
	name = "StormPractice"
	crew = WfStormCrew.new(host)
	add_child(crew)
	_hang_the_door()

func _enter_tree() -> void:
	present = self

func _exit_tree() -> void:
	if present == self:
		present = null

func _ready() -> void:
	visible = WfStormPractice.under_way()
	if WfStormPractice.under_way():
		host._add_the_pointer.call_deferred()

static func door_stands_shut() -> bool:
	return present == null or present._open_share <= 0.0

static func zone_now() -> String:
	return present.host.map_goal.zone_here()

static func place_now() -> String:
	var at := present.host.where()
	if at in ["refuge", "helm"]:
		return at
	return "ring" if at.begins_with("ring") else "spine"

func _hang_the_door() -> void:
	var door: Dictionary = WfStormPractice.package()["door"]
	_hinge.position = WfLine.g(door["hinge_m"])
	add_child(_hinge)
	var seat := WfLine.g(door["seat_m"])
	var back := WfLine.g(door["back_m"])
	var outward := (back - seat).normalized()
	var upright := Basis(Vector3.RIGHT, outward, Vector3.RIGHT.cross(outward))
	for part in [[float(door["radius_m"]), seat.distance_to(back), LEAF_COLOUR, 0.0], [float(door["radius_m"]) * 0.32, 0.03, RIM_COLOUR, 0.04]]:
		var disc := CylinderMesh.new()
		disc.top_radius = part[0]
		disc.bottom_radius = part[0]
		disc.height = part[1]
		var look := StandardMaterial3D.new()
		look.albedo_color = part[2]
		look.metallic = 0.3
		look.roughness = 0.55
		disc.material = look
		var shown := MeshInstance3D.new()
		shown.mesh = disc
		shown.transform = Transform3D(upright, (seat + back) * 0.5 + outward * part[3] - _hinge.position)
		_hinge.add_child(shown)
	_turn_the_door()

func _turn_the_door() -> void:
	_hinge.basis = Basis(Vector3.RIGHT, float(WfStormPractice.package()["door"]["opens_rad"]) * smoothstep(0.0, 1.0, _open_share))

func _physics_process(dt: float) -> void:
	if not WfStormPractice.under_way():
		return
	var wanted := 0.0 if WfStormPractice.beat() in [WfStormPractice.SHELTERED, WfStormPractice.OVER] else 1.0
	if _open_share == 1.0 and wanted == 0.0:
		host.draw_the_eye_to(WfLine.g(WfStormPractice.package()["door"]["seat_m"]))
	if _open_share != wanted:
		_open_share = move_toward(_open_share, wanted, dt / DOOR_TAKES_S)
		_turn_the_door()
	if WfStormPractice.beat() == WfStormPractice.ON_THE_WAY and not _was_shown_the_way:
		_show_the_way()
	crew.step(dt)

func _show_the_way() -> void:
	var waypoint: Dictionary = host.map_goal.waypoint()
	if host.move == "LINE" and host.line.id == WfHelmVisit.LINE_ID:
		_was_shown_the_way = true
		host.draw_the_eye_to(host.line.at(0.0)[0])
	elif not waypoint.is_empty():
		_was_shown_the_way = true
		host.draw_the_eye_to(host.map_goal.waypoint_world(waypoint))

# ---- what the visitor does ---------------------------------------------------------------------------------------------------------------------

func _in_the_refuge() -> bool:
	return WfStormPractice.under_way() and host.refuge_store.in_a_room() and host.refuge_store.place() == "refuge"

func use_label() -> String:
	return "Use · shut the door" if _can_shut() else ""

func use() -> String:
	WfStormPages.open.call_deferred(WfInput.touch, WfStormPages.KEEP)
	return "shut the door"

func step_text() -> String:
	if not _in_the_refuge():
		return ""
	if WfStormPractice.beat() != WfStormPractice.ON_THE_WAY:
		return "The door is shut."
	return "Press %s: shut the door." % host.key("exc.use") if _can_shut() else "Hold %s: pull yourself in, clear of the door." % host.key("player.move_forward")

func _can_shut() -> bool:
	return _in_the_refuge() and WfStormPractice.beat() == WfStormPractice.ON_THE_WAY and host.ls > _room_behind_the_door()[0] and host.ls < _room_behind_the_door()[1]

func holds_the_visitor() -> bool:
	return _in_the_refuge() and _open_share < 1.0

func free_stretch() -> Array:
	return _room_behind_the_door()

## The stretch of the way round the refuge that the turning leaf does not sweep.
func _room_behind_the_door() -> Array:
	if _shut_in_m.is_empty():
		var way: WfRefugeStoreWay = host.lines[WfStormPractice.REFUGE]
		var sweeps_m := 2.0 * float(WfStormPractice.package()["door"]["radius_m"]) + BODY_CLEAR_OF_THE_LEAF_M
		var clear := range(way.s.size()).filter(func(i):
			var aside: Vector3 = way.p[i] - _hinge.position
			return way.phase[i] == "room" and Vector2(aside.y, aside.z).length() > sweeps_m)
		_shut_in_m = [way.s[clear[0]], way.s[clear[-1]]]
	return _shut_in_m
