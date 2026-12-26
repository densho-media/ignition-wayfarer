class_name WfCorridorFittings
extends Node3D
## #350: the working wall plates of ring A's first corridor (src/wayfarer/corridor_fittings.py places and shapes them). A few shared plates in
## three detail levels, one draw per plate kind and level in view; every fitting keeps its own number and state in one small texture.
## Display only: no collider. Without the generated file build() returns null and the corridor stays as it was.

const DATA := "res://generated/corridor_fittings.json"
const NEAR_M := 2.0
const MIDDLE_M := 5.0
const STEP_M := 0.5
const TURN_STEP := 0.1
const STATE_SIDE := 128
const MOVE_S := 0.4
const PICK_M := 0.032
const FEEDERS := ["LEVER", "TURN", "SLIDE"]
const FOLLOWERS := ["NEEDLE", "LAMP_OK"]
const RETURNS := "PUSH"
const PLATE_RADIUS_M := 0.17
const NEARBY_M := 6.0
const FILLS_THE_VIEW_WITHIN_M := 0.35
const CEILING_SLACK_M := 0.6

var data := {}
var count := 0
var near_m := NEAR_M                   # the parity check moves both limits out to pin the hand-distance level
var middle_m := MIDDLE_M
var hidden_rooms := {}
var states := PackedByteArray()
var _aims := {}
var _texture: ImageTexture
var _at: Array[Transform3D] = []
var _floats: Array[PackedFloat32Array] = []
var _layout := PackedInt32Array()
var _room := PackedInt32Array()
var _drawn := []
var _view_key := ""
var chosen_us := 0
var shown := [0, 0, 0]                # plates drawn per level
var _bounds := AABB()

## `ring` turns with the corridor and stands `rest` from the ship's origin. need: 1 doors, fire and talk points, 2 one set along the corridor,
## 3 second strings on the other wall; `plates` overrides it with a plain count.
static func build(ring: Node3D, rest: Vector3, need := 3, plates := -1) -> WfCorridorFittings:
	if not FileAccess.file_exists(DATA):
		return null
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	if not parsed is Dictionary:
		push_warning("corridor fittings: %s cannot be read" % DATA)
		return null
	var f := WfCorridorFittings.new()
	f.name = "CorridorFittings"
	f.data = parsed
	f.count = mini(plates if plates >= 0 else int(parsed["through_need"][need - 1]), parsed["plates"].size())
	f.position = -rest
	f._prepare()
	ring.add_child(f)
	return f

func _prepare() -> void:
	process_priority = 1000
	for p in data["plates"].slice(0, count):
		var right := WfLine.g([p[3], p[4], p[5]])
		var up := WfLine.g([p[6], p[7], p[8]])
		var t := Transform3D(Basis(right, up, right.cross(up)).orthonormalized(), WfLine.g([p[0], p[1], p[2]]))
		var b := t.basis
		_floats.append(PackedFloat32Array([b.x.x, b.y.x, b.z.x, t.origin.x, b.x.y, b.y.y, b.z.y, t.origin.y, b.x.z, b.y.z, b.z.z, t.origin.z, 1, 1, 1, 1, _at.size(), 0, 0, 0]))
		_bounds = _bounds.expand(t.origin) if _at.size() > 0 else AABB(t.origin, Vector3.ZERO)
		_at.append(t)
		_room.append(int(p[9]))
		_layout.append(int(p[10]))
	_bounds = _bounds.grow(PLATE_RADIUS_M)
	_first_states()
	var material := _material()
	var shapes := _shapes()
	for level in 3:
		var row: Array[MultiMeshInstance3D] = []
		for k in data["layouts"].size():
			row.append(_many(shapes[level * data["layouts"].size() + k], material))
		_drawn.append(row)

func _unpacked(part: Dictionary) -> PackedByteArray:
	return Marshalls.base64_to_raw(part["zlib"]).decompress(int(part["bytes"]), FileAccess.COMPRESSION_DEFLATE)

func _material() -> ShaderMaterial:
	var size: Array = data["atlas"]["size"]
	var prints := Image.create_from_data(int(size[0]), int(size[1]), false, Image.FORMAT_RGB8, _unpacked(data["atlas"]))
	prints.generate_mipmaps()
	_texture = ImageTexture.create_from_image(_state_image())
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/corridor_fittings.gdshader")
	m.set_shader_parameter("states", _texture)
	m.set_shader_parameter("prints", ImageTexture.create_from_image(prints))
	m.set_shader_parameter("plate_m", Vector2(data["plate_m"][0], data["plate_m"][1]))
	m.set_shader_parameter("front_m", data["plate_m"][2])
	m.set_shader_parameter("colours", PackedColorArray(data["colours"].map(func(c): return Color(c[0], c[1], c[2], c[3]))))
	return m

func _state_image() -> Image:
	return Image.create_from_data(STATE_SIDE, states.size() / STATE_SIDE, false, Image.FORMAT_R8, states)

const VERTEX_BYTES := 16
const INSTANCE_FLOATS := 20

func _shapes() -> Array[ArrayMesh]:
	var bytes := _unpacked(data["shapes"])
	var unit := float(data["unit_m"])
	var out: Array[ArrayMesh] = []
	var at := 0
	for m in data["meshes"]:
		var n := int(m[2])
		var points := PackedVector3Array()
		var normals := PackedVector3Array()
		var colours := PackedColorArray()
		var uvs := PackedVector2Array()
		var roles := PackedVector2Array()
		for k in n:
			var o := at + k * VERTEX_BYTES
			var role := bytes.decode_u8(o + 13)
			points.append(Vector3(bytes.decode_s16(o), bytes.decode_s16(o + 2), bytes.decode_s16(o + 4)) * unit)
			var uv := Vector2(bytes.decode_s16(o + 6), bytes.decode_s16(o + 8))
			uvs.append((uv + Vector2(32768, 32768)) / 65535.0 if role == 7 else uv * unit)
			normals.append(Vector3(bytes.decode_s8(o + 10), bytes.decode_s8(o + 11), bytes.decode_s8(o + 12)).normalized())
			roles.append(Vector2(role, bytes.decode_u8(o + 14)))
			colours.append(Color(bytes.decode_u8(o + 15) / 255.0, 0, 0))
		at += n * VERTEX_BYTES
		var indices := PackedInt32Array()
		for k in int(m[3]):
			indices.append(bytes.decode_u16(at + k * 2))
		at += int(m[3]) * 2
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_COLOR] = colours
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_TEX_UV2] = roles
		arrays[Mesh.ARRAY_INDEX] = indices
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		out.append(mesh)
	return out

func _many(mesh: ArrayMesh, material: ShaderMaterial) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true                  # without them the Compatibility renderer tints the plates
	mm.use_custom_data = true
	mm.mesh = mesh
	var i := MultiMeshInstance3D.new()
	i.multimesh = mm
	i.material_override = material
	i.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	i.visible = false
	add_child(i)
	return i

func _process(dt: float) -> void:
	_move(dt)
	choose()

## Which plates the view can show, and at which level; only when the view has moved half a metre or turned noticeably.
func choose() -> void:
	var c := get_viewport().get_camera_3d()
	if c == null or not is_visible_in_tree():
		return
	var to_ring := global_transform.affine_inverse()
	var lens := to_ring * c.global_position
	var eye := lens.snappedf(STEP_M)
	var filling := _filling_the_view(lens) if _bounds.grow(FILLS_THE_VIEW_WITHIN_M).has_point(lens) else PackedInt32Array()
	var near := _bounds.grow(NEARBY_M).has_point(eye)
	var ahead := (to_ring.basis * -c.global_basis.z).snappedf(TURN_STEP).normalized() if near else Vector3.FORWARD
	var size := get_viewport().get_visible_rect().size
	var key := "%s %s %s %d %s %s" % [eye, ahead, size, c.fov, hidden_rooms.keys(), filling] if near else "elsewhere"
	if key == _view_key:
		return
	_view_key = key
	var t0 := Time.get_ticks_usec()
	var half := atan(tan(deg_to_rad(c.fov) * 0.5) * sqrt(1.0 + pow(size.x / size.y, 2.0))) + TURN_STEP
	var slack := PLATE_RADIUS_M + STEP_M * 0.87
	var kinds: int = data["layouts"].size()
	var chosen: Array[PackedFloat32Array] = []
	chosen.resize(3 * kinds)
	var boxes := {}
	shown = [0, 0, 0]
	for i in (count if near else 0):
		if hidden_rooms.has(_room[i]) or i in filling:
			continue
		var to := _at[i].origin - eye
		var away := to.length()
		if away > slack and (ahead.angle_to(to) > half + asin(slack / away) or to.dot(_at[i].basis.z) > slack):
			continue
		if _behind_the_ceiling(eye, _at[i].origin):
			continue
		var level := 0 if away < near_m + slack else 1 if away < middle_m + slack else 2
		shown[level] += 1
		var draw := level * kinds + _layout[i]
		chosen[draw].append_array(_floats[i])
		boxes[draw] = boxes.get(draw, AABB(_at[i].origin, Vector3.ZERO)).expand(_at[i].origin)
	for level in 3:
		for k in kinds:
			var f := chosen[level * kinds + k]
			var drawn: MultiMeshInstance3D = _drawn[level][k]
			drawn.visible = f.size() > 0
			if f.size() > 0:
				drawn.multimesh.instance_count = f.size() / INSTANCE_FLOATS
				drawn.multimesh.buffer = f
				drawn.multimesh.custom_aabb = boxes[level * kinds + k].grow(PLATE_RADIUS_M)   # a wide box is drawn again for every light it touches
	chosen_us = Time.get_ticks_usec() - t0

## The corridor climbs with the ring, so past about 15 m its ceiling covers it. Both points and the ring's axis (along x) in the ring's frame.
func _behind_the_ceiling(eye: Vector3, place: Vector3) -> bool:
	var a := Vector2(eye.y, eye.z)
	var b := Vector2(place.y, place.z)
	return Geometry2D.get_closest_point_to_segment(Vector2.ZERO, a, b).length() < float(data["ceiling_r_m"]) - CEILING_SLACK_M

func _filling_the_view(lens: Vector3) -> PackedInt32Array:
	var out := PackedInt32Array()
	for i in count:
		if _at[i].origin.distance_to(lens) < FILLS_THE_VIEW_WITHIN_M:
			out.append(i)
	return out

func again() -> void:
	_view_key = ""

func _fittings(plate: int) -> Array:
	return data["layouts"][_layout[plate]]["fittings"]

func moves(id: int) -> String:
	return data["kinds"][_fittings(id / int(data["slots"]))[id % int(data["slots"])]["kind"]]["moves"]

func ids() -> PackedInt32Array:
	var out := PackedInt32Array()
	for p in count:
		for s in _fittings(p).size():
			out.append(p * int(data["slots"]) + s)
	return out

func describe(id: int) -> Dictionary:
	var p := id / int(data["slots"])
	var f: Dictionary = _fittings(p)[id % int(data["slots"])]
	var layout: Dictionary = data["layouts"][_layout[p]]
	return {"id": "AC1-%03d-%02d" % [p + 1, id % int(data["slots"]) + 1], "name": "%s, %s" % [str(f["label"]).to_lower(), data["kinds"][f["kind"]]["name"]],
		"plate": layout["title"], "room": data["rooms"][_room[p]], "state": states[id] / 255.0}

func _first_states() -> void:
	states.resize(ceili(count * int(data["slots"]) / float(STATE_SIDE)) * STATE_SIDE)
	var chance := RandomNumberGenerator.new()
	chance.seed = 350
	for id in ids():
		var kind: String = moves(id)
		states[id] = 255 if kind == "TURN" or kind == "LEVER" and chance.randf() < 0.9 else 0
	for p in count:
		_follow(p, true)

## The dials and lamps of a plate show how much of what feeds it is on.
func _follow(plate: int, at_once := false) -> void:
	var on := 0
	var feeders := 0
	var first := plate * int(data["slots"])
	var n := _fittings(plate).size()
	for id in range(first, first + n):
		if moves(id) in FEEDERS and moves(id) != "SLIDE":
			feeders += 1
			on += 1 if int(_aims.get(id, states[id])) > 127 else 0
	var share := roundi(255.0 * on / feeders) if feeders > 0 else 255
	for id in range(first, first + n):
		if moves(id) in FOLLOWERS:
			var level := share if moves(id) == "LAMP_OK" else roundi(share * (0.55 + 0.25 * fposmod(id * 0.618, 1.0)))
			if at_once:
				states[id] = level
			else:
				_aims[id] = level

func use(id: int) -> bool:
	if moves(id) in FOLLOWERS or moves(id) == "STATIC":
		return false
	_aims[id] = 0 if int(_aims.get(id, states[id])) > 127 else 255
	_follow(id / int(data["slots"]))
	return true

func _move(dt: float) -> void:
	if _aims.is_empty():
		return
	var step := maxi(1, roundi(dt * 255.0 / MOVE_S))
	for id in _aims.keys():
		states[id] = int(move_toward(states[id], _aims[id], step))
		if states[id] == int(_aims[id]):
			_aims.erase(id)
			if moves(id) == RETURNS and states[id] > 0:
				_aims[id] = 0
	_texture.update(_state_image())

## The fitting under a view ray in the ship's frame, or -1.
func pick(from: Vector3, toward: Vector3) -> int:
	var best := -1
	var nearest := INF
	for p in count:
		var t := _at[p]
		var facing := toward.dot(t.basis.z)
		if facing >= 0.0 or (t.origin - from).cross(toward).length() > PLATE_RADIUS_M:
			continue
		var away := (t.origin + t.basis.z * float(data["plate_m"][2]) - from).dot(t.basis.z) / facing
		if away < 0.0 or away > nearest:
			continue
		var at := t.affine_inverse() * (from + toward * away)
		if absf(at.x) > float(data["plate_m"][0]) * 0.5 or absf(at.y) > float(data["plate_m"][1]) * 0.5:
			continue
		nearest = away
		best = -1
		var closest := PICK_M
		var fittings := _fittings(p)
		for s in fittings.size():
			var d := Vector2(at.x - fittings[s]["u"], at.y - fittings[s]["v"]).length()
			if d < closest:
				closest = d
				best = p * int(data["slots"]) + s
	return best
