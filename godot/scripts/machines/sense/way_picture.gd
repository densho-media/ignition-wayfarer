class_name WfSenseWayPicture
extends WfMenuPicture
## The way of the light between the Earth and the ship, with how far a question came while the blade could wait. Not to scale: the way is as long
## for the Moon as for Pluto, the share of it that is gone is right.

const ENDS_PX := 44.0
const WORLD_PX := 24.0
const BAR_PX := 9.0

var room: WfSenseRoom

func _init(of: WfSenseRoom) -> void:
	room = of

func arrange(places: Array, within: Rect2) -> void:
	super(places, within)
	upright = within.size.y > within.size.x

func draw(on: CanvasItem) -> void:
	var middle := area.get_center()
	var half := minf(area.size.x * 0.5 - ENDS_PX, 420.0)
	var earth := middle + Vector2(half, 0)
	var ship := middle - Vector2(half, 0)
	WfMenuLook.dashes(on, _line(ship, earth), WfMenuLook.EDGE, 2.0, 7.0)
	on.draw_circle(earth, WORLD_PX, Color("2f6fc4"), true, -1.0, true)
	for land in [Vector2(-0.3, -0.35), Vector2(0.25, 0.1), Vector2(-0.2, 0.45)]:
		on.draw_circle(earth + land * WORLD_PX, WORLD_PX * 0.3, Color("5aa35c"), true, -1.0, true)
	WfMenuIcons.put(on, "ship", ship, 2.0 * WORLD_PX, WfMenuLook.HERE)
	WfMenuLook.write(on, "Earth", earth + Vector2(0, WORLD_PX + 16.0), WfMenuLook.NAME_PX, WfMenuLook.QUIET)
	WfMenuLook.write(on, "Ship", ship + Vector2(0, WORLD_PX + 16.0), WfMenuLook.NAME_PX, WfMenuLook.QUIET)
	if room.beat == "where":
		var share := WfMachineLook.under_way(0, 1, WfMachineLook.seconds(), 5.0)
		_spark(on, ship.lerp(earth, 0.5 if WfMachineLook.is_calm() else 1.0 - absf(1.0 - 2.0 * share)))
	else:
		_draw_what_was_left(on, ship, earth)

static func _line(from: Vector2, to: Vector2) -> PackedVector2Array:
	var points := PackedVector2Array()
	var steps := int(from.distance_to(to) / 7.0)
	for i in steps + 1:
		points.append(from.lerp(to, float(i) / steps))
	return points

func _spark(on: CanvasItem, at: Vector2) -> void:
	on.draw_circle(at, 13.0, Color(WfMenuLook.CHOSEN, 0.25), true, -1.0, true)
	on.draw_circle(at, 6.5, WfMenuLook.CHOSEN, true, -1.0, true)

func _draw_what_was_left(on: CanvasItem, ship: Vector2, earth: Vector2) -> void:
	var gone: float = room.way_done()
	var turned := gone > 0.5
	var at := ship.lerp(earth, 1.0 - absf(1.0 - 2.0 * gone))
	on.draw_line(ship, earth if turned else at, WfMenuLook.CHOSEN, 4.0, true)
	if turned:
		on.draw_line(earth, at, WfMenuLook.HERE, 4.0, true)
	_spark(on, at)
	var bars := Rect2(ship.x, ship.y - WORLD_PX - 74.0, earth.x - ship.x, BAR_PX)
	var longest := maxf(room.answer_after_s(), float(room.fault["limit_s"]))
	for row in [["Answer after %s" % WfDelayExercise.span(room.answer_after_s()), room.answer_after_s(), WfMenuLook.CHOSEN], ["Blade lasts %s" % WfDelayExercise.span(room.fault["limit_s"]), float(room.fault["limit_s"]), WfMenuLook.WARNING]]:
		on.draw_style_box(WfMenuLook.box(Color(row[2], 0.85), Color.TRANSPARENT, 4, 0), Rect2(bars.position, Vector2(maxf(bars.size.x * float(row[1]) / longest, 4.0), BAR_PX)))
		on.draw_string(ThemeDB.fallback_font, bars.position - Vector2(0, 5.0), row[0], HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, WfMenuLook.INK)
		bars.position.y += 34.0
