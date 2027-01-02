class_name WfServiceLog
extends RefCounted
## Event-ordered time for the ring services (src/wayfarer/service_log.py, which explains the order, the steps and the marks): the runtime
## copy, in the same order of operations. A log of what people and faults do, played on WfRingServices with every step ending exactly
## where something happens. Live play, replay, reload and any time warp end in the same bits. It knows nothing of games or input.
## With a quiet clock (quiet_clock()) it passes whole hours while nothing changes, as src/wayfarer/ship_state.py and ring_strides.py do.

const STEP_S := 300.0
const CROSSING_S := 1e-3
const MARK_EVERY := 16
const MARKS_KEPT := 64
const OVERLOAD_MARGIN_W := 1e-6
const Y := WfRingServices.Y_RING
const STORES := 2 * Y
const LIMITS := ["T_max", "rh_max", "co2_max", "rh_limit", "T_min", "co2_target", "T_above_range", "T_below_range"]
const TIMED_LIMITS := 4
const RANGE_K := 8.0
const OVERLOAD := 16
const GUARDS := 20
const CAREFUL_UNTIL_S := "careful_until_s"     # of a state under a quiet clock: short steps until then
const OPERATIONS := {"fail": 1, "repair": 1, "move": 2, "switch": 3, "isolate": 3, "shed": 1, "economy": 2, "occupants": 2, "fusion": 1, "restart": 0,
	"tie": 1, "reset": 1, "open": 1, "converter": 2, "provide": 1}          # operation -> number of arguments

var rs: WfRingServices
var step_s := STEP_S
var quiet := {}                     # quiet_clock(), or empty: then no step is longer than step_s
var entries: Array = []             # [ship time, order number, operation, arguments ...]
var orders_given := 0
var now_s := 0.0
var marks: Array = []               # {applied, events, st}
var play: Play
var since_mark := 0
## What happened by itself or was refused, up to now: [ship time, "trip" | "above" | "below" | "refused", what].
var events: Array:
	get:
		return play.events

func _init(model: WfRingServices, st := {}, longest_step_s := STEP_S, hours_when := {}) -> void:
	rs = model
	step_s = longest_step_s
	quiet = hours_when
	var first := copy_state(st if not st.is_empty() else rs.start())
	now_s = float(first["t_s"])
	marks = [{"applied": 0, "events": 0, "st": first}]
	_play_from(marks[0], [])

## When the rings pass whole hours: `clock` is [clock] of data/ship_state.toml, `headache_co2` the share at which heads ache.
static func quiet_clock(clock: Dictionary, headache_co2: float) -> Dictionary:
	return {"stride_s": float(clock["quiet_stride_s"]), "after_change_s": float(clock["careful_after_change_s"]), "within_K": float(clock["careful_within_K"]),
		"co2_above": float(clock["careful_co2_share"]) * headache_co2}

## Logs an operation at a ship time, which may lie in the past or ahead; returns its order number, or -1 when it cannot be logged.
func add(t_s: float, operation: String, arguments := []) -> int:
	if not OPERATIONS.has(operation) or int(OPERATIONS[operation]) != arguments.size() or t_s < float(marks[0]["st"]["t_s"]):
		push_error("service log: cannot log %s %s at %s s" % [operation, arguments, t_s])
		return -1
	var order := orders_given
	orders_given += 1
	var at := entries.size()
	while at > 0 and float(entries[at - 1][0]) > t_s:
		at -= 1
	entries.insert(at, [t_s, order, operation] + arguments)
	if t_s < now_s:
		while float(marks[-1]["st"]["t_s"]) > t_s:
			marks.pop_back()
		_play_from(marks[-1], play.events.slice(0, int(marks[-1]["events"])))
	play.advance(entries, now_s, -1, _keep_mark)
	return order

## Moves the clock. With max_steps it may stop early: false, and now_s is the moment really reached.
func advance_to(t_s: float, max_steps := -1) -> bool:
	var to_s := maxf(t_s, now_s)
	play.steps = 0
	var done := play.advance(entries, to_s, max_steps, _keep_mark)
	now_s = to_s if done else float(play.st["t_s"])
	return done

## The next moment something happens by itself, as far as the step ahead shows; INF while it is quiet.
func next_event_s() -> float:
	play.look_at_the_next_step()
	return play.attempt.end_s if play.attempt.ends_in_crossing else INF

## The model's state now, a copy: exactly what an entry at this moment would meet.
func state() -> Dictionary:
	return play.state(now_s)

## A cheap look for a display between the boundaries: ring "A" or "B" -> [T_K, m_w, m_c], on the cubic through the step ahead.
func glance(ring: String) -> PackedFloat64Array:
	var o := WfRingServices.RINGS.find(ring) * Y
	var a := play.attempt
	if a == null:
		var rr: Dictionary = play.st["ring"][ring]
		return PackedFloat64Array([rr["T"], rr["m_w"], rr["m_c"]])
	return PackedFloat64Array([a.between(now_s, o), a.between(now_s, o + 1), a.between(now_s, o + 2)])

## The state at any moment, past or ahead (as the log stands), without moving the clock.
func state_at(t_s: float) -> Dictionary:
	var from := 0
	for i in range(marks.size() - 1, 0, -1):
		if float(marks[i]["st"]["t_s"]) <= t_s:
			from = i
			break
	var look := Play.new(rs, step_s, quiet, marks[from]["st"], int(marks[from]["applied"]), [])
	look.advance(entries, t_s)
	return look.state(t_s)

## Everything a reload needs, as text that keeps every bit (Godot's JSON rounds numbers).
func save() -> String:
	var kept := [marks[0]] if marks.size() == 1 else [marks[0], marks[-1]]
	return Marshalls.variant_to_base64({"step_s": step_s, "now_s": now_s, "orders_given": orders_given, "entries": entries,
		"events": play.events.slice(0, int(marks[-1]["events"])), "marks": kept, "quiet": quiet, MADE_FOR: _packages()})

const MADE_FOR := "made_for"
const PACKAGES := ["res://generated/wf_ring_services.json", "res://generated/wf_ring_provisions.json"]
static var _packages_read := ""

static func _packages() -> String:
	if _packages_read == "":
		_packages_read = "".join(PACKAGES.map(func(path): return FileAccess.get_md5(path) if FileAccess.file_exists(path) else "-")).md5_text()
	return _packages_read

## A saved log goes on only in the ship it was made for: another release has other machines and stores in the rings.
static func goes_on(saved: String) -> bool:
	var bytes := Marshalls.base64_to_raw(saved) if saved.length() % 4 == 0 and RegEx.create_from_string("^[A-Za-z0-9+/]+=*$").search(saved) != null else PackedByteArray()
	if bytes.size() < 8 or bytes.decode_u32(0) != TYPE_DICTIONARY:
		return false
	var d = Marshalls.base64_to_variant(saved)
	return d is Dictionary and d.has_all(["step_s", "now_s", "orders_given", "entries", "events", "marks"]) and d["marks"] is Array and not d["marks"].is_empty() \
		and d.get(MADE_FOR, _packages()) == _packages()

static func restore(model: WfRingServices, saved: String) -> WfServiceLog:
	var d: Dictionary = Marshalls.base64_to_variant(saved)
	var log := WfServiceLog.new(model, d["marks"][0]["st"], d["step_s"], d.get("quiet", {}))
	log.entries = d["entries"]
	log.orders_given = d["orders_given"]
	log.marks = d["marks"]
	log.now_s = d["now_s"]
	log._play_from(log.marks[-1], d["events"])
	log.play.advance(log.entries, log.now_s, -1, log._keep_mark)
	return log

## The state without the held plan and the model's own diary: the plan is settled again and the log is the diary.
static func copy_state(st: Dictionary) -> Dictionary:
	var out := {}
	for key in st:
		if key != "plan" and key != "log":
			out[key] = st[key].duplicate(true) if st[key] is Dictionary or st[key] is Array else st[key]
	out["log"] = []
	return out

func _play_from(mark: Dictionary, happened: Array) -> void:
	play = Play.new(rs, step_s, quiet, mark["st"], int(mark["applied"]), happened)
	since_mark = 0

func _keep_mark() -> void:
	since_mark += 1
	if since_mark < MARK_EVERY:
		return
	since_mark = 0
	marks.append({"applied": play.applied, "events": play.events.size(), "st": copy_state(play.st)})
	if marks.size() > MARKS_KEPT:
		marks.remove_at(1)

static func _changed(before: PackedFloat64Array, after: PackedFloat64Array) -> bool:
	for i in before.size():
		if (before[i] > 0.0) != (after[i] > 0.0):
			return true
	return false


## The entries played from a mark: the state at the last boundary, and the step tried from it.
class Play:
	var rs: WfRingServices
	var step_s := 0.0
	var quiet := {}
	var st := {}
	var applied := 0
	var events: Array = []
	var attempt: Attempt = null
	var answered := false           # the switchboard's answer at the last boundary is already among the events
	var steps := 0

	func _init(model: WfRingServices, longest_step_s: float, hours_when: Dictionary, from: Dictionary, entries_applied: int, happened: Array) -> void:
		rs = model
		step_s = longest_step_s
		quiet = hours_when
		st = WfServiceLog.copy_state(from)
		applied = entries_applied
		events = happened

	## Up to to_s; false when max_steps ran out first, with the state at the last boundary.
	func advance(entries: Array, to_s: float, max_steps := -1, on_boundary := Callable()) -> bool:
		while true:
			_apply_due(entries)
			if float(st["t_s"]) >= to_s:
				return true
			if attempt == null:
				if max_steps >= 0 and steps >= max_steps:
					return false
				look_at_the_next_step()
			var entry_s := float(entries[applied][0]) if applied < entries.size() else INF
			_answer()
			if to_s < minf(entry_s, attempt.end_s):
				return true
			var step := attempt if attempt.end_s <= entry_s else attempt.cut(entry_s)
			events.append_array(step.write_to(st))
			attempt = null
			answered = false
			steps += 1
			if on_boundary.is_valid():
				on_boundary.call()
		return true

	## Tries the step ahead: a whole hour where it is quiet, else one of step_s at most. Where an hour does not suit, the rest of that hour is passed
	## in short steps, and the state says so, so that every play of the log decides alike.
	func look_at_the_next_step() -> void:
		if attempt != null:
			return
		if is_quiet():
			var hour_ends_s := (floorf(float(st["t_s"]) / float(quiet["stride_s"]) + 1e-9) + 1.0) * float(quiet["stride_s"])
			var hour := Stride.new(rs, st, hour_ends_s)
			if hour.holds:
				attempt = hour
				return
			st[CAREFUL_UNTIL_S] = hour_ends_s
		attempt = Attempt.new(rs, st, step_s)

	## Nothing changed lately and nothing is near a limit (Ship._must_be_careful of ship_state.py).
	func is_quiet() -> bool:
		if quiet.is_empty() or float(st["t_s"]) < float(st.get(CAREFUL_UNTIL_S, 0.0)) or not bool(st["fusion"]) or not st["breaker"].values().all(func(closed): return closed):
			return false
		for ring in WfRingServices.RINGS:
			var rr: Dictionary = st["ring"][ring]
			if float(rr["T"]) > float(rs.p["T_max"]) - float(quiet["within_K"]) or rs.x_co2(float(rr["T"]), float(rr["m_c"])) > float(quiet["co2_above"]):
				return false
		return true

	func state(now_s: float) -> Dictionary:
		var out := WfServiceLog.copy_state(st)
		if now_s > float(out["t_s"]):
			attempt.cut(now_s).write_to(out)
		return out

	func _answer() -> void:
		if answered:
			return
		answered = true
		for trip in attempt.st["trips"]:
			st["trips"].append(trip)
			events.append([trip[0], "trip", trip[1]])

	func _apply_due(entries: Array) -> void:
		while applied < entries.size() and float(entries[applied][0]) <= float(st["t_s"]):
			var e: Array = entries[applied]
			var refusal := _operate(str(e[2]), e.slice(3))
			st["log"].clear()
			if not quiet.is_empty():
				st[CAREFUL_UNTIL_S] = float(st["t_s"]) + float(quiet["after_change_s"])
			if refusal != "":
				events.append([e[0], "refused", e[1]])
			applied += 1
			attempt = null

	func _operate(operation: String, a: Array) -> String:
		match operation:
			"fail": rs.fail_part(st, a[0])
			"repair": st["parts"][a[0]]["ok"] = true
			"move": return rs.move_part(st, a[0], a[1])
			"switch": rs.set_on(st, a[0], a[1], a[2])
			"isolate": rs.set_isolated(st, a[0], a[1], a[2])
			"shed": rs.apply(st, [st["t_s"], "shed", a[0]])
			"economy": rs.set_economy(st, a[0], a[1])
			"occupants": rs.set_occupants(st, {"A": int(a[0]), "B": int(a[1])})
			"fusion": rs.set_fusion(st, a[0])
			"restart":
				if not rs.charge_pulse(st):
					return "the battery holds less than the pulse bank needs"
				rs.set_fusion(st, true)
			"tie": rs.set_tie(st, a[0])
			"reset": rs.reset_breaker(st, a[0])
			"open": rs.open_breaker(st, a[0])
			"converter": rs.set_converter(st, a[0], a[1])
			"provide": return rs.provide(st, a[0])
		return ""


## The step tried from a state, up to end_s; it leaves that state alone.
class Attempt:
	var rs: WfRingServices
	var st := {}
	var start_s := 0.0
	var end_s := 0.0
	var h := 0.0
	var plan := {}
	var y0: PackedFloat64Array
	var y1: PackedFloat64Array
	var k0: PackedFloat64Array
	var k1: PackedFloat64Array
	var guards0: PackedFloat64Array
	var ends_in_crossing := false
	var flows := {}                # what WfRingServices.flows_over() adds over exactly this step
	var _coil_inputs := []
	var _can_overload := false
	var _spare_W := 0.0

	func _init(model: WfRingServices, from := {}, step_s := 0.0) -> void:
		rs = model
		if from.is_empty():
			return
		start_s = float(from["t_s"])
		st = from.duplicate()
		st["breaker"] = from["breaker"].duplicate()
		st["trips"] = []
		st["log"] = []
		rs.before_step(st)
		plan = rs.settle(st)
		y0 = rs.pack_y(st)
		k0 = rs.derivs(st, plan, y0)
		_prepare_overload()
		guards0 = _guards_at(y0)
		_integrate(step_s)
		ends_in_crossing = _stop_at_first_crossing()
		end_s = start_s + h

	## The same step ending at an earlier moment.
	func cut(at_s: float) -> Attempt:
		var out := Attempt.new(rs)
		out.st = st
		out.start_s = start_s
		out.plan = plan
		out.y0 = y0
		out.k0 = k0
		out.guards0 = guards0
		out._coil_inputs = _coil_inputs
		out._can_overload = _can_overload
		out._spare_W = _spare_W
		out._integrate(at_s - start_s)
		out.end_s = at_s
		return out

	func between(t_s: float, row: int) -> float:
		return _cubic((t_s - start_s) / h, row)

	## The end of the step as the model's state; returns the limits crossed at the end, as events.
	func write_to(to: Dictionary) -> Array:
		var y := y1.duplicate()
		for kr in 2:
			for j in TIMED_LIMITS:
				var row: int = kr * Y + 13 + j
				y[row] = y0[row] + (h if guards0[kr * LIMITS.size() + j] > 0.0 else 0.0)
		var guards1 := _guards_at(y)
		for j in 3:
			if y[STORES + j] < 0.0:
				var short := -y[STORES + j]
				y[STORES + j] = 0.0
				y[STORES + 3 + (0 if j == 0 else 1 + j)] -= short
				y[STORES + 7] -= short
				y[STORES + 8] += short
		rs.unpack_y(to, y)
		if not flows.is_empty():
			rs.take_in(to, flows, y0, h)
		to["breaker"] = st["breaker"].duplicate()
		to["t_s"] = end_s
		var crossed := []
		for i in GUARDS:
			if (guards0[i] > 0.0) != (guards1[i] > 0.0):
				crossed.append([end_s, "above" if guards1[i] > 0.0 else "below", _guard_name(i)])
		return crossed

	static func _guard_name(i: int) -> String:
		if i < OVERLOAD:
			return WfRingServices.RINGS[i / LIMITS.size()] + "." + LIMITS[i % LIMITS.size()]
		return ["overload", "battery", "pack.A", "pack.B"][i - OVERLOAD]

	func _integrate(over_s: float) -> void:
		h = over_s
		flows = rs.flows_over(st, plan, h)
		if not flows.is_empty():
			k0 = _slope(y0)
		var k2 := _slope(WfRingServices._axpy(y0, 0.5 * h, k0))
		var k3 := _slope(WfRingServices._axpy(y0, 0.5 * h, k2))
		var k4 := _slope(WfRingServices._axpy(y0, h, k3))
		y1 = PackedFloat64Array()
		y1.resize(y0.size())
		for i in y0.size():
			y1[i] = y0[i] + h / 6.0 * (k0[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
		k1 = _slope(y1)

	func _slope(y: PackedFloat64Array) -> PackedFloat64Array:
		var dy := rs.derivs(st, plan, y)
		return dy if flows.is_empty() else rs.add_flows(dy, flows)

	func _cubic(u: float, row: int) -> float:
		return y0[row] + u * u * (3.0 - 2.0 * u) * (y1[row] - y0[row]) + h * u * (1.0 - u) * ((1.0 - u) * k0[row] - u * k1[row])

	## Only the heat pumps' draw moves within a step, so only the group that carries them can overload.
	func _prepare_overload() -> void:
		for r in WfRingServices.RINGS:
			_coil_inputs.append([rs.equipment_ready(st, r, rs.eq("CHX")), rs._pumps_ready(st, r), rs.equipment_ready(st, r, rs.eq("HP")), rs.supply(st, r)])
		var steady := rs.demand(st, {"A": {"W_hp": 0.0}, "B": {"W_hp": 0.0}})
		for group in plan["groups"]:
			var capacity := 0.0
			var need := 0.0
			for b in group:
				need += float(steady[b])
				if bool(st["breaker"][b]):
					capacity += float(plan["src"][b]["gen"]) + float(plan["src"][b]["conv"])
			if str(rs.eq("HP")["bus"]) in group and capacity > 0.0:
				_can_overload = true
				_spare_W = capacity + OVERLOAD_MARGIN_W - need

	## What must not change sign inside a step.
	func _guards_at(y: PackedFloat64Array) -> PackedFloat64Array:
		return _guards(y[0], y[1], y[2], y[Y], y[Y + 1], y[Y + 2], y[STORES], y[STORES + 1], y[STORES + 2])

	func _guards_between(u: float) -> PackedFloat64Array:
		return _guards(_cubic(u, 0), _cubic(u, 1), _cubic(u, 2), _cubic(u, Y), _cubic(u, Y + 1), _cubic(u, Y + 2),
			_cubic(u, STORES), _cubic(u, STORES + 1), _cubic(u, STORES + 2))

	func _guards(Ta: float, wa: float, ca: float, Tb: float, wb: float, cb: float, battery: float, pack_a: float, pack_b: float) -> PackedFloat64Array:
		var g := PackedFloat64Array()
		g.resize(GUARDS)
		_ring_guards(g, 0, Ta, wa, ca)
		_ring_guards(g, LIMITS.size(), Tb, wb, cb)
		g[OVERLOAD] = _spare_W - (_draw_W(0, Ta, wa) + _draw_W(1, Tb, wb)) if _can_overload else 1.0
		g[OVERLOAD + 1] = battery
		g[OVERLOAD + 2] = pack_a
		g[OVERLOAD + 3] = pack_b
		return g

	func _ring_guards(g: PackedFloat64Array, o: int, T: float, m_w: float, m_c: float) -> void:
		var p := rs.p
		var humidity := rs.rh(T, m_w)
		var co2 := rs.x_co2(T, m_c)
		g[o] = T - float(p["T_max"])
		g[o + 1] = humidity - float(p["rh_max"])
		g[o + 2] = co2 - float(p["co2_max"])
		g[o + 3] = humidity - float(p["rh_limit"])
		g[o + 4] = T - float(p["T_min"])
		g[o + 5] = co2 - float(p["co2_target"])
		g[o + 6] = T - float(p["T_max"]) - RANGE_K
		g[o + 7] = T - float(p["T_min"]) + RANGE_K

	func _draw_W(kr: int, T: float, m_w: float) -> float:
		var c: Array = _coil_inputs[kr]
		return float(rs.coil(T, m_w, c[0], c[1], c[2], c[3])["W_hp"])

	## Finds the crossing on the cubic, then ends the step just past it, where the step itself has crossed.
	func _stop_at_first_crossing() -> bool:
		var whole_s := h
		var ends_s := _first_crossing()
		var past_s := CROSSING_S
		while ends_s < whole_s:
			_integrate(ends_s)
			if WfServiceLog._changed(guards0, _guards_at(y1)):
				return true
			ends_s += past_s
			past_s *= 2.0
		if h < whole_s:
			_integrate(whole_s)
		return WfServiceLog._changed(guards0, _guards_at(y1))

	func _first_crossing() -> float:
		var low := 0.0
		var before := guards0
		for quarter in range(1, 5):
			var high := 0.25 * quarter
			var after := _guards_between(high) if quarter < 4 else _guards_at(y1)
			if WfServiceLog._changed(before, after):
				while (high - low) * h > CROSSING_S:
					var middle := 0.5 * (low + high)
					if WfServiceLog._changed(before, _guards_between(middle)):
						high = middle
					else:
						low = middle
				return high * h
			low = high
			before = after
		return INF


## The step to the end of a quiet hour (src/wayfarer/ring_strides.py, which explains it): the state at which the same equations balance at its end.
class Stride extends Attempt:
	const TOLERANCE_K := 1e-9
	const TOLERANCE_KG := 1e-10
	const NUDGE_K := 1e-4
	const NUDGE_KG := 1e-5
	const ROUNDS := 40
	const HALVINGS := 12

	var holds := false              # false: this stretch needs the short steps

	func _init(model: WfRingServices, from: Dictionary, ends_s: float) -> void:
		super(model)
		start_s = float(from["t_s"])
		end_s = ends_s
		h = ends_s - start_s
		st = from.duplicate()
		st["breaker"] = from["breaker"].duplicate()
		st["trips"] = []
		st["log"] = []
		rs.before_step(st)
		plan = rs.settle(st)
		if not st["trips"].is_empty():
			return
		y0 = rs.pack_y(st)
		flows = rs.flows_over(st, plan, h)
		var balanced := y0.duplicate()
		for kr in WfRingServices.RINGS.size():
			var ring: String = WfRingServices.RINGS[kr]
			var given: Dictionary = flows["given"][ring] if not flows.is_empty() else {"heat_W": 0.0, "vapour": 0.0, "co2": 0.0}
			var ends := _balance(ring, given)
			var co2_kg := _co2_kg(ring, given)
			if ends.is_empty() or co2_kg <= 0.0:
				return
			balanced[kr * Y] = ends[0]
			balanced[kr * Y + 1] = ends[1]
			balanced[kr * Y + 2] = co2_kg
		k0 = _slope(balanced)
		k1 = k0
		y1 = WfRingServices._axpy(y0, h, k0)
		holds = range(3).all(func(j): return y1[STORES + j] >= 0.0) and Array(y1).all(is_finite)

	func cut(at_s: float) -> Attempt:
		var shorter := Stride.new(rs, st, at_s)
		return shorter if shorter.holds else Attempt.new(rs, st, at_s - start_s).cut(at_s)

	func write_to(to: Dictionary) -> Array:
		rs.unpack_y(to, y1)
		if not flows.is_empty():
			rs.take_in(to, flows, y0, h)
		to["t_s"] = end_s
		return []

	## The cabin's temperature and vapour at the end, or nothing where no balance is found.
	func _balance(ring: String, given: Dictionary) -> PackedFloat64Array:
		var p := rs.p
		var rr: Dictionary = st["ring"][ring]
		var people := int(st["occ"][ring])
		var run: Dictionary = plan["run"][ring]
		var heat_W := people * float(p["q_sens"]) - float(given["heat_W"])
		for e in rs.equipment:
			if str(e["id"]) != "HP" and WfRingServices._powered(run, e["id"]):
				heat_W += float(e["W"])
		var vapour_kg_s := people * float(p["g_w"]) + float(given["vapour"])
		var T := float(rr["T"])
		var m_w := float(rr["m_w"])
		var pumps := int(WfRingServices._powered(run, "P1")) + int(WfRingServices._powered(run, "P2"))
		if not (WfRingServices._powered(run, "CHX") and WfRingServices._powered(run, "HP") and pumps > 0):
			return PackedFloat64Array([T + h * heat_W / float(p["C"]), m_w + h * vapour_kg_s])
		var supply_K := rs.supply(st, ring)
		var C := float(p["C"])
		var T_before := T
		var m_w_before := m_w
		var missing := func(at_K: float, at_kg: float) -> Off:
			var c := rs.coil(at_K, at_kg, true, pumps, true, supply_K)
			return Off.new(at_K - T_before - h * (heat_W - float(c["Q_s"])) / C, at_kg - m_w_before - h * (vapour_kg_s - float(c["cond"])))
		var off: Off = missing.call(T, m_w)
		for _round in ROUNDS:
			var by_T: Off = missing.call(T + NUDGE_K, m_w)
			var by_w: Off = missing.call(T, m_w + NUDGE_KG)
			var a := (by_T.heat - off.heat) / NUDGE_K
			var c := (by_T.water - off.water) / NUDGE_K
			var b := (by_w.heat - off.heat) / NUDGE_KG
			var d := (by_w.water - off.water) / NUDGE_KG
			var determinant := a * d - b * c
			if determinant == 0.0:
				return PackedFloat64Array()
			var step_K := (b * off.water - d * off.heat) / determinant
			var step_kg := (c * off.heat - a * off.water) / determinant
			var nearer: Off = null
			for _halving in HALVINGS:
				var tried: Off = missing.call(T + step_K, m_w + step_kg) if m_w + step_kg > 0.0 else null
				if tried != null and tried.size() < off.size():
					nearer = tried
					break
				step_K *= 0.5
				step_kg *= 0.5
			if nearer == null:
				return PackedFloat64Array([T, m_w]) if off.is_nothing() else PackedFloat64Array()
			T += step_K
			m_w += step_kg
			off = nearer
			if off.is_nothing():
				return PackedFloat64Array([T, m_w])
		return PackedFloat64Array()

	func _co2_kg(ring: String, given: Dictionary) -> float:
		var removal_s := float(rs.p["k_m3_s"]) / float(rs.p["V_m3"]) if WfRingServices._powered(plan["run"][ring], "CO2") else 0.0
		return (float(st["ring"][ring]["m_c"]) + h * (int(st["occ"][ring]) * float(rs.p["g_c"]) - float(given["co2"]))) / (1.0 + h * removal_s)


## What a tried balance of a cabin is off by, in kelvin and kilograms.
class Off:
	var heat := 0.0
	var water := 0.0

	func _init(off_K: float, off_kg: float) -> void:
		heat = off_K
		water = off_kg

	func size() -> float:
		return absf(heat) + absf(water)

	func is_nothing() -> bool:
		return absf(heat) < Stride.TOLERANCE_K and absf(water) < Stride.TOLERANCE_KG
