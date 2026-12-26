class_name WfBehindTheHatch
extends Node
## While both hatches of the EVA airlock are shut nothing outside can be seen from the chamber: it is not drawn, and its materials are
## made ready one a frame, by samples too small and far to be seen, so that the opening hatch does not have to wait for all of them.

const TRUNK_BESIDE_THE_AIRLOCK := "trunk/9"
const SUIT_PARTS_A_FRAME := 6
const SAMPLES_WAIT_FRAMES := 6
const LOOKED_THROUGH_A_FRAME := 250
const SAMPLE_AHEAD_M := 30.0
const SAMPLE_SCALE := 0.002
const SAMPLE_DRAWN_FRAMES := 2
const HULL_SHADE_M := Vector3(20.0, 14.0, 14.0)

var ops
var passage: WfAirlockPassage
var _left_out: Array[GeometryInstance3D] = []
var _samples: Array[GeometryInstance3D] = []
var _looked_through := 0
var _known := {}
var _shader_marks := {}
var _hull_shade: MeshInstance3D
var _drawn: Array = []
var _suit_parts: Array = []
var _suit_shown_before := false
var _frames := 0

func _init(p_passage: WfAirlockPassage) -> void:
	name = "BehindTheHatch"
	passage = p_passage
	ops = passage.ops
	_hull_shade = _shade()
	add_child(_hull_shade)

## Stands in for the hull that is not drawn, so that the sun stays out of the chamber.
func _shade() -> MeshInstance3D:
	var shade := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = HULL_SHADE_M
	shade.mesh = box
	shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	shade.visible = false
	var chamber := passage.chamber
	var top := float(passage.spec["shell_r_m"][1]) + 2.5
	shade.transform = Transform3D(Basis(Vector3.RIGHT, chamber.out, Vector3.RIGHT.cross(chamber.out)), chamber.at(top - HULL_SHADE_M.y * 0.5))
	return shade

func _process(_dt: float) -> void:
	look()
	if _frames > 0:
		_show_suit_parts(SUIT_PARTS_A_FRAME)
	_frames += 1
	_step_the_samples()

func look() -> void:
	var shut := passage.inside() and passage.cycle.outer <= 0.0 and passage.cycle.outer_goal == WfAirlockCycle.SHUT
	if shut and _left_out.is_empty():
		_leave_out()
	elif not shut and not _left_out.is_empty():
		_draw_again()

func _exit_tree() -> void:
	_draw_again()
	for sample in _drawn:
		RenderingServer.free_rid(sample["rid"])
	_drawn.clear()

func _leave_out() -> void:
	var beside: Array = WfSession.seen.parts_of(TRUNK_BESIDE_THE_AIRLOCK)
	if beside.is_empty():
		return
	var stays := {}
	for part in beside:
		stays[part] = true
	_frames = 0
	_bring_the_suit_in_by_parts()
	_hull_shade.visible = true
	WfKeptViews.shadow_map(WfKeptViews.INDOOR_SHADOW_PX)
	for home: Node in [ops, ops.ship]:
		for item: GeometryInstance3D in home.find_children("*", "GeometryInstance3D", true, false):
			if stays.has(item) or item == _hull_shade or passage.belongs_in_the_chamber(item):
				continue
			_left_out.append(item)
			RenderingServer.instance_set_layer_mask(item.get_instance(), 0)

## The eye arrives where the head is and moves back from there: the suit's parts come into the picture a few at a time, before it sees them.
func _bring_the_suit_in_by_parts() -> void:
	if _suit_shown_before:
		return
	_suit_shown_before = true
	_suit_parts = ops.suit_vis.find_children("*", "GeometryInstance3D", true, false)
	for part: GeometryInstance3D in _suit_parts:
		RenderingServer.instance_set_layer_mask(part.get_instance(), 0)

func _show_suit_parts(count: int) -> void:
	for i in mini(count, _suit_parts.size()):
		var part: GeometryInstance3D = _suit_parts.pop_front()
		RenderingServer.instance_set_layer_mask(part.get_instance(), part.layers)

func _draw_again() -> void:
	_show_suit_parts(_suit_parts.size())
	for item in _left_out:
		if is_instance_valid(item):
			RenderingServer.instance_set_layer_mask(item.get_instance(), item.layers)
	if not _left_out.is_empty() and is_inside_tree():
		WfKeptViews.shadow_map(WfKeptViews.OUTDOOR_SHADOW_PX)
	_left_out.clear()
	_hull_shade.visible = false

func _look_through_the_next() -> void:
	var after := mini(_looked_through + LOOKED_THROUGH_A_FRAME, _left_out.size())
	for i in range(_looked_through, after):
		var item := _left_out[i]
		if is_instance_valid(item) and item is MeshInstance3D and item.is_visible_in_tree():
			_ask_for_a_sample(item)
	_looked_through = after

func _ask_for_a_sample(item: MeshInstance3D) -> void:
	var is_new := false
	for surface in (item.mesh.get_surface_count() if item.mesh != null else 0):
		var material := item.get_active_material(surface)
		var look := [_shader_mark(material), _shader_mark(item.material_overlay), item.mesh.surface_get_format(surface) if item.mesh is ArrayMesh else 0]
		is_new = is_new or not _known.has(look)
		_known[look] = true
	if is_new:
		_samples.append(item)

## What decides the shader that the engine writes for a material: its switches and which textures it has, not their values.
func _shader_mark(material: Material) -> String:
	if material == null:
		return ""
	if material is ShaderMaterial:
		return str(material.shader)
	if not _shader_marks.has(material):
		var marks := []
		for field in material.get_property_list():
			if field["usage"] & PROPERTY_USAGE_STORAGE and field["type"] in [TYPE_BOOL, TYPE_INT, TYPE_OBJECT] and field["name"] != "render_priority":
				var value = material.get(field["name"])
				marks.append(value != null if field["type"] == TYPE_OBJECT else value)
		_shader_marks[material] = str(marks)
	return _shader_marks[material]

func _step_the_samples() -> void:
	for sample in _drawn.filter(func(s): return _frames >= s["until"]):
		RenderingServer.free_rid(sample["rid"])
		_drawn.erase(sample)
	if _frames < SAMPLES_WAIT_FRAMES or _left_out.is_empty():
		return
	_look_through_the_next()
	if _samples.is_empty():
		return
	var like: MeshInstance3D = _samples.pop_front()
	if not is_instance_valid(like):
		return
	var eye: Transform3D = ops.cam.global_transform
	var size := maxf(like.get_aabb().get_longest_axis_size(), 0.01)
	var rid := RenderingServer.instance_create2(like.mesh.get_rid(), like.get_world_3d().scenario)
	var place := Transform3D(Basis.from_scale(Vector3.ONE * SAMPLE_SCALE / size), eye * Vector3(0, 0, -SAMPLE_AHEAD_M))
	RenderingServer.instance_set_transform(rid, place.translated_local(-like.get_aabb().get_center()))
	RenderingServer.instance_geometry_set_cast_shadows_setting(rid, RenderingServer.SHADOW_CASTING_SETTING_ON if like.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF else RenderingServer.SHADOW_CASTING_SETTING_OFF)
	for surface in like.mesh.get_surface_count():
		var material := like.get_active_material(surface)
		if material != null:
			RenderingServer.instance_set_surface_override_material(rid, surface, material.get_rid())
	if like.material_overlay != null:
		RenderingServer.instance_geometry_set_material_overlay(rid, like.material_overlay.get_rid())
	_drawn.append({"rid": rid, "until": _frames + SAMPLE_DRAWN_FRAMES})
