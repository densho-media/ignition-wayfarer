class_name WfCrewKit
extends RefCounted
## The engineer's working kit, built from simple solids on the figure's attachment points. PROTOTYPE depiction in the crew palette's joint, trim
## and accent colours; it tells the two roles apart in silhouette.

const DARK := Color(0.045, 0.048, 0.056)
const TRIM := Color(0.80, 0.80, 0.77)
const ACCENT := Color(0.92, 0.36, 0.06)
const POUCH_PLACE := Transform3D(Basis(Vector3(0.766, 0.0, -0.643), Vector3.UP, Vector3(0.643, 0.0, 0.766)), Vector3(0.050, 0.0, -0.028))   # behind the hip, clear of the arms
const HEADSET_BOOM := Vector3(0.088, -0.048, -0.012)          # from the ear cup to the corner of the mouth
const DRESS := preload("res://shaders/crew_dress.gdshader")
const SCREEN := Color(0.10, 0.32, 0.42)

static func wear(figure: WfCrewFigure, part: String) -> void:
	match part:
		"tool_belt":
			for s in ["l", "r"]:
				var hip := Node3D.new()
				hip.transform = POUCH_PLACE if s == "l" else Transform3D(POUCH_PLACE.basis.inverse(), POUCH_PLACE.origin * Vector3(-1.0, 1.0, 1.0))
				figure.socket("belt_" + s).add_child(hip)
				_box(hip, Vector3(0.10, 0.12, 0.040), Vector3(0.0, -0.075, 0.012), DARK)
				_box(hip, Vector3(0.104, 0.032, 0.044), Vector3(0.0, -0.028, 0.013), TRIM)
				_box(hip, Vector3(0.020, 0.020, 0.048), Vector3(0.0, -0.048, 0.014), ACCENT)
				if s == "r":
					_rod(hip, 0.012, 0.13, Vector3(0.066, -0.060, 0.008), ACCENT)
					_rod(hip, 0.004, 0.07, Vector3(0.066, -0.155, 0.008), TRIM)
			_box(figure.socket("belt_back"), Vector3(0.11, 0.08, 0.040), Vector3(0.0, -0.03, 0.018), DARK)
		"forearm_tablet":
			var arm := figure.socket("forearm_l")
			_box(arm, Vector3(0.078, 0.125, 0.014), Vector3(0.0, 0.0, 0.008), DARK)
			_box(arm, Vector3(0.066, 0.108, 0.003), Vector3(0.0, 0.0, 0.0165), SCREEN, 0.25)
		"headset":
			var ear := figure.socket("ear_r")
			_rod(ear, 0.030, 0.030, Vector3(0.0, 0.0, -0.006), DARK, Vector3.BACK)
			_rod(ear, 0.018, 0.008, Vector3(0.0, 0.0, 0.012), ACCENT, Vector3.BACK)
			_rod(ear, 0.003, HEADSET_BOOM.length(), Vector3(0.0, -0.012, 0.004) + HEADSET_BOOM * 0.5, DARK, HEADSET_BOOM.normalized())
			_box(ear, Vector3(0.018, 0.011, 0.011), Vector3(0.0, -0.012, 0.004) + HEADSET_BOOM, TRIM)

## The outfit's blue cloth in another colour, for a role that shares a model with somebody else.
static func recolour(figure: WfCrewFigure, colour: Color) -> void:
	for mesh: MeshInstance3D in figure.skeleton.find_children("*", "MeshInstance3D", true, false):
		var worn := mesh.get_active_material(0) as BaseMaterial3D if mesh.mesh is ArrayMesh else null
		if worn == null or worn.albedo_texture == null:
			continue
		var dress := ShaderMaterial.new()
		dress.shader = DRESS
		dress.set_shader_parameter("outfit", worn.albedo_texture)
		dress.set_shader_parameter("surface", worn.roughness_texture)
		dress.set_shader_parameter("role_colour", colour)
		dress.set_shader_parameter("gone_m", WfSeeThrough.FIGURE_GONE_M)
		dress.set_shader_parameter("whole_m", WfSeeThrough.FIGURE_WHOLE_M)
		mesh.set_surface_override_material(0, dress)

## A wrench on a fastener at the origin: the handle along +Y, the panel behind it at +Z.
static func wrench(length_m: float, proud_m: float, colour: Color) -> Node3D:
	var tool := Node3D.new()
	_rod(tool, 0.012, length_m + 0.09, Vector3(0.0, length_m * 0.5 + 0.045, -proud_m), colour)
	_rod(tool, 0.016, proud_m, Vector3(0.0, 0.0, -proud_m * 0.5), colour, Vector3.BACK)
	return tool

static func _box(at: Node3D, size: Vector3, offset: Vector3, colour: Color, glow := 0.0) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	_add(at, mesh, offset, colour, glow)

static func _rod(at: Node3D, radius: float, length: float, offset: Vector3, colour: Color, along := Vector3.UP) -> void:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = length
	mesh.radial_segments = 14
	mesh.rings = 0
	_add(at, mesh, offset, colour, 0.0, Basis(Quaternion(Vector3.UP, along)))

static func _add(at: Node3D, mesh: PrimitiveMesh, offset: Vector3, colour: Color, glow: float, turn := Basis.IDENTITY) -> void:
	var look := StandardMaterial3D.new()
	look.albedo_color = colour.linear_to_srgb()
	look.roughness = 0.7
	if glow > 0.0:
		look.emission_enabled = true
		look.emission = colour.linear_to_srgb()
		look.emission_energy_multiplier = glow
	mesh.material = look
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.transform = Transform3D(turn, offset)
	at.add_child(node)
