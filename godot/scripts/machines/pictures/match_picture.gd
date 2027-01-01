class_name WfMatchPicture
extends WfMenuPicture
## Touch while a visitor matches the two rings (WfRingMatch): both rings seen along the axle, the heavier one drawn thicker, and between them the ship,
## which turns as long as they do not cancel. The turning is drawn far faster than it is; the number is true.

const RINGS := ["A", "B"]
const LEVER_ROOM_PX := 58.0
const SAYS_PX := 34.0
const SPIN_S := 9.0
const RIM := {"lighter": 0.07, "heavier": 0.13}
const SHIP_TURNS_S := 12.0
const SHIP_BAND_PX := 96.0              # between the two rings on an upright phone
const LARGEST_SHIP_PX := 26.0

var _rings: WfRingMatch
var _at := {}
var _px := 0.0
var _turned := 0.0
var _drawn_s := NAN

func _init(of: WfRingMatch) -> void:
	_rings = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	var free := Rect2(within.position, within.size - Vector2(0, LEVER_ROOM_PX))
	if upright:
		_px = minf(free.size.x * 0.42, (free.size.y - 2.0 * SAYS_PX - SHIP_BAND_PX) * 0.25)
		var apart := Vector2(0, _px + (SHIP_BAND_PX + SAYS_PX) * 0.5)
		_at = {"A": free.get_center() - apart - Vector2(0, SAYS_PX * 0.5), "B": free.get_center() + apart - Vector2(0, SAYS_PX * 0.5)}
	else:
		_px = minf(free.size.x * 0.21, (free.size.y - SAYS_PX) * 0.46)
		for i in RINGS.size():
			_at[RINGS[i]] = free.position + Vector2(free.size.x * (0.23 if i == 0 else 0.77), (free.size.y - SAYS_PX) * 0.5)
	for place in places:
		if place.spot == WfMachineLoop.LEVER:
			var wide := minf(place.wide_needed(), area.size.x)
			place.lay(Rect2(area.get_center().x - wide * 0.5, area.end.y - 48.0, wide, 46.0))

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	var ink := WfMachineLook.GOOD if _rings.ship_is_still() else WfMenuLook.WARNING
	for ring in RINGS:
		_draw_a_ring(on, ring, ink, now_s)
	_draw_the_ship(on, ink, now_s)

func _draw_a_ring(on: CanvasItem, ring: String, ink: Color, now_s: float) -> void:
	var at: Vector2 = _at[ring]
	var turns := 1.0 if ring == "A" else -1.0
	var rim: float = _px * (RIM["heavier"] if ring == _rings.p["heavier"] else RIM["lighter"])
	on.draw_arc(at, _px * 0.9, 0.0, TAU, 96, ink, rim, true)
	WfTwinReasons.spokes(on, at, _px * 0.9, turns, ink, now_s / SPIN_S * _rings.rpm(ring) / float(_rings.p["rpm"]))
	var share := _rings.water_kg(ring) / float(_rings.p["water_needed_kg"])
	for i in 3 if share > 0.0 else 0:
		on.draw_circle(at + Vector2.from_angle(TAU * i / 3.0 - PI * 0.5) * _px * 0.66, _px * 0.12 * sqrt(share), WfMachineLook.WATER, true, -1.0, true)
	WfMenuLook.write(on, "Ring %s · %.2f rpm" % [ring, _rings.rpm(ring)], at + Vector2(0, _px + 11.0), WfMenuLook.NAME_PX, WfMenuLook.INK)
	if share > 0.0:
		WfMenuLook.write(on, "+%.2f t water" % (_rings.water_kg(ring) * 0.001), at + Vector2(0, _px + 27.0), WfMenuLook.NOTE_PX, WfMachineLook.WATER)

func _draw_the_ship(on: CanvasItem, ink: Color, now_s: float) -> void:
	if not is_nan(_drawn_s):
		_turned += (now_s - _drawn_s) * TAU / SHIP_TURNS_S * _rings.ship_turns_deg_h() / _rings.as_built_deg_h()
	_drawn_s = now_s
	var at: Vector2 = (_at["A"] + _at["B"]) * 0.5 + (Vector2(-_px * 0.5, SAYS_PX * 0.5) if upright else Vector2.ZERO)
	var px := minf(_px * 0.28, LARGEST_SHIP_PX) if upright else _px * 0.28
	on.draw_circle(at, px, WfMenuLook.RAISED, true, -1.0, true)
	on.draw_arc(at, px, 0.0, TAU, 40, WfMenuLook.INK, 2.0, true)
	for i in 4:
		var out := Vector2.from_angle(_turned + TAU * i / 4.0)
		on.draw_line(at + out * px * 0.35, at + out * px * (1.5 if i % 2 == 0 else 1.0), WfMenuLook.INK, 3.0, true)
	var says := at + (Vector2(_px * 0.75, -8.0) if upright else Vector2(0, px * 1.5 + 12.0))
	WfMenuLook.write(on, "the ship", says, WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	WfMenuLook.write(on, "still" if _rings.ship_is_still() else "%.0f° an hour" % _rings.ship_turns_deg_h(), says + Vector2(0, 16.0), WfMenuLook.NAME_PX, ink)
