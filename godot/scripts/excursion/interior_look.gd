class_name WfInteriorLook
extends RefCounted
## Issue 46: surface detail of the walked rooms, made at load from small procedural tiles (nothing to download): panel seams, cloth weave,
## deck grip, brushed metal and a slight wear by material class, and a soft contact shadow round every furniture block on a sector deck.
## Presentation only; no geometry or collider changes, and the ship's materials belong to every perspective: the walk wears its own copies.

const SURFACES := {
	"cloth": ["mattress", "curtain", "blanket", "cushion", "pocket", "strap", "Burn_Couch", "Interior_Common", "mat", "Net"],
	"grip": ["Interior_Deck"],
	"metal": ["Handrail", "CircRail", "fastener", "bezel", "Garden_Rack", "Workshop", "tray", "tool", "StoreroomRack"],
	"panel": ["_Habitat_", "Overhead", "CircPortal", "CircCorridor", "CrewPassage", "CrewTrunk", "CrewVestibule", "RefugeLiner", "StoreroomShell", "HelmShell"],
	"paint": ["Stowage", "Hygiene", "Medical", "Laboratory", "Operations", "Life_Support", "Fit_locker", "Fit_cover", "panel_", "housing", "EntryFrame",
		"CircDoor", "EntryHatch", "Interior_Console", "Interior_Bunk", "Fit_frame", "Container", "Shelf"],
}
const TILE_M := {"cloth": 0.028, "grip": 0.12, "metal": 0.35, "panel": 1.2, "paint": 0.5}
const RELIEF := {"cloth": 0.35, "grip": 0.8, "metal": 0.15, "panel": 1.0, "paint": 0.12}
const SHADOW_REACH_M := 0.22
const SHADOW_LIFT_M := 0.006
const SHADOW_SHADER := "shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec2 half_m; uniform float reach_m; uniform float strength;
varying vec2 at_m;
void vertex() { at_m = UV * 2.0 * (half_m + vec2(reach_m)) - (half_m + vec2(reach_m)); }
void fragment() {
	float d = length(max(abs(at_m) - half_m, vec2(0.0))) / reach_m;
	ALBEDO = vec3(0.0);
	ALPHA = strength * pow(clamp(1.0 - d, 0.0, 1.0), 2.0);
}"

static func apply(ship: Node3D, by_name: Dictionary, manifest: Dictionary) -> WfWalkMaterials:
	var shadow := Shader.new()
	shadow.code = SHADOW_SHADER
	var rooms: Array[MeshInstance3D] = []
	for record in manifest["nodes"]:
		var zone := str(record.get("zone", ""))
		if not zone.begins_with("INTERIOR") and zone != "SHELL":
			continue
		var mesh := by_name.get(record["node"]) as MeshInstance3D
		if mesh == null:
			continue
		rooms.append(mesh)
		if str(record.get("kind", "")) == "sector_interior_zone":
			_contact_shadow(mesh, shadow)
	return WfWalkMaterials.new(ship, rooms)

static func takes_a_surface(m: BaseMaterial3D) -> bool:
	return m.albedo_texture == null and m.normal_texture == null and surface_of(str(m.resource_name)) != ""

static func dress(m: BaseMaterial3D, tiles: Dictionary) -> void:
	var kind := surface_of(str(m.resource_name))
	if not tiles.has(kind):
		tiles[kind] = _tile(kind)
	m.uv1_triplanar = true
	m.uv1_scale = Vector3.ONE / float(TILE_M[kind])
	m.albedo_texture = tiles[kind]["albedo"]
	m.normal_enabled = true
	m.normal_texture = tiles[kind]["normal"]
	m.normal_scale = float(RELIEF[kind])

static func surface_of(material_name: String) -> String:
	for kind in SURFACES:
		for word in SURFACES[kind]:
			if word in material_name:
				return kind
	return ""

## The class's repeating tile: a height image (its normal map) and a near-white wear image over the material's own colour.
static func _tile(kind: String) -> Dictionary:
	var n := 256 if kind in ["panel", "paint", "metal"] else 64
	var height := Image.create(n, n, false, Image.FORMAT_L8)
	height.fill(Color(0.6, 0.6, 0.6))
	var wear := _wear(n, kind)
	match kind:
		"cloth":
			for y in n:
				for x in n:
					var over := (x * 4 / n + y * 4 / n) % 2 == 0
					var across := fposmod((x if over else y) * 4.0 / n, 1.0)
					var v := sin(PI * across)
					height.set_pixel(x, y, Color(v, v, v))
					var shade := lerpf(0.82, 1.0, v)
					wear.set_pixel(x, y, Color(shade, shade, shade))
		"grip":
			for y in n:
				for x in n:
					var p := Vector2(fposmod(x * 2.0 / n, 1.0) - 0.5, fposmod(y * 2.0 / n + (0.5 if x * 2 / n == 1 else 0.0), 1.0) - 0.5)
					var v := clampf(1.6 - p.length() * 5.0, 0.0, 1.0)
					height.set_pixel(x, y, Color(v, v, v))
		"panel":
			_seam(height, wear, Rect2i(0, 0, n, 2))
			_seam(height, wear, Rect2i(0, 0, 2, n))
			_seam(height, wear, Rect2i(0, n / 2, n, 1))
			for corner in [Vector2i(10, 10), Vector2i(n - 12, 10), Vector2i(10, n - 12), Vector2i(n - 12, n - 12), Vector2i(10, n / 2 - 12), Vector2i(n - 12, n / 2 - 12), Vector2i(10, n / 2 + 10), Vector2i(n - 12, n / 2 + 10)]:
				_seam(height, wear, Rect2i(corner, Vector2i(3, 3)))
	height.bump_map_to_normal_map(4.0 if kind == "panel" else 2.0)
	height.generate_mipmaps(true)
	wear.generate_mipmaps()
	return {"albedo": ImageTexture.create_from_image(wear), "normal": ImageTexture.create_from_image(height)}

static func _seam(height: Image, wear: Image, at: Rect2i) -> void:
	height.fill_rect(at, Color(0.1, 0.1, 0.1))
	wear.fill_rect(at, Color(0.45, 0.45, 0.45))

static func _wear(n: int, kind: String) -> Image:
	var noise := FastNoiseLite.new()
	noise.seed = 46
	noise.frequency = 0.02
	noise.fractal_octaves = 4
	if kind == "metal":
		noise.frequency = 0.05
	var img := noise.get_seamless_image(n, n)
	img.adjust_bcs(1.0, 0.35, 1.0)
	img.convert(Image.FORMAT_RGB8)
	var veil := Image.create(n, n, false, Image.FORMAT_RGBA8)
	veil.fill(Color(1, 1, 1, 0.80 if kind in ["panel", "paint"] else 0.62))
	img.convert(Image.FORMAT_RGBA8)
	img.blend_rect(veil, Rect2i(0, 0, n, n), Vector2i.ZERO)
	img.convert(Image.FORMAT_RGB8)
	return img

## A block's mesh lies in the sector frame: runtime x across the deck's length, y along the ring, z up from the deck at 0.
static func _contact_shadow(mesh: MeshInstance3D, shader: Shader) -> void:
	var box := mesh.mesh.get_aabb()
	if absf(box.position.z) > 0.05:
		return
	var half := Vector2(box.size.x, box.size.y) * 0.5
	var quad := MeshInstance3D.new()
	var plane := QuadMesh.new()
	plane.size = (half + Vector2.ONE * SHADOW_REACH_M) * 2.0
	quad.mesh = plane
	var m := ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter("half_m", half)
	m.set_shader_parameter("reach_m", SHADOW_REACH_M)
	m.set_shader_parameter("strength", 0.6)
	quad.material_override = m
	quad.position = Vector3(box.get_center().x, box.get_center().y, SHADOW_LIFT_M)
	quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	quad.visibility_range_end = 20.0
	mesh.add_child(quad)
