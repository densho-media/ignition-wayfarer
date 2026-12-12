class_name WfDistanceTest
extends RefCounted
## WF-9 (#93): the floating-origin test far from the Sun. The ship coasts at the #88 peak speed (81 km/s) through a far place while a
## test marker (a drone-sized box) holds station 400 m ahead of the ship's origin (210 m beyond the bow), drifting 5 cm/s sideways. Both are stored the way the runtime
## would store a far position: an integer sector cell per axis (2^32 m, #88) plus a float64 offset inside it. Every frame the marker's
## position relative to the ship is formed exactly ((cell difference) x sector + (offset difference), float64) and only then becomes a
## Vector3; the ship stays at the origin, so nothing local can jitter. For contrast the same frame is also formed the naive way, from
## absolute float32 coordinates (what an engine does with heliocentric positions), and both are compared with the analytic offset.

const SECTOR := 4294967296.0            # 2^32 m, as #88
const SPEED := 80980.0                  # m/s, the #88 peak speed relative to the Earth
const AHEAD := 400.0                    # m ahead of the ship's origin; the bow is at +190 m (#88 section 6 used a part 120 m ahead)
const DRIFT := 0.05                     # m/s sideways (the marker moves slowly, so jitter would show against a smooth path)
const LY := 9460730472580800.0
const AU := 149597870700.0
const CASES := [
	["JUPITER", "1.5 million km from Jupiter (5.2 AU)"],
	["OUTER", "40 AU (the Kuiper belt)"],
	["REPLAY_END", "324 AU (the mission replay's end)"],
	["ALPHA", "4.24 light-years (Alpha Centauri's distance)"]]

var name := ""
var label := ""
var t0 := 0.0                           # mission time of the test (the flight's own, for the planets)
var tau := 0.0                          # seconds since the test began
var dir := PackedFloat64Array([1, 0, 0])
var ship_cell := [0, 0, 0]
var ship_off := PackedFloat64Array([0, 0, 0])
var mark_cell := [0, 0, 0]
var mark_off := PackedFloat64Array([0, 0, 0])
var side := PackedFloat64Array([0, 1, 0])
var max_err := 0.0                      # m, sector + offset vs analytic, the marker's local position
var max_naive := 0.0                    # m, absolute float32 vs analytic
var max_jump := 0.0                     # m, frame-to-frame change of the drawn marker beyond its analytic motion
var _last := Vector3.ZERO
var _last_an := PackedFloat64Array([0, 0, 0])
var frames := 0

static func create(case_name: String, model: WfFlightModel) -> WfDistanceTest:
	var d := WfDistanceTest.new()
	d.name = case_name
	for c in CASES:
		if c[0] == case_name:
			d.label = c[1]
	d.t0 = model.met
	var pos := PackedFloat64Array([0, 0, 0])
	match case_name:
		"JUPITER":
			var j := model.body_state(model.BODY_NAMES.find("JUPITER"), d.t0)
			var rj := sqrt(j[0] * j[0] + j[1] * j[1] + j[2] * j[2])
			pos = PackedFloat64Array([j[0] - 1.5e9 * j[0] / rj, j[1] - 1.5e9 * j[1] / rj, j[2] - 1.5e9 * j[2] / rj])   # sunward of Jupiter
			d.dir = PackedFloat64Array([-j[1] / rj, j[0] / rj, 0.0])
		"OUTER":
			pos = PackedFloat64Array([40.0 * AU * 0.6, 40.0 * AU * 0.8, 0.0])
			d.dir = PackedFloat64Array([0.6, 0.8, 0.0])
		"REPLAY_END":
			pos = PackedFloat64Array([-324.33 * AU * 0.8, 324.33 * AU * 0.6, 0.0])
			d.dir = PackedFloat64Array([-0.8, 0.6, 0.0])
		_:  # ALPHA: toward Alpha Centauri's ecliptic direction (approximately lambda 239.5 deg, beta -42.6 deg; ILLUSTRATIVE)
			var lam := deg_to_rad(239.5)
			var bet := deg_to_rad(-42.6)
			d.dir = PackedFloat64Array([cos(bet) * cos(lam), cos(bet) * sin(lam), sin(bet)])
			pos = PackedFloat64Array([4.24 * LY * d.dir[0], 4.24 * LY * d.dir[1], 4.24 * LY * d.dir[2]])
	var sd := Vector3(-d.dir[1], d.dir[0], 0.0).normalized()
	d.side = PackedFloat64Array([sd.x, sd.y, sd.z])
	var c := _cell(pos)
	d.ship_cell = c[0]
	d.ship_off = c[1]
	var m := PackedFloat64Array([pos[0] + AHEAD * d.dir[0], pos[1] + AHEAD * d.dir[1], pos[2] + AHEAD * d.dir[2]])
	# the marker's cell from the ship's (exact): its offset differs by the 400 m only
	d.mark_cell = d.ship_cell.duplicate()
	d.mark_off = PackedFloat64Array([d.ship_off[0] + AHEAD * d.dir[0], d.ship_off[1] + AHEAD * d.dir[1], d.ship_off[2] + AHEAD * d.dir[2]])
	d._last = Vector3.ZERO
	return d

static func _cell(p: PackedFloat64Array) -> Array:
	var c := [0, 0, 0]
	var o := PackedFloat64Array([0, 0, 0])
	for i in 3:
		c[i] = int(roundf(p[i] / SECTOR))
		o[i] = p[i] - float(c[i]) * SECTOR
	return [c, o]

static func _recentre(cell: Array, off: PackedFloat64Array) -> void:
	for i in 3:
		var k := int(roundf(off[i] / SECTOR))
		if k != 0:
			cell[i] += k
			off[i] -= float(k) * SECTOR

## Advance by dt seconds (real time: the test runs at 1x, where jitter would be seen).
func advance(dt: float) -> void:
	tau += dt
	for i in 3:
		ship_off[i] += SPEED * dir[i] * dt
		mark_off[i] += (SPEED * dir[i] + DRIFT * side[i]) * dt
	_recentre(ship_cell, ship_off)
	_recentre(mark_cell, mark_off)
	var rel := marker_rel()
	var an := analytic()
	var e := 0.0
	for i in 3:
		e += pow(rel[i] - an[i], 2)
	max_err = maxf(max_err, sqrt(e))
	var nv := naive_rel()
	var en := 0.0
	for i in 3:
		en += pow(float(nv[i]) - an[i], 2)
	max_naive = maxf(max_naive, sqrt(en))
	var drawn := Vector3(rel[0], rel[1], rel[2])
	if frames > 0:
		var step := drawn - _last
		var an_step := Vector3(an[0] - _last_an[0], an[1] - _last_an[1], an[2] - _last_an[2])
		max_jump = maxf(max_jump, (step - an_step).length())
	_last = drawn
	_last_an = an
	frames += 1

## The marker relative to the ship, float64 (HCI axes): exact cell difference plus offset difference.
func marker_rel() -> PackedFloat64Array:
	var o := PackedFloat64Array([0, 0, 0])
	for i in 3:
		o[i] = float(mark_cell[i] - ship_cell[i]) * SECTOR + (mark_off[i] - ship_off[i])
	return o

func analytic() -> PackedFloat64Array:
	return PackedFloat64Array([AHEAD * dir[0] + DRIFT * side[0] * tau, AHEAD * dir[1] + DRIFT * side[1] * tau, AHEAD * dir[2] + DRIFT * side[2] * tau])

## The naive frame: absolute positions rounded to float32 (Vector3), then subtracted.
func naive_rel() -> Vector3:
	return Vector3(abs_pos(mark_cell, mark_off)[0], abs_pos(mark_cell, mark_off)[1], abs_pos(mark_cell, mark_off)[2]) \
		- Vector3(abs_pos(ship_cell, ship_off)[0], abs_pos(ship_cell, ship_off)[1], abs_pos(ship_cell, ship_off)[2])

static func abs_pos(cell: Array, off: PackedFloat64Array) -> PackedFloat64Array:
	return PackedFloat64Array([float(cell[0]) * SECTOR + off[0], float(cell[1]) * SECTOR + off[1], float(cell[2]) * SECTOR + off[2]])

## The ship's distance from the Sun (m) and a solar-view sample for this place: each body relative to the ship, float64.
func sample(model: WfFlightModel) -> Dictionary:
	var p := abs_pos(ship_cell, ship_off)
	var rel := {"SUN": [-p[0], -p[1], -p[2]]}
	for n in ["EARTH", "MARS", "JUPITER"]:
		var b := model.body_state(model.BODY_NAMES.find(n), t0 + tau)
		rel[n] = [b[0] - p[0], b[1] - p[1], b[2] - p[2]]
	return {"t": t0 + tau, "rel": rel, "bow": Array(dir)}

func sun_m() -> float:
	var p := abs_pos(ship_cell, ship_off)
	return sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2])

func record() -> Dictionary:
	return {"case": name, "where": label, "sun_m": sun_m(), "frames": frames, "max_err_m": max_err, "max_jump_m": max_jump,
		"naive_err_m": max_naive, "cell": ship_cell}
