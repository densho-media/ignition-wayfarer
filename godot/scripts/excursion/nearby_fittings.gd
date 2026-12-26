class_name WfNearbyFittings
extends RefCounted
## The drawn furniture, pipes and rails round a point: the interior meshes of the frame the body is in. The camera fades those that hide
## the figure and are no longer than LONGEST_FADED_M (walls, decks and tubes are longer); the lap check tests the figure's limbs against all.

const LONGEST_FADED_M := 3.2
const REACH_M := 5.0
const REFRESH_AFTER_M := 1.0

var _by_frame := {}
var _near: Array[MeshInstance3D] = []
var _near_frame: Node3D = null
var _near_at := Vector3.INF
var _surfaces := {}

func _init(host: WfExcursion, longest_m: float) -> void:
	var interior := {}
	for record in host.manifest["nodes"]:
		if str(record.get("zone", "")).begins_with("INTERIOR") and not record.has("light"):
			interior[record["node"]] = true
	for frame in host.frames.values():
		_by_frame[frame["node"]] = []
	for mesh: MeshInstance3D in host.ship.find_children("WF_*", "MeshInstance3D", true, false):
		if not interior.has(str(mesh.name).get_slice(".", 0)) or mesh.get_aabb().get_longest_axis_size() > longest_m:
			continue
		var frame := _frame_of(mesh)
		if frame != null:
			_by_frame[frame].append(mesh)

func _frame_of(node: Node) -> Node3D:
	var above := node.get_parent()
	while above != null and not _by_frame.has(above):
		above = above.get_parent()
	return above as Node3D

func around(frame: Node3D, at_world: Vector3) -> Array[MeshInstance3D]:
	var at := frame.to_local(at_world)
	if frame != _near_frame or at.distance_to(_near_at) > REFRESH_AFTER_M:
		_near_frame = frame
		_near_at = at
		_near = []
		for mesh: MeshInstance3D in _by_frame.get(frame, []):
			var box := mesh.get_aabb()
			var here := mesh.global_transform.affine_inverse() * at_world
			if here.distance_to(here.clamp(box.position, box.end)) < REACH_M:
				_near.append(mesh)
	return _near

## Where the segment first meets the drawn surface of the mesh: {position, normal} in the world, empty where it misses.
func hit(mesh: MeshInstance3D, from_world: Vector3, to_world: Vector3) -> Dictionary:
	var inverse := mesh.global_transform.affine_inverse()
	var from := inverse * from_world
	var to := inverse * to_world
	if mesh.get_aabb().grow(0.01).intersects_segment(from, to) == null:
		return {}
	if not _surfaces.has(mesh.mesh):
		_surfaces[mesh.mesh] = mesh.mesh.generate_triangle_mesh()
	var surface: TriangleMesh = _surfaces[mesh.mesh]
	var met := {} if surface == null else surface.intersect_segment(from, to)
	if met.is_empty():
		return {}
	return {"position": mesh.global_transform * (met["position"] as Vector3),
		"normal": (mesh.global_transform.basis * (met["normal"] as Vector3)).normalized()}
