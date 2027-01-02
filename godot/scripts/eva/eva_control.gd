class_name WfEvaControl
extends RefCounted
## Flight control of one EVA body (EVA-OPS-001). It only ever writes the body's commanded force and torque (body frame); the allocator
## turns them into valve duties and the body burns the gas they need. So every correction, including assisted braking, attitude hold,
## position keeping and every autopilot move, is real thrust with a real gas cost. MANUAL passes the player's stick straight to the
## valves (full axis authority at full deflection); ASSIST adds rate damping and, with the stick centred, attitude hold, braking and
## position keeping relative to the ship (or to a moving target). Gains are the PROTOTYPE values of data/eva_ops.toml [assist].

enum Mode { MANUAL, ASSIST }

var body: WfEvaBody
var mode := Mode.ASSIST
var g: Dictionary                    # [assist]
var rate_max := 0.25                 # rad/s at full stick (assisted)
var throttle := 1.0                  # fine control scales the stick
var attitude_hold := true
var brake := false                   # assisted: null the velocity relative to the reference
var hold_pos := false                # assisted: keep station at hold_point
var hold_point := Vector3.ZERO
var ref_vel := Vector3.ZERO          # reference velocity (ship frame: zero; a target body's velocity when matching it)
var _hold_basis := Basis.IDENTITY
var _hold_rate := INF
var _had_rot := true

func _init(b: WfEvaBody, assist: Dictionary, rate := 0.25) -> void:
	body = b
	g = assist
	rate_max = rate
	_hold_basis = b.global_transform.basis.orthonormalized()

## Player step: t_in and r_in are stick values in [-1, 1] per body axis (translation x y z, rotation about x y z).
func step_player(t_in: Vector3, r_in: Vector3) -> void:
	if body.alloc == null:
		return
	body.cmd_f = _stick_force(t_in)
	body.cmd_t = _stick_torque(r_in)

## Thrust toward a velocity (world) with no more than this acceleration; the turn stick acts as assisted.
func step_velocity(v_wished: Vector3, accel_max_m_s2: float, settle_s: float, r_in: Vector3) -> void:
	if body.alloc == null:
		return
	var dv := v_wished - body.linear_velocity
	if dv.length() < float(g["deadband_m_s"]):
		dv = Vector3.ZERO
	var force := (dv / settle_s).limit_length(accel_max_m_s2) * body.total_mass()
	body.cmd_f = body.global_transform.basis.orthonormalized().transposed() * force
	body.cmd_t = _stick_torque(r_in)

func rest_against_it() -> void:
	idle()
	body.cmd_t = rate_torque(Vector3.ZERO)

## The stick values that push the body exactly along `push` (world, length up to 1) with the thrust its axes have.
func stick_along(push: Vector3) -> Vector3:
	var along := body.global_transform.basis.orthonormalized().transposed() * push
	if body.alloc == null or along.length() < 0.01:
		return Vector3.ZERO
	var limit := body.alloc.force_limit(along)
	var most := INF                       # N per unit of `along`
	for i in 3:
		if absf(along[i]) > 1e-3:
			most = minf(most, limit[i] / absf(along[i]))
	var force := along * most * minf(1.0, along.length())
	return Vector3(force.x / maxf(limit.x, 1e-6), force.y / maxf(limit.y, 1e-6), force.z / maxf(limit.z, 1e-6))

func _stick_force(t_in: Vector3) -> Vector3:
	var limit := body.alloc.force_limit(t_in)
	if mode == Mode.ASSIST and t_in.length() < 0.01:
		if hold_pos:
			return position_force(hold_point, ref_vel)
		if brake:
			return velocity_force(ref_vel)
	return t_in * limit * throttle

func _stick_torque(r_in: Vector3) -> Vector3:
	if mode == Mode.MANUAL:
		_had_rot = true
		return r_in * body.alloc.torque_limit(r_in) * throttle
	if r_in.length() > 0.01:
		_had_rot = true
		_hold_rate = INF
		return rate_torque(r_in * rate_max * throttle)
	if not attitude_hold:
		return rate_torque(Vector3.ZERO)
	if not _had_rot:
		return attitude_torque(_hold_basis, _hold_rate)
	# hold the attitude reached once the rates have been damped
	if body.angular_velocity.length() < float(g["deadband_rad_s"]) * 3.0:
		_hold_basis = body.global_transform.basis.orthonormalized()
		_had_rot = false
	return rate_torque(Vector3.ZERO)

func idle() -> void:
	body.cmd_f = Vector3.ZERO
	body.cmd_t = Vector3.ZERO

## Torque (body frame) that drives the body rate to w_des_body within the rate-damping time, limited by the axis authority.
func rate_torque(w_des_body: Vector3) -> Vector3:
	var r := body.global_transform.basis.orthonormalized()
	var w_b := r.transposed() * body.angular_velocity
	var err := w_des_body - w_b
	if err.length() < float(g["deadband_rad_s"]) and w_des_body.length() < 1e-6:
		return Vector3.ZERO
	var t := body.inertia_t * err / float(g["rate_damp_s"])
	return clamp_t(t)

## Torque that turns the body to `target` (world basis): a rate command proportional to the rotation error.
func attitude_torque(target: Basis, turn_rate := INF) -> Vector3:
	var r := body.global_transform.basis.orthonormalized()
	var q := Quaternion(r.transposed() * target.orthonormalized())       # rotation from the body to the target, body frame
	if q.w < 0.0:
		q = -q
	var axis := Vector3(q.x, q.y, q.z)
	var s := axis.length()
	var ang := 2.0 * atan2(s, q.w)
	var w_des := Vector3.ZERO
	if s > 1e-9 and ang > 0.004:
		w_des = axis / s * minf(ang / float(g["attitude_hold_s"]), rate_max if turn_rate == INF else turn_rate)
	return rate_torque(w_des)

## Force (body frame) that brings the velocity to v_ref (world) within the brake time.
func velocity_force(v_ref: Vector3) -> Vector3:
	var dv := v_ref - body.linear_velocity
	if dv.length() < float(g["deadband_m_s"]):
		return Vector3.ZERO
	var f_w := dv * body.total_mass() / float(g["brake_s"])
	return clamp_f(body.global_transform.basis.orthonormalized().transposed() * f_w)

## Force that keeps station at p (world), moving with v_ref.
func position_force(p: Vector3, v_ref: Vector3) -> Vector3:
	var e := p - body.global_position
	var tau := float(g["hold_position_s"])
	var v_des := v_ref + e / tau
	if v_des.distance_to(v_ref) > 0.3:
		v_des = v_ref + (v_des - v_ref).normalized() * 0.3
	return velocity_force(v_des)

func clamp_f(f_b: Vector3) -> Vector3:
	var l := body.alloc.force_limit(f_b)
	return Vector3(clampf(f_b.x, -l.x, l.x), clampf(f_b.y, -l.y, l.y), clampf(f_b.z, -l.z, l.z))

func clamp_t(t_b: Vector3) -> Vector3:
	var l := body.alloc.torque_limit(t_b) * body.alloc.strength
	return Vector3(clampf(t_b.x, -l.x, l.x), clampf(t_b.y, -l.y, l.y), clampf(t_b.z, -l.z, l.z))

## Smallest pure force authority of the configuration (N): what braking can count on along any axis.
func min_force() -> float:
	var a := body.alloc
	var m := INF
	for ax in ["+Fx", "-Fx", "+Fy", "-Fy", "+Fz", "-Fz"]:
		m = minf(m, a.authority(ax))
	return m

## Autopilot step towards p_goal (world), arriving with v_goal, nose (-Z) along `face` (world, or zero to keep pointing at the goal).
## The approach speed follows the braking the configuration can actually do: v = sqrt(2 a d) with a = brake_fraction x min authority / m.
func step_goto(p_goal: Vector3, v_goal: Vector3, face: Vector3, v_max: float, up_hint := Vector3.UP) -> float:
	var e := p_goal - body.global_position
	var d := e.length()
	var sp := minf(v_max, sqrt(2.0 * braking_m_s2() * d))
	var v_des := v_goal + (e / d * sp if d > 1e-4 else Vector3.ZERO)
	track(v_des, face if face.length() > 0.01 else (e if d > 0.5 else Vector3.ZERO), up_hint)
	return d

func braking_m_s2() -> float:
	return float(g["autopilot_brake_fraction"]) * min_force() / body.total_mass()

## Thrust toward a velocity (world) with the nose (-Z) along `fwd`; zero keeps the present attitude.
func track(v_des: Vector3, fwd: Vector3, up_hint: Vector3) -> void:
	var dv := v_des - body.linear_velocity
	var f_w := Vector3.ZERO
	if dv.length() > float(g["deadband_m_s"]) * 0.5:
		f_w = dv * body.total_mass() / maxf(0.6, float(g["brake_s"]) * 0.5)
	body.cmd_f = clamp_f(body.global_transform.basis.orthonormalized().transposed() * f_w)
	if fwd.length() > 0.01:
		var z := -fwd.normalized()
		var up := up_hint
		if absf(z.dot(up)) > 0.95:
			up = Vector3.RIGHT if absf(z.x) < 0.9 else Vector3.UP
		var x := up.cross(z).normalized()
		var y := z.cross(x)
		body.cmd_t = attitude_torque(Basis(x, y, z))
	else:
		body.cmd_t = rate_torque(Vector3.ZERO)

## Assisted: turn to this attitude and hold it until the stick asks for something else.
func face(target: Basis, turn_rate := INF) -> void:
	_hold_rate = turn_rate
	_hold_basis = target.orthonormalized()
	_had_rot = false
