class_name WfWorldDisc
extends Control
## One world of the catalogue as a small lit ball on a drawn chart: its own map and colour (WfCelestialLooks), Saturn with its rings, a small
## body of two lobes as two balls. Its size on a chart is a size class, never a scale. Display only.

const BALL := preload("res://shaders/world_disc.gdshader")
const SIZE_CLASS := {"JUPITER": 1.0, "SATURN": 0.84, "URANUS": 0.68, "NEPTUNE": 0.68, "EARTH": 0.44, "VENUS": 0.42, "MARS": 0.36, "MERCURY": 0.32, "MOON": 0.16,
	"PLUTO": 0.32, "CERES": 0.28, "ARROKOTH": 0.32}
const RINGS := [[1.24, 0.10], [1.52, 0.30], [1.72, 0.55], [1.95, 0.55], [2.12, 0.42], [2.26, 0.30]]
const RING_TILT := 0.32
const RING_COLOUR := Color("d2bd98")

var world := ""
var radius_px := 0.0
var _balls: Array[ColorRect] = []
var _front := Control.new()

func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_front.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_front.draw.connect(func(): _draw_rings(_front, 0.0))
	draw.connect(func(): _draw_rings(self, PI))

static func radius_on_a_chart(id: String, largest_px: float) -> float:
	return SIZE_CLASS.get(id, 0.4) * largest_px

func show_world(id: String, radius: float) -> WfWorldDisc:
	if id != world:
		world = id
		_make()
	radius_px = radius
	size = Vector2.ZERO
	var lobes := _balls.size()
	for i in lobes:
		var ball_px: float = radius if lobes == 1 else radius * [0.82, 0.62][i]
		_balls[i].size = Vector2.ONE * 2.0 * ball_px
		_balls[i].position = Vector2.ONE * -ball_px + (Vector2.ZERO if lobes == 1 else Vector2([-0.5, 0.72][i], [0.1, -0.15][i]) * radius)
	queue_redraw()
	_front.queue_redraw()
	return self

func light_from(toward_the_sun: Vector2) -> void:
	for ball in _balls:
		(ball.material as ShaderMaterial).set_shader_parameter("to_sun", toward_the_sun.normalized())

func _make() -> void:
	for ball in _balls:
		ball.free()
	_balls.clear()
	if _front.get_parent() != null:
		remove_child(_front)
	var look: Dictionary = WfCelestialLooks.LOOKS.get(world, {"colour": WfCelestialLooks.OPEN_COLOUR})
	for i in 2 if look.has("two_lobes") else 1:
		var ball := ColorRect.new()
		ball.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var skin := ShaderMaterial.new()
		skin.shader = BALL
		skin.set_shader_parameter("tint", Color(look["colour"]))
		if look.has("map"):
			skin.set_shader_parameter("map", load(WfCelestialLooks.SHARED_MAPS.get(look["map"], WfCelestialLooks.MAP_FOLDER % look["map"])))
			skin.set_shader_parameter("has_map", 1.0)
		ball.material = skin
		add_child(ball)
		_balls.append(ball)
	add_child(_front)

func _draw_rings(on: Control, from_angle: float) -> void:
	if not WfCelestialLooks.LOOKS.get(world, {}).get("ringed", false):
		return
	for ring in RINGS:
		var points := PackedVector2Array()
		for i in 25:
			var along := from_angle + PI * i / 24.0
			points.append(Vector2(cos(along), sin(along) * RING_TILT).rotated(-0.3) * radius_px * ring[0])
		on.draw_polyline(points, Color(RING_COLOUR, ring[1]), radius_px * 0.13, true)
