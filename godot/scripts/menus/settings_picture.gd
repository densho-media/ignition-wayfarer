class_name WfSettingsPicture
extends WfLinesPicture
## The settings of the Controls menu on their lines, under the same row of tabs as the actions (WfActionsPicture).

func arrange(places: Array, within: Rect2) -> void:
	var tabs_tall := rows(places.filter(func(place): return place.spot == WfActionsPicture.TAB), within)
	var below := tabs_tall + 2.0 * PLACE_GAP_PX
	super(places.filter(func(place): return place.spot != WfActionsPicture.TAB), Rect2(within.position + Vector2(0, below), within.size - Vector2(0, below)))
