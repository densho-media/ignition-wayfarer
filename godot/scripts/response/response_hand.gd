class_name WfResponseHand
extends RefCounted
## Presses as a visitor's devices do: real key, mouse, gamepad and finger events.

const FINGER_BASE := {"left": Vector2(0.2, 0.62), "right": Vector2(0.72, 0.5), "look": Vector2(0.62, 0.42)}
const STICK_AXES := {"left": [JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y], "right": [JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y]}
const FINGER_KIND := {"left": "stick", "right": "rstick", "look": "look"}
const FINGER := 0

var complaints := []
var _viewport: Viewport
var _held: Array = []
var _pointer_px := Vector2.ZERO

func _init(viewport: Viewport) -> void:
	_viewport = viewport

static func key(action: String) -> Dictionary:
	return {"kind": "key", "action": action}

static func pad_button(action: String) -> Dictionary:
	return {"kind": "pad_button", "action": action}

static func pad_stick(side: String, toward: Vector2) -> Dictionary:
	return {"kind": "pad_stick", "side": side, "toward": toward}

static func thumb(side: String, toward: Vector2, push := 1.0) -> Dictionary:
	return {"kind": "thumb", "side": side, "toward": toward, "push": push}

static func finger_on(action: String) -> Dictionary:
	return {"kind": "finger_on", "action": action}

static func finger_drag(px_per_picture: Vector2) -> Dictionary:
	return {"kind": "finger_drag", "px_per_picture": px_per_picture}

static func mouse_drag(px_per_picture: Vector2) -> Dictionary:
	return {"kind": "mouse_drag", "px_per_picture": px_per_picture}

func press(controls: Array) -> void:
	_held = controls
	for control in controls:
		_send(control, true)

func release() -> void:
	for control in _held:
		_send(control, false)
	_held = []

func keep_moving() -> void:
	for control in _held:
		if control["kind"] == "mouse_drag":
			_move_the_mouse(control["px_per_picture"])
		elif control["kind"] == "finger_drag":
			_slide(control["px_per_picture"])

func _send(control: Dictionary, down: bool) -> void:
	match control["kind"]:
		"key", "pad_button":
			_press_bound(control["action"], "key" if control["kind"] == "key" else "joyb", down)
		"pad_stick":
			for along in 2:
				var event := InputEventJoypadMotion.new()
				event.axis = STICK_AXES[control["side"]][along]
				event.axis_value = control["toward"][along] if down else 0.0
				Input.parse_input_event(event)
		"thumb":
			_touch(_on_screen(FINGER_BASE[control["side"]]), down, FINGER_KIND[control["side"]])
			if down:
				_slide((control["toward"] as Vector2) * (WfInput.touch.STICK_R * lerpf(WfInput.touch.DEAD, 1.0, control["push"])))
		"finger_on":
			_touch(_middle_of_the_button(control["action"]) if down else _pointer_px, down, "button")
		"finger_drag":
			_touch(_on_screen(FINGER_BASE["look"]), down, "look")
			if down:
				_slide(control["px_per_picture"])
		"mouse_drag":
			var button := InputEventMouseButton.new()
			button.button_index = MOUSE_BUTTON_RIGHT
			button.pressed = down
			button.position = _on_screen(FINGER_BASE["look"])
			Input.parse_input_event(button)
			if down:
				_move_the_mouse(control["px_per_picture"])

func _press_bound(action: String, type: String, down: bool) -> void:
	for binding in WfInput.events_of(action):
		if binding["t"] == type:
			var event := WfInput.to_event(binding)
			event.set("pressed", down)
			if down and type == "key":
				event.set("shift_pressed", false)
			Input.parse_input_event(event)
			return
	complaints.append("%s has no %s" % [action, type])

func _on_screen(share: Vector2) -> Vector2:
	return share * _viewport.get_visible_rect().size

func _middle_of_the_button(action: String) -> Vector2:
	for button in WfInput.touch.buttons:
		if str(button["id"]) == action and (button["node"] as Control).is_visible_in_tree():
			return (button["node"] as Control).get_global_rect().get_center()
	complaints.append("no button %s on the screen" % action)
	return Vector2.ZERO

func _touch(at: Vector2, down: bool, lands_on: String) -> void:
	var event := InputEventScreenTouch.new()
	event.index = FINGER
	event.pressed = down
	event.position = _viewport.get_final_transform() * (at if down else _pointer_px)
	if down:
		_pointer_px = at
		var found: String = WfInput.touch._classify(at)
		if found != lands_on:
			complaints.append("the finger lands on %s, not on %s" % [found, lands_on])
	Input.parse_input_event(event)

func _slide(by_px: Vector2) -> void:
	_pointer_px += by_px
	var event := InputEventScreenDrag.new()
	event.index = FINGER
	event.position = _viewport.get_final_transform() * _pointer_px
	event.relative = by_px
	Input.parse_input_event(event)

func _move_the_mouse(by_px: Vector2) -> void:
	var event := InputEventMouseMotion.new()
	event.relative = by_px
	event.position = _on_screen(FINGER_BASE["look"])
	event.button_mask = MOUSE_BUTTON_MASK_RIGHT
	Input.parse_input_event(event)
