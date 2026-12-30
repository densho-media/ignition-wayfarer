class_name WfAtlasWall
extends MeshInstance3D
## The two rings on the wall of the Atlas room, seen from aft as on the panel: a bay lights up as soon as something in it was opened. Display only,
## it rides the ring with the wall.

const PROUD_M := 0.006
const FILLS := 0.92                     # of the wall panel's height
const BAND_SHARE := 0.2
const GAP_DEG := 1.5

var atlas: WfAtlas

func _init(of: WfAtlas) -> void:
	atlas = of
	name = "ATLAS_WALL"
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var lit := StandardMaterial3D.new()
	lit.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	lit.vertex_color_use_as_albedo = true
	lit.vertex_color_is_srgb = true
	material_override = lit
	atlas.changed.connect(_draw_the_rings)

func hang_on(panel: MeshInstance3D, up: Vector3) -> void:
	panel.add_child(self)
	transform = WfMachineSign.on_the_face(panel, up).translated_local(Vector3(0, 0, PROUD_M))
	var tall := (panel.get_aabb().size * up).length()
	_radius_m = tall * FILLS * 0.5
	_draw_the_rings()

var _radius_m := 0.5

func _draw_the_rings() -> void:
	var made := SurfaceTool.new()
	made.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in WfAtlas.RINGS.size():
		for bay in WfAtlas.BAYS_A_RING:
			_add_the_bay(made, WfAtlas.RINGS[i], int(bay * WfAtlas.BAY_DEG), Vector2((2 * i - 1) * _radius_m * 1.12, 0))
	mesh = made.commit()

func _add_the_bay(made: SurfaceTool, ring: String, deg: int, middle: Vector2) -> void:
	var towards := WfAtlasMapPicture.towards(atlas, ring, deg)
	var turned := Vector2(towards.x, -towards.y).angle()
	var half := deg_to_rad(WfAtlas.BAY_DEG * 0.5 - GAP_DEG)
	var corners := []
	for at in [Vector2(-1, 1.0 - BAND_SHARE), Vector2(-1, 1.0), Vector2(1, 1.0), Vector2(1, 1.0 - BAND_SHARE)]:
		var flat: Vector2 = middle + Vector2.from_angle(turned + at.x * half) * _radius_m * at.y
		corners.append(Vector3(flat.x, flat.y, 0.0))
	made.set_color(WfAtlasMapPicture.bay_ink(atlas, ring, deg))
	for corner in [0, 2, 1, 0, 3, 2]:
		made.add_vertex(corners[corner])
