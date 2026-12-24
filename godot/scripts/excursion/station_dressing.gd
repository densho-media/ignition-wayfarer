class_name WfStationDressing
extends RefCounted
## Issue 60: the boarding node as a film set: light rings, frame ribs, the way painted on the wall and a rack with three EVA suits.
## Display only and outside the walked line along the node's axis: the station is no part of the ship's model.

const OVERHEAD_DEG := 195.0
const RACK_DEG := [105.0, 285.0]
const SUIT_WHITE := Color(0.86, 0.86, 0.83)
const SUIT_DARK := Color(0.13, 0.14, 0.16)
const HARNESS := Color(0.90, 0.38, 0.07)
const LIGHT := Color(1.0, 0.95, 0.88)

var host: WfExcursion
var centre: Vector3
var along: Vector3
var side_u: Vector3
var side_v: Vector3
var radius_m: float
var span: Array

static func build(p_host: WfExcursion, boarding: Dictionary) -> void:
	var d := WfStationDressing.new()
	d.host = p_host
	d.centre = WfLine.g(boarding["axis"]["origin_m"])
	d.along = WfLine.g(boarding["axis"]["radial"]).normalized()
	d.side_u = Vector3.RIGHT
	d.side_v = WfLine.g(boarding["axis"]["tangent"]).normalized()
	d.radius_m = boarding["station"]["node_clear_radius_m"]
	d.span = boarding["station"]["node_a_m"]
	d._ribs_and_lights()
	d._way_marks()
	for deg in RACK_DEG:
		d._suit_rack(deg)

func _outward(deg: float) -> Vector3:
	return side_u * cos(deg_to_rad(deg)) + side_v * sin(deg_to_rad(deg))

func _at(a_m: float, deg: float, r_m: float) -> Vector3:
	return centre + along * a_m + _outward(deg) * r_m

## x along the node, y toward its axis, z across.
func _wall_basis(deg: float) -> Basis:
	var inward := -_outward(deg)
	return Basis(along, inward, along.cross(inward))

func _part(mesh: Mesh, material: Material, at: Transform3D) -> void:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.material_override = material
	m.transform = at
	host.station_root.add_child(m)

func _ring(a_m: float, r_m: float, thick_m: float, material: Material) -> void:
	var t := TorusMesh.new()
	t.inner_radius = r_m - thick_m
	t.outer_radius = r_m
	t.rings = 48
	t.ring_segments = 8
	_part(t, material, Transform3D(Basis(side_u, along, side_u.cross(along)), centre + along * a_m))

func _ribs_and_lights() -> void:
	var rib := host._mat(Color(0.30, 0.32, 0.35))
	var glow := host._mat(LIGHT, 5.0)
	var a0 := float(span[0])
	var a1 := float(span[1])
	for f in [0.02, 0.34, 0.66, 0.98]:
		_ring(lerpf(a0, a1, f), radius_m + 0.01, 0.07, rib)
	for f in [0.18, 0.82]:
		_ring(lerpf(a0, a1, f), radius_m - 0.01, 0.035, glow)
		for deg in [OVERHEAD_DEG, OVERHEAD_DEG + 180.0]:
			var l := OmniLight3D.new()
			l.light_color = LIGHT
			l.light_energy = 0.55
			l.omni_range = 3.6
			l.position = _at(lerpf(a0, a1, f), deg, radius_m * 0.6)
			host.station_root.add_child(l)
	_ring(a0 + 0.03, 0.94, 0.10, host._mat(HARNESS, 0.6))

func _way_marks() -> void:
	var a0 := float(span[0])
	for side in [-1.0, 1.0]:
		var deg: float = OVERHEAD_DEG + side * 42.0
		for k in 3:
			var arrow := PrismMesh.new()
			arrow.size = Vector3(0.22, 0.16, 0.006)
			var b := _wall_basis(deg)
			_part(arrow, host._mat(HARNESS, 0.4), Transform3D(Basis(b.z, -b.x, b.y), _at(a0 + 0.45 + k * 0.24, deg, radius_m - 0.03)))
	_lettering("WAYFARER", 0.0042, _at(a0 + 0.03, OVERHEAD_DEG, 1.27), Basis(-along.cross(_outward(OVERHEAD_DEG)), _outward(OVERHEAD_DEG), along))

func _lettering(text: String, pixel_m: float, at: Vector3, basis: Basis) -> void:
	var label := Label3D.new()
	label.name = "Painted_" + text.to_pascal_case()
	label.text = text
	label.font_size = 64
	label.pixel_size = pixel_m
	label.outline_size = 0
	label.modulate = SUIT_DARK
	label.transform = Transform3D(basis.orthonormalized(), at + along * 0.01)
	label.set_meta("painted", true)
	host.station_root.add_child(label)

func _suit_rack(deg: float) -> void:
	var b := _wall_basis(deg)
	if b.z.dot(_outward(OVERHEAD_DEG)) < 0.0:
		b = Basis(-b.x, b.y, -b.z)
	var a_mid := (float(span[0]) + float(span[1])) * 0.5
	var back := BoxMesh.new()
	back.size = Vector3(1.9, 0.03, 1.25)
	_part(back, host._mat(Color(0.24, 0.26, 0.29)), Transform3D(b, _at(a_mid, deg, radius_m - 0.13)))
	for k in 3:
		_suit(b, _at(a_mid + (k - 1) * 0.62, deg, radius_m - 0.30))

## One hard-shell suit held in the rack, head toward the overhead: visitors know it by helmet, backpack and harness.
func _suit(b: Basis, at: Vector3) -> void:
	var white := host._mat(SUIT_WHITE)
	var dark := host._mat(SUIT_DARK)
	var harness := host._mat(HARNESS)
	var visor := host._mat(Color(0.75, 0.52, 0.18))
	visor.metallic = 0.9
	visor.roughness = 0.15
	var head := b.z
	_capsule(at + head * 0.14, head, 0.17, 0.50, white, b)
	_capsule(at - head * 0.12, head, 0.155, 0.34, dark, b)
	for s in [-1.0, 1.0]:
		_capsule(at + b.x * s * 0.20 + head * 0.08, head, 0.062, 0.52, white, b)
		_capsule(at + b.x * s * 0.20 - head * 0.20, head, 0.066, 0.14, dark, b)
		_capsule(at + b.x * s * 0.085 - head * 0.38, head, 0.078, 0.42, white, b)
		_box(at + b.x * s * 0.085 - head * 0.57 + b.y * 0.03, Vector3(0.11, 0.20, 0.09), b, dark)
		_box(at + b.x * s * 0.085 + head * 0.16 + b.y * 0.165, Vector3(0.035, 0.012, 0.34), b, harness)
	_box(at + b.y * 0.17 + head * 0.06, Vector3(0.20, 0.05, 0.12), b, dark)
	_box(at - head * 0.08 + b.y * 0.158, Vector3(0.30, 0.02, 0.045), b, harness)
	_sphere(at + head * 0.46, 0.145, white)
	_sphere(at + head * 0.47 + b.y * 0.045, 0.122, visor)

func _capsule(at: Vector3, axis: Vector3, r_m: float, length_m: float, material: Material, b: Basis) -> void:
	var c := CapsuleMesh.new()
	c.radius = r_m
	c.height = maxf(length_m, 2.0 * r_m)
	c.radial_segments = 16
	c.rings = 4
	_part(c, material, Transform3D(Basis(b.x, axis, b.x.cross(axis)), at))

func _box(at: Vector3, size: Vector3, b: Basis, material: Material) -> void:
	var m := BoxMesh.new()
	m.size = size
	_part(m, material, Transform3D(b, at))

func _sphere(at: Vector3, r_m: float, material: Material) -> void:
	var m := SphereMesh.new()
	m.radius = r_m
	m.height = 2.0 * r_m
	m.radial_segments = 20
	m.rings = 10
	_part(m, material, Transform3D(Basis.IDENTITY, at))
