class_name WfTwinReasons
extends WfAirReasons
## Why the ship has two rings with the same machines, each on its own (WfReasonPicture): with it on one side, without it on the other. Schematic,
## no amounts. The two rings always turn against each other.

const SPIN_S := 7.0
const SECTIONS := 9

static func _two(within: Rect2) -> Array:
	var px := minf(within.size.y * 0.36, within.size.x * 0.2)
	return [[within.position + within.size * Vector2(0.27, 0.5), px, 1.0], [within.position + within.size * Vector2(0.73, 0.5), px, -1.0]]

static func spokes(on: CanvasItem, at: Vector2, px: float, turns: float, ink: Color, turned: float) -> void:
	for i in 3:
		var out := Vector2.from_angle(TAU * (turns * turned + i / 3.0))
		on.draw_line(at + out * px * 0.36, at + out * px * 0.92, Color(ink, 0.35), 2.0, true)

static func _ring(on: CanvasItem, ring: Array, ink: Color, now_s: float) -> void:
	on.draw_arc(ring[0], ring[1], 0.0, TAU, 72, ink, maxf(ring[1] * 0.12, 3.0), true)
	spokes(on, ring[0], ring[1], ring[2], ink, now_s / SPIN_S)

static func _cross(on: CanvasItem, at: Vector2, px: float) -> void:
	for way in [Vector2(1, 1), Vector2(1, -1)]:
		on.draw_line(at - way * px, at + way * px, WfMenuLook.WARNING, 3.4, true)

## One machine of the kind `icon` fails. With one in each ring the other goes on.
static func _one_each(on: CanvasItem, within: Rect2, with_it: bool, now_s: float, icon: String) -> void:
	var two := _two(within)
	for i in 2:
		var is_well := with_it and i == 1
		_ring(on, two[i], WfMachineLook.GOOD if is_well else WfMenuLook.WARNING, now_s)
		if with_it or i == 0:
			WfMenuIcons.put(on, icon, two[i][0], minf(two[i][1] * 0.7, 40.0), WfMenuLook.INK if is_well else WfMenuLook.SHUT)
		if i == 0:
			_cross(on, two[i][0], two[i][1] * 0.3)
	if not with_it:
		_join(on, two, WfMenuLook.WARNING, false, now_s)

static func _join(on: CanvasItem, two: Array, ink: Color, flows: bool, now_s: float) -> void:
	WfMenuLook.flow(on, PackedVector2Array([two[0][0] + Vector2(two[0][1] * 1.1, 0), two[1][0] - Vector2(two[1][1] * 1.1, 0)]), ink, flows, now_s)

static func fan(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	_one_each(on, within, with_it, now_s, "fan")

static func cooler(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	_one_each(on, within, with_it, now_s, "cooler")

static func spoiled_tank(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	_one_each(on, within, with_it, now_s, "jar")

## A leak fouls one ring's water; through a pipe between the rings it would foul both.
static func never_joined(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var two := _two(within)
	for i in 2:
		var is_clean := with_it and i == 1
		_ring(on, two[i], WfMachineLook.WATER if is_clean else WfMachineLook.USED_WATER, now_s)
		WfMachineLook.drop(on, two[i][0], two[i][1] * 0.24, WfMachineLook.WATER if is_clean else WfMachineLook.USED_WATER)
	if with_it:
		var middle := within.get_center()
		on.draw_line(middle - Vector2(0, within.size.y * 0.3), middle + Vector2(0, within.size.y * 0.3), WfMachineLook.GOOD, 3.0, true)
	else:
		_join(on, two, WfMachineLook.USED_WATER, true, now_s)

static func _thing(on: CanvasItem, icon: String, at: Vector2, px: float, ink: Color) -> void:
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, ink, 8, 2), Rect2(at - Vector2.ONE * px, Vector2.ONE * px * 2.0))
	WfMenuIcons.put(on, icon, at, px * 1.2, ink)

## The farm's lamps are the largest load: a short wire stays cool, a long one warms the ring on its way.
static func beside_the_farm(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := minf(within.size.y * 0.2, within.size.x * 0.09)
	var plug := within.position + within.size * Vector2(0.3 if with_it else 0.12, 0.55)
	var leaf := within.position + within.size * Vector2(0.62 if with_it else 0.88, 0.55)
	WfMenuLook.flow(on, PackedVector2Array([plug + Vector2(px, 0), leaf - Vector2(px, 0)]), WfMenuLook.CHOSEN if with_it else WfMenuLook.WARNING, true, now_s)
	if not with_it:
		for i in 5:
			var from := plug.lerp(leaf, 0.24 + 0.13 * i)
			WfMachineLook.ray(on, from - Vector2(0, 5.0), from - Vector2(0, within.size.y * 0.32), now_s, WfMachineLook.ink_of_heat(0.9))
	_thing(on, "plug", plug, px, WfMenuLook.CHOSEN)
	_thing(on, "leaf", leaf, px, WfMachineLook.GOOD)

## Two rings of the same mass, turning against each other, leave the ship still. One heavier ring turns it along.
static func both_match(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var two := _two(within)
	var ink := WfMachineLook.GOOD if with_it else WfMenuLook.WARNING
	two[1][1] *= 1.0 if with_it else 0.72
	for ring in two:
		_ring(on, ring, ink, now_s)
		_turning_mark(on, ring[0], ring[1] * 1.24, ring[2], ink)
	var half := Vector2(within.size.x * 0.05, 0).rotated(0.0 if with_it else TAU * now_s / SPIN_S * 0.4 + 0.5)
	on.draw_line(within.get_center() - half, within.get_center() + half, WfMenuLook.INK, 7.0, true)

static func _turning_mark(on: CanvasItem, at: Vector2, px: float, turns: float, ink: Color) -> void:
	var from := -PI * 0.5 - 0.5 * turns
	var to := -PI * 0.5 + 0.5 * turns
	on.draw_arc(at, px, from, to, 20, ink, 2.0, true)
	var tip := at + Vector2.from_angle(to) * px
	for side in [-1.0, 1.0]:
		on.draw_line(tip, tip - Vector2.from_angle(to + PI * 0.5 * turns).rotated(side * 0.6) * 8.0, ink, 2.0, true)

## A hole empties one closed section of nine, or the whole ring.
static func sections(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var at := within.get_center()
	var px := minf(within.size.y * 0.42, within.size.x * 0.3)
	for i in SECTIONS:
		var from := TAU * i / SECTIONS + (0.05 if with_it else 0.0)
		var holds := with_it and i != 0
		on.draw_arc(at, px, from, TAU * (i + 1) / SECTIONS - (0.05 if with_it else 0.0), 12, WfMenuLook.AIR if holds else WfMenuLook.WARNING, px * 0.2, true)
	var hole := Vector2.from_angle(TAU * 0.5 / SECTIONS)
	for i in 6:
		on.draw_circle(at + hole * px * lerpf(1.1, 1.5, WfMachineLook.under_way(i, 6, now_s, 2.0)) + hole.orthogonal() * (i - 2.5) * 3.0, 2.4, WfMenuLook.AIR, true, -1.0, true)

## A broken machine and a shelf of spares; without spares it stays broken.
static func spares(on: CanvasItem, within: Rect2, with_it: bool, now_s: float) -> void:
	var px := minf(within.size.y * 0.24, within.size.x * 0.1)
	var machine := within.position + within.size * Vector2(0.76, 0.5)
	WfMachineLook.fan(on, machine, px * 1.3, now_s if with_it else 0.0, WfMachineLook.GOOD if with_it else WfMenuLook.WARNING)
	for i in 3:
		var box := within.position + within.size * Vector2(0.14 + 0.13 * i, 0.5)
		if with_it:
			_thing(on, ["fan", "filter", "converter"][i], box, px * 0.62, WfMenuLook.CHOSEN)
		else:
			WfMenuLook.dashes(on, WfMenuLook.ellipse(box, Vector2.ONE * px * 0.6), WfMenuLook.LINE, 1.6, 6.0)
	if with_it:
		WfMenuLook.flow(on, PackedVector2Array([within.position + within.size * Vector2(0.5, 0.5), machine - Vector2(px * 1.5, 0)]), WfMenuLook.CHOSEN, true, now_s)
	else:
		_cross(on, machine, px * 0.7)

## A day of the ring as six columns, people's load below and the farm's lamps on top: in the night hours both fit under the line, by day they do not.
static func night_hours(on: CanvasItem, within: Rect2, with_it: bool, _now_s: float) -> void:
	const PEOPLE := [0.2, 0.45, 0.6, 0.6, 0.45, 0.2]
	const LAMPS := 0.34
	var foot := within.position.y + within.size.y * 0.88
	var tall := within.size.y * 0.78
	var wide := within.size.x * 0.76 / PEOPLE.size()
	var left := within.position.x + within.size.x * 0.12
	var bears := foot - tall * 0.72
	for i in PEOPLE.size():
		var is_night: bool = PEOPLE[i] < 0.5
		var column := Rect2(left + wide * i + 2.0, foot - tall * PEOPLE[i], wide - 4.0, tall * PEOPLE[i])
		on.draw_rect(column, WfMenuLook.EDGE)
		if is_night == with_it:
			var lamps := Rect2(column.position.x, column.position.y - tall * LAMPS, column.size.x, tall * LAMPS)
			on.draw_rect(lamps, WfFoodLook.LAMP if lamps.position.y > bears - tall * 0.1 else WfMenuLook.WARNING)
	on.draw_line(Vector2(left, bears), Vector2(left + wide * PEOPLE.size(), bears), WfMachineLook.GOOD if with_it else WfMenuLook.WARNING, 2.4, true)
