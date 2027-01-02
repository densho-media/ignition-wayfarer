class_name WfRingsStopPicture
extends WfMenuPicture
## Both rings along their axle with their people, and what runs short in the one where time waits: its sign in the middle and how much is left round it.

const ICONS := {WfRingsWatch.AIR: "fan", WfRingsWatch.COOLING: "cooler", WfRingsWatch.WATER: "drop", WfRingsWatch.FOOD: "shelf"}
const SAYS_PX := 24.0
const GAUGE_AT := 0.5
const FULL_DAYS := 10.0
const SPIN_S := 9.0

var _rings: WfRingsUnderWay
var _for := ""
var _in := ""

func _init(of: WfRingsUnderWay) -> void:
	_rings = of
	_for = of.short_of()
	_in = of.ring_waiting()

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	area.size.y -= WfMenuPicture.rows(places, Rect2(within.position, Vector2(within.size.x, 0))) + ROW_GAP_PX
	WfMenuPicture.rows(places, Rect2(within.position.x, area.end.y + ROW_GAP_PX, within.size.x, 0))

func draw(on: CanvasItem) -> void:
	var each := Vector2(area.size.x, area.size.y * 0.5) if upright else Vector2(area.size.x * 0.5, area.size.y)
	var px := minf(each.x * 0.44, (each.y - SAYS_PX) * 0.48)
	for i in WfRingServices.RINGS.size():
		var at := area.position + each * 0.5 + (Vector2(0, each.y) if upright else Vector2(each.x, 0)) * i - Vector2(0, SAYS_PX * 0.5)
		_draw_a_ring(on, WfRingServices.RINGS[i], at, px)

func _draw_a_ring(on: CanvasItem, ring: String, at: Vector2, px: float) -> void:
	var live := _rings.live
	var is_short := _for != "" and (_in == ring or _in == "")
	var ink := WfMenuLook.WARNING if is_short else WfMenuLook.AIR
	on.draw_circle(at, px, Color(ink, 0.08), true, -1.0, true)
	on.draw_arc(at, px * 0.96, 0.0, TAU, 96, ink, px * 0.06, true)
	WfTwinReasons.spokes(on, at, px, 1.0 if ring == "A" else -1.0, ink, WfMachineLook.seconds() / SPIN_S if not is_short else 0.0)
	for i in live.people(ring):
		var out := Vector2.from_angle(TAU * (i + 0.5) / live.people(ring) - PI * 0.5)
		on.draw_line(at + out * px * 0.92, at + out * px * 0.84, ink, 3.0, true)
		on.draw_circle(at + out * px * 0.81, maxf(px * 0.035, 2.6), ink, true, -1.0, true)
	if is_short:
		on.draw_circle(at, px * GAUGE_AT, WfMenuLook.SPACE, true, -1.0, true)
		on.draw_arc(at, px * GAUGE_AT, 0.0, TAU, 72, WfMenuLook.LINE, maxf(px * 0.05, 3.0), true)
		on.draw_arc(at, px * GAUGE_AT, -PI * 0.5, -PI * 0.5 + TAU * _reading(ring), 72, ink, maxf(px * 0.05, 3.0), true)
		WfMenuIcons.put(on, ICONS[_for], at, px * 0.5, ink)
	WfMenuLook.write(on, "Ring %s · %s" % [ring, _in_numbers(ring) if is_short else "well"], at + Vector2(0, px + 13.0), WfMenuLook.NAME_PX, ink)

## Of ten days of water or food, or of the dial up to where people come to harm.
func _reading(ring: String) -> float:
	match _for:
		WfRingsWatch.WATER, WfRingsWatch.FOOD: return clampf(_days_left(ring) / FULL_DAYS, 0.0, 1.0)
	var dial := _dial(ring)
	return clampf(float(dial["now"]) / float(dial["ends_at"]), 0.0, 1.0)

func _in_numbers(ring: String) -> String:
	return "%.0f day left" % _days_left(ring) if _for in [WfRingsWatch.WATER, WfRingsWatch.FOOD] else str(_dial(ring)["says"])

func _dial(ring: String) -> Dictionary:
	return WfRingDials.air(_rings.live, ring) if _for == WfRingsWatch.AIR else WfRingDials.heat(_rings.live, ring)

func _days_left(ring: String) -> float:
	return _rings.watch.water_days(ring) if _for == WfRingsWatch.WATER else _rings.watch.food_days()
