class_name WfRingPicture
extends WfMenuPicture
## The ring's air controls where they act: a damper pair on every bulkhead, the fans in the middle of the ring, the two units beside the sector
## that holds them. Without places it is just the ring, to look at beside a text.

const FANS := "fans"
const DAMPER_OUT_PX := 27.0
const ROOM_OUTSIDE_PX := 48.0
const LOOK_AT_PX := 34.0
const FANS_FIT_FROM_PX := 330.0         # a lower picture has no room for a name in the middle of the ring

var scene: WfRingScene
var pointed := ""
var _joins := []

func _init(shown: WfRingScene, points_at := "") -> void:
	scene = shown
	pointed = points_at

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	_joins.clear()
	var fans_inside := upright or within.size.y >= FANS_FIT_FROM_PX
	var beside := places.filter(func(place): return not scene.has_bulkhead(place.spot) and not (place.spot == FANS and fans_inside))
	var ring := within
	if not beside.is_empty():
		if upright:
			var tall := WfMenuPicture.rows(beside, Rect2(within.position, Vector2(within.size.x, 0)))
			WfMenuPicture.rows(beside, Rect2(within.position.x, within.end.y - tall, within.size.x, tall))
			ring.size.y -= tall + 10.0
		else:
			var wide: float = beside.reduce(func(most, place): return maxf(most, place.wide_needed()), 0.0)
			var left := maxf(within.position.x, within.get_center().x - within.size.y * 0.5 - wide - 60.0)
			var y := within.get_center().y - beside.size() * 27.0
			for place in beside:
				place.lay(Rect2(left, y, place.wide_needed(), 50.0))
				y += 54.0
			ring = ring.grow_side(SIDE_LEFT, -(left - within.position.x) - wide)
			ring.size.x = minf(ring.size.x, within.size.y + 120.0)
	scene.fit(ring, ROOM_OUTSIDE_PX if not places.is_empty() else LOOK_AT_PX)
	for place in places:
		if place.spot == FANS and fans_inside:
			var wide := minf(maxf(WfMenuLook.size_of(place.name_shown(), WfMenuLook.NAME_PX).x + 8.0, 60.0), scene.radius)
			place.lay(Rect2(scene.middle - Vector2(wide * 0.5, WfMenuPlace.DISC_TARGET_PX * 0.5 + 8.0), Vector2(wide, 78.0)), false)
		elif scene.has_bulkhead(place.spot):
			place.lay_disc(scene.bulkhead(place.spot, DAMPER_OUT_PX))
		else:
			_joins.append(place)

func draw(on: CanvasItem) -> void:
	for place in _joins:
		if is_instance_valid(place):
			var from: Vector2 = place.disc_middle() - Vector2(0, WfMenuPlace.DISC_PX) if upright else Vector2(place.position.x + place.size.x + 2.0, place.disc_middle().y)
			WfMenuLook.join(on, from, scene.spot(place.spot), Color(WfMenuLook.CHOSEN, 0.75), not upright)
	scene.draw(on)
	if pointed != "":
		_draw_the_pointer(on)

func _draw_the_pointer(on: CanvasItem) -> void:
	var at := scene.room(pointed, -WfRingScene.BAND_PX * 0.5)
	on.draw_arc(at, 17.0 + 2.0 * sin(Time.get_ticks_msec() * 0.004), 0.0, TAU, 32, WfMenuLook.CHOSEN, 2.4, true)
	on.draw_line(at.lerp(scene.middle, 17.0 / scene.radius), scene.middle, WfMenuLook.CHOSEN, 1.6, true)
	on.draw_circle(scene.middle, 21.0, WfMenuLook.CHOSEN, true, -1.0, true)
	WfMenuIcons.put(on, "bag", scene.middle, 26.0, WfMenuLook.ON_CHOSEN)
