class_name WfListPicture
extends WfMenuPicture
## A few choices under each other, large enough for a thumb; in two columns where the screen is too low for one.

const ROW_AT_LEAST_PX := 52.0
const ROW_AT_MOST_PX := 68.0
const COLUMN_AT_MOST_PX := 340.0
const COLUMN_GAP_PX := 16.0

func arrange(places: Array, within: Rect2) -> void:
	area = within
	if places.is_empty():
		return
	var columns := ceili(places.size() * ROW_AT_LEAST_PX / maxf(within.size.y, ROW_AT_LEAST_PX))
	var per_column := ceili(places.size() / float(columns))
	var wide := minf((within.size.x - COLUMN_GAP_PX * (columns - 1)) / columns, COLUMN_AT_MOST_PX)
	var tall := clampf(within.size.y / per_column, ROW_AT_LEAST_PX, ROW_AT_MOST_PX)
	var left := within.get_center().x - (wide * columns + COLUMN_GAP_PX * (columns - 1)) * 0.5
	for i in places.size():
		places[i].lay(Rect2(left + (i / per_column) * (wide + COLUMN_GAP_PX), within.position.y + (i % per_column) * tall, wide, tall - 4.0))
