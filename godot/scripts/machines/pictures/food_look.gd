class_name WfFoodLook
## Small drawings the food bays share: plants, trays under lamps, jars, boxes and plates. Schematic, no amounts of their own.

const LAMP := Color("ffe9b0")
const SALAD := Color("8fd67a")
const FRUIT := Color("ff6a5a")
const POTATO := Color("d0a878")
const GRAIN := Color("e8c25a")
const PALE := Color("a9a56a")
const DEAD_LEAF := Color("b08a4e")
const THREAD := Color("f0ece0")
const CAP := Color("d9c6b4")
const PROTEIN := Color("f0a8a0")
const BOX := Color("b9b09c")
const MOULD := Color("6f9a6a")
const DROOPS := 0.45
const LEANS_OUT := 0.45

static func _leaf(on: CanvasItem, from: Vector2, angle: float, long: float, wide: float, ink: Color) -> void:
	var ahead := Vector2.from_angle(angle)
	var aside := ahead.orthogonal()
	var edge := PackedVector2Array()
	for i in 9:
		var along := i / 8.0
		edge.append(from + ahead * long * along + aside * wide * sin(PI * along))
	for i in range(7, 0, -1):
		var along := i / 8.0
		edge.append(from + ahead * long * along - aside * wide * sin(PI * along))
	on.draw_colored_polygon(edge, ink)

## Leaves fan out from the root, upright while the plant is well (1) and hanging pale while it is not (0).
static func _leaves(on: CanvasItem, root: Vector2, px: float, count: int, spread: float, well: float, ink: Color) -> void:
	for i in count:
		var side := (i / (count - 1.0) - 0.5) * 2.0
		var angle := -PI * 0.5 + side * lerpf(spread * (1.0 + DROOPS), spread, well)
		_leaf(on, root, angle, px * (1.0 - 0.18 * absf(side)), px * 0.17, PALE.lerp(ink, well).darkened(0.12 * (i % 2)))

static func salad(on: CanvasItem, root: Vector2, px: float, well: float) -> void:
	_leaves(on, root, px, 7, 1.25, well, SALAD)

static func tomato(on: CanvasItem, root: Vector2, px: float, well: float) -> void:
	on.draw_line(root, root + Vector2(0, -px), PALE.lerp(SALAD, well), maxf(px * 0.06, 1.5), true)
	for i in 3:
		var at := root + Vector2(0, -px * (0.35 + 0.28 * i))
		for side in [-1.0, 1.0]:
			_leaf(on, at, -PI * 0.5 + side * lerpf(1.7, 1.05, well), px * 0.42, px * 0.10, PALE.lerp(SALAD.darkened(0.15), well))
		on.draw_circle(at + Vector2(px * 0.16 * (1 if i % 2 else -1), px * 0.10), px * 0.09, FRUIT, true, -1.0, true)

static func potato_plant(on: CanvasItem, root: Vector2, px: float, well: float) -> void:
	_leaves(on, root, px, 5, 1.0, well, SALAD.darkened(0.22))

static func potato(on: CanvasItem, at: Vector2, px: float, ink := POTATO) -> void:
	on.draw_colored_polygon(WfMenuLook.ellipse(at, Vector2(px, px * 0.72), 18).slice(0, 18), ink)
	for eye in [Vector2(-0.35, -0.1), Vector2(0.25, 0.2), Vector2(0.4, -0.25)]:
		on.draw_circle(at + eye * px, maxf(px * 0.08, 0.8), ink.darkened(0.35), true, -1.0, true)

static func wheat(on: CanvasItem, root: Vector2, px: float, well: float) -> void:
	var tip := root + Vector2(px * 0.10, -px)
	on.draw_line(root, tip, PALE.lerp(GRAIN, well), maxf(px * 0.04, 1.2), true)
	for i in 4:
		for side in [-1.0, 1.0]:
			_leaf(on, tip + Vector2(0, px * 0.10 * i), -PI * 0.5 + side * 0.5, px * 0.17, px * 0.045, PALE.lerp(GRAIN, well))

static func mushroom(on: CanvasItem, foot: Vector2, px: float, thin := false) -> void:
	var cap := px * (0.22 if thin else 0.55)
	var top := foot + Vector2(0, -px)
	on.draw_line(foot, top, THREAD.darkened(0.12), px * (0.10 if thin else 0.22), true)
	var edge := PackedVector2Array()
	for i in 13:
		edge.append(top + Vector2(-cos(PI * i / 12.0) * cap, -sin(PI * i / 12.0) * cap * 0.75 + px * 0.06))
	on.draw_colored_polygon(edge, CAP)

static func lamp(on: CanvasItem, bar: Rect2, share: float) -> void:
	if share > 0.0:
		var reach := bar.size.x * 0.05
		on.draw_colored_polygon(PackedVector2Array([bar.position + Vector2(0, bar.size.y), bar.end, bar.end + Vector2(reach, reach * 3.0), bar.position + Vector2(-reach, bar.size.y + reach * 3.0)]), Color(LAMP, 0.16 * share))
	on.draw_style_box(WfMenuLook.box(WfMenuLook.LINE.lerp(LAMP, share), Color.TRANSPARENT, 3, 0), bar)

static func tray(on: CanvasItem, within: Rect2) -> void:
	on.draw_style_box(WfMenuLook.box(WfMenuLook.LIFTED, WfMenuLook.EDGE, 3, 2), within)

## A shelf of plants under its lamp. plant(on, root, px, well) draws one.
static func bed(on: CanvasItem, within: Rect2, plant: Callable, count: int, light: float, well: float, size := 1.0) -> void:
	lamp(on, Rect2(within.position, Vector2(within.size.x, 6.0)), light)
	var tall := clampf(within.size.y * 0.16, 6.0, 14.0)
	var ground := within.end.y - tall
	var px := minf((within.size.y - tall - 12.0) * 0.92, within.size.x / count * 1.05) * size
	var inset := minf(px * LEANS_OUT, within.size.x * 0.12)
	var row := within.size.x - 2.0 * inset
	for i in count:
		plant.call(on, Vector2(within.position.x + inset + row * (i + 0.5) / count, ground + 1.0), px, well)
	tray(on, Rect2(within.position.x, ground, within.size.x, tall))

static func plate(on: CanvasItem, at: Vector2, px: float, filled: float, ink: Color) -> void:
	on.draw_circle(at, px, WfMenuLook.LIFTED, true, -1.0, true)
	if filled > 0.0:
		var wedge := PackedVector2Array([at])
		for i in 25:
			wedge.append(at + Vector2.from_angle(-PI * 0.5 + TAU * minf(filled, 0.999) * i / 24.0) * px * 0.82)
		on.draw_colored_polygon(wedge, ink)
	on.draw_arc(at, px, 0.0, TAU, 36, WfMenuLook.EDGE if filled <= 0.0 else ink, 1.6, true)

static func jar(on: CanvasItem, within: Rect2, filled: float, ink: Color) -> void:
	var lid := within.size.y * 0.16
	var glass := Rect2(within.position + Vector2(0, lid), within.size - Vector2(0, lid))
	var level := (glass.size.y - 4.0) * filled
	on.draw_style_box(WfMenuLook.box(ink, Color.TRANSPARENT, 3, 0), Rect2(glass.position.x + 2.0, glass.end.y - level - 2.0, glass.size.x - 4.0, level))
	on.draw_style_box(WfMenuLook.box(Color.TRANSPARENT, WfMenuLook.AIR, 5, 2), glass)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.EDGE, Color.TRANSPARENT, 2, 0), Rect2(within.position.x + within.size.x * 0.12, within.position.y, within.size.x * 0.76, lid))

static func crate(on: CanvasItem, within: Rect2, ink := BOX) -> void:
	on.draw_style_box(WfMenuLook.box(Color(ink, 0.55), ink, 3, 2), within)
	on.draw_rect(Rect2(within.position + within.size * Vector2(0.36, 0.42), within.size * Vector2(0.28, 0.16)), WfMenuLook.CHOSEN)

static func leaf_bag(on: CanvasItem, within: Rect2, fills_with: Color, threads: float, now_s: float) -> void:
	var neck := within.size.x * 0.22
	var bag := PackedVector2Array([within.position + Vector2(within.size.x * 0.5 - neck, 0), within.position + Vector2(within.size.x * 0.5 + neck, 0),
		within.position + within.size * Vector2(1.0, 0.24), within.end, within.position + Vector2(0, within.size.y), within.position + within.size * Vector2(0.0, 0.24)])
	on.draw_colored_polygon(bag, Color(fills_with, 0.35))
	for i in 26:
		var at := within.position + within.size * (Vector2(0.08, 0.28) + WfMachineLook.scattered(i) * Vector2(0.84, 0.66))
		_leaf(on, at, i * 2.4, within.size.x * 0.13, within.size.x * 0.03, fills_with.darkened(0.2 * (i % 3) * 0.5))
	for i in int(24 * threads):
		var from := within.position + within.size * (Vector2(0.06, 0.28) + WfMachineLook.scattered(i + 40) * Vector2(0.8, 0.66))
		var inside := func(at: Vector2) -> Vector2: return at.clamp(within.position + within.size * Vector2(0.03, 0.24), within.end - within.size * 0.03)
		on.draw_polyline(PackedVector2Array([from, inside.call(from + Vector2.from_angle(i * 1.9) * within.size.x * 0.14), inside.call(from + Vector2.from_angle(i * 1.9 + 0.7) * within.size.x * (0.26 + 0.01 * sin(now_s + i)))]), Color(THREAD, 0.85), 1.3, true)
	bag.append(bag[0])
	on.draw_polyline(bag, WfMenuLook.EDGE, 2.0, true)
