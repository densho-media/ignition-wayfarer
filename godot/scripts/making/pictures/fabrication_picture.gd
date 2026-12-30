class_name WfFabricationPicture
extends WfMenuPicture
## The sleeve on its table seen along the bore, with the shaft it is for, and under it one bar of all the metal: its parts change, its length never.

const GAPS_DRAWN_TIMES := 8.0           # a tenth of a millimetre would not show
const BAR_PX := 26.0
const BAR_ROOM_PX := 66.0
const SHAFT_AWAY := 1.9                 # outer radii from the middle while it waits
const RATTLE := 0.035
const GOES_IN_WHEN_TIGHT := 0.45

var room

func _init(of: WfMakingRoom) -> void:
	room = of

func draw(on: CanvasItem) -> void:
	var table := Rect2(area.position, area.size - Vector2(0, BAR_ROOM_PX))
	var outer_px := minf(table.size.y * 0.44, table.size.x * 0.27)
	var middle := Vector2(table.get_center().x - outer_px * 0.785, table.get_center().y)
	WfMakingLook.dashed_ring(on, middle, outer_px, WfMenuLook.LINE)
	_draw_the_sleeve(on, middle, outer_px)
	_draw_the_shaft(on, middle, outer_px)
	_draw_the_tool(on, middle, outer_px)
	if room.cut >= 0 and room.does != room.Does.PRINT:
		WfMenuLook.write(on, "gap drawn %d times larger" % int(GAPS_DRAWN_TIMES), Vector2(table.get_center().x, table.end.y - 2.0), WfMenuLook.NOTE_PX, WfMenuLook.SHUT)
	_draw_the_bar(on, Rect2(area.position.x, area.end.y - BAR_ROOM_PX + 34.0, area.size.x, BAR_PX))

func _px_a_mm(outer_px: float) -> float:
	return 2.0 * outer_px / float(room.numbers["outer_mm"])

func _shaft_px(outer_px: float) -> float:
	return 0.5 * float(room.numbers["shaft_mm"]) * _px_a_mm(outer_px)

func _bore_px(outer_px: float) -> float:
	return _shaft_px(outer_px) + 0.5 * (room.bore_mm() - float(room.numbers["shaft_mm"])) * GAPS_DRAWN_TIMES * _px_a_mm(outer_px)

static func ink_of(known: int) -> Color:
	return [WfMakingLook.STOCK, WfMenuLook.CHOSEN, WfMachineLook.GOOD, WfMenuLook.WARNING][known]

func _draw_the_sleeve(on: CanvasItem, middle: Vector2, outer_px: float) -> void:
	if room.cut < 0:
		return
	var bore_px := _bore_px(outer_px)
	WfMakingLook.sleeve(on, middle, bore_px, outer_px, WfMakingLook.STOCK.darkened(0.25), room.done_share if room.does == room.Does.PRINT else 1.0)
	if room.does == room.Does.PRINT:
		return
	var found: int = room.tried if room.tried != 0 else room.known
	var seen := 1.0
	if room.does == room.Does.SCAN:
		found = room.how_it_is()
		seen = room.done_share
	if found != 0:
		on.draw_arc(middle, bore_px, -PI * 0.5, -PI * 0.5 + TAU * seen, 80, ink_of(found), 5.0, true)

func _draw_the_shaft(on: CanvasItem, middle: Vector2, outer_px: float) -> void:
	var away := SHAFT_AWAY
	var found: int = room.tried
	if room.does == room.Does.FIT:
		found = room.how_it_is()
		away *= 1.0 - room.done_share
	elif found != 0:
		away = 0.0
	if found == room.Known.TIGHT:
		away = maxf(away, SHAFT_AWAY * GOES_IN_WHEN_TIGHT)
	var at := middle + Vector2(away * outer_px, 0)
	if room.tried == room.Known.LOOSE:
		at += Vector2.from_angle(WfMachineLook.seconds() * 23.0) * outer_px * RATTLE
	var ink := ink_of(found) if room.tried != 0 else WfMenuLook.COOLANT
	on.draw_circle(at, _shaft_px(outer_px), Color(ink.darkened(0.55), 0.92), true, -1.0, true)
	on.draw_arc(at, _shaft_px(outer_px), 0.0, TAU, 64, ink, 2.0, true)
	WfMenuLook.write(on, "shaft", at, WfMenuLook.NOTE_PX, WfMenuLook.INK)

func _draw_the_tool(on: CanvasItem, middle: Vector2, outer_px: float) -> void:
	var turn: float = -PI * 0.5 + TAU * room.done_share
	match room.does:
		room.Does.PRINT:
			var nozzle := middle + Vector2.from_angle(turn) * (_bore_px(outer_px) + outer_px) * 0.5
			on.draw_circle(nozzle, 7.0, WfMenuLook.CHOSEN, true, -1.0, true)
		room.Does.MILL:
			var cutter := middle + Vector2.from_angle(turn) * (_bore_px(outer_px) - 11.0)
			on.draw_circle(cutter, 11.0, WfMenuLook.INK, true, -1.0, true)
			for i in 7:
				on.draw_circle(cutter + (WfMachineLook.scattered(i + int(room.done_share * 40.0)) - Vector2.ONE * 0.5) * 44.0, 2.2, WfMakingLook.CHIPS, true, -1.0, true)
		room.Does.SCAN:
			on.draw_line(middle, middle + Vector2.from_angle(turn) * _bore_px(outer_px), WfMenuLook.AIR, 2.4, true)

func _draw_the_bar(on: CanvasItem, bar: Rect2) -> void:
	var x := bar.position.x
	for piece in [["worn part", room.worn_g, WfMenuLook.WARNING.darkened(0.35)], ["stock", room.stock_g(), WfMenuLook.COOLANT.darkened(0.25)], ["part", room.part_g(), WfMakingLook.STOCK.darkened(0.5)], ["chips", room.chips_g, WfMenuLook.CHOSEN.darkened(0.25)]]:
		var wide: float = bar.size.x * piece[1] / room.all_g()
		if wide < 0.5:
			continue
		on.draw_rect(Rect2(x, bar.position.y, maxf(wide - 2.0, 1.0), bar.size.y), piece[2])
		var called := "%s %d g" % [piece[0], roundi(piece[1])]
		if WfMenuLook.size_of(called, WfMenuLook.NOTE_PX).x + 8.0 < wide:
			WfMenuLook.write(on, called, Vector2(x + wide * 0.5, bar.get_center().y), WfMenuLook.NOTE_PX, WfMenuLook.INK, 0)
		else:
			WfMenuLook.write(on, called, Vector2(bar.end.x - WfMenuLook.size_of(called, WfMenuLook.NOTE_PX).x * 0.5, bar.position.y - 12.0), WfMenuLook.NOTE_PX, piece[2].lightened(0.4))
		x += wide
	WfMenuLook.write(on, "all the metal: %d g" % roundi(room.all_g()), Vector2(bar.position.x + 66.0, bar.position.y - 12.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)

static func reason(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var outer := minf(within.size.y * 0.3, within.size.x * 0.14)
	var hopper := Rect2(within.position + Vector2(within.size.x * 0.16, within.size.y * 0.25), Vector2(within.size.x * 0.2, within.size.y * 0.5))
	var made := within.position + Vector2(within.size.x * 0.76, within.size.y * 0.5)
	WfMakingLook.plate(on, hopper, WfMenuLook.EDGE)
	WfMenuLook.flow(on, PackedVector2Array([Vector2(hopper.end.x + 6.0, made.y), Vector2(made.x - outer - 8.0, made.y)]), WfMakingLook.STOCK, with_it, now_s)
	if with_it:
		var filled := hopper.grow(-5.0)
		on.draw_rect(Rect2(filled.position + Vector2(0, filled.size.y * 0.35), filled.size * Vector2(1, 0.65)), WfMenuLook.COOLANT.darkened(0.25))
		WfMakingLook.sleeve(on, made, outer * 0.62, outer, WfMakingLook.STOCK)
	else:
		WfMakingLook.dashed_ring(on, made, outer, WfMenuLook.LINE)
		WfMakingLook.dashed_ring(on, made, outer * 0.62, WfMenuLook.LINE)
