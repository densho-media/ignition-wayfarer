class_name WfOpeningPicture
extends Control
## The flight round the ship begins with the whole ship in the picture and the astronaut marked on it, then the view moves in to them. A tap,
## a key or a click skips it. Display only: the simulation runs on.

const WHOLE_SHIP_S := 4.0
const MOVE_IN_S := 2.2
const SHIP_HALF_LENGTH_M := 205.0
const MIDDLE_UPRIGHT := Vector3(15.0, 0.0, 0.0)
const MIDDLE_SIDEWAYS := Vector3(48.0, 0.0, 0.0)
const ROOM_ROUND_THE_SHIP := 1.32
const FROM_THE_SIDE := 0.3            # of the way the picture looks along the ship, so its bow comes towards the visitor
const MARK_COLOR := Color(1.0, 0.78, 0.25)
const MARK_RADIUS_PX := 13.0
const WORDS := "You are here"

var _host: WfEvaOps
var _since_s := INF

func _init(host: WfEvaOps) -> void:
	_host = host
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	set_process_input(false)

func begin() -> void:
	_since_s = 0.0
	set_process_input(true)

func is_on() -> bool:
	return _since_s < WHOLE_SHIP_S + (0.0 if WfWebPage.reduced_motion() else MOVE_IN_S)

func shows_the_whole_ship() -> bool:
	return is_on() and _since_s < WHOLE_SHIP_S

func skip() -> void:
	_since_s = INF
	set_process_input(false)
	queue_redraw()

func _input(event: InputEvent) -> void:
	var pressed: bool = event is InputEventScreenTouch and event.pressed or event is InputEventMouseButton and event.pressed or event is InputEventKey and event.pressed
	if pressed and is_on():
		skip()
		get_viewport().set_input_as_handled()

## Puts the camera between the picture of the whole ship and the place it takes beside the astronaut.
func look(camera: Camera3D, dt: float) -> void:
	if not is_on():
		return
	_since_s += dt
	if not is_on():
		skip()
		return
	var near := camera.global_transform
	var far := _whole_ship(camera)
	var moved := smoothstep(0.0, 1.0, (_since_s - WHOLE_SHIP_S) / MOVE_IN_S)
	var astronaut := _host.suit.global_position
	var distance := pow(far.origin.distance_to(astronaut), 1.0 - moved) * pow(near.origin.distance_to(astronaut), moved)
	var direction := (far.origin - astronaut).normalized().slerp((near.origin - astronaut).normalized(), moved)
	var turned := far.basis.get_rotation_quaternion().slerp(near.basis.get_rotation_quaternion(), moved)
	camera.global_transform = Transform3D(Basis(turned), astronaut + direction * distance) if moved > 0.0 else far
	queue_redraw()

func _whole_ship(camera: Camera3D) -> Transform3D:
	var out := Vector3(0.0, _host.suit.global_position.y, _host.suit.global_position.z).normalized()
	var seen_from := (out + Vector3(FROM_THE_SIDE, 0.0, 0.0)).normalized()
	var picture := get_viewport().get_visible_rect().size
	var half_height := tan(deg_to_rad(camera.fov) * 0.5)
	var half_width := half_height * picture.x / maxf(picture.y, 1.0)
	var upright := picture.y > picture.x
	var distance := SHIP_HALF_LENGTH_M * ROOM_ROUND_THE_SHIP / (half_height if upright else half_width)
	var along := Vector3.RIGHT
	var middle := MIDDLE_UPRIGHT if upright else MIDDLE_SIDEWAYS
	var eye := middle + seen_from * distance
	return Transform3D(Basis.IDENTITY, eye).looking_at(middle, along if upright else out.cross(along).normalized())

func _draw() -> void:
	if not shows_the_whole_ship() or _host.cam.is_position_behind(_host.suit.global_position):
		return
	var at := _host.cam.unproject_position(_host.suit.global_position)
	var font := ThemeDB.fallback_font
	var width := font.get_string_size(WORDS, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x
	draw_arc(at, MARK_RADIUS_PX, 0.0, TAU, 32, MARK_COLOR, 3.0, true)
	var words := Vector2(clampf(at.x - width * 0.5, 8.0, size.x - width - 8.0), at.y - MARK_RADIUS_PX - 12.0)
	draw_string_outline(font, words, WORDS, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, 6, Color.BLACK)
	draw_string(font, words, WORDS, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, MARK_COLOR)
