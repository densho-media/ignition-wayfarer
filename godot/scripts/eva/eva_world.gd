class_name WfEvaWorld
extends Node3D
## The EVA world of EVA Operations (EVA-OPS-001): colliders, holds, hazards and the equipment station, built from the package only
## (forward_shield.py and eva_route.py shared formulas, rig proxies), never from the visual mesh. Godot axes: ship axis +X, a point at
## radius r and angle phi about it is (x, r cos phi, r sin phi). Everything here is static in the ship frame.

const LAYER_WORLD := 1
const SEG := 64
const NUMBERS_SEEN_FROM_M := 11.0
const NUMBERS_FILL_THE_VIEW_WITHIN_M := 1.2
const TANK_LETTERS := Color(0.09, 0.10, 0.12)
const TANK_LETTER_M := 2.2
const TANK_LETTER_LIFT_M := 0.12         # the flat letters clear the round skin
const TANK_NAMES_AT := [0.22, 0.72]      # along the tank
const TANK_NAME_SIDES_DEG := [0.0, 75.0, -75.0]
const FIXTURES := ["brow_fixture", "work_fixture"]

var pkg: Dictionary
var face_prof: Array = []           # [r, x_face, x_skin_aft]
var holds: Array = []               # {id, p: Vector3, kind, label}
var exit_hold := {}                # the rail anchor just forward of the hatch's frame: where every spacewalk starts and ends
var hazards: Array = []
var station := {}                   # rack: p, cartridges left; socket p
var hatch := Vector3.ZERO
var rail_up := Vector3.UP
var shield_r := 45.0
var _mat_rail: StandardMaterial3D
var _mat_hold: StandardMaterial3D
var show_surfaces := false          # no ship GLB in the package: draw the colliders themselves (grey proxies) so there is something to see
var _mat_proxy: StandardMaterial3D
var _rails: Array[MeshInstance3D] = []
var _marks: Array[Node3D] = []        # what is drawn at the holds
var revolved := {}                 # the hull and Bow Shield surfaces built here, name -> triangles (the exterior map draws them)

func build(p: Dictionary) -> void:
	pkg = p
	_name_tanks(pkg.get("tank_names", []))
	var sh: Dictionary = pkg["ship"]
	var s: Dictionary = sh["shield"]
	var rt: Dictionary = sh["route"]
	face_prof = s["face_profile_r_xface_xskinaft"]
	shield_r = float(s["radius_m"])
	_mat_rail = _mat(Color(0.95, 0.78, 0.15))
	_mat_hold = _mat(Color(1.0, 0.85, 0.2))
	# ---- the hull collar (eva_route.collider: radius samples of the shared hull formulas) and the hub up to the Brow skin
	var col: Dictionary = rt["collider"]
	var prof: Array = []
	for smp in col["samples"]:
		prof.append(Vector2(float(smp[0]), float(smp[1])))
	var hub_x0: float = prof[prof.size() - 1].x
	prof.append(Vector2(hub_x0 + 0.001, float(s["hub_r"])))
	prof.append(Vector2(float(face_prof[0][2]), float(s["hub_r"])))
	_static("HULL_COLLAR", _lathe_x(prof, false))
	# ---- the Brow: front (ram) face, aft skin face, rim band
	var front: Array = []
	var aft: Array = []
	for row in face_prof:
		front.append(Vector2(float(row[1]), float(row[0])))
		aft.append(Vector2(float(row[2]), float(row[0])))
	_static("BROW_FRONT", _disc_x(front))
	_static("BROW_AFT", _disc_x(aft))
	var last: Array = face_prof[face_prof.size() - 1]
	_static("BROW_RIM", _lathe_x([Vector2(float(last[2]), shield_r), Vector2(float(last[1]), shield_r)], false))
	# ---- truss members behind the skin (capsules on the member centre lines)
	var tr := StaticBody3D.new()
	tr.name = "BROW_TRUSS"
	tr.collision_layer = LAYER_WORLD
	tr.collision_mask = 0
	var mr := float(s["truss_member_radius_m"])
	for sg in s["truss_segments"]:
		var a := WfEvaPkg.v(sg[0])
		var b := WfEvaPkg.v(sg[1])
		var L := a.distance_to(b)
		if L < 0.05:
			continue
		var cs := CollisionShape3D.new()
		var cap := CapsuleShape3D.new()
		cap.radius = mr
		cap.height = L + 2.0 * mr
		cs.shape = cap
		var y := (b - a) / L
		var x := y.cross(Vector3.RIGHT if absf(y.x) < 0.9 else Vector3.UP).normalized()
		cs.transform = Transform3D(Basis(x, y, x.cross(y)), (a + b) * 0.5)
		tr.add_child(cs)
		if show_surfaces:
			var mi := MeshInstance3D.new()
			var cm := CylinderMesh.new()
			cm.top_radius = mr
			cm.bottom_radius = mr
			cm.height = L
			cm.radial_segments = 6
			cm.rings = 1
			mi.mesh = cm
			mi.material_override = _proxy_mat()
			mi.transform = cs.transform
			tr.add_child(mi)
	add_child(tr)
	_ship_solids(sh["solids"])
	# ---- the stowed Dust Lances (keep-out, but solid)
	var L_: Dictionary = s["lance"]
	var lance_faces := PackedVector3Array()
	for yz in L_["axes_yz"]:
		var axis := Vector3(0, float(yz[1]), -float(yz[0]))
		for point in _lathe_x([Vector2(float(L_["x0"]), float(L_["r0"])), Vector2(float(L_["x1"]), float(L_["r1"]))], true):
			lance_faces.append(point + axis)
	_static("DUST_LANCE", lance_faces)
	# ---- the airlock fitting and the route rail with its anchors
	hatch = WfEvaPkg.v(rt["hatch"])
	rail_up = WfEvaPkg.v(rt["rail_up"]).normalized()
	var fit: Dictionary = col["fitting"]
	var fs := CylinderShape3D.new()
	fs.radius = float(fit["radius_m"])
	fs.height = float(fit["r_outer"]) - float(fit["r_inner"])
	var fb := StaticBody3D.new()
	fb.name = "AIRLOCK_EVA_FITTING"
	fb.collision_layer = LAYER_WORLD
	fb.collision_mask = 0
	var fc := CollisionShape3D.new()
	fc.shape = fs
	var c := Vector3(float(fit["x"]), 0, 0) + rail_up * (float(fit["r_inner"]) + float(fit["r_outer"])) * 0.5
	fc.transform = Transform3D(_basis_y(rail_up), c)
	fb.add_child(fc)
	if show_surfaces:
		var fm := MeshInstance3D.new()
		var cy := CylinderMesh.new()
		cy.top_radius = fs.radius
		cy.bottom_radius = fs.radius
		cy.height = fs.height
		fm.mesh = cy
		fm.material_override = _mat(Color(0.55, 0.5, 0.35))
		fm.transform = fc.transform
		fb.add_child(fm)
	add_child(fb)
	var rr := float(rt["rail_radius_m"])
	for run in rt["runs"]:
		var ab: Array = rt["runs"][run]
		_rail(Vector3(float(ab[0]), 0, 0) + rail_up * rr, Vector3(float(ab[1]), 0, 0) + rail_up * rr)
	var along: Array = rt["anchors"].duplicate()
	along.sort_custom(func(a, b): return float(a["x"]) < float(b["x"]))
	for i in along.size():
		holds.append({"id": along[i]["id"], "p": WfEvaPkg.v(along[i]["p"]), "kind": "rail", "label": "yellow anchor %d" % (i + 1)})
		_anchor_number(WfEvaPkg.v(along[i]["p"]), i + 1)
	for k in rt["holds"]:
		holds.append({"id": "HOLD_" + String(k).to_upper(), "p": WfEvaPkg.v(rt["holds"][k]["p"]), "kind": "rail",
			"label": {"airlock": "EVA hatch handhold", "rail_mid": "Rail handhold (mid)", "aft_hold": "Aft rail handhold", "forward_hold": "Forward rail handhold"}.get(k, k)})
	for i in s["fixtures"].size():
		holds.append({"id": "BROW_FIX_%03d" % i, "p": WfEvaPkg.v(s["fixtures"][i]), "kind": "brow_fixture",
			"label": "Bow Shield panel fixture %d (aft face)" % i, "n": Vector3.LEFT})
	var site: Dictionary = pkg["work_site"]
	for i in site["fixtures"].size():
		holds.append({"id": "WORK_FIX_%02d" % i, "p": WfEvaPkg.v(site["fixtures"][i]["p"]), "n": WfEvaPkg.v(site["fixtures"][i]["n"]),
			"kind": "work_fixture", "label": "Work fixture %d on the tank beside the hatch" % (i + 1)})
	for h in holds:
		_marker(h["p"], {"brow_fixture": 0.05, "work_fixture": 0.1}.get(h["kind"], 0.07))
	exit_hold = hold_by_id(pkg["exit"]["hold"])
	# ---- the EVA equipment station beside the hatch: cartridge rack and drone service socket
	var st: Dictionary = pkg["station"]
	var off := WfEvaPkg.v(st["offset_from_hatch_m"])
	var around := Vector3.RIGHT.cross(rail_up).normalized()
	var rack := hatch + Vector3.RIGHT * off.x + around * off.y + rail_up * off.z
	station = {"rack": rack, "cartridges": int(st["cartridges"]), "socket": rack + Vector3.RIGHT * 0.9 + rail_up * 0.1, "out": rail_up}
	var rb := StaticBody3D.new()
	rb.name = "EVA_STATION_RACK"
	rb.collision_layer = LAYER_WORLD
	rb.collision_mask = 0
	var rcs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.8, 0.12, 0.5)
	rcs.shape = box
	rcs.transform = Transform3D(_basis_y(rail_up), rack - rail_up * 0.25)
	rb.add_child(rcs)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = box.size
	mi.mesh = bm
	mi.material_override = _mat(Color(0.25, 0.3, 0.38))
	mi.transform = rcs.transform
	rb.add_child(mi)
	_legs(rb, rcs.transform, box.size, col["samples"])
	add_child(rb)
	holds.append({"id": "STATION_RACK", "p": rack + rail_up * 0.05, "kind": "station", "label": "EVA equipment station"})
	hazards = _ready_hazards(pkg["hazards"])
	if pkg.has("mag_boots"):
		_walkway(pkg["mag_boots"])

## The rack stands on four legs on the hull, whose radius the route's collider samples give.
func _legs(rack: Node3D, top: Transform3D, size: Vector3, samples: Array) -> void:
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			var foot := top * Vector3(sx * (size.x * 0.5 - 0.05), 0.0, sz * (size.z * 0.5 - 0.05))
			var down := radius_of(foot) - _hull_radius(samples, foot.x)
			if down <= 0.0:
				continue
			var leg := MeshInstance3D.new()
			var tube := CylinderMesh.new()
			tube.top_radius = 0.025
			tube.bottom_radius = 0.025
			tube.height = down
			leg.mesh = tube
			leg.material_override = _mat(Color(0.25, 0.3, 0.38))
			var out := Vector3(0, foot.y, foot.z).normalized()
			leg.transform = Transform3D(_basis_y(out), foot - out * down * 0.5)
			rack.add_child(leg)

static func _hull_radius(samples: Array, x: float) -> float:
	for i in range(1, samples.size()):
		if x <= float(samples[i][0]):
			var a: Array = samples[i - 1]
			var b: Array = samples[i]
			return lerpf(float(a[1]), float(b[1]), clampf((x - float(a[0])) / maxf(float(b[0]) - float(a[0]), 1e-6), 0.0, 1.0))
	return float(samples[-1][1])

func _ship_solids(solids: Dictionary) -> void:
	for part in WfEvaSolids.parts(solids):
		var b := WfEvaSolids.body(solids, part, LAYER_WORLD)
		if show_surfaces:
			var mi := MeshInstance3D.new()
			mi.mesh = WfEvaSolids.mesh(WfEvaSolids.faces(solids, part))
			mi.material_override = _proxy_mat()
			b.add_child(mi)
		add_child(b)

## LOCO-002: the magnetic-boot walkway (PROTOTYPE training plate on the hull collar; data/eva_ops.toml [mag_boots]). For a point:
## on (inside the plate's x and angle range), n (the plate's outward normal there) and gap (radial distance above the plate face, m).
func mag_surface(p: Vector3) -> Dictionary:
	var m: Dictionary = pkg.get("mag_boots", {})
	if m.is_empty():
		return {"on": false, "n": Vector3.UP, "gap": INF}
	var r := radius_of(p)
	var n := Vector3(0, p.y, p.z) / maxf(r, 1e-6)
	var phi := atan2(p.z, p.y)
	var on := p.x >= float(m["walkway_x_m"][0]) and p.x <= float(m["walkway_x_m"][1]) and phi >= float(m["walkway_phi_rad"][0]) \
		and phi <= float(m["walkway_phi_rad"][1])
	return {"on": on, "n": n, "gap": r - float(m["surface_r_m"]) - float(m["walkway_thickness_m"])}

## A point on the walkway face at x and angle phi, raised by `lift` (m).
func walkway_point(m: Dictionary, x: float, phi: float, lift := 0.0) -> Vector3:
	var r := float(m["surface_r_m"]) + float(m["walkway_thickness_m"]) + lift
	return Vector3(x, r * cos(phi), r * sin(phi))

func _walkway(m: Dictionary) -> void:
	var x0 := float(m["walkway_x_m"][0])
	var x1 := float(m["walkway_x_m"][1])
	var p0 := float(m["walkway_phi_rad"][0])
	var p1 := float(m["walkway_phi_rad"][1])
	var plate := _mat(Color(0.30, 0.32, 0.34))
	plate.metallic = 0.6
	plate.roughness = 0.55
	plate.emission_enabled = false
	plate.cull_mode = BaseMaterial3D.CULL_DISABLED
	var edge := _mat(Color(0.95, 0.72, 0.08))
	edge.cull_mode = BaseMaterial3D.CULL_DISABLED
	var root := Node3D.new()
	root.name = "MAG_WALKWAY"
	add_child(root)
	var band := 0.05 / float(m["surface_r_m"])          # 50 mm yellow edge band (angle)
	root.add_child(_strip(m, x0, x1, p0 + band, p1 - band, 0.0, plate))
	root.add_child(_strip(m, x0, x1, p0, p0 + band, 0.0005, edge))
	root.add_child(_strip(m, x0, x1, p1 - band, p1, 0.0005, edge))
	root.add_child(_strip(m, x0, x0 + 0.05, p0, p1, 0.0005, edge))
	root.add_child(_strip(m, x1 - 0.05, x1, p0, p1, 0.0005, edge))
	var tag := Label3D.new()
	tag.text = "MAGNETIC WALKWAY"
	tag.font_size = 48
	tag.pixel_size = 0.004
	tag.modulate = Color(0.95, 0.75, 0.15)
	var mid := (p0 + p1) * 0.5
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.position = walkway_point(m, x0 + 0.3, mid, 0.25)
	root.add_child(tag)

func _name_tanks(tanks: Array) -> void:
	var paint := SurfaceTool.new()
	paint.begin(Mesh.PRIMITIVE_TRIANGLES)
	for tank in tanks:
		var a := WfEvaPkg.v(tank["a"])
		var b := WfEvaPkg.v(tank["b"])
		var letters := TextMesh.new()
		letters.text = str(tank["name"])
		letters.font_size = 32
		letters.pixel_size = TANK_LETTER_M / 32.0
		letters.depth = 0.0
		letters.curve_step = 4.0
		var along := (b - a).normalized()
		for side in TANK_NAME_SIDES_DEG:
			var out := WfEvaPkg.v(tank["outward"]).rotated(along, deg_to_rad(side))
			for share in TANK_NAMES_AT:
				var skin := a.lerp(b, share) + out * (float(tank["radius_m"]) + TANK_LETTER_LIFT_M)
				paint.append_from(letters, 0, Transform3D(Basis(along, out.cross(along), out), skin))
	var names := MeshInstance3D.new()
	names.name = "TankNames"
	names.mesh = paint.commit()
	names.material_override = _mat(TANK_LETTERS)
	names.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(names)

func _strip(m: Dictionary, x0: float, x1: float, p0: float, p1: float, lift: float, mat: Material) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := maxi(2, int(ceil((p1 - p0) / 0.02)))
	for i in n:
		var a := lerpf(p0, p1, float(i) / n)
		var b := lerpf(p0, p1, float(i + 1) / n)
		var q := [walkway_point(m, x0, a, lift), walkway_point(m, x1, a, lift), walkway_point(m, x1, b, lift), walkway_point(m, x0, b, lift)]
		for k in [0, 1, 2, 0, 2, 3]:
			var v: Vector3 = q[k]
			st.set_normal(Vector3(0, v.y, v.z).normalized())
			st.add_vertex(v)
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = mat
	return mi

## X of the Brow's ram face at radius r (linear between profile rows).
func face_x(r: float) -> float:
	for i in range(1, face_prof.size()):
		var r0 := float(face_prof[i - 1][0])
		var r1 := float(face_prof[i][0])
		if r <= r1:
			var t := (r - r0) / maxf(r1 - r0, 1e-6)
			return lerpf(float(face_prof[i - 1][1]), float(face_prof[i][1]), clampf(t, 0.0, 1.0))
	return float(face_prof[face_prof.size() - 1][1])

func radius_of(p: Vector3) -> float:
	return Vector2(p.y, p.z).length()

## The hazard a point is in or near (within `margin`), or {}: {id, label, inside, distance}.
func hazard_at(p: Vector3, margin: float, operational: bool) -> Dictionary:
	var best := {}
	for h in hazards:
		var d := _hz_dist(h, p, operational)
		if d <= margin and (best.is_empty() or d < float(best["distance"])):
			best = {"id": h["id"], "label": h["label"], "inside": d <= 0.0, "distance": d}
	return best

const MARKED_WITHIN_M := 0.3

## The way out of the hatch: the solid fitting goes, and the rail begins where the airlock's own rail joins it.
func open_the_hatch_way(from_x: float) -> void:
	get_node("AIRLOCK_EVA_FITTING").free()
	var goes := holds.filter(func(h): return h["kind"] == "rail" and (h["p"] as Vector3).x < from_x)
	holds = holds.filter(func(h): return h not in goes)
	for mark in _marks:
		if goes.any(func(h): return mark.position.distance_to(h["p"]) < MARKED_WITHIN_M):
			mark.visible = false
	var ends: Array = pkg["ship"]["route"]["runs"].values().map(func(run): return float(run[1]))
	for rail in _rails:
		rail.visible = false
	var rail_r := rail_up * float(pkg["ship"]["route"]["rail_radius_m"])
	_rail(Vector3.RIGHT * from_x + rail_r, Vector3.RIGHT * float(ends.max()) + rail_r)

func _hz_dist(h: Dictionary, p: Vector3, operational: bool) -> float:
	match h["kind"]:
		"box":
			var from_centre: Vector3 = p - h["centre"]
			var in_box: Vector3 = (h["to_box"] * from_centre).abs()
			var half: PackedFloat64Array = h["half"]
			return maxf(in_box.x - half[0], maxf(in_box.y - half[1], in_box.z - half[2]))
		"annulus":
			var r := radius_of(p)
			return maxf(maxf(h["x0"] - p.x, p.x - h["x1"]), maxf(h["r_in"] - r, r - h["r_out"]))
		"sphere":
			return p.distance_to(h["centre"]) - h["r"]
		"cylinder_x":
			return maxf(maxf(h["x0"] - p.x, p.x - h["x1"]), radius_of(p) - h["r"])
		"ahead_of_face":
			if not operational:
				return INF            # training simulation: the ram face is open to practice
			var r2 := radius_of(p)
			return maxf(face_x(r2) - p.x, r2 - shield_r - 2.0)
		"behind_x":
			return p.x - h["x"]
	return INF

## The package's hazards with their vectors ready, so a distance needs no parsing.
static func _ready_hazards(listed: Array) -> Array:
	return listed.map(func(h: Dictionary) -> Dictionary:
		var ready := h.duplicate()
		if h.has("centre"):
			ready["centre"] = WfEvaPkg.v(h["centre"])
		if h["kind"] == "box":
			ready["to_box"] = Basis(WfEvaPkg.v(h["axis"]), WfEvaPkg.v(h["side"]), WfEvaPkg.v(h["up"])).transposed()
			ready["half"] = PackedFloat64Array(h["size"].map(func(across): return float(across) * 0.5))
		return ready)

## The nearest hold within `reach` of p, or {}.
func hold_by_id(id: String) -> Dictionary:
	for h in holds:
		if h["id"] == id:
			return h
	return {}

func hold_near(p: Vector3, reach: float) -> Dictionary:
	var best := {}
	var bd := reach
	for h in holds:
		var d := p.distance_to(h["p"])
		if d <= bd:
			bd = d
			best = h
	return best

# ---------------------------------------------------------------------------------------------------------------------------- meshes
func _static(nm: String, faces: PackedVector3Array) -> void:
	var b := StaticBody3D.new()
	b.name = nm
	revolved[nm] = faces
	b.collision_layer = LAYER_WORLD
	b.collision_mask = 0
	var cs := CollisionShape3D.new()
	var sh := ConcavePolygonShape3D.new()
	sh.backface_collision = true
	sh.set_faces(faces)
	cs.shape = sh
	b.add_child(cs)
	if show_surfaces:
		var am := ArrayMesh.new()
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = faces
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		var mi := MeshInstance3D.new()
		mi.mesh = am
		mi.material_override = _proxy_mat()
		b.add_child(mi)
	add_child(b)

func _proxy_mat() -> StandardMaterial3D:
	if _mat_proxy == null:
		_mat_proxy = StandardMaterial3D.new()
		_mat_proxy.albedo_color = Color(0.42, 0.44, 0.47)
		_mat_proxy.cull_mode = BaseMaterial3D.CULL_DISABLED
		_mat_proxy.roughness = 0.8
	return _mat_proxy

## Surface of revolution about +X through profile points (x, r).
func _lathe_x(prof: Array, cap_end: bool) -> PackedVector3Array:
	var f := PackedVector3Array()
	for i in range(1, prof.size()):
		var a: Vector2 = prof[i - 1]
		var b: Vector2 = prof[i]
		for k in SEG:
			var p0 := TAU * k / SEG
			var p1 := TAU * (k + 1) / SEG
			var A0 := Vector3(a.x, a.y * cos(p0), a.y * sin(p0))
			var A1 := Vector3(a.x, a.y * cos(p1), a.y * sin(p1))
			var B0 := Vector3(b.x, b.y * cos(p0), b.y * sin(p0))
			var B1 := Vector3(b.x, b.y * cos(p1), b.y * sin(p1))
			f.append_array([A0, B0, B1, A0, B1, A1])
	if cap_end:
		var e: Vector2 = prof[prof.size() - 1]
		for k in SEG:
			var p0 := TAU * k / SEG
			var p1 := TAU * (k + 1) / SEG
			f.append_array([Vector3(e.x, 0, 0), Vector3(e.x, e.y * cos(p0), e.y * sin(p0)), Vector3(e.x, e.y * cos(p1), e.y * sin(p1))])
	return f

## A face made of rings (x, r) from the centre outward: the Brow's conical faces.
func _disc_x(rings: Array) -> PackedVector3Array:
	var f := PackedVector3Array()
	var c: Vector2 = rings[0]
	for k in SEG:
		var p0 := TAU * k / SEG
		var p1 := TAU * (k + 1) / SEG
		var b: Vector2 = rings[1]
		f.append_array([Vector3(c.x, 0, 0), Vector3(b.x, b.y * cos(p0), b.y * sin(p0)), Vector3(b.x, b.y * cos(p1), b.y * sin(p1))])
	f.append_array(_lathe_x(rings.slice(1), false))
	return f

func _basis_y(up: Vector3) -> Basis:
	var y := up.normalized()
	var x := Vector3.RIGHT if absf(y.x) < 0.9 else Vector3.FORWARD
	x = (x - y * x.dot(y)).normalized()
	return Basis(x, y, x.cross(y))

func _rail(a: Vector3, b: Vector3) -> void:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.02
	cm.bottom_radius = 0.02
	cm.height = a.distance_to(b)
	mi.mesh = cm
	mi.material_override = _mat_rail
	var y := (b - a).normalized()
	var x := y.cross(Vector3.UP if absf(y.y) < 0.9 else Vector3.RIGHT).normalized()
	mi.transform = Transform3D(Basis(x, y, x.cross(y)), (a + b) * 0.5)
	add_child(mi)
	_rails.append(mi)

func _anchor_number(p: Vector3, number: int) -> void:
	var tag := Label3D.new()
	tag.text = str(number)
	tag.font_size = 40
	tag.outline_size = 10
	tag.pixel_size = 0.004
	tag.modulate = Color(1.0, 0.85, 0.3)
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.visibility_range_begin = NUMBERS_FILL_THE_VIEW_WITHIN_M
	tag.visibility_range_end = NUMBERS_SEEN_FROM_M
	tag.position = p + rail_up * 0.24
	add_child(tag)
	_marks.append(tag)

func _marker(p: Vector3, r: float) -> void:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = r
	sm.height = 2 * r
	sm.radial_segments = 8
	sm.rings = 4
	mi.mesh = sm
	mi.material_override = _mat_hold
	mi.position = p
	add_child(mi)
	_marks.append(mi)

func _mat(c: Color) -> StandardMaterial3D:
	var m := WfShipPaint.matt(c)
	m.emission_enabled = true
	m.emission = c * 0.4
	return m
