class_name WfSuitStage
extends SubViewportContainer
## The suit of the spacewalk, taken apart: the exported model once per layer (WfSuitLayers), so that a layer can come off as a whole. The layers
## already taken off are out of the picture, the chosen one floats beside the suit while the drawing shows the suit without it.

const MODEL := "res://generated/characters/eva_%s.glb"
const RECORDS := "res://generated/characters/eva_characters.json"
const WEARER := "instructor"
const STANDS := "idle"
const FLOATS := "eva_float"
const HANGS_ASIDE_M := 1.05
const TURN_BEHIND := PI * 0.86
const TURN_FRONT := -0.42
const SWAY_RAD := 0.16
const SWAY_S := 11.0
const MOVES_S := 0.8
const FOV_DEG := 26.0
const TALL_M := 2.02
const MIDDLE_M := 0.95
const WIDE_ALONE_M := 1.0
const WIDE_WITH_A_PART_M := 2.3
const UNDERSUIT := Color(0.62, 0.64, 0.67)
const SKIN_UNDER_THE_GARMENT_M := 0.005
const OPEN_HATCH_RAD := -1.25

var ok := false
var _world := SubViewport.new()
var _camera := Camera3D.new()
var _turntable := Node3D.new()
var _layers := {}                      # layer -> Node3D
var _centres := {}                     # layer -> its middle in the suit's own frame
var _off := {}                         # layer -> 0 on the suit .. 1 beside it
var _goal := {}
var _shown := {}
var _hatch := 0.0
var _hatch_goal := 0.0
var _found := StandardMaterial3D.new()
var _hinge := Vector3.ZERO
var _turn := TURN_FRONT
var _turn_goal := TURN_FRONT
var _wide := WIDE_ALONE_M
var _wide_goal := WIDE_ALONE_M
var _calm := WfWebPage.reduced_motion()

func _init() -> void:
	name = "SuitStage"
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_world.own_world_3d = true
	_world.transparent_bg = true
	_world.msaa_3d = Viewport.MSAA_2X
	add_child(_world)
	_world.add_child(_turntable)
	_camera.fov = FOV_DEG
	_world.add_child(_camera)
	_light()
	for row in WfSuitLayers.ALL:
		_off[row["id"]] = 0.0
		_goal[row["id"]] = 0.0
		_shown[row["id"]] = true
	_found.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_found.albedo_color = WfMenuLook.CHOSEN

func _light() -> void:
	var around := WorldEnvironment.new()
	around.environment = Environment.new()
	around.environment.background_mode = Environment.BG_COLOR
	around.environment.background_color = Color.BLACK
	around.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	around.environment.ambient_light_color = Color(0.75, 0.83, 1.0)
	around.environment.ambient_light_energy = 0.5
	_world.add_child(around)
	for lamp in [[Vector3(-0.6, -0.5, -0.7), 1.3, Color(1.0, 0.96, 0.9)], [Vector3(0.8, -0.1, 0.5), 0.5, Color(0.7, 0.82, 1.0)]]:
		var light := DirectionalLight3D.new()
		light.light_energy = lamp[1]
		light.light_color = lamp[2]
		_world.add_child(light)
		light.look_at_from_position(Vector3.ZERO, lamp[0], Vector3.UP)

func _ready() -> void:
	_load_the_suit()

func _load_the_suit() -> void:
	var whole := WfCharacterRig.load_scene(MODEL % WEARER)
	var records = JSON.parse_string(FileAccess.get_file_as_string(RECORDS)) if whole != null and FileAccess.file_exists(RECORDS) else null
	if not records is Dictionary:
		if whole != null:
			whole.free()
		return
	WfSuitSurface.prepare(whole)
	var parts := {}
	for id in records["variants"][WEARER]["nodes"]:
		parts[_node_name(id)] = WfSuitLayers.of_part(id, records["variants"][WEARER]["nodes"][id])
	for row in WfSuitLayers.ALL:
		var id: String = row["id"]
		var copy: Node3D = whole.duplicate()
		var keeper := Node3D.new()
		keeper.name = id
		_turntable.add_child(keeper)
		keeper.add_child(copy)
		_stand(copy)
		_keep_only(copy, id, parts)
		_layers[id] = keeper
		_centres[id] = _middle_of(keeper)
	whole.free()
	_hinge = Vector3(0.0, 1.1, _centres[WfSuitLayers.BACKPACK].z)
	ok = true

## Godot drops the characters that a node name cannot hold from the exported ones.
static func _node_name(exported: String) -> String:
	return exported.validate_node_name().replace("_", "").to_lower()

func _stand(copy: Node3D) -> void:
	var clips := copy.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if clips == null:
		return
	for clip in [STANDS, FLOATS]:
		if clips.has_animation(clip):
			clips.play(clip)
			clips.seek(0.0, true)
			break
	clips.stop(true)
	clips.queue_free()

func _keep_only(copy: Node3D, id: String, parts: Dictionary) -> void:
	for drawn: MeshInstance3D in copy.find_children("*", "MeshInstance3D", true, false):
		var layer := _layer_of(drawn, copy, parts)
		if id == WfSuitLayers.BODY and layer == WfSuitLayers.COOLING and drawn.skin != null:
			_wear_as_the_body(drawn)
		elif layer != id:
			drawn.mesh = null

func _layer_of(drawn: Node, top: Node, parts: Dictionary) -> String:
	var node := drawn
	while node != top:
		if parts.has(_node_name(node.name)):
			return parts[_node_name(node.name)]
		node = node.get_parent()
	return ""

## The wearer's body is not in the package. The cooling garment follows it at a few millimetres, so its shape drawn in is the body's.
func _wear_as_the_body(garment: MeshInstance3D) -> void:
	var cloth := StandardMaterial3D.new()
	cloth.albedo_color = UNDERSUIT
	cloth.roughness = 0.9
	cloth.grow = true
	cloth.grow_amount = -SKIN_UNDER_THE_GARMENT_M
	for i in garment.mesh.get_surface_count():
		garment.set_surface_override_material(i, cloth)

func _middle_of(keeper: Node3D) -> Vector3:
	var largest := AABB()
	for drawn: MeshInstance3D in keeper.find_children("*", "MeshInstance3D", true, false):
		var box := (_turntable.global_transform.affine_inverse() * drawn.global_transform) * drawn.get_aabb()
		if box.get_volume() > largest.get_volume():
			largest = box
	return largest.get_center()

## The jets are a few centimetres wide and dark: off the suit they are painted over so that they can be found.
func _paint_the_jets(found: bool) -> void:
	for drawn: MeshInstance3D in _layers[WfSuitLayers.JETS].find_children("*", "MeshInstance3D", true, false):
		drawn.material_overlay = _found if found else null

func lay(place: Rect2) -> void:
	position = place.position
	size = place.size

## The suit with the outermost `taken` layers gone; the one before them floats beside it while `beside`. An open hatch: ready to climb into.
func show_suit(taken: int, beside: bool, behind: bool, ready: bool) -> void:
	for i in WfSuitLayers.count():
		var id: String = WfSuitLayers.ALL[i]["id"]
		_goal[id] = 1.0 if i < taken else 0.0
		_shown[id] = not (i < taken - 1 or i == taken - 1 and not beside) and not (ready and id == WfSuitLayers.BODY)
	if ok:
		_paint_the_jets(taken == 1 and beside)
	_turn_goal = TURN_BEHIND if behind else TURN_FRONT
	_wide_goal = WIDE_WITH_A_PART_M if beside else WIDE_ALONE_M
	_hatch_goal = 1.0 if ready else 0.0
	if _calm:
		settle()

func settle() -> void:
	for id in _goal:
		_off[id] = _goal[id]
	_turn = _turn_goal
	_wide = _wide_goal
	_hatch = _hatch_goal
	_pose(0.0)

func settled() -> bool:
	return _goal.keys().all(func(id): return is_equal_approx(_off[id], _goal[id])) and is_equal_approx(_hatch, _hatch_goal)

func shows(id: String) -> bool:
	return ok and _layers[id].visible

func _process(dt: float) -> void:
	if not is_visible_in_tree() or not ok:
		return
	for id in _off:
		_off[id] = move_toward(_off[id], _goal[id], dt / MOVES_S)
	_hatch = move_toward(_hatch, _hatch_goal, dt / MOVES_S)
	var eased := 1.0 - exp(-5.0 * dt)
	_turn = lerpf(_turn, _turn_goal, eased)
	_wide = lerpf(_wide, _wide_goal, eased)
	_pose(0.0 if _calm else sin(Time.get_ticks_msec() * 0.001 * TAU / SWAY_S) * SWAY_RAD)

func _pose(sway: float) -> void:
	if not ok:
		return
	_turntable.rotation.y = _turn + sway
	var aside := _turntable.basis.inverse() * Vector3.RIGHT
	for id in _layers:
		var out := smoothstep(0.0, 1.0, _off[id])
		_layers[id].visible = _shown[id] or _off[id] < 1.0 and _goal[id] > 0.0
		_layers[id].transform = Transform3D(Basis.IDENTITY, aside * HANGS_ASIDE_M * out)
	for id in [WfSuitLayers.BACKPACK, WfSuitLayers.JETS]:
		if _hatch > 0.0:
			var swing := Basis(Vector3.UP, OPEN_HATCH_RAD * smoothstep(0.0, 1.0, _hatch))
			var edge := _hinge + Vector3(0.22, 0, 0.08)
			_layers[id].transform = Transform3D(swing, edge - swing * edge)
	var tall_needed := TALL_M
	if size.y > 0.0:
		tall_needed = maxf(TALL_M, _wide * size.y / maxf(size.x, 1.0))
	var away := tall_needed * 0.5 / tan(deg_to_rad(FOV_DEG * 0.5))
	_camera.position = Vector3((_wide - WIDE_ALONE_M) / (WIDE_WITH_A_PART_M - WIDE_ALONE_M) * HANGS_ASIDE_M * 0.5, MIDDLE_M, away + 0.3)

## Where a layer's line ends on the screen, in the menu's own coordinates.
func place_of(id: String) -> Vector2:
	var at: Vector3 = _layers[id].global_transform * _mark(id)
	return position + _camera.unproject_position(at) * size / Vector2(_world.size)

func _mark(id: String) -> Vector3:
	match id:
		WfSuitLayers.SHELL:
			return Vector3(0.12, 0.62, 0.08)
		WfSuitLayers.BLADDER:
			return Vector3(0.0, 1.66, 0.15)
		WfSuitLayers.COOLING:
			return Vector3(-0.1, 0.95, 0.1)
		WfSuitLayers.BODY:
			return Vector3(0.0, 1.62, 0.1)
		WfSuitLayers.JETS:
			return Vector3(0.25, 1.55, -0.28)
	return _centres[id]
