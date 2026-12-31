class_name WfMachinePoints
extends WfLearning
## The machines of the rings beside the learning points: every file in machines/bays is one (WfMachine). Close to a machine Use opens its panel; from
## farther off the bay's learning point keeps its place. The rooms with something to do (WfSenseRoom) stand in the same list, each once its bay is
## in the ship, and bring a panel of their own. Trainings and their own consoles have no machine panels.

const FOLDER := "res://scripts/machines/bays"

var machines: Array = []                # of {"machine": WfMachine, "mesh": MeshInstance3D, "sign": WfMachineSign}; a WfSenseRoom has a "sheet" instead of a sign
var live := WfLiveRing.new()
var sheet: WfMachineSheet = null
var tells: WfRingTells = null

func _init(by_name: Dictionary, layer: CanvasLayer, owner: Node, manifest: Dictionary) -> void:
	super(by_name, layer, owner, manifest)
	if WfExcursion.training_requested():
		return
	_by_name = by_name
	for record in manifest.get("nodes", []):
		_by_source[str(record.get("source_name", ""))] = str(record.get("node", ""))
	for file in files():
		_take_in(load(FOLDER.path_join(file)).new())
	tells = WfRingTells.new(live, owner, manifest)
	sheet = WfMachineSheet.new(live)
	sheet.stand_over(layer)
	sheet.left.connect(close)
	open_the_rooms(part, layer)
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
var _sheet_of_the_machines: WfMachineSheet = null      # set aside while a room shows its own
var _by_name := {}
var _by_source := {}

## A part of the ship by its Blender name, null where it is not in the package.
func part(source_name: String) -> MeshInstance3D:
	return _mesh(_by_name.get(_by_source.get(source_name, source_name)))

func sounds(heard: WfWalkSounds) -> void:
	if is_machine(open):
		machine_at(open).sounds(heard)

func open_the_rooms(part_called: Callable, layer: CanvasLayer) -> void:
	for file in WfSenseRoom.files():
		_furnish_the_room(load(file).new(), part_called, layer)

func _furnish_the_room(room: WfSenseRoom, part_called: Callable, layer: CanvasLayer) -> void:
	var mesh: MeshInstance3D = part_called.call(room.part_name(room.stands_at))
	if mesh == null:
		return
	room.live = live
	room.stage = WfSenseStage.new(host, mesh, func(family: String) -> MeshInstance3D: return part_called.call(room.part_name(family)))
	room.furnish()
	var own := WfSenseSheet.new(live)
	own.stand_over(layer)
	own.left.connect(close)
	machines.append({"machine": room, "mesh": mesh, "sheet": own})

static func files() -> Array:
	return Array(ResourceLoader.list_directory(FOLDER)).filter(func(file): return file.ends_with(".gd"))

func _take_in(machine: WfMachine) -> void:
	var mesh := part(machine.bay)
	if mesh == null and machine.stands_in != "":
		if not shows_closed_bays():
			return
		mesh = part(machine.stands_in)
		machine.sign_above_deck_m = 0.0
	if mesh == null:
		push_warning("machine %s: its bay %s is not in the package" % [machine.name, machine.bay])
		return
	machine.live = live
	machine.settle_in(self)
	if not machine.prepare():
		return
	machine.fire_practice = WfFireDrill.in_the_bay_of(machine, host.bay_fronts.at(WfFrames.ring_index(machine.ring), centre_of(mesh)), host.bay_fronts)
	var sign := WfMachineSign.new(machine)
	sign.hang_on(mesh, _up_in(mesh))
	machines.append({"machine": machine, "mesh": mesh, "sign": sign})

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

## Why the ring's door stays shut, or "" while nothing holds it. Nobody is kept in: from inside the closed section every door opens.
func holds_shut(door_id: String) -> String:
	for q in machines:
		var machine: WfMachine = q["machine"]
		if machine.holds_the_door(door_id) and not machine.is_behind_the_doors(_turned_rad()):
			return machine.why_shut()
	return ""

## How far round the ring the visitor stands, from the middle of its first sector.
func _turned_rad() -> float:
	var p: Vector3 = host.actor.global_position
	return atan2(p.y, -p.z) - float(host.stages["circuit"][host.walk_zone]["phase_rad"])

## A machine and the engineer's lever or the engineer may stand side by side: Use goes to the one the visitor looks at.
func is_looked_at_before(other: Vector3) -> bool:
	var i: int = host._learning_in_reach()
	return is_machine(i) and _off_the_look(centre(i)) < _off_the_look(other)

func _off_the_look(place: Vector3) -> float:
	var ahead := Plane(host.actor.up_now)
	return ahead.project(-host.look_basis().z).angle_to(ahead.project(place - host.actor.global_position))

func all_count() -> int:
	return super() + machines.size()

func id_of(i: int) -> String:
	return machine_at(i).id_on_the_map() if is_machine(i) else super(i)

func ring_of(i: int) -> String:
	return machine_at(i).ring if is_machine(i) else super(i)

func icon_of(i: int) -> String:
	return machine_at(i).icon if is_machine(i) else super(i)

func kind_of(i: int) -> String:
	return "machine" if is_machine(i) else super(i)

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
	if machine_at(i) is WfSenseRoom:
		_sheet_of_the_machines = sheet
		sheet = machines[i - stations.size()]["sheet"]
	sheet.open_at(machine_at(i).in_charge())
	return title(i)

func next_label() -> String:
	return sheet.main_name() if is_machine(open) else super()

func close() -> void:
	if not is_machine(open):
		super()
		return
	machine_at(open).let_go()
	open = -1
	sheet.close()
	if _sheet_of_the_machines != null:
		sheet = _sheet_of_the_machines
		_sheet_of_the_machines = null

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

func pass_time(frame_s: float) -> void:
	var practices := machines.map(func(q): return q["machine"].fire_practice).filter(func(practice): return practice != null)
	for practice: WfFireDrill in practices:
		practice.step(frame_s)
	live.unwatched_s_per_s = WfFireDrill.PACE_H_S * WfLiveRing.HOUR_S if practices.any(func(practice): return practice.is_on()) else 1.0

func count_line() -> String:
	var fares := tells.line(host.walk_zone) if tells != null else ""
	return super() if fares == "" else super() + "\n" + fares
