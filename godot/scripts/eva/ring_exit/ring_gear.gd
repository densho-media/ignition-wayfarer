class_name WfRingGear
extends RefCounted
## What the way out of a turning ring needs and the ship does not have yet, drawn by the runtime only (PROTOTYPE, SIMULATION_ONLY): the hatch in
## the roof, one handrail on the ring, the still hoop and handrail to the main airlock, and the two tethers on them.

const RAIL_RADIUS_M := 0.022
const HOLDS_EVERY_M := 3.0
const RAIL := Color(0.93, 0.74, 0.22)
const STILL_RAIL := Color(0.62, 0.86, 0.95)
const LID := Color(0.80, 0.82, 0.84)
const STRAPS := [Color(0.92, 0.36, 0.14), Color(0.96, 0.62, 0.18)]
const STRAP_RADIUS_M := 0.009
const CLIPS_STEP_M := 0.8

var on_ring := Node3D.new()
var still := Node3D.new()
var _straps: Array[MeshInstance3D] = []

func _init(spec: Dictionary, ring_rail: WfRingRail, still_rail: WfRingRail) -> void:
	_draw_rail(on_ring, ring_rail, RAIL, 0.0)
	_draw_rail(still, still_rail, STILL_RAIL, still_rail.long_m * 0.36)
	_draw_hoop(spec["hoop"])
	_draw_hatch(spec["hatch"])
	_draw_roof_line(spec["roof"])
	for ink in STRAPS:
		var strap := _rod(Vector3.ZERO, Vector3.UP, STRAP_RADIUS_M, ink)
		strap.top_level = true
		still.add_child(strap)
		_straps.append(strap)

static func _rod(a: Vector3, b: Vector3, radius_m: float, ink: Color) -> MeshInstance3D:
	var rod := MeshInstance3D.new()
	var shape := CylinderMesh.new()
	shape.top_radius = radius_m
	shape.bottom_radius = radius_m
	shape.height = 1.0
	shape.radial_segments = 8
	shape.rings = 1
	rod.mesh = shape
	rod.material_override = WfShipPaint.glowing(ink, 0.35, 0.5)
	_span(rod, a, b)
	return rod

static func _span(rod: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	var along := b - a
	if along.length() < 1e-4:
		return
	var up := along.normalized()
	var side := up.cross(Vector3.RIGHT if absf(up.x) < 0.9 else Vector3.UP).normalized()
	rod.transform = Transform3D(Basis(side, along, side.cross(up)), (a + b) * 0.5)

func _draw_rail(under: Node3D, rail: WfRingRail, ink: Color, posts_from_m: float) -> void:
	for i in rail.points.size() - 1:
		under.add_child(_rod(rail.points[i], rail.points[i + 1], RAIL_RADIUS_M, ink))
	var along := posts_from_m
	while along <= rail.long_m:
		var at := rail.frame(along)
		under.add_child(_rod(at.origin - at.basis.y * 0.12, at.origin + at.basis.y * 0.04, RAIL_RADIUS_M * 1.6, LID))
		along += HOLDS_EVERY_M

func _draw_hoop(hoop: Dictionary) -> void:
	var circle := TorusMesh.new()
	circle.inner_radius = float(hoop["r_m"]) - RAIL_RADIUS_M
	circle.outer_radius = float(hoop["r_m"]) + RAIL_RADIUS_M
	circle.rings = 64
	circle.ring_segments = 8
	var drawn := MeshInstance3D.new()
	drawn.mesh = circle
	drawn.material_override = WfShipPaint.glowing(STILL_RAIL, 0.35, 0.5)
	drawn.transform = Transform3D(Basis(Vector3.BACK, PI * 0.5), Vector3.RIGHT * float(hoop["x_m"]))
	still.add_child(drawn)

func _draw_hatch(hatch: Dictionary) -> void:
	var out := WfEvaPkg.v(hatch["out"])
	var frame := Transform3D(Basis(Vector3.RIGHT, out, Vector3.RIGHT.cross(out)), WfEvaPkg.v(hatch["p"]))
	var half := float(hatch["clear_m"]) * 0.5
	var lid := MeshInstance3D.new()
	var plate := CylinderMesh.new()
	plate.top_radius = half
	plate.bottom_radius = half + 0.03
	plate.height = 0.07
	plate.radial_segments = 48
	lid.mesh = plate
	lid.material_override = WfShipPaint.matt(LID)
	lid.transform = frame.translated_local(Vector3.UP * 0.05)
	on_ring.add_child(lid)
	var edge := MeshInstance3D.new()
	var collar := TorusMesh.new()
	collar.inner_radius = half + 0.01
	collar.outer_radius = half + 0.09
	collar.rings = 48
	collar.ring_segments = 8
	edge.mesh = collar
	edge.material_override = WfShipPaint.glowing(RAIL, 0.25, 0.5)
	edge.transform = frame.translated_local(Vector3.UP * 0.05)
	on_ring.add_child(edge)
	var grip := frame.translated_local(Vector3.UP * 0.16)
	on_ring.add_child(_rod(grip * Vector3(-0.18, 0, 0), grip * Vector3(0.18, 0, 0), RAIL_RADIUS_M, RAIL))

func _draw_roof_line(way: Array) -> void:
	on_ring.add_child(_rod(roof_clip(way, 0.0), roof_clip(way, 1.0), RAIL_RADIUS_M * 0.6, RAIL))

const ROOF_LINE_ABOVE_M := 0.10

## The line along the roof that the tethers run on while the astronaut stands.
static func roof_clip(way: Array, share: float) -> Vector3:
	var at := WfEvaPkg.v(way[0]).lerp(WfEvaPkg.v(way[1]), share)
	return at - Vector3(0, at.y, at.z).normalized() * ROOF_LINE_ABOVE_M - Vector3.RIGHT * 0.35

## The two clips go on by turns, so one of them always holds.
static func clips_at(along_m: float, long_m: float) -> Array:
	var pair := 2.0 * CLIPS_STEP_M
	return [clampf(roundf(along_m / pair) * pair, 0.0, long_m), clampf(roundf((along_m - CLIPS_STEP_M) / pair) * pair + CLIPS_STEP_M, 0.0, long_m)]

func show_straps(waist: Vector3, clips: Array) -> void:
	for i in _straps.size():
		_straps[i].visible = i < clips.size()
		if i < clips.size():
			_span(_straps[i], waist, clips[i])
