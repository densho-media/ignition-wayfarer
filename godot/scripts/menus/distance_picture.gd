class_name WfDistancePicture
extends WfAxisPicture
## The way out from the Sun to another star, squeezed onto one line: each assignment on distance and speed stands where its question is
## asked. ILLUSTRATIVE.

const SUN := 0.03
const EARTH := 0.22
const SPOTS := {"sunlight": Vector2(0.085, 0.22), "delay": Vector2(EARTH, -0.42), "burn": Vector2(0.40, 0.26), "return": Vector2(0.60, -0.52), "dust": Vector2(0.80, 0.18)}
const STAR := 0.98
const SHIP := 0.40
const SHIP_SHARE := 0.13

var _earth := WfWorldDisc.new()

func attach(backdrop: Control) -> void:
	backdrop.add_child(_earth)

func spot_at(name: String) -> Vector2:
	return SPOTS.get(name, Vector2(0.5, 0.0))

func _across_px() -> float:
	return minf((drawing.size.x if upright else drawing.size.y) * 0.5, (drawing.size.y if upright else drawing.size.x) * 0.075)

func arrange(places: Array, within: Rect2) -> void:
	super(places, within)
	_earth.position = on_screen(Vector2(EARTH, 0.0))
	_earth.show_world("EARTH", clampf(_across_px() * 0.3, 9.0, 18.0))
	_earth.light_from(on_screen(Vector2(SUN, 0.0)) - _earth.position)

func draw_scene(on: CanvasItem) -> void:
	var sun := on_screen(Vector2(SUN, 0.0))
	var across := _across_px()
	var outward := 0.0 if not upright else -PI / 2.0
	for i in 7:
		on.draw_arc(sun, across * (0.35 + 0.22 * i), outward - 0.55, outward + 0.55, 24, Color(WfMenuLook.SUN, 0.65 / (1.0 + i * i * 0.35)), 2.2, true)
	on.draw_circle(sun, across * 0.2, WfMenuLook.SUN, true, -1.0, true)
	WfMenuLook.dashes(on, WfSolarChart._even(PackedVector2Array([on_screen(Vector2(EARTH + 0.05, 0.0)), on_screen(Vector2(STAR - 0.02, 0.0))])), Color(WfMenuLook.QUIET, 0.6), 1.4, 5.0)
	_draw_the_call(on, across)
	_draw_the_ship(on)
	_draw_the_return(on)
	_draw_the_dust(on, across)
	var star := on_screen(Vector2(STAR, 0.0))
	for turn in 4:
		on.draw_line(star, star + Vector2.from_angle(TAU * turn / 4.0) * 9.0, WfMenuLook.INK, 1.4, true)
	on.draw_circle(star, 3.0, WfMenuLook.INK, true, -1.0, true)

func _draw_the_call(on: CanvasItem, across: float) -> void:
	var earth := on_screen(Vector2(EARTH, 0.0))
	var outward := 0.0 if not upright else -PI / 2.0
	for i in 3:
		on.draw_arc(earth, clampf(across * 0.3, 9.0, 18.0) + 7.0 + 7.0 * i, outward - 0.5, outward + 0.5, 14, Color(WfReviewGuide.C_CURRENT, 0.9 - 0.25 * i), 1.8, true)

func _draw_the_ship(on: CanvasItem) -> void:
	var middle := on_screen(Vector2(SHIP, 0.0))
	var long := maxf(SHIP_SHARE * (drawing.size.y if upright else drawing.size.x), 60.0)
	var half := Vector2(long * 0.13, long * 0.5) if upright else Vector2(long * 0.5, long * 0.13)
	on.draw_circle(middle, 1.0, WfMenuLook.SPACE)
	on.draw_rect(Rect2(middle - half, half * 2.0), WfMenuLook.SPACE)
	WfShipDrawing.put(on, WfShipDrawing.fit(Rect2(middle - half, half * 2.0), upright))
	var stern := middle + (Vector2(0, half.y) if upright else Vector2(-half.x, 0))
	var astern := Vector2(0, 1) if upright else Vector2(-1, 0)
	for side in [-0.18, 0.0, 0.18]:
		on.draw_line(stern + astern * 2.0, stern + astern.rotated(side) * long * 0.32, Color(WfMenuLook.CHOSEN, 0.85 if side == 0.0 else 0.5), 2.0, true)

func _draw_the_return(on: CanvasItem) -> void:
	var points := PackedVector2Array()
	for i in 25:
		var share := i / 24.0
		points.append(on_screen(Vector2(lerpf(0.70, 0.50, share), -0.52 * sin(PI * share))))
	on.draw_polyline(points, Color(WfMenuLook.HERE, 0.8), 1.8, true)
	var back := points[-1].direction_to(points[-3])
	for turn in [0.5, -0.5]:
		on.draw_line(points[-1], points[-1] + back.rotated(turn) * 8.0, WfMenuLook.HERE, 1.8, true)

func _draw_the_dust(on: CanvasItem, across: float) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = 7
	for i in 26:
		var at := on_screen(Vector2(dice.randf_range(0.73, 0.90), dice.randf_range(-0.6, 0.6)))
		var streak := (Vector2(0, 1) if upright else Vector2(-1, 0)) * dice.randf_range(3.0, across * 0.28)
		on.draw_line(at, at + streak, Color(WfMenuLook.QUIET, dice.randf_range(0.25, 0.8)), 1.1, true)
