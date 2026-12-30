class_name WfMachineLoop
extends WfMenuPicture
## Touch: the machine and the people it works for on one loop. What the people give off fills their room and goes to the machine; what the machine
## gives back returns. The dial between them shows how much has gathered. The lever stands on the machine.

const LEVER := "lever"
const SPECKS_AT_MOST := 70
const DIAL_FROM := deg_to_rad(150.0)
const DIAL_SWEEP := deg_to_rad(240.0)

var machine: WfMachine
var _room := Rect2()
var _case := Rect2()
var _dial_at := Vector2.ZERO
var _dial_px := 0.0

func _init(of: WfMachine) -> void:
	machine = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	var wide := minf(within.size.x, within.size.y * (0.82 if upright else 2.5))
	area = Rect2(within.position + Vector2((within.size.x - wide) * 0.5, 0), Vector2(wide, within.size.y))
	if upright:
		_dial_px = minf(area.size.x * 0.2, area.size.y * 0.13)
		var tall := (area.size.y - _dial_px * 2.9) * 0.5
		_room = Rect2(area.position, Vector2(area.size.x, tall))
		_case = Rect2(area.position.x, area.end.y - tall, area.size.x, tall)
	else:
		_dial_px = minf(area.size.x * 0.105, area.size.y * 0.3)
		var side := (area.size.x - _dial_px * 3.5) * 0.5
		_case = Rect2(area.position, Vector2(side, area.size.y))
		_room = Rect2(area.end.x - side, area.position.y, side, area.size.y)
	_dial_at = area.get_center()
	for place in places:
		if place.spot == LEVER:
			var lever_wide := minf(place.wide_needed(), _case.size.x - 16.0)
			place.lay(Rect2(_case.get_center().x - lever_wide * 0.5, _case.end.y - 54.0, lever_wide, 46.0))

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	var reads := machine.dial()
	_draw_the_ways(on, now_s)
	_draw_the_case(on, now_s)
	_draw_the_room(on, reads, now_s)
	_draw_the_dial(on, reads)

## The two ways between machine and room, one on each side of the dial: -1 to the machine, 1 back to the people.
func _way(side: float) -> PackedVector2Array:
	var out := _dial_px * 1.32 * side
	var room := Vector2(_dial_at.x + out, _room.end.y) if upright else Vector2(_room.position.x, _dial_at.y + out)
	var case := Vector2(_dial_at.x + out, _case.position.y) if upright else Vector2(_case.end.x, _dial_at.y + out)
	return PackedVector2Array([room, case]) if side < 0.0 else PackedVector2Array([case, room])

func _draw_the_ways(on: CanvasItem, now_s: float) -> void:
	WfMenuLook.flow(on, _way(-1.0), machine.in_ink(), machine.runs(), now_s)
	WfMenuLook.flow(on, _way(1.0), machine.out_ink(), machine.runs(), now_s)

func _draw_the_case(on: CanvasItem, now_s: float) -> void:
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE if machine.runs() else WfMenuLook.WARNING, 14, 2), _case)
	var free := Rect2(_case.position, _case.size - Vector2(0, 58.0))
	machine.draw_heart(on, free.get_center() + Vector2(0, 4.0), maxf(minf(free.size.x, free.size.y) * 0.42, 12.0), now_s)

func _draw_the_room(on: CanvasItem, reads: Dictionary, now_s: float) -> void:
	var ink := WfMachineLook.ink_of(reads)
	on.draw_style_box(WfMenuLook.box(Color(ink, 0.10), ink, 14, 2), _room)
	var head := minf(_room.size.x * 0.088, _room.size.y * 0.17)
	for i in 3:
		WfMachineLook.person(on, Vector2(_room.get_center().x + (i - 1) * head * 3.5, _room.end.y - head * (3.0 if i == 1 else 2.8)), head, machine.people_feel())
	var inside := _room.grow(-8.0)
	for i in int(SPECKS_AT_MOST * clampf(float(reads["now"]) / float(reads["ends_at"]), 0.0, 1.0)):
		var drift := Vector2(sin(now_s * 0.5 + i), cos(now_s * 0.4 + i * 1.7)) * 4.0
		on.draw_circle(inside.position + WfMachineLook.scattered(i) * inside.size + drift, 2.6, ink, true, -1.0, true)
	WfMachineLook.pills(on, machine.also(), Vector2(_room.get_center().x, _room.position.y + 16.0))

func _angle(reads: Dictionary, value: float) -> float:
	return DIAL_FROM + DIAL_SWEEP * clampf(value / float(reads["ends_at"]), 0.0, 1.0)

func _draw_the_dial(on: CanvasItem, reads: Dictionary) -> void:
	var good := _angle(reads, float(reads["good_to"]))
	var bad := _angle(reads, float(reads["bad_from"]))
	var band := _dial_px * 0.17
	on.draw_arc(_dial_at, _dial_px, DIAL_FROM, good, 32, WfMenuLook.AIR, band, true)
	on.draw_arc(_dial_at, _dial_px, good, bad, 32, WfMenuLook.CHOSEN, band, true)
	on.draw_arc(_dial_at, _dial_px, bad, DIAL_FROM + DIAL_SWEEP, 24, WfMenuLook.WARNING, band, true)
	var points_to := Vector2.from_angle(_angle(reads, float(reads["now"])))
	on.draw_line(_dial_at, _dial_at + points_to * _dial_px * 0.84, WfMenuLook.INK, 3.0, true)
	on.draw_circle(_dial_at, _dial_px * 0.1, WfMenuLook.INK, true, -1.0, true)
	WfMenuLook.write(on, reads["says"], _dial_at + Vector2(0, _dial_px * 0.62), WfMenuLook.NAME_PX, WfMenuLook.INK)
	WfMenuLook.write(on, machine.live.pace_in_words(), _dial_at + Vector2(0, _dial_px * 0.62 + 17.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
