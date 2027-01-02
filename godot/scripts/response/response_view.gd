class_name WfResponseView
extends RefCounted
## What one drawn picture shows: points of the figure and of the scenery around it on a 720 px high screen, where the figure and the
## camera stand against that scenery, and lights such as jets. Words are left out.

const SCREEN_HEIGHT_PX := 720.0
const LOOKS_AT: Array[Vector2] = [Vector2(0, 0), Vector2(-0.8, 0.1), Vector2(0.8, 0.1), Vector2(-0.4, -0.6), Vector2(0.4, -0.6), Vector2(-0.3, 0.7), Vector2(0.3, 0.7)]
const FARTHEST_M := 1000.0
const FIGURE_BONES := 24

var scenery_stands := Callable()
var figure: Node3D
var upward := Callable()
var lights := Callable()
var _scenery_points: Array[Vector3] = []
var _figure_points: Array[Node3D] = []

func _init(scenery_pose: Callable, drawn_figure: Node3D) -> void:
	scenery_stands = scenery_pose
	figure = drawn_figure
	for skeleton: Skeleton3D in figure.find_children("*", "Skeleton3D", true, false):
		for bone in range(0, skeleton.get_bone_count(), maxi(1, skeleton.get_bone_count() / FIGURE_BONES)):
			var point := BoneAttachment3D.new()
			skeleton.add_child(point)
			point.bone_idx = bone
			_figure_points.append(point)
	if _figure_points.is_empty():
		_figure_points.assign(figure.find_children("*", "MeshInstance3D", true, false).slice(0, FIGURE_BONES))

## The places on real surfaces that the camera sees now.
func look_around(cast: Callable) -> void:
	_scenery_points.clear()
	var camera := figure.get_viewport().get_camera_3d()
	var eye := _against_the_scenery(camera)
	var half_height := tan(deg_to_rad(camera.fov) * 0.5)
	for look in LOOKS_AT:
		var far := eye * (Vector3(look.x * half_height * 16.0 / 9.0, look.y * half_height, -1.0) * FARTHEST_M)
		_scenery_points.append(cast.call(eye.origin, far))

func fix_far_points(points: Array[Vector3]) -> void:
	_scenery_points = points

func take() -> Dictionary:
	var camera := figure.get_viewport().get_camera_3d()
	var eye := _against_the_scenery(camera)
	var body := _against_the_scenery(figure)
	return {"scenery_px": _on_screen(_scenery_points, eye, camera.fov), "figure_px": _on_screen(_figure_points_now(), eye, camera.fov),
		"lights": lights.call() if lights.is_valid() else [], "eye": eye.basis.orthonormalized(), "body": body,
		"up": upward.call() if upward.is_valid() else Vector3.UP}

func _figure_points_now() -> Array[Vector3]:
	var places: Array[Vector3] = []
	if figure.is_visible_in_tree():
		var into_the_scenery := (scenery_stands.call() as Transform3D).affine_inverse()
		for point in _figure_points:
			places.append(into_the_scenery * point.get_global_transform_interpolated().origin)
	return places

func _against_the_scenery(node: Node3D) -> Transform3D:
	return (scenery_stands.call() as Transform3D).affine_inverse() * node.get_global_transform_interpolated()

func _on_screen(places: Array[Vector3], eye: Transform3D, fov_deg: float) -> PackedVector2Array:
	var px_per_unit := SCREEN_HEIGHT_PX * 0.5 / tan(deg_to_rad(fov_deg) * 0.5)
	var into_the_eye := eye.affine_inverse()
	var shown := PackedVector2Array()
	for place in places:
		var seen := into_the_eye * place
		shown.append(Vector2(seen.x, -seen.y) / -seen.z * px_per_unit if seen.z < -0.05 else Vector2.INF)
	return shown
