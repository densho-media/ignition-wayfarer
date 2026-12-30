class_name WfWastePicture
extends WfMachineLoop
## Touch for the waste: the bin fills, the dryer drives the water out, a cold plate turns it back to drops, and the press makes bricks of the
## rest. What came back and what was pressed counts from the moment the panel opened.

enum Station {BIN, DRYER, COLD, TANK, PRESS, BRICKS}

const WIDE := [Vector2(0.1, 0.46), Vector2(0.38, 0.46), Vector2(0.65, 0.2), Vector2(0.9, 0.2), Vector2(0.65, 0.72), Vector2(0.9, 0.72)]
const UPRIGHT := [Vector2(0.5, 0.1), Vector2(0.5, 0.38), Vector2(0.24, 0.63), Vector2(0.24, 0.87), Vector2(0.76, 0.63), Vector2(0.76, 0.87)]
const LEVER_PX := 54.0
const STROKE_S := 2.4
const BRICKS_A_ROW := 4
const ROWS := 3
const TANK_SHOWS_KG := 15.0
const HEAT_WAVES := 4

var _at: Array = []
var _half := Vector2.ZERO

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	var room := within.size - Vector2(0, LEVER_PX + 4.0)
	_at = (UPRIGHT if upright else WIDE).map(func(share): return within.position + room * share)
	_half = Vector2(minf(room.x * 0.15, 64.0), room.y * 0.068) if upright else Vector2(minf(room.x * 0.06, 66.0), room.y * 0.135)
	for place in places:
		if place.spot == LEVER:
			var wide: float = place.wide_needed()
			var middle: float = within.get_center().x if upright else maxf(_at[Station.DRYER].x, within.position.x + wide * 0.5)
			place.lay(Rect2(middle - wide * 0.5, within.end.y - LEVER_PX + 4.0, wide, 46.0))

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	var works: bool = machine.runs() and machine.has_power()
	_pipe(on, Station.BIN, Station.DRYER, WfMachineLook.WET_WASTE, works, now_s)
	_pipe(on, Station.DRYER, Station.COLD, WfMachineLook.VAPOUR, works, now_s)
	_pipe(on, Station.COLD, Station.TANK, WfMachineLook.WATER, works, now_s)
	_pipe(on, Station.DRYER, Station.PRESS, WfMachineLook.PRESSED, works, now_s)
	_pipe(on, Station.PRESS, Station.BRICKS, WfMachineLook.PRESSED, works, now_s)
	var reads := machine.dial()
	var since: Dictionary = machine.since_opened()
	_draw_the_bin(on, reads)
	_draw_the_dryer(on, works, now_s)
	_draw_the_cold_plate(on, works, now_s)
	WfMachineLook.tank(on, _box(Station.TANK), clampf(float(since["won_back"]) / TANK_SHOWS_KG, 0.0, 1.0), WfMenuLook.EDGE)
	_draw_the_press(on, works, now_s)
	_draw_the_bricks(on, floori(float(since["pressed"])))
	_say(on, Station.BIN, "%.0f kg wet" % machine.wet_kg(), WfMachineLook.ink_of(reads))
	_say(on, Station.DRYER, "time waits" if machine.time_waits() else machine.pace_says(), WfMenuLook.QUIET)
	_say(on, Station.COLD, "Cold plate", WfMenuLook.QUIET)
	_say(on, Station.TANK, "%.1f kg water back" % float(since["won_back"]), WfMachineLook.WATER)
	_say(on, Station.PRESS, "Press", WfMenuLook.QUIET)
	_say(on, Station.BRICKS, "%.1f kg pressed" % float(since["pressed"]), WfMachineLook.PRESSED)

func _box(i: int) -> Rect2:
	return Rect2(_at[i] - _half, _half * 2.0)

func _say(on: CanvasItem, i: int, text: String, ink: Color) -> void:
	WfMenuLook.write(on, text, _at[i] + Vector2(0, _half.y + 12.0), WfMenuLook.NAME_PX, ink)

## From the near side of one station to the near side of the next, clear of the words under the first.
func _pipe(on: CanvasItem, from: int, to: int, ink: Color, flows: bool, now_s: float) -> void:
	var starts: Vector2 = _at[from] + (Vector2(0, _half.y + 22.0) if upright else Vector2(_half.x + 4.0, 0))
	var ends: Vector2 = _at[to] - (Vector2(0, _half.y + 4.0) if upright else Vector2(_half.x + 4.0, 0))
	var turn := Vector2(ends.x, starts.y) if upright else Vector2((starts.x + ends.x) * 0.5, starts.y)
	var way := PackedVector2Array([starts, ends])
	if from == Station.DRYER:
		way = PackedVector2Array([starts, turn, ends]) if upright else PackedVector2Array([starts, turn, Vector2(turn.x, ends.y), ends])
	WfMenuLook.flow(on, way, ink, flows, now_s)

func _draw_the_bin(on: CanvasItem, reads: Dictionary) -> void:
	var box := _box(Station.BIN)
	var full := clampf(float(reads["now"]) / float(reads["ends_at"]), 0.0, 1.0)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMachineLook.ink_of(reads), 7, 2), box)
	var lumps := box.grow(-7.0)
	for i in ceili(44 * full):
		var spot := WfMachineLook.scattered(i)
		var deep := 1.0 - full * spot.y
		on.draw_circle(lumps.position + Vector2(spot.x, deep) * lumps.size, 3.0 + 1.6 * WfMachineLook.scattered(i + 7).x, WfMachineLook.WET_WASTE if i % 3 else WfMachineLook.USED_WATER, true, -1.0, true)
	var lid := Vector2(box.get_center().x, box.position.y - 3.0)
	on.draw_line(lid - Vector2(_half.x * 0.8, 0), lid + Vector2(_half.x * 0.8, 0), WfMenuLook.EDGE, 4.0, true)

func _draw_the_dryer(on: CanvasItem, works: bool, now_s: float) -> void:
	var box := _box(Station.DRYER)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.CHOSEN if works else WfMenuLook.WARNING, 14, 2), box)
	WfMenuIcons.put(on, "flame", box.get_center() + Vector2(0, _half.y * 0.35), minf(_half.x, _half.y) * 1.1, WfMenuLook.CHOSEN if works else WfMenuLook.SHUT)
	if not works:
		return
	for i in HEAT_WAVES:
		var x := lerpf(box.position.x, box.end.x, (i + 0.5) / HEAT_WAVES)
		var wave := PackedVector2Array()
		for step in 9:
			wave.append(Vector2(x + 3.0 * sin(step * 0.9 - now_s * 4.0), box.get_center().y - _half.y * (0.25 + 0.6 * step / 8.0)))
		on.draw_polyline(wave, Color(WfMachineLook.VAPOUR, 0.9), 2.0, true)

func _draw_the_cold_plate(on: CanvasItem, works: bool, now_s: float) -> void:
	var box := _box(Station.COLD)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.COOLANT if works else WfMenuLook.EDGE, 7, 2), box)
	WfMenuIcons.put(on, "cold", box.get_center() - Vector2(0, _half.y * 0.25), minf(_half.x, _half.y) * 1.1, WfMenuLook.COOLANT if works else WfMenuLook.SHUT)
	if works:
		for i in 5:
			var falls := WfMachineLook.under_way(i * 3, 5, now_s, 2.0)
			WfMachineLook.drop(on, Vector2(lerpf(box.position.x, box.end.x, (i + 0.5) / 5.0), box.get_center().y + _half.y * (0.3 + 0.5 * falls)), 2.6)

func _draw_the_press(on: CanvasItem, works: bool, now_s: float) -> void:
	var box := _box(Station.PRESS)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE, 7, 2), box)
	var down := 0.5 - 0.5 * cos(TAU * now_s / STROKE_S) if works else 0.0
	var plate_y := box.position.y + _half.y * (0.35 + 0.65 * down)
	on.draw_line(Vector2(box.get_center().x, box.position.y), Vector2(box.get_center().x, plate_y), WfMenuLook.QUIET, 5.0, true)
	on.draw_line(Vector2(box.position.x + 7.0, plate_y), Vector2(box.end.x - 7.0, plate_y), WfMenuLook.INK, 5.0, true)
	on.draw_rect(Rect2(box.position.x + 12.0, plate_y + 3.0, box.size.x - 24.0, box.end.y - 5.0 - plate_y - 3.0), WfMachineLook.PRESSED)

func _draw_the_bricks(on: CanvasItem, count: int) -> void:
	var box := _box(Station.BRICKS)
	on.draw_style_box(WfMenuLook.box(Color.TRANSPARENT, WfMenuLook.EDGE, 4, 1), box)
	var brick := box.size / Vector2(BRICKS_A_ROW, ROWS)
	for i in mini(count, BRICKS_A_ROW * ROWS):
		var corner := Vector2(box.position.x + (i % BRICKS_A_ROW) * brick.x, box.end.y - (1 + i / BRICKS_A_ROW) * brick.y)
		on.draw_rect(Rect2(corner + Vector2.ONE * 1.5, brick - Vector2.ONE * 3.0), WfMachineLook.PRESSED)
