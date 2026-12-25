class_name WfFlightModel
extends RefCounted
## WF-9 (#93): the ship's flight state in the runtime, ported from the #88 headless study (lab/studies/flight-state) and fed only by
## data/simulations/wf_flight_v1.json (generated/wf_flight_v1.json in the package). One authoritative state on one mission clock; any
## perspective samples it. Kept apart as in #88:
##  - the physics grid: Runge-Kutta-Nystroem steps to the next multiple of 60 s from the epoch, or of STRIDE_S where the plan or a coast
##    flies through slowly varying gravity (#185), split only at plan boundaries and commands; the presentation samples between knots
##    (cubic Hermite), so time warp changes how far each frame advances, never the physics;
##  - the authoritative frame: heliocentric ecliptic J2000, metres, float64 (GDScript float), never Vector3 (float32) until a position
##    is relative to the ship (the floating origin);
##  - the helm's commands: they act from the next whole second of mission time, where the step under way is cut, and are logged with
##    that time, so the same commands give the same flight at any warp, in any perspective, after a reload.
## Planets are the scenario's Kepler orbits (REFERENCE elements); the ship a point mass with the released mass, thrust and exhaust
## speed (SOURCE). Throttle range, course steps, the guidance law and the warp steps are PROTOTYPE helm choices.

const PATH := "res://generated/wf_flight_v1.json"
const WARPS := [1.0, 10.0, 100.0, 1000.0, 10000.0, 100000.0]
const MAX_STEPS_PER_TICK := 48          # physics steps one 60 Hz tick may integrate; beyond it the clock lags (effective warp shown)
const BODY_NAMES := ["EARTH", "MARS", "JUPITER"]
const STRIDE_S := 600.0
const STRIDE_MAX_FIELD_ANGLE_RAD := 0.002
const COMMAND_GRID_S := 1.0
const ELEMENTS_PER_BODY := 12

var sc := {}
var ok := false
var h := 60.0
var gm_sun := 0.0
var c_light := 299792458.0
var thrust_n := 0.0
var mdot := 0.0
var m_dry := 0.0
var bodies: Array = []                  # [{name, a, e, n, M0, P[3], Q[3], gm, soi, radius}]
var cuts := PackedFloat64Array()        # plan boundaries (s)
var plan := {}

# authoritative state
var t := 0.0                            # integrated grid time (s from the epoch), always >= met
var s := PackedFloat64Array()           # x y z vx vy vz (HCI) m_kg dv_thrust tau
var prev_t := 0.0
var prev_s := PackedFloat64Array()      # the knot before t (presentation interpolates prev -> current)
var met := 0.0                          # mission time shown (s from the epoch)
var warp_i := 0                         # index into WARPS
var lag_ticks := 0                      # ticks the step budget held the clock back (effective warp below the set one)
# helm
var mode := "PLAN"                      # PLAN: the #88 burns | GUIDE: fly to the arrival point | ORBIT: engines safed after arrival
var throttle := 1.0                     # 0..1 of the verified thrust at constant exhaust speed (PROTOTYPE range)
var yaw_deg := 0.0                      # course offset of the burn direction about the ecliptic pole
var pitch_deg := 0.0                    # course offset out of the ecliptic
var deviated := false                   # a throttle or course change left the #88 plan
var log: Array = []                     # [[t_applied, what, value]] every command, at the grid time it acts from
var ghost: WfFlightModel = null         # the untouched #88 plan, from the first deviation on (off-nominal distance)
var last_thrust := 0.0                  # throttle of the last integrated step (0 = engines off)
var last_dir := PackedFloat64Array([1, 0, 0])
var steps_total := 0
var arrival_s := PackedFloat64Array()   # the state at the arrival time (what the plan or the guidance aimed for)
var step_us := 0.0                      # mean microseconds per physics step (this device)
var _elements := PackedFloat64Array()
var _planets_t := NAN
var _planets_at_t := PackedFloat64Array()
var _gx := 0.0
var _gy := 0.0
var _gz := 0.0
var _field_rate_sq := 0.0
var _potential := 0.0
var _bcache := {}                       # body index -> [t, x, y, z, vx, vy, vz] (the last few times)

static func load_scenario() -> Dictionary:
	for p in [PATH, ProjectSettings.globalize_path("res://").path_join("../data/simulations/wf_flight_v1.json")]:
		if FileAccess.file_exists(p):
			var d = JSON.parse_string(FileAccess.get_file_as_string(p))
			if d is Dictionary:
				return d
	return {}

func setup(scenario: Dictionary) -> WfFlightModel:
	sc = scenario
	ok = not sc.is_empty()
	if not ok:
		return self
	h = float(sc["plan"]["step_s"])
	gm_sun = float(sc["constants"]["gm_sun"])
	c_light = float(sc["constants"]["c"])
	thrust_n = float(sc["ship"]["thrust_n"])
	mdot = float(sc["ship"]["mdot_kg_s"])
	m_dry = float(sc["ship"]["dry_kg"])
	plan = sc["plan"]
	bodies.clear()
	for n in BODY_NAMES:
		var b: Dictionary = sc["bodies"][n]
		bodies.append({"name": n, "a": float(b["a_m"]), "e": float(b["e"]), "n": float(b["n_rad_s"]), "M0": float(b["M0_rad"]),
			"P": PackedFloat64Array(b["P"]), "Q": PackedFloat64Array(b["Q"]), "gm": float(b["gm"]), "soi": float(b["soi_m"]),
			"radius": float(b["radius_m"])})
	_elements.clear()
	for b in bodies:
		_elements.append_array(PackedFloat64Array([b["a"], b["e"], b["n"], b["M0"], b["a"] * sqrt(1.0 - b["e"] * b["e"])]))
		_elements.append_array(b["P"])
		_elements.append_array(b["Q"])
		_elements.append(b["gm"])
	var cs := {}
	for p in plan["phases"]:
		cs[float(p["t0"])] = true
		cs[float(p["t1"])] = true
	var ks := cs.keys()
	ks.sort()
	cuts = PackedFloat64Array(ks)
	reset()
	return self

func reset() -> void:
	var d: Dictionary = plan["departure"]
	s = PackedFloat64Array([d["r"][0], d["r"][1], d["r"][2], d["v"][0], d["v"][1], d["v"][2], d["m_kg"], 0.0, 0.0])
	t = 0.0
	prev_t = 0.0
	prev_s = s.duplicate()
	met = 0.0
	mode = "PLAN"
	throttle = 1.0
	yaw_deg = 0.0
	pitch_deg = 0.0
	deviated = false
	log.clear()
	ghost = null
	last_thrust = 0.0
	last_dir = PackedFloat64Array([1, 0, 0])
	arrival_s = PackedFloat64Array()
	lag_ticks = 0

func copy() -> WfFlightModel:
	var m := WfFlightModel.new()
	m.sc = sc; m.ok = ok; m.h = h; m.gm_sun = gm_sun; m.c_light = c_light; m.thrust_n = thrust_n; m.mdot = mdot; m.m_dry = m_dry
	m.bodies = bodies; m._elements = _elements; m.cuts = cuts; m.plan = plan
	m.t = t; m.s = s.duplicate(); m.prev_t = prev_t; m.prev_s = prev_s.duplicate(); m.met = met; m.warp_i = warp_i
	m.arrival_s = arrival_s.duplicate(); m.mode = mode; m.throttle = throttle; m.yaw_deg = yaw_deg; m.pitch_deg = pitch_deg; m.deviated = deviated; m.log = log.duplicate(true)
	return m

# ------------------------------------------------------------------------------------------------------------------------ ephemeris
## A planet's heliocentric state at mission time tt: [x, y, z, vx, vy, vz] (Kepler orbit osculating at the epoch, as #88).
func body_state(i: int, tt: float) -> PackedFloat64Array:
	var c = _bcache.get(str(i) + ":" + str(tt))
	if c != null:
		return c
	var b: Dictionary = bodies[i]
	var e: float = b["e"]
	var M := fposmod(float(b["M0"]) + float(b["n"]) * tt, TAU)
	var E := M if e < 0.8 else PI
	for _k in 50:
		var dE := (E - e * sin(E) - M) / (1.0 - e * cos(E))
		E -= dE
		if absf(dE) < 1e-15:
			break
	var cE := cos(E)
	var sE := sin(E)
	var a: float = b["a"]
	var bb := a * sqrt(1.0 - e * e)
	var x := a * (cE - e)
	var y := bb * sE
	var Ed := float(b["n"]) / (1.0 - e * cE)
	var vx := -a * sE * Ed
	var vy := bb * cE * Ed
	var P: PackedFloat64Array = b["P"]
	var Q: PackedFloat64Array = b["Q"]
	var out := PackedFloat64Array([P[0] * x + Q[0] * y, P[1] * x + Q[1] * y, P[2] * x + Q[2] * y,
		P[0] * vx + Q[0] * vy, P[1] * vx + Q[1] * vy, P[2] * vx + Q[2] * vy])
	if _bcache.size() > 48:
		_bcache.clear()
	_bcache[str(i) + ":" + str(tt)] = out
	return out

# ------------------------------------------------------------------------------------------------------------------------- dynamics
func _planets(tt: float) -> PackedFloat64Array:
	if tt == _planets_t:
		return _planets_at_t
	var out := PackedFloat64Array()
	out.resize(9)
	var j := 0
	for i in range(0, _elements.size(), ELEMENTS_PER_BODY):
		var e := _elements[i + 1]
		var M := fposmod(_elements[i + 3] + _elements[i + 2] * tt, TAU)
		var E := M + e * sin(M) * (1.0 + e * cos(M))
		E -= (E - e * sin(E) - M) / (1.0 - e * cos(E))
		E -= (E - e * sin(E) - M) / (1.0 - e * cos(E))
		var x := _elements[i] * (cos(E) - e)
		var y := _elements[i + 4] * sin(E)
		out[j] = _elements[i + 5] * x + _elements[i + 8] * y
		out[j + 1] = _elements[i + 6] * x + _elements[i + 9] * y
		out[j + 2] = _elements[i + 7] * x + _elements[i + 10] * y
		j += 3
	_planets_t = tt
	_planets_at_t = out
	return out

func _evaluate_gravity(tt: float, x: float, y: float, z: float) -> void:
	var p := _planets(tt)
	var d2 := x * x + y * y + z * z
	var d := sqrt(d2)
	var k := gm_sun / (d2 * d)
	var ax := -k * x
	var ay := -k * y
	var az := -k * z
	var rate_sq := k
	var phi := -gm_sun / d
	var gm_at := ELEMENTS_PER_BODY - 1
	for j in range(0, 9, 3):
		var dx := x - p[j]
		var dy := y - p[j + 1]
		var dz := z - p[j + 2]
		d2 = dx * dx + dy * dy + dz * dz
		d = sqrt(d2)
		var gm := _elements[gm_at]
		gm_at += ELEMENTS_PER_BODY
		k = gm / (d2 * d)
		ax -= k * dx
		ay -= k * dy
		az -= k * dz
		rate_sq += k
		phi -= gm / d
	_gx = ax
	_gy = ay
	_gz = az
	_field_rate_sq = rate_sq
	_potential = phi

## Classical Runge-Kutta-Nystroem, order 4, three force evaluations: gravity and thrust depend on time and place, not on velocity.
## The gravity at the start of the step is the last one evaluated.
func _integrate(tt: float, y: PackedFloat64Array, dt: float, u: PackedFloat64Array, thr: float) -> PackedFloat64Array:
	var x0 := y[0]
	var y0 := y[1]
	var z0 := y[2]
	var vx := y[3]
	var vy := y[4]
	var vz := y[5]
	var half := 0.5 * dt
	var flow := mdot * thr
	var thrust_1 := thrust_n * thr / y[6]
	var thrust_2 := thrust_n * thr / (y[6] - flow * half)
	var thrust_3 := thrust_n * thr / (y[6] - flow * dt)
	var ux := u[0]
	var uy := u[1]
	var uz := u[2]
	var ax1 := _gx + thrust_1 * ux
	var ay1 := _gy + thrust_1 * uy
	var az1 := _gz + thrust_1 * uz
	var phi_1 := _potential
	var q := 0.5 * half * half
	_evaluate_gravity(tt + half, x0 + half * vx + q * ax1, y0 + half * vy + q * ay1, z0 + half * vz + q * az1)
	var ax2 := _gx + thrust_2 * ux
	var ay2 := _gy + thrust_2 * uy
	var az2 := _gz + thrust_2 * uz
	var phi_2 := _potential
	q = 0.5 * dt * dt
	_evaluate_gravity(tt + dt, x0 + dt * vx + q * ax2, y0 + dt * vy + q * ay2, z0 + dt * vz + q * az2)
	var phi_3 := _potential
	var q1 := dt * dt / 6.0
	var q2 := dt * dt / 3.0
	var w1 := dt / 6.0
	var w2 := 2.0 * dt / 3.0
	var vx3 := vx + w1 * (ax1 + _gx + thrust_3 * ux) + w2 * ax2
	var vy3 := vy + w1 * (ay1 + _gy + thrust_3 * uy) + w2 * ay2
	var vz3 := vz + w1 * (az1 + _gz + thrust_3 * uz) + w2 * az2
	var vx2 := vx + 0.5 * half * (ax1 + ax2)
	var vy2 := vy + 0.5 * half * (ay1 + ay2)
	var vz2 := vz + 0.5 * half * (az1 + az2)
	var clock_1 := phi_1 - 0.5 * (vx * vx + vy * vy + vz * vz)
	var clock_2 := phi_2 - 0.5 * (vx2 * vx2 + vy2 * vy2 + vz2 * vz2)
	var clock_3 := phi_3 - 0.5 * (vx3 * vx3 + vy3 * vy3 + vz3 * vz3)
	return PackedFloat64Array([
		x0 + dt * vx + q1 * ax1 + q2 * ax2, y0 + dt * vy + q1 * ay1 + q2 * ay2, z0 + dt * vz + q1 * az1 + q2 * az2, vx3, vy3, vz3,
		y[6] - flow * dt, y[7] + w1 * (thrust_1 + thrust_3) + w2 * thrust_2,
		y[8] + dt + (w1 * (clock_1 + clock_3) + w2 * clock_2) / (c_light * c_light)])

# -------------------------------------------------------------------------------------------------------------------------- the plan
func phase_at(tt: float) -> Dictionary:
	for p in plan["phases"]:
		if float(p["t0"]) <= tt and tt < float(p["t1"]):
			return p
	return {"phase": "ORBIT" if mode == "ORBIT" or tt >= float(plan["t_arr"]) else "COAST", "t0": tt, "t1": INF, "burning": false}

## The command for the step [tt, tt + dt]: [direction (HCI unit), throttle]. PLAN flies the #88 burns with the helm's throttle and
## course offset; GUIDE flies the zero-effort-miss law to the #88 arrival point at the #88 arrival time; ORBIT keeps the engines safe.
func command(tt: float, dt: float, y: PackedFloat64Array) -> Array:
	var t_arr := float(plan["t_arr"])
	if mode == "ORBIT" or tt >= t_arr:
		return [last_dir, 0.0]
	if mode == "GUIDE":
		return _guide(tt, y)
	var p := phase_at(tt + 0.5 * dt)
	match str(p["phase"]):
		"BURN_1":
			return [_offset(PackedFloat64Array(plan["u1"])), throttle]
		"BURN_2":
			return [_offset(PackedFloat64Array(plan["u2"])), throttle]
	return [last_dir, 0.0]

func _offset(u: PackedFloat64Array) -> PackedFloat64Array:
	if yaw_deg == 0.0 and pitch_deg == 0.0:
		return u
	var yw := deg_to_rad(yaw_deg)
	var x := u[0] * cos(yw) - u[1] * sin(yw)
	var y := u[0] * sin(yw) + u[1] * cos(yw)
	var z := u[2]
	# pitch: tilt toward the ecliptic pole about the horizontal axis perpendicular to the burn
	var hz := sqrt(x * x + y * y)
	var el := atan2(z, hz) + deg_to_rad(pitch_deg)
	var az := atan2(y, x)
	return PackedFloat64Array([cos(el) * cos(az), cos(el) * sin(az), sin(el)])

## E-guidance (fixed arrival time, zero-effort miss and velocity, gravity held at its value at the start of the step, the last one evaluated): a = 6 ZEM / tgo^2 - 2 ZEV / tgo,
## along a, at |a| / a_max of full thrust. It flies through the last step (tgo down to one step), which closes to < 1 m and mm/s.
func _guide(tt: float, y: PackedFloat64Array) -> Array:
	var tgo := float(plan["t_arr"]) - tt
	if tgo < 0.5 * h:
		return [last_dir, 0.0]
	var g := PackedFloat64Array([_gx, _gy, _gz])
	var rT: Array = plan["target"]["r"]
	var vT: Array = plan["target"]["v"]
	var a := PackedFloat64Array([0, 0, 0])
	for i in 3:
		var zem := float(rT[i]) - (y[i] + y[3 + i] * tgo + 0.5 * g[i] * tgo * tgo)
		var zev := float(vT[i]) - (y[3 + i] + g[i] * tgo)
		a[i] = 6.0 * zem / (tgo * tgo) - 2.0 * zev / tgo
	var an := sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
	if an < 1e-12:
		return [last_dir, 0.0]
	return [PackedFloat64Array([a[0] / an, a[1] / an, a[2] / an]), minf(1.0, an / (thrust_n / y[6]))]

func _grid_after(tt: float, spacing: float) -> float:
	return (floorf(tt / spacing + 1e-9) + 1.0) * spacing

## Guidance steers every 60 s, and the last stride before the arrival stays fine so that the arrival is announced on time.
func _may_stride() -> bool:
	return mode != "GUIDE" and _field_rate_sq * STRIDE_S * STRIDE_S <= STRIDE_MAX_FIELD_ANGLE_RAD * STRIDE_MAX_FIELD_ANGLE_RAD \
		and s[6] - mdot * STRIDE_S > m_dry and (mode == "ORBIT" or t + STRIDE_S < float(plan["t_arr"]))

func _next_knot() -> float:
	var tn := _grid_after(t, STRIDE_S if _may_stride() else h)
	for c in cuts:
		if c > t + 1e-9 and c < tn:
			return c
	return tn

## One physics step from t to the next grid point or plan boundary.
func step() -> void:
	_evaluate_gravity(t, s[0], s[1], s[2])
	var tn := _next_knot()
	var cmd := command(t, tn - t, s)
	var thr: float = cmd[1]
	if s[6] <= m_dry:
		thr = 0.0
	prev_t = t
	prev_s = s
	s = _integrate(t, s, tn - t, cmd[0], thr)
	t = tn
	last_thrust = thr
	if thr > 0.0:
		last_dir = cmd[0]
	if mode != "ORBIT" and t >= float(plan["t_arr"]):
		mode = "ORBIT"
		arrival_s = s.duplicate()
		log.append([t, "mode", "ORBIT"])
	steps_total += 1

## Ends the step under way at the next whole second after the time shown, still flown as commanded before, so that a new command acts there.
func _cut_step_for_command() -> void:
	var t_command := ceilf(met / COMMAND_GRID_S) * COMMAND_GRID_S
	if mode == "ORBIT" or t_command <= prev_t or t_command >= t:
		return
	_evaluate_gravity(prev_t, prev_s[0], prev_s[1], prev_s[2])
	s = _integrate(prev_t, prev_s, t_command - prev_t, last_dir, last_thrust)
	t = t_command

## Advance the integration so that the knot after `to` exists (presentation interpolates); returns steps taken.
func advance_to(to: float, budget := 1 << 30) -> int:
	var n := 0
	var t0 := Time.get_ticks_usec()
	while t < to and n < budget:
		step()
		n += 1
	if n > 0:
		step_us = 0.9 * step_us + 0.1 * (Time.get_ticks_usec() - t0) / float(n) if step_us > 0.0 else (Time.get_ticks_usec() - t0) / float(n)
	if ghost != null:
		ghost.advance_to(minf(to, t), budget)
	return n

## One 60 Hz tick of the session: the mission clock moves dt x warp, held back only by the per-tick step budget.
func tick(dt: float) -> void:
	if not ok:
		return
	var want: float = met + dt * warp()
	advance_to(want, MAX_STEPS_PER_TICK)
	if t < want:
		lag_ticks += 1
		met = t if t > prev_t else want
		met = minf(want, t)
	else:
		met = want
	if ghost != null:
		ghost.met = met

# ---------------------------------------------------------------------------------------------------------------------------- helm
## A helm command: it acts from the next whole second of mission time (time t once the step under way is cut). Returns a short line for the HUD.
func command_helm(what: String, value = null) -> String:
	var line := ""
	match what:
		"throttle":
			var v := clampf(snappedf(float(value), 0.05), 0.0, 1.0)
			if v == throttle:
				return ""
			_deviate()
			_cut_step_for_command()
			throttle = v
			line = "Throttle %d %%" % roundi(throttle * 100.0)
		"yaw":
			_deviate()
			_cut_step_for_command()
			yaw_deg = clampf(yaw_deg + float(value), -30.0, 30.0)
			line = "Course %+.0f° yaw" % yaw_deg
		"pitch":
			_deviate()
			_cut_step_for_command()
			pitch_deg = clampf(pitch_deg + float(value), -30.0, 30.0)
			line = "Course %+.0f° pitch" % pitch_deg
		"guide":
			if mode == "ORBIT":
				return "Arrived: engines safe."
			_cut_step_for_command()
			mode = "GUIDE"
			line = "Guidance to the Mars arrival point at T+%s" % met_text(float(plan["t_arr"]))
		"plan":
			if mode == "ORBIT":
				return "Arrived: engines safe."
			_cut_step_for_command()
			mode = "PLAN"
			line = "Flying the plan's burns"
		"warp":
			return _set_warp(int(value))
	log.append([t, what, value if what != "throttle" else throttle])
	log = log.slice(-200)
	return line

func _deviate() -> void:
	if not deviated:
		deviated = true
		ghost = copy()
		ghost.log.clear()

func warps() -> Array:
	return WARPS

func warp() -> float:
	return warps()[warp_i]

func _set_warp(i: int) -> String:
	warp_i = clampi(i, 0, warps().size() - 1)
	log.append([t, "warp", warp()])
	return "Time warp %sx" % _num(warp())

func target_name() -> String:
	return "Mars"

func target_distance_m() -> float:
	return dist_to("MARS")

# ---------------------------------------------------------------------------------------------------------------------- presentation
## The state at presentation time tt (prev_t <= tt <= t): cubic Hermite in position and velocity, linear in mass and clock.
func sample(tt := -1.0) -> Dictionary:
	if tt < 0.0:
		tt = met
	var dt := t - prev_t
	if dt <= 0.0:
		return {"t": t, "r": [s[0], s[1], s[2]], "v": [s[3], s[4], s[5]], "m": s[6], "dv": s[7], "tau": s[8]}
	var u := clampf((tt - prev_t) / dt, 0.0, 1.0)
	var h00 := 2 * u * u * u - 3 * u * u + 1
	var h10 := u * u * u - 2 * u * u + u
	var h01 := -2 * u * u * u + 3 * u * u
	var h11 := u * u * u - u * u
	var d00 := 6 * u * u - 6 * u
	var d10 := 3 * u * u - 4 * u + 1
	var d01 := -6 * u * u + 6 * u
	var d11 := 3 * u * u - 2 * u
	var r := []
	var v := []
	for i in 3:
		var a := prev_s[i]
		var va := prev_s[3 + i]
		var b := s[i]
		var vb := s[3 + i]
		r.append(h00 * a + h10 * dt * va + h01 * b + h11 * dt * vb)
		v.append((d00 * a + d10 * dt * va + d01 * b + d11 * dt * vb) / dt)
	return {"t": tt, "r": r, "v": v, "m": lerpf(prev_s[6], s[6], u), "dv": lerpf(prev_s[7], s[7], u), "tau": lerpf(prev_s[8], s[8], u)}

## A body's position relative to the ship at presentation time, float64 [x, y, z] (HCI axes): the floating origin.
func rel_body(name: String, smp: Dictionary) -> Array:
	var r: Array = smp["r"]
	if name == "SUN":
		return [-float(r[0]), -float(r[1]), -float(r[2])]
	var i := BODY_NAMES.find(name)
	var b := body_state(i, float(smp["t"])) if i >= 0 else PackedFloat64Array([0, 0, 0])
	return [b[0] - float(r[0]), b[1] - float(r[1]), b[2] - float(r[2])]

## The attitude shown: body +X (the bow) along the thrust while burning, held through a coast, turned at the plan's flip (slerp at the
## #88 flip rate); PROTOTYPE where the helm changed course (the bow follows the command at once).
func bow(tt := -1.0) -> PackedFloat64Array:
	if tt < 0.0:
		tt = met
	var p := phase_at(tt)
	var u1 := _offset(PackedFloat64Array(plan["u1"]))
	var u2 := _offset(PackedFloat64Array(plan["u2"]))
	if mode == "GUIDE" or (mode == "ORBIT" and last_thrust == 0.0 and deviated):
		return last_dir
	match str(p["phase"]):
		"DEPARTURE", "BURN_1":
			return u1
		"FLIP":
			return _slerp(u1, u2, (tt - float(p["t0"])) / (float(p["t1"]) - float(p["t0"])))
		"BURN_2", "ARRIVAL", "ORBIT":
			return u2
		"COAST":
			return u1 if tt < _flip_t0() else u2
	return last_dir

func _flip_t0() -> float:
	for p in plan["phases"]:
		if str(p["phase"]) == "FLIP":
			return float(p["t0"])
	return INF

static func _slerp(a: PackedFloat64Array, b: PackedFloat64Array, f: float) -> PackedFloat64Array:
	var d := clampf(a[0] * b[0] + a[1] * b[1] + a[2] * b[2], -1.0, 1.0)
	var om := acos(d)
	if om < 1e-12:
		return a
	var ka := sin((1.0 - f) * om) / sin(om)
	var kb := sin(f * om) / sin(om)
	return PackedFloat64Array([ka * a[0] + kb * b[0], ka * a[1] + kb * b[1], ka * a[2] + kb * b[2]])

func phase_name() -> String:
	if mode == "ORBIT" or met >= float(plan["t_arr"]):
		return "MARS ORBIT" if dist_to("MARS") < 1e9 else "ARRIVAL TIME PASSED"
	if mode == "GUIDE":
		return "GUIDANCE" + (" · THRUST %d %%" % roundi(last_thrust * 100.0) if last_thrust > 0.0 else "")
	var p := str(phase_at(met)["phase"])
	return {"DEPARTURE": "EARTH PARKING ORBIT", "BURN_1": "BURN 1", "COAST": "COAST", "FLIP": "FLIP", "BURN_2": "BRAKING BURN"}.get(p, p)

func thrusting() -> bool:
	return ok and mode != "ORBIT" and last_thrust > 0.0

## Whether the engine, off now, lights within `span_s` of mission time as the flight is commanded.
func starts_a_burn_within(span_s: float) -> bool:
	return mode != "ORBIT" and not thrusting() and met + span_s >= t and float(command(t, h, s)[1]) > 0.0

func dist_to(name: String) -> float:
	var d := rel_body(name, sample())
	return sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])

## Distance from the untouched #88 plan (0 until a deviation): [m, m/s].
func off_nominal() -> Array:
	if ghost == null:
		return [0.0, 0.0]
	var a := sample()
	var b := ghost.sample(met)
	var dr := 0.0
	var dv := 0.0
	for i in 3:
		dr += pow(float(a["r"][i]) - float(b["r"][i]), 2)
		dv += pow(float(a["v"][i]) - float(b["v"][i]), 2)
	return [sqrt(dr), sqrt(dv)]

func propellant_kg() -> float:
	return float(plan["departure"]["m_kg"]) - float(sample()["m"])

static func met_text(sec: float) -> String:
	var x := int(maxf(0.0, sec))
	return "%dd %02d:%02d:%02d" % [x / 86400, (x / 3600) % 24, (x / 60) % 60, x % 60]

static func dist_text(d: float) -> String:
	if d >= 0.1 * 9460730472580800.0:
		return "%.2f ly" % (d / 9460730472580800.0)
	if d >= 1000.0 * 149597870700.0:
		return "%s AU" % _num(roundf(d / 149597870700.0))
	if d >= 0.05 * 149597870700.0:
		return "%.2f AU" % (d / 149597870700.0)
	if d >= 1e9:
		return "%.2f million km" % (d / 1e9)
	if d >= 1e6:
		return "%s km" % _num(roundf(d / 1e3))
	return "%.0f km" % (d / 1e3) if d >= 1e4 else "%.0f m" % d

static func _num(x: float) -> String:
	var s := str(int(x))
	var o := ""
	while s.length() > 3:
		o = "," + s.right(3) + o
		s = s.left(s.length() - 3)
	return s + o

# ---------------------------------------------------------------------------------------------------------------------- persistence
## The whole flight as JSON-safe data: the float64 state travels as the hex of its bytes (a JSON number need not parse back to the same
## double), so a reload resumes the same trajectory bit for bit.
func save() -> Dictionary:
	var d := {"x": _enc(PackedFloat64Array([t, prev_t, met, throttle, yaw_deg, pitch_deg, last_thrust])), "s": _enc(s), "prev_s": _enc(prev_s),
		"last_dir": _enc(last_dir), "arrival_s": _enc(arrival_s), "warp_i": warp_i, "mode": mode, "deviated": deviated, "log": log.slice(-50),
		"source": sc.get("source", {}).get("state_hash", "")}
	if ghost != null:
		d["ghost"] = ghost.save()
	return d

func restore(d: Dictionary) -> bool:
	if not ok or str(d.get("source", "")) != str(sc.get("source", {}).get("state_hash", "")) or _dec(d.get("s", "")).size() != 9:
		return false
	var x := _dec(d.get("x", ""))
	if x.size() != 7:
		return false
	t = x[0]; prev_t = x[1]; met = x[2]; throttle = x[3]; yaw_deg = x[4]; pitch_deg = x[5]; last_thrust = x[6]
	s = _dec(d["s"]); prev_s = _dec(d.get("prev_s", "")); last_dir = _dec(d.get("last_dir", "")); arrival_s = _dec(d.get("arrival_s", ""))
	if last_dir.size() != 3:
		last_dir = PackedFloat64Array([1, 0, 0])
	warp_i = clampi(int(d.get("warp_i", 0)), 0, warps().size() - 1); mode = str(d.get("mode", "PLAN")); deviated = bool(d.get("deviated", false))
	log = d.get("log", [])
	ghost = null
	if d.get("ghost") is Dictionary:
		ghost = WfFlightModel.new().setup(sc)
		ghost.restore(d["ghost"])
	return true

static func _enc(a: PackedFloat64Array) -> String:
	return a.to_byte_array().hex_encode()

static func _dec(h) -> PackedFloat64Array:
	return str(h).hex_decode().to_float64_array() if h is String and str(h).length() % 16 == 0 else PackedFloat64Array()

## A short fingerprint of the authoritative state (bitwise: same commands and grid give the same value).
func state_hash() -> String:
	var b := PackedFloat64Array([t]) + s
	return b.to_byte_array().hex_encode().md5_text().substr(0, 16)
