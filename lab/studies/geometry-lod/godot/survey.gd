extends SceneTree
## #126: per mesh node of an imported ship scene: export ID, global AABB, LOD0 triangles and vertices, the importer's LOD chain (levels
## and their index counts), whether the vertex attributes are stored compressed, and the bytes of vertex, LOD0 index and LOD index data.
##   godot --headless --path <project> --script res://survey.gd -- <scene> <out.json>

func _init() -> void:
	var a := OS.get_cmdline_user_args()
	var root := (load(a[0]) as PackedScene).instantiate() as Node3D
	var meshes: Array = []
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null:
			continue
		var rec := {"node": str(mi.name), "mesh": mi.mesh.resource_name, "aabb": _aabb(mi), "tris": 0, "verts": 0, "lod_levels": 0, "lod_tris": [],
			"compressed": true, "vertex_bytes": 0, "index_bytes": 0, "lod_index_bytes": 0}
		for s in mi.mesh.get_surface_count():
			var surf: Dictionary = RenderingServer.mesh_get_surface(mi.mesh.get_rid(), s)
			var ic := int(surf.get("index_count", 0))
			rec.tris += ic / 3
			rec.verts += int(surf.get("vertex_count", 0))
			rec.vertex_bytes += (surf.get("vertex_data", PackedByteArray()) as PackedByteArray).size() \
				+ (surf.get("attribute_data", PackedByteArray()) as PackedByteArray).size()
			rec.index_bytes += (surf.get("index_data", PackedByteArray()) as PackedByteArray).size()
			if (int(surf.get("format", 0)) & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES) == 0:
				rec.compressed = false
			var lods: Array = surf.get("lods", [])
			rec.lod_levels = maxi(rec.lod_levels, lods.size())
			var stride := 2 if ic > 0 and (surf.get("index_data", PackedByteArray()) as PackedByteArray).size() == ic * 2 else 4
			for i in lods.size():
				var ib: PackedByteArray = lods[i].get("index_data", PackedByteArray())
				rec.lod_index_bytes += ib.size()
				while rec.lod_tris.size() <= i:
					rec.lod_tris.append(0)
				rec.lod_tris[i] += ib.size() / stride / 3
		meshes.append(rec)
	var f := FileAccess.open(a[1], FileAccess.WRITE)
	f.store_string(JSON.stringify({"scene": a[0], "meshes": meshes}))
	f.close()
	root.free()
	quit(0)

func _aabb(mi: MeshInstance3D) -> Array:
	var t := mi.transform
	var p := mi.get_parent()
	while p is Node3D:
		t = (p as Node3D).transform * t
		p = p.get_parent()
	var b: AABB = t * mi.mesh.get_aabb()
	return [b.position.x, b.position.y, b.position.z, b.size.x, b.size.y, b.size.z]
