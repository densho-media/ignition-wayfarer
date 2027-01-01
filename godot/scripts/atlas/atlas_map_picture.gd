class_name WfAtlasMapPicture
extends WfMenuPicture
## Both rings from aft, one over the other on an upright phone, a mark for each of their 24 bays: lit where a visitor has opened something,
## plain where something can be opened, dark where a bay is still shut. Every rule is a disc at its bay, its name shows while it is pointed at;
## of two rules in neighbouring bays the second stands inside the ring.

const GAP_PX := 16.0
const BAND_SHARE := 0.13
const MARK_GAP_DEG := 1.6
const NAME_UNDER_PX := 12.0
const DISC_FROM_BAND_PX := 4.0
const INSIDE_LEAST_SHARE := 0.5
const NEIGHBOURS_DEG := 20.0

var atlas: WfAtlas
var points: WfAtlasPoints
var _middles := []
var _radius := 60.0
var _stands_inside := []

func _init(of: WfAtlas, stands_among: WfAtlasPoints) -> void:
	atlas = of
	points = stands_among

static func spot_of(rule: WfAtlasRule) -> String:
	return WfAtlas.bay_id(rule.ring, rule.bay_deg)

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	var along := Vector2.DOWN if upright else Vector2.RIGHT
	var half := Vector2(within.size.x, (within.size.y - GAP_PX) * 0.5) if upright else Vector2((within.size.x - GAP_PX) * 0.5, within.size.y)
	var reach := minf(half.x, half.y - NAME_UNDER_PX) * 0.5
	_radius = reach - WfMenuPlace.DISC_TARGET_PX - DISC_FROM_BAND_PX
	_middles.clear()
	for side in [-1.0, 1.0]:
		_middles.append(within.get_center() + along * side * (reach + (NAME_UNDER_PX + GAP_PX) * 0.5))
	_stands_inside = inside_ones()
	for i in places.size():
		places[i].lay_disc(_disc_at(atlas.rules[i]))

func _disc_at(rule: WfAtlasRule) -> Vector2:
	var half_disc := WfMenuPlace.DISC_TARGET_PX * 0.5
	var from_the_middle := maxf(_radius * (1.0 - BAND_SHARE) - DISC_FROM_BAND_PX - half_disc, _radius * INSIDE_LEAST_SHARE) if _stands_inside.has(rule) \
		else _radius + DISC_FROM_BAND_PX + half_disc
	return _middles[WfAtlas.RINGS.find(rule.ring)] + towards(atlas, rule.ring, rule.bay_deg) * from_the_middle

## Every second one of a row of neighbours, the rules being in the order of their bays.
func inside_ones() -> Array:
	var inside := []
	for i in range(1, atlas.rules.size()):
		var before: WfAtlasRule = atlas.rules[i - 1]
		var rule: WfAtlasRule = atlas.rules[i]
		if rule.ring == before.ring and rule.bay_deg - before.bay_deg < NEIGHBOURS_DEG and not inside.has(before):
			inside.append(rule)
	return inside

func draw(on: CanvasItem) -> void:
	for i in WfAtlas.RINGS.size():
		draw_ring(on, atlas, WfAtlas.RINGS[i], _middles[i], _radius)
	_draw_the_visitor(on)

static func towards(shown: WfAtlas, ring: String, deg: float) -> Vector2:
	return -Vector2.from_angle(deg_to_rad(deg) + float(shown.circuits[ring]["phase_rad"]))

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
