class_name WfLinesPicture
extends WfMenuPicture
## Many places as a few lines with stations: each line starts at the figure its stations act on (you, the drone, the ship) and runs through
## their discs, so what belongs together hangs on one line.

const HEAD_PX := 42.0
const HEAD_DISC_PX := 17.0
const PLACE_PX := 47.0
const PLACE_ROOMY_PX := 60.0
const COLUMN_AT_LEAST_PX := 152.0
const COLUMN_AT_MOST_PX := 236.0
const GROUP_GAP_PX := 10.0

var groups := []                        # [id, icon, name], in the order they are shown
var beside := 0.0                       # room kept free on the left for something else
var _lines := []                        # {"group", "head": Vector2, "points": PackedVector2Array}

func _init(shown: Array) -> void:
	groups = shown

func _of(places: Array, id: String) -> Array:
	return places.filter(func(place): return place.spot == id)

func arrange(places: Array, within: Rect2) -> void:
	area = Rect2(within.position + Vector2(beside, 0), within.size - Vector2(beside, 0))
	upright = area.size.y > area.size.x
	_lines.clear()
	var filled := groups.filter(func(group): return not _of(places, group[0]).is_empty())
	if upright:
		_arrange_down(places, filled)
	else:
		_arrange_across(places, filled)

func _columns_of(count: int, tall: float) -> int:
	return ceili(count / maxf(floorf((tall - HEAD_PX) / PLACE_PX), 1.0))

func _arrange_across(places: Array, filled: Array) -> void:
	var columns: Array = filled.map(func(group): return _columns_of(_of(places, group[0]).size(), area.size.y))
	var wide := minf((area.size.x - GROUP_GAP_PX * (filled.size() - 1)) / columns.reduce(func(sum, n): return sum + n, 0), COLUMN_AT_MOST_PX)
	var x := area.position.x
	for i in filled.size():
		var own := _of(places, filled[i][0])
		var tall := clampf((area.size.y - HEAD_PX) / ceili(own.size() / float(columns[i])), PLACE_PX, PLACE_ROOMY_PX)
		_lay_group(filled[i], own, Vector2(x, area.position.y), columns[i], wide, tall)
		x += columns[i] * wide + GROUP_GAP_PX

func _arrange_down(places: Array, filled: Array) -> void:
	var columns := clampi(floori(area.size.x / COLUMN_AT_LEAST_PX), 1, 3)
	var rows_needed: int = filled.reduce(func(sum, group): return sum + ceili(_of(places, group[0]).size() / float(columns)), 0)
	var tall := clampf((area.size.y - filled.size() * (HEAD_PX + GROUP_GAP_PX)) / maxi(rows_needed, 1), 40.0, PLACE_ROOMY_PX)
	var y := area.position.y
	for group in filled:
		var own := _of(places, group[0])
		var used := mini(columns, own.size())
		_lay_group(group, own, Vector2(area.position.x, y), used, area.size.x / columns, tall)
		y += HEAD_PX + ceili(own.size() / float(used)) * tall + GROUP_GAP_PX

func _lay_group(group: Array, own: Array, at: Vector2, columns: int, wide: float, tall: float) -> void:
	var per_column := ceili(own.size() / float(columns))
	var head := at + Vector2(WfMenuPlace.DISC_PX + WfMenuPlace.PAD_PX, HEAD_PX * 0.5)
	var line := {"group": group, "head": head, "columns": []}
	for i in own.size():
		var column := i / per_column
		own[i].lay(Rect2(at.x + column * wide, at.y + HEAD_PX + (i % per_column) * tall, wide, tall))
		if i % per_column == 0:
			line["columns"].append([])
		line["columns"][-1].append(own[i])
	_lines.append(line)

func draw(on: CanvasItem) -> void:
	for line in _lines:
		_draw_line(on, line)

func _draw_line(on: CanvasItem, line: Dictionary) -> void:
	var head: Vector2 = line["head"]
	var ink := WfMenuLook.EDGE
	for column in line["columns"]:
		if column.any(func(place): return not is_instance_valid(place)):
			return
		var first: Vector2 = column[0].disc_middle()
		var last: Vector2 = column[-1].disc_middle()
		if absf(first.x - head.x) > 1.0:
			var corner := Vector2(first.x, head.y)
			var bend := PackedVector2Array([head, corner - Vector2(12, 0)])
			for i in 7:
				bend.append(corner + Vector2(-12, 12) + Vector2(sin(PI * 0.5 * i / 6.0), -cos(PI * 0.5 * i / 6.0)) * 12.0)
			on.draw_polyline(bend, ink, 2.0, true)
			on.draw_line(corner + Vector2(0, 12), last, ink, 2.0, true)
		else:
			on.draw_line(head, last, ink, 2.0, true)
	on.draw_circle(head, HEAD_DISC_PX, WfMenuLook.HERE, true, -1.0, true)
	WfMenuIcons.put(on, line["group"][1], head, 22.0, WfMenuLook.ON_CHOSEN)
	var name_at := head + Vector2(HEAD_DISC_PX + 8.0, 0)
	var name_size := WfMenuLook.size_of(line["group"][2], WfMenuLook.NAME_PX)
	on.draw_rect(Rect2(name_at + Vector2(-3, -name_size.y * 0.5), name_size + Vector2(8, 0)), WfMenuLook.SPACE)
	WfMenuLook.write(on, line["group"][2], name_at + Vector2(name_size.x * 0.5, 0), WfMenuLook.NAME_PX, WfMenuLook.HERE)
