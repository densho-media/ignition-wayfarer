extends WfAtlasRule

const STORES := [["Food", "pot"], ["Water", "tank"], ["Room", "shelf"]]
const FILLED := {-1: [0.25, 0.50, 0.75], 0: [0.95, 0.40, 0.60], 1: [0.95, 0.95, 0.15]}

func _init() -> void:
	name = "The shortage moves"
	says = "Plenty of one thing only moves the shortage to the next. The emptiest store decides."
	icon = "shelf"
	room = "pantry"
	ring = "RING_A"
	bay_deg = 300
	add_try("Fill the food", "pot", "Food for everybody. Now the water runs out first.")
	add_try("Fill the water too", "tank", "Both are full. Now there is no room left for anything else.")

func draw(on: CanvasItem, within: Rect2, tried: int, _seconds: float) -> void:
	var filled: Array = FILLED[tried]
	var wide := minf(within.size.x * 0.22, within.size.y * 0.5)
	for i in STORES.size():
		var is_short: bool = filled[i] == filled.min()
		var ink := WfMenuLook.WARNING if is_short else WfMenuLook.EDGE
		var x := within.position.x + within.size.x * (i + 0.5) / STORES.size()
		var store := Rect2(x - wide * 0.5, within.position.y + 2.0, wide, within.size.y * 0.74)
		var full := store.grow(-4.0)
		full.position.y += full.size.y * (1.0 - filled[i])
		full.size.y *= filled[i]
		on.draw_style_box(WfMenuLook.box(Color(WfMenuLook.WARNING if is_short else WfMachineLook.GOOD, 0.55), Color.TRANSPARENT, 5, 0), full)
		on.draw_style_box(WfMenuLook.box(Color.TRANSPARENT, ink, 9, 3 if is_short else 2), store)
		WfMenuIcons.put(on, STORES[i][1], Vector2(x, store.get_center().y), wide * 0.42, WfMenuLook.INK)
		WfMenuLook.write(on, STORES[i][0], Vector2(x, store.end.y + within.size.y * 0.11), WfMenuLook.NAME_PX, WfMenuLook.WARNING if is_short else WfMenuLook.INK)
