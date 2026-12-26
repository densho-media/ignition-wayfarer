class_name WfSeenLists
extends Node
## #302, #315: draws only the ship's parts that can be seen at all from where the camera stands, in any direction and with doors open or
## shut (generated/seen_lists.json). Fail-open: another ship model, a place without a list and a part that no list knows are drawn in full.
## A part left out is out of the camera's render layers only, so it still collides, moves and can be picked; it casts no shadow either.

const FILE := "res://generated/seen_lists.json"
const HELM_PARTS := 2000
const DECK_CELLS := 36
const DECK_WITHIN_M := 0.9
const HEAD_BAND_M := [0.6, 2.4]
const TRUNK_M := [61.0, 100.5]
const TRUNK_CELLS := 10
const TRUNK_WITHIN_M := 0.6
const NOWHERE := ""

var stats := {"place": NOWHERE, "listed": 0, "switch_us": 0}
var _lists := {}
var _names: Array = []
var _parts := {}
var _ship: Node = null
var _left_out := {}
var _place := NOWHERE
var _circuit: PackedVector3Array = []

func _ready() -> void:
	name = "SeenLists"
	process_priority = 1000
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_process(WfTrial.on("lists"))

func _process(_dt: float) -> void:
	var scene := get_tree().current_scene
	var ship: Node = scene.get("ship") if scene != null and scene.is_node_ready() else null
	if ship == null or WfSession.perspective == "":
		return
	if ship != _ship:
		_take(ship)
	if _names.is_empty():
		return
	var place := _place_of(scene)
	if place != _place:
		_place = place
		_draw_only(place)

func parts_of(place: String) -> Array:
	var list = _lists.get(place.get_slice("/", 0), {}).get(place.get_slice("/", 1)) if is_processing() else null
	return list.filter(func(i): return _parts.has(int(i))).map(func(i): return _parts[int(i)]) if list is Array else []

## The render layers of the ship's parts were changed: the list is applied to them once more.
func look_again() -> void:
	_draw_only(NOWHERE)
	_place = NOWHERE

func pause(paused: bool) -> void:
	look_again()
	set_process(not paused and WfTrial.on("lists"))

func _take(ship: Node) -> void:
	_ship = ship
	_left_out.clear()
	_place = NOWHERE
	_parts.clear()
	if _lists.is_empty():
		_lists = _read()
		_names = _lists.get("names", [])
	var at := {}
	for i in _names.size():
		at[_names[i]] = i
	for part: GeometryInstance3D in ship.find_children("WF_*", "GeometryInstance3D", true, false):
		if at.has(str(part.name)):
			_parts[at[str(part.name)]] = part

func _read() -> Dictionary:
	var read = JSON.parse_string(FileAccess.get_file_as_string(FILE)) if FileAccess.file_exists(FILE) else null
	var of_this_ship: bool = read is Dictionary and read.get("ship", "") == _model()
	if not of_this_ship:
		push_warning("WF_LISTS none for this ship: everything is drawn")
	return read if of_this_ship else {"names": []}

func _model() -> String:
	return WfSession.manifest().get("files", {}).get("wayfarer_docked.glb", "")

func _place_of(scene: Node) -> String:
	var eye := get_viewport().get_camera_3d()
	if eye == null:
		return NOWHERE
	if WfSession.perspective == "helm":
		return NOWHERE if scene.watch.watching() else "helm/rank"
	if WfSession.perspective != "interior":
		return NOWHERE
	if scene.airlock_visit != null and scene.airlock_visit.on_the_way():
		return WfBehindTheHatch.TRUNK_BESIDE_THE_AIRLOCK
	var at := eye.global_position
	if at.x > TRUNK_M[0] and at.x < TRUNK_M[1] and Vector2(at.y, at.z).length() < TRUNK_WITHIN_M:
		return "trunk/%d" % int((at.x - TRUNK_M[0]) / (TRUNK_M[1] - TRUNK_M[0]) * TRUNK_CELLS)
	return _deck_place(scene, at)

func _deck_place(scene: Node, at: Vector3) -> String:
	if _circuit.is_empty():
		for q in scene.stages["circuit"]["RING_A"]["circuit_m"]:
			_circuit.append(WfLine.g(q))
	var ring: Dictionary = scene.frames[scene.ring_ids[0]]
	var here: Vector3 = ring["node"].global_transform.affine_inverse() * at + ring["rest"]
	if absf(here.x - _circuit[0].x) > 6.0 or Vector2(here.y, here.z).length() < 20.0:
		return NOWHERE
	var nearest := 0
	var least := INF
	for i in _circuit.size():
		var d := here.distance_squared_to(_circuit[i])
		if d < least:
			least = d
			nearest = i
	var up := -Vector3(0, _circuit[nearest].y, _circuit[nearest].z).normalized()
	var ahead := (_circuit[(nearest + 1) % _circuit.size()] - _circuit[nearest]).normalized()
	var off := here - _circuit[nearest]
	if off.dot(up) < HEAD_BAND_M[0] or off.dot(up) > HEAD_BAND_M[1] or absf(off.dot(ahead.cross(up))) > DECK_WITHIN_M:
		return NOWHERE
	return "deck/%d" % int(nearest * float(DECK_CELLS) / _circuit.size())

func _draw_only(place: String) -> void:
	var began := Time.get_ticks_usec()
	var group: Dictionary = _lists.get(place.get_slice("/", 0), {}) if place != NOWHERE else {}
	var list = group.get(place.get_slice("/", 1))
	var unseen := {}
	if list is Array:
		unseen = _parts.duplicate()
		for i in (list.slice(0, HELM_PARTS) if place.begins_with("helm") else list):
			unseen.erase(int(i))
	for i in _left_out:
		if not unseen.has(i):
			RenderingServer.instance_set_layer_mask(_parts[i].get_instance(), _parts[i].layers)
	for i in unseen:
		if not _left_out.has(i):
			RenderingServer.instance_set_layer_mask(_parts[i].get_instance(), 0)
	_left_out = unseen
	stats = {"place": place, "listed": _parts.size() - unseen.size() if list is Array else 0, "switch_us": Time.get_ticks_usec() - began}
