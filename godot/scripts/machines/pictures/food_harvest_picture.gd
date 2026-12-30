class_name WfFoodHarvestPicture
extends WfMachineLoop
## Touch for the staple farm: four sowings of the chosen crop, then the harvest on the scale and on twelve plates, one day of food for the crew.
## Below it stands how many bays of this crop would feed twelve and how many would give them oxygen.

const CROP := "crop "
const LEVER_ROOM_PX := 54.0
const CROPS_ROOM_PX := 48.0
const BAYS_ROOM_PX := 62.0
const PLATES_IN_A_ROW := 6

var _farm: WfMachine
var _stage := Rect2()
var _need := Rect2()

func _init(of: WfMachine) -> void:
	super(of)
	_farm = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	var tools: Rect2
	if upright:
		tools = Rect2(within.position, Vector2(within.size.x, CROPS_ROOM_PX))
		_need = Rect2(within.position.x, within.end.y - BAYS_ROOM_PX - LEVER_ROOM_PX, within.size.x, BAYS_ROOM_PX)
		_stage = Rect2(within.position + Vector2(0, CROPS_ROOM_PX + 6.0), Vector2(within.size.x, _need.position.y - within.position.y - CROPS_ROOM_PX - 12.0))
	else:
		var side := within.size.x * 0.34
		tools = Rect2(within.position, Vector2(side, CROPS_ROOM_PX))
		_need = Rect2(within.position + Vector2(0, CROPS_ROOM_PX), Vector2(side, within.size.y - CROPS_ROOM_PX - LEVER_ROOM_PX))
		_stage = Rect2(within.position + Vector2(side + 24.0, 0), Vector2(within.size.x - side - 24.0, within.size.y))
	for place in places:
		if place.spot == LEVER:
			var wide: float = place.wide_needed()
			place.lay(Rect2(tools.get_center().x - wide * 0.5, within.end.y - 48.0, wide, 46.0))
		elif place.spot.begins_with(CROP):
			var i := int(place.spot.trim_prefix(CROP))
			place.lay_disc(Vector2(tools.position.x + tools.size.x * (i + 0.5) / _farm.CROPS.size(), tools.get_center().y))

func draw(on: CanvasItem) -> void:
	on.draw_style_box(WfMenuLook.box(Color(WfMenuLook.RAISED, 0.6), WfMenuLook.LINE, 14, 1), _stage)
	if _farm.weighed.is_empty():
		_draw_the_sowings(on)
	else:
		_draw_the_harvest(on)
	_draw_the_need(on)

func _plant() -> Callable:
	return [WfFoodLook.potato_plant, WfFoodLook.wheat, WfFoodLook.salad][_farm.chosen]

func _draw_the_sowings(on: CanvasItem) -> void:
	var live := _farm.live
	var all := WfFoodBeds.plantings(live, _farm.bed())
	var cycle := float(WfFoodBeds.crop(live, _farm.bed())["cycle_days"])
	var by_age := range(all.size())
	by_age.sort_custom(func(a, b): return float(all[a]["age_days"]) > float(all[b]["age_days"]))
	var inner := _stage.grow(-14.0)
	var wide := (inner.size.x - 10.0 * (all.size() - 1)) / all.size()
	var light := WfFoodBeds.lit(live, _farm.bed())
	for place in by_age.size():
		var age := float(all[by_age[place]]["age_days"])
		var shelf := Rect2(inner.position + Vector2(place * (wide + 10.0), 0), Vector2(wide, inner.size.y - 20.0))
		var tall := minf(shelf.size.y, wide * 1.5)
		shelf = Rect2(shelf.position + Vector2(0, (shelf.size.y - tall) * 0.5), Vector2(wide, tall))
		WfFoodLook.bed(on, shelf, _plant(), 2, light, 1.0, 0.25 + 0.75 * minf(age / cycle, 1.0))
		WfMenuLook.write(on, "%d d" % int(age), Vector2(shelf.get_center().x, shelf.end.y + 11.0), WfMenuLook.NOTE_PX, WfMenuLook.CHOSEN if place == 0 else WfMenuLook.QUIET)

func _harvest_ink() -> Color:
	return [WfFoodLook.POTATO, WfFoodLook.GRAIN, WfFoodLook.SALAD][_farm.chosen]

func _draw_the_harvest(on: CanvasItem) -> void:
	var inner := _stage.grow(-12.0)
	var scale_part := Rect2(inner.position, Vector2(inner.size.x, inner.size.y * 0.42) if upright else Vector2(inner.size.x * 0.34, inner.size.y))
	var plates := Rect2(inner.position + (Vector2(0, scale_part.size.y + 8.0) if upright else Vector2(scale_part.size.x + 14.0, 0)), inner.size - (Vector2(0, scale_part.size.y + 8.0) if upright else Vector2(scale_part.size.x + 14.0, 0)))
	_draw_the_scale(on, scale_part)
	var days: float = _farm.weighed["person_days"]
	var rows := WfFoodBeds.CREW / PLATES_IN_A_ROW
	var step := Vector2(plates.size.x / PLATES_IN_A_ROW, (plates.size.y - 22.0) / rows)
	var px := minf(step.x, step.y) * 0.42
	for i in WfFoodBeds.CREW:
		WfFoodLook.plate(on, plates.position + Vector2(step.x * (i % PLATES_IN_A_ROW + 0.5), 20.0 + step.y * (i / PLATES_IN_A_ROW + 0.5)), px, clampf(days - i, 0.0, 1.0), _harvest_ink())
	var more := days - WfFoodBeds.CREW
	WfMenuLook.write(on, "A day for twelve" + ("" if more < 0.5 else ", and %.1f days more" % (more / WfFoodBeds.CREW)), Vector2(plates.get_center().x, plates.position.y + 8.0), WfMenuLook.NAME_PX, WfMenuLook.INK)

func _draw_the_scale(on: CanvasItem, within: Rect2) -> void:
	var kg: float = _farm.weighed["kg"]
	var wide := minf(within.size.x * 0.7, within.size.y * 1.1)
	var foot := Rect2(within.get_center().x - wide * 0.5, within.end.y - 34.0, wide, 30.0)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.LIFTED, WfMenuLook.EDGE, 7, 2), foot)
	WfMenuLook.write(on, "%.0f kg" % kg if kg >= 9.5 else "%.1f kg" % kg, foot.get_center(), WfMenuLook.TITLE_PX, WfMenuLook.CHOSEN)
	on.draw_line(foot.position + Vector2(-8.0, -5.0), foot.position + Vector2(foot.size.x + 8.0, -5.0), WfMenuLook.EDGE, 4.0, true)
	var px := minf(wide * 0.095, (foot.position.y - within.position.y) * 0.16)
	for i in clampi(ceili(kg / 5.0), 3, 14):
		var row := 0 if i < 5 else 1 if i < 9 else 2 if i < 12 else 3
		var in_row: int = i - [0, 5, 9, 12][row]
		var at := Vector2(foot.get_center().x + (in_row - (4 - row) * 0.5) * px * 2.0, foot.position.y - 8.0 - px * (0.8 + 1.35 * row))
		match int(_farm.chosen):
			0: WfFoodLook.potato(on, at, px)
			1: on.draw_circle(at, px * 0.7, WfFoodLook.GRAIN, true, -1.0, true)
			2: WfFoodLook.salad(on, at + Vector2(0, px * 0.6), px * 1.7, 1.0)

func _draw_the_need(on: CanvasItem) -> void:
	var live := _farm.live
	var rows := [["food", "All food for twelve: %d bays", WfFoodLook.GRAIN], ["o2", "All their oxygen: %d bays", WfMachineLook.GOOD]]
	var tall := minf(_need.size.y / rows.size(), 34.0)
	var top := _need.get_center().y - tall
	for i in rows.size():
		var count := WfFoodBeds.bays_for_the_crew(live, _farm.bed(), rows[i][0])
		var y := top + tall * i
		on.draw_string(ThemeDB.fallback_font, Vector2(_need.position.x + 4.0, y + 12.0), rows[i][1] % count, HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, WfMenuLook.INK)
		var step := minf((_need.size.x - 8.0) / count, 15.0)
		for n in count:
			on.draw_rect(Rect2(_need.position.x + 4.0 + step * n, y + 17.0, maxf(step - 2.0, 1.5), 9.0), rows[i][2] if n < 1 else Color(rows[i][2], 0.35))
