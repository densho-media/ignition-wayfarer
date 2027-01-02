class_name WfShipPower
extends RefCounted
## The plant that feeds the ship's buses: the runtime copy of the power rules of src/wayfarer/ship_state.py. The plant gives off its waste heat
## through strips on the same blades as the engine; what then cannot be carried goes off in the ship's order, and nothing comes back by itself.
## What was off at which moment is kept, so rings that follow the clock in longer steps find the power they had (off_at, next_change_after).

const CHANGES_KEPT := 32
const RINGS := ["A", "B"]

var plant := {}
var switch_off: Array = []
var loads := {}
var loss_share := 0.0
var load_state := ""
var changes := []                        # [[ship second, [ids of the steps that are off from then on]], ...]
var coolers_rest_from_s := -1.0
var without_power := {"A": [], "B": []}  # the ring machines this plant switched off, apart from those the crew closed

func setup(numbers: Dictionary) -> WfShipPower:
	plant = numbers["plant"]
	switch_off = numbers["switch_off"]
	loads = numbers["loads"]
	loss_share = float(numbers["loss_share"])
	start()
	return self

func start() -> void:
	load_state = load_state_of("MOORED")
	changes = [[0.0, []]]
	coolers_rest_from_s = -1.0
	without_power = {"A": [], "B": []}

func load_state_of(phase: String) -> String:
	return plant["load_state"].get(phase, plant["load_state_otherwise"])

# ------------------------------------------------------------------------------------------------------------------------ need and supply

func switched_off() -> Array:
	return changes[-1][1]

func _steps(ids: Array) -> Array:
	return switch_off.filter(func(step: Dictionary) -> bool: return step["id"] in ids)

func _needed_without_w(ids: Array) -> float:
	var steps := _steps(ids)
	var sum_w := 0.0
	for load: Dictionary in loads[load_state]:
		if not steps.any(func(step: Dictionary) -> bool: return load["priority"] in step.get("priorities", []) or load["id"] in step.get("loads", [])):
			sum_w += float(load["W"])
	return sum_w * (1.0 + loss_share)

func needed_w() -> float:
	return _needed_without_w(switched_off())

## What the running units give, or less when the strips on the blades that are fed cannot carry their waste heat.
func available_w(blades_fed_share: float) -> float:
	var leak_w := float(plant["strip_leak_in_burn_W"]) if load_state == load_state_of("BURN") else 0.0
	var carried_w := (float(plant["strip_W"]) - leak_w) * blades_fed_share
	return minf(float(plant["units_running"]) * float(plant["unit_W"]), carried_w / float(plant["unit_reject_W"]) * float(plant["unit_W"]))

# ------------------------------------------------------------------------------------------------------------------------------- switching

func enter_phase(phase: String, at_s: float, blades_fed_share: float) -> void:
	var next := load_state_of(phase)
	if next != load_state:
		load_state = next
		switch_off_what_does_not_fit(at_s, blades_fed_share)

func switch_off_what_does_not_fit(at_s: float, blades_fed_share: float) -> void:
	var off := switched_off().duplicate()
	for step: Dictionary in switch_off:
		if _needed_without_w(off) <= available_w(blades_fed_share):
			break
		if not step["id"] in off:
			off.append(step["id"])
	_change_to(off, at_s)

func loads_off(step: String, at_s: float) -> void:
	_change_to(switched_off() if step in switched_off() else switched_off() + [step], at_s)

func loads_back(step: String, at_s: float, blades_fed_share: float) -> String:
	var off := switched_off().filter(func(id: String) -> bool: return id != step)
	if _needed_without_w(off) > available_w(blades_fed_share):
		return "POWER"
	_change_to(off, at_s)
	return ""

func _change_to(off: Array, at_s: float) -> void:
	if off == switched_off():
		return
	if not "COOLERS" in off:
		coolers_rest_from_s = -1.0
	elif coolers_rest_from_s < 0.0:
		coolers_rest_from_s = at_s
	if float(changes[-1][0]) == at_s:
		changes[-1] = [at_s, off]
	else:
		changes = (changes + [[at_s, off]]).slice(-CHANGES_KEPT)

func coolers_rested_s(now_s: float) -> float:
	return now_s - coolers_rest_from_s if coolers_rest_from_s >= 0.0 else 0.0

# ------------------------------------------------------------------------------------------------------------------------------ the rings

func off_at(at_s: float) -> Array:
	for i in range(changes.size() - 1, 0, -1):
		if float(changes[i][0]) <= at_s:
			return changes[i][1]
	return changes[0][1]

## The ship second at which a ring step that starts at at_s has to end at the latest.
func next_change_after(at_s: float) -> float:
	for change: Array in changes:
		if float(change[0]) > at_s:
			return change[0]
	return INF

func unpowered(machine: String, at_s: float) -> bool:
	return _steps(off_at(at_s)).any(func(step: Dictionary) -> bool:
		return step.get("ring_machines", []).any(func(pattern: String) -> bool: return machine.match(pattern)))

## Takes the power from the ring machines that have none at the rings' own time and gives it back; what the crew closed stays closed.
func feed_the_rings(services: WfRingServices, st: Dictionary) -> void:
	for ring: String in RINGS:
		var dark: Array = without_power[ring]
		for machine: String in st["ring"][ring]["isolated"]:
			var stands: bool = st["ring"][ring]["isolated"][machine]
			if unpowered(machine, float(st["t_s"])):
				if not stands:
					services.set_isolated(st, ring, machine, true)
					dark.append(machine)
			elif machine in dark:
				services.set_isolated(st, ring, machine, false)
				dark.erase(machine)

# ---------------------------------------------------------------------------------------------------------------------------- persistence

func save() -> Dictionary:
	return {"load_state": load_state, "changes": changes.duplicate(true), "coolers_rest_from_s": coolers_rest_from_s, "without_power": without_power.duplicate(true)}

func restore(d: Dictionary) -> void:
	load_state = d["load_state"]
	changes = d["changes"].duplicate(true)
	coolers_rest_from_s = float(d["coolers_rest_from_s"])
	without_power = d["without_power"].duplicate(true)
