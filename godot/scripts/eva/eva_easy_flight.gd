class_name WfEasyFlight
extends RefCounted
## The easy way to fly (docs/EVA_OPERATIONS.md "Easy and real flight", package `easy_flight`, PROTOTYPE): the stick asks for a speed along
## the view, no stick means stop, and boots switched on near the walkway bring the astronaut down. It only commands thrust; the thrusters
## are assumed `thruster_strength` times stronger than the published ones, the backpack heats its nitrogen so that it leaves
## `heated_exhaust_times_rated` times as fast, and the gas is what that thrust burns.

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

func exhaust_m_s(body: WfEvaBody) -> float:
	var rated := float(ops.pkg["gas"]["ve_m_s"])
	return rated * float(spec["heated_exhaust_times_rated"]) if on and body == ops.suit and ops.backpack.worn else rated

## One step: `push` is the wished direction (world, length up to 1). While the view turns the flight follows it gently: chasing every
## direction the picture sweeps through would burn the tank.
func step(ctl: WfEvaControl, push: Vector3, r_in: Vector3, view_turns := false) -> void:
	var body := ctl.body
	body.alloc.strength = float(spec["thruster_strength"]) if body == ops.suit else 1.0
	if push != Vector3.ZERO or ctl.brake:
		coasting[body.kind] = false
	elif coasting[body.kind] or ctl.hold_pos:
		ctl.step_player(Vector3.ZERO, r_in)
		return
	var wished := push * top_speed_m_s(body) * ctl.throttle
	if body == ops.suit:
		wished = _eased_now_and_then(body, wished)
	if body == ops.suit and push == Vector3.ZERO and r_in == Vector3.ZERO and comes_down():
		wished = _landing_velocity(ctl)
	var braking_from := maxf(body.linear_velocity.length(), top_speed_m_s(body))
	var accel_m_s2 := braking_from / float(spec["stop_s"])
	if push != Vector3.ZERO and view_turns:
		accel_m_s2 *= float(spec["thrust_share_while_turning"])
	ctl.step_velocity(wished, accel_m_s2, float(spec["settle_s"]), r_in)
	if body == ops.suit and _pushes_against_something(body, push):
		ctl.rest_against_it()

# ---- blocked ----------------------------------------------------------------------------------------------------------------------------------

const MOVED_BY_ITS_THRUST_SHARE := 0.3
const FAINT_THRUST_M_S2 := 0.03
const ANOTHER_WAY_COS := 0.9

var _velocity_before := Vector3.ZERO
var _asked_m_s2 := Vector3.ZERO
var _in_vain_s := 0.0
var _rests_s := 0.0
var _blocked_way := Vector3.ZERO

## Thrusters that move nothing only burn nitrogen: after `in_vain_s` they close, and open again on another way or after `rest_s`.
func _pushes_against_something(body: WfEvaBody, push: Vector3) -> bool:
	var dt := 1.0 / Engine.physics_ticks_per_second
	var gained_m_s2 := (body.linear_velocity - _velocity_before).dot(_asked_m_s2.normalized()) / dt
	var moves_nothing := body.contacts > 0 and _asked_m_s2.length() > FAINT_THRUST_M_S2 and gained_m_s2 < MOVED_BY_ITS_THRUST_SHARE * _asked_m_s2.length()
	_velocity_before = body.linear_velocity
	_asked_m_s2 = body.global_transform.basis.orthonormalized() * body.cmd_f / body.total_mass()
	if push == Vector3.ZERO or _blocked_way != Vector3.ZERO and push.normalized().dot(_blocked_way) < ANOTHER_WAY_COS:
		_rests_s = 0.0
		_in_vain_s = 0.0
		_blocked_way = Vector3.ZERO
		return false
	_rests_s = maxf(0.0, _rests_s - dt)
	if _rests_s > 0.0:
		_asked_m_s2 = Vector3.ZERO
		return true
	_in_vain_s = _in_vain_s + dt if moves_nothing else maxf(0.0, _in_vain_s - dt)
	if _in_vain_s < float(spec["in_vain_s"]):
		return false
	_in_vain_s = 0.0
	_rests_s = float(spec["rest_s"])
	_blocked_way = push.normalized()
	return true

# ---- near the ship ----------------------------------------------------------------------------------------------------------------------------

const SURFACES_IN_A_CORNER := 3
const TOUCH_MARGIN_M := 0.02
const SEEN_AHEAD_MIN_M := 0.3

const LOOK_EVERY_STEPS := 4
const STICK_MOVED_M_S := 0.3

var _sweep := PhysicsShapeQueryParameters3D.new()
var _steps_since_look := LOOK_EVERY_STEPS
var _wished_at_look := Vector3.ZERO
var _eased_at_look := Vector3.ZERO

func _eased_now_and_then(suit: WfEvaBody, wished: Vector3) -> Vector3:
	_steps_since_look += 1
	if wished == Vector3.ZERO:
		_steps_since_look = LOOK_EVERY_STEPS
		return wished
	if _steps_since_look >= LOOK_EVERY_STEPS or wished.distance_to(_wished_at_look) > STICK_MOVED_M_S:
		_steps_since_look = 0
		_wished_at_look = wished
		_eased_at_look = _eased_towards_surfaces(suit, wished)
	return _eased_at_look

## The wished velocity, slowed towards each surface ahead as far as braking needs and free along it: the astronaut glides over the hull.
func _eased_towards_surfaces(suit: WfEvaBody, wished: Vector3) -> Vector3:
	var space := suit.get_world_3d().direct_space_state
	_sweep.collision_mask = WfEvaWorld.LAYER_WORLD
	for i in SURFACES_IN_A_CORNER:
		var ahead := _surface_ahead(space, wished)
		if ahead.is_empty() or ahead["normal"] == Vector3.ZERO:
			break
		var out: Vector3 = ahead["normal"]
		var nearing := -wished.dot(out)
		var allowed := _speed_that_stops_in(ahead["free_m"] * nearing / wished.length())
		if nearing <= allowed:
			break
		wished += out * (nearing - allowed)
	var left := _surface_ahead(space, wished)
	return wished if left.is_empty() else wished.limit_length(_speed_that_stops_in(left["free_m"]))

func _speed_that_stops_in(distance_m: float) -> float:
	var braked := sqrt(2.0 * float(spec["nearing_m_s2"]) * maxf(0.0, distance_m))
	return maxf(float(spec["touch_speed_m_s"]), minf(braked, distance_m / float(spec["nearing_s"])))

## The first solid that the suit or the backpack would meet on the way needed to stop: {} when that way is free.
func _surface_ahead(space: PhysicsDirectSpaceState3D, velocity: Vector3) -> Dictionary:
	if velocity.is_zero_approx():
		return {}
	var seen_m := SEEN_AHEAD_MIN_M + velocity.length_squared() / (2.0 * float(spec["nearing_m_s2"]))
	_sweep.motion = velocity.normalized() * seen_m
	var first := PackedFloat32Array([1.0, 1.0])
	var meets: CollisionShape3D = null
	for solid: CollisionShape3D in [ops.suit_solid, ops.backpack.contact]:
		if solid.disabled or not solid.is_inside_tree():
			continue
		_place_sweep(solid, 0.0, 0.0)
		var free_share := space.cast_motion(_sweep)
		if free_share[0] < first[0]:
			first = free_share
			meets = solid
	if meets == null:
		return {}
	_place_sweep(meets, first[1], TOUCH_MARGIN_M)
	return {"free_m": first[0] * seen_m, "normal": space.get_rest_info(_sweep).get("normal", Vector3.ZERO)}

func _place_sweep(solid: CollisionShape3D, share: float, margin_m: float) -> void:
	_sweep.shape = solid.shape
	_sweep.margin = margin_m
	_sweep.transform = solid.global_transform.translated(_sweep.motion * share)

# ---- down to the walkway ----------------------------------------------------------------------------------------------------------------------

const UPRIGHT_COS := 0.97

func comes_down() -> bool:
	var boots: WfMagBoots = ops.suit.boots
	if not on or ops.suit.held or boots == null or not boots.armed or boots.count() > 0:
		return false
	return over_the_walkway()

func over_the_walkway() -> bool:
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
