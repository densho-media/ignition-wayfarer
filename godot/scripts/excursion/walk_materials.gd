class_name WfWalkMaterials
extends RefCounted
## The walk's own copies of ship materials (surface detail, lamps that the film moods change). The ship is shared, so the walk takes them
## off when another view opens and puts them on again when it is back. Lamps are copied for each walk, dressed surfaces once a session.

var _own := {}
var _shared_of := {}
var _wearers: Array[MeshInstance3D] = []

func _init(ship: Node3D, rooms: Array[MeshInstance3D]) -> void:
	var tiles := {}
	for mesh in rooms:
		for i in mesh.mesh.get_surface_count():
			var shared := mesh.get_active_material(i) as BaseMaterial3D
			if shared == null or _own.has(shared):
				continue
			if shared.emission_enabled:
				_own[shared] = shared.duplicate()
			elif WfInteriorLook.takes_a_surface(shared):
				if not WfSession.walk_materials.has(shared):
					var dressed := shared.duplicate() as BaseMaterial3D
					WfInteriorLook.dress(dressed, tiles)
					WfSession.walk_materials[shared] = dressed
				_own[shared] = WfSession.walk_materials[shared]
	for shared in _own:
		_shared_of[_own[shared]] = shared
	for mesh: MeshInstance3D in ship.find_children("*", "MeshInstance3D", true, false):
		if mesh.mesh != null and range(mesh.mesh.get_surface_count()).any(func(i): return _own.has(mesh.get_active_material(i))):
			_wearers.append(mesh)
	put_on()

func put_on() -> void:
	for mesh in _wearers:
		for i in mesh.mesh.get_surface_count():
			var own: Material = _own.get(mesh.get_active_material(i))
			if own != null:
				mesh.set_surface_override_material(i, own)

func take_off() -> void:
	for mesh in _wearers:
		for i in mesh.mesh.get_surface_count():
			var shared: Material = _shared_of.get(mesh.get_surface_override_material(i))
			if shared != null:
				mesh.set_surface_override_material(i, null if mesh.mesh.surface_get_material(i) == shared else shared)
