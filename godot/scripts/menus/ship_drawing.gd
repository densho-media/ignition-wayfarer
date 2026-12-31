class_name WfShipDrawing
## Wayfarer from the side as one flat drawing, made from the package's solids (wf_eva_ops ship.solids, the same the exterior map uses), so a
## menu always shows the ship as it is built now. Metres along the ship and up; bow to the right, or up on an upright screen. Display only.

const THINNEST_M := 0.35
const DRAWN_FROM_RADIUS_M := 0.2
const SHIELD_LINE_M := 1.3
const SHADES := [[-1.0, 0.42], [-0.35, 1.2], [1.0, 0.34]]

static var _mesh: ArrayMesh = null
static var _reach_m := Rect2()
static var _spots := {}

static func is_known() -> bool:
	if _mesh == null:
		_make(WfEvaPkg.load_package())
	return _mesh.get_surface_count() > 0

static func reach_m() -> Rect2:
	return _reach_m if is_known() else Rect2(-190, -45, 380, 90)

## A named place on the ship, metres along and up.
static func spot_m(name: String) -> Vector2:
	return _spots.get(name, Vector2.ZERO) if is_known() else Vector2.ZERO

## From metres to the screen, the whole ship within an area.
static func fit(area: Rect2, upright: bool) -> Transform2D:
	var ship := reach_m()
	var room := Vector2(area.size.y, area.size.x) if upright else area.size
	var k := minf(room.x / ship.size.x, room.y / ship.size.y)
	var axes := Transform2D(Vector2(0, -k), Vector2(-k, 0), Vector2.ZERO) if upright else Transform2D(Vector2(k, 0), Vector2(0, -k), Vector2.ZERO)
	return axes.translated(area.get_center() - axes * ship.get_center())

static func put(on: CanvasItem, at: Transform2D, light := 1.0) -> void:
	if is_known():
		on.draw_mesh(_mesh, null, at, Color(light, light, light))

static func _make(pkg: Dictionary) -> void:
	_mesh = ArrayMesh.new()
	if pkg.is_empty():
		return
	var solids: Dictionary = pkg["ship"]["solids"]
	var shapes := []
	for tank in pkg["tank_names"]:
		var from := WfEvaPkg.v(tank["a"])
		var to := WfEvaPkg.v(tank["b"])
		shapes.append([maxf(from.z, to.z), WfShipColours.of_tank(tank), _band(Vector2(from.x, from.y), Vector2(to.x, to.y), float(tank["radius_m"]))])
	for part in solids["tubes"]:
		if part == "tank":
			continue
		for kind in solids["tubes"][part]:
			for row in solids["tubes"][part][kind]:
				var n: PackedFloat64Array = WfEvaSolids._numbers(row)
				if n[6] >= DRAWN_FROM_RADIUS_M:
					shapes.append([maxf(n[2], n[5]), WfShipColours.of(part), _band(Vector2(n[0], n[1]), Vector2(n[3], n[4]), maxf(n[6], THINNEST_M))])
	for disc in solids["discs"]:
		shapes.append([0.0, WfShipColours.of(disc["part"]), _band(Vector2(disc["x"][0], 0), Vector2(disc["x"][1], 0), float(disc["r"][1]))])
	for box in solids["boxes"]:
		shapes.append([float(box["centre"][2]), WfShipColours.of(box["part"]), _box(box)])
	shapes.sort_custom(func(a, b): return a[0] < b[0])
	var shield: Dictionary = pkg["ship"]["shield"]
	var stern := shapes.reduce(func(least, s): return minf(least, _least_x(s[2])), INF) as float
	shapes.push_front([0.0, WfShipColours.of("structure"), _band(Vector2(stern, 0), Vector2(shield["spine_end_x"], 0), float(shield["hub_r"]))])
	var made := SurfaceTool.new()
	made.begin(Mesh.PRIMITIVE_TRIANGLES)
	for shape in shapes:
		_add(made, shape[2], shape[1])
	_add_shield(made, shield)
	made.commit(_mesh)
	var box := _mesh.get_aabb()
	_reach_m = Rect2(box.position.x, box.position.y, box.size.x, box.size.y)
	_name_the_spots(pkg, solids)

static func _name_the_spots(pkg: Dictionary, solids: Dictionary) -> void:
	var rings: Array = solids["discs"].filter(func(disc): return disc["part"] == "ring")
	for i in rings.size():
		_spots[["ring_a", "ring_b"][i]] = Vector2((float(rings[i]["x"][0]) + float(rings[i]["x"][1])) * 0.5, float(rings[i]["r"][1]) * [0.8, -0.8][i])
	for box in solids["boxes"]:
		if str(box["id"]).begins_with("Radiator_Blade") and float(box["centre"][1]) <= _spots.get("blade", Vector2.INF).y:
			_spots["blade"] = Vector2(box["centre"][0], box["centre"][1])
	for stop in pkg["tour"]["stops"]:
		_spots[stop["id"]] = Vector2(stop["look"][0], stop["look"][1])
	_spots["fixture"] = Vector2(pkg["brow_inspection"]["p"][0], -float(pkg["brow_inspection"]["p"][1]))
	_spots["bow"] = Vector2(_reach_m.end.x, 0)
	_spots["stern"] = Vector2(_reach_m.position.x, 0)

static func _least_x(rows: Array) -> float:
	return rows.reduce(func(least, row): return minf(least, minf(row[0].x, row[1].x)), INF)

## Three lines along a round body, from its lit upper edge over its middle to its dark lower edge.
static func _band(from: Vector2, to: Vector2, radius_m: float) -> Array:
	var along := (to - from).normalized() if from.distance_to(to) > 0.01 else Vector2.RIGHT
	var up := along.orthogonal() if along.orthogonal().y > 0.0 else -along.orthogonal()
	if from.distance_to(to) <= 0.01:
		from -= along * radius_m
		to += along * radius_m
	return SHADES.map(func(shade): return [from - up * radius_m * shade[0], to - up * radius_m * shade[0], shade[1]])

static func _box(box: Dictionary) -> Array:
	var half := Vector3(float(box["size"][0]), float(box["size"][1]), float(box["size"][2])) * 0.5
	var at := WfEvaSolids._box_transform(box)
	var least := Vector2.INF
	var most := -Vector2.INF
	for i in 8:
		var corner := at * (half * Vector3(1.0 if i & 1 else -1.0, 1.0 if i & 2 else -1.0, 1.0 if i & 4 else -1.0))
		least = least.min(Vector2(corner.x, corner.y))
		most = most.max(Vector2(corner.x, corner.y))
	return [[Vector2(least.x, most.y), most, 1.1], [least, Vector2(most.x, least.y), 0.6]]

static func _add(made: SurfaceTool, rows: Array, tint: Color) -> void:
	for i in rows.size() - 1:
		_add_strip(made, rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0], _shaded(tint, rows[i][2]), _shaded(tint, rows[i + 1][2]))

static func _shaded(tint: Color, by: float) -> Color:
	return Color(minf(tint.r * by, 1.0), minf(tint.g * by, 1.0), minf(tint.b * by, 1.0))

static func _add_strip(made: SurfaceTool, a: Vector2, b: Vector2, c: Vector2, d: Vector2, upper: Color, lower: Color) -> void:
	for corner in [[a, upper], [b, upper], [c, lower], [a, upper], [c, lower], [d, lower]]:
		made.set_color(corner[1])
		made.add_vertex(Vector3(corner[0].x, corner[0].y, 0.0))

static func _add_shield(made: SurfaceTool, shield: Dictionary) -> void:
	var profile: Array = shield["face_profile_r_xface_xskinaft"]
	for side in [1.0, -1.0]:
		for i in profile.size() - 1:
			var a := Vector2(profile[i][1], side * float(profile[i][0]))
			var b := Vector2(profile[i + 1][1], side * float(profile[i + 1][0]))
			var thick := Vector2(SHIELD_LINE_M, 0)
			_add_strip(made, a - thick, a, b, b - thick, WfShipColours.of("shield"), WfShipColours.of("shield"))
