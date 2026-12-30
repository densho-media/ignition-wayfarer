class_name WfHangingSuit
extends Node3D
## One empty suit on its stand: the spacewalk's own suit model, set still in one pose and joined to a few surfaces, without the wearer and the
## layers nobody can see. Its back module with everything on it swings on the hinge at the suit's right edge.

const MODEL := "res://generated/characters/eva_%s.glb"
const POSE := "eva_buddy_check"
const NOT_WORN := ["CHAR_", "LCVG_", "PRESSURE_BLADDER"]
const ON_THE_BACK := ["LS_", "N2_", "DOCK_", "NZ_", "THR_", "SENS_INSTRUCTOR_Suit_Antenna", "TETHER_"]
const BUILT_IN_ONE_FRAME := 24
const OPENING := Color(0.03, 0.035, 0.04)
const OPENING_RIM := Color(0.20, 0.24, 0.30)
const RIM_M := 0.035
const CLEAR_OF_THE_BACK_M := 0.02
const NORMALS_MERGE_DEG := 60.0
const NORMALS_SPLIT_DEG := 25.0

var _body: ArrayMesh
var _back: ArrayMesh
var _hinge: Node3D
var _way_in: Node3D

static func can_be_built() -> bool:
	return ResourceLoader.exists(MODEL % WfEvaOps.SUIT_VARIANT)

## Joining the model takes several frames; `under` keeps it in the tree, unseen, meanwhile.
static func build(under: Node3D) -> WfHangingSuit:
	var rig := WfCharacterRig.new()
	rig.visible = false
	if not rig.setup(MODEL % WfEvaOps.SUIT_VARIANT, {}):
		rig.free()
		return null
	WfSuitSurface.prepare(rig)
	under.add_child(rig)
	rig.play(POSE, 0.0, 0.0)
	rig.anim.advance(0.0)
	await under.get_tree().process_frame
	await under.get_tree().process_frame
	var parts := {true: {}, false: {}}
	var joined := 0
	for item: MeshInstance3D in rig.model.find_children("*", "MeshInstance3D", true, false):
		if NOT_WORN.any(func(part): return str(item.name).contains(part)):
			continue
		var on_the_back := ON_THE_BACK.any(func(part): return str(item.name).begins_with(part))
		_join(item, rig.global_transform.affine_inverse(), parts[on_the_back])
		joined += 1
		if joined % BUILT_IN_ONE_FRAME == 0:
			await under.get_tree().process_frame
			if not is_instance_valid(rig):
				return null
	var suit := WfHangingSuit.new()
	suit._show(_mesh_of(parts[false]), _mesh_of(parts[true]))
	rig.queue_free()
	return suit

func another() -> WfHangingSuit:
	var suit := WfHangingSuit.new()
	suit._show(_body, _back)
	return suit

func open_back(share: float) -> void:
	_way_in.visible = share > 0.0
	_hinge.rotation.y = deg_to_rad(float(WfSuitRoomPlan.plan()["back_hatch"]["opens_deg"])) * smoothstep(0.0, 1.0, share)

func triangles() -> int:
	var count := 0
	for mesh in [_body, _back]:
		for s in mesh.get_surface_count():
			count += (mesh.surface_get_arrays(s)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	return count

func _show(body: ArrayMesh, back: ArrayMesh) -> void:
	_body = body
	_back = back
	var hatch: Dictionary = WfSuitRoomPlan.plan()["back_hatch"]
	var edge := Vector3(-float(hatch["opening_half_m"][0]), 0.0, -float(hatch["opening_centre_m"][1]))
	_hinge = Node3D.new()
	_hinge.position = edge
	var module := MeshInstance3D.new()
	module.mesh = back
	module.position = -edge
	_hinge.add_child(module)
	add_child(_hinge)
	_show_the_way_in(hatch)
	var shell := MeshInstance3D.new()
	shell.mesh = body
	add_child(shell)

## The opening lies behind the back module and is seen only while that is swung away.
func _show_the_way_in(hatch: Dictionary) -> void:
	_way_in = Node3D.new()
	_way_in.visible = false
	add_child(_way_in)
	var half := Vector2(hatch["opening_half_m"][0], hatch["opening_half_m"][1])
	var at := Vector3(0.0, float(hatch["opening_centre_m"][2]), -float(hatch["opening_centre_m"][1]) - CLEAR_OF_THE_BACK_M)
	for layer in [[half + Vector2.ONE * RIM_M, OPENING_RIM, 0.0], [half, OPENING, 0.004]]:
		var plate := MeshInstance3D.new()
		plate.mesh = _rounded_plate(layer[0])
		plate.position = at + Vector3.BACK * -float(layer[2])
		var paint := StandardMaterial3D.new()
		paint.albedo_color = layer[1]
		paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		paint.cull_mode = BaseMaterial3D.CULL_DISABLED
		plate.material_override = paint
		_way_in.add_child(plate)

static func _rounded_plate(half: Vector2) -> ArrayMesh:
	var corner := half.x * 0.7
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var edge := range(32).map(func(k):
		var turn: float = TAU * (k + 0.5) / 32.0
		return Vector3(signf(cos(turn)) * (half.x - corner) + cos(turn) * corner, signf(sin(turn)) * (half.y - corner) + sin(turn) * corner, 0.0))
	for k in edge.size():
		for at in [Vector3.ZERO, edge[k], edge[(k + 1) % edge.size()]]:
			tool.set_normal(Vector3.FORWARD)
			tool.add_vertex(at)
	return tool.commit()

static func _join(item: MeshInstance3D, to_suit: Transform3D, onto: Dictionary) -> void:
	if item.skin != null and not _can_be_posed(item):
		return
	var still: Mesh = item.mesh if item.skin == null else item.bake_mesh_from_current_skeleton_pose()
	var placed := to_suit * item.global_transform
	for s in still.get_surface_count():
		var paint := item.get_active_material(s)
		if not onto.has(paint):
			onto[paint] = SurfaceTool.new()
			onto[paint].begin(Mesh.PRIMITIVE_TRIANGLES)
		(onto[paint] as SurfaceTool).append_from(still, s, placed)

## Without a display there is no skeleton to pose with.
static func _can_be_posed(item: MeshInstance3D) -> bool:
	return item.get_skin_reference().get_skeleton().is_valid()

static func _mesh_of(parts: Dictionary) -> ArrayMesh:
	var made := ImporterMesh.new()
	for paint in parts:
		(parts[paint] as SurfaceTool).index()
		made.add_surface(Mesh.PRIMITIVE_TRIANGLES, (parts[paint] as SurfaceTool).commit_to_arrays(), [], {}, paint)
	made.generate_lods(NORMALS_MERGE_DEG, NORMALS_SPLIT_DEG, [])
	return made.get_mesh()
