class_name WfDropPicture
extends WfMachineLoop
## Touch for the water: one marked drop from the shower through the used-water tank, the membranes and the clean tank into a cup. Slime covers the
## membranes, so everything behind them gets slower. The tanks show the ring's own stocks.

enum Station {SHOWER, USED, MEMBRANES, CLEAN, CUP}

const NAMES := ["Shower", "Used water", "Membranes", "Clean water", "Cup"]
const ON_THE_WAY := ["warm from the shower", "waits with the used water", "slips through the membranes", "clean again", "back in a cup"]
const TANK_SHOWS_KG := 400.0
const LEVER_PX := 54.0
const ROUND_S := 13.0
const SLOWEST := 0.12
const LEAVES := 7
const SLIME_SPOTS := 46
const DROP_PX := 7.5

var _at: Array = []                     # the middle of each station
var _half := Vector2.ZERO
var _pace_at := Vector2.ZERO
var _went := 0.0                        # of the way from shower to cup
var _flowed_s := 0.0
var _drawn_s := 0.0

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	var line := Rect2(within.position, within.size - Vector2(0, LEVER_PX + 4.0))
	_at = range(NAMES.size()).map(func(i): return line.position + line.size * (Vector2(0.24, 0.1 + 0.2 * i) if upright else Vector2(0.1 + 0.2 * i, 0.5)))
	_half = Vector2(minf(line.size.x * 0.15, 58.0), line.size.y * 0.062) if upright else Vector2(minf(line.size.x * 0.058, 62.0), line.size.y * 0.25)
	for place in places:
		if place.spot == LEVER:
			var wide: float = place.wide_needed()
			var lever := Rect2(within.get_center().x - wide * 0.5, within.end.y - LEVER_PX + 4.0, wide, 46.0)
			place.lay(lever)
			_pace_at = Vector2(within.end.x - 50.0, lever.position.y - 12.0) if upright else Vector2(lever.end.x + 60.0, lever.get_center().y)

func draw(on: CanvasItem) -> void:
	var flow: float = machine.flow_share()
	_let_it_flow(flow)
	for i in Station.CUP:
		var ink := WfMachineLook.USED_WATER if i < Station.MEMBRANES else WfMachineLook.WATER
		WfMenuLook.flow(on, PackedVector2Array([_edge(i, 1.0), _edge(i + 1, -1.0)]), ink, flow > 0.0, _flowed_s)
	_draw_the_shower(on)
	var held: Dictionary = machine.stocks()
	_draw_a_tank(on, Station.USED, float(held["grey_w"]), WfMachineLook.USED_WATER)
	_draw_the_membranes(on, float(held["slime"]))
	_draw_a_tank(on, Station.CLEAN, float(held["potable"]), WfMachineLook.WATER)
	_draw_the_cup(on)
	_draw_the_words(on, flow, held)
	_draw_the_drop(on)

func _let_it_flow(flow: float) -> void:
	var now_s := WfMachineLook.seconds()
	var since_s := clampf(now_s - _drawn_s, 0.0, 0.1) * maxf(flow, SLOWEST if flow > 0.0 else 0.0)
	_drawn_s = now_s
	_flowed_s += since_s
	_went = fposmod(_went + since_s / ROUND_S, 1.0) if not WfMachineLook.is_calm() else 0.5

func _ahead() -> Vector2:
	return Vector2.DOWN if upright else Vector2.RIGHT

func _edge(i: int, side: float) -> Vector2:
	return _at[i] + _ahead() * side * (_half * _ahead()).length()

func _box(i: int) -> Rect2:
	return Rect2(_at[i] - _half, _half * 2.0)

func _head_px() -> float:
	return minf(_half.x * 0.34, _half.y * 0.36)

func _draw_the_shower(on: CanvasItem) -> void:
	var box := _box(Station.SHOWER)
	var head := _head_px()
	WfMachineLook.person(on, Vector2(box.get_center().x, box.end.y - head * 2.7), head, 0.0)
	var rose := Vector2(box.get_center().x, box.position.y)
	on.draw_line(rose - Vector2(head * 1.5, 0), rose + Vector2(head * 1.5, 0), WfMenuLook.EDGE, 3.0, true)
	for i in 6:
		var falls := WfMachineLook.under_way(i * 5, 6, WfMachineLook.seconds(), 1.6)
		on.draw_circle(rose + Vector2((i - 2.5) * head * 0.55, 3.0 + falls * _half.y * 1.8), 1.8, WfMachineLook.WATER, true, -1.0, true)

func _draw_a_tank(on: CanvasItem, i: int, kg: float, ink: Color) -> void:
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE, 7, 0), _box(i))
	WfMachineLook.tank(on, _box(i), clampf(kg / TANK_SHOWS_KG, 0.0, 1.0), WfMenuLook.EDGE, ink)

func _draw_the_membranes(on: CanvasItem, slime: float) -> void:
	var box := _box(Station.MEMBRANES)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMachineLook.ink_of(machine.dial()), 7, 2), box)
	for i in LEAVES:
		var along := (i + 0.5) / LEAVES
		var from := Vector2(box.position.x + 5.0, lerpf(box.position.y, box.end.y, along)) if upright else Vector2(lerpf(box.position.x, box.end.x, along), box.position.y + 5.0)
		var to := Vector2(box.end.x - 5.0, from.y) if upright else Vector2(from.x, box.end.y - 5.0)
		on.draw_line(from, to, WfMenuLook.QUIET, 1.4, true)
	var inside := box.grow(-6.0)
	for i in ceili(SLIME_SPOTS * minf(slime * 1.6, 1.0)):
		var spot := WfMachineLook.scattered(i)
		on.draw_circle(inside.position + spot * inside.size, 1.6 + 4.6 * sqrt(slime), Color(WfMachineLook.SLIME, 0.8), true, -1.0, true)

func _draw_the_cup(on: CanvasItem) -> void:
	var box := _box(Station.CUP)
	var head := _head_px()
	var person := Vector2(box.get_center().x - head * 0.6, box.end.y - head * 2.7)
	WfMachineLook.person(on, person, head, WfMachineLook.unwell(machine.dial()))
	var cup := Rect2(person + Vector2(head * 1.35, head * 0.1), Vector2.ONE * head * 1.1)
	WfMachineLook.tank(on, cup, 0.7, WfMenuLook.INK)
	on.draw_arc(Vector2(cup.end.x, cup.get_center().y), head * 0.3, -PI * 0.5, PI * 0.5, 12, WfMenuLook.INK, 2.0, true)

func _draw_the_words(on: CanvasItem, flow: float, held: Dictionary) -> void:
	var ink := WfMachineLook.ink_of(machine.dial())
	_say(on, Station.SHOWER, [[NAMES[0], WfMenuLook.INK]])
	_say(on, Station.USED, [[NAMES[1], WfMenuLook.INK], ["%.0f kg" % float(held["grey_w"]), WfMenuLook.QUIET]])
	_say(on, Station.MEMBRANES, [["%d %% flow" % roundi(100.0 * flow), ink], ["%d %% needed" % roundi(100.0 * machine.needed_share()), WfMenuLook.QUIET]])
	_say(on, Station.CLEAN, [[NAMES[3], WfMenuLook.INK], ["%.0f kg, %d days" % [float(held["potable"]), roundi(machine.clean_days())], WfMenuLook.QUIET]])
	_say(on, Station.CUP, [[NAMES[4], WfMenuLook.INK]])
	WfMenuLook.write(on, "time waits" if machine.time_waits() else machine.pace_says(), _pace_at, WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	var study := "%d %% comes back: study value. The ship's own share: OPEN" % roundi(100.0 * machine.recovery())
	if not upright:
		WfMenuLook.write(on, study, Vector2(area.get_center().x, area.position.y + 8.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
		return
	for i in 2:
		var line: String = study.get_slice(". ", i)
		_write_after(on, line, _at[Station.MEMBRANES] + Vector2(_half.x + 12.0, 23.0 + 15.0 * i), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)

## Beside the station on an upright screen, under it on a wide one.
func _say(on: CanvasItem, i: int, lines: Array) -> void:
	for n in lines.size():
		var px := WfMenuLook.NAME_PX if n == 0 else WfMenuLook.NOTE_PX
		if upright:
			_write_after(on, lines[n][0], _at[i] + Vector2(_half.x + 12.0, -10.0 + 16.0 * n), px, lines[n][1])
		else:
			WfMenuLook.write(on, lines[n][0], _at[i] + Vector2(0, _half.y + 13.0 + 16.0 * n), px, lines[n][1])

static func _write_after(on: CanvasItem, text: String, left: Vector2, px: int, ink: Color) -> void:
	WfMenuLook.write(on, text, left + Vector2(WfMenuLook.size_of(text, px).x * 0.5, 0), px, ink)

func _draw_the_drop(on: CanvasItem) -> void:
	var along := _went * (NAMES.size() - 1)
	var before := mini(int(along), NAMES.size() - 2)
	var at: Vector2 = _at[before].lerp(_at[before + 1], along - before)
	WfMachineLook.drop(on, at + Vector2(0, 2.0), DROP_PX, WfMachineLook.USED_WATER if along < Station.MEMBRANES else WfMachineLook.WATER)
	on.draw_arc(at, DROP_PX * 2.1, 0.0, TAU, 32, WfMenuLook.INK, 2.0, true)
	var station := clampi(roundi(along), 0, NAMES.size() - 1)
	var says: String = ON_THE_WAY[station]
	if not upright:
		var wide := WfMenuLook.size_of(says, WfMenuLook.NOTE_PX).x * 0.5 + 4.0
		WfMenuLook.write(on, says, Vector2(clampf(at.x, area.position.x + wide, area.end.x - wide), at.y - _half.y - 12.0), WfMenuLook.NOTE_PX, WfMenuLook.INK)
	elif absf(at.y - _at[station].y) > _half.y:
		_write_after(on, says, at + Vector2(DROP_PX * 2.1 + 10.0, 0), WfMenuLook.NOTE_PX, WfMenuLook.INK)
