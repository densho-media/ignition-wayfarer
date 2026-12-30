class_name WfFoodPantryPicture
extends WfMachineLoop
## Touch for the pantry: the four rooms and the store in the spine that refills them, and the days they last for twelve on one line with a year.

const WEEK := "week"
const TOOLS_ROOM_PX := 56.0
const A_YEAR_DAYS := 365.0
const LINE_ENDS_AT_DAYS := 600.0
const CRATE_KG := 250.0

var _bay: WfMachine
var _stores := Rect2()
var _line := Rect2()

func _init(of: WfMachine) -> void:
	super(of)
	_bay = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	var tools := TOOLS_ROOM_PX * (2.0 if upright else 1.0)
	var free := within.size.y - tools
	_stores = Rect2(within.position, Vector2(within.size.x, free * 0.6))
	_line = Rect2(within.position + Vector2(0, free * 0.6), Vector2(within.size.x, free * 0.4))
	var needed := places.filter(func(place): return place.spot in [LEVER, WEEK])
	for place in needed:
		var wide: float = place.wide_needed()
		if upright:
			place.lay(Rect2(within.get_center().x - wide * 0.5, within.end.y - (48.0 if place.spot == WEEK else 104.0), wide, 46.0))
		else:
			place.lay(Rect2(within.position.x + within.size.x * (0.3 if place.spot == LEVER else 0.74) - wide * 0.5, within.end.y - 48.0, wide, 46.0))

func draw(on: CanvasItem) -> void:
	var stored := WfFoodBeds.stored_kg(_bay.live)
	var in_rooms := minf(stored, _bay.A_ROOM_KG * _bay.ROOMS)
	var half := (_stores.size.x - 16.0) * 0.5
	_draw_a_store(on, Rect2(_stores.position, Vector2(half, _stores.size.y)), "4 pantry rooms", in_rooms, _bay.ROOMS)
	_draw_a_store(on, Rect2(_stores.position + Vector2(half + 16.0, 0), Vector2(half, _stores.size.y)), "Store in the spine", stored - in_rooms, 1)
	_draw_the_days(on)

func _draw_a_store(on: CanvasItem, within: Rect2, called: String, kg: float, rooms: int) -> void:
	WfMenuLook.write(on, "%s · %.1f t" % [called, kg * 0.001], within.position + Vector2(within.size.x * 0.5, 9.0), WfMenuLook.NOTE_PX if upright else WfMenuLook.NAME_PX, WfMenuLook.INK)
	var body := within.grow_individual(0.0, -22.0, 0.0, -4.0)
	var wide := (body.size.x - 6.0 * (rooms - 1)) / rooms
	var crates := int(_bay.A_ROOM_KG * _bay.ROOMS / CRATE_KG)
	var across := crates / 5 / rooms
	for room in rooms:
		var walls := Rect2(body.position + Vector2((wide + 6.0) * room, 0), Vector2(wide, body.size.y))
		on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE, 6, 2), walls)
		var inner := walls.grow(-5.0)
		var step := Vector2(inner.size.x / across, inner.size.y / 5.0)
		var here := ceili(kg / rooms / CRATE_KG)
		for i in mini(here, across * 5):
			WfFoodLook.crate(on, Rect2(inner.position + Vector2(step.x * (i % across), inner.size.y - step.y * (i / across + 1)), step - Vector2(3.0, 3.0)))

func _draw_the_days(on: CanvasItem) -> void:
	var days: float = _bay.days()
	var boxes_only := WfFoodBeds.days_left(_bay.live, false)
	var bar := Rect2(_line.position.x + 4.0, _line.get_center().y + 2.0, _line.size.x - 8.0, clampf(_line.size.y * 0.2, 8.0, 16.0))
	var px_a_day := bar.size.x / LINE_ENDS_AT_DAYS
	WfMenuLook.write(on, "%d days for twelve" % int(days), Vector2(bar.get_center().x, bar.position.y - 16.0), WfMenuLook.TITLE_PX, WfMenuLook.CHOSEN)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.LINE, 5, 1), bar)
	on.draw_style_box(WfMenuLook.box(WfFoodLook.BOX, Color.TRANSPARENT, 4, 0), Rect2(bar.position, Vector2(boxes_only * px_a_day, bar.size.y)))
	if days > boxes_only:
		on.draw_rect(Rect2(bar.position + Vector2(boxes_only * px_a_day, 0), Vector2((days - boxes_only) * px_a_day, bar.size.y)), WfFoodLook.SALAD)
	var year := bar.position.x + A_YEAR_DAYS * px_a_day
	on.draw_line(Vector2(year, bar.position.y - 3.0), Vector2(year, bar.end.y + 4.0), WfMenuLook.INK, 2.0, true)
	WfMenuLook.write(on, "a year", Vector2(year, bar.end.y + 12.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
