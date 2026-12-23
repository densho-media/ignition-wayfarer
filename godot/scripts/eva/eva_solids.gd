class_name WfEvaSolids
extends RefCounted
## The whole ship as simple solids (package ship.solids: tubes, discs and boxes from the shared formulas, never the visual mesh): contact
## shapes for the flight round the ship, and the same solids as plain triangles for the exterior map and for a build without the ship model.

const TUBE_SIDES := 6
const DISC_SEGMENTS := 48

static func _numbers(row: String) -> PackedFloat64Array:
	return row.split_floats(" ")

static func _along(axis: Vector3) -> Basis:
	var y := axis.normalized()
	var x := y.cross(Vector3.RIGHT if absf(y.x) < 0.9 else Vector3.UP).normalized()
	return Basis(x, y, x.cross(y))

static func _box_transform(box: Dictionary) -> Transform3D:
	var a: Array = box["axes"]
	return Transform3D(Basis(WfEvaPkg.v(a[0]), WfEvaPkg.v(a[1]), WfEvaPkg.v(a[2])), WfEvaPkg.v(box["centre"]))

static func parts(solids: Dictionary) -> Array:
	var out: Array = solids["tubes"].keys()
	for kind in ["discs", "boxes"]:
		for s in solids[kind]:
			if s["part"] not in out:
				out.append(s["part"])
	return out

# ---- contact ---------------------------------------------------------------------------------------------------------------------------------

static func body(solids: Dictionary, part: String, layer: int) -> StaticBody3D:
	var b := StaticBody3D.new()
	b.name = "SHIP_" + part.to_upper()
	b.collision_layer = layer
	b.collision_mask = 0
	for kind in solids["tubes"].get(part, {}):
		for row in solids["tubes"][part][kind]:
			var n := _numbers(row)
			var p := Vector3(n[0], n[1], n[2])
			var q := Vector3(n[3], n[4], n[5])
			_add(b, _tube_shape(kind, p.distance_to(q), n[6]), Transform3D(_along(q - p), (p + q) * 0.5))
	for d in solids["discs"]:
		if d["part"] == part:
			var mesh := ConcavePolygonShape3D.new()
			mesh.backface_collision = true
			mesh.set_faces(disc_faces(d))
			_add(b, mesh, Transform3D.IDENTITY)
	for box in solids["boxes"]:
		if box["part"] == part:
			var shape := BoxShape3D.new()
			shape.size = WfEvaPkg.v(box["size"])
			_add(b, shape, _box_transform(box))
	return b

static func _tube_shape(kind: String, length: float, radius: float) -> Shape3D:
	if kind == "cylinder":
		var cylinder := CylinderShape3D.new()
		cylinder.radius = radius
		cylinder.height = length
		return cylinder
	var capsule := CapsuleShape3D.new()
	capsule.radius = radius
	capsule.height = length + 2.0 * radius
	return capsule

static func _add(b: StaticBody3D, shape: Shape3D, at: Transform3D) -> void:
	var owner := b.create_shape_owner(b)
	b.shape_owner_set_transform(owner, at)
	b.shape_owner_add_shape(owner, shape)

# ---- triangles -------------------------------------------------------------------------------------------------------------------------------

static func faces(solids: Dictionary, part: String, min_radius_m := 0.0) -> PackedVector3Array:
	var f := PackedVector3Array()
	for kind in solids["tubes"].get(part, {}):
		for row in solids["tubes"][part][kind]:
			var n := _numbers(row)
			if n[6] >= min_radius_m:
				_tube_faces(f, Vector3(n[0], n[1], n[2]), Vector3(n[3], n[4], n[5]), n[6], TUBE_SIDES if kind == "capsule" else TUBE_SIDES * 3)
	for d in solids["discs"]:
		if d["part"] == part:
			f.append_array(disc_faces(d))
	for box in solids["boxes"]:
		if box["part"] == part:
			_box_faces(f, _box_transform(box), WfEvaPkg.v(box["size"]) * 0.5)
	return f

static func mesh(triangles: PackedVector3Array) -> ArrayMesh:
	var normals := PackedVector3Array()
	normals.resize(triangles.size())
	for i in range(0, triangles.size(), 3):
		var n := (triangles[i + 2] - triangles[i]).cross(triangles[i + 1] - triangles[i]).normalized()
		for k in 3:
			normals[i + k] = n
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = triangles
	arrays[Mesh.ARRAY_NORMAL] = normals
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m

static func _tube_faces(f: PackedVector3Array, p: Vector3, q: Vector3, radius: float, sides: int) -> void:
	var b := _along(q - p)
	for k in sides:
		var u := (b.x * cos(TAU * k / sides) + b.z * sin(TAU * k / sides)) * radius
		var v := (b.x * cos(TAU * (k + 1) / sides) + b.z * sin(TAU * (k + 1) / sides)) * radius
		f.append_array([p + u, q + u, q + v, p + u, q + v, p + v, p, p + u, p + v, q, q + v, q + u])

static func disc_faces(d: Dictionary) -> PackedVector3Array:
	var x0 := float(d["x"][0])
	var x1 := float(d["x"][1])
	var r0 := float(d["r"][0])
	var r1 := float(d["r"][1])
	var section := [Vector2(x0, r0), Vector2(x0, r1), Vector2(x1, r1), Vector2(x1, r0)]
	var f := PackedVector3Array()
	for i in 4:
		var a: Vector2 = section[i]
		var b: Vector2 = section[(i + 1) % 4]
		for k in DISC_SEGMENTS:
			var u := Vector2.from_angle(TAU * k / DISC_SEGMENTS)
			var v := Vector2.from_angle(TAU * (k + 1) / DISC_SEGMENTS)
			var au := Vector3(a.x, a.y * u.x, a.y * u.y)
			var av := Vector3(a.x, a.y * v.x, a.y * v.y)
			var bu := Vector3(b.x, b.y * u.x, b.y * u.y)
			var bv := Vector3(b.x, b.y * v.x, b.y * v.y)
			f.append_array([au, bu, bv, au, bv, av])
	return f

static func _box_faces(f: PackedVector3Array, at: Transform3D, half: Vector3) -> void:
	for axis in 3:
		for side in [-1.0, 1.0]:
			var n := Vector3.ZERO
			n[axis] = side
			var u := Vector3.ZERO
			u[(axis + 1) % 3] = 1.0
			var v := n.cross(u)
			var c := [n + u + v, n - u + v, n - u - v, n + u - v].map(func(q): return at * (q * half))
			f.append_array([c[0], c[1], c[2], c[0], c[2], c[3]])
