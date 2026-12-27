class_name WfSeeThrough
extends RefCounted
## Fades the pipes, rails and shelves that stand between the camera and the figure, and says when a person stands so near the camera that they
## are not drawn (docs/LOCOMOTION.md "Camera"). Materials are swapped only while a mesh fades. Display only, PROTOTYPE values.

const LOOK_EVERY_S := 0.1
const FADED_ALPHA := 0.16
const FADE_S := 0.25
const FIGURE_GONE_M := 0.38
const FIGURE_BACK_M := 0.46
const FIGURE_HEIGHT_M := 1.75

var _fittings: WfNearbyFittings
var _alpha := {}
var _hiding := {}
var _look_in_s := 0.0

func _init(fittings: WfNearbyFittings) -> void:
	_fittings = fittings

## A figure goes and comes as a whole: near the camera a fade by pixels drew it as a pattern of dots and stripes.
static func stands_clear(figure: Node3D, eye: Vector3, stood_clear: bool) -> bool:
	if not figure.is_inside_tree():
		return stood_clear
	var feet := figure.global_position
	var head := feet + figure.global_basis.y.normalized() * FIGURE_HEIGHT_M
	var nearest := Geometry3D.get_closest_point_to_segment(eye, feet, head)
	return eye.distance_to(nearest) > (FIGURE_GONE_M if stood_clear else FIGURE_BACK_M)

func step(frame: Node3D, eye: Vector3, figure_points: Array, dt: float) -> void:
	_look_in_s -= dt
	if _look_in_s <= 0.0:
		_look_in_s = LOOK_EVERY_S
		_hiding = {}
		if not figure_points.is_empty():
			for mesh in _fittings.around(frame, figure_points[0]):
				if figure_points.any(func(p): return not _fittings.hit(mesh, eye, p).is_empty()):
					_hiding[mesh] = true
					if not _alpha.has(mesh):
						_alpha[mesh] = 1.0
						_wear_fading_materials(mesh)
	for mesh: MeshInstance3D in _alpha.keys():
		var alpha := move_toward(_alpha[mesh], FADED_ALPHA if _hiding.has(mesh) else 1.0, dt / FADE_S)
		_alpha[mesh] = alpha
		if alpha >= 1.0:
			_alpha.erase(mesh)
			_wear_solid_materials(mesh)
			continue
		for i in mesh.mesh.get_surface_count():
			var fading := mesh.get_surface_override_material(i) as BaseMaterial3D
			if fading != null:
				fading.albedo_color.a = alpha

func show_all() -> void:
	for mesh: MeshInstance3D in _alpha:
		_wear_solid_materials(mesh)
	_alpha.clear()
	_hiding.clear()

func _wear_solid_materials(mesh: MeshInstance3D) -> void:
	for i in mesh.mesh.get_surface_count():
		mesh.set_surface_override_material(i, mesh.get_meta("solid_materials")[i])

func faded_count() -> int:
	return _alpha.size()

func _wear_fading_materials(mesh: MeshInstance3D) -> void:
	var solid := []
	for i in mesh.mesh.get_surface_count():
		solid.append(mesh.get_surface_override_material(i))
		var material := WfShipSkin.plain(mesh.get_active_material(i)) as BaseMaterial3D
		if material != null:
			var fading := material.duplicate() as BaseMaterial3D
			fading.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
			mesh.set_surface_override_material(i, fading)
	mesh.set_meta("solid_materials", solid)
