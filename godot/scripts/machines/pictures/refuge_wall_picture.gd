class_name WfRefugeWallPicture
extends WfMenuPicture
## Touch for the water wall: particles from the Sun, the water that stops them, and the people behind it. Of the particles drawn as many come
## through as the dose is of the dose without water. Under it how much that is and how long the room stays cool.

const PARTICLES := 64
const TRIP_S := 4.0
const WALL_SHARE := 0.30
const OUTSIDE_SHARE := 0.24
const COUNTED_H := 150.0

var wall: WfRefugeMachine
var _scene := Rect2()
var _gauges: Array = []

func _init(of: WfRefugeMachine) -> void:
	wall = of

func arrange(places: Array, within: Rect2) -> void:
	super(places, within)
	upright = within.size.y > within.size.x
	var foot := WfRefugeLook.tall_of(2, upright)
	_scene = Rect2(within.position, within.size - Vector2(0, foot + 12.0))
	_gauges = WfRefugeLook.places_for(Rect2(within.position + Vector2(0, within.size.y - foot), Vector2(within.size.x, foot)), 2, upright)

## along: from the Sun (0) into the room (1); across: to the side.
func _at(along: float, across: float) -> Vector2:
	return _scene.position + _scene.size * (Vector2(across, along) if upright else Vector2(along, across))

func _part(from: float, to: float) -> Rect2:
	var corner := _at(from, 0.0)
	return Rect2(corner, _at(to, 1.0) - corner)

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	var filled: float = wall.now()["filled"]
	var wall_to := OUTSIDE_SHARE + WALL_SHARE
	var water_from := wall_to - WALL_SHARE * filled
	on.draw_style_box(WfMenuLook.box(Color(WfMachineLook.ink_of(wall.dial()), 0.08), WfMachineLook.ink_of(wall.dial()), 14, 2), _part(wall_to + 0.01, 1.0))
	_draw_the_water(on, water_from, wall_to, filled)
	WfRefugeLook.the_twelve(on, _part(wall_to + 0.03, 0.98).grow(-4.0), wall.people_feel())
	_draw_the_particles(on, water_from, wall_to, now_s)
	if filled > 0.0:
		WfMenuLook.write(on, "%d cm water" % roundi(wall.now()["water_cm"]), _part(water_from, wall_to).get_center(), WfMenuLook.NAME_PX, WfMenuLook.INK)
	_draw_the_gauges(on)

func _draw_the_water(on: CanvasItem, from: float, to: float, filled: float) -> void:
	var whole := _part(OUTSIDE_SHARE, to)
	on.draw_style_box(WfMenuLook.box(Color(WfMenuLook.RAISED, 0.5), WfMenuLook.LINE, 8, 2), whole)
	if filled <= 0.0:
		WfMenuLook.write(on, "empty", whole.get_center(), WfMenuLook.NAME_PX, WfMenuLook.WARNING)
		return
	on.draw_style_box(WfMenuLook.box(Color(WfMachineLook.WATER, 0.55), WfMachineLook.WATER, 8, 2), _part(from, to))

func _draw_the_particles(on: CanvasItem, water_from: float, wall_to: float, now_s: float) -> void:
	var ahead := (_at(1.0, 0.5) - _at(0.0, 0.5)).normalized()
	var come_through := ceili(PARTICLES * wall.now()["msv"][1] / wall.emptied()["msv"][1])
	for i in PARTICLES:
		var spread := WfMachineLook.scattered(i)
		var gets_to := 0.97 if i < come_through else lerpf(water_from + 0.01, wall_to - 0.02, spread.x ** 1.6)
		var along := fposmod(now_s / TRIP_S + sin(i * 12.9898) * 43.7585, 1.0)
		if along < gets_to:
			WfRefugeLook.particle(on, _at(along, 0.03 + 0.94 * spread.y), ahead)
		else:
			on.draw_circle(_at(gets_to, 0.03 + 0.94 * spread.y), 2.0, Color(WfRefugeLook.PARTICLE, 0.35), true, -1.0, true)

func _draw_the_gauges(on: CanvasItem) -> void:
	var msv: Array = wall.now()["msv"]
	WfRefugeLook.gauge(on, _gauges[0], "Gets through", WfRefugeLook.in_msv(msv), msv, wall.emptied()["msv"][1], wall.allowed_msv(),
		"%d: NASA's limit" % roundi(wall.allowed_msv()), WfMachineLook.ink_of(wall.dial()))
	var cool_h = wall.now()["too_hot_after_h"]
	var hours: float = cool_h if cool_h != null else 0.0
	WfRefugeLook.gauge(on, _gauges[1], "Cool for", "%d hours" % int(hours) if hours > 0.0 else "no time", [hours, hours], COUNTED_H, wall.stay.planned_h(),
		"%d h: the stores end" % int(wall.stay.planned_h()), WfMenuLook.COOLANT if wall.stays_cool_long_enough() else WfMenuLook.WARNING)
