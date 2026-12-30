class_name WfFoodLampPicture
extends WfMachineLoop
## Touch for the leaf and fruit farm: both beds under their lamps, and beside them what the lamps draw, what the plants sweat into the air and for
## how many of the twelve they make oxygen. All three come from the one live ring.

const GAP_PX := 12.0
const LEVER_ROOM_PX := 56.0

var _farm: WfMachine
var _beds: Array = []
var _bars: Array = []

func _init(of: WfMachine) -> void:
	super(of)
	_farm = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	var shelf: Rect2
	var gauges: Rect2
	if upright:
		var tall := (within.size.y - LEVER_ROOM_PX) * 0.54
		shelf = Rect2(within.position, Vector2(within.size.x, tall))
		gauges = Rect2(within.position + Vector2(0, tall + LEVER_ROOM_PX), Vector2(within.size.x, within.size.y - tall - LEVER_ROOM_PX))
	else:
		shelf = Rect2(within.position, Vector2(within.size.x * 0.46, within.size.y - LEVER_ROOM_PX))
		gauges = Rect2(within.position + Vector2(within.size.x * 0.5, 0), Vector2(within.size.x * 0.5, within.size.y))
	var tier := (shelf.size.y - GAP_PX) * 0.5
	_beds = [Rect2(shelf.position, Vector2(shelf.size.x, tier)), Rect2(shelf.position + Vector2(0, tier + GAP_PX), Vector2(shelf.size.x, tier))]
	var row := gauges.size.y / 3.0
	_bars = range(3).map(func(i): return Rect2(gauges.position + Vector2(0, row * i), Vector2(gauges.size.x, row)))
	for place in places:
		if place.spot == LEVER:
			var wide: float = place.wide_needed()
			place.lay(Rect2(shelf.get_center().x - wide * 0.5, shelf.end.y + 6.0, wide, 46.0))

func draw(on: CanvasItem) -> void:
	var live := _farm.live
	for i in 2:
		var id: String = _farm.BEDS[i]
		var lit := WfFoodBeds.lit(live, id, _farm.letter())
		var kept := WfFoodBeds.share_of_level(live.provisions, WfFoodBeds.level(live, id, _farm.letter()))
		WfFoodLook.bed(on, _beds[i], WfFoodLook.salad if i == 0 else WfFoodLook.tomato, 7 if i == 0 else 6, lit, kept)
		if lit == 0.0 and kept > 0.0:
			WfMenuLook.write(on, "night", _beds[i].position + Vector2(_beds[i].size.x * 0.5, 16.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	_gauge(on, 0, "plug", "Lamps draw %.1f kW" % (_farm.power_w() * 0.001), _farm.power_w() / _farm.power_w(true), WfFoodLook.LAMP)
	_gauge(on, 1, "tank", "Water into the air %.1f kg/h" % (_farm.vapour_kg_s() * WfLiveRing.HOUR_S), _farm.vapour_kg_s() / maxf(_farm.vapour_kg_s(true), 1e-9), WfMachineLook.WATER)
	_breathers(on)

func _gauge(on: CanvasItem, i: int, icon: String, says: String, share: float, ink: Color) -> void:
	var row: Rect2 = _bars[i]
	var left := row.position + Vector2(16.0, row.size.y * 0.5)
	WfMenuIcons.put(on, icon, left, WfMenuPlace.ICON_PX, ink)
	var bar := Rect2(left.x + 24.0, left.y + 3.0, row.size.x - 48.0, clampf(row.size.y * 0.26, 8.0, 16.0))
	_left(on, says, Vector2(bar.position.x, left.y - 4.0))
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.LINE, 5, 1), bar)
	if share > 0.02:
		on.draw_style_box(WfMenuLook.box(ink, Color.TRANSPARENT, 5, 0), Rect2(bar.position, Vector2(bar.size.x * minf(share, 1.0), bar.size.y)))

func _left(on: CanvasItem, text: String, at: Vector2) -> void:
	on.draw_string(ThemeDB.fallback_font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NAME_PX, WfMenuLook.INK)

## Twelve heads; as many are filled as the plants give oxygen for.
func _breathers(on: CanvasItem) -> void:
	var row: Rect2 = _bars[2]
	var left := row.position + Vector2(16.0, row.size.y * 0.5)
	var people: float = _farm.oxygen_people()
	WfMenuIcons.put(on, "people", left, WfMenuPlace.ICON_PX, WfMachineLook.GOOD)
	_left(on, "Oxygen now for %.1f of 12 people" % people if people >= 0.05 else "Plants take oxygen now" if people < -0.005 else "No oxygen from here", Vector2(left.x + 24.0, left.y - 4.0))
	on.draw_string(ThemeDB.fallback_font, Vector2(left.x + 24.0, left.y + 36.0), "with the nights: %.1f" % _farm.oxygen_people_a_day(), HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	var step := (row.size.x - 48.0) / WfFoodBeds.CREW
	var px := minf(step * 0.36, 9.0)
	for i in WfFoodBeds.CREW:
		var at := Vector2(left.x + 24.0 + step * (i + 0.5), left.y + 5.0 + px)
		on.draw_circle(at, px, WfMenuLook.RAISED, true, -1.0, true)
		var filled := clampf(people - i, 0.0, 1.0)
		if filled > 0.0:
			on.draw_circle(at, px * sqrt(filled), WfMachineLook.GOOD, true, -1.0, true)
		on.draw_arc(at, px, 0.0, TAU, 24, WfMachineLook.GOOD if filled > 0.0 else WfMenuLook.EDGE, 1.4, true)
