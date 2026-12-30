class_name WfMachinePoints
extends WfLearning
## The machines of the rings beside the learning points: every file in machines/bays is one (WfMachine). Close to a machine Use opens its panel; from
## farther off the bay's learning point keeps its place. The rooms with something to do (WfSenseRoom) stand in the same list, each once its bay is
## in the ship. Trainings and their own consoles have no machine panels.

const FOLDER := "res://scripts/machines/bays"

var machines: Array = []                # of {"machine": WfMachine, "mesh": MeshInstance3D, "sheet": WfMachineSheet}
var live := WfLiveRing.new()
var sheet: WfMachineSheet = null        # the one that is open, or was last
var tells: WfRingTells = null

func _init(by_name: Dictionary, layer: CanvasLayer, owner: Node, manifest: Dictionary) -> void:
	super(by_name, layer, owner, manifest)
	if WfExcursion.training_requested():
		return
	var by_source := {}
	for record in manifest.get("nodes", []):
		by_source[str(record.get("source_name", ""))] = str(record.get("node", ""))
	sheet = _stand_up(WfMachineSheet.new(live), layer)
	for file in files():
		_take_in(load(FOLDER.path_join(file)).new(), by_name, by_source)
	open_the_rooms(func(name: String) -> MeshInstance3D: return _mesh(by_name.get(by_source.get(name, name))), layer)
	tells = WfRingTells.new(live, owner, manifest)
	if live.was_touched():
		live.load_once()
	WfSession.keeping.connect(live.keep_in_session)
	if WfMachinesCheck.asked():
		_check = WfMachinesCheck.new()
		_check.run(owner)
	elif WfSenseCheck.asked():
		_check = WfSenseCheck.new()
		_check.run(owner, layer)

var _check: RefCounted = null

func _stand_up(made: WfMachineSheet, layer: CanvasLayer) -> WfMachineSheet:
	made.stand_over(layer)
	made.left.connect(close)
	return made

func open_the_rooms(part_called: Callable, layer: CanvasLayer) -> void:
	for file in WfSenseRoom.files():
		_open_the_room(load(file).new(), part_called, layer)

func _open_the_room(room: WfSenseRoom, part_called: Callable, layer: CanvasLayer) -> void:
	var mesh: MeshInstance3D = part_called.call(room.part_name(room.stands_at))
	if mesh == null:
		return
	room.live = live
	room.stage = WfSenseStage.new(host, mesh, func(family: String) -> MeshInstance3D: return part_called.call(room.part_name(family)))
	room.furnish()
	machines.append({"machine": room, "mesh": mesh, "sheet": _stand_up(WfSenseSheet.new(live), layer)})

static func files() -> Array:
	return Array(ResourceLoader.list_directory(FOLDER)).filter(func(file): return file.ends_with(".gd"))

func _take_in(machine: WfMachine, by_name: Dictionary, by_source: Dictionary) -> void:
	var mesh := _mesh(by_name.get(by_source.get(machine.bay, machine.bay)))
	if mesh == null and machine.stands_in != "":
		if not shows_closed_bays():
			return
		mesh = _mesh(by_name.get(by_source.get(machine.stands_in, machine.stands_in)))
		machine.sign_above_deck_m = 0.0
	if mesh == null:
		push_warning("machine %s: its bay %s is not in the package" % [machine.name, machine.bay])
		return
	machine.live = live
	WfMachineSign.new(machine).hang_on(mesh, _up_in(mesh))
	machines.append({"machine": machine, "mesh": mesh, "sheet": sheet})

static func shows_closed_bays() -> bool:
	return WfMachinesCheck.asked() or "--closed-bays" in OS.get_cmdline_user_args()

## Towards the axis of the mesh's ring, in the mesh's own frame.
func _up_in(mesh: MeshInstance3D) -> Vector3:
	for id in host.frames:
		var frame: Dictionary = host.frames[id]
		if id != "STATIONARY" and (frame["node"] as Node).is_ancestor_of(mesh):
			var hub: Node3D = frame["node"]
			var axis: Vector3 = (frame["axis"] as Vector3).normalized()
			var arm := hub.global_transform.affine_inverse() * (mesh.global_transform * mesh.get_aabb().get_center())
			return (mesh.global_transform.basis.inverse() * (hub.global_transform.basis * -(arm - axis * arm.dot(axis)))).normalized()
	return Vector3.UP

func page() -> Control:
	return sheet if sheet != null and sheet.visible else panel

func machine_at(i: int) -> WfMachine:
	return machines[i - stations.size()]["machine"] if is_machine(i) else null

func rooms() -> Array:
	return range(stations.size(), stations.size() + machines.size()).filter(func(i): return machine_at(i) is WfSenseRoom)

func is_machine(i: int) -> bool:
	return i >= stations.size()

func centre(i: int) -> Vector3:
	return centre_of(machines[i - stations.size()]["mesh"] if is_machine(i) else stations[i]["mesh"])

func in_reach(p: Vector3, zone: String) -> int:
	if is_machine(open):
		return open if zone == machine_at(open).ring and p.distance_to(centre(open)) <= 1.5 * machine_at(open).reach_m else -1
	if open < 0:
		var nearest := -1
		for i in range(stations.size(), stations.size() + machines.size()):
			var away := p.distance_to(centre(i))
			if zone == machine_at(i).ring and away < machine_at(i).reach_m and (nearest < 0 or away < p.distance_to(centre(nearest))):
				nearest = i
		if nearest >= 0:
			return nearest
	return super(p, zone)

## A machine and the engineer's lever or the engineer may stand side by side: Use goes to the one the visitor looks at.
func is_looked_at_before(other: Vector3) -> bool:
	var i: int = host._learning_in_reach()
	return is_machine(i) and _off_the_look(centre(i)) < _off_the_look(other)

func _off_the_look(place: Vector3) -> float:
	var ahead := Plane(host.actor.up_now)
	return ahead.project(-host.look_basis().z).angle_to(ahead.project(place - host.actor.global_position))

func title(i: int) -> String:
	return machine_at(i).name if is_machine(i) else super(i)

func offer(i: int) -> String:
	return title(i).to_lower() if is_machine(i) else "learning point: " + title(i)

func short_offer(i: int) -> String:
	return title(i).to_lower() if is_machine(i) else "learn"

func advance(i: int) -> String:
	if not is_machine(i):
		return super(i)
	if open == i:
		sheet.press_the_main()
		return sheet.main_name() if sheet.visible else ""
	close()
	if not live.load_once():
		push_error("MACHINES: the ring services' model does not reproduce its reference")
		return ""
	open = i
	sheet = machines[i - stations.size()]["sheet"]
	sheet.open_at(machine_at(i))
	return title(i)

func next_label() -> String:
	return sheet.main_name() if is_machine(open) else super()

func close() -> void:
	if not is_machine(open):
		super()
		return
	open = -1
	sheet.close()

func remote_camera() -> Dictionary:
	return {} if is_machine(open) else super()

func showing_outside() -> bool:
	return not is_machine(open) and super()

func update(p: Vector3, zone: String, size: Vector2) -> void:
	if not is_machine(open):
		super(p, zone, size)
	elif in_reach(p, zone) != open:
		close()
	if tells != null:
		tells.update(zone, not is_machine(open))

func count_line() -> String:
	var fares := tells.line(host.walk_zone) if tells != null else ""
	return super() if fares == "" else super() + "\n" + fares
