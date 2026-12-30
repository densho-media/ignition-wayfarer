class_name WfAtlasLook
## Small drawings the rules of the Atlas share. A place in a scene is given as shares of its width and height.

const RAY_WIDE_PX := 2.0
const TURN_S := 7.0
const HOT := Color("ff9a5c")

static func at(within: Rect2, across: float, down: float) -> Vector2:
	return within.position + within.size * Vector2(across, down)

## A length that fits scenes of any shape.
static func unit(within: Rect2) -> float:
	return minf(within.size.x * 0.5, within.size.y)

static func box_at(middle: Vector2, wide: float, tall: float) -> Rect2:
	return Rect2(middle - Vector2(wide, tall) * 0.5, Vector2(wide, tall))

static func arrow(on: CanvasItem, from: Vector2, to: Vector2, ink: Color, wide := 3.0) -> void:
	var ahead := (to - from).normalized()
	var head := wide * 3.2
	on.draw_line(from, to - ahead * head * 0.7, ink, wide, true)
	on.draw_colored_polygon(PackedVector2Array([to, to - ahead * head + ahead.orthogonal() * head * 0.6, to - ahead * head - ahead.orthogonal() * head * 0.6]), ink)

static func body(on: CanvasItem, box: Rect2, ink: Color, filled := 0.0) -> void:
	on.draw_style_box(WfMenuLook.box(Color(ink, filled) if filled > 0.0 else WfMenuLook.RAISED, ink, 8, 2), box)

static func missing(on: CanvasItem, box: Rect2, ink := WfMenuLook.SHUT) -> void:
	var corners := [box.position, Vector2(box.end.x, box.position.y), box.end, Vector2(box.position.x, box.end.y), box.position]
	for i in 4:
		on.draw_dashed_line(corners[i], corners[i + 1], ink, 1.6, 6.0, true, true)

static func glow(on: CanvasItem, middle: Vector2, radius: float, ink: Color) -> void:
	for ring in [1.0, 0.7, 0.45]:
		on.draw_circle(middle, radius * ring, Color(ink, 0.22), true, -1.0, true)
	on.draw_circle(middle, radius * 0.25, ink, true, -1.0, true)

## The ship from the side, bow to the right: engine, hull, two rings and the shield.
static func ship(on: CanvasItem, middle: Vector2, long: float, ink: Color) -> void:
	on.draw_line(middle - Vector2(long * 0.42, 0), middle + Vector2(long * 0.45, 0), ink, maxf(long * 0.07, 2.5), true)
	on.draw_colored_polygon(PackedVector2Array([middle + Vector2(-0.40, -0.03) * long, middle + Vector2(-0.52, -0.11) * long, middle + Vector2(-0.52, 0.11) * long, middle + Vector2(-0.40, 0.03) * long]), ink)
	for along in [0.02, 0.13]:
		on.draw_line(middle + Vector2(along, -0.17) * long, middle + Vector2(along, 0.17) * long, ink, maxf(long * 0.045, 2.0), true)
	on.draw_line(middle + Vector2(0.46, -0.12) * long, middle + Vector2(0.46, 0.12) * long, ink, maxf(long * 0.04, 2.0), true)

## A person whose head points along `up`.
static func person_toward(on: CanvasItem, head: Vector2, head_px: float, up: Vector2, feels := 0.0) -> void:
	on.draw_set_transform(head, up.angle() + PI * 0.5)
	WfMachineLook.person(on, Vector2.ZERO, head_px, feels)
	on.draw_set_transform(Vector2.ZERO)

static func name_under(on: CanvasItem, text: String, middle: Vector2, ink := WfMenuLook.QUIET) -> void:
	WfMenuLook.write(on, text, middle, WfMenuLook.NOTE_PX, ink)
