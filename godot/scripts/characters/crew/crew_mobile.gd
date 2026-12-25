class_name WfCrewMobile
extends RefCounted
## Writes a role's reduced model for phones: fewer triangles, a smaller texture, the clips the crew at work need. Skeleton and corrective
## shapes stay the same, so every reach and attachment point works on it unchanged. The textures are flat colours: written without loss they
## pack smaller than with JPEG's noise in them.

const CLIPS := ["idle", "walk", "sit", "drift"]

static func bake(role: String, dir: String, triangle_share: float, texture_px: int) -> Dictionary:
	var source: String = dir.path_join(WfCrewFigure.ROLES[role]["model"] + ".glb")
	var path := dir.path_join(WfCrewFigure.VARIANTS["mobile"] % role)
	var model := WfCharacterRig.load_scene(source)
	if model == null:
		return {"error": "no " + source}
	var materials := {}
	for node in model.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		if part.mesh.get_blend_shape_count() > 0:
			part.mesh = WfCrewMesh.reduced(part.mesh, triangle_share)
		for surface in part.mesh.get_surface_count():
			var look: BaseMaterial3D = part.mesh.surface_get_material(surface)
			if not materials.has(look):
				materials[look] = _smaller(look, texture_px)
			part.mesh.surface_set_material(surface, materials[look])
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	for name in player.get_animation_library_list():
		var library := player.get_animation_library(name)
		for clip in library.get_animation_list():
			if not clip in CLIPS:
				library.remove_animation(clip)
	var doc := GLTFDocument.new()
	doc.image_format = "PNG"
	var state := GLTFState.new()
	var err := doc.append_from_scene(model, state)
	if err == OK:
		err = doc.write_to_filesystem(state, path)
	model.free()
	if err != OK:
		return {"error": error_string(err)}
	return {"file": path.get_file(), "bytes": FileAccess.get_file_as_bytes(path).size(), "full_bytes": FileAccess.get_file_as_bytes(source).size()}

static func _smaller(look: BaseMaterial3D, texture_px: int) -> BaseMaterial3D:
	var out: BaseMaterial3D = look.duplicate()
	for slot in [BaseMaterial3D.TEXTURE_ALBEDO, BaseMaterial3D.TEXTURE_NORMAL, BaseMaterial3D.TEXTURE_ROUGHNESS, BaseMaterial3D.TEXTURE_METALLIC, BaseMaterial3D.TEXTURE_AMBIENT_OCCLUSION, BaseMaterial3D.TEXTURE_EMISSION]:
		var texture := look.get_texture(slot)
		if texture == null:
			continue
		var image := texture.get_image()
		if image.is_compressed():
			image.decompress()
		if image.get_width() > texture_px:
			image.resize(texture_px, texture_px * image.get_height() / image.get_width(), Image.INTERPOLATE_LANCZOS)
		out.set_texture(slot, ImageTexture.create_from_image(image))
	return out
