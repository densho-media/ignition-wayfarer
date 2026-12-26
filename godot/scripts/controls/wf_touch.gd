extends CanvasLayer
## MOB-001 (docs/wayfarer-mobile-controls-plan.md): the touch controls, owned by the WfInput autoload beside the control overlay.
## Every finger is tracked by its touch index and belongs to the one control it landed on: the movement stick (left part of the screen,
## while the scene can move the body), the look area (right part, while a scene takes the look), a contextual action button or the
## scene's own interface (stop list, map, cards), which keeps getting Godot's mouse emulation of that finger. A finger claimed here
## never reaches the scene as a mouse event too.
## The stick sets hold actions through WfInput.set_virtual (the physics reads WfInput.strength, so it never moves a body that has no
## floor or rail to act on); a button sends WfInput.trigger(id), which reaches the same scene handler as the bound key with the same
## checks; looking goes through WfInput.add_look to the scene that takes it. The scene says what can be used now through
## WfInput.touch_provider ({move: "" | "1d" | "2d", actions: [[id, label, role]], utility: [[id, label]], look: bool}).
## MOB-002 (Explore Exterior) adds, all optional: turn: [left, right, up, down] hold ids for a second stick under the right thumb
## (the right thumb then turns; "Right thumb" under More switches it to looking), menu: [[id, label]] behind a More button,
## help: [lines] for the help panel, and the role "hold" for a button held like a key (Up, Down, Brake).
## On a touch-first device (coarse pointer, no fine pointer, or -- --touch) the 2-D interface is scaled to CSS pixels, the 3-D
## quality adapts to the frame time (wf_quality.gd, #124), and a touch welcome replaces the keyboard first launch. A desktop browser
## draws the interface at its screen's pixel ratio, enlarged with a window larger than DESKTOP_DESIGN_CSS_PX.

const STICK_R := 58.0          # UI px (CSS px on a phone): stick travel at full strength
const KNOB_R := 26.0
const DEAD := 0.14             # fraction of the travel that reads zero
const ZONE := 0.42             # the left fraction of the screen where a finger starts the stick
const LOOK_RAD := 2.6          # radians of view turn for a drag across the screen's short side at look speed 1.0
const TARGET := 52.0           # button height, UI px (Apple HIG 44 pt, Material 48 dp minimum touch targets)
const GAP := 10.0
const EDGE := 12.0             # margin inside the safe area
const TAP_SLOP := 14.0         # a button press slid farther than this off the button is cancelled (navigation buttons)
const HELP := {"demo.autoplay": "Let the chapter's body actions run by themselves (a review aid).",
	"ui.confirm": "The next chapter (Skip before its goal is reached).", "demo.pause": "Pause or resume the guided camera or chapter."}
const MOUSE_AFTER_TOUCH_MS := 700   # a real mouse click this soon after a touch at the same place is the browser's echo of it
const PAGE_FOOT_PX := 48.0     # the page's Exit link and the Controls button in the lower left corner, except on a touch-first device
const SCENE_SETTLED_FRAMES := 3
const ASSIGNMENT_MODES := ["assignments", "distance", "assignment", "reason"]
const PAGE_ROW := Vector2(232.0, 58.0)    # the web page's Exit and Full screen buttons over the canvas (shell.html, top left)
const NARROW_PX := 640.0
const DESKTOP_DESIGN_CSS_PX := Vector2(1280.0, 800.0)
const DESKTOP_ZOOM_MAX := 2.0

var I: Node
var primary := false           # touch-first device: compact layout, CSS-pixel UI, mobile 3-D resolution
var dpr := 1.0
var desktop_density := 1.0
var util_without_room: Array = []   # utility actions the row has no space for: the More or help panel offers them
var safe := [0.0, 0.0, 0.0, 0.0]    # left, top, right, bottom insets in UI px (CSS env(safe-area-inset-*), from the web shell)
var claims := {}               # touch index -> {kind: stick | look | button | gui | none, id, at, start, node}
var emulated := ""             # classification of the finger Godot emulates the mouse from: its mouse events are swallowed unless gui
var last_touch_ms := -100000
var last_touch_at := Vector2.INF
var state := {}                # the provider's answer this frame
var scene_frames := 0          # since the scene first answered: its texts stand once it has settled
var shown := false
var mode := ""                 # "" | welcome | help (modal panels)
var was_paused := false
var mouse_before := Input.MOUSE_MODE_VISIBLE
var stick := Vector2.ZERO      # -1..1 after the dead zone (x right, y down)
var stick_base := Vector2.ZERO
var stick_touch := -1
var looked := false            # the look hint disappears after the first look drag
var rstick := Vector2.ZERO     # MOB-002 turn stick under the right thumb (state.turn), -1..1 like the move stick
var rstick_base := Vector2.ZERO
var rstick_touch := -1
var rstick_rest := Vector2.ZERO
var turn_ids: Array = []       # the hold ids the turn stick drives now (released when the scene changes them)
var right_look := false        # the right thumb looks instead of turning (chosen under More)
var turned := false
const ARRIVAL_FRAMES := 3
const ARRIVAL_DEAF_S := 0.5
var arrival_frames := 0
var arrival_deaf_s := 0.0
var probe := false             # -- --touch-probe: publish the touch state to the page (window.wayfarerTouch) for the browser check
var probe_t := 0.0
var log: Array = []            # [kind, detail] for the checks

var root := Control.new()
var pad := Control.new()       # draws the stick and the look hint
var actions_box := Control.new()
var util_box := Control.new()
var buttons: Array = []        # [{node, id, role, label}]
var signature := ""
var panel := PanelContainer.new()
var dim := ColorRect.new()
var panel_col := VBoxContainer.new()
var panel_title := Label.new()
var panel_body := Label.new()
var panel_buttons := HFlowContainer.new()
var hint := Label.new()

func _ready() -> void:
	I = get_parent()
	layer = 110                                  # over the scenes' HUDs, under the control overlay's modal panels (120)
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	probe = "--touch-probe" in args
	if "--touch" in args:
		primary = true
	elif "--no-touch" in args:
		primary = false
	elif OS.has_feature("web"):
		primary = bool(_js("matchMedia('(pointer: coarse)').matches && !matchMedia('(any-pointer: fine)').matches", false))
	if primary:
		I.set_device("touch")
		dpr = _page_dpr(DisplayServer.screen_get_scale())
	else:
		_fit_desktop()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	pad.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	pad.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pad.draw.connect(_draw_pad)
	root.add_child(pad)
	for b in [actions_box, util_box]:
		b.mouse_filter = Control.MOUSE_FILTER_IGNORE
		root.add_child(b)
	hint.add_theme_font_size_override("font_size", 13)
	hint.add_theme_color_override("font_color", Color(1, 1, 1, 0.55))
	hint.add_theme_color_override("font_outline_color", Color.BLACK)
	hint.add_theme_constant_override("outline_size", 3)
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(hint)
	_build_panel()
	get_viewport().size_changed.connect(_on_resize)
	_read_safe()
	I.apply()                                    # the content scale now includes the touch density

func _js(code: String, fallback):
	if not OS.has_feature("web") or not Engine.has_singleton("JavaScriptBridge"):
		return fallback
	var v = JavaScriptBridge.eval(code, true)
	return fallback if v == null else v

func _page_dpr(fallback: float) -> float:
	return clampf(float(_js("window.devicePixelRatio || 1", fallback)), 1.0, 4.0)

func _fit_desktop() -> void:
	if not OS.has_feature("web"):
		return
	dpr = _page_dpr(1.0)
	var window_css := Vector2(float(_js("innerWidth", DESKTOP_DESIGN_CSS_PX.x)), float(_js("innerHeight", DESKTOP_DESIGN_CSS_PX.y)))
	var window_zoom := minf(window_css.x / DESKTOP_DESIGN_CSS_PX.x, window_css.y / DESKTOP_DESIGN_CSS_PX.y)
	desktop_density = dpr * clampf(window_zoom, 1.0, DESKTOP_ZOOM_MAX)

## The 2-D content scale: one UI pixel per CSS pixel on a touch-first device, per CSS pixel times the window zoom on a desktop page.
func ui_density() -> float:
	return dpr if primary else desktop_density

func _read_safe() -> void:
	var s = _js("JSON.stringify(window.wayfarerSafe || [0, 0, 0, 0])", "[0,0,0,0]")
	var a = JSON.parse_string(str(s))
	if a is Array and a.size() == 4:
		safe = a.map(func(css_px): return float(css_px) * dpr / ui_density())

func _on_resize() -> void:
	release_all()                                # rotation or a browser bar: every finger starts again (no stuck stick)
	if not primary:
		var before := desktop_density
		_fit_desktop()
		if absf(desktop_density - before) > 0.001:
			I.apply_ui_scale()
	elif OS.has_feature("web"):
		var d := _page_dpr(dpr)
		if absf(d - dpr) > 0.01:                 # moved to another screen or zoomed: keep 1 UI px = 1 CSS px
			dpr = d
			I.apply()
			I.quality.restart()
	_read_safe()
	signature = ""

func forget_scene() -> void:
	state = {}

## A tap meant for the view the visitor just left must not press the button that now lies under the finger.
func arrive() -> void:
	arrival_frames = ARRIVAL_FRAMES
	arrival_deaf_s = ARRIVAL_DEAF_S

func arriving() -> bool:
	return arrival_deaf_s > 0.0

func _settle(dt: float) -> void:
	if arrival_frames > 0:
		arrival_frames -= 1
	else:
		arrival_deaf_s = maxf(0.0, arrival_deaf_s - dt)

func is_modal() -> bool:
	return mode != ""

func visible_controls() -> bool:
	if I.touch_controls == "off" or is_modal() or I.overlay.is_modal():
		return false
	return I.touch_controls == "on" or I.uses_touch_labels()

# ---- input -------------------------------------------------------------------------------------------------------------------------

func _input(e: InputEvent) -> void:
	if mode in ASSIGNMENT_MODES and not e.is_echo() and (e.is_action_pressed(WfAssignments.PANEL) or e.is_action_pressed("ui.cancel")):
		close_panel()
		get_viewport().set_input_as_handled()
	elif e is InputEventScreenTouch:
		if e.pressed:
			_down(e.index, e.position)
		else:
			_up(e.index, e.position, e.canceled)
		_handled_unless_gui(e.index)
		if not e.pressed:
			claims.erase(e.index)
	elif e is InputEventScreenDrag:
		_drag(e.index, e.position, e.relative)
		_handled_unless_gui(e.index)
	elif e is InputEventMouse and e.device == InputEvent.DEVICE_ID_EMULATION:
		# Godot's mouse made from the first finger arrives before that finger's touch event: classify it the same way.
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			emulated = _classify(e.position)
		if emulated != "" and emulated != "gui":
			get_viewport().set_input_as_handled()
		if e is InputEventMouseButton and not e.pressed:
			emulated = ""
	elif e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and visible_controls():
		# A real mouse (or the browser's compatibility click after a touch) on a touch button.
		if Time.get_ticks_msec() - last_touch_ms < MOUSE_AFTER_TOUCH_MS and e.position.distance_to(last_touch_at) < 24.0:
			get_viewport().set_input_as_handled()      # the echo of a touch already handled
			return
		var b := _button_at(e.position)
		if not b.is_empty():
			if b.role == "hold":
				I.set_virtual(str(b.id), 1.0 if e.pressed else 0.0)
			elif not e.pressed:
				_fire(b)
			get_viewport().set_input_as_handled()

func _handled_unless_gui(index: int) -> void:
	if claims.get(index, {}).get("kind", "gui") != "gui":
		get_viewport().set_input_as_handled()

## What a finger landing at p belongs to: a touch button, the scene's own interface, the stick, the look area or nothing.
func _classify(p: Vector2) -> String:
	if is_modal() or I.overlay.is_modal() or I.touch_controls == "off":
		return "gui"
	if I.touch_controls == "auto" and I.device != "touch":
		I.set_device("touch")                    # the first touch on a hybrid device shows the controls at once
		_refresh(true)
	if not _button_at(p).is_empty():
		return "button"
	if _gui_at(p):
		return "gui"
	var vs := _size()
	if str(state.get("move", "")) != "" and p.x < vs.x * ZONE and p.y > vs.y * 0.18:
		return "stick"
	if _turn_on() and p.x >= vs.x * 0.5 and p.y > vs.y * 0.18:
		return "rstick"
	if bool(state.get("look", I.look_wanted())) and I.look_wanted() and p.x >= vs.x * ZONE:
		return "look"
	return "none"

func _down(index: int, p: Vector2) -> void:
	last_touch_ms = Time.get_ticks_msec()
	last_touch_at = p
	var kind := _classify(p)
	var c := {"kind": kind, "at": p, "start": p}
	match kind:
		"button":
			var b := _button_at(p)
			c["button"] = b
			c["reach"] = _rect(b).grow(TAP_SLOP)      # a changed label makes the row anew and frees this button under the finger
			_press_look(b, true)
			if b.role == "hold":
				I.set_virtual(str(b.id), 1.0)         # held like its key until this finger lifts
				c["fired"] = true
			elif b.role in ["game", "primary_game"]:
				_fire(b)                              # game actions act on touch down (no tap delay)
				c["fired"] = true
		"stick":
			if stick_touch >= 0:
				c["kind"] = "none"                    # one stick: a second left finger does nothing
			else:
				stick_touch = index
				stick_base = _fixed_base() if I.touch_stick == "fixed" else _clamp_base(p)
				_stick_to(p)
		"rstick":
			if rstick_touch >= 0:
				c["kind"] = "none"
			else:
				rstick_touch = index
				turned = true
				rstick_base = rstick_rest if I.touch_stick == "fixed" else _clamp_rbase(p)
				_rstick_to(p)
		"look":
			looked = true
	claims[index] = c
	log.append(["down", kind])

func _drag(index: int, p: Vector2, rel: Vector2) -> void:
	var c: Dictionary = claims.get(index, {})
	if c.is_empty():
		return
	# The Web platform keeps the previous drag position per changed-touch slot, not per finger, so with two fingers down the event's
	# relative can belong to the other finger: the delta is taken from this finger's own last position.
	rel = p - (c.at as Vector2)
	c["at"] = p
	match str(c.kind):
		"stick":
			_stick_to(p)
		"rstick":
			_rstick_to(p)
		"look":
			var ref := minf(_size().x, _size().y)
			I.add_look(rel / maxf(ref, 1.0) * LOOK_RAD * I.touch_look)
		"button":
			var b: Dictionary = c.button
			if not c.get("fired", false) and not (c.reach as Rect2).has_point(p):
				_press_look(b, false)
				c["kind"] = "none"                    # slid off a navigation button: cancelled

func _up(index: int, p: Vector2, canceled: bool) -> void:
	var c: Dictionary = claims.get(index, {})
	last_touch_ms = Time.get_ticks_msec()
	last_touch_at = p
	if c.is_empty():
		return
	match str(c.kind):
		"stick":
			_stick_release()
		"rstick":
			_rstick_release()
		"button":
			var b: Dictionary = c.button
			_press_look(b, false)
			if b.role == "hold":
				I.set_virtual(str(b.id), 0.0)
			if not canceled and not c.get("fired", false) and (c.reach as Rect2).has_point(p):
				_fire(b)
	log.append(["up", c.kind, canceled])

## Every finger released: the stick returns to zero, buttons unpressed (focus loss, resize, a modal panel, a scene change).
func release_all() -> void:
	for index in claims:
		var c: Dictionary = claims[index]
		if str(c.kind) == "button":
			_press_look(c.button, false)
			if c.button.role == "hold":
				I.set_virtual(str(c.button.id), 0.0)
	claims = {}
	emulated = ""
	_stick_release()
	_rstick_release()

func _stick_to(p: Vector2) -> void:
	var d := p - stick_base
	var r := d.length()
	if I.touch_stick == "floating" and r > STICK_R * 1.6:
		stick_base = p - d / r * STICK_R * 1.6     # the base follows a thumb that runs far past the ring
		d = p - stick_base
		r = d.length()
	var v := d / STICK_R
	if v.length() > 1.0:
		v = v.normalized()
	var m := v.length()
	v = Vector2.ZERO if m < DEAD else v / m * ((m - DEAD) / (1.0 - DEAD))
	if str(state.get("move", "")) == "1d":
		v.x = 0.0
	stick = v
	_apply_stick()

func _stick_release() -> void:
	stick_touch = -1
	stick = Vector2.ZERO
	_apply_stick()

## MOB-002: the turn stick (state.turn) under the right thumb; the same dead zone and travel as the move stick.
func _turn_on() -> bool:
	return state.get("turn", []).size() == 4 and not right_look

func _rstick_to(p: Vector2) -> void:
	var d := p - rstick_base
	var r := d.length()
	if I.touch_stick == "floating" and r > STICK_R * 1.6:
		rstick_base = p - d / r * STICK_R * 1.6
		d = p - rstick_base
	var v := d / STICK_R
	if v.length() > 1.0:
		v = v.normalized()
	var m := v.length()
	rstick = Vector2.ZERO if m < DEAD else v / m * ((m - DEAD) / (1.0 - DEAD))
	_apply_rstick()

func _rstick_release() -> void:
	rstick_touch = -1
	rstick = Vector2.ZERO
	_apply_rstick()

func _apply_rstick() -> void:
	var ids: Array = state.get("turn", []) if _turn_on() else []
	if ids != turn_ids:
		for id in turn_ids:
			I.set_virtual(str(id), 0.0)
		turn_ids = ids.duplicate()
	if ids.size() == 4:
		I.set_virtual(str(ids[0]), maxf(0.0, -rstick.x))
		I.set_virtual(str(ids[1]), maxf(0.0, rstick.x))
		I.set_virtual(str(ids[2]), maxf(0.0, -rstick.y))
		I.set_virtual(str(ids[3]), maxf(0.0, rstick.y))
	pad.queue_redraw()

func _clamp_rbase(p: Vector2) -> Vector2:
	var vs := _size()
	return Vector2(clampf(p.x, vs.x * 0.5 + STICK_R, vs.x - safe[2] - STICK_R - 4.0), clampf(p.y, STICK_R + 4.0, vs.y - safe[3] - STICK_R - 4.0))

func _apply_stick() -> void:
	I.set_virtual("player.move_forward", maxf(0.0, -stick.y))
	I.set_virtual("player.move_back", maxf(0.0, stick.y))
	I.set_virtual("player.move_right", maxf(0.0, stick.x))
	I.set_virtual("player.move_left", maxf(0.0, -stick.x))
	pad.queue_redraw()

func _fixed_base() -> Vector2:
	var vs := _size()
	return Vector2(safe[0] + EDGE + STICK_R * 1.4, vs.y - safe[3] - EDGE - STICK_R * 1.4 - (0.0 if primary else PAGE_FOOT_PX))

func _clamp_base(p: Vector2) -> Vector2:
	var vs := _size()
	return Vector2(clampf(p.x, safe[0] + STICK_R + 4.0, vs.x * ZONE), clampf(p.y, STICK_R + 4.0, vs.y - safe[3] - STICK_R - 4.0))

func _size() -> Vector2:
	return get_viewport().get_visible_rect().size

func _button_at(p: Vector2) -> Dictionary:
	if not shown or arriving():
		return {}
	for b in buttons:
		if (b.node as Control).is_visible_in_tree() and _rect(b).has_point(p):
			return b
	return {}

## The top of the utility row (Map, ?): under the page's Exit row on an upright phone. A scene places its corner panel under util_top + TARGET.
func util_top(vs: Vector2) -> float:
	return float(safe[1]) + EDGE + (56.0 if primary and narrow() else 0.0)

func narrow() -> bool:
	return _size().x < NARROW_PX

## The y a compact scene's text starts at: under the page's Exit row and, on an upright phone, under the utility row too.
func text_top() -> float:
	return util_top(_size()) + TARGET + GAP if narrow() else float(safe[1]) + PAGE_ROW.y + 6.0

const MARKER_ROOM_PX := 120.0

## Where a world marker may be drawn on a compact screen: between the text, the sticks, the buttons and the scene's panels.
func marker_area() -> Rect2:
	var vs := _size()
	var top := text_top()
	var left := float(safe[0]) + EDGE
	var beside_text := left
	var right := vs.x - float(safe[2]) - EDGE
	var bottom := minf(rstick_rest.y if _turn_on() else _fixed_base().y, _fixed_base().y) - STICK_R - GAP
	for r: Rect2 in occupied():
		var centre := r.get_center()
		if not narrow() and centre.x > vs.x * 0.6:
			if r.end.y > util_top(vs) + TARGET + 1.0:
				right = minf(right, r.position.x - GAP)
		elif centre.y < vs.y * 0.5:
			top = maxf(top, r.end.y + GAP)
			beside_text = maxf(beside_text, r.end.x + GAP)
		elif narrow():
			bottom = minf(bottom, r.position.y - GAP)
	if not narrow() and bottom - top < MARKER_ROOM_PX:          # a low screen: beside the text instead of under it
		left = beside_text
		top = text_top()
	return Rect2(Vector2(left, top), Vector2(right - left, bottom - top))

## Screen rects (UI px) already taken: the page's buttons, the touch buttons and the panels the scene names (state.panels).
## Transient cards (the lesson card) place themselves clear of these.
func occupied() -> Array:
	var out := [Rect2(Vector2(safe[0], safe[1]), PAGE_ROW)] if I.compact() else []
	if shown:
		for b in buttons:
			if (b.node as Control).is_visible_in_tree():
				out.append(_rect(b))
	for panel in _scene_panels():
		if panel.is_visible_in_tree():
			out.append(panel.get_global_rect())
	return out

func _covers_something(area: Rect2) -> bool:
	return (_scene_panels() + state.get("keep_clear", [])).any(func(p): return p.is_visible_in_tree() and p.get_global_rect().intersects(area))

func _scene_panels() -> Array:
	return state.get("panels", []).filter(func(p): return is_instance_valid(p) and p is Control)

func _rect(b: Dictionary) -> Rect2:
	return (b.node as Control).get_global_rect()

## An interactive control of a scene (a button, list, slider, scroll area or map view) under p: that finger stays the scene's.
func _gui_at(p: Vector2) -> bool:
	for c in _controls(get_tree().root) + _controls_of_scene_panels():
		if c.mouse_filter != Control.MOUSE_FILTER_IGNORE and c.is_visible_in_tree() and c.get_global_rect().has_point(p) \
				and (c is BaseButton or c is ItemList or c is Range or c is ScrollContainer or c is SubViewportContainer or c is LineEdit):
			return true
	return false

func _controls_of_scene_panels() -> Array:
	var out := []
	for panel in _scene_panels():
		out.append(panel)
		out += _controls(panel)
	return out

func _controls(n: Node) -> Array:
	var out := []
	for c in n.get_children():
		if c == self or c is Node3D or c == I.overlay:
			continue
		if c is Control:
			out.append(c)
		if c.get_child_count() > 0 and not c is SubViewport:
			out += _controls(c)
	return out

func _fire(b: Dictionary) -> void:
	var id := str(b.id)
	log.append(["fire", id])
	if id == "touch.help":
		open_help()
	elif id == "touch.menu":
		_open("menu")
	elif id == WfAssignments.PANEL:
		open_assignments()
	elif id == "touch.right":
		right_look = not right_look
		_rstick_release()
		signature = ""
	elif state.get("local", {}).has(id):
		(state.local[id] as Callable).call()          # a display toggle of the scene (not a registry action: no simulation effect)
	else:
		I.trigger(id)

func _press_look(b: Dictionary, down: bool) -> void:
	if b.has("node") and is_instance_valid(b.node):
		(b.node as Button).modulate = Color(1.25, 1.25, 1.25) if down else Color.WHITE

# ---- layout ------------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	_settle(dt)
	var p = I.touch_provider
	state = WfAssignments.on_screen(p.call()) if p is Callable and p.is_valid() else {}
	scene_frames = 0 if state.is_empty() else scene_frames + 1
	if state.is_empty() and stick_touch >= 0:
		_stick_release()
	if str(state.get("move", "")) == "" and stick_touch >= 0:
		_stick_release()                             # the scene can no longer move the body: release at once
	if rstick_touch >= 0 and not _turn_on():
		_rstick_release()
	elif rstick_touch < 0 and not turn_ids.is_empty() and state.get("turn", []) != turn_ids:
		_apply_rstick()
	if mode != "":
		_layout_panel()                              # flow rows settle a frame after the width; a rotation re-fits the panel
	if welcome_due() and scene_frames > SCENE_SETTLED_FRAMES:
		open_welcome()                               # once the scene's controls exist, before the visitor needs them
	_refresh(false)
	if probe:
		probe_t += dt
		if probe_t > 0.25:
			probe_t = 0.0
			_publish()

func _refresh(force: bool) -> void:
	var want := visible_controls() and not state.is_empty() and not welcome_due()
	var sig := "%s|%s|%s|%s|%s|%s|%s" % [want, state.get("actions", []), state.get("utility", []), _size(), safe, right_look,
		state.has("menu")]
	if sig == signature and not force:
		pad.queue_redraw()
		return
	signature = sig
	shown = want
	for b in buttons:
		(b.node as Node).queue_free()
	buttons = []
	if want:
		var vs := _size()
		# utility row: top right, right to left (Help always last on the right)
		var x: float = vs.x - safe[2] - EDGE
		var util_y := util_top(vs)
		var util: Array = state.get("utility", []).duplicate()
		if state.has("menu"):
			util.append(["touch.menu", "More"])
		util.append(["touch.help", "?", "util"])
		util.reverse()
		util_without_room.clear()
		var row_left: float = float(safe[0]) + (EDGE if narrow() else PAGE_ROW.x)
		for u in util:
			var bn := _make_button(str(u[1]), "util")
			if x - bn.size.x < row_left:
				bn.visible = false
				bn.queue_free()
				util_without_room.push_front(u)
				continue
			bn.position = Vector2(x - bn.size.x, util_y)
			x -= bn.size.x + GAP
			buttons.append({"node": bn, "id": u[0], "role": "util", "label": u[1]})
		# actions: bottom right, a column of rows from the bottom up; the primary action largest and nearest the thumb
		var acts: Array = state.get("actions", [])
		if state.get("turn", []).size() == 4:
			if narrow():
				_rows_above_sticks(acts)
			else:
				_columns(acts, util_y + TARGET + GAP)
			pad.queue_redraw()
			return
		var y: float = vs.y - safe[3] - EDGE
		var row_x: float = vs.x - safe[2] - EDGE
		var row_h := 0.0
		var max_w := vs.x * (1.0 - ZONE) - EDGE
		for a in acts:
			var role := str(a[2]) if a.size() > 2 else "game"
			var bn := _make_button(str(a[1]), role)
			if vs.x - safe[2] - EDGE - row_x + bn.size.x > max_w and row_h > 0.0:
				y -= row_h + GAP
				row_x = vs.x - safe[2] - EDGE
				row_h = 0.0
			bn.position = Vector2(row_x - bn.size.x, y - bn.size.y)
			row_x -= bn.size.x + GAP
			row_h = maxf(row_h, bn.size.y)
			buttons.append({"node": bn, "id": a[0], "role": role, "label": a[1]})
	pad.queue_redraw()

## MOB-002 layout with a turn stick: the actions stand in columns at the right edge, bottom up (a column ends under the utility row),
## and the turn stick rests left of them, where the right thumb lands.
func _columns(acts: Array, top_y: float) -> void:
	var vs := _size()
	var bottom: float = vs.y - safe[3] - EDGE
	var col_x: float = vs.x - safe[2] - EDGE
	var y := bottom
	var col_w := 0.0
	var left := col_x
	for a in acts:
		var role := str(a[2]) if a.size() > 2 else "game"
		var bn := _make_button(str(a[1]), role)
		if y - bn.size.y < top_y and col_w > 0.0:
			col_x -= col_w + GAP
			y = bottom
			col_w = 0.0
		bn.position = Vector2(col_x - bn.size.x, y - bn.size.y)
		y -= bn.size.y + GAP
		col_w = maxf(col_w, bn.size.x)
		left = minf(left, col_x - bn.size.x)
		buttons.append({"node": bn, "id": a[0], "role": role, "label": a[1]})
	rstick_rest = Vector2(maxf(vs.x * 0.5 + STICK_R, left - GAP - STICK_R * 1.5), bottom - STICK_R * 1.4)

## An upright phone with two sticks: the sticks rest in the lower corners and the actions stand in rows above them.
func _rows_above_sticks(acts: Array) -> void:
	var vs := _size()
	var right: float = vs.x - safe[2] - EDGE
	rstick_rest = Vector2(right - STICK_R * 1.4, _fixed_base().y)
	var y: float = rstick_rest.y - STICK_R - GAP * 2.0
	var x := right
	var row_h := 0.0
	for a in acts:
		var role := str(a[2]) if a.size() > 2 else "game"
		var bn := _make_button(str(a[1]), role)
		if x - bn.size.x < safe[0] + EDGE and row_h > 0.0:
			y -= row_h + GAP
			x = right
			row_h = 0.0
		bn.position = Vector2(x - bn.size.x, y - bn.size.y)
		x -= bn.size.x + GAP
		row_h = maxf(row_h, bn.size.y)
		buttons.append({"node": bn, "id": a[0], "role": role, "label": a[1]})

func _make_button(text: String, role: String) -> Button:
	var bn := Button.new()
	bn.text = text
	bn.focus_mode = Control.FOCUS_NONE
	bn.mouse_filter = Control.MOUSE_FILTER_IGNORE     # fingers are hit-tested here by touch index (multitouch), never by mouse emulation
	var big := role in ["primary", "primary_game"]
	bn.add_theme_font_size_override("font_size", 17 if big else 15)
	var c: Color = WfReviewGuide.C_NEXT if big else (Color("5F5E5A") if role == "util" else (Color("3A8FD6") if role == "hold" else WfReviewGuide.C_NOW))
	var bg := Color(0.07, 0.08, 0.09, 0.78)
	for st in ["normal", "hover", "pressed", "disabled"]:
		bn.add_theme_stylebox_override(st, WfReviewGuide._box(bg, c, 10, 12))
	bn.add_theme_color_override("font_color", WfReviewGuide.C_TITLE)
	bn.add_theme_color_override("font_hover_color", WfReviewGuide.C_TITLE)
	root.add_child(bn)
	var h := TARGET + (8.0 if big else 0.0)
	bn.size = Vector2(maxf(bn.get_combined_minimum_size().x + 8.0, TARGET if role == "util" else 76.0), h)
	return bn

func _draw_pad() -> void:
	hint.visible = false
	if not shown:
		return
	var vs := _size()
	var move := str(state.get("move", ""))
	if move != "":
		var base := stick_base if stick_touch >= 0 else _fixed_base()      # idle: where the thumb rests (floating starts anywhere left)
		var a := 0.30 if stick_touch >= 0 else 0.14
		pad.draw_circle(base, STICK_R, Color(1, 1, 1, a * 0.45))
		pad.draw_arc(base, STICK_R, 0, TAU, 48, Color(1, 1, 1, a + 0.15), 2.0, true)
		if move == "1d":
			pad.draw_line(base + Vector2(0, -STICK_R), base + Vector2(0, STICK_R), Color(1, 1, 1, a), 2.0, true)
		pad.draw_circle(base + stick * STICK_R, KNOB_R, Color(0.94, 0.62, 0.15, 0.55 if stick_touch >= 0 else 0.25))
		if stick_touch < 0:
			hint.visible = true
			hint.text = str(state.get("stick_hint", "move" if move == "2d" else "up / down"))
			hint.position = base + Vector2(-hint.get_combined_minimum_size().x / 2.0, STICK_R + 6.0)
	if _turn_on():
		var rb := rstick_base if rstick_touch >= 0 else rstick_rest
		var ra := 0.30 if rstick_touch >= 0 else 0.14
		pad.draw_circle(rb, STICK_R, Color(1, 1, 1, ra * 0.45))
		pad.draw_arc(rb, STICK_R, 0, TAU, 48, Color(1, 1, 1, ra + 0.15), 2.0, true)
		pad.draw_circle(rb + rstick * STICK_R, KNOB_R, Color(0.36, 0.62, 0.9, 0.55 if rstick_touch >= 0 else 0.25))
		if rstick_touch < 0 and not turned:
			pad.draw_string(ThemeDB.fallback_font, rb + Vector2(-14, STICK_R + 18.0), "turn", HORIZONTAL_ALIGNMENT_LEFT, -1, 13,
				Color(1, 1, 1, 0.55))
		return
	if I.look_wanted() and bool(state.get("look", true)) and not looked:
		_draw_look_hint(vs)

const LOOK_HINT := "drag to look"
const LOOK_HINT_FONT_PX := 14

## Above the action buttons, where the right thumb rests; a cleared view has none and stays clear, and words on a panel or button stay readable.
func _draw_look_hint(vs: Vector2) -> void:
	var over_buttons := vs.y
	for b in buttons:
		if b.role != "util":
			over_buttons = minf(over_buttons, _rect(b).position.y)
	if over_buttons == vs.y:
		return
	var words := ThemeDB.fallback_font.get_string_size(LOOK_HINT, HORIZONTAL_ALIGNMENT_LEFT, -1, LOOK_HINT_FONT_PX)
	var at := Vector2(vs.x - safe[2] - EDGE - words.x, over_buttons - GAP)
	if _covers_something(Rect2(at - Vector2(0, words.y), words)):
		return
	pad.draw_string(ThemeDB.fallback_font, at, LOOK_HINT,
		HORIZONTAL_ALIGNMENT_LEFT, -1, LOOK_HINT_FONT_PX, Color(1, 1, 1, 0.6))

# ---- modal panels: touch welcome and help ------------------------------------------------------------------------------------------

func _build_panel() -> void:
	dim.color = Color(0, 0, 0, 0.55)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(dim)
	panel.add_theme_stylebox_override("panel", WfReviewGuide._box(Color("17181a"), WfReviewGuide.C_NEXT, 12, 18))
	add_child(panel)
	# title, the text (scrolls on a short screen) and the buttons (always on screen: Close never scrolls away)
	panel_col.add_theme_constant_override("separation", 10)
	panel.add_child(panel_col)
	panel_col.add_child(panel_title)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.name = "scroll"
	panel_col.add_child(scroll)
	scroll.add_child(panel_body)
	for l in [panel_title, panel_body]:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panel_title.add_theme_font_size_override("font_size", 20)
	panel_title.add_theme_color_override("font_color", WfReviewGuide.C_TITLE)
	panel_body.add_theme_font_size_override("font_size", 15)
	panel_body.add_theme_color_override("font_color", WfReviewGuide.C_BODY)
	panel_buttons.add_theme_constant_override("h_separation", 8)
	panel_buttons.add_theme_constant_override("v_separation", 8)
	panel_col.add_child(panel_buttons)
	dim.visible = false
	panel.visible = false

func _layout_panel() -> void:
	var vs := _size()
	var w := minf(640.0, vs.x - safe[0] - safe[2] - 2.0 * EDGE)
	for c in [panel_title, panel_body, panel_buttons]:
		c.custom_minimum_size.x = w - 40.0
	var scroll: ScrollContainer = panel_col.get_node("scroll")
	var top: float = safe[1] + (60.0 if primary else EDGE)      # under the page's Exit and Full screen buttons
	var room: float = vs.y - top - safe[3] - EDGE - 36.0 - 20.0 - panel_title.get_combined_minimum_size().y - panel_buttons.get_combined_minimum_size().y
	scroll.custom_minimum_size = Vector2(w - 36.0, clampf(panel_body.get_combined_minimum_size().y, 0.0, maxf(room, 40.0)))
	panel.size = Vector2(w, 0)
	panel.size = panel.get_combined_minimum_size()
	panel.position = Vector2((vs.x - panel.size.x) / 2.0, maxf(top, (vs.y - panel.size.y - safe[3]) / 2.0))

func _panel_button(text: String, f: Callable, primary_role := false) -> void:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(0, 46.0)                  # ≥ 44 pt
	b.add_theme_font_size_override("font_size", 15)
	var c := WfReviewGuide.C_NEXT if primary_role else Color("5F5E5A")
	for st in ["normal", "hover", "pressed"]:
		b.add_theme_stylebox_override(st, WfReviewGuide._box(Color("2C2D31") if st != "normal" else Color("232427"), c, 8, 12))
	b.pressed.connect(f)
	panel_buttons.add_child(b)

func _open(m: String) -> void:
	if mode == "":
		was_paused = get_tree().paused
	mode = m
	I.release_touch()
	get_tree().paused = true
	_show_panel()

func close_panel() -> void:
	if mode in ASSIGNMENT_MODES:
		Input.mouse_mode = mouse_before
	mode = ""
	get_tree().paused = was_paused
	dim.visible = false
	panel.visible = false
	signature = ""
	log.append(["close", ""])

## The touch welcome (first launch on a touch-first device): what the thumbs do and the tips preference, all by tapping. It replaces
## the keyboard first launch, which needs a key press; the keyboard and controller bindings stay as they are.
func open_welcome() -> void:
	_open("welcome")

func open_help() -> void:
	_open("help")

func _assignments_fit_here() -> bool:
	return WfSession.perspective != "" and not state.is_empty() and not state.get("training", false)

## The short assignments: the list, or the one under way. False where a training has its own lesson plan.
func open_assignments() -> bool:
	if not _assignments_fit_here() or I.overlay.is_modal():
		return false
	mouse_before = Input.mouse_mode
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_open("assignments" if WfAssignments.under_way() == "" else "assignment")
	return true

func _answered(what_follows: Callable) -> void:
	close_panel()
	what_follows.call()

func _list_the_assignments(group := "") -> void:
	panel_title.text = "DISTANCE AND SPEED" if group == WfAssignments.DISTANCE else "SHORT ASSIGNMENTS"
	panel_body.text = WfAssignments.list_words(group)
	for job in WfAssignments.offered(group):
		_panel_button(("✓ " if WfAssignments.times_done(job["id"]) > 0 else "") + job["title"], _answered.bind(WfAssignments.begin.bind(job["id"])))
	if group != "":
		_panel_button("More assignments", _open.bind("assignments"))
	elif not WfAssignments.offered(WfAssignments.DISTANCE).is_empty():
		_panel_button("Distance and speed", _open.bind(WfAssignments.DISTANCE))
	_panel_button("Close" if WfAssignments.under_way() == "" else "Back", close_panel if WfAssignments.under_way() == "" else _open.bind("assignment"), true)

func _show_the_assignment(with_the_reason: bool) -> void:
	panel_title.text = WfAssignments.title().to_upper()
	panel_body.text = WfAssignments.words() + ("\n\n" + WfAssignments.explanation() if with_the_reason else "")
	var back := ["End, back to your visit", _answered.bind(WfAssignments.end)]
	var go_on := ["Go on", close_panel]
	var first: Array = back if WfAssignments.finished() else go_on
	_panel_button(first[0], first[1], true)
	if not with_the_reason:
		_panel_button("Why?", _open.bind("reason"))
	else:
		_offer_the_science(WfAssignments.science())
	_panel_button("Start again", _answered.bind(WfAssignments.begin_again))
	_panel_button("Another one", _open.bind("assignments" if WfAssignments.group() == "" else WfAssignments.group()))
	var last: Array = go_on if WfAssignments.finished() else back
	_panel_button(last[0], last[1])

func _offer_the_science(page: Array) -> void:
	if not page.is_empty() and OS.has_feature("web"):
		_panel_button("Science: " + page[1], func(): _js("void window.open(%s, '_blank', 'noopener')" % JSON.stringify("../" + page[0]), null))

func _hand_the_keyboard_the_first_button() -> void:
	for b in panel_buttons.get_children():
		b.focus_mode = Control.FOCUS_ALL
	var fresh := panel_buttons.get_children().filter(func(b): return not b.is_queued_for_deletion())
	if not I.uses_touch_labels():
		fresh[0].grab_focus()

func welcome_due() -> bool:
	return primary and not I.touch_intro_done and I.prompts_enabled() and not is_modal() and not I.overlay.is_modal()

func finish_welcome(pref: String) -> void:
	I.preference = pref
	I.touch_intro_done = true
	I.first_launch_done = true
	I.save_profile()
	close_panel()

func _welcome_words() -> String:
	if I.context == "helm":
		return "Drag: look around the ship.\nGo to: choose a destination. The ship flies there by itself.\nWarp +: speeds up time.\nMore: everything else."
	if I.experience == "exterior":
		return ("Left thumb: fly forward, back and sideways. On magnetic boots it walks.\nRight thumb: turn.\n"
			+ "Fly there: takes you to the next stop by itself.\nMore: everything else.")
	return "Left thumb: walk or climb.\nRight thumb: look around.\nButtons appear when you can use them."

func _show_panel() -> void:
	for c in panel_buttons.get_children():
		c.queue_free()
	dim.visible = true
	panel.visible = true
	match mode:
		"assignments", "distance", "assignment", "reason":
			if mode in ["assignments", "distance"]:
				_list_the_assignments("" if mode == "assignments" else mode)
			else:
				_show_the_assignment(mode == "reason")
			_hand_the_keyboard_the_first_button()
		"welcome":
			panel_title.text = "TOUCH CONTROLS"
			panel_body.text = _welcome_words() + "\n?: this help and your settings." + ("\n\nHold the phone sideways for the widest view." if narrow() else "")
			_panel_button("Start", finish_welcome.bind("SUGGESTED"), true)
			_panel_button("Start with sound", _start_with_sound)
		"help":
			panel_title.text = "CONTROLS"
			var lines := []
			var move := str(state.get("move", ""))
			if state.has("help"):
				lines += state.help
			elif move == "2d":
				lines.append("Left thumb: stick — walk on the deck (spin gravity presses you onto it); push it to the rim to run.")
			elif move == "1d":
				lines.append("Left thumb: stick up / down — along the line or the rungs.")
			else:
				lines.append("No stick here: weightless or guided, only rails and the chapter move you.")
			if state.has("help"):
				pass
			elif I.look_wanted():
				lines.append("Right thumb: drag to look; your view also aims a push-off.")
			for a in state.get("actions", []):
				var what: String = HELP.get(str(a[0]), I.action(str(a[0])).get("what", ""))
				lines.append("%s — %s" % [a[1], what])
			for u in state.get("utility", []):
				lines.append("%s — %s" % [u[1], I.action(str(u[0])).get("what", "")])
			lines.append("\nLook speed ×%.2f · stick %s · touch controls %s · tips %s." % [I.touch_look, I.touch_stick, I.touch_controls,
				"on" if I.preference != "EXPERIENCED" else "off"])
			panel_body.text = "\n".join(lines)
			_panel_button("Close", close_panel, true)
			if _assignments_fit_here():
				_panel_button("Short assignments", open_assignments)
			if state.has("menu"):
				_panel_button("More actions", _open.bind("menu"))
			else:
				for u in util_without_room:
					_panel_button(str(u[1]), _menu_pick.bind(str(u[0])))
			if bool(_js("!!window.wayfarerCanFull && !document.fullscreenElement", false)):
				_panel_button("Full screen", func(): close_panel(); _js("window.wayfarerFull()", null))
			_panel_button("Look speed ×%.2f" % I.touch_look, _cycle_look)
			_panel_button("Stick: %s" % I.touch_stick, _cycle_stick)
			_panel_button("Tips: %s" % ("on" if I.preference != "EXPERIENCED" else "off"), _cycle_tips)
			_panel_button("Touch controls: %s" % I.touch_controls, _cycle_controls)
			_panel_button("Graphics: %s" % I.quality.setting_label(), func(): I.quality.next_setting(); _show_panel())
			_panel_button("Sound and captions", _open.bind("sound"))
			_panel_button("Replay lessons", func(): I.replay_lessons(); _show_panel())
			_panel_button("Keyboard / controller keys", func(): close_panel(); I.overlay.open_codex())
		"sound":
			panel_title.text = "SOUND"
			panel_body.text = WfSound.ABOUT
			_panel_button("Close", close_panel, true)
			for row in WfSound.ROWS:
				_panel_button(WfSound.row_text(row), _press_sound_row.bind(row[0]))
		"menu":
			panel_title.text = "MORE"
			panel_body.text = "Everything the keyboard can do here that has no button on screen."
			_panel_button("Close", close_panel, true)
			var items: Array = util_without_room + state.get("menu", [])
			if state.get("turn", []).size() == 4:
				items.append(["touch.right", "Right thumb: %s" % ("looks" if right_look else "turns")])
			for m in items:
				_panel_button(str(m[1]), _menu_pick.bind(str(m[0])))
	_layout_panel.call_deferred()

## A More item: close the panel (the scene runs again), then the action reaches the scene like its key.
func _menu_pick(id: String) -> void:
	close_panel()
	_fire({"id": id})

func _press_sound_row(row: String) -> void:
	WfSound.press(row)
	_show_panel()

func _start_with_sound() -> void:
	if not WfSound.on:
		WfSound.press("on")
	finish_welcome("SUGGESTED")

func _cycle_look() -> void:
	var i: int = I.TOUCH_LOOKS.find(I.touch_look)
	I.touch_look = I.TOUCH_LOOKS[(i + 1) % I.TOUCH_LOOKS.size()]
	I.save_profile()
	_show_panel()

func _cycle_stick() -> void:
	I.touch_stick = "fixed" if I.touch_stick == "floating" else "floating"
	I.save_profile()
	_show_panel()

func _cycle_tips() -> void:
	I.set_preference("EXPERIENCED" if I.preference != "EXPERIENCED" else "SUGGESTED")
	_show_panel()

func _cycle_controls() -> void:
	var order := ["auto", "on", "off"]
	I.touch_controls = order[(order.find(I.touch_controls) + 1) % 3]
	I.save_profile()
	_show_panel()

# ---- check probe ---------------------------------------------------------------------------------------------------------------------

func snapshot() -> Dictionary:
	var out := {"device": I.device, "primary": primary, "shown": shown, "dpr": dpr, "density": ui_density(), "ui": [_size().x, _size().y],
		"safe": safe, "scale_3d": snappedf(I.quality.ladder.current().scale, 0.01), "quality": I.quality.snapshot(), "modal": I.modal(), "mode": mode, "move": state.get("move", ""),
		"look": I.look_wanted(), "stick": [snappedf(stick.x, 0.01), snappedf(stick.y, 0.01)], "claims": claims.size(),
		"turn": [snappedf(rstick.x, 0.01), snappedf(rstick.y, 0.01)], "right_look": right_look,
		"virtual": I.virtual, "fps": Engine.get_frames_per_second(), "triggered": I.triggered.slice(-12),
		"buttons": [] if arriving() else buttons.map(func(b): var r := _rect(b); return [b.id, b.label, [r.position.x, r.position.y, r.size.x, r.size.y]]),
		"preference": I.preference, "intro_done": I.touch_intro_done, "paused": get_tree().paused,
		"panel": panel_buttons.get_children().filter(func(b): return b is Button and not b.is_queued_for_deletion() and b.is_visible_in_tree()).map(
			func(b): var r: Rect2 = b.get_global_rect(); return [b.text, [r.position.x, r.position.y, r.size.x, r.size.y]]),
		"lesson": I.overlay.lesson_now.get("id", "") if I.overlay.card.visible else ""}
	var extra = state.get("probe", null)
	if extra is Callable:
		out["scene"] = extra.call()
	return out

func _publish() -> void:
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.wayfarerTouch = " + JSON.stringify(snapshot()) + ";", true)
