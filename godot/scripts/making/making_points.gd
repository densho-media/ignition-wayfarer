class_name WfMakingPoints
extends WfAtlasPoints
## The making rooms of ring B beside the machines and the Atlas (issue #402): every file in making/rooms is one (WfMakingRoom), found by its place on the ring.
## Off until the bays are open (#403); --with-ring-b-making shows the panels before that, at the shut fronts of the bays.

const PART_OF_THE_GAME := "ring-b-making"
const ROOMS := "res://scripts/making/rooms"
const NUMBERS := "res://generated/wf_ring_b_making.json"
const CHEST_ABOVE_DECK_M := 0.9

var _circuit := {}
var _making_check: WfMakingCheck = null

static func of(by_name: Dictionary, layer: CanvasLayer, owner: Node, manifest: Dictionary) -> WfMachinePoints:
	return WfMakingPoints.new(by_name, layer, owner, manifest) if WfTrial.on(PART_OF_THE_GAME) else WfAtlasPoints.new(by_name, layer, owner, manifest)

func _init(by_name: Dictionary, layer: CanvasLayer, owner: Node, manifest: Dictionary) -> void:
	super(by_name, layer, owner, manifest)
	if sheet == null:
		return
	_stand_the_making_sheet_up(layer)
	_circuit = host.stages["circuit"]["RING_B"]
	var numbers: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(NUMBERS))
	for room in all_rooms():
		_open_the_room(room, numbers)
	if WfMakingCheck.asked():
		_making_check = WfMakingCheck.new()
		_making_check.run(owner)

func _stand_the_making_sheet_up(layer: CanvasLayer) -> void:
	sheet.get_parent().queue_free()
	sheet = WfMakingSheet.new(live)
	sheet.stand_over(layer)
	sheet.left.connect(close)

static func all_rooms() -> Array:
	return Array(ResourceLoader.list_directory(ROOMS)).filter(func(file): return file.ends_with(".gd")).map(func(file): return load(ROOMS.path_join(file)).new())

func _open_the_room(room: WfMakingRoom, numbers: Dictionary) -> void:
	room.live = live
	room.numbers = numbers[room.id]
	room.at_deg = float(numbers["rooms"].filter(func(row): return row["id"] == room.id)[0]["at_deg"])
	room.begin()
	var walls := _walls_u_m(room.at_deg)
	var sign := WfMakingSign.new(room)
	_hang(sign, room.at_deg, walls[1])
	machines.append({"machine": room, "place": _at(room.at_deg, (walls[0] + walls[1]) * 0.5, CHEST_ABOVE_DECK_M), "sign": sign})
	if atlas != null:
		atlas.note_open(room.ring, atlas.bay_at(room.ring, centre(stations.size() + machines.size() - 1)))

## The aft and the forward wall of the space a visitor can stand in: of the open bay, else of the corridor.
func _walls_u_m(at_deg: float) -> Array:
	for bay in _circuit.get("bays", []):
		if bay["state"] == "open" and is_equal_approx(float(bay["at_deg"]), at_deg):
			return bay["u_m"].map(func(u): return float(u))
	var narrowest := [-INF, INF]
	for segment in _circuit["segments"]:
		if segment["kind"] == "corridor" and float(segment["u_m"][1]) < narrowest[1]:
			narrowest = [float(segment["u_m"][0]), float(segment["u_m"][1])]
	return narrowest

## A place of ring B at the index pose, the frame the walking body lives in.
func _at(at_deg: float, u_m: float, above_deck_m: float) -> Vector3:
	return Vector3(float(_circuit["centre_x_m"]) + u_m, 0, 0) + _outward(at_deg) * (float(_circuit["floor_radius_m"]) - above_deck_m)

func _outward(at_deg: float) -> Vector3:
	var angle := deg_to_rad(at_deg) + float(_circuit["phase_rad"])
	return Vector3(0, sin(angle), -cos(angle))

func _hang(sign: WfMakingSign, at_deg: float, wall_u_m: float) -> void:
	var frame: Dictionary = host.frames[host.ring_ids[WfFrames.ring_index("RING_B")]]
	var pivot: Node3D = frame["node"]
	pivot.add_child(sign)
	sign.stand_at((pivot.get_parent() as Node3D).global_transform.affine_inverse() * _at(at_deg, wall_u_m, sign.machine.sign_above_deck_m) - frame["rest"], -_outward(at_deg), Vector3.LEFT)

func centre(i: int) -> Vector3:
	return machines[i - stations.size()]["place"] if machine_at(i) is WfMakingRoom else super(i)
