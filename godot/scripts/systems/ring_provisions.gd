class_name WfRingProvisions
extends RefCounted
## SYS-004 ring provisions (src/wayfarer/ring_provisions.py): the runtime copy of the water, waste and food of both habitat rings. The module
## owns the equations and explains them; this copy repeats its steps in the same order of operations and must reproduce the packaged proof
## within the packaged tolerance (verify()) before anyone shows its state. Air, heat and power stay in WfRingServices: `services` is that same
## model with this layout's machines added, and step() advances its state `st` and the provisions `pv` together.
## SIMULATION: PROTOTYPE values travel labelled in `doc`; what has no value is listed in doc["open"].

const RINGS := ["A", "B"]
const DAY_S := 86400.0
const HOUR_S := 3600.0
const STOCKS := ["potable", "solution", "grey_w", "grey_s", "brine_w", "brine_s", "trash_w", "trash_s", "brick_w", "brick_s", "body"]
const MASS_IN := ["packaged", "goods", "makeup", "o2_used", "co2_taken", "condensate"]
const MASS_OUT := ["o2_given", "co2_made", "vapour_crew", "vapour_plants", "vapour_dryer"]
const COUNTED := ["turnover", "cleaned", "won_back", "harvested", "harvested_c", "need_J", "fresh_J", "short_J", "short_water", "lamp_J"]

var doc := {}
var q := {}
var services: WfRingServices
var crops := {}
var beds := {"A": [], "B": []}
var CO2_PER_C := 0.0
var O2_PER_C := 0.0
var H2O_PER_C := 0.0
var SUGAR_PER_C := 0.0

static func load_package(ring_services: WfRingServices, layout := "today", path := "res://generated/wf_ring_provisions.json") -> WfRingProvisions:
	if ring_services == null or not FileAccess.file_exists(path):
		return null
	return with_layout(ring_services, JSON.parse_string(FileAccess.get_file_as_string(path)), layout)

static func with_layout(ring_services: WfRingServices, package: Dictionary, layout: String) -> WfRingProvisions:
	var a := WfRingProvisions.new()
	a.doc = package
	a.q = package["layouts"][layout]["params"]
	a.services = _with_machines(ring_services, package["layouts"][layout]["machines"])
	for c in a.q["crops"]:
		a.crops[c["id"]] = c
	for b in a.q["beds"]:
		(a.beds[b["ring"]] as Array).append(b)
	var carbon := float(package["constants"]["M_C"])
	a.CO2_PER_C = a.services.M_CO2 / carbon
	a.O2_PER_C = float(package["constants"]["M_O2"]) / carbon
	a.H2O_PER_C = float(package["constants"]["M_H2O"]) / carbon
	a.SUGAR_PER_C = a.CO2_PER_C + a.H2O_PER_C - a.O2_PER_C
	return a

static func _with_machines(from: WfRingServices, machines: Array, to := WfRingServices.new()) -> WfRingServices:
	for field in ["doc", "k", "slots", "conv_slots", "lru", "verified", "errors", "R", "R_V", "M_CO2", "H_FG", "CP_AIR", "CP_W", "M_AIR", "COIL_TOLERANCE_K", "COIL_MAX_ITERATIONS"]:
		to.set(field, from.get(field))
	to.p = from.p.duplicate()
	to.equipment = from.equipment + machines
	to.p["equipment"] = to.equipment
	return to

# ---- state -----------------------------------------------------------------------------------------------------------------------------

func canopy(crop: Dictionary, age_days: float) -> float:
	return minf(1.0, pow(age_days / float(crop["closure_days"]), float(crop["closure_exponent"])))

func grown_share(crop: Dictionary, age_days: float) -> float:
	var close := float(crop["closure_days"])
	var n := float(crop["closure_exponent"])
	var lit_days := age_days * canopy(crop, age_days) / (n + 1.0) if age_days < close else age_days - close * n / (n + 1.0)
	return lit_days / (float(crop["cycle_days"]) - close * n / (n + 1.0))

func solution_full(ring: String) -> float:
	var area := 0.0
	for b in beds[ring]:
		area += float(b["area_m2"])
	return float(q["solution_kg_m2"]) * area

func start() -> Dictionary:
	var ring := {}
	var acc := {}
	for r in RINGS:
		var rr := {}
		for key in STOCKS:
			rr[key] = 0.0
		rr["potable"] = float(q["potable_start"])
		rr["solution"] = solution_full(r)
		rr["slime"] = float(q["slime_start"])
		rr["makeup_open"] = false
		rr["pick_when_ripe"] = true
		rr["fresh"] = {}
		for c in q["crops"]:
			rr["fresh"][c["id"]] = 0.0
		rr["beds"] = {}
		for b in beds[r]:
			var c: Dictionary = crops[b["crop"]]
			var n := int(b["plantings"])
			var plantings := []
			for i in n:
				var age := (i + 0.5) / n * float(c["cycle_days"])
				var dry := float(c["grown_kg_m2"]) * float(b["area_m2"]) / n * grown_share(c, age)
				plantings.append({"age_days": age, "dry": dry, "water": dry * float(c["tissue_water"]), "sugar_c": 0.0})
			rr["beds"][b["id"]] = {"level": (q["lamp_shares"] as Array).size() + 1, "plantings": plantings}
		ring[r] = rr
		acc[r] = {}
		for key in MASS_IN + MASS_OUT + COUNTED:
			acc[r][key] = 0.0
	var pv := {"t_s": 0.0, "ring": ring, "food_store": float(q["food_store_kg"]), "acc": acc}
	var init := {}
	for r in RINGS:
		init[r] = {"mass": ring_mass(pv, r), "carbon": plant_carbon(pv, r)}
	pv["init"] = {"food_store": pv["food_store"], "ring": init}
	return pv

func plant_carbon(pv: Dictionary, ring: String) -> float:
	var total := 0.0
	for b in beds[ring]:
		var carbon := float(crops[b["crop"]]["carbon"])
		for x in pv["ring"][ring]["beds"][b["id"]]["plantings"]:
			total += float(x["dry"]) * carbon + float(x["sugar_c"])
	return total

func ring_mass(pv: Dictionary, ring: String) -> float:
	var rr: Dictionary = pv["ring"][ring]
	var total := 0.0
	for key in STOCKS:
		total += float(rr[key])
	for id in rr["fresh"]:
		total += float(rr["fresh"][id])
	for b in beds[ring]:
		for x in rr["beds"][b["id"]]["plantings"]:
			total += float(x["dry"]) + float(x["water"]) + float(x["sugar_c"]) * SUGAR_PER_C
	return total

# ---- what people do --------------------------------------------------------------------------------------------------------------------

func swap_membranes(pv: Dictionary, ring: String) -> void:
	var rr: Dictionary = pv["ring"][ring]
	var flush := minf(float(q["swap_flush_kg"]), float(rr["potable"]))
	rr["potable"] -= flush
	rr["brine_w"] += flush
	rr["slime"] = float(q["slime_start"])

func wash_more(pv: Dictionary, ring: String, kg: float) -> float:
	var rr: Dictionary = pv["ring"][ring]
	var got := minf(kg, float(rr["potable"]))
	rr["potable"] -= got
	rr["grey_w"] += got
	pv["acc"][ring]["turnover"] += got
	return got

func set_makeup(pv: Dictionary, ring: String, is_open: bool) -> void:
	pv["ring"][ring]["makeup_open"] = is_open

## 0 dark, 1 the smaller lamp group, 2 the larger, 3 both.
func set_lamps(pv: Dictionary, ring: String, bed: String, level: int) -> void:
	pv["ring"][ring]["beds"][bed]["level"] = level

func set_pick_when_ripe(pv: Dictionary, ring: String, on: bool) -> void:
	pv["ring"][ring]["pick_when_ripe"] = on

func is_ripe(pv: Dictionary, bed: Dictionary, planting: int) -> bool:
	return float(pv["ring"][bed["ring"]]["beds"][bed["id"]]["plantings"][planting]["age_days"]) >= float(crops[bed["crop"]]["cycle_days"]) - 1e-9

## Picks one planting at any age and sows it again; returns the fresh food in kg.
func harvest(pv: Dictionary, ring: String, bed_id: String, planting: int) -> float:
	var c := {}
	for b in beds[ring]:
		if b["id"] == bed_id:
			c = crops[b["crop"]]
	var rr: Dictionary = pv["ring"][ring]
	var x: Dictionary = rr["beds"][bed_id]["plantings"][planting]
	var food_dry := float(x["dry"]) * float(c["edible"])
	var food_water := food_dry * float(c["edible_water"]) / (1.0 - float(c["edible_water"]))
	var food := food_dry + food_water
	rr["fresh"][c["id"]] += food
	rr["trash_s"] += float(x["dry"]) - food_dry + float(x["sugar_c"]) * SUGAR_PER_C
	rr["trash_w"] += float(x["water"]) - food_water
	pv["acc"][ring]["harvested"] += food
	pv["acc"][ring]["harvested_c"] += float(x["dry"]) * float(c["carbon"]) + float(x["sugar_c"])
	for key in ["age_days", "dry", "water", "sugar_c"]:
		x[key] = 0.0
	return food

# ---- the flows of one step ---------------------------------------------------------------------------------------------------------------

func in_photoperiod(crop: Dictionary, bed: Dictionary, t_s: float) -> bool:
	return fmod(t_s / HOUR_S - float(bed["start_h"]) + 24.0 + 1e-9, 24.0) < float(crop["photoperiod_h"])

func group_wanted(pv: Dictionary, bed: Dictionary, group: int) -> bool:
	var level := int(pv["ring"][bed["ring"]]["beds"][bed["id"]]["level"])
	return in_photoperiod(crops[bed["crop"]], bed, float(pv["t_s"])) and (level == group + 1 or level > (q["lamp_shares"] as Array).size())

func switch_lamps(pv: Dictionary, st: Dictionary) -> void:
	for r in RINGS:
		var wanted := {}
		for b in beds[r]:
			if b["lamp"] != "GARDEN":
				for i in (q["lamp_shares"] as Array).size():
					wanted["%s.%d" % [b["lamp"], i + 1]] = group_wanted(pv, b, i)
		for lamp in q["lamp_W"]:
			var on: bool = wanted.get(lamp, false)
			if bool(st["ring"][r]["on"][lamp]) != on:
				services.set_on(st, r, lamp, on)

func _crew(pv: Dictionary, ring: String, n: int, dt: float) -> void:
	if n == 0:
		return
	var rr: Dictionary = pv["ring"][ring]
	var acc: Dictionary = pv["acc"][ring]
	var need_J := n * float(q["energy_W"]) * dt
	var left_J := need_J
	var food := 0.0
	for c in q["crops"]:
		var take := minf(minf(float(rr["fresh"][c["id"]]), n * float(c["serving_kg_s"]) * dt), left_J / float(c["energy_J_kg"]))
		rr["fresh"][c["id"]] -= take
		left_J -= take * float(c["energy_J_kg"])
		food += take
	acc["fresh_J"] += need_J - left_J
	var wanted := left_J / float(q["packaged_J_kg"])
	var in_store := float(pv["food_store"]) / float(q["gross_per_eaten"])
	var eaten := minf(wanted, in_store)
	var gross := minf(eaten * float(q["gross_per_eaten"]), float(pv["food_store"]))
	pv["food_store"] -= gross
	acc["packaged"] += gross
	acc["need_J"] += need_J
	acc["short_J"] += (wanted - eaten) * float(q["packaged_J_kg"])
	var adhered := gross * float(q["adhered_share"])
	var goods := n * float(q["goods"]) * dt
	acc["goods"] += goods
	rr["trash_w"] += adhered * float(q["adhered_moisture"]) + goods * float(q["goods_moisture"]) + n * float(q["fecal_w"]) * dt
	rr["trash_s"] += gross * float(q["packaging_share"]) + adhered * (1.0 - float(q["adhered_moisture"])) + goods * (1.0 - float(q["goods_moisture"])) + n * float(q["fecal_s"]) * dt
	var o2 := n * float(q["o2"]) * dt
	var thirst := n * float(q["body_out"]) * dt - o2 - food - wanted
	var drink := minf(maxf(thirst, 0.0), float(rr["potable"]))
	rr["potable"] -= drink
	var wash := minf(n * float(q["wash"]) * dt, float(rr["potable"]))
	rr["potable"] -= wash
	var extra_urine := maxf(-thirst, 0.0)
	rr["grey_w"] += wash + n * float(q["urine_w"]) * dt + extra_urine
	rr["grey_s"] += n * float(q["wash_s"]) * dt
	acc["turnover"] += drink + wash
	acc["short_water"] += maxf(thirst, 0.0) - drink + n * float(q["wash"]) * dt - wash
	acc["o2_used"] += o2
	acc["co2_made"] += n * float(q["co2"]) * dt
	acc["vapour_crew"] += n * float(q["vapour"]) * dt
	rr["body"] += food + eaten + drink + o2 - n * float(q["body_out"]) * dt - extra_urine

func _air_factor(x_co2: float) -> float:
	return minf(maxf((x_co2 - float(q["co2_zero"])) / (float(q["co2_full"]) - float(q["co2_zero"])), 0.0), 1.0)

func _humid_factor(rh: float) -> float:
	return minf(maxf((1.0 - rh) / (1.0 - float(q["humid_full"])), 0.0), 1.0)

func _lit_share(pv: Dictionary, bed: Dictionary, has_power: Callable, dt: float) -> float:
	if bed["lamp"] == "GARDEN":
		return 1.0 if has_power.call("GARDEN") else 0.0
	var share := 0.0
	for i in (q["lamp_shares"] as Array).size():
		var lamp := "%s.%d" % [bed["lamp"], i + 1]
		if group_wanted(pv, bed, i) and has_power.call(lamp):
			share += float(q["lamp_shares"][i])
			pv["acc"][bed["ring"]]["lamp_J"] += float(q["lamp_W"][lamp]) * dt
	return share * 24.0 / float(crops[bed["crop"]]["photoperiod_h"])

## Returns [vapour kg, CO2 taken kg, heat bound J].
func _plants(pv: Dictionary, ring: String, x_co2: float, rh: float, has_power: Callable, dt: float) -> Array:
	var rr: Dictionary = pv["ring"][ring]
	var acc: Dictionary = pv["acc"][ring]
	var air := _air_factor(x_co2)
	var humid := _humid_factor(rh)
	var lit := []
	var asked := 0.0
	for b in beds[ring]:
		var c: Dictionary = crops[b["crop"]]
		var light := _lit_share(pv, b, has_power, dt)
		for x in rr["beds"][b["id"]]["plantings"]:
			var age := float(x["age_days"])
			var leaves := 0.0 if age >= float(c["cycle_days"]) - 1e-9 else canopy(c, age) * light * float(b["area_m2"]) / float(b["plantings"]) * dt
			var gross_c := float(c["gross_c_kg_m2_s"]) * leaves * air
			var vapour := float(c["transpiration_kg_m2_s"]) * leaves * humid
			asked += vapour + gross_c * (H2O_PER_C + float(c["tissue_water"]) * float(c["carbon_use"]) / float(c["carbon"]))
			lit.append([c, x, gross_c, vapour])
	var watered := minf(1.0, float(rr["solution"]) / asked) if asked > 0.0 else 1.0
	var sugar_s := float(q["sugar_s"])
	var keep := exp(-dt / sugar_s)
	var vapour_sum := 0.0
	var net_c := 0.0
	for row in lit:
		var c: Dictionary = row[0]
		var x: Dictionary = row[1]
		var gross_c: float = row[2] * watered
		var vapour: float = row[3] * watered
		var sugar_c := float(x["sugar_c"]) * keep + gross_c / dt * sugar_s * (1.0 - keep)
		var used_c := float(x["sugar_c"]) + gross_c - sugar_c
		var grown_c := float(c["carbon_use"]) * used_c
		var breathed_c := used_c - grown_c
		var dry := grown_c / float(c["carbon"])
		var tissue := minf(dry * float(c["tissue_water"]), maxf(float(rr["solution"]), 0.0))
		x["sugar_c"] = sugar_c
		x["dry"] += dry
		x["water"] += tissue
		x["age_days"] = minf(float(x["age_days"]) + dt / DAY_S, float(c["cycle_days"]))
		rr["solution"] += breathed_c * H2O_PER_C - gross_c * H2O_PER_C + grown_c * SUGAR_PER_C - dry - tissue - vapour
		vapour_sum += vapour
		net_c += gross_c - breathed_c
	if rr["pick_when_ripe"]:
		for b in beds[ring]:
			for i in int(b["plantings"]):
				if is_ripe(pv, b, i):
					harvest(pv, ring, b["id"], i)
	acc["vapour_plants"] += vapour_sum
	acc["co2_taken"] += net_c * CO2_PER_C
	acc["o2_given"] += net_c * O2_PER_C
	return [vapour_sum, net_c * CO2_PER_C, vapour_sum * services.H_FG + net_c * float(q["sugar_J_kg_c"])]

func membrane_flow(rr: Dictionary) -> float:
	return float(q["membrane_kg_s"]) / (1.0 + float(rr["slime"]) * float(q["slime_drag"]))

func _membranes(pv: Dictionary, ring: String, has_power: Callable, dt: float) -> void:
	var rr: Dictionary = pv["ring"][ring]
	if has_power.call("WATER") and float(rr["grey_w"]) > 0.0:
		var passed := minf(membrane_flow(rr) * dt, float(rr["grey_w"]))
		var solids := float(rr["grey_s"]) * passed / float(rr["grey_w"])
		var clean := passed * float(q["recovery"])
		rr["grey_w"] -= passed
		rr["grey_s"] -= solids
		rr["potable"] += clean
		rr["brine_w"] += passed - clean
		rr["brine_s"] += solids
		pv["acc"][ring]["cleaned"] += clean
	rr["slime"] = 1.0 / (1.0 + (1.0 / float(rr["slime"]) - 1.0) * exp(-float(q["slime_rate"]) * dt))

func _dryer(pv: Dictionary, ring: String, has_power: Callable, dt: float) -> float:
	var rr: Dictionary = pv["ring"][ring]
	if not has_power.call("DRYER"):
		return 0.0
	var wet := []
	for key in ["brine", "trash"]:
		wet.append(maxf(float(rr[key + "_w"]) - float(q["brick_ratio"]) * float(rr[key + "_s"]), 0.0))
	var free: float = wet[0] + wet[1]
	if free <= 0.0:
		return 0.0
	var vapour := minf(float(q["dryer_kg_s"]) * dt, free)
	var share := vapour / free
	for i in 2:
		var key: String = ["brine", "trash"][i]
		var solids := float(rr[key + "_s"]) * share
		var left: float = (float(rr[key + "_w"]) - wet[i]) * share
		rr[key + "_s"] -= solids
		rr[key + "_w"] -= wet[i] * share + left
		rr["brick_s"] += solids
		rr["brick_w"] += left
	pv["acc"][ring]["vapour_dryer"] += vapour
	pv["acc"][ring]["won_back"] += vapour
	return vapour

func _refill(pv: Dictionary, ring: String) -> void:
	var rr: Dictionary = pv["ring"][ring]
	var full := float(q["potable_start"])
	if rr["makeup_open"] and float(rr["potable"]) < full:
		pv["acc"][ring]["makeup"] += full - float(rr["potable"])
		rr["potable"] = full
	var missing := solution_full(ring) - float(rr["solution"])
	var spare := float(rr["potable"]) - float(q["crop_reserve"]) * full
	if missing > 0.0 and spare > 0.0:
		var given := minf(missing, spare)
		rr["potable"] -= given
		rr["solution"] += given

func flows(pv: Dictionary, ring: String, n: int, x_co2: float, rh: float, has_power: Callable, dt: float) -> Dictionary:
	_refill(pv, ring)
	_crew(pv, ring, n, dt)
	var plants := _plants(pv, ring, x_co2, rh, has_power, dt)
	_membranes(pv, ring, has_power, dt)
	var dried := _dryer(pv, ring, has_power, dt)
	return {"vapour": (plants[0] + dried) / dt, "co2": plants[1] / dt, "heat_W": (plants[2] + dried * services.H_FG) / dt}

func take_condensate(pv: Dictionary, ring: String, kg: float) -> void:
	var rr: Dictionary = pv["ring"][ring]
	var to_plants := minf(maxf(solution_full(ring) - float(rr["solution"]), 0.0), kg)
	rr["solution"] += to_plants
	rr["grey_w"] += kg - to_plants
	pv["acc"][ring]["condensate"] += kg

# ---- the coupled step --------------------------------------------------------------------------------------------------------------------

func _derivs(st: Dictionary, plan: Dictionary, y: PackedFloat64Array, given: Dictionary) -> PackedFloat64Array:
	return add_to(services.derivs(st, plan, y), given)

func add_to(dy: PackedFloat64Array, given: Dictionary) -> PackedFloat64Array:
	for i in RINGS.size():
		var o := i * WfRingServices.Y_RING
		var g: Dictionary = given[RINGS[i]]
		dy[o] -= g["heat_W"] / float(services.p["C"])
		dy[o + 1] += g["vapour"]
		dy[o + 2] -= g["co2"]
		dy[o + 3] += g["vapour"]
		dy[o + 6] += g["co2"]
		dy[o + 8] -= g["heat_W"]
	return dy

func _services_step(st: Dictionary, plan: Dictionary, given: Dictionary, dt: float) -> void:
	var y := services.pack_y(st)
	var k1 := _derivs(st, plan, y, given)
	var k2 := _derivs(st, plan, WfRingServices._axpy(y, 0.5 * dt, k1), given)
	var k3 := _derivs(st, plan, WfRingServices._axpy(y, 0.5 * dt, k2), given)
	var k4 := _derivs(st, plan, WfRingServices._axpy(y, dt, k3), given)
	var out := PackedFloat64Array()
	out.resize(y.size())
	for i in y.size():
		out[i] = y[i] + dt / 6.0 * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
	var o := WfRingServices.Y_RING * RINGS.size()
	for j in 3:
		if out[o + j] < 0.0:
			var short := -out[o + j]
			out[o + j] = 0.0
			out[o + 3 + (0 if j == 0 else 1 + j)] -= short
			out[o + 7] -= short
			out[o + 8] += short
	services.unpack_y(st, out)
	st["t_s"] = float(st["t_s"]) + dt
	st["plan"] = plan

func step(st: Dictionary, pv: Dictionary, dt: float) -> void:
	switch_lamps(pv, st)
	var plan := services.settle(st)
	var given := flows_in_air(st, plan, pv, dt)
	var condensed := {}
	for r in RINGS:
		condensed[r] = float(st["acc"][r + ".w_cond"])
	_services_step(st, plan, given, dt)
	for r in RINGS:
		take_condensate(pv, r, float(st["acc"][r + ".w_cond"]) - condensed[r])
	pv["t_s"] += dt

## The flows of both rings from the air, the people and the powered machines of `st`.
func flows_in_air(st: Dictionary, plan: Dictionary, pv: Dictionary, dt: float) -> Dictionary:
	var given := {}
	for r in RINGS:
		var rr: Dictionary = st["ring"][r]
		var run: Dictionary = plan["run"][r]
		given[r] = flows(pv, r, int(st["occ"][r]), services.x_co2(float(rr["T"]), float(rr["m_c"])), services.rh(float(rr["T"]), float(rr["m_w"])),
			func(machine: String) -> bool: return WfRingServices._powered(run, machine), dt)
	return given

## Weeks and months without the air model: every machine powered, steady CO2 and humidity, all vapour condensed.
func run_ahead(pv: Dictionary, occupants: Dictionary, days: float, dt := HOUR_S, x_co2 := 0.003, rh := 0.45) -> void:
	for _i in int(round(days * DAY_S / dt)):
		for r in RINGS:
			step_ahead(pv, r, int(occupants[r]), x_co2, rh, func(_machine: String) -> bool: return true, dt)
		pv["t_s"] += dt

func step_ahead(pv: Dictionary, ring: String, n: int, x_co2: float, rh: float, has_power: Callable, dt: float) -> void:
	var g := flows(pv, ring, n, x_co2, rh, has_power, dt)
	take_condensate(pv, ring, g["vapour"] * dt + n * float(q["vapour"]) * dt)

# ---- ledgers and readouts ------------------------------------------------------------------------------------------------------------------

func ledgers(pv: Dictionary) -> Dictionary:
	var out := {}
	var packaged := 0.0
	for r in RINGS:
		var a: Dictionary = pv["acc"][r]
		var i0: Dictionary = pv["init"]["ring"][r]
		var moved := 0.0
		for key in MASS_IN:
			moved += float(a[key])
		for key in MASS_OUT:
			moved -= float(a[key])
		out[r + ".mass_kg"] = ring_mass(pv, r) - float(i0["mass"]) - moved
		out[r + ".plant_carbon_kg"] = plant_carbon(pv, r) - float(i0["carbon"]) + float(a["harvested_c"]) - float(a["co2_taken"]) / CO2_PER_C
		packaged += float(a["packaged"])
	out["food_store_kg"] = float(pv["init"]["food_store"]) - float(pv["food_store"]) - packaged
	return out

## What a panel can show. Days and shares are null while they have no meaning.
func readout(pv: Dictionary, occupants: Dictionary) -> Dictionary:
	var people := 0
	var need := 0.0
	var fresh := 0.0
	for r in RINGS:
		people += int(occupants[r])
		need += float(pv["acc"][r]["need_J"])
		fresh += float(pv["acc"][r]["fresh_J"])
	var share := fresh / need if need > 0.0 else 0.0
	var a_day := people * float(q["food_kg_d"])
	var out := {"t_s": pv["t_s"], "food_store_kg": pv["food_store"], "fresh_share": share, "days_on_packages": null, "days_as_now": null, "rings": {}}
	if people > 0:
		out["days_on_packages"] = float(pv["food_store"]) / a_day
		if share < 1.0:
			out["days_as_now"] = float(pv["food_store"]) / (a_day * (1.0 - share))
	for r in RINGS:
		var rr: Dictionary = pv["ring"][r]
		var a: Dictionary = pv["acc"][r]
		var row := {}
		for key in STOCKS:
			row[key] = rr[key]
		row["slime"] = rr["slime"]
		row["flow_share"] = membrane_flow(rr) / float(q["membrane_kg_s"])
		var fresh_kg := 0.0
		var fresh_J := 0.0
		for c in q["crops"]:
			fresh_kg += float(rr["fresh"][c["id"]])
			fresh_J += float(rr["fresh"][c["id"]]) * float(c["energy_J_kg"])
		row["fresh_kg"] = fresh_kg
		row["fresh_person_days"] = fresh_J / (float(q["energy_W"]) * DAY_S)
		row["o2_share"] = float(a["o2_given"]) / float(a["o2_used"]) if float(a["o2_used"]) > 0.0 else null
		row["co2_share"] = float(a["co2_taken"]) / float(a["co2_made"]) if float(a["co2_made"]) > 0.0 else null
		row["beds"] = {}
		for b in beds[r]:
			var ripe := []
			for x in rr["beds"][b["id"]]["plantings"]:
				ripe.append(minf(float(x["age_days"]) / float(crops[b["crop"]]["cycle_days"]), 1.0))
			row["beds"][b["id"]] = {"level": rr["beds"][b["id"]]["level"], "ripe": ripe}
		out["rings"][r] = row
	return out

# ---- proof ---------------------------------------------------------------------------------------------------------------------------------

func apply(st: Dictionary, pv: Dictionary, event: Array) -> void:
	match str(event[1]):
		"services": services.apply(st, [event[0]] + event.slice(2))
		"lamps": set_lamps(pv, event[2], event[3], int(event[4]))
		"swap": swap_membranes(pv, event[2])
		"wash": wash_more(pv, event[2], float(event[3]))
		"pick": harvest(pv, event[2], event[3], int(event[4]))
		"makeup": set_makeup(pv, event[2], bool(event[3]))
		"pick_when_ripe": set_pick_when_ripe(pv, event[2], bool(event[3]))

## Every case of wf_ring_provisions_cases.json replayed: {name: {points, worst share of the tolerance, failures}}.
static func verify(ring_services: WfRingServices, package: Dictionary, proof: Dictionary) -> Dictionary:
	var out := {}
	for name in proof:
		var case: Dictionary = proof[name]
		out[name] = with_layout(ring_services, package, case["layout"])._replayed(case)
	return out

func _replayed(case: Dictionary) -> Dictionary:
	var pv := start()
	var st := services.start(case["occupants"])
	var in_air := not case.has("x_co2")
	var dt := float(case["dt_s"])
	var want: Array = case["checkpoints"]
	var result := {"points": 1, "worst": 0.0, "failures": []}
	_compare(want[0], pv, "start", result)
	var next := 0
	while float(pv["t_s"]) < float(case["end_s"]) - 1e-6:
		while next < case["events"].size() and float(case["events"][next][0]) <= float(pv["t_s"]) + 1e-6:
			apply(st, pv, case["events"][next])
			next += 1
		if in_air:
			step(st, pv, dt)
		else:
			run_ahead(pv, case["occupants"], dt / DAY_S, dt, float(case["x_co2"]), float(case["rh"]))
		var turn := float(pv["t_s"]) / float(case["every_s"])
		if absf(turn - roundf(turn)) < 1e-9:
			var got := pv.duplicate()
			if in_air:
				got["services"] = services.snapshot(st)
			if int(result["points"]) < want.size():
				_compare(want[result["points"]], got, "%.0f h" % (float(pv["t_s"]) / HOUR_S), result)
			result["points"] += 1
	if int(result["points"]) != want.size():
		result["failures"].append("%d checkpoints, the package has %d" % [result["points"], want.size()])
	return result

func _compare(want: Variant, got: Variant, at: String, result: Dictionary) -> void:
	if want is Dictionary:
		for key in want:
			_compare(want[key], got[key], "%s.%s" % [at, key], result)
	elif want is Array:
		for i in want.size():
			_compare(want[i], got[i], "%s.%d" % [at, i], result)
	elif want is bool:
		if want != bool(got):
			result["failures"].append("%s: %s, the module %s" % [at, got, want])
	else:
		var allowed := float(doc["tolerance"]["abs"]) + float(doc["tolerance"]["rel"]) * maxf(absf(float(got)), absf(float(want)))
		var share := absf(float(got) - float(want)) / allowed
		result["worst"] = maxf(result["worst"], share)
		if share > 1.0:
			result["failures"].append("%s: %s, the module %s" % [at, got, want])
