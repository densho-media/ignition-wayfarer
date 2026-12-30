extends WfAtlasRule

const COLUMNS := 6
const ROWS := 5

enum {WARM, TOO_HOT}

func _init() -> void:
	name = "Lattice needs warmth"
	says = "Cold, the Fiji lattice does little. In the right heat it strengthens a magnet."
	icon = "atom"
	room = "lattice lab"
	ring = "RING_B"
	bay_deg = 150
	add_try("Warm it", "sunlight", "All of it lines up. The magnet's field grows.")
	add_try("Heat it too far", "flame", "The order breaks. The field falls back to the bare magnet's.")

func draw(on: CanvasItem, within: Rect2, tried: int, seconds: float) -> void:
	var cube := WfAtlasLook.box_at(WfAtlasLook.at(within, 0.5, 0.5), minf(within.size.x * 0.40, within.size.y * 0.72), within.size.y * 0.52)
	var ink: Color = {NO_TRY: WfMenuLook.COOLANT, WARM: WfMenuLook.CHOSEN, TOO_HOT: WfMenuLook.WARNING}[tried]
	for i in 7 if tried == WARM else 2:
		var out := 1.0 + 0.10 * i
		var half := Vector2(cube.size.x * 0.5 * out + 16.0, cube.size.y * 0.5 * out + 8.0 + i * 2.0)
		if half.y > within.size.y * 0.5:
			break
		on.draw_polyline(WfMenuLook.ellipse(cube.get_center(), Vector2(minf(half.x * 1.35, within.size.x * 0.5), half.y)), Color(WfMenuLook.AIR, 0.75 - 0.08 * i), 1.6, true)
	WfAtlasLook.body(on, cube, ink, 0.14)
	for column in COLUMNS:
		for row in ROWS:
			var node := cube.position + cube.size * Vector2((column + 0.5) / COLUMNS, (row + 0.5) / ROWS)
			var stray := WfMachineLook.scattered(column * ROWS + row).x * TAU
			var points_to := Vector2.UP
			if tried == NO_TRY:
				points_to = Vector2.from_angle(stray)
			elif tried == TOO_HOT:
				points_to = Vector2.from_angle(stray + seconds * (2.0 + 2.0 * WfMachineLook.scattered(row).y))
			var long := minf(cube.size.x / COLUMNS, cube.size.y / ROWS) * 0.36
			WfAtlasLook.arrow(on, node - points_to * long, node + points_to * long, ink, 2.0)
