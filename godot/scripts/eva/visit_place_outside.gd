class_name WfVisitPlaceOutside
extends RefCounted
## Where the astronaut with the flight backpack was when the page closed (#442), kept with the stops seen outside. A visitor who opens the
## spacewalk again goes on there, at rest and with the gas they had left; where the ship now stands in the way, before the hatch.

const BODY_RADIUS_M := 0.6
const CLEAR_OF_HAZARDS_M := 1.0

static func of(ops: WfEvaOps) -> Dictionary:
	if ops.start_kind != "TOUR" or not ops.backpack.worn or ops.airlock.inside() or ops.scenario.running or ops.transport.engaged() or not WfAssignments.under_way() == "" and not WfStormPractice.under_way():
		return {}
	var frame := ops.suit_frame().orthonormalized()
	var turned := frame.basis.get_rotation_quaternion()
	return {"p": [frame.origin.x, frame.origin.y, frame.origin.z], "q": [turned.x, turned.y, turned.z, turned.w],
		"gas_kg": ops.backpack.tank.usable(), "reserve_kg": ops.reserve.usable()}

static func goes_on() -> bool:
	return (WfSession.goes_on_in == "exterior" or WfStormPractice.under_way()) and WfSession.spacewalk.has("at")

static func take_up(ops: WfEvaOps, at: Dictionary) -> void:
	var q: Array = at["q"]
	var place := WfEvaPkg.v(at["p"])
	ops.let_go_for_flight()
	ops.place_suit(Transform3D(Basis(Quaternion(q[0], q[1], q[2], q[3]).normalized()), place))
	ops.backpack.tank.draw(ops.backpack.tank.usable() - float(at["gas_kg"]))
	ops.reserve.draw(ops.reserve.usable() - float(at["reserve_kg"]))
	ops.tour.go_on_from_here()
	for frame in 2:
		await ops.get_tree().physics_frame
	if not _is_free(ops, place):
		ops.tour.wait_before_the_hatch()

static func _is_free(ops: WfEvaOps, place: Vector3) -> bool:
	return WfFlightTube.is_free(ops.get_world_3d().direct_space_state, place, place + ops.suit_frame().basis.y * ops.body_offset().y, BODY_RADIUS_M, WfEvaWorld.LAYER_WORLD) \
		and ops.world.hazard_at(place, CLEAR_OF_HAZARDS_M, false).is_empty()
