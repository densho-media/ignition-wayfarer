class_name WfShaderKinds
extends RefCounted
## Tells ship parts apart by the shaders that the engine writes for them.

var _marks := {}

func brings_a_new_one(item: MeshInstance3D, known: Dictionary) -> bool:
	var is_new := false
	for surface in (item.mesh.get_surface_count() if item.mesh != null else 0):
		var kind := [_mark(item.get_active_material(surface)), _mark(item.material_overlay), item.mesh.surface_get_format(surface) if item.mesh is ArrayMesh else 0]
		is_new = is_new or not known.has(kind)
		known[kind] = true
	return is_new

## What decides the shader of a material: its switches and which textures it has, not their values.
func _mark(material: Material) -> String:
	if material == null:
		return ""
	if material is ShaderMaterial:
		return str(material.shader)
	if not _marks.has(material):
		var marks := []
		for field in material.get_property_list():
			if field["usage"] & PROPERTY_USAGE_STORAGE and field["type"] in [TYPE_BOOL, TYPE_INT, TYPE_OBJECT] and field["name"] != "render_priority":
				var value = material.get(field["name"])
				marks.append(value != null if field["type"] == TYPE_OBJECT else value)
		_marks[material] = str(marks)
	return _marks[material]
