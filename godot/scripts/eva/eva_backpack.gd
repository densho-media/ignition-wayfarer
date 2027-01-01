class_name WfEvaBackpack
extends RefCounted
## The MMU-class flight backpack (package `backpack`, PROTOTYPE, Science Baseline NASA MMU): put on at the equipment station instead of the
## drone. Worn, it moves the suit's mass centre, adds its own mass and inertia, and its 24 thrusters burn only its own nitrogen; the suit
## reserve stays isolated and the drone waits at the station.

const STATION_REACH_M := 3.0
const AT_REST_M_S := 0.05
const SHELL := Color(0.58, 0.59, 0.58)
const CORNER_BEAM_M := 0.07
const LAMP_COLOR := Color(1.0, 0.94, 0.84)
const LAMP_REACH_M := 60.0
const LAMP_CONE_DEG := 50.0
const LAMP_ENERGY := 5.0
const BOTTLE_BESIDE_MIDDLE_M := 0.14
const BOTTLES_BACK_SHARE := 0.36
const FRAME := Color(0.30, 0.33, 0.38)

var ops
var spec: Dictionary
var worn := false
var tank: WfN2Tank
var alloc: WfAllocator
var com_shift := Vector3.ZERO
var model: Node3D
var bottles: Array[WfGasBottle] = []
var contact := CollisionShape3D.new()
var lamp := SpotLight3D.new()            # the work lights on the two front corners, drawn as one beam

func _init(o) -> void:
	ops = o
	spec = ops.pkg["backpack"]
	var gas: Dictionary = spec["gas"]
	tank = WfN2Tank.new("BACKPACK_N2", "Backpack N2 tanks", float(gas["n2_kg"]), float(gas["usable_kg"]), float(gas["feed_pa"]))
	alloc = WfAllocator.new("backpack", spec["allocation"], spec["nozzle_layout"])
	com_shift = WfEvaPkg.v(spec["com_from_suit_com"])
	model = _model()
	for paint in WfSuitSurface.materials(model):
		WfSuitSurface.share_kind(paint)
	var box := BoxShape3D.new()
	box.size = WfEvaPkg.v(spec["size_m"])
	contact.shape = box
	contact.disabled = true
	ops.suit.add_child(contact)
	_park_model()

func refusal() -> String:
	if ops.frame_mode != "DRIFT":
		return "Not under thrust: the backpack flies only while the ship drifts."
	if ops.cartridge_seated != null:
		return "Stow the cartridge at the rack first (%s)." % ops.key("evaops.interact")
	if ops.suit.global_position.distance_to(ops.world.station["rack"]) > STATION_REACH_M:
		return "The backpack is kept at the equipment station beside the hatch (%.0f m away)." % ops.suit.global_position.distance_to(ops.world.station["rack"])
	if ops.suit.linear_velocity.length() > AT_REST_M_S:
		return "Hold still at the station first."
	if worn and ops.refill_drone.under_way():
		return "Your drone is still out: wait until it is back in its socket."
	if not worn and not ops.docked and ops.drone.global_position.distance_to(ops.world.station["rack"]) > STATION_REACH_M:
		return "Bring the drone back to the station first."
	return ""

func toggle() -> bool:
	var why := refusal()
	if why != "":
		ops.say(why, false)
		return false
	if worn:
		take_off()
		ops.say("Backpack back in its frame at the station. The drone is docked on your back again.")
	else:
		put_on()
		ops.say("Backpack on: %.1f kg of nitrogen, about %.0f m/s of speed changes. The drone waits at the station." % [tank.usable(), ops.suit.dv_left()])
	return true

func put_on() -> void:
	var frame: Transform3D = ops.suit_frame()
	ops.docked = false
	worn = true
	var inertia := WfEvaPkg.v(spec["inertia_kg_m2"])
	ops.suit.inertia_t = Basis.from_scale(inertia)
	ops.suit.carried_kg = float(spec["dry_kg"])
	ops.suit.onboard = [ops.reserve, tank]
	ops.suit.feeds = [tank]
	ops.suit.alloc = alloc
	ops.park_drone()
	_reseat(frame)
	model.reparent(ops.suit_vis, false)
	model.transform = Transform3D(Basis.IDENTITY, WfEvaPkg.v(spec["centre_suit_m"]))
	contact.position = WfEvaPkg.v(spec["centre_suit_m"]) - ops.body_offset()
	contact.disabled = false
	lamp.visible = true
	ops.scenario_event("backpack:on")

func take_off() -> void:
	if not worn:
		return
	ops.refill_drone.forget()
	var frame: Transform3D = ops.suit_frame()
	worn = false
	contact.disabled = true
	lamp.visible = false
	ops.suit.carried_kg = 0.0
	ops.suit.onboard = [ops.reserve]
	ops.suit.inertia_t = Basis.from_scale(WfEvaPkg.v(ops.pkg["suit"]["inertia_kg_m2"]))
	_reseat(frame)
	_park_model()
	ops.drone_parked = false
	ops.drone.linear_velocity = ops.suit.linear_velocity
	ops.capture()
	ops.scenario_event("backpack:off")

func _reseat(frame: Transform3D) -> void:
	ops.suit_vis.position = -ops.body_offset()
	ops.place_suit(frame, ops.suit.linear_velocity)

func _park_model() -> void:
	var up: Vector3 = ops.world.rail_up
	var basis := Basis(up.cross(Vector3.RIGHT).normalized(), up, Vector3.RIGHT)
	if model.get_parent() == null:
		ops.add_child(model)
	else:
		model.reparent(ops, false)
	model.global_transform = Transform3D(basis, ops.world.station["rack"] + Vector3.LEFT * 1.3 + up * (float(spec["size_m"][1]) * 0.5 - 0.15))

# ---- the drawn backpack (made here, not part of the ship model) --------------------------------------------------------------------------------

func _model() -> Node3D:
	var root := Node3D.new()
	root.name = "FlightBackpack"
	var size := WfEvaPkg.v(spec["size_m"])
	var shell := _paint(SHELL)
	var frame := _paint(FRAME)
	var tower := Vector3(size.x * 0.16, size.y, size.z * 0.62)
	for side in [-1.0, 1.0]:
		var x: float = side * (size.x - tower.x) * 0.5
		_box(root, tower, Vector3(x, 0, -(size.z - tower.z) * 0.5), shell)
		_box(root, Vector3(0.06, 0.07, 0.62), Vector3(x, -size.y * 0.10, size.z * 0.42), frame)
		_box(root, Vector3(0.05, 0.12, 0.05), Vector3(x, -size.y * 0.10 + 0.08, size.z * 0.42 + 0.27), frame)
		for y in [-1.0, 1.0]:
			_box(root, Vector3(CORNER_BEAM_M, CORNER_BEAM_M, size.z), Vector3(side * (size.x - CORNER_BEAM_M) * 0.5, y * (size.y - CORNER_BEAM_M) * 0.5, 0), frame)
	_box(root, Vector3(size.x * 0.72, size.y * 0.86, 0.06), Vector3(0, 0, -size.z * BOTTLES_BACK_SHARE + WfGasBottle.RADIUS_M + 0.03), shell)
	_box(root, Vector3(size.x * 0.72, 0.10, size.z * 0.40), Vector3(0, size.y * 0.5 - 0.05, -size.z * 0.28), shell)
	var com := WfEvaPkg.v(ops.pkg["suit"]["com_suit_frame"]) + WfEvaPkg.v(spec["com_from_suit_com"]) - WfEvaPkg.v(spec["centre_suit_m"])
	for n in spec["nozzle_layout"]:
		_box(root, Vector3.ONE * 0.035, com + WfEvaPkg.v(n["p"]), frame)
	for i in 2:
		bottles.append(WfGasBottle.new(bottle_length_m()))
		bottles[i].transform = seat(i)
		root.add_child(bottles[i])
	_work_lights(root, size)
	return root

func bottle_length_m() -> float:
	return float(spec["size_m"][1]) * 0.72

## Where bottle i sits, open to the back so that the drone can change it (model frame).
func seat(i: int) -> Transform3D:
	return Transform3D(Basis.IDENTITY, Vector3(-BOTTLE_BESIDE_MIDDLE_M if i == 0 else BOTTLE_BESIDE_MIDDLE_M, 0, -float(spec["size_m"][2]) * BOTTLES_BACK_SHARE))

func seat_bottle(i: int, bottle: WfGasBottle) -> void:
	bottles[i] = bottle
	bottle.reparent(model, false)
	bottle.transform = seat(i)

func show_what_is_left() -> void:
	for bottle in bottles:
		bottle.show_share(tank.fraction())

func _work_lights(root: Node3D, size: Vector3) -> void:
	for side in [-1.0, 1.0]:
		var glass := MeshInstance3D.new()
		var disc := CylinderMesh.new()
		disc.top_radius = 0.045
		disc.bottom_radius = 0.045
		disc.height = 0.02
		glass.mesh = disc
		var shine := _paint(LAMP_COLOR)
		shine.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		glass.material_override = shine
		glass.basis = Basis(Vector3.RIGHT, PI * 0.5)
		glass.position = Vector3(side * (size.x * 0.5 - CORNER_BEAM_M), size.y * 0.5 - CORNER_BEAM_M * 0.5, size.z * 0.5)
		root.add_child(glass)
	lamp.position = Vector3(0, size.y * 0.5, size.z * 0.5 + 0.3)
	lamp.basis = Basis(Vector3.UP, PI)
	lamp.spot_range = LAMP_REACH_M
	lamp.spot_angle = LAMP_CONE_DEG
	lamp.spot_angle_attenuation = 1.6
	lamp.spot_attenuation = 0.8
	lamp.light_energy = LAMP_ENERGY
	lamp.light_color = LAMP_COLOR
	lamp.visible = false
	root.add_child(lamp)

func _box(root: Node3D, size: Vector3, at: Vector3, material: Material) -> void:
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	mi.material_override = material
	mi.position = at
	root.add_child(mi)

func _paint(c: Color) -> StandardMaterial3D:
	return WfShipPaint.matt(c, 0.7)
