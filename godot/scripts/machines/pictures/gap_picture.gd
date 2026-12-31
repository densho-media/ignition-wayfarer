class_name WfGapPicture
extends WfMenuPicture
## Touch at the control post of a ring exit: both rings from the side, with the gap between them. The visitor's own ring stands still for whoever
## stands on it, so all of the turning is seen on the other one. The suited visitor stands on the own roof or looks into the gap.

const LEVER_ROOM_PX := 56.0
const RIBS := 7
const RIB_PASSES_S := 0.7
const NAMED_IN_PX := 160.0
const CLEAR_OF_THE_NAME_PX := 24.0

var _exit: WfMachine
var _rings := {}
var _gap := Rect2()

func _init(of: WfMachine) -> void:
	_exit = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	var free := Rect2(within.position + Vector2(0, 18.0), within.size - Vector2(0, LEVER_ROOM_PX + 36.0))
	var wide := minf(free.size.x * 0.36, maxf(free.size.y * 0.72, NAMED_IN_PX))
	var middle := free.get_center().x
	var gap := wide * 0.42
	var tall := free.size.y * 0.72
	var top := free.end.y - tall
	_rings = {"A": Rect2(middle + gap * 0.5, top, wide, tall), "B": Rect2(middle - gap * 0.5 - wide, top, wide, tall)}
	_gap = Rect2(middle - gap * 0.5, top, gap, tall)
	for place in places:
		if place.spot == WfMachineLoop.LEVER:
			var lever_wide: float = place.wide_needed()
			place.lay(Rect2(area.get_center().x - lever_wide * 0.5, area.end.y - 48.0, lever_wide, 46.0))

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	var is_in_danger: bool = _exit.looks_into_the_gap
	for ring in _rings:
		_draw_a_ring(on, ring, now_s)
	on.draw_rect(_gap, Color(WfMenuLook.WARNING, 0.26 if is_in_danger else 0.1))
	WfMenuLook.write(on, "gap", Vector2(_gap.get_center().x, _gap.end.y + 12.0), WfMenuLook.NAME_PX, WfMenuLook.WARNING)
	var roof: Rect2 = _rings[_exit.letter()]
	var to_the_gap := 1.0 if _exit.letter() == "B" else -1.0
	var head := minf(roof.size.x * 0.09, 15.0)
	var stands := Vector2(roof.get_center().x if not is_in_danger else roof.get_center().x + to_the_gap * (roof.size.x * 0.5 - head * 1.7), roof.position.y - head * 2.75)
	WfMachineLook.person(on, stands, head, 1.0 if is_in_danger else 0.0)
	var clip := Vector2(roof.get_center().x - to_the_gap * roof.size.x * 0.3, roof.position.y)
	on.draw_line(stands + Vector2(-to_the_gap * head, head * 2.2), clip, WfMenuLook.CHOSEN, 2.4, true)
	on.draw_circle(clip, 4.0, WfMenuLook.CHOSEN, true, -1.0, true)

func _draw_a_ring(on: CanvasItem, ring: String, now_s: float) -> void:
	var body: Rect2 = _rings[ring]
	var passes := ring != _exit.letter()
	var ink := WfMenuLook.WARNING if passes else WfMachineLook.GOOD
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, ink, 8, 2), body)
	for i in RIBS:
		var down := fposmod(float(i) / RIBS + (now_s / RIB_PASSES_S / RIBS if passes else 0.0), 1.0)
		var y := body.position.y + 6.0 + down * (body.size.y - 12.0)
		if absf(y - body.get_center().y) > CLEAR_OF_THE_NAME_PX:
			on.draw_line(Vector2(body.position.x + 6.0, y), Vector2(body.end.x - 6.0, y), Color(ink, 0.4), 2.0, true)
	WfMenuLook.write(on, "Ring %s" % ring, body.get_center() - Vector2(0, 9.0), WfMenuLook.TITLE_PX, WfMenuLook.INK)
	WfMenuLook.write(on, "%d m/s" % roundi(_exit.passes_m_s()) if passes else "stands still for you", body.get_center() + Vector2(0, 13.0), WfMenuLook.NOTE_PX, ink)
