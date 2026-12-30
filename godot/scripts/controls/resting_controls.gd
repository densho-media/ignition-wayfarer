extends Node
class_name WfRestingControls
## Buttons over the ship step back while nobody touches anything; any movement, touch or key brings them back (issue 84).

const REST_AFTER_S := 8.0
const FADE_S := 0.6
const TOUCH_TRACE := 0.45      # a thumb finds its button again without looking

static var opacity := 1.0

var still_s := 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS

func _input(_e: InputEvent) -> void:
	still_s = 0.0
	opacity = 1.0

func _process(dt: float) -> void:
	var controls: Node = get_parent()
	if Input.is_anything_pressed() or controls.overlay.is_modal() or controls.touch.is_modal() or controls.touch.state.get("asks", false) or controls.touch.state.get("waits_for_the_first_move", false):
		still_s = 0.0
	still_s += dt
	opacity = move_toward(opacity, 0.0 if still_s > REST_AFTER_S else 1.0, dt / FADE_S)
	controls.overlay.corner.modulate.a = opacity
	controls.touch.root.modulate.a = lerpf(TOUCH_TRACE, 1.0, opacity)
