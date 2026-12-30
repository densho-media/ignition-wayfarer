class_name WfFoodMushroomPicture
extends WfMachineLoop
## Touch for the mushroom bay: one bag on its way from dead leaves to dinner, large in the middle, with the whole way under it.

const SKIP := "skip"
const LEVER_ROOM_PX := 56.0
const WAY_ROOM_PX := 46.0
const WAY := [["leaf", "leaves"], ["flame", "steam"], ["filter", "threads"], ["mushroom", "fruit"], ["pot", "dinner"]]

var _bay: WfMachine
var _stage := Rect2()
var _way_at := Rect2()

func _init(of: WfMachine) -> void:
	super(of)
	_bay = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	_way_at = Rect2(within.position, Vector2(within.size.x, WAY_ROOM_PX))
	var wide := within.size.x if upright else within.size.x * 0.56
	_stage = Rect2(within.position + Vector2(0, WAY_ROOM_PX + 6.0), Vector2(wide, within.size.y - WAY_ROOM_PX - 6.0 - (LEVER_ROOM_PX * 2.0 if upright else 0.0)))
	var beside := Vector2(within.get_center().x, _stage.end.y + 30.0) if upright else Vector2((_stage.end.x + within.end.x) * 0.5, _stage.get_center().y - 26.0)
	for place in places:
		var width: float = place.wide_needed()
		place.lay(Rect2(beside.x - width * 0.5, beside.y - 23.0 + (0.0 if place.spot == LEVER else 52.0), width, 46.0))

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	var stage: int = _bay.stage
	var mould: bool = stage == _bay.Stage.MOULD
	_draw_the_way(on, 1 if mould else stage, mould)
	on.draw_style_box(WfMenuLook.box(Color(WfMenuLook.SPACE if stage == _bay.Stage.THREADS else WfMenuLook.RAISED, 0.7), WfMenuLook.WARNING if mould else WfMenuLook.LINE, 14, 1), _stage)
	if stage == _bay.Stage.DINNER:
		_draw_the_dinner(on)
		return
	var tall := minf(_stage.size.y * 0.8, _stage.size.x * 0.5)
	var bag := Rect2(_stage.get_center() - Vector2(tall * 0.36, tall * 0.5), Vector2(tall * 0.72, tall))
	WfFoodLook.leaf_bag(on, bag, WfFoodLook.MOULD if mould else WfFoodLook.DEAD_LEAF, {_bay.Stage.THREADS: 1.0, _bay.Stage.FRUIT: 0.7}.get(stage, 0.0), now_s)
	match stage:
		_bay.Stage.STEAMED: _draw_the_steam(on, bag, now_s)
		_bay.Stage.FRUIT: _draw_the_fruit(on, bag)
		_bay.Stage.MOULD: _draw_the_mould(on, bag)

func _draw_the_way(on: CanvasItem, reached: int, mould: bool) -> void:
	var step := _way_at.size.x / WAY.size()
	for i in WAY.size():
		var at := _way_at.position + Vector2(step * (i + 0.5), 14.0)
		var ink := WfMenuLook.WARNING if mould and i == reached else WfMenuLook.CHOSEN if i == reached else WfMachineLook.GOOD if i < reached else WfMenuLook.SHUT
		if i + 1 < WAY.size():
			on.draw_line(at + Vector2(16.0, 0), at + Vector2(step - 16.0, 0), WfMachineLook.GOOD if i < reached else WfMenuLook.LINE, 2.0, true)
		WfMenuIcons.put(on, "alert" if mould and i == reached else WAY[i][0], at, WfMenuPlace.ICON_PX, ink)
		WfMenuLook.write(on, "mould" if mould and i == reached else WAY[i][1], at + Vector2(0, 21.0), WfMenuLook.NOTE_PX, ink)

func _draw_the_steam(on: CanvasItem, bag: Rect2, now_s: float) -> void:
	for i in 5:
		var foot := Vector2(bag.position.x + bag.size.x * (0.1 + 0.2 * i), bag.position.y + bag.size.y * 0.2)
		var plume := PackedVector2Array()
		for step in 12:
			plume.append(foot + Vector2(sin(step * 0.7 + now_s * 2.0 + i) * 4.0, -bag.size.y * 0.022 * step))
		on.draw_polyline(plume, Color(WfMenuLook.INK, 0.7), 2.4, true)

func _draw_the_fruit(on: CanvasItem, bag: Rect2) -> void:
	for i in 9:
		var side := -1.0 if i % 2 else 1.0
		var at := Vector2(bag.get_center().x + side * bag.size.x * (0.50 + 0.10 * (i % 3)), bag.position.y + bag.size.y * (0.40 + 0.065 * i))
		WfFoodLook.mushroom(on, at, bag.size.y * 0.17)

func _draw_the_mould(on: CanvasItem, bag: Rect2) -> void:
	for i in 18:
		var at := bag.position + bag.size * (Vector2(0.08, 0.28) + WfMachineLook.scattered(i) * Vector2(0.84, 0.66))
		on.draw_circle(at, bag.size.x * 0.055, Color(WfFoodLook.MOULD.darkened(0.25 * (i % 2)), 0.9), true, -1.0, true)

func _draw_the_dinner(on: CanvasItem) -> void:
	var px := minf(_stage.size.y * 0.30, _stage.size.x * 0.15)
	var middle := _stage.get_center()
	WfFoodLook.plate(on, middle, px, 0.0, WfFoodLook.CAP)
	for i in 5:
		WfFoodLook.mushroom(on, middle + Vector2((i - 2) * px * 0.32, px * (0.42 if i % 2 else 0.25)), px * 0.55)
	for side in [-1.0, 1.0]:
		WfMachineLook.person(on, middle + Vector2(side * px * 2.1, -px * 0.35), px * 0.42, 0.0)
