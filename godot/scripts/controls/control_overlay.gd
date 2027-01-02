extends CanvasLayer
## ACI-03..08 (references/ACI_PLAN_2026-10-17.md): the one control UI, owned by the WfInput autoload. Modal parts (the controls
## setup, capture, conflict choice, Control Codex) pause the scene tree so no scene consumes configuration input and nothing
## moves meanwhile; they never time out. Non-modal parts (lesson card, toast, the Controls button) never block play (Tale 26 NAV-TOUR-07).
## Every modal state has a pointer route (buttons) and Esc as a locked way back, so no binding can trap the player (S&E 49 NAV-019).
## CTRL-001: the setup asks the essential actions of the experience one by one, Move forward first ("Which key would you like to use
## to move forward?"), and commits each key on its press; Codex changes commit at once too. Only lesson discovery asks for a second
## press to confirm.

var I: Node                                  # the WfInput autoload (parent)
var state := ""                              # "" | listen | conflict | validate | codex | sound
var mode := ""                               # setup | discover | rebind | add
var queue: Array = []                        # action ids still to capture
var current := ""                            # the action being captured
var candidate := {}
var conflict := {}
var armed := false                           # the capture listens only after every input is released (ignores the opening event)
var message := ""
var message_ok := true
var lesson_now := {}
var setup_exp := ""                          # the experience the setup configures
var setup_done: Array = []                   # the setup's answered actions, for Back
var pending_mod: InputEventKey = null        # a modifier pressed alone: captured on its release (Run on Shift)
var codex_pick := 0                          # index into I.ACTIONS
var codex_tab := "interior"                  # the experience whose actions the Codex shows, or SETTINGS
var codex_scrolled := 0.0
var setting_pick := 0
var codex_return := false                    # a rebind started from the Codex returns to it
var was_paused := false
var events: Array = []                          # [state, event] for the headless check

var dim := ColorRect.new()
var panel := PanelContainer.new()
var col := VBoxContainer.new()
var title := Label.new()
var body := Label.new()
var status := Label.new()
var buttons := HFlowContainer.new()
var sheet := WfMenuSheet.new()                 # the drawn menus: the controls and the sound map
var card := PanelContainer.new()
var card_head := Label.new()
var card_body := Label.new()
var card_chips := HFlowContainer.new()
var body2 := Label.new()                      # a second text block under the hint chips (the preference question)
var hints2 := HFlowContainer.new()
var hints := HFlowContainer.new()             # the keys of the current panel as chips (keyboard route; the buttons are the pointer route)
var toast_label := Label.new()
var toast_box := PanelContainer.new()
var toast_t := 0.0
var card_done_t := 0.0
var stack := VBoxContainer.new()
var corner := HBoxContainer.new()            # beside the page's Exit link (web/play/shell.html, bottom left)
var controls_button := Button.new()          # CTRL-001: the pointer route to the Control Codex in every experience
var sound_button := Button.new()
var sound_pick := 0
var sound_returns_to := ""
var caption_label := Label.new()
var caption_box := PanelContainer.new()

func _ready() -> void:
	I = get_parent()
	layer = 120
	process_mode = Node.PROCESS_MODE_ALWAYS
	dim.color = Color(0, 0, 0, 0.55)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(dim)
	panel.add_theme_stylebox_override("panel", WfReviewGuide._box(Color("17181a"), WfReviewGuide.C_NEXT, 12, 22))
	panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	panel.custom_minimum_size = Vector2(720, 0)
	panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	panel.grow_vertical = Control.GROW_DIRECTION_BOTH
	add_child(panel)
	col.add_theme_constant_override("separation", 10)
	panel.add_child(col)
	add_child(sheet)
	_style(title, 24, WfReviewGuide.C_TITLE)
	_style(body, 16, WfReviewGuide.C_BODY)
	_style(status, 15, WfReviewGuide.C_OK)
	for l in [title, body]:
		col.add_child(l)
	hints.add_theme_constant_override("h_separation", 14)
	hints.add_theme_constant_override("v_separation", 8)
	col.add_child(hints)
	_style(body2, 16, WfReviewGuide.C_BODY)
	col.add_child(body2)
	hints2.add_theme_constant_override("h_separation", 14)
	hints2.add_theme_constant_override("v_separation", 8)
	col.add_child(hints2)
	col.add_child(status)
	buttons.add_theme_constant_override("h_separation", 8)
	buttons.add_theme_constant_override("v_separation", 6)
	col.add_child(buttons)
	card.add_theme_stylebox_override("panel", WfReviewGuide._box(Color(0.05, 0.05, 0.06, 0.92), WfReviewGuide.C_NEXT, 10, 14))
	card.custom_minimum_size = Vector2(420, 0)
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var cc := VBoxContainer.new()
	cc.add_theme_constant_override("separation", 8)
	cc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(cc)
	_style(card_head, 15, WfReviewGuide.C_NEXT)
	_style(card_body, 16, WfReviewGuide.C_BODY)
	card_body.custom_minimum_size = Vector2(380, 0)
	card_chips.add_theme_constant_override("h_separation", 14)
	card_chips.add_theme_constant_override("v_separation", 8)
	for c in [card_head, card_body, card_chips]:
		cc.add_child(c)
	# Lesson card and toast share one stack at the bottom centre, just above the review guide's key bar: the keys are explained
	# where the keys are shown, and the guide's step card (top left) and the scene's panels (top right) stay clear.
	stack.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	stack.offset_bottom = -200
	stack.grow_horizontal = Control.GROW_DIRECTION_BOTH
	stack.grow_vertical = Control.GROW_DIRECTION_BEGIN
	stack.alignment = BoxContainer.ALIGNMENT_END
	stack.add_theme_constant_override("separation", 8)
	stack.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(stack)
	stack.add_child(card)
	_style(toast_label, 16, WfReviewGuide.C_EXPECT)
	toast_label.custom_minimum_size = Vector2(460, 0)
	toast_box.add_theme_stylebox_override("panel", WfReviewGuide._box(Color(0.05, 0.05, 0.06, 0.92), Color("5F5E5A"), 8, 10))
	toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	toast_box.add_child(toast_label)
	stack.add_child(toast_box)
	_style(caption_label, 16, WfReviewGuide.C_TITLE)
	caption_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	caption_label.custom_minimum_size = Vector2(300, 0)
	caption_box.add_theme_stylebox_override("panel", WfReviewGuide._box(Color(0.05, 0.05, 0.06, 0.92), Color("5F5E5A"), 8, 8))
	caption_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	caption_box.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	caption_box.visible = false
	caption_box.add_child(caption_label)
	stack.add_child(caption_box)
	corner.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	corner.offset_left = 84
	corner.offset_bottom = -8
	corner.grow_vertical = Control.GROW_DIRECTION_BEGIN
	corner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	corner.add_theme_constant_override("separation", 8)
	add_child(corner)
	_corner_button(controls_button, "Show and change your controls", open_codex)
	_corner_button(sound_button, "Sound, spoken guidance and captions", open_sound)
	WfSound.changed.connect(_refresh)
	I.bindings_changed.connect(_refresh)
	_show()

func _corner_button(b: Button, tip: String, press: Callable) -> void:
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 15)
	for st in ["normal", "hover", "pressed"]:
		b.add_theme_stylebox_override(st, WfReviewGuide._box(Color(0.05, 0.06, 0.08, 0.86) if st == "normal" else Color("2C2D31"),
			WfReviewGuide.C_NEXT if st != "normal" else Color("3a4652"), 4, 6))
	b.tooltip_text = tip
	b.pressed.connect(press)
	corner.add_child(b)

func _style(l: Label, size: int, c: Color) -> void:
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", c)

func is_modal() -> bool:
	return state != ""

func _enter_modal() -> void:
	if state == "":
		was_paused = get_tree().paused
	get_tree().paused = true

func _leave_modal() -> void:
	state = ""
	mode = ""
	current = ""
	get_tree().paused = was_paused
	_show()
	if I.setup_needed():                             # a Codex change (Clear all, Set up again) left the experience unconfigured
		open_setup(I.experience)

# ---- entry points ---------------------------------------------------------------------------------------------------------------------

## CTRL-001: the controls setup of an experience: its essential actions not configured yet, in setup order (Move forward first).
func open_setup(exp: String) -> void:
	if I.setup_missing(exp).is_empty() or state != "":
		return
	_enter_modal()
	message = ""
	mode = "setup"
	setup_exp = exp
	setup_done = []
	queue = I.setup_missing(exp)
	_next_capture()

func open_discovery(l: Dictionary) -> void:
	_enter_modal()
	message = ""
	mode = "discover"
	lesson_now = l
	queue = l.actions.duplicate()
	_next_capture()

func open_rebind(id: String, add := false) -> void:
	_enter_modal()
	message = ""
	mode = "add" if add else "rebind"
	queue = [id]
	_next_capture()

func open_codex() -> void:
	if state in ["listen", "conflict", "validate"]:
		return                                       # a capture in progress finishes first (its own buttons lead back)
	_enter_modal()
	state = "codex"
	codex_tab = I.experience if WfActionGroups.OF.has(I.experience) else WfActionGroups.OF.keys()[0]
	codex_pick = _codex_ids()[0]                     # the first action: move forward
	codex_scrolled = 0.0
	message = ""
	_show()

func show_lesson(l: Dictionary) -> void:
	lesson_now = l
	card_done_t = 0.0
	_show()

func lesson_done(l: Dictionary) -> void:
	if lesson_now.get("id", "") == l.id:
		card_done_t = 3.0
	_show()

func open_sound() -> void:
	if state in ["listen", "conflict", "validate"]:
		return
	sound_returns_to = state
	_enter_modal()
	state = "sound"
	message = ""
	_show()

func _close_sound() -> void:
	if sound_returns_to == "codex":
		state = "codex"
		_show()
	else:
		_leave_modal()

func toast(text: String) -> void:
	toast_label.text = text
	toast_t = 5.0
	_show_card()

# ---- capture pipeline -----------------------------------------------------------------------------------------------------------------

func _next_capture() -> void:
	candidate = {}
	conflict = {}
	pending_mod = null
	if queue.is_empty():
		if mode == "setup":
			_finish_setup()
		elif mode == "discover":
			_leave_modal()
			show_lesson(lesson_now)
		elif codex_return:
			codex_return = false
			state = "codex"
			_show()
		else:
			_leave_modal()
		return
	current = queue.pop_front()
	state = "listen"
	armed = false
	_show()

## Every essential action has a key: save, apply (assign already did), close and start. A key lost meanwhile is asked again.
func _finish_setup() -> void:
	var missing: Array = I.setup_missing(setup_exp)
	if not missing.is_empty():
		queue = missing
		_next_capture()
		return
	I.save_profile()
	events.append(["setup", "done", setup_exp])
	_leave_modal()
	var keys: Array = I.setup_ids(setup_exp).map(func(i): return "%s %s" % [I.action(i).name, I.label(i, true)])
	toast("Controls saved%s: %s. Change them any time with the Controls button or %s." % [
		"" if I.persistent() and I.storage_ok else " for this visit", ", ".join(keys), I.label("ui.codex")])

## MOB-001 phone / tablet: the lesson card and toast at the top centre (the bottom belongs to the thumbs), every panel within the screen.
func _compact_layout() -> void:
	var vs := get_viewport().get_visible_rect().size
	var narrow := vs.x < 640.0
	var w := minf(400.0, vs.x - 32.0) if narrow else minf(400.0, vs.x * 0.40)
	card.custom_minimum_size.x = w
	card_body.custom_minimum_size.x = w - 30.0
	toast_label.custom_minimum_size.x = w - 20.0
	caption_label.custom_minimum_size.x = minf(300.0, w - 20.0)
	# the first free place: the right column, then the centre, then the left; never over a panel or a touch control. With no
	# room (a phone held sideways with the systems card and the map open) the card waits, hidden, until a panel closes.
	stack.set_anchors_preset(Control.PRESET_TOP_LEFT)
	stack.size = Vector2.ZERO
	var at := _free_spot(stack.get_combined_minimum_size(), vs, narrow)
	stack.modulate.a = 0.0 if at == Vector2.INF else 1.0
	if at != Vector2.INF:
		stack.position = at
	panel.custom_minimum_size.x = minf(720.0, vs.x - 24.0)

## Slides a box of size down each column from the top until it clears every occupied rect; INF if no place is free.
func _free_spot(size: Vector2, vs: Vector2, narrow: bool) -> Vector2:
	var safe: Array = I.touch.safe
	var taken: Array = I.touch.occupied()
	var bottom := vs.y - float(safe[3]) - 8.0
	var right := vs.x - float(safe[2]) - 12.0 - size.x
	var xs := [(vs.x - size.x) * 0.5] if narrow else [right, (vs.x - size.x) * 0.5, float(safe[0]) + 12.0]
	for x in xs:
		var y := float(safe[1]) + 12.0
		while y + size.y <= bottom:
			var r := Rect2(Vector2(x, y), size).grow(4.0)
			var hit := -1.0
			for o in taken:
				if r.intersects(o):
					hit = maxf(hit, (o as Rect2).end.y)
			if hit < 0.0:
				return Vector2(x, y)
			y = hit + 8.0
	return Vector2.INF

## The lesson card is on screen (not waiting for room).
func card_shown() -> bool:
	return card.visible and stack.modulate.a > 0.0

func _process(dt: float) -> void:
	_show_captions()
	if sheet.visible:
		sheet.layout(I.touch.safe if I.compact() else [0.0, 0.0, 0.0, I.touch.PAGE_FOOT_PX], I.touch.PAGE_ROW if I.compact() else Vector2.ZERO)
	if I.compact():
		_compact_layout()
	if state in ["listen", "validate"] and not armed and not Input.is_anything_pressed():
		armed = true
	if toast_t > 0.0:
		toast_t -= dt
		if toast_t <= 0.0:
			toast_label.text = ""
			_show_card()
	if card_done_t > 0.0:
		card_done_t -= dt
		if card_done_t <= 0.0:
			lesson_now = {}
			_show()

func _input(e: InputEvent) -> void:
	if state == "" or e is InputEventMouseMotion or e is InputEventScreenTouch or e is InputEventScreenDrag \
			or e is InputEventMouseButton and e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		return                                       # pointer clicks go to the buttons
	handle(e)
	get_viewport().set_input_as_handled()

## The modal input handler (also driven directly by the headless check).
func handle(e: InputEvent) -> void:
	match state:
		"listen": _on_listen(e)
		"conflict": _on_conflict(e)
		"validate": _on_validate(e)
		"codex": _on_codex(e)
		"sound": _on_sound(e)

func _key(e: InputEvent) -> int:
	return e.keycode if e is InputEventKey and e.pressed and not e.echo else KEY_NONE

func _on_listen(e: InputEvent) -> void:
	if not armed:
		if (e is InputEventKey or e is InputEventJoypadButton) and not e.pressed:
			armed = not Input.is_anything_pressed()
		events.append(["listen", "ignored before release"])
		return
	if mode == "discover" and e.is_action_pressed("ui.confirm") and not e.is_echo():
		_say("Kept %s for %s." % [I.label(current, true), I.action(current).name], true)
		events.append(["listen", "kept"])
		_next_capture()
		return
	var layout: String = I.action(current).layout
	if e is InputEventKey and (e.keycode in MODIFIERS or e.physical_keycode in MODIFIERS):
		if e.pressed and not e.echo:
			pending_mod = e                          # alone it is the key (Shift for Run); with another key it is a modifier
		elif not e.pressed and pending_mod != null:
			var m := pending_mod
			pending_mod = null
			_take(I.capture_modifier(m, layout))
		return
	var d: Dictionary = I.capture_of(e, layout)
	if d.is_empty():
		return
	pending_mod = null
	if d.t == "cancel":
		events.append(["listen", "cancel"])
		if mode == "setup":
			_setup_back()
		else:
			_say("Cancelled: %s stays on %s." % [I.action(current).name, I.label(current, true)], true)
			if mode == "discover":
				queue = []                           # Esc skips the rest of the group: the suggested inputs stay
			_next_capture()
		return
	_take(d)

const MODIFIERS := [KEY_SHIFT, KEY_CTRL, KEY_ALT, KEY_META]

## Setup: Esc or the Back button goes back one step (that action keeps its key and is asked again).
func _setup_back() -> void:
	if setup_done.is_empty():
		_say("Esc goes back a step. Choose a key for %s, or use the buttons below." % str(I.action(current).name).to_lower(), false)
		return
	queue.push_front(current)
	current = setup_done.pop_back()
	state = "listen"
	armed = false
	message = ""
	_show()

## A shared action's keyboard input is its source's: the capture names the source (Move forward, for EVA forward thrust).
func _target(id: String) -> String:
	return I.source_of(id)

func _take(d: Dictionary) -> void:
	candidate = d
	conflict = I.conflict_of(current, d)
	events.append(["listen", "candidate " + I.describe(d) + " " + str(conflict.kind)])
	match str(conflict.kind):
		"reserved":
			_say("%s is still used for %s (%s). Choose another." % [I.describe(d), conflict.what, I.CONTEXTS[conflict.context]], false)
			candidate = {}
			armed = false
			_show()
		"conflict":
			state = "conflict"
			message = ""
			_show()
		_:
			if conflict.kind == "reuse":
				_say("%s also triggers %s, in a context never active at the same time; that is allowed." % [I.describe(d), I.action(conflict.other).name], true)
			else:
				message = ""
			if mode == "discover":
				state = "validate"
				armed = false
				_show()
			else:
				_commit()                            # setup and Codex changes take the key on its first press

func _on_conflict(e: InputEvent) -> void:
	match _key(e):
		KEY_S: _resolve("swap")
		KEY_R: _resolve("replace")
		KEY_ESCAPE, KEY_BACKSPACE: _resolve("cancel")

func _resolve(how: String) -> void:
	events.append(["conflict", how])
	if how == "cancel":
		state = "listen"
		candidate = {}
		armed = false
		_say("Not changed. Press another input.", true)
		return
	var r: Dictionary = I.conflict_of(current, candidate)
	conflict["resolution"] = how
	# Check the outcome before validating: replace must not strip a required action of its last input.
	if how == "swap" and r.get("others", []).size() > 1:
		_say("Swap works with one other action; replace clears %s from all %d." % [I.describe(candidate), r.others.size()], false)
		return
	for other in r.get("others", []):
		if how == "replace" and I.essential(other) and I.has_keyboard(I.bindings[other]) and not I.has_keyboard(I.bindings[other].filter(func(x): return not I.same_input(x, candidate))):
			_say("%s would be left with no key. Choose swap or another key." % I.action(other).name, false)
			return
	if mode == "discover":
		state = "validate"
		armed = false
		_show()
	else:
		_commit()

func _on_validate(e: InputEvent) -> void:
	if not armed:
		if (e is InputEventKey or e is InputEventJoypadButton) and not e.pressed:
			armed = not Input.is_anything_pressed()
		return
	var d: Dictionary = I.capture_of(e, I.action(current).layout)
	if d.is_empty():
		return
	if I.same_input(d, candidate):
		_commit()
	elif d.t == "cancel":
		state = "listen"
		candidate = {}
		armed = false
		_say("Choose again.", true)
	elif d.t == "key" and int(d.k) == KEY_BACKSPACE:
		state = "listen"
		candidate = {}
		armed = false
		_say("Choose again.", true)
	else:
		_say("That was %s. Press %s to confirm it, Backspace to choose again." % [I.describe(d), I.describe(candidate)], false)
	events.append(["validate", I.describe(d)])

func _commit() -> void:
	var r: Dictionary = I.assign(current, candidate, str(conflict.get("resolution", "")), mode == "add")
	events.append(["commit", current, r.ok])
	if not r.ok:
		_say(str(r.why), false)
		state = "listen"
		candidate = {}
		armed = false
		_show()
		return
	_say("%s is now %s." % [I.action(_target(current)).name, I.label(current, true)], true)
	if mode == "setup":
		setup_done.append(current)
	_next_capture()

## Pointer route: keep the input the action has now (setup: a saved key from an earlier visit; discovery: the suggested one).
func use_suggested() -> void:
	if state != "listen":
		return
	if mode == "setup":
		if not I.has_keyboard(I.bindings.get(current, [])):
			return
		I.confirmed[current] = true
		I.save_profile()
		setup_done.append(current)
		_say("%s keeps %s." % [I.action(current).name, I.label(current, true)], true)
		_next_capture()
		return
	_say("%s keeps %s." % [I.action(current).name, I.label(current, true)], true)
	_next_capture()

## Setup: "Use suggested controls" for every essential action still to choose (the player's conscious choice, never a silent default).
func suggest_rest() -> void:
	if mode != "setup":
		return
	var refused: Array = I.suggest_missing(setup_exp)
	events.append(["setup", "suggested", refused])
	if not refused.is_empty():
		_say("Not suggested, the key is already yours elsewhere: %s. Choose a key for it." % ", ".join(refused.map(func(i): return I.action(i).name)), false)
	queue = []
	_next_capture()

## Setup with a controller: play this visit on its inputs (nothing is saved; the keyboard setup returns on the next visit).
func controller_only() -> void:
	I.setup_skipped[setup_exp] = true
	events.append(["setup", "controller"])
	_leave_modal()
	toast("Playing with the controller. The keyboard setup opens on your next visit, or from Controls.")

func _suggested_text() -> String:
	return " ".join(I.setup_missing(setup_exp).map(func(i): return " / ".join(I.default_events(i).filter(func(x): return I._kind(x) == "keyboard").map(func(x): return I.describe(x)))))

# ---- Control Codex (ACI-08) -----------------------------------------------------------------------------------------------------------

const SETTINGS := "settings"

func _codex_tabs() -> Array:
	return WfActionGroups.OF.keys() + [SETTINGS]

## The actions of the shown experience by purpose, moving first: [name, icon, action indices].
func _codex_groups() -> Array:
	if codex_tab == SETTINGS:
		return []
	var index_of := {}
	for i in I.ACTIONS.size():
		index_of.get_or_add(I.ACTIONS[i].id, i)
	return WfActionGroups.of(codex_tab, I.EXPERIENCES[codex_tab].ctx, I.ACTIONS).map(func(group): return [group[0], group[1], group[2].map(func(id): return index_of[id])])

func _codex_ids() -> Array:
	var out := []
	for g in _codex_groups():
		out.append_array(g[2])
	return out

## The action the Codex has selected ("" when closed), for the page state.
func codex_id() -> String:
	return str(I.ACTIONS[codex_pick].id) if state == "codex" and codex_tab != SETTINGS and codex_pick < I.ACTIONS.size() else ""

func _codex_step(d: int) -> void:
	if codex_tab == SETTINGS:
		setting_pick += d
		_show()
		return
	var ids := _codex_ids()
	codex_pick = ids[(maxi(ids.find(codex_pick), 0) + d + ids.size()) % ids.size()]
	_show()

func _codex_step_aside(d: int) -> void:
	if sheet.map.picture is WfActionsPicture:
		_pick(sheet.map.picture.beside_picked(d))

func _show_tab(tab: String) -> void:
	codex_tab = tab
	codex_scrolled = 0.0
	setting_pick = 0
	message = ""
	if not codex_pick in _codex_ids() and tab != SETTINGS:
		codex_pick = _codex_ids()[0]
	_show()

func _turn_tab(d: int) -> void:
	var tabs := _codex_tabs()
	_show_tab(tabs[posmod(tabs.find(codex_tab) + d, tabs.size())])

func _confirm_codex() -> void:
	if codex_tab == SETTINGS:
		_setting_picked().pressed.emit()
	else:
		_rebind_pick()

func _setting_picked() -> WfMenuPlace:
	var settings := sheet.map.places().filter(func(place): return SETTING_LINES.any(func(line): return line[0] == place.spot))
	return settings[posmod(setting_pick, settings.size())]

## Codex keys (modal, so plain keys; the D-pad, A, B and the shoulder buttons of a controller): arrows choose, Confirm changes, Tab the next
## experience and the settings; on an action Insert adds a key, Delete removes one, Backspace takes the suggested one, H hold or toggle;
## A sound, Esc close. Every one is also a button.
func _on_codex(e: InputEvent) -> void:
	var k := _key(e)
	var jb: int = e.button_index if e is InputEventJoypadButton and e.pressed else -1
	if k == KEY_ESCAPE or (e.is_action_pressed("ui.cancel") and not e.is_echo()) or (e.is_action_pressed("ui.codex") and not e.is_echo()):
		_leave_modal()
	elif k == KEY_UP or jb == JOY_BUTTON_DPAD_UP:
		_codex_step(-1)
	elif k == KEY_DOWN or jb == JOY_BUTTON_DPAD_DOWN:
		_codex_step(1)
	elif k == KEY_LEFT or jb == JOY_BUTTON_DPAD_LEFT:
		_codex_step_aside(-1)
	elif k == KEY_RIGHT or jb == JOY_BUTTON_DPAD_RIGHT:
		_codex_step_aside(1)
	elif k == KEY_TAB or jb == JOY_BUTTON_RIGHT_SHOULDER:
		_turn_tab(-1 if I.shifted(e) else 1)
	elif jb == JOY_BUTTON_LEFT_SHOULDER:
		_turn_tab(-1)
	elif k == KEY_A:
		open_sound()
	elif e.is_action_pressed("ui.confirm") and not e.is_echo():
		_confirm_codex()
	elif codex_tab != SETTINGS:
		_change_by_key(k)

func _change_by_key(k: int) -> void:
	match k:
		KEY_BACKSPACE: _restore_pick()
		KEY_DELETE: _remove_pick()
		KEY_INSERT: _add_pick()
		KEY_H: _toggle_hold()

func _on_sound(e: InputEvent) -> void:
	var k := _key(e)
	var jb: int = e.button_index if e is InputEventJoypadButton and e.pressed else -1
	if k == KEY_ESCAPE or (e.is_action_pressed("ui.cancel") and not e.is_echo()):
		_close_sound()
	elif k == KEY_UP or jb == JOY_BUTTON_DPAD_UP:
		_pick_sound_row(sound_pick - 1)
	elif k == KEY_DOWN or jb == JOY_BUTTON_DPAD_DOWN:
		_pick_sound_row(sound_pick + 1)
	elif e.is_action_pressed("ui.confirm") and not e.is_echo():
		_press_sound_row(sound_pick)

func _pick_sound_row(i: int) -> void:
	sound_pick = posmod(i, WfSound.ROWS.size())
	_show()

func _press_sound_row(i: int) -> void:
	sound_pick = i
	WfSound.press(WfSound.ROWS[i][0])

func _toggle_hold() -> void:
	var s: Dictionary = I.ACTIONS[codex_pick]
	if s.kind != "hold":
		_say("%s is a press, not a hold." % s.name, false)
		return
	I.set_toggle(s.id, not I.toggles.has(s.id))
	_say("%s: %s." % [s.name, "one press starts it, the next stops it" if I.toggles.has(s.id) else "hold to keep it going"], true)

static func _next_of(values: Array, v: float) -> float:
	for x in values:
		if x > v + 1e-6:
			return x
	return values[0]

func _cycle_scale() -> void:
	I.ui_scale = _next_of(I.UI_SCALES, I.ui_scale)
	I.apply()
	I.save_profile()
	_say("Text and panels at %d %%." % roundi(I.ui_scale * 100.0), true)

func _cycle_deadzone() -> void:
	I.stick_deadzone = _next_of(I.DEADZONES, I.stick_deadzone)
	I.apply()
	I.save_profile()
	_say("Stick dead zone %.2f: the stick counts only past this deflection." % I.stick_deadzone, true)

func _cycle_sensitivity() -> void:
	I.stick_sensitivity = _next_of(I.SENSITIVITIES, I.stick_sensitivity)
	I.save_profile()
	_say("Stick sensitivity ×%.2f (full speed from %.0f %% deflection; a crew speed never exceeds its limit)." % [I.stick_sensitivity, 100.0 / maxf(I.stick_sensitivity, 1.0)], true)

func _cycle_graphics() -> void:
	I.quality.next_setting()
	_say("Graphics %s: %s" % [I.quality.setting_label(), {"auto": "the 3-D resolution follows the frame time; text stays sharp.",
		"high": "full 3-D resolution and detail.", "medium": "a lighter 3-D resolution and distant detail.",
		"low": "the lightest 3-D resolution and distant detail."}[I.quality.mode]], true)

func _rebind(id: String, add := false) -> void:
	message = ""
	codex_return = true
	mode = "add" if add else "rebind"
	queue = [id]
	_next_capture()

func _add_pick() -> void:
	_rebind(I.ACTIONS[codex_pick].id, true)

## Remove the last keyboard input of the selected action (its controller inputs stay); refused where a key is needed.
func _remove_pick() -> void:
	var id: String = I.ACTIONS[codex_pick].id
	var evs: Array = I.events_of(id)
	var at := -1
	for i in evs.size():
		if I._kind(evs[i]) == "keyboard":
			at = i
	if at < 0:
		_say("%s has no key to remove." % I.action(id).name, false)
		return
	var gone: String = I.describe(evs[at])
	var r: Dictionary = I.remove_input(id, at)
	_say("%s no longer on %s." % [I.action(id).name, gone] if r.ok else str(r.why), r.ok)

func _setup_again() -> void:
	if I.experience == "":
		return
	I.reconfigure(I.experience)
	_leave_modal()                                   # reopens the setup: its actions are no longer configured

func _clear_all() -> void:
	I.clear_all()
	events.append(["codex", "clear all"])
	_leave_modal()                                   # reopens the setup of the running experience
	_say("All your controls are cleared. Choose them again.", true)

func _restore(id: String) -> void:
	var r: Dictionary = I.restore(id)
	_say("%s is on its suggested input: %s." % [I.action(id).name, I.label(id, true)] if r.ok else str(r.why), r.ok)

func _cycle_pref() -> void:
	I.set_preference(I.PREFS[(I.PREFS.find(I.preference) + 1) % 3])
	_show()

# ---- drawing --------------------------------------------------------------------------------------------------------------------------

func _say(text: String, ok: bool) -> void:
	message = text
	message_ok = ok
	_show()

func _refresh() -> void:
	_show()

func _button(text: String, f: Callable, primary := false) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 15)
	var c := WfReviewGuide.C_NEXT if primary else Color("5F5E5A")
	for st in ["normal", "hover", "pressed"]:
		b.add_theme_stylebox_override(st, WfReviewGuide._box(Color("2C2D31") if st != "normal" else Color("232427"), c, 6, 8))
	b.pressed.connect(f)
	buttons.add_child(b)
	return b

const PREF_TEXT := {"PERSONAL": "Personal Induction: you choose the input for each new action when it first appears, then try it.",
	"SUGGESTED": "Suggested Controls (recommended): new actions use sensible defaults with a short tip; change any of them in the Codex.",
	"EXPERIENCED": "Experienced: defaults or your saved profile, no tips. The Codex stays available."}

func _hint(key: String, what: String, role := "now") -> void:
	hints.add_child(WfReviewGuide.chip(key, what, role))

func _stands_beside_a_map() -> bool:
	return get_tree().get_nodes_in_group(WfCornerMap.GROUP).any(func(map): return map.is_visible_in_tree())

func _show() -> void:
	if not is_inside_tree():
		return
	var modal := state != ""
	dim.visible = modal
	sheet.visible = state in ["sound", "codex"]
	panel.visible = modal and not sheet.visible
	sound_button.visible = not modal and I.experience != "" and not I.compact()
	controls_button.visible = sound_button.visible and not _stands_beside_a_map()
	controls_button.text = "Controls  %s" % I.label("ui.codex")
	sound_button.text = "Sound: %s" % WfSound.value_text("on")
	for c in buttons.get_children() + hints.get_children() + hints2.get_children():
		c.queue_free()
	body2.visible = false
	hints2.visible = false
	status.text = message
	status.add_theme_color_override("font_color", WfReviewGuide.C_OK if message_ok else WfReviewGuide.C_BAD)
	status.visible = message != ""
	_show_card()
	I.publish_state()
	if not modal:
		return
	var a: Dictionary = I.action(_target(current)) if current != "" else {}
	match state:
		"listen":
			if mode == "setup":
				_show_setup(a)
			else:
				var head := ("NEW ACTION DISCOVERED\n" if mode == "discover" else ("ADD A KEY\n" if mode == "add" else "CHANGE\n")) + str(a.name).to_upper()
				if mode == "discover" and lesson_now.actions.size() > 1:
					head += "   (%d of %d)" % [lesson_now.actions.find(current) + 1, lesson_now.actions.size()]
				title.text = head
				var shared: Array = I.sharers_of(a.id).map(func(x): return str(I.CONTEXTS[I.action(x).ctx[0]]))
				body.text = "%s\nPress the key or button you want for %s.  Now: %s.%s" % [a.what, str(a.name).to_lower(), I.label_all(current),
					("\nShared: the same key also works in %s." % ", ".join(shared)) if not shared.is_empty() else ""]
				_hint("any key or button", ("add it to %s" if mode == "add" else "use it for %s") % str(a.name).to_lower(), "next")
				if mode == "discover":
					_hint(I.label("ui.confirm"), "keep %s" % I.label(current, true))
				_hint("Esc", "skip this lesson (suggested keys stay)" if mode == "discover" else "cancel", "exit")
				if mode == "discover":
					_button("Keep %s" % I.label(current), use_suggested, true)
				_button("Cancel", func(): handle(_esc()))
		"conflict":
			var names: Array = conflict.others.map(func(o): return I.action(o).name)
			var one: bool = names.size() == 1
			var can_swap: bool = one and I.has_keyboard(I.bindings.get(_target(current), [])) if I._kind(candidate) == "keyboard" else one
			title.text = "%s IS ALREADY IN USE" % I.describe(candidate).to_upper()
			body.text = "%s already does %s, and %s can be needed at the same time as %s." % [
				I.describe(candidate), ", ".join(names), "it" if one else "they", str(a.name).to_lower()]
			if can_swap:
				_hint("S", "swap: %s takes %s" % [names[0], I.label(current, true)], "next")
			_hint("R", "replace: %s %s" % [", ".join(names) if one else "they all", ("loses " if one else "lose ") + I.describe(candidate)], "now" if can_swap else "next")
			_hint("Esc", "cancel, choose another key", "exit")
			if can_swap:
				_button("Swap (S)", _resolve.bind("swap"), true)
			_button("Replace (R)", _resolve.bind("replace"), not can_swap)
			_button("Choose another key (Esc)", _resolve.bind("cancel"))
		"validate":
			title.text = str(a.name).to_upper()
			body.text = "Press it once more, so you know it works."
			_hint(I.describe(candidate), "confirm it for %s" % str(a.name).to_lower(), "next")
			_hint("Backspace", "choose again")
			_button("Choose again", _choose_again)
		"codex":
			_show_codex()
		"sound":
			_show_sound()

## CTRL-001 setup panel: one question per essential action, Move forward first.
func _show_setup(a: Dictionary) -> void:
	title.text = "CONFIGURE YOUR CONTROLS\n%s · %d of %d" % [I.EXPERIENCES[setup_exp].name, setup_done.size() + 1, setup_done.size() + queue.size() + 1]
	var have: bool = I.has_keyboard(I.bindings.get(current, []))
	body.text = "Which key would you like to use to %s?\n%s%s\nPress it now; nothing is timed.%s" % [a.get("ask", str(a.name).to_lower()), a.what,
		"\nThe same key works in every experience." if not I.sharers_of(current).is_empty() else "",
		("\nYour saved key from an earlier visit: %s." % I.label(current, true)) if have else ""]
	if not I.persistent() or not I.storage_ok:
		body2.visible = true
		body2.text = I.storage_text()
	_hint("any key", "becomes %s" % str(a.name).to_lower(), "next")
	_hint("Esc", "back one step" if not setup_done.is_empty() else "never a game key", "exit")
	if have:
		_button("Keep %s" % I.label(current, true), use_suggested, true)
	if not setup_done.is_empty():
		_button("Back", _setup_back)
	var sug := _suggested_text()
	_button("Use suggested controls (%s)" % sug if sug.strip_edges() != "" else "Use suggested controls", suggest_rest)
	if not Input.get_connected_joypads().is_empty() and I.setup_ids(setup_exp).all(func(i): return I.events_of(i).any(func(x): return I._kind(x) == "joypad")):
		_button("Play with the controller", controller_only)

func _show_sound() -> void:
	I.touch.show_sound_on(sheet, func(row: String): _press_sound_row(WfSound.ROWS.map(func(r): return r[0]).find(row)))
	var picked: WfMenuPlace = sheet.map.places()[sound_pick]
	picked.focus_mode = Control.FOCUS_ALL
	picked.grab_focus()
	_add_place("Close" if sound_returns_to != "codex" else "Back", _close_sound, "close" if sound_returns_to != "codex" else "previous", WfMenuSheet.CLOSE)
	sheet.tell_keys("[Up arrow] [Down arrow] choose   [%s] switch   [Esc] %s" % [I.label("ui.confirm"), "back" if sound_returns_to == "codex" else "close"])

func _add_place(text: String, f: Callable, icon: String, spot: String, tone := WfMenuPlace.Tone.PLAIN) -> void:
	var place := WfMenuPlace.make(text, icon, spot, "", tone)
	place.focus_mode = Control.FOCUS_NONE
	place.pressed.connect(f)
	sheet.add(place)

const TAB_ICONS := {"interior": "inside", "exterior": "outside", "helm": "helm", SETTINGS: "settings"}
const SETTING_LINES := [["inputs", "stick", "All controls"], ["read", "lessons", "Reading"], ["pad", "position", "Controller"], ["senses", "look", "See and hear"]]

## The controls as what the player can do (WfActionsPicture), an experience at a time, and the settings on lines.
func _show_codex() -> void:
	var on_settings := codex_tab == SETTINGS
	var picture: WfMenuPicture = WfSettingsPicture.new(SETTING_LINES) if on_settings else WfActionsPicture.new(I, _codex_groups(), codex_pick, codex_scrolled)
	var kept := "" if I.persistent() and I.storage_ok else " Kept for this visit only."
	sheet.begin("Controls", message if message != "" else ("" if on_settings else "What you can do and what it does. Choose an action to change how you do it.") + kept, picture)
	sheet.words.add_theme_color_override("font_color", WfMenuLook.QUIET.lightened(0.25) if message == "" else WfReviewGuide.C_OK if message_ok else WfReviewGuide.C_BAD)
	for tab in _codex_tabs():
		_add_place("Settings" if tab == SETTINGS else I.EXPERIENCES[tab].name, _show_tab.bind(tab), TAB_ICONS[tab], WfActionsPicture.TAB, WfMenuPlace.Tone.MAIN if tab == codex_tab else WfMenuPlace.Tone.PLAIN)
	if on_settings:
		_add_the_settings()
		var picked := _setting_picked()
		picked.focus_mode = Control.FOCUS_ALL
		picked.grab_focus()
	else:
		picture.chosen.connect(_pick)
		picture.moved_to.connect(func(to: float): codex_scrolled = to)
		_add_the_changes(I.ACTIONS[codex_pick])
	_add_place("Close", _leave_modal, "close", WfMenuSheet.CLOSE)
	if not I.compact():
		sheet.tell_keys(_codex_keys())

func _codex_keys() -> String:
	if I.device == "joypad":
		return "[D-pad] choose   [%s] change   [LB] [RB] inside, outside, helm, settings   [%s] close" % [I.label("ui.confirm"), I.label("ui.cancel")]
	return "[Up arrow] [Down arrow] choose   [%s] change   [Tab] inside, outside, helm, settings   [Esc] close" % I.label("ui.confirm")

func _add_the_changes(action: Dictionary) -> void:
	_add_place("Change", _rebind_pick, "settings", WfActionsPicture.PICKED, WfMenuPlace.Tone.MAIN)
	_add_place("Add", _add_pick, "plus", WfActionsPicture.PICKED)
	if I.has_keyboard(I.events_of(action.id)):
		_add_place("Remove", _remove_pick, "minus", WfActionsPicture.PICKED)
	_add_place("Suggested", _restore_pick, "again", WfActionsPicture.PICKED)
	if action.kind == "hold":
		_add_place("Hold or toggle: %s" % ("toggle" if I.toggles.has(action.id) else "hold"), _toggle_hold, "hands", WfActionsPicture.PICKED)

func _add_the_settings() -> void:
	if I.experience != "":
		_add_place("Set up again", _setup_again, "tasks", "inputs")
	_add_place("Suggested for all", _restore_all, "again", "inputs")
	_add_place("Clear all", _clear_all, "close", "inputs")
	_add_place("Text: %d %%" % roundi(I.ui_scale * 100.0), _cycle_scale, "expand", "read")
	_add_place("Lessons: %s" % I.preference.to_lower(), _cycle_pref, "tips", "read")
	_add_place("Replay lessons", _replay, "again", "read")
	_add_place("Dead zone: %.2f" % I.stick_deadzone, _cycle_deadzone, "position", "pad")
	_add_place("Sensitivity: ×%.2f" % I.stick_sensitivity, _cycle_sensitivity, "speed", "pad")
	_add_place("Graphics: %s" % I.quality.setting_label(), _cycle_graphics, "picture", "senses")
	_add_place("Sound: %s" % WfSound.value_text("on"), open_sound, "sound" if WfSound.on else "silent", "senses", WfMenuPlace.Tone.ON if WfSound.on else WfMenuPlace.Tone.OFF)

func _choose_again() -> void:
	state = "listen"
	candidate = {}
	armed = false
	_show()

func _restore_all() -> void:
	I.restore_all()
	_say("Every action is on its suggested input now.", true)

func _replay() -> void:
	I.replay_lessons()
	_say("Lessons will be offered again where they first appear.", true)

func _rebind_pick() -> void:
	_rebind(I.ACTIONS[codex_pick].id)

func _restore_pick() -> void:
	_restore(I.ACTIONS[codex_pick].id)

func _esc() -> InputEventKey:
	var e := InputEventKey.new()
	e.keycode = KEY_ESCAPE
	e.pressed = true
	return e

func _pick(i: int) -> void:
	codex_pick = i
	_show()

func _show_captions() -> void:
	caption_label.text = WfSound.caption_text()
	caption_box.visible = caption_label.text != "" and state == "" and not I.touch.is_modal()

func _show_card() -> void:
	toast_box.visible = toast_label.text != "" and state == ""
	var l := lesson_now
	card.visible = not l.is_empty() and state == ""
	if not card.visible:
		return
	for c in card_chips.get_children():
		c.queue_free()
	var compact: bool = I.compact()
	card_chips.visible = not compact
	if card_done_t > 0.0:
		card_head.text = "LEARNED · %s" % l.title
		card_head.add_theme_color_override("font_color", WfReviewGuide.C_OK)
		card_body.visible = false
		card_chips.add_child(WfReviewGuide.chip(I.label("ui.codex"), "controls and settings" if I.device == "touch" else "change keys any time", "exit"))
		return
	card_head.text = "NEW ACTION · %s" % l.title
	card_head.add_theme_color_override("font_color", WfReviewGuide.C_NEXT)
	card_body.visible = true
	card_body.text = l.text
	if compact:
		card_body.text = I.lesson_try(l)              # MOB-001: one short line on a phone; the buttons it names are on screen
		return
	# one chip per step: amber for the inputs that complete the lesson, blue for the rest, grey for the Codex
	for st in l.steps:
		var ids: Array = st[0]
		card_chips.add_child(WfReviewGuide.chip(" ".join(I.labels(ids)), st[1], "next" if ids.any(func(i): return i in l.proof) else "now"))
	card_chips.add_child(WfReviewGuide.chip(I.label("ui.codex"), "controls and settings" if I.device == "touch" else "change keys", "exit"))
