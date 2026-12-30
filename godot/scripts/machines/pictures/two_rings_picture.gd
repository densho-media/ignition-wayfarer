class_name WfTwoRingsPicture
extends WfMenuPicture
## Touch while one ring helps the other (WfRingLending): both rings seen along their axle, turning against each other, with the people who are in
## them, the fan of their air unit and the CO₂ that has gathered. All of it is read from the one live ring.

const SPIN_S := 9.0
const FLOOR_AT := 0.86
const FAN_AT := 0.34
const SPECKS_AT_MOST := 46
const LEVER_ROOM_PX := 58.0
const SAYS_PX := 34.0
const ROUND_THE_NAMES := 0.86

var _lending: WfRingLending
var _at := {}
var _px := 0.0

func _init(of: WfRingLending) -> void:
	_lending = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	var free := Rect2(within.position, within.size - Vector2(0, LEVER_ROOM_PX))
	var each := Vector2(free.size.x, free.size.y * 0.5) if upright else Vector2(free.size.x * 0.5, free.size.y)
	_px = minf(each.x * 0.46, (each.y - SAYS_PX) * 0.5 - 4.0)
	for i in WfRingServices.RINGS.size():
		var half := Rect2(free.position + (Vector2(0, each.y) if upright else Vector2(each.x, 0)) * i, each)
		_at[WfRingServices.RINGS[i]] = half.get_center() - Vector2(0, SAYS_PX * 0.5)
	for place in places:
		if place.spot == WfMachineLoop.LEVER:
			var wide := minf(place.wide_needed(), area.size.x)
			place.lay(Rect2(area.get_center().x - wide * 0.5, area.end.y - 48.0, wide, 46.0))

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	for ring in _at:
		_draw_a_ring(on, ring, now_s)
	if _lending.beat() == WfRingLending.Beat.BROKEN:
		_draw_the_way(on, now_s)

func _draw_a_ring(on: CanvasItem, ring: String, now_s: float) -> void:
	var live := _lending.live
	var at: Vector2 = _at[ring]
	var is_dark := _lending.is_shut_down(ring)
	var air := WfRingDials.air(live, ring)
	var ink := WfMenuLook.SHUT if is_dark else WfMachineLook.ink_of(air)
	on.draw_circle(at, _px, Color(ink, 0.08), true, -1.0, true)
	on.draw_arc(at, _px * 0.96, 0.0, TAU, 96, ink, _px * 0.06, true)
	WfTwinReasons.spokes(on, at, _px, 1.0 if ring == "A" else -1.0, ink, now_s / SPIN_S)
	if not is_dark:
		_draw_the_co2(on, at, float(air["now"]) / float(air["ends_at"]), ink, now_s)
	_draw_the_people(on, at, live.people(ring), WfRingDials.felt(live, ring))
	_draw_the_fan(on, at, ring, is_dark, now_s)
	WfMenuLook.write(on, "Ring %s" % ring + (" · shut down" if is_dark else " · %d people" % live.people(ring)), at + Vector2(0, _px + 11.0), WfMenuLook.NAME_PX, WfMenuLook.INK)
	WfMenuLook.write(on, "%s · %.0f °C" % [air["says"], live.celsius(ring)], at + Vector2(0, _px + 27.0), WfMenuLook.NOTE_PX, ink)

func _draw_the_co2(on: CanvasItem, at: Vector2, gathered: float, ink: Color, now_s: float) -> void:
	for i in int(SPECKS_AT_MOST * clampf(gathered, 0.0, 1.0)):
		var spot := WfMachineLook.scattered(i)
		var out := Vector2.from_angle(TAU * spot.x + 0.1 * sin(now_s * 0.4 + i)) * _px * lerpf(FAN_AT + 0.08, FLOOR_AT - 0.1, spot.y)
		on.draw_circle(at + out, 2.4, ink, true, -1.0, true)

## Every head towards the axle, as the people stand.
func _draw_the_people(on: CanvasItem, at: Vector2, count: int, feels: float) -> void:
	var ink := WfMachineLook.GOOD.lerp(WfMenuLook.WARNING, feels)
	for i in count:
		var out := Vector2.from_angle(TAU * (i + 0.5) / count - PI * 0.5)
		on.draw_line(at + out * _px * 0.92, at + out * _px * FLOOR_AT, ink, 3.0, true)
		on.draw_circle(at + out * _px * (FLOOR_AT - 0.03), maxf(_px * 0.035, 2.6), ink, true, -1.0, true)

func _draw_the_fan(on: CanvasItem, at: Vector2, ring: String, is_dark: bool, now_s: float) -> void:
	var px := _px * FAN_AT * 0.8
	if not _lending.has_a_fan(ring):
		WfMenuLook.dashes(on, WfMenuLook.ellipse(at, Vector2.ONE * px), WfMenuLook.WARNING, 2.0, 7.0)
		WfMenuLook.write(on, "lent", at, WfMenuLook.NOTE_PX, WfMenuLook.WARNING)
		return
	var is_broken := _lending.has_a_broken_fan(ring)
	var runs := _lending.live.has_power(ring, "CO2")
	WfMachineLook.fan(on, at, px, now_s if runs else 0.0, WfMenuLook.WARNING if is_broken else WfMenuLook.INK if runs else WfMenuLook.SHUT)
	if is_broken:
		on.draw_line(at - Vector2.ONE * px * 0.7, at + Vector2.ONE * px * 0.7, WfMenuLook.WARNING, 4.0, true)

## Upright, the names stand between the rings, so the way bows round them.
func _draw_the_way(on: CanvasItem, now_s: float) -> void:
	var from: Vector2 = _at[_lending.mine]
	var to: Vector2 = _at[_lending.theirs]
	var leaves := Vector2.RIGHT * _px * FAN_AT if upright else (to - from).normalized() * _px * FAN_AT
	var arrives := leaves if upright else -leaves
	var bows := Vector2.RIGHT * _px * ROUND_THE_NAMES if upright else Vector2.ZERO
	WfMenuLook.flow(on, PackedVector2Array([from + leaves, (from + to) * 0.5 + bows, to + arrives]), WfMenuLook.CHOSEN, true, now_s)
