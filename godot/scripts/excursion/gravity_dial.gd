class_name WfGravityDial
extends Control
## The climb's gravity dial: the field measured on the body in a crew tube or a transfer drum, from the ring deck's value to 0 at the axis,
## and, once a climb has been made, the way to skip the next one. Display only.

signal skip_pressed

const SWEEP_DEG := 240.0
const SHOWN_RADIUS_STEP_M := 0.1
const INK := Color(0.95, 0.96, 0.97)
const TRACK := Color(1.0, 1.0, 1.0, 0.22)
const LOAD := Color(1.0, 0.78, 0.25)
const BACK := Color(0.05, 0.06, 0.07, 0.62)

var deck_g := 0.5
var g := 0.0
var radius_m := 0.0
var hint := ""

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE

## Weight follows the radius, so the value shown is the field at the radius shown beside it, not a few centimetres off it.
func show_field(now_g: float, full_g: float, from_axis_m: float, skip_hint: String) -> void:
	radius_m = snappedf(from_axis_m, SHOWN_RADIUS_STEP_M)
	g = now_g * radius_m / from_axis_m if from_axis_m > SHOWN_RADIUS_STEP_M else now_g
	deck_g = maxf(full_g, 0.01)
	hint = skip_hint
	mouse_filter = Control.MOUSE_FILTER_STOP if hint != "" else Control.MOUSE_FILTER_IGNORE
	queue_redraw()

func _gui_input(e: InputEvent) -> void:
	if hint != "" and e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		accept_event()
		skip_pressed.emit()

func _draw() -> void:
	var font := get_theme_default_font()
	var r := minf(size.x, size.y) * 0.36
	var c := Vector2(size.x * 0.5, r + 16.0)
	draw_rect(Rect2(Vector2.ZERO, size), BACK)
	var from := deg_to_rad(90.0 + (360.0 - SWEEP_DEG) * 0.5)
	var sweep := deg_to_rad(SWEEP_DEG)
	draw_arc(c, r, from, from + sweep, 48, TRACK, 7.0, true)
	var part := clampf(g / deck_g, 0.0, 1.0)
	if part > 0.005:
		draw_arc(c, r, from, from + sweep * part, 48, LOAD, 7.0, true)
	var needle := Vector2.from_angle(from + sweep * part)
	draw_line(c + needle * r * 0.62, c + needle * (r + 5.0), INK, 3.0, true)
	_centred(font, "%d %%" % roundi(g * 100.0), c.y + 7.0, 20)
	_centred(font, "of Earth weight", c.y + r * 0.72 + 8.0, 12)
	if hint != "":
		_centred(font, hint, size.y - 10.0, 13)

func _centred(font: Font, text: String, y: float, px: int) -> void:
	draw_string(font, Vector2(0.0, y), text, HORIZONTAL_ALIGNMENT_CENTER, size.x, px, INK)
