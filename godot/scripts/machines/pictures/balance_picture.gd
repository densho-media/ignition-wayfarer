class_name WfBalancePicture
extends WfMachineLoop
## Touch for the balance: the ring seen along its axle, its three water stores, its people, and in the middle a level whose bubble leans to the heavy
## side. The ship's axle circles round the hub as far as the ring is out of balance, drawn far larger than it is.

const STORE_AT := 0.71                  # of the ring's radius
const FLOOR_AT := 0.96
const INNER_AT := 0.46
const CROWDED_DEG := 3.4
const LEVEL_AT := 0.42
const STORE_PX := 22.0
const AXLE_SWINGS := 0.2                # of the level's radius when the needle would stand at its end
const TURNING_AT := 0.52
const TURNING_AT_DEG := 90.0            # below the level, where no store stands
const TURNING_HALF_DEG := 24.0
const SHAKES_S := 1.6                   # a turn of the ring as shown

var _ring_at := Vector2.ZERO
var _ring_px := 0.0
var _said_at := Vector2.ZERO
var _balance: WfMachine

func _init(of: WfMachine) -> void:
	super(of)
	_balance = of

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	area = within
	if upright:
		_ring_px = minf(area.size.x * 0.5, (area.size.y - 92.0) * 0.5) - 6.0
		_ring_at = Vector2(area.get_center().x, area.position.y + _ring_px + 6.0)
		_said_at = Vector2(area.get_center().x, _ring_at.y + _ring_px + 22.0)
	else:
		_ring_px = minf(area.size.y * 0.5, area.size.x * 0.28) - 6.0
		_ring_at = Vector2(area.end.x - maxf(_ring_px * 1.35, area.size.x * 0.32), area.get_center().y)
		_said_at = Vector2(area.position.x + area.size.x * 0.2, area.get_center().y - 40.0)
	for place in places:
		if place.spot == LEVER:
			var wide: float = place.wide_needed()
			place.lay(Rect2(_said_at.x - wide * 0.5, _said_at.y + 28.0, wide, 46.0))
		elif place.spot.begins_with(_balance.STORE):
			place.lay_disc(_store_at(int(place.spot.trim_prefix(_balance.STORE))))

## The first store stands at the top; angles go round clockwise.
static func _toward(angle_deg: float) -> Vector2:
	return Vector2.from_angle(deg_to_rad(angle_deg - 90.0))

func _store_at(i: int) -> Vector2:
	return _ring_at + _toward(float(_balance.trim.p["tanks"][i]["angle_deg"])) * _ring_px * STORE_AT

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	var reads := machine.dial()
	var trim: WfRingTrim = _balance.trim
	var ink := WfMachineLook.ink_of(reads)
	on.draw_circle(_ring_at, _ring_px, WfMenuLook.RAISED, true, -1.0, true)
	on.draw_circle(_ring_at, _ring_px * INNER_AT, WfMenuLook.SPACE, true, -1.0, true)
	for px in [_ring_px, _ring_px * INNER_AT]:
		on.draw_arc(_ring_at, px, 0.0, TAU, 96, ink, 2.0, true)
	_draw_the_turning(on, trim)
	_draw_the_level(on, reads, trim, now_s)
	_draw_the_water(on, trim, now_s)
	_draw_the_people(on, trim)
	WfMenuLook.write(on, "wobble " + reads["says"], _said_at, WfMenuLook.TITLE_PX, ink)
	WfMenuLook.write(on, "pulls %.1f kN · %s" % [trim.pull_on_axle_n() * 0.001, machine.pace_in_words()], _said_at + Vector2(0, 18.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)

## Which way the ring goes round: the two rings turn against each other.
func _draw_the_turning(on: CanvasItem, trim: WfRingTrim) -> void:
	var from := deg_to_rad(TURNING_AT_DEG - TURNING_HALF_DEG * trim.turns)
	var to := deg_to_rad(TURNING_AT_DEG + TURNING_HALF_DEG * trim.turns)
	var px := _ring_px * TURNING_AT
	on.draw_arc(_ring_at, px, from, to, 24, WfMenuLook.QUIET, 2.0, true)
	var tip := _ring_at + Vector2.from_angle(to) * px
	var ahead := Vector2.from_angle(to + PI * 0.5 * trim.turns)
	for side in [-1.0, 1.0]:
		on.draw_line(tip, tip - ahead.rotated(side * 0.6) * 9.0, WfMenuLook.QUIET, 2.0, true)

func _draw_the_level(on: CanvasItem, reads: Dictionary, trim: WfRingTrim, now_s: float) -> void:
	var level := _ring_px * LEVEL_AT
	var ends := float(reads["ends_at"])
	for mark in [["bad_from", WfMenuLook.CHOSEN], ["good_to", WfMachineLook.GOOD]]:
		var px := level * float(reads[mark[0]]) / ends
		on.draw_circle(_ring_at, px, Color(mark[1], 0.14), true, -1.0, true)
		on.draw_arc(_ring_at, px, 0.0, TAU, 48, mark[1], 1.6, true)
	var off := trim.imbalance_kg_m()
	var leans := off.rotated(-PI * 0.5).limit_length(ends) * level / ends
	var swing := Vector2.from_angle(trim.turns * TAU * now_s / SHAKES_S) * leans.length() * AXLE_SWINGS
	for arm in [Vector2.RIGHT, Vector2.DOWN]:
		on.draw_line(_ring_at + swing - arm * level * 0.16, _ring_at + swing + arm * level * 0.16, WfMenuLook.QUIET, 2.0, true)
	on.draw_line(_ring_at, _ring_at + leans, WfMachineLook.ink_of(reads), 2.4, true)
	on.draw_circle(_ring_at + leans, 7.0, WfMachineLook.ink_of(reads), true, -1.0, true)

func _draw_the_water(on: CanvasItem, trim: WfRingTrim, now_s: float) -> void:
	var evenly := float(trim.p["tank_kg"])
	for i in trim.p["tanks"].size():
		var at := _store_at(i)
		var more_t := (float(trim.state["kg"][i]) - evenly) * 0.001
		if trim.into != WfRingTrim.NOWHERE and trim.into != i:
			_flow_round(on, i, trim.into, trim, now_s)
		on.draw_circle(at, STORE_PX, Color(WfMachineLook.WATER, clampf(0.42 + 0.3 * more_t, 0.1, 0.9)), true, -1.0, true)
		on.draw_arc(at, STORE_PX, 0.0, TAU, 40, WfMachineLook.WATER, 2.0, true)
		if trim.state["by_itself"]:
			WfMenuIcons.put(on, "tank", at, WfMenuPlace.ICON_PX, WfMenuLook.INK)
		var below := at + Vector2(0, STORE_PX + 10.0)
		_label(on, trim.p["tanks"][i]["name"], below, WfMenuLook.INK)
		if absf(more_t) >= 0.005:
			_label(on, "%+.2f t" % more_t, below + Vector2(0, 14.0), WfMachineLook.WATER)

## Lettering that stays readable where the ring's rim runs behind it.
func _label(on: CanvasItem, text: String, at: Vector2, ink: Color) -> void:
	var wide := ThemeDB.fallback_font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1.0, WfMenuLook.NOTE_PX).x + 4.0
	on.draw_rect(Rect2(at.x - wide * 0.5, at.y - 7.0, wide, 14.0), WfMenuLook.RAISED)
	WfMenuLook.write(on, text, at, WfMenuLook.NOTE_PX, ink)

func _flow_round(on: CanvasItem, from: int, to: int, trim: WfRingTrim, now_s: float) -> void:
	var starts := float(trim.p["tanks"][from]["angle_deg"])
	var turns := rad_to_deg(angle_difference(deg_to_rad(starts), deg_to_rad(float(trim.p["tanks"][to]["angle_deg"]))))
	var way := PackedVector2Array()
	for step in 17:
		way.append(_ring_at + _toward(starts + turns * lerpf(0.2, 0.8, step / 16.0)) * _ring_px * 0.9)
	WfMenuLook.flow(on, way, WfMachineLook.WATER, true, now_s)

func _draw_the_people(on: CanvasItem, trim: WfRingTrim) -> void:
	var count := int(trim.p["people"])
	var place := int(trim.state["place"])
	for i in count:
		var angle := 360.0 * (i + 0.5) / count
		if place != WfRingTrim.SPREAD_OUT:
			angle = float(trim.p["places"][place]["angle_deg"]) + (i - (count - 1) * 0.5) * CROWDED_DEG
		on.draw_circle(_ring_at + _toward(angle) * _ring_px * FLOOR_AT, 3.6, WfMachineLook.GOOD, true, -1.0, true)
