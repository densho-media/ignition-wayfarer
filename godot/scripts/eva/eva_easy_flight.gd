class_name WfEasyFlight
extends RefCounted
## The easy way to fly (docs/EVA_OPERATIONS.md "Easy and real flight", package `easy_flight`, PROTOTYPE): the stick asks for a speed along
## the view, no stick means stop, and boots switched on near the walkway bring the astronaut down. It only commands thrust; the thrusters
## are assumed `thruster_strength` times stronger than the published ones, and the gas is what that thrust burns.

static var on := true

var ops                              # WfEvaOps
var spec: Dictionary
var coasting := {"suit": false, "drone": false}      # pushed off: nothing brakes until the visitor steers

func _init(o) -> void:
	ops = o
	spec = ops.pkg["easy_flight"]

func flies(ctl: WfEvaControl) -> bool:
	return on and ctl.mode == WfEvaControl.Mode.ASSIST and ops.frame_mode == "DRIFT"

func top_speed_m_s(body: WfEvaBody) -> float:
	var wanted := float(spec["top_speed_m_s" if body == ops.suit else "drone_top_speed_m_s"])
	return minf(wanted, (body.dv_left() + body.linear_velocity.length()) * float(spec["top_speed_share_of_dv"]))

## One step: `push` is the wished direction (world, length up to 1).
func step(ctl: WfEvaControl, push: Vector3, r_in: Vector3) -> void:
	var body := ctl.body
	body.alloc.strength = float(spec["thruster_strength"]) if body == ops.suit else 1.0
	if push != Vector3.ZERO or ctl.brake:
		coasting[body.kind] = false
	elif coasting[body.kind] or ctl.hold_pos:
		ctl.step_player(Vector3.ZERO, r_in)
		return
	var wished := push * top_speed_m_s(body) * ctl.throttle
	if body == ops.suit and push == Vector3.ZERO and r_in == Vector3.ZERO and comes_down():
		wished = _landing_velocity(ctl)
	var braking_from := maxf(body.linear_velocity.length(), top_speed_m_s(body))
	ctl.step_velocity(wished, braking_from / float(spec["stop_s"]), float(spec["settle_s"]), r_in)

# ---- down to the walkway ----------------------------------------------------------------------------------------------------------------------

const UPRIGHT_COS := 0.97

func comes_down() -> bool:
	var boots: WfMagBoots = ops.suit.boots
	if not on or ops.suit.held or boots == null or not boots.armed or boots.count() > 0:
		return false
	var plate := _plate()
	return plate["on"] and plate["gap"] < float(spec["landing_from_m"])

func _plate() -> Dictionary:
	return ops.world.mag_surface(ops.suit.global_transform * ops.suit.boots.sole_local)

func _landing_velocity(ctl: WfEvaControl) -> Vector3:
	var out: Vector3 = _plate()["n"]
	var stands: Basis = ops.suit.global_transform.basis.orthonormalized()
	var ahead := stands.z - out * stands.z.dot(out)
	if ahead.length() < 0.1:
		ahead = Vector3.RIGHT - out * out.x
	ahead = ahead.normalized()
	ctl.face(Basis(out.cross(ahead), out, ahead))
	return -out * float(spec["landing_speed_m_s"]) if stands.y.dot(out) > UPRIGHT_COS else Vector3.ZERO
