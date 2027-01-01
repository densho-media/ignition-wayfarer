class_name WfTransportJets
extends WfThrusterJets
## The nitrogen the transport drone blows out: each nozzle opens as far as it helps the push or the turn that the flight asks for now.

const TURN_JETS_OPEN := 0.35
const REACH_M := 2.6
const WIDTH_AT_END_M := 0.55

var _flight: WfTransportFlight
var _pushes: Array = []
var _turns: Array = []

func _init(flight: WfTransportFlight, nozzles: Array) -> void:
	super()
	_flight = flight
	material_override.set_shader_parameter("reach_m", REACH_M)
	material_override.set_shader_parameter("radius_at_end_m", WIDTH_AT_END_M)
	lay_out(nozzles.map(func(n): return n["p"]), nozzles.map(func(n): return n["e"]))
	custom_aabb = custom_aabb.grow(REACH_M)
	for nozzle in nozzles:
		var push: Vector3 = -nozzle["e"]
		_pushes.append(push)
		_turns.append((nozzle["p"] as Vector3).cross(push).normalized())

func _process(dt: float) -> void:
	for i in open.size():
		var helps := maxf(_flight.thrust_share.dot(_pushes[i]), 0.0) + TURN_JETS_OPEN * maxf(_flight.turn_share.dot(_turns[i]), 0.0)
		open[i] = clampf(helps, 0.0, 1.0)
	super(dt)
