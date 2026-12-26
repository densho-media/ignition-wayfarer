class_name WfSuitSurface
extends RefCounted
## The suit's drawn surfaces (#348, tools/suit_surface.py makes the model). Suit and backpack use the one material kind the ship already
## draws, so their first frame outside compiles no shaders of their own. Godot's web build takes every browser for one with ETC2 textures:
## where a browser offers no compressed format, the suit's sheet is unpacked here instead of being drawn black.

const PAGE_HAS_COMPRESSED_TEXTURES := "(() => { const gl = document.getElementById('canvas').getContext('webgl2'); return ['WEBGL_compressed_texture_astc', 'WEBGL_compressed_texture_etc', 'EXT_texture_compression_bptc', 'WEBGL_compressed_texture_s3tc'].some(name => gl.getExtension(name)); })()"
const KTX2_MAGIC := [0xAB, 0x4B, 0x54, 0x58, 0x20, 0x32, 0x30, 0xBB]
const CTEX_HEADER_MAX := 256
const DRAWN_TEXTURES := [BaseMaterial3D.TEXTURE_ALBEDO, BaseMaterial3D.TEXTURE_METALLIC, BaseMaterial3D.TEXTURE_ROUGHNESS]

static func prepare(root: Node3D) -> void:
	var used := materials(root)
	for m in used:
		share_kind(m)
	if OS.has_feature("web") and not JavaScriptBridge.eval(PAGE_HAS_COMPRESSED_TEXTURES, true):
		unpack_textures(used)

static func materials(root: Node3D) -> Array[BaseMaterial3D]:
	var found: Array[BaseMaterial3D] = []
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			var m := mi.get_active_material(i) as BaseMaterial3D
			if m != null and not found.has(m):
				found.append(m)
	return found

static func share_kind(m: BaseMaterial3D) -> void:
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.vertex_color_use_as_albedo = false
	m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	if m.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
		m.emission_enabled = true
		m.emission = m.albedo_color
		m.albedo_color = Color.BLACK
		m.metallic_specular = 0.0

static func unpack_textures(used: Array[BaseMaterial3D]) -> void:
	var plain := {}
	for m in used:
		for slot in DRAWN_TEXTURES:
			var packed := m.get_texture(slot) as CompressedTexture2D
			if packed == null:
				continue
			if not plain.has(packed):
				plain[packed] = unpacked(packed)
			if plain[packed] != null:
				m.set_texture(slot, plain[packed])

## The picture of a Basis Universal texture as plain pixels, or null when the texture is stored another way.
static func unpacked(packed: CompressedTexture2D) -> ImageTexture:
	var stored := FileAccess.get_file_as_bytes(packed.load_path)
	var start := -1
	for i in mini(stored.size(), CTEX_HEADER_MAX):
		if stored.slice(i, i + KTX2_MAGIC.size()) == PackedByteArray(KTX2_MAGIC):
			start = i
			break
	if start < 0:
		return null
	var image := Image.new()
	if image.load_ktx_from_buffer(stored.slice(start)) != OK or (image.is_compressed() and image.decompress() != OK):
		push_error("WF_SUIT_SURFACE %s could not be unpacked" % packed.resource_path)
		return null
	return ImageTexture.create_from_image(image)
