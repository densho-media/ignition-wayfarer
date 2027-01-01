class_name WfFlightStages
extends Panel
## The flight as stages on one strip: a small picture for each, a countdown to the next, what happens now in a sentence, and a slider for how
## fast time runs. The times come from WfFlightRehearsal, everything else from the flight itself. Presentation and commands only.

const PAD_PX := 12.0
const GAP_PX := 8.0
const WIDEST_PX := 980.0
const PICTURES_PX := 78.0
const BARS_PX := 8.0
const PACE_PX := 40.0
const FINGER_PX := 44.0
const PACE_WORDS_PX := 190.0
const BUTTON_PX := 132.0
const FINAL_COUNT_PX := 64
const FINAL_COUNT_PHONE_PX := 52
const SENTENCE_LINE_PX := 20.0
const LIT_SHOWN_S := 3.0
const SHIP_SHARE := Vector2(0.52, 0.34)
const NAMES := {"TOW": "Tow", "CLEAR": "Release", "TURN": "Turn", "BURN": "Engine on", "COAST": "Coast", "FLIP": "Turn round", "BRAKE": "Brake", "PORT": "Arrive"}
const UNTIL := {"CLEAR": "Tugs let go in", "TURN": "Turn begins in", "BURN": "Engine starts in", "COAST": "Engine stops in", "FLIP": "Ship turns round in", "BRAKE": "Braking starts in", "PORT": "Arrival in"}

var pace := HSlider.new()
var rehearsal := WfFlightRehearsal.new()
var final_count := Label.new()
var _of: WfVoyageHelm
var _helm: Node3D
var _title := Label.new()
var _countdown := Label.new()
var _sentence := Label.new()
var _row := Control.new()
var _pace_words := Label.new()
var _pause := Button.new()
var _onward := Button.new()
var _setting_the_slider := false
var _coasts := false

func setup(voyage_helm: WfVoyageHelm, helm: Node3D) -> WfFlightStages:
	_of = voyage_helm
	_helm = helm
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_stylebox_override("panel", WfMenuLook.box(Color(WfMenuLook.SPACE, 0.82), WfMenuLook.LINE, 10))
	for label in [WfMenuLook.words(_title, 17, WfMenuLook.INK), WfMenuLook.words(_countdown, 20, WfMenuLook.CHOSEN), WfMenuLook.words(_sentence, 14, WfMenuLook.QUIET.lightened(0.3)), WfMenuLook.words(_pace_words, 13, WfMenuLook.INK)]:
		add_child(label)
	_countdown.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_sentence.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_pace_words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_pace_words.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_row.draw.connect(_draw_the_row)
	add_child(_row)
	_make_the_slider()
	for button in [_pause, _onward]:
		button.focus_mode = Control.FOCUS_NONE
		button.add_theme_font_size_override("font_size", 14)
		WfMenuLook.dress(button, "speed")
		add_child(button)
	_pause.pressed.connect(func(): _of.act("helm.pause"))
	_onward.pressed.connect(func(): _of.go_on())
	WfMenuLook.words(final_count, FINAL_COUNT_PX, WfMenuLook.CHOSEN)
	final_count.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	final_count.add_theme_constant_override("outline_size", 10)
	final_count.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	helm.texts.add_child(self)
	helm.texts.add_child(final_count)
	return self

func _make_the_slider() -> void:
	pace.min_value = 0
	pace.max_value = WfVoyage.VOYAGE_WARPS.size() - 1
	pace.step = 1
	pace.tick_count = WfVoyage.VOYAGE_WARPS.size()
	pace.ticks_on_borders = true
	pace.focus_mode = Control.FOCUS_NONE
	pace.accessibility_name = "How fast time runs"
	pace.scrollable = false
	var rail := WfMenuLook.box(WfMenuLook.LINE, WfMenuLook.LINE, 3)
	rail.set_content_margin_all(3.0)
	var run := WfMenuLook.box(WfMenuLook.CHOSEN, WfMenuLook.CHOSEN, 3)
	run.set_content_margin_all(3.0)
	pace.add_theme_stylebox_override("slider", rail)
	pace.add_theme_stylebox_override("grabber_area", run)
	pace.add_theme_stylebox_override("grabber_area_highlight", run)
	for look in ["grabber", "grabber_highlight", "grabber_disabled"]:
		pace.add_theme_icon_override(look, _knob())
	pace.value_changed.connect(_pace_chosen)
	add_child(pace)

static func _knob() -> Texture2D:
	var disc := GradientTexture2D.new()
	disc.width = 26
	disc.height = 26
	disc.fill = GradientTexture2D.FILL_RADIAL
	disc.fill_from = Vector2(0.5, 0.5)
	disc.fill_to = Vector2(1.0, 0.5)
	disc.gradient = Gradient.new()
	disc.gradient.offsets = PackedFloat32Array([0.0, 0.62, 0.70, 0.90, 1.0])
	disc.gradient.colors = PackedColorArray([WfMenuLook.CHOSEN, WfMenuLook.CHOSEN, WfMenuLook.SPACE, WfMenuLook.SPACE, Color(WfMenuLook.SPACE, 0.0)])
	return disc

func _pace_chosen(value: float) -> void:
	if not _setting_the_slider:
		_of._command("warp", int(value))

func _voyage() -> WfVoyage:
	return _of.voyage

# ------------------------------------------------------------------------------------------------------------------------------- each frame

func wanted() -> bool:
	return _voyage().phase in WfVoyage.UNDER_WAY + ["TOW"] and _helm.practice == null and _of.preview == null and not _of.menu_open() and not _helm.view_clear

func refresh() -> void:
	var shown := wanted()
	if shown != visible:
		visible = shown
		_helm._layout()
	final_count.visible = shown and _final_words() != ""
	if not shown:
		return
	var voyage := _voyage()
	rehearsal.follow(voyage)
	_coasts = voyage.phase == "COAST" or voyage.log.any(func(entry): return str(entry[2]) == "COAST") or rehearsal.begins.any(func(part): return part[0] == "COAST")
	var stages := stages_of_the_flight()
	_title.text = "Stage %d of %d · %s" % [stages.find(voyage.phase) + 1, stages.size(), _name_now()]
	_countdown.text = countdown_words()
	_sentence.text = what_happens()
	_pace_words.text = pace_words()
	_setting_the_slider = true
	pace.value = voyage.warp_i
	_setting_the_slider = false
	_pause.icon = WfMenuIcons.picture("run" if voyage.paused else "pause")
	_onward.text = _of.thumbs.next_step()
	final_count.text = _final_words()
	_row.queue_redraw()

func stages_of_the_flight() -> Array:
	var from_the_yard: bool = _voyage().last_port.get("texts", {}).get("phase", "") == "MOORED"
	return (["TOW"] if from_the_yard else []) + ["CLEAR", "TURN", "BURN"] + (["COAST"] if _coasts else []) + ["FLIP", "BRAKE", "PORT"]

func seconds_to_the_next() -> float:
	var next := rehearsal.next_part(_voyage().met)
	return float(next[1]) - _voyage().met if not next.is_empty() else NAN

func countdown_words() -> String:
	var left := seconds_to_the_next()
	return "" if is_nan(left) else "%s  %s" % [UNTIL.get(rehearsal.next_part(_voyage().met)[0], "Next part in"), clock_text(left)]

static func clock_text(seconds: float) -> String:
	var whole := int(ceilf(seconds))
	var days := whole / 86400
	var clock := "%d:%02d:%02d" % [whole / 3600 % 24, whole / 60 % 60, whole % 60]
	return "%d d %s" % [days, clock] if days > 0 else clock if whole >= 3600 else "%d:%02d" % [whole / 60, whole % 60]

## The last seconds before the main engine lights run in real time, large in the picture.
func _final_words() -> String:
	var voyage := _voyage()
	if voyage.phase == "TURN" and voyage.turn_t1 - voyage.met <= WfVoyage.FINAL_COUNT_S and voyage.turn_t1 > voyage.met:
		return str(int(ceilf(voyage.turn_t1 - voyage.met)))
	if voyage.phase == "BURN" and voyage.met - voyage.clear_since < WfVoyage.IGNITION_WARP * LIT_SHOWN_S and not voyage.scene_hurried:
		return "Engine on"
	return ""

func _name_now() -> String:
	var voyage := _voyage()
	match voyage.phase:
		"TOW": return "Tugs pull the ship out"
		"CLEAR": return "Released, drifting clear" if stages_of_the_flight()[0] == "TOW" else "Waiting for a clear course"
		"TURN": return "Turning toward %s" % voyage.target_name()
		"BURN": return "Engine on, speeding up"
		"COAST": return "Coasting, engine off"
		"FLIP": return "Turning round"
	return "Braking for %s" % voyage.target_name()

func what_happens() -> String:
	var voyage := _voyage()
	match voyage.phase:
		"TOW": return "Two small tugs pull %s tonnes: %.1f m/s now, and they let go at %d m/s. The engine is locked near the Yard." % [
			WfVoyageHelm._tonnes(voyage.s[6]), _speed_from_the_yard_m_s(), roundi(float(voyage.yard["tow_speed_m_s"]))]
		"CLEAR":
			var far := voyage.yard_distance_m(voyage.sample())
			var clear := float(voyage.yard["standoff_m"])
			if far < clear:
				return "The engine's jet must not hit the Yard. The ship drifts on by itself until the Yard is %s behind: %s now." % [
					WfFlightModel.dist_text(clear), WfFlightModel.dist_text(far)]
			return "%s The ship drifts on until the way is free." % voyage.why_waiting
		"TURN": return "The engine pushes only forward, so the whole ship first turns its bow onto the course."
		"BURN": return "The engine pushes all the time and the ship gets faster and faster: %s km/s now." % WfFlightModel._num(roundf(voyage.target_speed_m_s() / 1000.0))
		"COAST": return "The ship is fast enough. It flies on without the engine and uses no propellant."
		"FLIP": return "The engine pushes only forward. To slow down, the ship turns its engine toward %s." % voyage.target_name()
	return "The engine now pushes against the flight, until the ship stops at %s." % voyage.target_name()

func _speed_from_the_yard_m_s() -> float:
	var smp := _voyage().sample()
	var there := _voyage().yard_state(float(smp["t"]))
	return WfVoyage._length3(smp["v"][0] - there[3], smp["v"][1] - there[4], smp["v"][2] - there[5])

func pace_words() -> String:
	var voyage := _voyage()
	if voyage.paused:
		return "Time stands still"
	var falls_short: bool = _helm.clock_reached.note(voyage.warp()) != ""
	var warp: float = voyage.warp() * (_helm.clock_reached.share if falls_short else 1.0)
	var line := "Real time" if warp == 1.0 else ("1 s shows %s" if WfInput.compact() else "1 second shows %s") % _span_words(warp)
	if voyage.shows_a_scene():
		return line + "\nSlowed to watch"
	return line + ("\nAs fast as this device can" if falls_short else "\nFastest here" if voyage.warp() < voyage.warps()[voyage.warp_i] else "")

static func _span_words(seconds: float) -> String:
	var short := WfInput.compact()
	for unit in [[86400.0, "day", "d"], [3600.0, "hour", "h"], [60.0, "minute", "min"]]:
		if seconds >= unit[0]:
			var many: float = seconds / unit[0]
			var number := "%.1f" % many if many < 10.0 and absf(many - roundf(many)) > 0.05 else str(roundi(many))
			return "%s %s" % [number, unit[2] if short else unit[1] if number == "1" else unit[1] + "s"]
	var number := "%.1f" % maxf(seconds, 0.1) if seconds < 10.0 else str(roundi(seconds))
	return number + (" s" if short else " seconds")

## The part of the picture's height below the strip's upper edge.
func covered_share() -> float:
	var height := get_viewport().get_visible_rect().size.y if is_inside_tree() else 0.0
	return clampf(1.0 - position.y / height, 0.0, 0.5) if visible and height > 0.0 else 0.0

## Where the slider stands on the screen: [x, y, width, height], or [] while there is none.
func pace_slider_area() -> Array:
	var area := pace.get_global_rect()
	return [area.position.x, area.position.y, area.size.x, area.size.y] if pace.is_visible_in_tree() else []

# ---------------------------------------------------------------------------------------------------------------------------------- layout

## Lays the strip out between two edges, standing on `bottom` or hanging from `top`, and gives its height.
func lay_out(left: float, width: float, top: float, bottom := NAN) -> void:
	var compact: bool = WfInput.compact()
	var pad := PAD_PX if not compact else GAP_PX
	var wide := minf(width, WIDEST_PX)
	var inside := wide - 2.0 * pad
	_countdown.add_theme_font_size_override("font_size", 16 if compact else 20)
	_title.add_theme_font_size_override("font_size", 14 if compact else 17)
	_onward.visible = not compact
	_sentence.visible = not compact or _helm.held_upright() or wide >= 420.0
	var y := pad
	var stacked := inside < 480.0
	_title.position = Vector2(pad, y)
	_title.size = Vector2(inside, 22)
	if stacked:
		y += 22.0
	_countdown.position = Vector2(pad, y - (0.0 if stacked else 2.0))
	_countdown.size = Vector2(inside, 24)
	_countdown.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT if stacked else HORIZONTAL_ALIGNMENT_RIGHT
	y += 26.0
	if _sentence.visible:
		_sentence.position = Vector2(pad, y)
		_sentence.size = Vector2(inside, 0)
		y += SENTENCE_LINE_PX * (3.0 if stacked else 2.0 if inside < 860.0 else 1.0) + 6.0
	_row.position = Vector2(pad, y)
	_row.size = Vector2(inside, BARS_PX if compact else PICTURES_PX)
	y += _row.size.y + (2.0 if compact else GAP_PX)
	var tall := FINGER_PX if compact else PACE_PX
	var from := pad
	var to := pad + inside
	_pause.position = Vector2(from, y)
	_pause.size = Vector2(tall, tall)
	from += tall + PAD_PX
	if not compact:
		_onward.position = Vector2(to - BUTTON_PX - 24.0, y)
		_onward.size = Vector2(BUTTON_PX + 24.0, tall)
		to = _onward.position.x - PAD_PX
	var words := minf(PACE_WORDS_PX, (to - from) * 0.42)
	_pace_words.position = Vector2(to - words, y)
	_pace_words.size = Vector2(words, tall)
	pace.position = Vector2(from, y)
	pace.size = Vector2(to - words - PAD_PX - from, tall)
	size = Vector2(wide, y + tall + pad * 0.5)
	position = Vector2(left + (width - wide) * 0.5, top if is_nan(bottom) else bottom - size.y)
	final_count.add_theme_font_size_override("font_size", FINAL_COUNT_PX if not compact else FINAL_COUNT_PHONE_PX)
	final_count.size = Vector2(wide, FINAL_COUNT_PX * 1.4)
	final_count.position = position - Vector2(0, final_count.size.y)

# ------------------------------------------------------------------------------------------------------------------------------ the pictures

func share_of_the_stage() -> float:
	var voyage := _voyage()
	var left := seconds_to_the_next()
	if is_nan(left):
		return 0.0
	var gone := maxf(0.0, voyage.met - voyage.clear_since)
	return gone / maxf(gone + left, 1.0)

func _draw_the_row() -> void:
	var stages := stages_of_the_flight()
	var now := stages.find(_voyage().phase)
	var cell := _row.size.x / stages.size()
	for i in stages.size():
		var area := Rect2(i * cell, 0, cell, _row.size.y)
		var ink := WfMenuLook.CHOSEN if i == now else WfMenuLook.HERE if i < now else WfMenuLook.SHUT
		var bar := Rect2(area.position.x + 2.0, area.end.y - 5.0, cell - 4.0, 4.0)
		_row.draw_rect(bar, WfMenuLook.LINE)
		_row.draw_rect(Rect2(bar.position, Vector2(bar.size.x * (1.0 if i < now else share_of_the_stage() if i == now else 0.0), bar.size.y)), ink)
		if WfInput.compact():
			continue
		if i == now:
			_row.draw_rect(area.grow_individual(-2, 0, -2, -7), Color(WfMenuLook.CHOSEN, 0.10))
		_draw_stage(stages[i], Rect2(area.position, Vector2(cell, area.size.y - 24.0)), share_of_the_stage() if i == now else 0.5, 1.0 if i == now else 0.6)
		WfMenuLook.write(_row, _stage_words(stages, i, now, cell), Vector2(area.get_center().x, area.end.y - 15.0), WfMenuLook.NOTE_PX, WfMenuLook.INK if i == now else ink.lightened(0.1), 0)

func _stage_words(stages: Array, i: int, now: int, room_px: float) -> String:
	var words := "%d %s" % [i + 1, NAMES[stages[i]]]
	var begins := rehearsal.begin_of(stages[i], _voyage().met) if i > now else NAN
	if is_nan(begins):
		return words
	var with_time := "%s · %s" % [words, _short_span(begins - _voyage().met)]
	return with_time if WfMenuLook.size_of(with_time, WfMenuLook.NOTE_PX).x < room_px - 6.0 else words

static func _short_span(seconds: float) -> String:
	if seconds >= 2.0 * 86400.0:
		return "%d d" % roundi(seconds / 86400.0) if seconds < 700.0 * 86400.0 else "%.1f y" % (seconds / 86400.0 / 365.25)
	if seconds >= 2.0 * 3600.0:
		return "%d h" % roundi(seconds / 3600.0)
	return "%d min" % ceili(seconds / 60.0) if seconds >= 60.0 else "%d s" % ceili(seconds)

## One stage in a picture: the flight goes to the right, so a braking ship points to the left.
func _draw_stage(stage: String, area: Rect2, share: float, light: float) -> void:
	var middle := area.get_center()
	var half := area.size * SHIP_SHARE * 0.5
	var line := Color(WfMenuLook.EDGE, light)
	var mark := Color(WfMenuLook.CHOSEN, light)
	match stage:
		"TOW":
			var yard := Rect2(middle - Vector2(area.size.x * 0.36, half.y + 6.0), Vector2(half.x * 2.0 + 8.0, half.y * 2.0 + 12.0))
			_draw_the_yard(yard, line)
			var at := Vector2(yard.get_center().x + lerpf(0.0, area.size.x * 0.12, share), middle.y)
			_draw_the_ship(at, half, 0.0, light)
			for side in [-1.0, 1.0]:
				var tug := at + Vector2(half.x + 12.0, side * 5.0)
				_row.draw_line(at + Vector2(half.x, 0), tug, line, 1.0, true)
				_row.draw_rect(Rect2(tug - Vector2(1, 2), Vector2(7, 4)), mark)
		"CLEAR":
			var yard_x := area.position.x + 8.0
			_draw_the_yard(Rect2(yard_x, middle.y - 7.0, 12.0, 14.0), line)
			var at := Vector2(lerpf(middle.x - 4.0, area.end.x - half.x * 0.8 - 6.0, share), middle.y)
			WfMenuLook.dashes(_row, PackedVector2Array(range(int(yard_x + 15.0), int(at.x - half.x * 0.8), 3).map(func(x): return Vector2(x, middle.y))), line, 1.5, 4.0)
			_draw_the_ship(at, half * 0.8, 0.0, light)
		"TURN":
			_draw_the_ship(middle, half * 0.9, lerpf(0.55, -0.35, share), light)
			_draw_the_turn(middle, area.size.y * 0.46, 0.55, -0.35, mark)
		"BURN":
			_draw_the_ship(middle + Vector2(8, 0), half, 0.0, light)
			_draw_the_jet(middle + Vector2(8.0 - half.x, 0), -1.0, half, mark)
		"COAST":
			_draw_the_ship(middle + Vector2(6, 0), half, 0.0, light)
			for k in 3:
				_row.draw_line(middle + Vector2(-half.x - 6.0 - k * 7.0, 0), middle + Vector2(-half.x - 3.0 - k * 7.0, 0), line, 1.5, true)
		"FLIP":
			_draw_the_ship(middle, half * 0.65, -PI * share, light)
			_draw_the_turn(middle, area.size.y * 0.46, -0.5, -2.7, mark)
		"BRAKE":
			_draw_the_ship(middle - Vector2(8, 0), half, PI, light)
			_draw_the_jet(middle + Vector2(half.x - 8.0, 0), 1.0, half, mark)
		"PORT":
			_row.draw_circle(middle + Vector2(half.x + 4.0, 0), area.size.y * 0.3, Color(WfMenuLook.HERE, 0.45 * light), true, -1.0, true)
			_draw_the_ship(middle - Vector2(half.x * 0.6, 0), half * 0.8, PI, light)

func _draw_the_ship(at: Vector2, half: Vector2, turned: float, light: float) -> void:
	WfShipDrawing.put(_row, Transform2D(turned, at) * WfShipDrawing.fit(Rect2(-half, half * 2.0), false), light * 1.25)

func _draw_the_yard(area: Rect2, ink: Color) -> void:
	_row.draw_polyline(PackedVector2Array([Vector2(area.end.x, area.position.y), area.position, Vector2(area.position.x, area.end.y), area.end]), ink, 1.5, true)

func _draw_the_turn(middle: Vector2, radius: float, from: float, to: float, ink: Color) -> void:
	_row.draw_arc(middle, radius, from, to, 20, ink, 1.5, true)
	var tip := middle + Vector2.from_angle(to) * radius
	var onward := Vector2.from_angle(to - PI / 2.0)
	_row.draw_colored_polygon(PackedVector2Array([tip + onward * 5.0, tip + onward.orthogonal() * 3.5, tip - onward.orthogonal() * 3.5]), ink)

func _draw_the_jet(from: Vector2, way: float, half: Vector2, ink: Color) -> void:
	var long := half.x * 0.9
	_row.draw_polygon(PackedVector2Array([from + Vector2(0, -half.y * 0.35), from + Vector2(way * long, -half.y * 0.9), from + Vector2(way * long, half.y * 0.9), from + Vector2(0, half.y * 0.35)]),
		PackedColorArray([ink, Color(ink, 0.0), Color(ink, 0.0), ink]))
