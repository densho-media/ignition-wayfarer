class_name WfRefugeStormPicture
extends WfMenuPicture
## Touch for the storm watch: the Sun, four places to be, the flash that has arrived and the particles behind it on their longer way; under it what
## somebody outside gets and somebody in the refuge, and how long the storm lasts. The way is not to scale.

const SWARM := 26
const SWARM_LONG := 0.30
const SUN_PX := 24.0
const PLACE_WIDE_PX := 74.0
const PLACE_TALL_PX := 66.0
const BESIDE_WIDE_PX := 130.0
const SWARM_WIDE_PX := 18.0
const PEAK_OF_A_BEND := 0.75             # of a cubic curve whose two pulls are equal
const RAY_PIECE_PX := 8.0 * TAU / 0.6
const WAY_STEPS := 40
const LONGEST_H := 90.0

var watch: WfRefugeStormWatch
var _places: Array = []
var _gauges: Array = []
var _sun := Vector2.ZERO
var _outward := Vector2.RIGHT           # the line of places, away from the Sun
var _line_ends := Vector2.ZERO
var _swings_out := 0.0                  # how far beside that line the particles' way is pulled

func _init(of: WfRefugeStormWatch) -> void:
	watch = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	_places = places
	var foot := WfRefugeLook.tall_of(3, upright)
	_gauges = WfRefugeLook.places_for(Rect2(within.position + Vector2(0, within.size.y - foot), Vector2(within.size.x, foot)), 3, upright)
	var sky := within.size.y - foot - 12.0
	_outward = Vector2.DOWN if upright else Vector2.RIGHT
	var beside := within.size.x * 0.5 if upright else minf(sky - PLACE_TALL_PX * 0.6, sky * 0.66)
	_sun = within.position + (Vector2(beside, SUN_PX + 8.0) if upright else Vector2(SUN_PX + 8.0, beside))
	_swings_out = (beside - SWARM_WIDE_PX) / PEAK_OF_A_BEND
	_line_ends = _sun + _outward * ((sky if upright else within.size.x) - SUN_PX - 8.0)
	var pitch := (_sun.distance_to(_line_ends) - SUN_PX) / places.size()
	var half_disc := WfMenuPlace.DISC_TARGET_PX * 0.5
	for i in places.size():
		var middle := _sun + _outward * (SUN_PX + pitch * (i + 0.5))
		var corner := Vector2(half_disc if upright else PLACE_WIDE_PX * 0.5, half_disc)
		places[i].lay(Rect2(middle - corner, Vector2(BESIDE_WIDE_PX, half_disc * 2.0) if upright else Vector2(PLACE_WIDE_PX, PLACE_TALL_PX)), upright)

func _here() -> Vector2:
	return _places[_places.find_custom(func(place): return place.spot == watch.place)].disc_middle()

## The bent way of the particles, from the Sun to the ship.
func _on_the_way(along: float) -> Vector2:
	var here := _here()
	var pulls := Vector2(_outward.y, _outward.x) * -minf(_swings_out, _sun.distance_to(here) * 0.8)
	return _sun.bezier_interpolate(_sun + pulls, here + pulls, here, along)

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	var beat := watch.beat()
	on.draw_line(_sun, _line_ends, WfMenuLook.LINE, 1.5, true)
	if beat != WfRefugeStormWatch.Beat.QUIET:
		_draw_the_particles(on, beat, now_s)
	if beat == WfRefugeStormWatch.Beat.FLASH:
		_draw_the_flash(on, _sun.distance_to(_here()) - WfMenuPlace.DISC_PX - 3.0, now_s)
	on.draw_circle(_sun, SUN_PX, WfMenuLook.SUN, true, -1.0, true)
	if beat in [WfRefugeStormWatch.Beat.FLASH, WfRefugeStormWatch.Beat.STORM]:
		on.draw_arc(_sun, SUN_PX + 6.0 + 2.0 * sin(now_s * 5.0), 0.0, TAU, 40, WfMenuLook.CHOSEN, 3.0, true)
	_draw_the_gauges(on, beat)

## In pieces of whole waves, so that a long way is drawn as finely as a short one.
func _draw_the_flash(on: CanvasItem, reaches: float, now_s: float) -> void:
	var from := SUN_PX
	while from < reaches:
		WfMachineLook.ray(on, _sun + _outward * from, _sun + _outward * minf(from + RAY_PIECE_PX, reaches), now_s, WfMenuLook.SUN)
		from += RAY_PIECE_PX

func _draw_the_particles(on: CanvasItem, beat: WfRefugeStormWatch.Beat, now_s: float) -> void:
	var way := PackedVector2Array()
	for i in WAY_STEPS + 1:
		way.append(_on_the_way(float(i) / WAY_STEPS))
	on.draw_polyline(way, Color(WfRefugeLook.PARTICLE, 0.25), 1.5, true)
	if beat == WfRefugeStormWatch.Beat.OVER:
		return
	var front := watch.on_their_way()
	for i in SWARM:
		var spread := WfMachineLook.scattered(i)
		var behind := front - spread.x * SWARM_LONG
		if beat == WfRefugeStormWatch.Beat.STORM:
			behind = fposmod(spread.x + now_s * 0.25, 1.0)
		if behind > 0.0:
			WfRefugeLook.particle(on, _on_the_way(behind) + Vector2(_outward.y, _outward.x) * (spread.y - 0.5) * SWARM_WIDE_PX, (_on_the_way(behind + 0.01) - _on_the_way(behind)).normalized(), 2.2)

func _draw_the_gauges(on: CanvasItem, beat: WfRefugeStormWatch.Beat) -> void:
	var allowed := watch.allowed_msv()
	for i in 2:
		var who: String = [WfRefugeStormWatch.OUTSIDE, WfRefugeStormWatch.INSIDE][i]
		var got: Array = watch.got_msv(who)
		var head := 8.0
		var beside: Rect2 = _gauges[i].grow_individual(-head * 4.4, 0.0, 0.0, 0.0)
		WfMachineLook.person(on, _gauges[i].position + Vector2(head * 1.8, head * 1.5), head, watch.feels(who))
		WfRefugeLook.gauge(on, beside, ["Outside", "In the refuge"][i], WfRefugeLook.in_msv(got), got, watch.worst_msv(), allowed,
			"%d: NASA's limit" % roundi(allowed), WfRefugeLook.ink_of_dose(got[1], allowed))
	var hours := watch.hours() if beat != WfRefugeStormWatch.Beat.QUIET else 0.0
	WfRefugeLook.gauge(on, _gauges[2], "Since the flash", WfRefugeStormWatch.in_time(hours), [hours, hours], LONGEST_H, watch.stay.planned_h(),
		"%d h: the stores end" % int(watch.stay.planned_h()), WfMenuLook.CHOSEN)
