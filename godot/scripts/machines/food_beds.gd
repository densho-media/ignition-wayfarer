class_name WfFoodBeds
## What each farm bed of a ring draws, breathes and bears, read from the one live ring (WfLiveRing) with the model's own factors
## (WfRingProvisions). It adds up what the model already counts; no growth and no yield of its own. PROTOTYPE: how the lamps stand at first.

const RING := "A"                       # where nothing else is said
const CREW := 12
const LAYOUT := "farms"
const LAMPS_AT_FIRST := {"A": {"farm_leaf": 3, "farm_fruit": 3, "farm_potato": 2, "farm_wheat": 1}, "B": {"farm_leaf": 3, "farm_fruit": 3}}
const RESTS_AT_FIRST := "GARDEN"
const FULL_LEVEL := 3

## The farm bays are in this ring from now on. A ring's cooler cannot carry their lamps and the Garden's together, so its Garden rests.
static func join(live: WfLiveRing, ring := RING) -> void:
	live.layout = LAYOUT
	if live.was_touched() and WfSession.habitat[WfLiveRing.KEPT_AS].get("layout", "") != LAYOUT:
		WfSession.habitat.erase(WfLiveRing.KEPT_AS)
	if not ring in live.farms_in:
		live.farms_in.append(ring)
	if live.opening.is_empty():
		live.opening.append(_leave_the_rings.bind(live.farms_in))

static func _leave_the_rings(model: WfProvisionedServices, state: Dictionary, with_farms: Array) -> void:
	var provisions := model.provisions
	var pv: Dictionary = state["pv"]
	model.set_occupants(state, {"A": CREW / 2, "B": CREW / 2})
	for ring in WfRingProvisions.RINGS:
		var lamps: Dictionary = LAMPS_AT_FIRST[ring] if ring in with_farms else {}
		if ring in with_farms:
			model.set_on(state, ring, RESTS_AT_FIRST, false)
		for bed in provisions.beds[ring]:
			if bed["lamp"] == RESTS_AT_FIRST:
				continue
			var level := int(lamps.get(bed["id"], 0))
			provisions.set_lamps(pv, ring, bed["id"], level)
			_grown_under(pv["ring"][ring]["beds"][bed["id"]]["plantings"], share_of_level(provisions, level))
		pv["init"]["ring"][ring] = {"mass": provisions.ring_mass(pv, ring), "carbon": provisions.plant_carbon(pv, ring)}

## Plants that have stood under dimmer lamps so far are that much smaller; without lamps there are none.
static func _grown_under(plantings: Array, light: float) -> void:
	for planting in plantings:
		planting["dry"] *= light
		planting["water"] *= light
		if light == 0.0:
			planting["age_days"] = 0.0

static func share_of_level(provisions: WfRingProvisions, level: int) -> float:
	var shares: Array = provisions.q["lamp_shares"]
	return 0.0 if level == 0 else 1.0 if level > shares.size() else float(shares[level - 1])

static func bed(live: WfLiveRing, id: String, ring := RING) -> Dictionary:
	return live.provisions.beds[ring].filter(func(b): return b["id"] == id)[0]

static func crop(live: WfLiveRing, id: String, ring := RING) -> Dictionary:
	return live.provisions.crops[bed(live, id, ring)["crop"]]

static func facts(live: WfLiveRing, id: String) -> Dictionary:
	return live.provisions.doc["facts"].filter(func(f): return f["id"] == bed(live, id)["crop"])[0]

static func plantings(live: WfLiveRing, id: String, ring := RING) -> Array:
	return live.stocks(ring)["beds"][id]["plantings"]

static func level(live: WfLiveRing, id: String, ring := RING) -> int:
	return int(live.stocks(ring)["beds"][id]["level"])

static func set_level(live: WfLiveRing, id: String, to: int, ring := RING) -> void:
	live.provide(["lamps", ring, id, to])

## Days that a food panel skips; the crew keeps house meanwhile, so nobody finds the water bay's membranes clogged by a harvest elsewhere.
static func let_days_go_by(live: WfLiveRing, days: float) -> void:
	live.provide_in_days_ahead(["ahead", days])
	for ring in WfRingProvisions.RINGS:
		live.provide_in_days_ahead(["swap", ring])

## The ring was too warm for people and has not cooled down enough for the lamps yet (WfProvisionedServices).
static func lamps_rest(live: WfLiveRing, ring := RING) -> bool:
	return live.log.play.st["pv"].get("lamps_rest", {}).get(ring, false)

static func is_day(live: WfLiveRing, id: String, ring := RING) -> bool:
	return live.provisions.in_photoperiod(crop(live, id, ring), bed(live, id, ring), live.log.now_s)

## The bed's lamp groups that burn now, 0 to 1 of its lamps.
static func lit(live: WfLiveRing, id: String, ring := RING) -> float:
	var shares: Array = live.provisions.q["lamp_shares"]
	var sum := 0.0
	for i in shares.size():
		if live.has_power(ring, _lamp(live, id, i, ring)):
			sum += float(shares[i])
	return sum

static func _lamp(live: WfLiveRing, id: String, group: int, ring := RING) -> String:
	return "%s.%d" % [bed(live, id, ring)["lamp"], group + 1]

static func lamp_w(live: WfLiveRing, id: String, share := 1.0, ring := RING) -> float:
	var sum := 0.0
	for i in live.provisions.q["lamp_shares"].size():
		sum += float(live.provisions.q["lamp_W"][_lamp(live, id, i, ring)])
	return sum * share

## Leaf area in the light, m2, as the model counts it: closed canopy at the bed's share of its lamps.
static func _leaves_m2(live: WfLiveRing, id: String, share: float, ring := RING) -> float:
	var of := crop(live, id, ring)
	var area := float(bed(live, id, ring)["area_m2"])
	var sum := 0.0
	for planting in plantings(live, id, ring):
		var age := float(planting["age_days"])
		if age < float(of["cycle_days"]):
			sum += live.provisions.canopy(of, age) * area / float(bed(live, id, ring)["plantings"])
	return sum * share * 24.0 / float(of["photoperiod_h"])

## Oxygen given (or, in the dark, taken back) now.
static func oxygen_kg_s(live: WfLiveRing, id: String, share: float, ring := RING) -> float:
	var of := crop(live, id, ring)
	var breathed_c := 0.0
	for planting in plantings(live, id, ring):
		breathed_c += (1.0 - float(of["carbon_use"])) * float(planting["sugar_c"]) / float(live.provisions.q["sugar_s"])
	var taken_c := float(of["gross_c_kg_m2_s"]) * _leaves_m2(live, id, share, ring) * live.provisions._air_factor(live.co2_share(ring))
	return (taken_c - breathed_c) * live.provisions.O2_PER_C

static func vapour_kg_s(live: WfLiveRing, id: String, share: float, ring := RING) -> float:
	var air := live.log.glance(ring)
	return float(crop(live, id, ring)["transpiration_kg_m2_s"]) * _leaves_m2(live, id, share, ring) * live.provisions._humid_factor(live.model.rh(air[0], air[1]))

static func people_in_oxygen(live: WfLiveRing, kg_s: float) -> float:
	return kg_s / float(live.provisions.q["o2"])

## For how many people the bed makes oxygen over whole days, its nights counted in, with its lamps as they stand.
static func people_in_oxygen_a_day(live: WfLiveRing, id: String, ring := RING) -> float:
	return float(bed(live, id, ring)["area_m2"]) * share_of_level(live.provisions, level(live, id, ring)) / float(facts(live, id)["o2_m2_per_person"])

## The bed's oldest planting, its number.
static func oldest(live: WfLiveRing, id: String, ring := RING) -> int:
	var all := plantings(live, id, ring)
	return range(all.size()).reduce(func(a, b): return a if float(all[a]["age_days"]) >= float(all[b]["age_days"]) else b)

## The fresh food in a planting if it were picked now, by the model's own rule.
static func food_kg(live: WfLiveRing, id: String, planting: int, ring := RING) -> float:
	var of := crop(live, id, ring)
	return float(plantings(live, id, ring)[planting]["dry"]) * float(of["edible"]) / (1.0 - float(of["edible_water"]))

static func person_days(live: WfLiveRing, id: String, kg: float) -> float:
	return kg * float(crop(live, id)["energy_J_kg"]) / _need_a_day_J(live)

static func _need_a_day_J(live: WfLiveRing) -> float:
	return float(live.provisions.q["energy_W"]) * WfRingProvisions.DAY_S

static func bay_m2(live: WfLiveRing) -> float:
	return float(bed(live, "farm_leaf")["area_m2"]) + float(bed(live, "farm_fruit")["area_m2"])

## Whole farm bays of one crop, lamps full, that would give the crew all its food or all its oxygen.
static func bays_for_the_crew(live: WfLiveRing, id: String, of: String) -> int:
	return ceili(CREW * float(facts(live, id)[of + "_m2_per_person"]) / bay_m2(live))

static func farm_beds(live: WfLiveRing, ring := RING) -> Array:
	return live.provisions.beds[ring].filter(func(b): return b["lamp"] != RESTS_AT_FIRST).map(func(b): return b["id"])

## The share of the crew's calories the farm beds of both rings bear in the long run with their lamps as they stand.
static func share_of_calories(live: WfLiveRing) -> float:
	var borne_J := 0.0
	for ring in live.farms_in:
		for id in farm_beds(live, ring):
			borne_J += float(facts(live, id)["food_J_m2_d"]) * float(bed(live, id, ring)["area_m2"]) * share_of_level(live.provisions, level(live, id, ring))
	return borne_J / (CREW * _need_a_day_J(live))

## Stalks and leaves nobody eats, dry, that these beds leave a day.
static func leftovers_kg_a_day(live: WfLiveRing, ring := RING) -> float:
	var sum := 0.0
	for id in farm_beds(live, ring):
		var of := crop(live, id, ring)
		sum += float(of["grown_kg_m2"]) * (1.0 - float(of["edible"])) / float(of["cycle_days"]) * float(bed(live, id, ring)["area_m2"]) * share_of_level(live.provisions, level(live, id, ring))
	return sum

static func stored_kg(live: WfLiveRing) -> float:
	return float(live.readout()["food_store_kg"])

static func days_left(live: WfLiveRing, with_the_farms: bool) -> float:
	var eaten_kg_a_day := CREW * float(live.provisions.q["food_kg_d"])
	return stored_kg(live) / (eaten_kg_a_day * (1.0 - (share_of_calories(live) if with_the_farms else 0.0)))
