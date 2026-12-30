class_name WfLeakPicture
extends WfMachineLoop
## Touch for the safety kit: the section behind the door, its air and its dust, and in front of the door the people who left it. Dust drifts to the
## hole; that is how a visitor finds it. Schematic, not to scale.

const DUST_AT_MOST := 90
const DUST_TRIP_S := 7.0
const GAP_PX := 16.0
const WALLS_ACROSS := 0.94
const HOLE_PX := 5.0

var _hole := Vector2.ZERO
var _kit: WfSafetyKit

func _init(of: WfSafetyKit) -> void:
	super(of)
	_kit = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	if upright:
		_room = Rect2(area.position, Vector2(area.size.x, area.size.y * 0.5))
		_case = Rect2(area.position.x, _room.end.y + GAP_PX, area.size.x, area.end.y - _room.end.y - GAP_PX)
	else:
		_case = Rect2(area.position, Vector2(area.size.x * 0.36, area.size.y))
		_room = Rect2(_case.end.x + GAP_PX, area.position.y, area.end.x - _case.end.x - GAP_PX, area.size.y)
	_dial_px = minf(_case.size.x * 0.19, (_case.size.y - 66.0) * 0.38)
	_dial_at = Vector2(_case.position.x + _case.size.x * 0.27, _case.position.y + (_case.size.y - 58.0) * 0.5)
	_hole = _wall(int(_kit.leak.state["hole_at"]))
	for place in places:
		if place.spot == LEVER:
			var lever_wide := minf(place.wide_needed(), _case.size.x - 16.0)
			place.lay(Rect2(_case.get_center().x - lever_wide * 0.5, _case.end.y - 54.0, lever_wide, 46.0))
		elif place.spot.begins_with(WfSafetyKit.WALL):
			place.lay_disc(_wall(int(place.spot.trim_prefix(WfSafetyKit.WALL))))

func _wall_wide() -> float:
	return _room.size.x * WALLS_ACROSS / int(_kit.leak.p["wall_panels"])

func _wall(i: int) -> Vector2:
	return Vector2(_room.position.x + _room.size.x * (1.0 - WALLS_ACROSS) * 0.5 + _wall_wide() * (i + 0.5), _room.position.y + _room.size.y * 0.46)

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	var reads := machine.dial()
	_draw_the_section(on, reads, now_s)
	_draw_the_door(on)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE, 14, 2), _case)
	_draw_the_dial(on, reads)
	var head := minf(_case.size.x * 0.046, (_case.size.y - 58.0) * 0.12)
	for i in 3:
		WfMachineLook.person(on, Vector2(_case.position.x + _case.size.x * 0.75 + (i - 1) * head * 3.2, _dial_at.y - head), head, 0.0)

func _draw_the_section(on: CanvasItem, reads: Dictionary, now_s: float) -> void:
	var ink := WfMachineLook.ink_of(reads)
	var left := 1.0 - float(reads["now"]) / _kit.leak.full_oxygen_kpa()
	on.draw_style_box(WfMenuLook.box(Color(ink, 0.14 * left ** 3), ink, 14, 2), _room)
	for i in range(1, int(_kit.leak.p["wall_panels"])):
		var x := (_wall(i).x + _wall(i - 1).x) * 0.5
		on.draw_line(Vector2(x, _room.position.y + 12.0), Vector2(x, _room.end.y - 12.0), WfMenuLook.LINE, 1.2, true)
	var phase: String = _kit.leak.state["phase"]
	var leaks := phase in WfRingLeak.LOSING
	var inside := _room.grow(-12.0)
	for i in DUST_AT_MOST:
		var rests := inside.position + WfMachineLook.scattered(i) * inside.size
		if not leaks:
			on.draw_circle(rests + Vector2(sin(now_s * 0.5 + i), cos(now_s * 0.4 + i * 1.7)) * 3.0, 1.6, Color(WfMenuLook.INK, 0.4), true, -1.0, true)
			continue
		var drawn_in := fposmod(now_s / DUST_TRIP_S + WfMachineLook.scattered(i * 3 + 1).x, 1.0) ** 2
		var at := rests.lerp(_hole, drawn_in)
		on.draw_line(at, at + at.direction_to(_hole) * (3.0 + 11.0 * drawn_in), Color(WfMenuLook.INK, 0.35 + 0.5 * drawn_in), 1.8, true)
	if _kit.is_searching() or phase == "WHOLE" and int(_kit.leak.state["plates"]) == 0:
		return
	_draw_the_hole(on, phase, now_s)

func _draw_the_hole(on: CanvasItem, phase: String, now_s: float) -> void:
	if phase == "WHOLE":
		plate(on, _hole, HOLE_PX * 4.0)
		return
	on.draw_circle(_hole, HOLE_PX, WfMenuLook.SPACE, true, -1.0, true)
	on.draw_arc(_hole, HOLE_PX + 1.0, 0.0, TAU, 24, WfMenuLook.WARNING, 2.0, true)
	if phase == "LEAKING":
		on.draw_arc(_hole, HOLE_PX * (2.4 + 0.5 * sin(now_s * 4.0)), 0.0, TAU, 32, WfMenuLook.WARNING, 2.0, true)
	else:
		var set_share := 1.0 - float(_kit.leak.state["foam_left_s"]) / float(_kit.leak.p["foam_sets_s"])
		foam(on, _hole, HOLE_PX * 4.0 * maxf(set_share, 0.15))

static func foam(on: CanvasItem, at: Vector2, px: float) -> void:
	for i in 7:
		var off := Vector2.from_angle(TAU * i / 6.0) * px * 0.62 if i < 6 else Vector2.ZERO
		on.draw_circle(at + off, px * 0.5, Color(WfMenuLook.SUN, 0.72), true, -1.0, true)
	on.draw_arc(at, px * 0.24, 0.0, TAU, 20, WfMenuLook.WARNING, 1.6, true)

static func plate(on: CanvasItem, at: Vector2, px: float) -> void:
	var sheet := Rect2(at - Vector2.ONE * px, Vector2.ONE * px * 2.0)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.LIFTED, WfMenuLook.INK, 4, 2), sheet)
	for corner in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		on.draw_circle(at + corner * px * 0.68, maxf(px * 0.12, 1.5), WfMenuLook.INK, true, -1.0, true)

func _draw_the_door(on: CanvasItem) -> void:
	var held: bool = _kit.holds_the_door(_kit.leak.kit["doors"][0])
	var ink := WfMenuLook.WARNING if held else WfMachineLook.GOOD
	var between := Vector2(area.get_center().x, _room.end.y + GAP_PX * 0.5) if upright else Vector2(_case.end.x + GAP_PX * 0.5, area.get_center().y)
	var along := Vector2.RIGHT if upright else Vector2.DOWN
	var half := minf(area.size.x, area.size.y) * 0.13
	if held:
		on.draw_line(between - along * half, between + along * half, ink, 6.0, true)
	else:
		on.draw_line(between - along * half, between - along * half * 0.7, ink, 6.0, true)
		on.draw_line(between + along * half * 0.7, between + along * half, ink, 6.0, true)
