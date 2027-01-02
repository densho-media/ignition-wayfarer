extends CanvasLayer
## MOB-001 (docs/wayfarer-mobile-controls-plan.md): the touch controls, owned by the WfInput autoload beside the control overlay.
## Every finger is tracked by its touch index and belongs to the one control it landed on: the movement stick (left part of the screen,
## while the scene can move the body), the look area (right part, while a scene takes the look), a contextual action button or the
## scene's own interface (stop list, map, cards), which keeps getting Godot's mouse emulation of that finger. A finger claimed here
## never reaches the scene as a mouse event too.
## The stick sets hold actions through WfInput.set_virtual (the physics reads WfInput.strength, so it never moves a body that has no
## floor or rail to act on); a button sends WfInput.trigger(id), which reaches the same scene handler as the bound key with the same
## checks; looking goes through WfInput.add_look to the scene that takes it. The scene says what can be used now through
## WfInput.touch_provider: move "" | "1d" | "2d", look, turn [left, right, up, down] hold ids for a second stick under the right thumb,
## actions [[id, label, role]], left [[id, label]], time [[id, label, can be pressed]], close [id, label], menu [[id, label]], help [lines].
## Every control has one place in every game: Exit (the page's) upper left, Menu upper right, the main action (role primary or
## primary_game) lower right, at most one second action above it, special and held ones (roles special, hold) in a row beside them.
## Whatever else the scene offers stands in the menu (WfGameMenu). whole_screen: a menu of the scene fills the screen and brings its own buttons.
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
const ASSIGNMENT_MODES := ["assignments", "distance", "assignment", "reason", "visit", "anew", "glance"]
const PAGE_ROW := Vector2(100.0, 58.0)    # the web page's Exit button over the canvas (shell.html, top left)
const CORNER_TOP := 8.0        # as the page's Exit, so Exit and Menu stand level
const CORNER_TARGET := 44.0
const MAIN_WIDTH := 132.0
const SECOND_WIDTH := 104.0
const MAIN_ROLES := ["primary", "primary_game"]
const BESIDE_ROLES := ["hold", "special"]
const TIME_SLOT := Vector2(58.0, 48.0)
const NARROW_PX := 640.0
const DESKTOP_DESIGN_CSS_PX := Vector2(1280.0, 800.0)
const DESKTOP_ZOOM_MAX := 2.0

var I: Node
var primary := false           # touch-first device: compact layout, CSS-pixel UI, mobile 3-D resolution
var dpr := 1.0
var desktop_density := 1.0
var without_room: Array = []        # actions that found no place on the screen: the menu offers them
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
var buttons: Array = []        # [{node, id, role, label}]
var signature := ""
var panel := WfMenuSheet.new()
var panel_body: Label = panel.words
var panel_buttons: WfMenuMap = panel.map
var seen_screen := []          # the controls as they stood when a panel opened, for the small screen in the help
var help_picked := 0
var glance: WfGlanceMenu = null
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
	actions_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(actions_box)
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
	if bool(state.get("look", I.look_wanted())) and I.look_wanted() and (p.x >= vs.x * ZONE or str(state.get("move", "")) == ""):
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

func stick_top() -> float:
	return _fixed_base().y - STICK_R

func _size() -> Vector2:
	return get_viewport().get_visible_rect().size

func _button_at(p: Vector2) -> Dictionary:
	if not shown or arriving():
		return {}
	for b in buttons:
		if b.role != "still" and (b.node as Control).is_visible_in_tree() and _rect(b).has_point(p):
			return b
	return {}

func corner_top() -> float:
	return float(safe[1]) + CORNER_TOP

func narrow() -> bool:
	return _size().x < NARROW_PX

## The y a compact scene's text starts at: under Exit and Menu.
func text_top() -> float:
	return float(safe[1]) + PAGE_ROW.y + 6.0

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
			if r.end.y > corner_top() + CORNER_TARGET + 1.0:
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
	return _scene_panels().any(func(p): return p.is_visible_in_tree() and p.get_global_rect().intersects(area))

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
	elif id == "touch.close":
		_fire({"id": state["close"][0]})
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

func _refresh(force: bool, for_the_welcome := false) -> void:
	var want: bool = visible_controls() and not state.is_empty() and not state.get("whole_screen", false) and (for_the_welcome or not welcome_due())
	var offered: Array = ["actions", "left", "time", "close"].map(func(row): return state.get(row, []))
	var sig := str([want, offered, _size(), safe, right_look, _turn_on()])
	if sig == signature and not force:
		pad.queue_redraw()
		return
	signature = sig
	shown = want
	for b in buttons:
		(b.node as Node).queue_free()
	buttons = []
	without_room = []
	if want:
		_place_corner()
		_place_actions(state.get("actions", []))
		_place_left_and_time()
	pad.queue_redraw()

func _add_button(id: String, label: String, role: String, at_least := 0.0) -> Button:
	var bn := _make_button(label, role, id)
	bn.size.x = maxf(bn.size.x, at_least)
	buttons.append({"node": bn, "id": id, "role": role, "label": label})
	return bn

func _place_corner() -> void:
	var bn := _add_button("touch.close", str(state["close"][1]), "corner") if state.has("close") else _add_button("touch.menu", "Menu", "corner")
	bn.position = Vector2(_size().x - safe[2] - CORNER_TOP - bn.size.x, corner_top())

## The main action's lower edge: above the turn stick on an upright phone, in the corner otherwise.
func _main_bottom() -> float:
	var foot: float = _size().y - safe[3] - EDGE
	return foot - STICK_R * 2.4 - GAP * 2.0 if state.has("turn") and narrow() else foot

func _place_actions(acts: Array) -> void:
	var role_of := func(a): return str(a[2]) if a.size() > 2 else "game"
	var beside := acts.filter(func(a): return role_of.call(a) in BESIDE_ROLES)
	var main := acts.filter(func(a): return role_of.call(a) in MAIN_ROLES)
	var second := main.slice(1) + acts.filter(func(a): return not role_of.call(a) in MAIN_ROLES + BESIDE_ROLES)
	without_room = second.slice(1).map(func(a): return [a[0], a[1]])
	var right: float = _size().x - safe[2] - EDGE
	var main_top := _main_bottom() - TARGET - 8.0
	var left := right - MAIN_WIDTH
	if not main.is_empty():
		var bn := _add_button(main[0][0], main[0][1], role_of.call(main[0]), MAIN_WIDTH)
		bn.position = Vector2(right - bn.size.x, main_top)
		left = right - bn.size.x
	if not second.is_empty():
		var bn := _add_button(second[0][0], second[0][1], "game" if role_of.call(second[0]) in MAIN_ROLES else role_of.call(second[0]), SECOND_WIDTH)
		bn.position = Vector2(right - bn.size.x, main_top - GAP - bn.size.y)
		left = minf(left, bn.position.x)
	_rest_the_turn_stick()
	_place_beside(beside, left - GAP, main_top + 8.0)

func _rest_the_turn_stick() -> void:
	var from_the_edge := STICK_R * 1.4 if narrow() else MAIN_WIDTH + GAP + STICK_R * 1.5
	rstick_rest = Vector2(_size().x - safe[2] - EDGE - from_the_edge, _fixed_base().y)

func _place_beside(acts: Array, right: float, main_row_top: float) -> void:
	var y := main_row_top
	if state.has("turn") and not narrow():
		y = rstick_rest.y - STICK_R - GAP * 2.0 - TARGET
	var x := right
	for a in acts:
		var bn := _add_button(a[0], a[1], a[2])
		if x - bn.size.x < safe[0] + EDGE:
			x = right
			y -= TARGET + GAP
		bn.position = Vector2(x - bn.size.x, y)
		x -= bn.size.x + GAP

func _place_left_and_time() -> void:
	var foot: float = _size().y - safe[3] - EDGE
	var x: float = safe[0] + EDGE
	for a in state.get("left", []):
		var bn := _add_button(a[0], a[1], "game", SECOND_WIDTH)
		bn.position = Vector2(x, foot - bn.size.y)
		x += bn.size.x + GAP
	var steps: Array = state.get("time", [])
	var wide := steps.size() * (TIME_SLOT.x + 4.0) - 4.0
	var at := Vector2(safe[0] + EDGE, foot - STICK_R * 2.4 - GAP * 2.0 - TIME_SLOT.y) if narrow() else Vector2((_size().x - wide) * 0.5, foot - TIME_SLOT.y)
	for step in steps:
		var bn := _make_button(step[1], "util", step[0])
		bn.size = TIME_SLOT
		bn.position = at
		at.x += TIME_SLOT.x + 4.0
		if step[2]:
			buttons.append({"node": bn, "id": step[0], "role": "util", "label": step[1]})
		else:
			bn.modulate.a = 0.35
			buttons.append({"node": bn, "id": "", "role": "still", "label": step[1]})

const BUTTON_ICON_PX := 21.0
const BUTTON_PAD_PX := Vector2(9.0, 5.0)

func _make_button(text: String, role: String, id: String) -> Button:
	var bn := Button.new()
	bn.text = text
	bn.focus_mode = Control.FOCUS_NONE
	bn.mouse_filter = Control.MOUSE_FILTER_IGNORE     # fingers are hit-tested here by touch index (multitouch), never by mouse emulation
	var big := role in ["primary", "primary_game"]
	var icon_px := BUTTON_ICON_PX + (3.0 if big else 0.0)
	if role == "corner":
		icon_px = 0.0
	else:
		bn.draw.connect(func(): WfMenuIcons.put(bn, WfMenuIcons.of_action(id, text), Vector2(bn.size.x * 0.5, BUTTON_PAD_PX.y + icon_px * 0.5), icon_px, WfReviewGuide.C_TITLE))
	bn.add_theme_font_size_override("font_size", 14 if big else 13)
	var c: Color = WfReviewGuide.C_NEXT if big else (Color("5F5E5A") if role in ["util", "corner"] else (Color("3A8FD6") if role == "hold" else WfReviewGuide.C_NOW))
	var bg := Color(0.07, 0.08, 0.09, 0.78)
	for st in ["normal", "hover", "pressed", "disabled"]:
		var look := WfReviewGuide._box(bg, c, 10, 0)
		look.content_margin_left = BUTTON_PAD_PX.x
		look.content_margin_right = BUTTON_PAD_PX.x
		look.content_margin_top = BUTTON_PAD_PX.y + icon_px
		look.content_margin_bottom = BUTTON_PAD_PX.y
		bn.add_theme_stylebox_override(st, look)
	for ink in ["font_color", "font_hover_color"]:
		bn.add_theme_color_override(ink, WfReviewGuide.C_TITLE)
	root.add_child(bn)
	var h := CORNER_TARGET if role == "corner" else TARGET + (8.0 if big else 0.0)
	bn.size = Vector2(maxf(bn.get_combined_minimum_size().x + 4.0, TARGET if role in ["util", "corner"] else 72.0), h)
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
		if b.role in MAIN_ROLES + ["game", "game_nav", "nav"]:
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
	add_child(panel)

func _layout_panel() -> void:
	panel.layout(safe if primary else [0.0, 0.0, 0.0, PAGE_FOOT_PX], PAGE_ROW if primary else Vector2.ZERO)

func _panel_button(text: String, f: Callable, icon := "dot", spot := "", tone := WfMenuPlace.Tone.PLAIN, note := "") -> WfMenuPlace:
	var place := WfMenuPlace.make(text, icon, spot, note, tone)
	place.focus_mode = Control.FOCUS_NONE
	place.pressed.connect(f)
	return panel.add(place) as WfMenuPlace

func _close_button(text := "Close", f := close_panel) -> void:
	_panel_button(text, f, "close" if text == "Close" else "previous", WfMenuSheet.CLOSE)

func _switch(text: String, f: Callable, icon: String, spot: String, is_on: bool) -> void:
	_panel_button(text, f, icon, spot, WfMenuPlace.Tone.ON if is_on else WfMenuPlace.Tone.OFF)

## Every control on the screen now: what it is called, where it stands and what it does.
func _screen_now() -> Array:
	var out := buttons.filter(func(b): return b.role != "still").map(func(b): return {"id": b.id, "name": b.label, "rect": _rect(b), "icon": WfMenuIcons.of_action(str(b.id), str(b.label)), "what": _what_it_does(str(b.id))})
	var vs := _size()
	var stick_px := Vector2.ONE * STICK_R
	if _turn_on():
		out.push_front({"id": "rstick", "name": "Right thumb", "rect": Rect2(rstick_rest - stick_px, 2.0 * stick_px), "icon": "again", "what": "Turns you. Under Settings it can look around instead."})
	elif I.look_wanted():
		out.push_front({"id": "look", "name": "Drag", "rect": Rect2(vs * Vector2(0.46, 0.32), vs * Vector2(0.4, 0.3)), "icon": "look", "what": "Drag anywhere here to look around."})
	if str(state.get("move", "")) != "":
		out.push_front({"id": "stick", "name": "Left thumb", "rect": Rect2(_fixed_base() - stick_px, 2.0 * stick_px), "icon": "walk" if I.experience != "exterior" else "flight",
			"what": _stick_words()})
	return out

func _stick_words() -> String:
	if state.has("help"):
		return _sentence(str(state["help"][0]).trim_prefix("Left thumb: "))
	return "Walks. Push farther to go faster." if str(state["move"]) == "2d" else "Up and down, along the line or the rungs."

static func _sentence(words: String) -> String:
	return words.left(1).to_upper() + words.substr(1)

func _what_it_does(id: String) -> String:
	if id in ["touch.menu", "touch.close"]:
		return {"touch.menu": "Map, missions, other places, help and settings.", "touch.close": "Back to the game."}[id]
	var what: String = HELP.get(id, I.action(id).get("what", ""))
	for place_name in ["Helm: ", "EVA Operations: ", "Habitat Tour: "]:
		what = what.trim_prefix(place_name)
	return _sentence(what)

func _open(m: String) -> void:
	if mode == "":
		was_paused = get_tree().paused
		seen_screen = _screen_now()
		help_picked = 0
	mode = m
	I.release_touch()
	get_tree().paused = true
	_show_panel()

func close_panel() -> void:
	if mode in ASSIGNMENT_MODES:
		Input.mouse_mode = mouse_before
	mode = ""
	get_tree().paused = was_paused
	panel.visible = false
	signature = ""
	log.append(["close", ""])

## The touch welcome (first launch on a touch-first device): what the thumbs do and the tips preference, all by tapping. It replaces
## the keyboard first launch, which needs a key press; the keyboard and controller bindings stay as they are.
func open_welcome() -> void:
	_refresh(true, true)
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

## The whole ship at a glance (#445), where the ship map can be opened too. `puts_away` closes what it was opened from before the visitor is led on.
func open_glance(puts_away := Callable()) -> void:
	glance = WfGlanceMenu.new()
	glance.before_leading = puts_away
	mouse_before = Input.mouse_mode
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_open("glance")

func glance_fits_here() -> bool:
	return WfGlanceMenu.is_on() and _assignments_fit_here() and WfAssignments.under_way() == ""

func _answered(what_follows: Callable) -> void:
	close_panel()
	what_follows.call()

const DISTANCE_SPOT := "RAM_FACE"

func _list_the_assignments(group := "") -> void:
	var far: bool = group == WfAssignments.DISTANCE
	panel.begin("Distance and speed" if far else "Short missions", WfAssignments.list_words(group), WfDistancePicture.new() if far else WfShipPicture.new())
	for job in WfAssignments.offered(group):
		_panel_button((WfMenuPlace.DONE if WfAssignments.times_done(job["id"]) > 0 else "") + job["title"], _answered.bind(WfAssignments.begin.bind(job["id"])),
			job["icon"], job["at"], WfMenuPlace.Tone.PLAIN, job["asks"])
	if group != "":
		_panel_button("More missions", _open.bind("assignments"), "ship")
	elif not WfAssignments.offered(WfAssignments.DISTANCE).is_empty():
		_panel_button("Distance and speed", _open.bind(WfAssignments.DISTANCE), "distance", DISTANCE_SPOT, WfMenuPlace.Tone.PLAIN, "Five questions about the way ahead")
	if group == "":
		_offer_the_visit("")
	if WfAssignments.under_way() == "":
		_close_button()
	else:
		_close_button("Back", _open.bind("assignment"))

## The kept visit (#442). A mission has to end first, for it runs on a ship of its own.
func _offer_the_visit(spot: String) -> void:
	if _assignments_fit_here() and WfAssignments.under_way() == "":
		_panel_button("Your visit", _open.bind("visit"), "save", spot, WfMenuPlace.Tone.PLAIN, "" if spot != "" else "Continue or start anew")

func _show_your_visit() -> void:
	panel.begin("Your visit", WfWebPage.where_the_visit_is_kept(), WfListPicture.new())
	_panel_button("Continue", close_panel, "run", "list", WfMenuPlace.Tone.MAIN)
	_panel_button("Start anew", _open.bind("anew"), "again", "list")
	_close_button()

func _ask_to_start_anew() -> void:
	panel.begin("Start anew?", "Your place, the voyage, the rings and the missions you did are given up. Your controls stay as they are.", WfListPicture.new())
	_panel_button("Keep my visit", _open.bind("visit"), "previous", "list", WfMenuPlace.Tone.MAIN)
	_panel_button("Yes, start anew", _answered.bind(WfSession.start_anew), "again", "list")
	_close_button()

func _show_the_assignment(with_the_reason: bool) -> void:
	var job := WfAssignments.of(WfAssignments.under_way())
	panel.begin(WfAssignments.title(), WfAssignments.words() + ("\n\n" + WfAssignments.explanation() if with_the_reason else ""),
		WfDistancePicture.new() if WfAssignments.group() == WfAssignments.DISTANCE else WfShipPicture.new(), true)
	panel.map.picture.point_at(job["at"], job["icon"])
	var back := ["End, back to your visit", _answered.bind(WfAssignments.end), "leave"]
	var go_on := ["Go on", close_panel, "run"]
	var first: Array = back if WfAssignments.finished() else go_on
	_panel_button(first[0], first[1], first[2], "", WfMenuPlace.Tone.MAIN)
	if not with_the_reason:
		_panel_button("Why?", _open.bind("reason"), "why")
	else:
		_offer_the_science(WfAssignments.science())
	_panel_button("Start again", _answered.bind(WfAssignments.begin_again), "again")
	_panel_button("Another one", _open.bind("assignments" if WfAssignments.group() == "" else WfAssignments.group()), "tasks")
	var last: Array = go_on if WfAssignments.finished() else back
	_panel_button(last[0], last[1], last[2])

func _offer_the_science(page: Array) -> void:
	if not page.is_empty() and OS.has_feature("web"):
		_panel_button("Science: " + page[1], func(): _js("void window.open(%s, '_blank', 'noopener')" % JSON.stringify("../" + page[0]), null), "science")

func _hand_the_keyboard_the_first_button() -> void:
	var fresh := panel_buttons.places()
	for b in fresh:
		b.focus_mode = Control.FOCUS_ALL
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

## [the control it speaks of, icon, name, what it does]
func _welcome_rows() -> Array:
	var rest := [["touch.menu", "more", "Menu", "Map, missions, other places, help and settings."]]
	if I.context == "helm":
		return [["look", "look", "Drag", "Look around the ship. Two fingers bring it nearer."], ["helm.onward", "course", "Lower right", "The next step of the flight."]] + rest
	if I.experience == "exterior":
		return [["stick", "flight", "Left thumb", "Fly forward, back and sideways. On magnetic boots it walks."], ["rstick", "again", "Right thumb", "Turn."],
			["evaops.go", "course", "Lower right", "What comes next, by itself."]] + rest
	return [["stick", "walk", "Left thumb", "Walk or climb."], ["look", "look", "Right thumb", "Look around."],
		["exc.jump", "hands", "Lower right", "What you can do right here."]] + rest

func _show_panel() -> void:
	panel.visible = true
	match mode:
		"assignments", "distance", "assignment", "reason":
			if mode in ["assignments", "distance"]:
				_list_the_assignments("" if mode == "assignments" else mode)
			else:
				_show_the_assignment(mode == "reason")
			_hand_the_keyboard_the_first_button()
		"visit":
			_show_your_visit()
			_hand_the_keyboard_the_first_button()
		"anew":
			_ask_to_start_anew()
			_hand_the_keyboard_the_first_button()
		"glance":
			glance.show_on(panel, get_tree().current_scene, close_panel, _open.bind("glance"))
			_close_button()
			_hand_the_keyboard_the_first_button()
			glance.hand_the_keyboard_what_matters(panel)
		"welcome":
			panel.begin("Your controls", "Turn your phone for a wider view." if narrow() else "", WfWelcomePicture.new(_size(), seen_screen, _welcome_rows()))
			_panel_button("Start", finish_welcome.bind("SUGGESTED"), "run", "", WfMenuPlace.Tone.MAIN)
			_panel_button("Start with sound", _start_with_sound, "sound")
		"help":
			_show_help()
		"sound":
			show_sound_on(panel, _press_sound_row)
			_back_to("settings")
			_close_button()
		"menu":
			_show_menu()
		"missions":
			_show_missions()
		"places":
			_list("Other places", WfGameMenu.of_group(_offered(), "places"), "menu")
		"settings":
			_show_settings()
		"view":
			_list("View", WfGameMenu.of_group(_offered(), "view"), "settings")
		"more":
			_show_more_settings()
		"controls":
			_show_your_controls()
		"flying", "suit", "drone", "practice":
			_list(WfGameMenu.EXPERT_GROUPS.filter(func(group): return group[0] == mode)[0][2], WfGameMenu.of_group(_offered(), mode), "more")
	_layout_panel.call_deferred()

## What the scene offers beside its buttons, and what found no room on the screen.
func _offered() -> Array:
	var ids := {}
	var out := []
	for item in without_room + state.get("menu", []):
		if not ids.has(item[0]):
			ids[item[0]] = true
			out.append(item)
	return out

func _show_menu() -> void:
	panel.begin("Menu", "", WfListPicture.new())
	var map := WfGameMenu.of_group(_offered(), "map")
	var way := {"map": _menu_pick.bind(map[0][0]) if not map.is_empty() else Callable(), "missions": _open.bind("missions") if _has_missions() else Callable(),
		"places": _open.bind("places") if not WfGameMenu.of_group(_offered(), "places").is_empty() else Callable(), "help": open_help, "settings": _open.bind("settings")}
	if not map.is_empty() and glance_fits_here():
		_panel_button(WfGlanceMenu.NAME, open_glance, WfGlanceMenu.ICON, "map", WfMenuPlace.Tone.PLAIN, WfGlanceMenu.NOTE)
	for line in WfGameMenu.LINES:
		var goes: Callable = way[line[0]]
		var place := _panel_button(line[2], goes if goes.is_valid() else Callable(self, "_stay"), line[1], line[0], WfMenuPlace.Tone.PLAIN,
			line[3] if goes.is_valid() else "End the mission first" if line[0] == "places" and WfAssignments.under_way() != "" else "Not here")
		if not goes.is_valid():
			place.disabled = true
			place.modulate.a = 0.45
	_close_button()

func _stay() -> void:
	pass

func _has_missions() -> bool:
	return _assignments_fit_here() or not WfGameMenu.of_group(_offered(), WfGameMenu.WHAT_ELSE).is_empty()

func _back_to(where: String) -> void:
	_panel_button("Back", _open.bind(where), "previous")

func _list(head: String, items: Array, back: String) -> void:
	panel.begin(head, "", WfListPicture.new())
	_add_choices(items)
	_back_to(back)
	_close_button()

func _add_choices(items: Array) -> void:
	for item in items:
		var words := str(item[1])
		var value := words.get_slice(WfMenuPlace.VALUE_AFTER, 1) if words.contains(WfMenuPlace.VALUE_AFTER) else ""
		_panel_button(words, _menu_pick.bind(str(item[0])), WfMenuIcons.of_action(str(item[0]), words), "list",
			{"on": WfMenuPlace.Tone.ON, "off": WfMenuPlace.Tone.OFF}.get(value, WfMenuPlace.Tone.PLAIN))

func _show_missions() -> void:
	var here := WfGameMenu.of_group(_offered(), WfGameMenu.WHAT_ELSE)
	panel.begin("Missions", "", WfListPicture.new())
	_add_choices(here)
	if _assignments_fit_here():
		_panel_button("Short missions" if WfAssignments.under_way() == "" else "Your mission", open_assignments, "tasks", "list", WfMenuPlace.Tone.PLAIN,
			"A few minutes each" if WfAssignments.under_way() == "" else WfAssignments.title())
	_back_to("menu")
	_close_button()

func _show_help() -> void:
	var screen := WfScreenPicture.new(_size(), seen_screen, [["learn", "lessons", "Once more"]], help_picked)
	screen.tell_picked = func(i: int): help_picked = i
	panel.begin("Help", "Press a control on the small screen to see what it does." if not seen_screen.is_empty() else "", screen)
	_panel_button("Show the first tips again", func(): I.replay_lessons(); close_panel(), "lessons", "learn")
	_back_to("menu")
	_close_button()

func _show_settings() -> void:
	panel.begin("Settings", "", WfListPicture.new())
	var views := WfGameMenu.of_group(_offered(), "view")
	if views.size() == 1:
		_add_choices(views)
	elif not views.is_empty():
		_panel_button("View", _open.bind("view"), "film", "list")
	_switch("Sound: %s" % WfSound.value_text("on"), _open.bind("sound"), "sound" if WfSound.on else "silent", "list", WfSound.on)
	_panel_button("Graphics: %s" % I.quality.setting_label(), func(): I.quality.next_setting(); _show_panel(), "picture", "list")
	_panel_button("Look speed: ×%.2f" % I.touch_look, _cycle_look, "look", "list")
	_switch("Tips: %s" % ("on" if I.preference != "EXPERIENCED" else "off"), _cycle_tips, "tips", "list", I.preference != "EXPERIENCED")
	if bool(_js("!!window.wayfarerCanFull && !document.fullscreenElement", false)):
		_panel_button("Full screen", func(): close_panel(); _js("window.wayfarerFull()", null), "expand", "list")
	_offer_the_visit("list")
	_panel_button("More settings", _open.bind("more" if _expert_groups().size() > 1 else "controls"), "more", "list")
	_back_to("menu")
	_close_button()

func _expert_groups() -> Array:
	return WfGameMenu.EXPERT_GROUPS.filter(func(group): return group[0] == "controls" or not WfGameMenu.of_group(_offered(), group[0]).is_empty())

func _show_more_settings() -> void:
	panel.begin("More settings", "", WfListPicture.new())
	for group in _expert_groups():
		_panel_button(group[2], _open.bind(group[0]), group[1], "list")
	_back_to("settings")
	_close_button()

func _show_your_controls() -> void:
	panel.begin("Your controls", "", WfListPicture.new())
	_panel_button("Stick: %s" % I.touch_stick, _cycle_stick, "stick", "list")
	_panel_button("Touch controls: %s" % I.touch_controls, _cycle_controls, "hands", "list")
	if state.get("turn", []).size() == 4:
		_add_choices([["touch.right", "Right thumb: %s" % ("looks" if right_look else "turns")]])
	_add_choices(WfGameMenu.of_group(_offered(), "controls"))
	if not primary or not Input.get_connected_joypads().is_empty():
		_panel_button("Keyboard and controller", func(): close_panel(); I.overlay.open_codex(), "keys", "list")
	_back_to("more" if _expert_groups().size() > 1 else "settings")
	_close_button()

## The same sound map serves a finger here and the keyboard in the control overlay.
static func show_sound_on(sheet: WfMenuSheet, press: Callable) -> void:
	sheet.begin("Sound", WfSound.ABOUT, WfSoundPicture.new())
	for row in WfSound.ROWS:
		var id: String = row[0]
		var is_on := WfSound.value_text(id) == "on"
		var place := WfMenuPlace.make(WfSound.row_text(row), {"on": "sound" if WfSound.on else "silent", "volume": "volume", "ship": "machines", "suit": "outside", "cue": "music",
			"voice": "voice", "captions": "captions"}[id], id, "", WfMenuPlace.Tone.PLAIN if id == "volume" else WfMenuPlace.Tone.ON if is_on else WfMenuPlace.Tone.OFF)
		place.focus_mode = Control.FOCUS_NONE
		place.pressed.connect(press.bind(id))
		sheet.add(place)

## A line of the menu: close the panel (the scene runs again), then the action reaches the scene like its key.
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
		"places": _scene_panels().filter(func(p): return p is WfMenuSheet and p.is_visible_in_tree()).reduce(func(all, sheet): return all + sheet.map.places(), []).map(
			func(place): var r: Rect2 = place.get_global_rect(); return ["place", place.text, [r.position.x, r.position.y, r.size.x, r.size.y]]),
		"lesson": I.overlay.lesson_now.get("id", "") if I.overlay.card.visible else ""}
	var extra = state.get("probe", null)
	if extra is Callable:
		out["scene"] = extra.call()
	return out

func _publish() -> void:
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.wayfarerTouch = " + JSON.stringify(snapshot()) + ";", true)
