class_name WfRefugeLife
extends RefCounted
## SYS-005 refuge life (src/wayfarer/refuge_life.py): the runtime copy of the sealed storm refuge. It repeats the module's step on the packaged
## parameters and is given out only if it reproduces the packaged proof. The state is a Dictionary shaped as the module's `st`. Nothing shows it yet.

const FILE := "res://generated/wf_refuge_life.json"
const STEP_S := 60.0
const LOOK_AHEAD_S := 120.0                # the longest step the stirred wall allows
const HOUR_S := 3600.0
const GASES := ["T", "m_w", "m_o2", "m_c"]
const STORES := ["oxygen", "co2_room", "water", "food"]
const COUNTED := ["heat_people", "heat_machines", "heat_cartridges", "heat_out", "vapour_people", "vapour_cartridges", "condensed", "breathed_o2", "valve_o2",
	"breathed_co2", "taken_co2"]
const SUPPLIES := ["FAN", "OXYGEN", "MODULE_1", "MODULE_2", "PUMP"]
const LIMITS := ["co2", "oxygen", "feels_like", "wet_bulb"]
const SEEN := ["humidity", "oxygen_kPa", "co2_kPa", "pressure_kPa", "feels_like_K", "wet_bulb_K"]

var doc := {}
var p := {}
var k := {}
var worst_share_of_tolerance := 0.0

static func load_package(path := FILE) -> WfRefugeLife:
	if not FileAccess.file_exists(path):
		return null
	var life := WfRefugeLife.new()
	life.doc = JSON.parse_string(FileAccess.get_file_as_string(path))
	life.p = life.doc["params"]
	life.k = life.doc["constants"]
	if not life._reproduces(life.doc["proof"]):
		push_error("REFUGE LIFE: the model does not reproduce its proof")
		return null
	return life

# ---- the air and the wall ------------------------------------------------------------------------------------------------------------

func p_sat(T: float) -> float:
	var t := T - 273.15
	return 610.94 * exp(17.625 * t / (t + 243.04))

func rho_sat(T: float) -> float:
	return p_sat(T) / (k["R_V"] * T)

func gas_kg(T: float, pressure_Pa: float, molar_kg: float) -> float:
	return pressure_Pa * p["V_m3"] / (k["R"] * T) * molar_kg

func partial_kPa(T: float, kg: float, molar_kg: float) -> float:
	return kg / molar_kg * k["R"] * T / p["V_m3"] / 1000.0

func _air_J_K() -> float:
	return gas_kg(p["room_start_K"], p["P_Pa"], k["M_AIR"]) * k["CP_AIR"]

func _layer_J_K(i: int) -> float:
	var inner: float = p["wall_m2"] * p["wall_depth_m"] / p["layers"] * k["WATER_KG_M3"] * k["CP_W"]
	return inner * (0.5 if i == 0 or i == int(p["layers"]) else 1.0)

## Sensible heat (W) and vapour (kg/s) of one person: what the warm room no longer takes as heat leaves as vapour.
func _person(T: float) -> PackedFloat64Array:
	var share := clampf((p["skin_K"] - T) / (p["skin_K"] - p["cabin_K"]), 0.0, 2.0)
	var sensible: float = p["sensible_W"] * share
	var vapour: float = p["vapour_kg_s"] + (p["sensible_W"] - sensible) / k["H_FG"]
	return PackedFloat64Array([p["effort"] * sensible, p["effort"] * maxf(vapour, 0.0)])

# ---- state and operations ------------------------------------------------------------------------------------------------------------

## The door has just shut. filled: the share of every store that is there.
func start(people := -1, filled := 1.0) -> Dictionary:
	var T: float = p["room_start_K"]
	var wall := PackedFloat64Array()
	wall.resize(int(p["layers"]) + 1)
	wall.fill(p["wall_start_K"])
	var st := {"t_s": 0.0, "people": int(p["people"]) if people < 0 else people, "T": T,
		"m_w": p["start_humidity"] * p_sat(T) * p["V_m3"] / (k["R_V"] * T), "m_o2": gas_kg(T, p["oxygen_Pa"], k["M_O2"]),
		"m_c": gas_kg(T, p["co2_start_share"] * p["P_Pa"], k["M_CO2"]), "n2_kg": gas_kg(T, p["P_Pa"] - p["oxygen_Pa"], k["M_N2"]), "wall": wall,
		"left": {}, "energy": [], "on": {}, "failed": {}, "short": {"water": 0.0, "food": 0.0}, "used_J": 0.0, "co2_kPa_s": 0.0, "counted": {}}
	for store in STORES:
		st["left"][store] = p["stores"][store] * filled
	for module in p["stores"]["energy"]:
		st["energy"].append(module * filled)
	for load_id in p["loads_W"]:
		st["on"][load_id] = true
	for supply in SUPPLIES:
		st["failed"][supply] = false
	for row in COUNTED:
		st["counted"][row] = 0.0
	return st

func switch(st: Dictionary, load_id: String, on: bool) -> void:
	st["on"][load_id] = on

## A failed module keeps its energy and gives none.
func set_failed(st: Dictionary, supply: String, failed: bool) -> void:
	st["failed"][supply] = failed

func set_people(st: Dictionary, people: int) -> void:
	st["people"] = people

func apply(st: Dictionary, event: Array) -> void:
	match str(event[1]):
		"switch": switch(st, event[2], event[3])
		"failed": set_failed(st, event[2], event[3])
		"people": set_people(st, int(event[3]))

func usable_J(st: Dictionary) -> float:
	var sum := 0.0
	for i in st["energy"].size():
		if not st["failed"]["MODULE_%d" % (i + 1)]:
			sum += st["energy"][i]
	return sum

## The machines that run now. With less left than a step needs the room goes dark.
func running(st: Dictionary) -> Array:
	var wanted := []
	for load_id in p["loads_W"]:
		if st["on"][load_id] and not st["failed"].get(load_id, false) and (load_id != "HEATER" or st["T"] < p["warm_to_K"]):
			wanted.append(load_id)
	return wanted if _machines_W(wanted) * STEP_S <= usable_J(st) else []

func _machines_W(runs: Array) -> float:
	var sum := 0.0
	for load_id in runs:
		sum += p["loads_W"][load_id]
	return sum

# ---- the step ------------------------------------------------------------------------------------------------------------------------

func _flows(st: Dictionary, dt: float) -> Dictionary:
	var runs := running(st)
	var n: float = st["people"]
	var breathed := minf(n * p["effort"] * p["o2_kg_s"], st["m_o2"] / dt)
	var wanted := gas_kg(st["T"], p["oxygen_Pa"], k["M_O2"])
	var valve := 0.0
	if not st["failed"]["OXYGEN"]:
		valve = minf(minf(maxf(breathed + (wanted - st["m_o2"]) / p["settles_s"], 0.0), p["valve_kg_s"]), st["left"]["oxygen"] / dt)
	var per_s: float = p["cleaned_m3_s"] / p["V_m3"] if "FAN" in runs else 0.0
	var last_of_cartridges: bool = per_s * st["m_c"] * dt >= st["left"]["co2_room"]
	var blown: float = p["blown_W_m2K"] * (1.0 if "FAN" in runs else p["still_air_share"])
	return {"machines_W": _machines_W(runs), "breathed_o2": breathed, "valve_o2": valve, "breathed_co2": n * p["effort"] * p["co2_kg_s"], "people": n,
		"cleaning_per_s": 0.0 if last_of_cartridges else per_s, "cleaning_kg_s": st["left"]["co2_room"] / dt if last_of_cartridges else 0.0,
		"film": p["radiant_W_m2K"] + blown, "blown": blown, "water_W_mK": k["WATER_W_MK"] * (p["stirred"] if "PUMP" in runs else 1.0)}

func _derivs(f: Dictionary, y: PackedFloat64Array) -> PackedFloat64Array:
	var layers := int(p["layers"])
	var T := y[0]
	var V: float = p["V_m3"]
	var wall_m2: float = p["wall_m2"]
	var one := _person(T)
	var sensible: float = f["people"] * one[0]
	var vapour: float = f["people"] * one[1]
	var taken: float = f["cleaning_kg_s"] + f["cleaning_per_s"] * y[3]
	var to_wall: float = wall_m2 * f["film"] * (T - y[4])
	var rho_air: float = p["P_Pa"] * k["M_AIR"] / (k["R"] * T)
	var wets_m_s: float = f["blown"] / (rho_air * k["CP_AIR"] * k["LEWIS_TO_TWO_THIRDS"])
	var on_the_wall := wall_m2 * wets_m_s * maxf(y[1] / V - rho_sat(y[4]), 0.0)
	var fog: float = maxf(y[1] - rho_sat(T) * V, 0.0) / k["FOG_SETTLES_S"]
	var condensed := on_the_wall + fog
	var conductance: float = f["water_W_mK"] * wall_m2 * layers / p["wall_depth_m"]
	var out: float = p["outside_W_m2K"] * wall_m2 * (y[4 + layers] - p["outside_K"])
	var cartridge_W: float = p["cartridge_J_kg"] * taken
	var wet_cartridges: float = p["cartridge_vapour"] * taken
	var d := PackedFloat64Array([
		(sensible + f["machines_W"] + cartridge_W + k["H_FG"] * fog - to_wall) / (_air_J_K() + p["furnishings_J_K"]),
		vapour + wet_cartridges - condensed, f["valve_o2"] - f["breathed_o2"], f["breathed_co2"] - taken])
	var into: float = to_wall + k["H_FG"] * on_the_wall
	for i in layers + 1:
		var onward := out if i == layers else conductance * (y[4 + i] - y[5 + i])
		d.append((into - onward) / _layer_J_K(i))
		into = onward
	d.append_array(PackedFloat64Array([sensible, f["machines_W"], cartridge_W, out, vapour, wet_cartridges, condensed, f["breathed_o2"], f["valve_o2"],
		f["breathed_co2"], taken]))
	return d

static func _ahead(y: PackedFloat64Array, dt: float, slope: PackedFloat64Array) -> PackedFloat64Array:
	var out := y.duplicate()
	for i in y.size():
		out[i] = y[i] + dt * slope[i]
	return out

func _spend(st: Dictionary, energy_J: float) -> void:
	for i in st["energy"].size():
		if not st["failed"]["MODULE_%d" % (i + 1)]:
			var given := minf(st["energy"][i], energy_J)
			st["energy"][i] -= given
			energy_J -= given

func step(st: Dictionary, dt := STEP_S) -> void:
	var layers := int(p["layers"])
	var f := _flows(st, dt)
	var y := PackedFloat64Array()
	for gas in GASES:
		y.append(st[gas])
	y.append_array(st["wall"])
	for row in COUNTED:
		y.append(st["counted"][row])
	var k1 := _derivs(f, y)
	var k2 := _derivs(f, _ahead(y, 0.5 * dt, k1))
	var k3 := _derivs(f, _ahead(y, 0.5 * dt, k2))
	var k4 := _derivs(f, _ahead(y, dt, k3))
	for i in y.size():
		y[i] += dt / 6.0 * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
	var taken_before: float = st["counted"]["taken_co2"]
	for i in GASES.size():
		st[GASES[i]] = y[i]
	st["wall"] = y.slice(4, 5 + layers)
	for i in COUNTED.size():
		st["counted"][COUNTED[i]] = y[5 + layers + i]
	st["left"]["oxygen"] = maxf(st["left"]["oxygen"] - f["valve_o2"] * dt, 0.0)
	st["left"]["co2_room"] = maxf(st["left"]["co2_room"] - (st["counted"]["taken_co2"] - taken_before), 0.0)
	for store in ["water", "food"]:
		var need: float = f["people"] * p[store + "_kg_s"] * dt
		var given := minf(need, st["left"][store])
		st["left"][store] -= given
		st["short"][store] += need - given
	_spend(st, f["machines_W"] * dt)
	st["used_J"] += f["machines_W"] * dt
	st["co2_kPa_s"] += partial_kPa(st["T"], st["m_c"], k["M_CO2"]) * dt
	st["t_s"] += dt

# ---- what the room is like -----------------------------------------------------------------------------------------------------------

## Apparent temperature: the heat index of the US National Weather Service, as the module.
static func feels_like_K(T: float, humidity: float) -> float:
	var F := (T - 273.15) * 1.8 + 32.0
	var H := minf(humidity, 1.0) * 100.0
	var index := 0.5 * (0.5 * (F + 61.0 + (F - 68.0) * 1.2 + H * 0.094) + F)
	if index >= 80.0:
		index = (-42.379 + 2.04901523 * F + 10.14333127 * H - 0.22475541 * F * H - 6.83783e-3 * F * F - 5.481717e-2 * H * H
			+ 1.22874e-3 * F * F * H + 8.5282e-4 * F * H * H - 1.99e-6 * F * F * H * H)
		if H > 85.0 and F <= 87.0:
			index += (H - 85.0) / 10.0 * (87.0 - F) / 5.0
	return (index - 32.0) / 1.8 + 273.15

func wet_bulb_K(T: float, vapour_Pa: float, pressure_Pa: float) -> float:
	var low := T - 60.0
	var high := T
	for _i in 40:
		var middle := 0.5 * (low + high)
		if p_sat(middle) - k["PSYCHROMETER_PER_K"] * pressure_Pa * (T - middle) > vapour_Pa:
			high = middle
		else:
			low = middle
	return 0.5 * (low + high)

func readout(st: Dictionary) -> Dictionary:
	var T: float = st["T"]
	var vapour_Pa := partial_kPa(T, st["m_w"], k["R"] / k["R_V"]) * 1000.0
	var humidity := vapour_Pa / p_sat(T)
	var oxygen := partial_kPa(T, st["m_o2"], k["M_O2"])
	var co2 := partial_kPa(T, st["m_c"], k["M_CO2"])
	var pressure := oxygen + co2 + vapour_Pa / 1000.0 + partial_kPa(T, st["n2_kg"], k["M_N2"])
	return {"T_K": T, "humidity": humidity, "oxygen_kPa": oxygen, "co2_kPa": co2, "pressure_kPa": pressure, "feels_like_K": feels_like_K(T, humidity),
		"wet_bulb_K": wet_bulb_K(T, vapour_Pa, pressure * 1000.0), "wall_K": st["wall"][0], "runs": running(st), "energy_J": usable_J(st)}

## The limits the room has passed.
func passed(seen: Dictionary) -> Array:
	var limit: Dictionary = p["limits"]
	var over := {"co2": seen["co2_kPa"] > limit["co2_kPa"], "oxygen": seen["oxygen_kPa"] < limit["oxygen_kPa"],
		"feels_like": seen["feels_like_K"] > limit["feels_like_K"], "wet_bulb": seen["wet_bulb_K"] > limit["wet_bulb_K"]}
	return LIMITS.filter(func(id: String) -> bool: return over[id])

## From this state on: the hour of every limit passed and every store emptied, and the limit that ends the stay. The state stays as it is.
func outlook(from: Dictionary, events := [], until_h := 120.0, dt := STEP_S) -> Dictionary:
	var st := from.duplicate(true)
	var due := events.duplicate()
	var limits := {}
	var stores := {}
	var ends_by := ""
	while st["t_s"] < until_h * HOUR_S - 1e-6:
		while not due.is_empty() and due[0][0] * HOUR_S <= st["t_s"] + 1e-6:
			apply(st, due.pop_front())
		step(st, dt)
		var hour: float = st["t_s"] / HOUR_S
		for id in passed(readout(st)):
			if not limits.has(id):
				limits[id] = hour
				ends_by = id if ends_by == "" else ends_by
		for store in STORES:
			if st["left"][store] <= 0.0 and not stores.has(store):
				stores[store] = hour
		if not stores.has("energy") and running(st).is_empty() and true in st["on"].values():
			stores["energy"] = hour
	return {"ends_by": ends_by, "lasts_h": limits.get(ends_by, INF), "limits_h": limits, "stores_h": stores}

# ---- the proof ------------------------------------------------------------------------------------------------------------------------

func numbers(st: Dictionary) -> PackedFloat64Array:
	var row := PackedFloat64Array()
	for gas in GASES:
		row.append(st[gas])
	row.append_array(st["wall"])
	for store in STORES:
		row.append(st["left"][store])
	row.append_array(PackedFloat64Array(st["energy"]))
	row.append_array(PackedFloat64Array([st["short"]["water"], st["short"]["food"], st["used_J"], st["co2_kPa_s"]]))
	for count in COUNTED:
		row.append(st["counted"][count])
	var seen := readout(st)
	for reading in SEEN:
		row.append(seen[reading])
	return row

func _reproduces(proof: Dictionary) -> bool:
	var st := start(int(proof["people"]), proof["filled"])
	var due: Array = proof["events"].duplicate()
	var steps_per_row := roundi(proof["every_h"] * HOUR_S / proof["step_s"])
	for row in proof["rows"].size():
		if row > 0:
			for _i in steps_per_row:
				while not due.is_empty() and due[0][0] * HOUR_S <= st["t_s"] + 1e-6:
					apply(st, due.pop_front())
				step(st, proof["step_s"])
		if not _agrees(numbers(st), proof["rows"][row]):
			return false
	return true

func _agrees(got: PackedFloat64Array, want: Array) -> bool:
	if got.size() != want.size():
		return false
	for i in got.size():
		var allowed: float = doc["tolerance"]["abs"] + doc["tolerance"]["rel"] * maxf(absf(got[i]), absf(want[i]))
		worst_share_of_tolerance = maxf(worst_share_of_tolerance, absf(got[i] - want[i]) / allowed)
	return worst_share_of_tolerance <= 1.0
