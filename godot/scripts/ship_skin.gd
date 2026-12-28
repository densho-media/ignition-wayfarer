class_name WfShipSkin
## The surface of the ship's materials outside (manifest look.skin, data/materials/ship_skins.toml): blankets, foils, plates, cloth and
## heat colours, drawn by shaders/ship_skin.gdshaderinc from one small tile. `apply` puts it on a model's exported materials, which keep
## their colour, roughness and metalness; parts on a turning ring get their own copies, which `turn` keeps still on the ring.
## Presentation only: no geometry, collider or spacecraft fact changes.

const SHADER := preload("res://shaders/ship_skin.gdshader")
const GRAIN := "res://textures/ship_grain.png"

static var _on_ring := {}

static func apply(model: Node, manifest: Dictionary) -> int:
	var record: Dictionary = manifest.get("look", {}).get("skin", {})
	if record.is_empty():
		return 0
	for ring in _on_ring:
		_on_ring[ring] = _on_ring[ring].filter(func(held: WeakRef) -> bool: return held.get_ref() != null)
	var ring_of := {}
	var rotors: Dictionary = manifest.get("induction", {}).get("mechanisms", {}).get("rotors", {})
	for node in manifest.get("nodes", []):
		if rotors.has(node.get("frame", "")):
			ring_of[node["node"]] = node["frame"]
	var grain := _grain()
	var made := {}
	var count := 0
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var ring: String = ring_of.get(str(mesh.name).get_slice(".", 0), "")
		for index in mesh.mesh.get_surface_count():
			var source := mesh.get_active_material(index) as StandardMaterial3D
			var family: String = "" if source == null else record["materials"].get(material_name(source), "")
			if family == "" or source.emission_enabled or source.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
				continue
			var key := [source, ring]
			if not made.has(key):
				made[key] = _skinned(source, record["families"][family], grain)
				if ring != "":
					_on_ring[ring] = _on_ring.get(ring, []) + [weakref(made[key])]
			mesh.set_surface_override_material(index, made[key])
			count += 1
	return count

## Keeps the pattern of a ring's parts still on the ring while it stands at `angle` about the ship's axis.
static func turn(ring: String, angle: float) -> void:
	for held: WeakRef in _on_ring.get(ring, []):
		var material := held.get_ref() as ShaderMaterial
		if material != null:
			material.set_shader_parameter("turned", angle)

## The exported material under a skin, or the material itself.
static func plain(material: Material) -> Material:
	return material.get_meta("plain") if material != null and material.has_meta("plain") else material

static func material_name(material: Material) -> String:
	var name := material.resource_name.trim_prefix("Runtime_WF_MAT_").trim_suffix("_trim")
	return name.substr(0, name.rfind("_"))

static func _skinned(source: StandardMaterial3D, skin: Dictionary, grain: Texture2D) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.resource_name = source.resource_name
	m.set_meta("plain", source)
	m.set_shader_parameter("albedo", source.albedo_color)
	m.set_shader_parameter("rough", source.roughness)
	m.set_shader_parameter("metal", source.metallic)
	m.set_shader_parameter("sk_grain", grain)
	for field in skin:
		m.set_shader_parameter("sk_" + field, float(skin[field]))
	return m

## Pictures are imported without the smaller copies that the pattern reads from far away.
static func _grain() -> Texture2D:
	var image := (load(GRAIN) as Texture2D).get_image()
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)
