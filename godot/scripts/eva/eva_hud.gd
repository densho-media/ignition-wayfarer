class_name WfEvaHud
extends CanvasLayer
## EVA Operations HUD (display only): the task, speed, gas and next stop, warnings and the main keys; every other reading and key opens
## with evaops.details. It reads the scene and never changes it.

var ops
var top: Label
var left: Label
var right: Label
var mid: RichTextLabel                     # rich text: the keys show as coloured chips (WfKeyText)
var keys: RichTextLabel
var card: RichTextLabel
var gauge: WfGasGauge
var corner_map: WfCornerMap
var shows_details := false
var shown := true                          # still pictures switch the readings off
var begun := false                         # until the first input only the opening card stands on the screen
var font_size := 15

const EDGE_PX := 16.0
const PAGE_BUTTONS_PX := 48.0              # the page's Exit link and the Controls button stand in the bottom left corner
const MESSAGE_SHOWN_S := 14.0
const GAS_WARNINGS := {"LOW PROPELLANT": "Your nitrogen is only just enough for the way home.",
	"EMERGENCY ONLY": "Only the emergency nitrogen is left.", "MANEUVERING UNAVAILABLE": "No nitrogen left to fly with."}

func setup(o) -> void:
	ops = o
	# top centre: the task card; below it, left the astronaut and right the drone; bottom left the keys, above them the messages
	card = _rich(Color(1.0, 0.95, 0.75), true)
	card.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	card.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	card.custom_minimum_size = Vector2(820, 0)
	card.offset_left = -410
	card.offset_right = 410
	card.offset_top = 8
	top = _panel(Color(0.95, 0.85, 0.4))
	left = _panel(Color(0.9, 0.95, 1.0))
	right = _panel(Color(0.85, 1.0, 0.95))
	right.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	right.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	right.offset_right = -EDGE_PX
	mid = _rich(Color(1, 1, 1), true)
	mid.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	keys = _rich(Color(0.85, 0.9, 0.95), true)
	gauge = WfGasGauge.new(ops)
	add_child(gauge)
	corner_map = WfCornerMap.new(WfFlightMapGuide.new(ops))
	corner_map.wants_open.connect(ops.do_action.bind("evaops.map"))
	add_child(corner_map)
	if WfInput.compact():
		_compact_layout()
		get_viewport().size_changed.connect(_compact_layout)

func panels() -> Array:
	return [card, left, gauge, mid, corner_map]

func covers() -> Array:
	return (panels() + [keys, right, top]).filter(func(panel): return panel.is_visible_in_tree()).map(func(panel): return panel.get_global_rect())

## MOB-002 phone and tablet layout (MOB-001 compact: one UI px per CSS px): the task card and a short status under the page's Exit row
## (upright: under the touch utility row too), the messages under them on an upright phone and between the thumbs otherwise. The drone
## panel and the key list give way: the touch buttons and More replace them.
func _compact_layout() -> void:
	var t = WfInput.touch
	var sz := get_viewport().get_visible_rect().size
	var x: float = t.safe[0] + t.EDGE
	var map_x: float = sz.x - t.safe[2] - t.EDGE - WfCornerMap.size_here().x
	corner_map.place(Vector2(map_x, t.text_top()))
	var w: float = map_x - x - t.EDGE if t.narrow() else clampf(sz.x * 0.46, 240.0, 440.0)
	for l in [card, mid]:
		l.add_theme_font_size_override("normal_font_size", 14)
	left.add_theme_font_size_override("font_size", 14)
	left.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	card.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
	card.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	for l in [card, left]:
		l.custom_minimum_size = Vector2(w, 0)
		l.size = Vector2(w, 0)
	card.position = Vector2(x, t.text_top())
	top.visible = false
	right.visible = false
	keys.visible = false

func _rich(c: Color, wrap: bool) -> RichTextLabel:
	var l := WfKeyText.label(font_size, c, wrap)
	l.add_theme_stylebox_override("normal", WfKeyText.dark_panel())
	add_child(l)
	return l

func _panel(c: Color) -> Label:
	var l := Label.new()
	l.add_theme_color_override("font_color", c)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	l.add_theme_constant_override("outline_size", 4)
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_stylebox_override("normal", WfKeyText.dark_panel())
	add_child(l)
	return l

func begin() -> void:
	if not begun:
		begun = true
		ops.greet()

func _opens() -> bool:
	return not begun and not ops.airlock.inside() and not ops.scenario.running and not WfInspection.active()

func refresh() -> void:
	visible = shown and not ops.map_is_open()
	if not visible:
		return
	gauge.visible = ops.active == "suit" and not _opens() and not ops.airlock.inside()
	if gauge.visible:
		gauge.watch(_feeding_tank())
	if WfInput.compact():
		_refresh_compact()
		return
	card.text = WfKeyText.rich(_card())
	mid.text = WfKeyText.rich("\n".join(_warnings() + _recent_messages(3 if shows_details else 1 if ops.rail.on() else 2)))
	keys.text = WfKeyText.rich(_keys() if shows_details else _main_keys())
	top.visible = shows_details
	left.visible = not _opens()
	keys.visible = not _opens()
	right.visible = shows_details or not ops.drone_parked and _shows_the_drone()
	if shows_details:
		_refresh_details()
	else:
		left.text = "\n".join(_brief_suit())
		right.text = "\n".join(_brief_drone())
	_place_desktop()

func _place_desktop() -> void:
	var sz := get_viewport().get_visible_rect().size
	var under_card := card.position.y + card.get_combined_minimum_size().y + 8.0
	top.size = Vector2.ZERO
	top.position = Vector2(EDGE_PX, under_card)
	left.size = Vector2.ZERO
	left.position = Vector2(EDGE_PX, under_card if not shows_details else top.position.y + top.get_combined_minimum_size().y + 8.0)
	var under_left := left.position.y + left.get_combined_minimum_size().y + 8.0
	var fits_below := under_left + gauge.size.y < keys.position.y
	gauge.position = Vector2(EDGE_PX, under_left) if fits_below else Vector2(EDGE_PX + left.get_combined_minimum_size().x + 8.0, left.position.y)
	corner_map.place(Vector2(sz.x - EDGE_PX - WfCornerMap.size_here().x, EDGE_PX))
	right.offset_top = corner_map.position.y + corner_map.size.y + 8.0
	right.offset_bottom = right.offset_top
	keys.custom_minimum_size.x = sz.x - 2.0 * EDGE_PX if shows_details else minf(sz.x - 2.0 * EDGE_PX, 1060.0)
	keys.size = Vector2(keys.custom_minimum_size.x, 0)
	keys.position = Vector2(EDGE_PX, sz.y - PAGE_BUTTONS_PX - keys.get_combined_minimum_size().y)
	mid.visible = mid.text != "" and not _opens()
	mid.custom_minimum_size.x = minf(sz.x - 2.0 * EDGE_PX, 820.0)
	mid.size = Vector2(mid.custom_minimum_size.x, 0)
	mid.position = Vector2((sz.x - mid.size.x) * 0.5, keys.position.y - 8.0 - mid.get_combined_minimum_size().y)

func _feeding_tank() -> WfN2Tank:
	if ops.docked:
		return ops.drone_gas
	if ops.backpack.worn:
		return ops.backpack.tank
	return ops.cartridge_seated.tank if ops.cartridge_seated != null else ops.reserve

func _speed_m_s() -> float:
	return ops.rail.hand_speed_m_s if ops.rail.on() else ops.suit.linear_velocity.length()

func _contact() -> String:
	var s: WfEvaBody = ops.suit
	var out := []
	if s.held:
		out.append("boots locked on the transport drone" if ops.transport.riding() else "holding the rail")
	if s.standing:
		out.append("standing" if s.mag_a <= 0.0 else "boots on the hull")
	if s.tether_on:
		out.append("tether %.1f of %.0f m%s" % [s.global_position.distance_to(s.tether_anchor), s.tether_len, " TAUT" if s.tether_taut else ""])
	return ", ".join(out) if not out.is_empty() else "floating free"

func _next_stop() -> String:
	var w: Dictionary = ops.tour.waypoint()
	return "" if w.is_empty() or not ops.tour.touring or ops.transport.engaged() else "Next stop %s, %d m" % [w["label"], roundi(w["distance_m"])]

func _brief_suit() -> Array:
	if ops.rail.on() and ops.active == "suit":
		return [_next_stop()] if _next_stop() != "" else []
	var s: WfEvaBody = ops.suit
	var out := ["ASTRONAUT" + (" · you steer" if ops.active == "suit" and not ops.drone_parked else ""), "Speed %.2f m/s" % _speed_m_s(),
		_sentence(_contact())]
	if ops.active == "suit":
		out.append("Flying: %s (%s changes it)" % [ops.way_to_fly(), ops.key("evaops.assist").trim_prefix("[").trim_suffix("]")])
	if _next_stop() != "":
		out.append(_next_stop())
	return out

func _brief_drone() -> Array:
	var mode: String = "docked on your back" if ops.docked else "waits at the station" if ops.drone_parked else str(ops.dops.name()).to_lower()
	var out := ["DRONE" + (" · you steer" if ops.active == "drone" else ""), _sentence(mode),
		"Nitrogen %.2f kg (%.0f %%)" % [ops.drone_gas.usable(), ops.drone_gas.fraction() * 100.0]]
	if not ops.docked and not ops.drone_parked:
		out.append("%.1f m from you, %.2f m/s" % [ops.drone.global_position.distance_to(ops.suit.global_position), ops.drone.linear_velocity.length()])
	return out

static func _sentence(text: String) -> String:
	return text.left(1).to_upper() + text.substr(1)

func _warnings() -> Array:
	return _hazard_warnings() + _nitrogen_warnings()

func _hazard_warnings() -> Array:
	var w := []
	for k in ["suit", "drone"]:
		var h: Dictionary = ops.hazard_now[k]
		if not h.is_empty():
			w.append("! %s %s: %s (%.1f m)" % ["INSIDE" if h["inside"] else "NEAR", "ASTRONAUT" if k == "suit" else "DRONE", h["label"], maxf(0.0, h["distance"])])
	return w

func _nitrogen_warnings() -> Array:
	var w := []
	var help_is_coming: bool = ops.backpack.worn and ops.refill_drone.on_its_way_here()
	if GAS_WARNINGS.has(ops.suit_status()) and not help_is_coming:
		w.append("! %s %s" % [GAS_WARNINGS[ops.suit_status()], "%s calls your drone with full bottles." % ops.key("evaops.help") if ops.backpack.worn else "Go back to the hatch now."])
	if ops.drone_gas_low():
		w.append("! The drone's nitrogen is only just enough for its way back.")
	if ops.suit.gas_short and not help_is_coming and not GAS_WARNINGS.has(ops.suit_status()):
		w.append("! Your thrusters have no nitrogen left.")
	return w

func _recent_messages(at_most: int) -> Array:
	var fresh: Array = ops.messages.filter(func(m): return ops.t_sim - float(m["at"]) < MESSAGE_SHOWN_S)
	return fresh.slice(maxi(0, fresh.size() - at_most)).map(func(m): return ("" if m["ok"] else "! ") + str(m["t"]))

func _refresh_details() -> void:
	var s: WfEvaBody = ops.suit
	var d: WfEvaBody = ops.drone
	var md: Dictionary = ops.pkg["modes"][ops.frame_mode]
	top.text = "EVA OPERATIONS · %s · %s · %s\nControl: %s · camera %s" % [
		"TRAINING SIMULATION" if ops.training else "OPERATIONAL RULES (FLIGHT_EVA HOLD: simulation only)", md["label"],
		"%.2f g" % float(md["accel_g"]), "ASTRONAUT" if ops.active == "suit" else "DRONE", ops.CAMS[ops.active][ops.cam_mode[ops.active]]]
	if WfSession.flight_line() != "":
		top.text += "\n" + WfSession.flight_line()             # WF-9: the ship flies on while the visitor is outside
	# ---- astronaut
	var feed := "drone vessels (docked; reserve isolated)" if ops.docked else "flight backpack (reserve isolated)" if ops.backpack.worn else ("RC-1 cartridge, then reserve" if ops.cartridge_seated != null else "suit reserve")
	var lines := ["ASTRONAUT %s" % ("< CONTROL" if ops.active == "suit" else ""), "Status: " + ops.suit_status(), "Feed: " + feed]
	if ops.docked:
		lines.append("Dock line N2: %.3f kg usable (%.0f %%)" % [ops.drone_gas.usable(), ops.drone_gas.fraction() * 100.0])
	elif ops.backpack.worn:
		lines.append("Backpack N2: %.2f kg usable (%.0f %%)" % [ops.backpack.tank.usable(), ops.backpack.tank.fraction() * 100.0])
	elif ops.cartridge_seated != null:
		lines.append("Cartridge N2: %.3f kg usable (%.0f %%)" % [ops.cartridge_seated.tank.usable(), ops.cartridge_seated.tank.fraction() * 100.0])
	var floor_kg: float = ops.reserve.usable_full() * float(ops.pkg["rules"]["emergency_floor_fraction"])
	lines.append("Reserve N2: %.3f kg usable (%.0f %%) · emergency floor %.3f kg%s" % [ops.reserve.usable(), ops.reserve.fraction() * 100.0, floor_kg,
		" · ISOLATED" if ops.docked or ops.backpack.worn else ""])
	lines.append("Δv available: %.2f m/s · mass %.1f kg" % [s.dv_left(), s.total_mass()])
	lines.append("Control: %s%s%s" % ["MANUAL" if ops.suit_ctl.mode == WfEvaControl.Mode.MANUAL else "ASSISTED",
		" · att hold" if ops.suit_ctl.attitude_hold and ops.suit_ctl.mode == WfEvaControl.Mode.ASSIST else "", " · pos hold" if ops.suit_ctl.hold_pos else ""])
	lines.append("v rel ship %.3f m/s · rate %.1f °/s" % [_speed_m_s(), rad_to_deg(s.angular_velocity.length())])
	var contact := []
	if s.held:
		contact.append("on the transport drone" if ops.transport.riding() else "holding " + (ops.hold_id if ops.hold_id != "" else "hold"))
	if s.standing:
		contact.append("standing (%.2f g into the surface)" % (s.field_now.length() / 9.80665) if s.mag_a <= 0.0
			else "boots on the walkway (%.0f N pull)" % (s.mag_a * s.total_mass()))
	if s.tether_on:
		contact.append("tether %.1f / %.0f m%s" % [s.global_position.distance_to(s.tether_anchor), s.tether_len, " TAUT" if s.tether_taut else ""])
	lines.append("Contact: " + (", ".join(contact) if not contact.is_empty() else "free"))
	if s.boots != null:
		var b := s.boots
		lines.append("Mag boots %s · L %s · R %s%s%s" % ["ON" if b.armed else "OFF", b.state_name(0), b.state_name(1),
			" · SLIPPING" if b.slipping else "", (" · " + b.blocked) if b.blocked != "" else ""])
	lines.append("Hatch %.1f m · Bow Shield aft face %.1f m" % [s.global_position.distance_to(ops.world.hatch), maxf(0.0, ops.world.face_x(ops.world.radius_of(s.global_position)) - 0.1 - s.global_position.x)])
	if s.gas_short:
		lines.append("!! THRUSTERS STARVED: no gas in the feed")
	left.text = "\n".join(lines)
	# ---- drone
	var dl := ["%s DRONE" % ("CONTROL >" if ops.active == "drone" else ""), "Mode: " + ("DOCKED" if ops.docked else "WAITING AT THE STATION" if ops.drone_parked else ops.dops.name()),
		"N2: %.3f kg usable (%.0f %%)" % [ops.drone_gas.usable(), ops.drone_gas.fraction() * 100.0]]
	if not ops.docked and not ops.drone_parked:
		dl.append("Δv available: %.1f m/s · mass %.2f kg" % [d.dv_left(), d.total_mass()])
		dl.append("Valves: %s (%d live)%s" % ["near-suit set" if d.alloc == ops.a_near else "free flight set", d.alloc.count() - d.alloc.failed.size(),
			" · %d FAILED" % d.alloc.failed.size() if d.alloc.failed.size() > 0 else ""])
		dl.append("v rel ship %.3f m/s · to astronaut %.2f m at %.3f m/s" % [d.linear_velocity.length(), d.global_position.distance_to(s.global_position),
			(d.linear_velocity - s.linear_velocity).length()])
		dl.append("Arms %s · gripper %s%s" % ["deployed" if ops.dops.arms_ready() else ("moving" if ops.dops.arms_t > 0.0 else "stowed"),
			"closed" if ops.dops.gripper_closed else "open", " · holding RC-1 (%.3f kg)" % ops.dops.holding.tank.usable() if ops.dops.holding != null else ""])
		dl.append("Control: " + ("MANUAL" if ops.drone_ctl.mode == WfEvaControl.Mode.MANUAL else "ASSISTED"))
	dl.append("Station rack: %d RC-1 cartridges" % int(ops.world.station["cartridges"]))
	right.text = "\n".join(dl)

## The drone's box waits until there is something to say about it: undocked, steered, or asked for by the training.
func _shows_the_drone() -> bool:
	return not _opens() and (not ops.docked or ops.active == "drone" or ops.scenario.running)

## What the visitor reads first: where they are, how to go, how to fly, how to stop.
func _opening_card() -> String:
	var k = func(id): return ops.key(id)
	if ops.start_kind == "WALKWAY":
		return "ON THE HULL\nMagnets in your boots hold you. %s%s walk · %s%s turn · %s push off · %s all keys" % [k.call("evaops.fwd"),
			k.call("evaops.back"), k.call("evaops.yaw_left"), k.call("evaops.yaw_right"), k.call("evaops.push"), k.call("evaops.details")]
	if ops.tour.touring:
		return "%s\n%s flies you there · or fly yourself: %s%s%s%s move · %s%s turn · %s hold on\n%s%s shows all keys." % [
			ops.tour.header(), k.call("evaops.go"), k.call("evaops.fwd"), k.call("evaops.left"), k.call("evaops.back"), k.call("evaops.right"),
			k.call("evaops.yaw_left"), k.call("evaops.yaw_right"), k.call("evaops.grab"),
			"Let go of the keys and you stop. " if ops.easy.flies(ops.suit_ctl) else "", k.call("evaops.details")]
	return ops.scenario.card()

func _assignment_card() -> String:
	if WfStormPractice.under_way():
		return "%s\n%s" % [WfStormPractice.goal_line().to_upper(), ops.airlock.card() if ops.airlock.has_a_card() else ops.flight_goal.words() if ops.flight_goal.has_words() else ops.tour.card()]
	if WfAssignments.finished():
		return "%s · DONE\n%s\n%s goes on from here." % [WfAssignments.title().to_upper(), WfAssignments.words(), ops.key(WfAssignments.PANEL)]
	return WfDroneRecovery.card(ops) if WfAssignments.running("drone") else WfInspection.card(ops)

func _card() -> String:
	if WfAssignments.under_way() != "":
		return _assignment_card()
	if _opens() and not WfInput.compact():
		return _opening_card()
	if ops.scenario.running:
		return ops.scenario.card()
	if ops.flight_goal.has_words():
		return ops.flight_goal.words()
	if ops.airlock.has_a_card():
		return ops.airlock.card()
	if ops.transport.has_a_card():
		return ops.transport.card()
	if WfInspection.active():
		return WfInspection.card(ops)
	return ops.tour.card() if ops.tour.touring else ops.scenario.card()

## A small screen shows one thing at a time: the next step while there is one, a message while it is read, and the nitrogen when it runs low.
func _refresh_compact() -> void:
	card.text = WfKeyText.rich(_brief_card())
	card.visible = card.text != ""
	if shows_details:
		_refresh_details()
	else:
		left.text = "\n".join(_drone_nitrogen_when_low())
	left.visible = left.text != ""
	mid.text = WfKeyText.rich("\n".join(_hazard_warnings() + _being_read(_nitrogen_warnings()) + _message_being_read()))
	mid.visible = mid.text != "" and not _opens()
	var t = WfInput.touch
	var sz := get_viewport().get_visible_rect().size
	var y: float = t.text_top()
	for panel in [card, left, gauge] + ([mid] if t.narrow() else []):
		if panel.visible:
			if panel != gauge:
				panel.size.y = 0.0
			panel.position = Vector2(t.safe[0] + t.EDGE, y)
			y += panel.get_combined_minimum_size().y + 4.0
	if t.narrow():
		mid.custom_minimum_size.x = left.size.x
		mid.size = Vector2(left.size.x, 0)
		return
	# between the thumbs: right of the move stick, left of where the turn stick rests (it moves with the button columns)
	var x0: float = t.safe[0] + t.EDGE + t.STICK_R * 2.4 + 8.0
	var x1: float = t.rstick_rest.x - t.STICK_R - 8.0 if t.rstick_rest.x > 0.0 else sz.x * 0.6
	var mw := maxf(160.0, x1 - x0)
	mid.custom_minimum_size.x = mw
	mid.size = Vector2(mw, 0)
	mid.position = Vector2(x0, sz.y - 10.0 - mid.get_combined_minimum_size().y)

func _brief_card() -> String:
	if ops.opening.is_on():
		return "This is the Wayfarer. You are outside, at its airlock hatch."
	if WfAssignments.under_way() != "" or ops.airlock.has_a_card() or ops.flight_goal.has_words() or WfInspection.active():
		return _card()
	if ops.scenario.running:
		return ops.scenario.brief()
	if ops.transport.has_a_card():
		return ops.transport.compact_card()
	if not ops.tour.touring:
		return ops.scenario.brief_first_goal() if ops.scenario.first_goal != "" and ops.active == "suit" else ""
	if ops.tour.viewing >= 0 or ops.tour.resting():
		return ops.tour.card()
	if ops.tour.travelling or ops.active != "suit" or not ops.easy.flies(ops.suit_ctl):
		return ""
	return ops.coach.line(ops.tour.checkpoints[ops.tour.suggested]["title"], ops.suit.held, ops.tour.done_count())

const NITROGEN_WORTH_A_LOOK := 0.4

func _drone_nitrogen_when_low() -> Array:
	if ops.active != "drone":
		return []
	var share: float = ops.drone_gas.fraction()
	return ["Nitrogen %.0f %%" % (share * 100.0)] if share < NITROGEN_WORTH_A_LOOK else []

const READ_FROM_S := 1.5
const READ_PER_WORD_S := 0.3
const READ_AT_MOST_S := 8.0

func _message_being_read() -> Array:
	if ops.messages.is_empty():
		return []
	var last: Dictionary = ops.messages[-1]
	return [("" if last["ok"] else "! ") + str(last["t"])] if ops.t_sim - float(last["at"]) < _reads_s(str(last["t"])) else []

func _reads_s(text: String) -> float:
	return minf(READ_FROM_S + READ_PER_WORD_S * text.split(" ").size(), READ_AT_MOST_S)

var _warned_at_s := {}

## A warning that stays true leaves once read and comes back when it has been untrue in between.
func _being_read(warnings: Array) -> Array:
	for text in _warned_at_s.keys():
		if not text in warnings:
			_warned_at_s.erase(text)
	for text in warnings:
		if not _warned_at_s.has(text):
			_warned_at_s[text] = ops.t_sim
	return warnings.filter(func(text): return ops.t_sim - float(_warned_at_s[text]) < _reads_s(text))

func _main_keys() -> String:
	var k = func(id): return ops.key(id)
	if ops.airlock.inside():
		return "%s%s along the rail · %s %s · %s camera · %s all readings and keys" % [k.call("evaops.fwd"), k.call("evaops.back"),
			k.call("evaops.interact"), ops.airlock.use_label().to_lower() if ops.airlock.use_label() != "" else "use", k.call("evaops.camera"), k.call("evaops.details")]
	if ops.transport.riding():
		return "%s camera · %s %s · %s all keys" % [k.call("evaops.camera"), k.call("evaops.fast"), "normal time" if Engine.time_scale > 1.0 else "faster", k.call("evaops.details")]
	var walks: bool = ops.active == "suit" and ops.suit.standing and not ops.suit.held
	var holds: bool = ops.active == "suit" and ops.suit.held
	var parts := [_does(["evaops.fwd", "evaops.left", "evaops.back", "evaops.right"], "walk" if walks else "move"), _does(["evaops.yaw_left", "evaops.yaw_right"], "turn")]
	if not walks and not holds:
		parts += [_does(["evaops.up", "evaops.down"], "up, down"), _does(["evaops.brake"], "brake")]
	if ops.active == "suit" and not walks:
		parts.append(_does(["evaops.grab"], "let go of the rail" if holds else "hold on"))
	if walks or not ops.scenario.running and not ops.backpack.worn:
		parts += [_does(["evaops.boots"], "boots off" if ops.suit.boots.armed else "boots on"), _does(["evaops.push"], "push off")]
	if not ops.scenario.running:
		parts.append(_does(["evaops.exit"], "inside"))
	parts.append(_does(["evaops.details"], "all keys"))
	return " · ".join(parts.filter(func(part): return part != ""))

## "" for what has no key, so the line names only what works.
func _does(ids: Array, what: String) -> String:
	var keys := WfInput.label_together(ids)
	return "%s %s" % [keys, what] if keys != "" else ""

func _keys() -> String:
	var k = func(id): return ops.key(id)
	var t := "%s%s%s%s%s%s move · %s%s%s%s%s%s rotate · %s fine · %s brake · %s easy or real flight · %s astronaut · %s drone · %s camera\n" % [
		k.call("evaops.fwd"), k.call("evaops.back"), k.call("evaops.left"), k.call("evaops.right"), k.call("evaops.up"), k.call("evaops.down"),
		k.call("evaops.pitch_up"), k.call("evaops.pitch_down"), k.call("evaops.yaw_left"), k.call("evaops.yaw_right"), k.call("evaops.roll_left"),
		k.call("evaops.roll_right"), k.call("evaops.fine"), k.call("evaops.brake"), k.call("evaops.assist"), k.call("evaops.astronaut"),
		k.call("evaops.drone"), k.call("evaops.camera")]
	if ops.active == "suit":
		t += "%s grab/release · %s push off · %s tether · %s dock/undock · %s call drone · %s use · %s attitude hold · %s position hold" % [
			k.call("evaops.grab"), k.call("evaops.push"), k.call("evaops.tether"), k.call("evaops.dock"), k.call("evaops.help"), k.call("evaops.interact"),
			k.call("evaops.att_hold"), k.call("evaops.pos_hold")]
	else:
		t += "%s drone mode · %s arms · %s gripper · %s seat/inspect · %s dock/undock · %s position hold" % [k.call("evaops.autopilot"),
			k.call("evaops.arms"), k.call("evaops.gripper"), k.call("evaops.interact"), k.call("evaops.dock"), k.call("evaops.pos_hold")]
	t += "\n%s drift/burn · %s strict/training rules · %s First Flight / free · %s restart · %s checkpoint · %s valve fault · %s back to the walk · right mouse: look" % [
		k.call("evaops.frame"), k.call("evaops.training"), k.call("evaops.scenario"), k.call("evaops.reset"), k.call("evaops.checkpoint"),
		k.call("evaops.fault"), k.call("evaops.exit")]
	if ops.backpack.worn:
		return t.split("\n")[0] + "\n%s fly to the next stop · %s next stop · %s map · %s speed · %s fast/normal time · %s pointer · %s call the drone with full bottles · %s put the backpack back (station)" % [
			k.call("evaops.go"), k.call("evaops.next"), k.call("evaops.map"), k.call("evaops.speed"), k.call("evaops.fast"), k.call("evaops.guide"),
			k.call("evaops.help"), k.call("evaops.backpack")] + "\n%s grab · %s attitude hold · %s position hold · %s restart · %s back to the walk · right mouse: look" % [
			k.call("evaops.grab"), k.call("evaops.att_hold"), k.call("evaops.pos_hold"), k.call("evaops.reset"), k.call("evaops.exit")] \
			+ " · %s fewer readings" % k.call("evaops.details")
	return t + " · %s ship map · %s flight backpack · %s fewer readings" % [k.call("evaops.map"), k.call("evaops.backpack"), k.call("evaops.details")]
