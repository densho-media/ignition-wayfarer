class_name WfErrandPicture
extends WfMenuPicture
## Who is to go where: the ring or the ship with everyone in place, and a row for every goal, tied to its spot on the drawing. A row holds one
## disc for each pair that can be sent there, so a press says both who and where.

const ROW_PX := 50.0
const ROW_ROOMY_PX := 62.0
const HEAD_PX := 15.0
const CHIP_PX := 50.0
const SCENE_SHARE := 0.38
const SCENE_TALL_SHARE := 0.42
const NAME_AT_MOST_PX := 190.0
const JOIN_INK := Color(WfMenuLook.EDGE, 0.8)
const GUTTER_PX := 7.0                   # upright: each spot's line runs down the left edge in a strip of its own

var scene                               # WfRingScene or WfShipScene: fit(area), draw(on), way_down(name, height), way_across(name, point)
var goals := []                         # {"id", "icon", "name", "note", "at"}
var _heads := {}
var _gutters := []                      # the spots with a strip, from the outside in

func _init(shown, rows: Array) -> void:
	scene = shown
	goals = rows

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	_heads.clear()
	var shown := goals.filter(func(goal): return places.any(func(place): return place.spot == goal["id"]))
	var room := within
	if upright:
		var needed := shown.size() * ROW_PX
		var tall := clampf(within.size.y - needed - 22.0, 120.0, within.size.y * SCENE_TALL_SHARE)
		scene.fit(Rect2(within.position, Vector2(within.size.x, tall)), 26.0)
		room = Rect2(within.position + Vector2(0, tall + 22.0), within.size - Vector2(0, tall + 22.0))
	else:
		var wide := within.size.x * SCENE_SHARE
		scene.fit(Rect2(within.position, Vector2(wide, within.size.y)), 26.0)
		room = Rect2(within.position + Vector2(wide + 26.0, 0), within.size - Vector2(wide + 26.0, 0))
	_gutters.clear()
	if upright:
		for goal in shown:
			if not goal["at"] in _gutters:
				_gutters.append(goal["at"])
		room = room.grow_side(SIDE_LEFT, -_gutters.size() * GUTTER_PX - 4.0)
	var row := clampf(room.size.y / maxi(shown.size(), 1), 40.0, ROW_ROOMY_PX)
	var y := room.position.y + (0.0 if upright else maxf((room.size.y - row * shown.size()) * 0.5, 0.0))
	var most: int = shown.reduce(func(n, goal): return maxi(n, places.filter(func(place): return place.spot == goal["id"]).size()), 0)
	var name_wide := minf(room.size.x - 2.0 * HEAD_PX - 12.0 - most * CHIP_PX, NAME_AT_MOST_PX)
	for goal in shown:
		var middle := Vector2(room.position.x + HEAD_PX, y + row * 0.5)
		_heads[goal["id"]] = {"at": middle, "wide": name_wide}
		var x := middle.x + HEAD_PX + 12.0 + name_wide + CHIP_PX * 0.5
		for place in places:
			if place.spot == goal["id"]:
				place.lay_disc(Vector2(x, middle.y))
				x += CHIP_PX
		y += row

func draw(on: CanvasItem) -> void:
	for goal in goals:
		if _heads.has(goal["id"]):
			var head: Vector2 = _heads[goal["id"]]["at"] - Vector2(HEAD_PX, 0)
			if upright:
				_draw_the_gutter(on, head, goal["at"])
			else:
				on.draw_polyline(scene.way_across(goal["at"], head), JOIN_INK, 1.5, true)
	scene.draw(on)
	for goal in goals:
		if _heads.has(goal["id"]):
			_draw_goal(on, goal, _heads[goal["id"]]["at"], _heads[goal["id"]]["wide"])

func _draw_the_gutter(on: CanvasItem, head: Vector2, at: String) -> void:
	var n := _gutters.find(at)
	var x := area.position.x + 2.0 + n * GUTTER_PX
	var over: float = _heads.values()[0]["at"].y - ROW_PX * 0.5 - 2.0 - n * GUTTER_PX
	on.draw_polyline(scene.way_down(at, over) + PackedVector2Array([Vector2(x, over), Vector2(x, head.y), head]), JOIN_INK, 1.5, true)

func _draw_goal(on: CanvasItem, goal: Dictionary, at: Vector2, wide: float) -> void:
	on.draw_circle(at, HEAD_PX, WfMenuLook.RAISED, true, -1.0, true)
	on.draw_arc(at, HEAD_PX, 0.0, TAU, 32, WfMenuLook.EDGE, 1.5, true)
	WfMenuIcons.put(on, goal["icon"], at, 19.0, WfMenuLook.INK)
	var font := ThemeDB.fallback_font
	var left := at.x + HEAD_PX + 9.0
	var name_y := at.y + font.get_ascent(WfMenuLook.NAME_PX) * 0.5 - 1.0
	if goal["note"] != "":
		on.draw_string(font, Vector2(left, at.y + 14.0), goal["note"], HORIZONTAL_ALIGNMENT_LEFT, wide, WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
		name_y = at.y - 2.0
	on.draw_string(font, Vector2(left, name_y), goal["name"], HORIZONTAL_ALIGNMENT_LEFT, wide, WfMenuLook.NAME_PX, WfMenuLook.INK)
