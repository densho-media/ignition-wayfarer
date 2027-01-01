class_name WfDroneStation
extends RefCounted
## The companion drone's place at the equipment station beside the hatch: it is taken from there onto the suit, flown back and drawn into
## its socket again, and a spacewalk's record says where it was (WfInspection, WfAirlockPassage).

var ops
var stowing := false
var _drawn_in := 1.0

func _init(o) -> void:
	ops = o

func waits_for_the_astronaut() -> bool:
	return ops.drone_parked and not ops.backpack.worn

func in_reach() -> bool:
	return ops.suit.global_position.distance_to(ops.world.station["rack"]) <= WfEvaBackpack.STATION_REACH_M

func leave_at_the_station() -> void:
	ops.undock()
	ops.park_drone()

func use() -> bool:
	if waits_for_the_astronaut():
		_take()
		return true
	if can_stow():
		_stow()
		return true
	return false

func use_label() -> String:
	if waits_for_the_astronaut():
		return "Take drone"
	return "Stow drone" if can_stow() else ""

func can_stow() -> bool:
	return ops.airlock.open_behind() and ops.docked and ops.suit.held and ops.active == "suit" and in_reach() and ops.frame_mode == "DRIFT"

func _take() -> void:
	if not in_reach():
		ops.say("The drone waits at the equipment station beside the hatch. Go back there to take it.", false)
		return
	release_from_the_socket()
	ops.dops.set_mode(WfDroneOps.Mode.RETURN_ASTRONAUT)
	ops.say("The drone leaves its socket and docks on your back. Keep hold of the rail.")

func release_from_the_socket() -> void:
	ops.drone_parked = false
	_drawn_in = 1.0
	ops._drone_passenger(false)
	ops.place_drone(ops.drone.global_transform)

func _stow() -> void:
	ops.undock()
	send_to_the_socket()

func send_to_the_socket() -> void:
	ops.dops.set_mode(WfDroneOps.Mode.RETURN_SHIP)
	stowing = true
	ops.say("The drone flies to its socket at the station.")

func step(dt: float) -> void:
	if _drawn_in < 1.0 and ops.drone_parked:
		_drawn_in = minf(1.0, _drawn_in + dt * float(ops.pkg["passage"]["drone_socket_speed_m_s"]) / WfDroneOps.SOCKET_GATE_M)
		ops.drone.global_transform = _before_the_socket.interpolate_with(in_the_socket(), smoothstep(0.0, 1.0, _drawn_in))
		return
	if not stowing:
		return
	if ops.dops.mode == WfDroneOps.Mode.RETURN_SHIP:
		return
	stowing = false
	var gate: Vector3 = ops.world.station["socket"] + ops.world.station["out"] * WfDroneOps.SOCKET_GATE_M
	if ops.dops.mode == WfDroneOps.Mode.HOLD and ops.drone.global_position.distance_to(gate) < SEEN_AT_THE_GATE_M:
		draw_in()
		ops.say("The station draws the drone into its socket.")

func draw_in() -> void:
	_before_the_socket = ops.drone.global_transform.orthonormalized()
	ops.park_drone()
	ops.drone.global_transform = _before_the_socket
	_drawn_in = 0.0

const SEEN_AT_THE_GATE_M := 0.3
var _before_the_socket := Transform3D()

func in_the_socket() -> Transform3D:
	return Transform3D(ops.world._basis_y(ops.world.rail_up), ops.world.station["socket"])

func forget() -> void:
	stowing = false
	_drawn_in = 1.0

static func kept(ops_) -> Dictionary:
	var f: Transform3D = ops_.drone.global_transform.orthonormalized()
	var q := f.basis.get_rotation_quaternion()
	return {"docked": ops_.docked, "parked": ops_.drone_parked, "drone_p": [f.origin.x, f.origin.y, f.origin.z],
		"drone_q": [q.x, q.y, q.z, q.w], "drone_kg": ops_.drone_gas.usable(), "reserve_kg": ops_.reserve.usable()}

static func give_back(ops_, was: Dictionary) -> void:
	ops_.drone_gas.draw(ops_.drone_gas.usable() - float(was["drone_kg"]))
	ops_.reserve.draw(ops_.reserve.usable() - float(was["reserve_kg"]))

## Puts the drone, docked on the suit after a start, back to where it was left.
static func place_as_left(ops_, was: Dictionary) -> void:
	if was["docked"]:
		return
	if was.get("parked", false):
		ops_.drone_station.leave_at_the_station()
		return
	ops_.undock()
	var q: Array = was["drone_q"]
	ops_.place_drone(Transform3D(Basis(Quaternion(q[0], q[1], q[2], q[3]).normalized()), WfEvaPkg.v(was["drone_p"])))
	ops_.dops.set_mode(WfDroneOps.Mode.HOLD)
