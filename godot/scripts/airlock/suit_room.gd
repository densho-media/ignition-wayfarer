class_name WfSuitRoom
extends Node3D
## The drum beside the EVA airlock with its six hanging suits, and the two round passages that lead to it (WfSuitRoomPlan, PROTOTYPE). Under
## thrust its aft wall is the floor: each suit hangs over a fixed heel plate with a folding step behind it and a bar overhead.
## The walk draws it furnished; the spacewalk draws the same shell, solid, without what nobody can see from there.

const SIDES := 40
const LIP_M := 0.01
const HOOP_M := 0.03
const TRUNK_WALL_FROM_TO_M := [0.4, 1.0]
const TRUNK_WALL_M := 0.7
const SPINE_OPENED_WIDER_M := 0.03
const OPENED := "suit_room_opened"
const OPENED_PARTS := ["Crew_Trunk", "Structural_Spine"]
const WALL := WfAirlockChamber.WALL
const FRAME := WfAirlockChamber.FRAME
const LEAF := WfAirlockChamber.LEAF
const RAIL := WfAirlockChamber.RAIL
const FLOOR := Color(0.36, 0.39, 0.42)
const HOSE := Color(0.16, 0.24, 0.33)
const NEXT := Color(1.0, 0.72, 0.28)
const RESTS := Color(0.35, 0.85, 0.62)
const LIGHT_WARM := Color(1.0, 0.96, 0.9)

var furnished := true
var suits: Array[WfHangingSuit] = []
var _plan: Dictionary
var _lamps: Array[StandardMaterial3D] = []
var _lock_door: Node3D
var _trunk_door: Node3D

func _init(with_suits: bool) -> void:
	name = "SuitRoom"
	furnished = with_suits
	_plan = WfSuitRoomPlan.plan()

func _ready() -> void:
	_draw_the_drum()
	_draw_the_lock_passage()
	_draw_the_trunk_passage()
	if furnished:
		_draw_the_stands()
		_light()
	doors(0.0, 0.0)

## Shares of the way open, 0 shut to 1.
func doors(lock_open: float, trunk_open: float) -> void:
	for pair in [[_lock_door, lock_open], [_trunk_door, trunk_open]]:
		var leaf: Node3D = pair[0]
		leaf.position = (leaf.get_meta("shut") as Vector3) + (leaf.get_meta("aside") as Vector3) * smoothstep(0.0, 1.0, pair[1])

func point_out(suit: int) -> void:
	for i in _lamps.size():
		_lamps[i].albedo_color = NEXT if i == suit else RESTS

func hang_up(model: WfHangingSuit) -> void:
	for i in _plan["stands"].size():
		var hung := model if i == 0 else model.another()
		hung.transform = WfSuitRoomPlan.stand(i)
		add_child(hung)
		suits.append(hung)

## Opens the trunk's own wall where the shirt-sleeve passage leaves it.
func open_the_trunk(ship: Node, manifest: Dictionary) -> void:
	var leave := WfSuitRoomPlan.point(_plan["trunk_passage"]["points_m"][0])
	var outward := Vector3(0.0, leave.y, leave.z).normalized()
	for record in manifest.get("nodes", []):
		if not str(record.get("source_name", "")) in OPENED_PARTS:
			continue
		for item: MeshInstance3D in ship.find_children(str(record["node"]), "MeshInstance3D", true, false):
			if not item.has_meta(OPENED):
				item.set_meta(OPENED, true)
				WfMeshOpening.cut(item, Vector3.RIGHT * leave.x, outward, float(_plan["trunk_passage"]["clear_m"]) * 0.5 + SPINE_OPENED_WIDER_M, TRUNK_WALL_FROM_TO_M[0], TRUNK_WALL_FROM_TO_M[1])

## What a suited body outside can touch.
func make_solid(layer: int) -> void:
	var body := StaticBody3D.new()
	body.name = "SUIT_ROOM_HULL"
	body.collision_layer = layer
	body.collision_mask = 0
	var wall: float = _plan["drum"]["wall_m"]
	var tubes := [[_drum_end(-1.0), _drum_end(1.0), float(_plan["drum"]["clear_radius_m"]) + wall],
		[WfSuitRoomPlan.hatch(), WfSuitRoomPlan.junction() + WfSuitRoomPlan.from_the_lock() * 1.1, float(_plan["lock_passage"]["clear_m"]) * 0.5 + wall]]
	var bends := _bends()
	for i in bends.size() - 1:
		tubes.append([bends[i], bends[i + 1], float(_plan["trunk_passage"]["clear_m"]) * 0.5 + wall])
	for tube in tubes:
		var along: Vector3 = tube[1] - tube[0]
		var solid := CylinderShape3D.new()
		solid.radius = tube[2]
		solid.height = along.length()
		var shape := CollisionShape3D.new()
		shape.shape = solid
		shape.transform = Transform3D(_round(along.normalized()), (tube[0] + tube[1]) * 0.5)
		body.add_child(shape)
	add_child(body)

func _drum_end(side: float) -> Vector3:
	var drum: Dictionary = _plan["drum"]
	var aft: float = drum["aft_face_x_m"]
	return Vector3(aft if side < 0.0 else aft + float(drum["clear_height_m"]) + 2.0 * float(drum["wall_m"]), WfSuitRoomPlan.hatch().y, WfSuitRoomPlan.hatch().z)

func _bends() -> Array:
	return _plan["trunk_passage"]["points_m"].map(func(at): return WfSuitRoomPlan.point(at))

# ---- shell ---------------------------------------------------------------------------------------------------------------------------------------

func _draw_the_drum() -> void:
	var floor_at := WfSuitRoomPlan.hatch()
	var clear: float = _plan["drum"]["clear_radius_m"]
	var tall: float = _plan["drum"]["clear_height_m"]
	var wall: float = _plan["drum"]["wall_m"]
	var hatch_radius := float(_plan["lock_passage"]["clear_m"]) * 0.5
	var inside := _turned(floor_at, Vector3.RIGHT, [Vector2(clear, 0.0), Vector2(clear, tall), Vector2(0.0, tall)])
	_add(inside.commit(), _paint(WALL))
	_add(_turned(floor_at, Vector3.RIGHT, [Vector2(hatch_radius, 0.0), Vector2(clear, 0.0)]).commit(), _paint(FLOOR))
	var frames := _turned(floor_at, Vector3.RIGHT, [Vector2(hatch_radius, -wall), Vector2(clear + wall, -wall), Vector2(clear + wall, tall + wall), Vector2(0.0, tall + wall)])
	for h in [0.62, 2.02]:
		_turned(floor_at, Vector3.RIGHT, [Vector2(clear, h - 0.04), Vector2(clear - 0.025, h - 0.03), Vector2(clear - 0.025, h + 0.03), Vector2(clear, h + 0.04)], frames)
	_turned(floor_at, Vector3.RIGHT, [Vector2(hatch_radius, 0.0), Vector2(hatch_radius, 0.02), Vector2(hatch_radius + 0.06, 0.02), Vector2(hatch_radius + 0.06, 0.0)], frames)
	_add(frames.commit(), _paint(FRAME))
	var grips := _new_surface()
	_turned(floor_at, Vector3.RIGHT, _ring_profile(clear - 0.10, tall - 0.12, 0.016), grips)
	_add(grips.commit(), _paint(RAIL))

func _draw_the_lock_passage() -> void:
	var from := WfSuitRoomPlan.junction()
	var along := WfSuitRoomPlan.from_the_lock()
	var clear := float(_plan["lock_passage"]["clear_m"]) * 0.5
	var length := from.distance_to(WfSuitRoomPlan.hatch())
	var past_the_floor := length + clear * tan(along.angle_to(Vector3.RIGHT)) + 0.05
	var outer := clear + float(_plan["drum"]["wall_m"])
	var wall := _add(_turned(from, along, [Vector2(clear, 0.2), Vector2(clear, past_the_floor)]).commit(), _paint(WALL))
	var shell := _add(_turned(from, along, [Vector2(outer, 0.2), Vector2(outer, past_the_floor)]).commit(), _paint(_outer_colour()))
	for item in [wall, shell]:
		WfMeshOpening.cut(item, WfSuitRoomPlan.hatch(), Vector3.RIGHT, 2.0, 0.0, 1.0)
	var lock: Dictionary = WfAirlockVisit.package()
	var outward := WfEvaPkg.v(WfEvaPkg.load_package()["ship"]["route"]["rail_up"]).normalized()
	WfMeshOpening.cut(wall, Vector3.RIGHT * float(lock["x"]), outward, float(lock["clear_radius_m"]), 0.5, 5.0)
	WfMeshOpening.cut(shell, Vector3.RIGHT * float(lock["x"]), outward, float(lock["shell_radius_m"]), 0.5, 5.0)
	var bends := _bends()
	var branch: Vector3 = (bends[1] - bends[2]).normalized()
	for item in [wall, shell]:
		WfMeshOpening.cut(item, bends[2], branch, float(_plan["trunk_passage"]["clear_m"]) * 0.5 - LIP_M, 0.0, 1.4)
	_hoops(from, along, clear, [1.55, length - 0.12])
	_lock_door = _sliding_door(from + along * float(_plan["lock_passage"]["door_from_junction_m"]), along, _plan["lock_passage"], clear, [wall, shell])

## From inside, the outer shell shows only through hairline cracks at the cut openings.
func _outer_colour() -> Color:
	return WALL if furnished else FRAME

func _draw_the_trunk_passage() -> void:
	var bends := _bends()
	var clear := float(_plan["trunk_passage"]["clear_m"]) * 0.5
	var outward := Vector3(0.0, bends[0].y, bends[0].z).normalized()
	var way := [Vector3.RIGHT * bends[0].x + outward * TRUNK_WALL_M] + bends
	var walls := []
	for part in [[clear, WALL], [clear + float(_plan["drum"]["wall_m"]), _outer_colour()]]:
		var item := _add(_bent_tube(way, part[0]).commit(), _paint(part[1]))
		WfMeshOpening.cut(item, WfSuitRoomPlan.junction(), WfSuitRoomPlan.from_the_lock(), float(_plan["lock_passage"]["clear_m"]) * 0.5, 0.0, 3.0)
		walls.append(item)
	var along: Vector3 = (bends[1] - bends[0]).normalized()
	_trunk_door = _sliding_door(bends[0] + along * float(_plan["sliding_doors"]["trunk_door_from_start_m"]), along, _plan["trunk_passage"], clear, walls)
	_hoops(bends[0], along, clear, [0.9, 1.3])
	var onward: Vector3 = (bends[2] - bends[1]).normalized()
	_hoops(bends[1], onward, clear, [0.45, 0.95])

func _hoops(from: Vector3, along: Vector3, clear: float, at_m: Array) -> void:
	var tool := _new_surface()
	for h in at_m:
		_turned(from, along, [Vector2(clear + LIP_M, h - HOOP_M), Vector2(clear - HOOP_M * 0.6, h - HOOP_M * 0.6), Vector2(clear - HOOP_M * 0.6, h + HOOP_M * 0.6), Vector2(clear + LIP_M, h + HOOP_M)], tool)
	_add(tool.commit(), _paint(FRAME))

## A flat round leaf that slides into a pocket beside the passage: in a passage this wide a swinging leaf has nowhere to go.
func _sliding_door(at: Vector3, along: Vector3, passage: Dictionary, clear: float, walls: Array) -> Node3D:
	var doors: Dictionary = _plan["sliding_doors"]
	var thick: float = doors["leaf_thick_m"]
	var housing := 2.0 * float(doors["pocket_wall_m"])
	var radius := clear + float(doors["leaf_overlap_m"])
	var aside := WfSuitRoomPlan.point(passage["door_slides_toward"]).slide(along).normalized()
	var pocket := BoxMesh.new()
	var travel := 2.0 * radius
	pocket.size = Vector3(travel + 2.0 * radius + housing, thick + housing, 2.0 * radius + housing)
	var frame := Basis(aside, along, aside.cross(along))
	var box := _add(pocket, _paint(FRAME), Transform3D(frame, at + aside * travel * 0.5))
	WfMeshOpening.cut(box, at, along, clear + LIP_M, -0.2, 0.2)
	for wall in walls:
		WfMeshOpening.cut(wall, at, along, clear + 0.2, -thick * 0.5 - 0.01, thick * 0.5 + 0.01)
	var leaf := Node3D.new()
	leaf.transform = Transform3D(frame, at)
	leaf.set_meta("shut", at)
	leaf.set_meta("aside", aside * travel)
	var disc := CylinderMesh.new()
	disc.top_radius = radius
	disc.bottom_radius = radius
	disc.height = thick
	disc.radial_segments = SIDES
	disc.rings = 1
	var wheel := TorusMesh.new()
	wheel.inner_radius = radius * 0.24
	wheel.outer_radius = radius * 0.29
	wheel.rings = 20
	wheel.ring_segments = 6
	for part in [[disc, LEAF, 0.0], [wheel, RAIL, thick * 0.5], [wheel, RAIL, -thick * 0.5]]:
		var item := MeshInstance3D.new()
		item.mesh = part[0]
		item.material_override = _paint(part[1])
		item.position.y = part[2]
		leaf.add_child(item)
	add_child(leaf)
	return leaf

# ---- stands --------------------------------------------------------------------------------------------------------------------------------------

func _draw_the_stands() -> void:
	var thrust: Dictionary = _plan["under_thrust"]
	var ceiling := float(_plan["drum"]["clear_height_m"]) - float(_plan["soles_above_floor_m"])
	var bar := float(thrust["bar_height_m"])
	var steel := _new_surface()
	var yellow := _new_surface()
	var dark := _new_surface()
	var strip := _new_surface()
	var clear := float(_plan["drum"]["clear_radius_m"])
	var axis := WfSuitRoomPlan.hatch() + Vector3.RIGHT * float(_plan["soles_above_floor_m"])
	var wall_ahead := clear - axis.distance_to(WfSuitRoomPlan.soles(0)) - 0.05
	for i in _plan["stands"].size():
		var stand := WfSuitRoomPlan.stand(i)
		_box(steel, stand, Vector3(0.0, -0.035, 0.05), Vector3(0.62, 0.03, 0.36))
		_box(steel, stand, Vector3(0.0, (1.86 + ceiling) * 0.5, 0.03), Vector3(0.09, ceiling - 1.86, 0.06))
		_box(steel, stand, Vector3(0.0, 1.87, 0.02), Vector3(0.26, 0.03, 0.20))
		_box(yellow, stand, Vector3(0.0, -0.025, -0.33), Vector3(0.40, 0.03, 0.22))
		_box(yellow, stand, Vector3(0.0, bar, -0.40), Vector3(0.46, 0.028, 0.028))
		for side in [-1.0, 1.0]:
			_box(yellow, stand, Vector3(side * 0.22, (bar + ceiling) * 0.5, -0.40), Vector3(0.022, ceiling - bar, 0.022))
			_box(steel, stand, Vector3(side * 0.18, -0.03, -0.18), Vector3(0.03, 0.02, 0.16))
		_hose(dark, stand, [Vector3(0.30, ceiling, -0.02), Vector3(0.34, 1.95, -0.08), Vector3(0.36, 1.62, -0.16), Vector3(0.30, 1.40, -0.20), Vector3(0.21, 1.33, -0.18)])
		_box(steel, stand, Vector3(0.0, 1.44, wall_ahead), Vector3(0.52, 0.42, 0.05))
		for side in [-1.0, 1.0]:
			_box(yellow, stand, Vector3(side * 0.13, 1.40, wall_ahead - 0.035), Vector3(0.10, 0.10, 0.03))
			_hose(dark, stand, [Vector3(side * 0.13, 1.40, wall_ahead - 0.05), Vector3(side * 0.24, 1.20, wall_ahead - 0.04), Vector3(side * 0.24, 0.72, wall_ahead)])
		_tag("OXYGEN", stand * Vector3(0.13, 1.56, wall_ahead - 0.03), -stand.basis.z, 0.034)
		_tag("POWER", stand * Vector3(-0.13, 1.56, wall_ahead - 0.03), -stand.basis.z, 0.034)
		var between := stand.rotated_local(Vector3.UP, PI / 6.0)
		between.origin = axis + between.basis.z * (clear - 0.02)
		_box(steel, between, Vector3(0.0, ceiling * 0.5, 0.0), Vector3(0.12, ceiling, 0.04))
		_box(strip, between, Vector3(0.0, ceiling * 0.5, -0.025), Vector3(0.035, ceiling * 0.62, 0.012))
		_lamp(stand, ceiling)
		_tag(str(i + 1), stand * Vector3(0.0, ceiling - 0.17, -0.06), -stand.basis.z, 0.11)
	_add(steel.commit(), _paint(FRAME))
	_add(yellow.commit(), _paint(RAIL))
	_add(dark.commit(), _paint(HOSE))
	var shining := _paint(LIGHT_WARM)
	shining.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_add(strip.commit(), shining)

func _lamp(stand: Transform3D, ceiling: float) -> void:
	var glow := _paint(RESTS)
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var tool := _new_surface()
	_box(tool, stand, Vector3(0.0, ceiling - 0.05, -0.05), Vector3(0.30, 0.035, 0.03))
	_add(tool.commit(), glow)
	_lamps.append(glow)

func _tag(words: String, at: Vector3, toward: Vector3, height_m: float) -> void:
	var tag := Label3D.new()
	tag.text = words
	tag.font_size = 64
	tag.pixel_size = height_m / 64.0
	tag.outline_size = 8
	tag.transform = Transform3D(Basis(Vector3.RIGHT.cross(toward), Vector3.RIGHT, toward), at)
	add_child(tag)

func _light() -> void:
	var middle := (_drum_end(-1.0) + _drum_end(1.0)) * 0.5
	var lock_passage := (WfSuitRoomPlan.hatch() + WfSuitRoomPlan.junction()) * 0.5
	var bends := _bends()
	for place in [[middle + Vector3.RIGHT * 0.75, 3.0, 1.1], [middle - Vector3.RIGHT * 0.7, 2.4, 0.5], [lock_passage, 2.2, 0.7], [bends[1], 2.4, 0.8]]:
		var light := OmniLight3D.new()
		light.position = place[0]
		light.omni_range = place[1]
		light.light_energy = place[2]
		light.light_color = LIGHT_WARM
		add_child(light)

# ---- meshes --------------------------------------------------------------------------------------------------------------------------------------

func _new_surface() -> SurfaceTool:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	return tool

static func _round(along: Vector3) -> Basis:
	var side := along.cross(Vector3.RIGHT if absf(along.x) < 0.9 else Vector3.UP).normalized()
	return Basis(side, along, side.cross(along))

func _ring_profile(radius: float, height: float, thick: float) -> Array:
	return range(9).map(func(k): return Vector2(radius + cos(TAU * k / 8.0) * thick, height + sin(TAU * k / 8.0) * thick))

## A profile of (distance from the axis, way along it) turned round the axis.
func _turned(from: Vector3, along: Vector3, profile: Array, onto: SurfaceTool = null) -> SurfaceTool:
	var tool := onto if onto != null else _new_surface()
	var frame := _round(along)
	for i in profile.size() - 1:
		var a: Vector2 = profile[i]
		var b: Vector2 = profile[i + 1]
		var slope := (b - a).normalized()
		for k in SIDES:
			var e0 := frame.x * cos(TAU * k / SIDES) + frame.z * sin(TAU * k / SIDES)
			var e1 := frame.x * cos(TAU * (k + 1) / SIDES) + frame.z * sin(TAU * (k + 1) / SIDES)
			for vertex in [[a, e0], [b, e0], [b, e1], [a, e0], [b, e1], [a, e1]]:
				tool.set_normal((-vertex[1] * slope.y + along * slope.x).normalized())
				tool.add_vertex(from + vertex[1] * vertex[0].x + along * vertex[0].y)
	return tool

func _bent_tube(way: Array, radius: float) -> SurfaceTool:
	var tool := _new_surface()
	var rings := []
	var across := (way[1] - way[0] as Vector3).cross(Vector3.RIGHT).normalized()
	for i in way.size():
		var before: Vector3 = (way[i] - way[maxi(i - 1, 0)]).normalized() if i > 0 else (way[1] - way[0]).normalized()
		var after: Vector3 = (way[i + 1] - way[i]).normalized() if i < way.size() - 1 else before
		var straight := (before + after).normalized()
		var ring := []
		for k in SIDES + 1:
			var spoke := across.rotated(before, TAU * k / SIDES)
			var stretched := spoke - before * (spoke.dot(straight) / before.dot(straight))
			ring.append(way[i] + stretched * radius)
		rings.append(ring)
		across = Quaternion(before, after) * across
	for i in way.size() - 1:
		var leg: Vector3 = (way[i + 1] - way[i]).normalized()
		for k in SIDES:
			for corner in [rings[i][k], rings[i + 1][k + 1], rings[i + 1][k], rings[i][k], rings[i][k + 1], rings[i + 1][k + 1]]:
				tool.set_normal((way[i] - corner as Vector3).slide(leg).normalized())
				tool.add_vertex(corner)
	return tool

func _box(onto: SurfaceTool, placed: Transform3D, at: Vector3, size: Vector3) -> void:
	var box := BoxMesh.new()
	box.size = size
	onto.append_from(box, 0, placed * Transform3D(Basis.IDENTITY, at))

func _hose(onto: SurfaceTool, placed: Transform3D, points: Array) -> void:
	for i in points.size() - 1:
		var along: Vector3 = points[i + 1] - points[i]
		var piece := CylinderMesh.new()
		piece.top_radius = 0.016
		piece.bottom_radius = 0.016
		piece.height = along.length() + 0.01
		piece.radial_segments = 8
		piece.rings = 1
		onto.append_from(piece, 0, placed * Transform3D(_round(along.normalized()), (points[i] + points[i + 1]) * 0.5))

func _add(mesh: Mesh, paint: Material, placed := Transform3D.IDENTITY) -> MeshInstance3D:
	var item := MeshInstance3D.new()
	item.mesh = mesh
	item.material_override = paint
	item.transform = placed
	add_child(item)
	return item

static var _paints := {}

## Lamps change their colour one by one, so only a plain wall colour is shared.
func _paint(colour: Color) -> StandardMaterial3D:
	if colour != RESTS and _paints.has(colour):
		return _paints[colour]
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colour
	paint.roughness = 0.7
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	if colour != RESTS:
		_paints[colour] = paint
	return paint
