class_name WfAtlasMapPicture
extends WfMenuPicture
## Both rings from aft, a mark for each of their 24 bays: lit where a visitor has opened something, plain where something can be opened, dark
## where a bay is still shut. Every rule's icon stands at its bay; the rules themselves are rows beside or under the rings.

const RINGS_SHARE := 0.44
const RINGS_TALL_SHARE := 0.36
const GAP_PX := 16.0
const COLUMN_WIDE_PX := 168.0
const ROW_PX := 48.0
const ROW_AT_MOST_PX := 72.0
const BAND_SHARE := 0.13
const MARK_GAP_DEG := 1.6
const ICON_SHARE := 0.21
const ICON_AT_MOST_PX := 24.0

var atlas: WfAtlas
var points: WfAtlasPoints
var _middles := []
var _radius := 60.0

func _init(of: WfAtlas, stands_among: WfAtlasPoints) -> void:
	atlas = of
	points = stands_among

static func spot_of(rule: WfAtlasRule) -> String:
	return WfAtlas.bay_id(rule.ring, rule.bay_deg)

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	var rings := within
	var rows := within
	if upright:
		rings.size.y = within.size.y * RINGS_TALL_SHARE
		rows = Rect2(within.position + Vector2(0, rings.size.y + GAP_PX), within.size - Vector2(0, rings.size.y + GAP_PX))
	else:
		rings.size.x = within.size.x * RINGS_SHARE
		rows = Rect2(within.position + Vector2(rings.size.x + GAP_PX, 0), within.size - Vector2(rings.size.x + GAP_PX, 0))
	_middles.clear()
	_radius = minf((rings.size.x - GAP_PX) * 0.25, rings.size.y * 0.5) - 1.0
	for side in [-1.0, 1.0]:
		_middles.append(rings.get_center() + Vector2(side * (_radius + GAP_PX * 0.5), 0))
	_lay_the_rows(places, rows)

func _lay_the_rows(places: Array, within: Rect2) -> void:
	var columns := maxi(int(within.size.x / COLUMN_WIDE_PX), 1)
	while columns > 1 and places.size() <= (columns - 1) * int(within.size.y / ROW_PX):
		columns -= 1
	var count := ceili(float(places.size()) / columns)
	var cell := Vector2(within.size.x / columns, minf(within.size.y / count, ROW_AT_MOST_PX))
	var top := within.position.y + (0.0 if upright else (within.size.y - cell.y * count) * 0.5)
	for i in places.size():
		if places[i].tall_for(cell.x - 4.0) > cell.y:
			places[i].note = ""                                       # its picture page names the room
		places[i].lay(Rect2(Vector2(within.position.x + cell.x * (i / count), top + cell.y * (i % count)), cell - Vector2(4.0, 2.0)))

func draw(on: CanvasItem) -> void:
	for i in WfAtlas.RINGS.size():
		draw_ring(on, atlas, WfAtlas.RINGS[i], _middles[i], _radius)
	for rule in atlas.rules:
		var ring := WfAtlas.RINGS.find(rule.ring)
		WfMenuIcons.put(on, rule.icon, _middles[ring] + towards(atlas, rule.ring, rule.bay_deg) * _radius * (1.0 - BAND_SHARE - ICON_SHARE * 0.62),
			minf(_radius * ICON_SHARE, ICON_AT_MOST_PX), ink_of(rule))
	_draw_the_visitor(on)

static func towards(shown: WfAtlas, ring: String, deg: float) -> Vector2:
	return -Vector2.from_angle(deg_to_rad(deg) + float(shown.circuits[ring]["phase_rad"]))

func ink_of(rule: WfAtlasRule) -> Color:
	return WfMenuLook.CHOSEN if atlas.is_met(rule) else WfMenuLook.INK if atlas.can_be_met(rule) else WfMenuLook.SHUT

static func bay_ink(shown: WfAtlas, ring: String, deg: int) -> Color:
	return WfMenuLook.CHOSEN if shown.is_explored(ring, deg) else WfMenuLook.QUIET if shown.is_open(ring, deg) else WfMenuLook.LINE

static func draw_ring(on: CanvasItem, shown: WfAtlas, ring: String, middle: Vector2, radius: float) -> void:
	var band := radius * BAND_SHARE
	for i in WfAtlas.BAYS_A_RING:
		var deg := int(i * WfAtlas.BAY_DEG)
		var turned := towards(shown, ring, deg).angle()
		var half := deg_to_rad(WfAtlas.BAY_DEG * 0.5 - MARK_GAP_DEG)
		on.draw_arc(middle, radius - band * 0.5, turned - half, turned + half, 6, bay_ink(shown, ring, deg), band, true)
	WfMenuLook.write(on, ring.right(1), middle, int(maxf(radius * 0.3, 16.0)), WfMenuLook.QUIET, 0)

func _draw_the_visitor(on: CanvasItem) -> void:
	var ring := WfAtlas.RINGS.find(points.host.walk_zone)
	if ring >= 0:
		var turned := towards(atlas, points.host.walk_zone, rad_to_deg(atlas.angle_at(points.host.walk_zone, points.host.actor.global_position)))
		on.draw_circle(_middles[ring] + turned * _radius * (1.0 - BAND_SHARE * 0.5), _radius * BAND_SHARE * 0.42, WfMenuLook.SPACE, true, -1.0, true)
		on.draw_circle(_middles[ring] + turned * _radius * (1.0 - BAND_SHARE * 0.5), _radius * BAND_SHARE * 0.3, WfMenuLook.HERE, true, -1.0, true)
