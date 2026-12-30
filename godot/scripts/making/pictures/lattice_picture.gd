class_name WfLatticePicture
extends WfMenuPicture
## The sample between the poles of its magnet, with as many field lines as the field is strong, and beside it the way it has gone: warmth to the
## right, field up. Green is where to hold it, red where it locks up.

const SAMPLE_SHARE := 0.42
const GAP_PX := 16.0
const ROWS := 5
const LINES_AT_MOST := 11
const LOOP_STEPS := 48
const HOTTEST_SHOWN_K := 1500.0
const COLD_INK := Color("6f9df0")
const HOT_INK := Color("ffd9a0")

var room

func _init(of: WfMakingRoom) -> void:
	room = of

static func heat_ink(kelvin: float, numbers: Dictionary) -> Color:
	var warm := clampf(inverse_lerp(float(numbers["room_K"]), float(numbers["full_at_K"]), kelvin), 0.0, 1.0)
	var hot := clampf(inverse_lerp(float(numbers["full_at_K"]), float(numbers["locks_up_at_K"]), kelvin), 0.0, 1.0)
	return COLD_INK.lerp(WfMenuLook.CHOSEN, warm).lerp(HOT_INK, hot)

func draw(on: CanvasItem) -> void:
	var parts := WfMakingLook.halves(area, SAMPLE_SHARE, GAP_PX)
	_draw_the_bench(on, parts[0])
	_draw_the_way(on, parts[1])

func _draw_the_bench(on: CanvasItem, within: Rect2) -> void:
	var says := "%d °C · field %s" % [roundi(room.kelvin - 273.15), field_in_words(room.field_T())]
	WfMenuLook.write(on, says, Vector2(within.get_center().x, within.position.y + 10.0), WfMenuLook.NAME_PX, WfMenuLook.INK)
	var free := within.grow_individual(0, -24.0, 0, 0)
	var ink := WfMenuLook.WARNING if room.locked else heat_ink(room.kelvin, room.numbers)
	draw_sample(on, free, ink, room.has_seed, room.field_T() / (float(room.numbers["seed_mT"]) * 0.001 * float(room.numbers["times_at_most"])), 0.0 if room.locked else clampf(inverse_lerp(293.0, 1400.0, room.kelvin), 0.0, 1.0), WfMachineLook.seconds())

static func field_in_words(tesla: float) -> String:
	return "none" if tesla <= 0.0 else "%d mT" % roundi(tesla * 1000.0) if tesla < 1.0 else "%.1f T" % tesla

static func draw_sample(on: CanvasItem, within: Rect2, ink: Color, has_magnet: bool, strength: float, shaking: float, now_s: float) -> void:
	var cell := minf(within.size.x * 0.085, within.size.y * 0.13)
	var middle := within.get_center()
	var half := cell * (ROWS - 1) * 0.5
	if has_magnet:
		_draw_the_field(on, middle, Vector2(within.size.x * 0.5 - 4.0, within.size.y * 0.47), half, strength)
		var pole := Vector2(cell * 0.9, half * 1.5)
		var at := Vector2(minf(half + cell * 1.9, within.size.x * 0.5 - pole.x * 0.5 - 2.0), 0)
		for side in [-1.0, 1.0]:
			var box := Rect2(middle + at * side - pole * 0.5, pole)
			on.draw_style_box(WfMenuLook.box(WfMenuLook.WARNING.darkened(0.4) if side < 0.0 else WfMenuLook.COOLANT.darkened(0.4), WfMenuLook.EDGE, 4, 1), box)
			WfMenuLook.write(on, "N" if side < 0.0 else "S", box.get_center(), WfMenuLook.NOTE_PX, WfMenuLook.INK, 0)
	var spots := []
	for row in ROWS:
		for column in ROWS:
			var trembles := Vector2(sin(now_s * 31.0 + row * 5.0 + column), cos(now_s * 27.0 + column * 3.0 + row)) * cell * 0.13 * shaking
			spots.append(middle + Vector2(column, row) * cell - Vector2.ONE * half + trembles)
	for i in spots.size():
		if i % ROWS < ROWS - 1:
			on.draw_line(spots[i], spots[i + 1], Color(ink, 0.45), 1.6, true)
		if i + ROWS < spots.size():
			on.draw_line(spots[i], spots[i + ROWS], Color(ink, 0.45), 1.6, true)
	for spot in spots:
		on.draw_circle(spot, cell * 0.2, ink, true, -1.0, true)

static func _draw_the_field(on: CanvasItem, middle: Vector2, reach: Vector2, half: float, strength: float) -> void:
	var lines := 1 + int(round((LINES_AT_MOST - 1) * clampf(strength, 0.0, 1.0)))
	for i in lines:
		var off := 0.0 if lines == 1 else lerpf(-1.0, 1.0, float(i) / (lines - 1))
		var line := PackedVector2Array()
		for k in 25:
			var across := k / 12.0 - 1.0
			line.append(middle + Vector2(across * reach.x, off * lerpf(reach.y, half * 0.85, exp(-across * across * 4.0))))
		on.draw_polyline(line, Color(WfMachineLook.GOOD, 0.75), 1.8, true)

func _draw_the_way(on: CanvasItem, within: Rect2) -> void:
	var numbers: Dictionary = room.numbers
	var plot := within.grow_individual(-30.0, -8.0, -8.0, -24.0)
	var spot := func(kelvin: float, times: float) -> Vector2:
		return Vector2(remap(minf(kelvin, HOTTEST_SHOWN_K), 293.0, HOTTEST_SHOWN_K, plot.position.x, plot.end.x), remap(times, 0.0, float(numbers["times_at_most"]) * 1.08, plot.end.y, plot.position.y))
	var green := Rect2(spot.call(float(numbers["hold_from_K"]), 0.0).x, plot.position.y, 0, plot.size.y)
	green.end.x = spot.call(float(numbers["hold_to_K"]), 0.0).x
	on.draw_rect(green, Color(WfMachineLook.GOOD, 0.16))
	if room.has_seed and room.held_s > 0.0:
		on.draw_rect(Rect2(green.position.x, green.end.y - 5.0, green.size.x * minf(room.held_s / float(numbers["hold_s"]), 1.0), 5.0), WfMachineLook.GOOD)
	var red_from: float = spot.call(float(numbers["locks_up_at_K"]), 0.0).x
	on.draw_rect(Rect2(red_from, plot.position.y, plot.end.x - red_from, plot.size.y), Color(WfMenuLook.WARNING, 0.25))
	on.draw_polyline(PackedVector2Array([plot.position, Vector2(plot.position.x, plot.end.y), plot.end]), WfMenuLook.EDGE, 1.6, true)
	for branch in [room.warming, room.cooling]:
		var line := PackedVector2Array()
		for i in LOOP_STEPS + 1:
			var kelvin := lerpf(293.0, float(numbers["locks_up_at_K"]), float(i) / LOOP_STEPS)
			line.append(spot.call(kelvin, 1.0 + (float(numbers["times_at_most"]) - 1.0) * branch.call(kelvin)))
		on.draw_polyline(line, WfMenuLook.LINE, 1.4, true)
	if room.path.size() > 1:
		on.draw_polyline(PackedVector2Array(Array(room.path).map(func(p): return spot.call(p.x, p.y))), WfMenuLook.CHOSEN, 2.4, true)
	on.draw_circle(spot.call(room.kelvin, room.times() if room.has_seed and not room.locked else 0.0), 6.0, WfMenuLook.WARNING if room.locked else WfMenuLook.INK, true, -1.0, true)
	WfMenuLook.write(on, "×%d" % int(numbers["times_at_most"]), Vector2(plot.position.x - 16.0, spot.call(293.0, float(numbers["times_at_most"])).y), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	WfMenuLook.write(on, "field", Vector2(plot.position.x + 24.0, plot.position.y + 8.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	WfMenuLook.write(on, "warmth", Vector2(plot.position.x + 28.0, plot.end.y + 13.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	WfMenuLook.write(on, "hold it here", Vector2(green.get_center().x, plot.end.y + 13.0), WfMenuLook.NOTE_PX, WfMachineLook.GOOD)

static func reason(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	draw_sample(on, within, WfMenuLook.CHOSEN, with_it, 1.0, 0.6, now_s)
