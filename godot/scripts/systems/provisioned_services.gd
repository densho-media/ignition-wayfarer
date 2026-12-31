class_name WfProvisionedServices
extends WfRingServices
## The ring services with their water, waste and food (WfRingProvisions) in one state: `st["pv"]` rides along in the service log (WfServiceLog), so
## replay, reload and one clock hold for both. A step of the log works the provisions out over exactly its own length and adds what they give
## to the air and take from it. No equation of its own.

const AHEAD_STEP_S := 3600.0
const LAMPS_BACK_BELOW_K := 1.0         # PROTOTYPE

var provisions: WfRingProvisions

static func of(carried: WfRingProvisions) -> WfProvisionedServices:
	var both := WfProvisionedServices.new()
	WfRingProvisions._with_machines(carried.services, [], both)
	both.provisions = carried
	return both

func start(occupants = null, fusion := true) -> Dictionary:
	var st := super(occupants, fusion)
	st["pv"] = provisions.start()
	return st

func step(st: Dictionary, dt: float) -> void:
	provisions.step(st, st["pv"], dt)

func before_step(st: Dictionary) -> void:
	_switch_lamps(st["pv"], st)

## The farm lamps as their beds want them. In a ring too warm for people they rest until it is well below that, because its cooler cannot carry
## both; without the gap they would flicker at the limit.
func _switch_lamps(pv: Dictionary, st: Dictionary) -> void:
	provisions.switch_lamps(pv, st)
	var rest: Dictionary = pv.get_or_add("lamps_rest", {})
	for ring in RINGS:
		var rests_above_K := float(p["T_max"]) - (LAMPS_BACK_BELOW_K if rest.get(ring, false) else 0.0)
		rest[ring] = float(st["ring"][ring]["T"]) > rests_above_K
		if rest[ring]:
			for lamp in provisions.q["lamp_W"]:
				if bool(st["ring"][ring]["on"][lamp]):
					set_on(st, ring, lamp, false)

func flows_over(st: Dictionary, plan: Dictionary, dt: float) -> Dictionary:
	var pv: Dictionary = st["pv"].duplicate(true)
	var given := provisions.flows_in_air(st, plan, pv, dt)
	return {"pv": pv, "given": given}

func add_flows(dy: PackedFloat64Array, flows: Dictionary) -> PackedFloat64Array:
	return provisions.add_to(dy, flows["given"])

func take_in(st: Dictionary, flows: Dictionary, from: PackedFloat64Array, dt: float) -> void:
	var pv: Dictionary = flows["pv"]
	for i in RINGS.size():
		provisions.take_condensate(pv, RINGS[i], float(st["acc"][RINGS[i] + ".w_cond"]) - from[i * Y_RING + 3 + ACC_RING.find("w_cond")])
	pv["t_s"] = float(pv["t_s"]) + dt
	st["pv"] = pv

## An event as in WfRingProvisions.apply() without its time (["swap", "A"], ["lamps", "A", bed, level] ...), or ["ahead", days]: water, waste
## and food go on for whole days in the air and with the power of this moment, while the air itself waits. ["release", "A", kg] lets carbon dioxide
## into the ring.
func provide(st: Dictionary, event: Array) -> String:
	if event[0] == "ahead":
		_go_ahead(st, float(event[1]))
	elif event[0] == "release":
		st["ring"][event[1]]["m_c"] += float(event[2])
	else:
		provisions.apply(st, st["pv"], [st["t_s"]] + event)
	return ""

func _go_ahead(st: Dictionary, days: float) -> void:
	var pv: Dictionary = st["pv"]
	var look := WfServiceLog.copy_state(st)
	for _i in int(round(days * WfRingProvisions.DAY_S / AHEAD_STEP_S)):
		_switch_lamps(pv, look)
		var run: Dictionary = settle(look)["run"]
		for r in RINGS:
			var rr: Dictionary = st["ring"][r]
			provisions.step_ahead(pv, r, int(st["occ"][r]), x_co2(float(rr["T"]), float(rr["m_c"])), rh(float(rr["T"]), float(rr["m_w"])),
				func(machine: String) -> bool: return _powered(run[r], machine), AHEAD_STEP_S)
		pv["t_s"] += AHEAD_STEP_S
