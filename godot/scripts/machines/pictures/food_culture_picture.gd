class_name WfFoodCulturePicture
extends WfMachineLoop
## Touch for the culture bay: the three tanks, the plate with what comes from the chosen one, and the person who eats it. Vitamins and protein are
## ticked, being full is not; no amounts, because the tanks' yield is open.

const TANK := "tank "
const LEVER_ROOM_PX := 56.0
const TANK_INKS := [WfFoodLook.SALAD, WfFoodLook.GRAIN, WfFoodLook.PROTEIN]
const BRINGS := [["Vitamins", true, true, false], ["Protein", true, true, true]]      # by algae, yeast, cell protein

var _bay: WfMachine
var _tanks: Array = []
var _table := Rect2()

func _init(of: WfMachine) -> void:
	super(of)
	_bay = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	var rack: Rect2
	if upright:
		var tall := within.size.y - LEVER_ROOM_PX
		rack = Rect2(within.position, Vector2(within.size.x, tall * 0.46))
		_table = Rect2(within.position + Vector2(0, tall * 0.5), Vector2(within.size.x, tall * 0.5))
	else:
		rack = Rect2(within.position, Vector2(within.size.x * 0.46, within.size.y))
		_table = Rect2(within.position + Vector2(within.size.x * 0.5, 0), Vector2(within.size.x * 0.5, within.size.y - LEVER_ROOM_PX))
	var step := rack.size.x / 3.0
	var tank_tall := rack.size.y - 58.0
	var wide := minf(step * 0.62, tank_tall * 0.75)
	_tanks = range(3).map(func(i): return Rect2(rack.position.x + step * (i + 0.5) - wide * 0.5, rack.position.y + 4.0, wide, tank_tall))
	for place in places:
		if place.spot == LEVER:
			var width: float = place.wide_needed()
			place.lay(Rect2(_table.get_center().x - width * 0.5, within.end.y - 48.0, width, 46.0))
		elif place.spot.begins_with(TANK):
			var i := int(place.spot.trim_prefix(TANK))
			place.lay_disc(Vector2(_tanks[i].get_center().x, rack.end.y - 24.0))

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	for i in 3:
		_draw_a_tank(on, i, now_s)
	_draw_the_table(on)

func _draw_a_tank(on: CanvasItem, i: int, now_s: float) -> void:
	var glass: Rect2 = _tanks[i]
	var is_chosen: bool = i == _bay.chosen
	if i == 0:
		for row in 5:
			var y := glass.position.y + glass.size.y * (row + 0.5) / 5.0
			on.draw_line(Vector2(glass.position.x, y), Vector2(glass.end.x, y), Color(WfFoodLook.SALAD, 1.0 if is_chosen else 0.5), glass.size.y * 0.11, true)
	else:
		on.draw_style_box(WfMenuLook.box(Color(TANK_INKS[i], 0.75 if is_chosen else 0.35), Color.TRANSPARENT, 12, 0), glass.grow_individual(-3.0, -glass.size.y * 0.16, -3.0, -3.0))
	for n in 7:
		var up := WfMachineLook.under_way(n, 7, now_s, 4.0)
		on.draw_circle(Vector2(glass.position.x + glass.size.x * (0.15 + 0.7 * WfMachineLook.scattered(n).x), lerpf(glass.end.y - 8.0, glass.position.y + glass.size.y * 0.22, up)), 2.2, Color(WfMenuLook.INK, 0.6), true, -1.0, true)
	on.draw_style_box(WfMenuLook.box(Color.TRANSPARENT, WfMenuLook.CHOSEN if is_chosen else WfMenuLook.EDGE, 14, 2), glass)

func _draw_the_table(on: CanvasItem) -> void:
	on.draw_style_box(WfMenuLook.box(Color(WfMenuLook.RAISED, 0.6), WfMenuLook.LINE, 14, 1), _table)
	var full: bool = _bay.with_a_meal
	var head := minf(_table.size.y * 0.16, _table.size.x * 0.07)
	WfMachineLook.person(on, _table.position + Vector2(_table.size.x * 0.17, _table.size.y * 0.34), head, 0.0 if full else 0.7)
	var px := minf(_table.size.y * 0.27, _table.size.x * 0.13)
	var plate := _table.position + _table.size * Vector2(0.45, 0.5)
	WfFoodLook.plate(on, plate, px, 0.0, WfFoodLook.GRAIN)
	if full:
		for i in 4:
			WfFoodLook.potato(on, plate + Vector2(-0.35 + 0.28 * (i % 3), -0.05 + 0.32 * (i / 2)) * px, px * 0.24)
	on.draw_circle(plate + Vector2(0.05, -0.45) * px, px * 0.24, TANK_INKS[_bay.chosen], true, -1.0, true)
	var rows := BRINGS.map(func(row): return [row[0], row[1 + _bay.chosen] or full]) + [["Fills you up", full]]
	for i in rows.size():
		var at := _table.position + Vector2(_table.size.x * 0.66, _table.size.y * (0.26 + 0.24 * i))
		var ink := WfMachineLook.GOOD if rows[i][1] else WfMenuLook.WARNING
		_mark(on, at, rows[i][1], ink)
		on.draw_string(ThemeDB.fallback_font, at + Vector2(14.0, 5.0), rows[i][0], HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NAME_PX, ink)

func _mark(on: CanvasItem, at: Vector2, holds: bool, ink: Color) -> void:
	if holds:
		on.draw_polyline(PackedVector2Array([at + Vector2(-5, 0), at + Vector2(-1.4, 4.2), at + Vector2(5.4, -3.8)]), ink, 2.6, true)
	else:
		on.draw_line(at + Vector2(-4.4, -4.4), at + Vector2(4.4, 4.4), ink, 2.6, true)
		on.draw_line(at + Vector2(4.4, -4.4), at + Vector2(-4.4, 4.4), ink, 2.6, true)
