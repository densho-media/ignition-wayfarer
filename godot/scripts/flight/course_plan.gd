class_name WfCoursePlan
## What a course costs, for the chart table (#383): the voyage's own estimate, with the day of arrival, how long the blades shine and how
## long a word to the Earth takes from there. It asks the flight and changes nothing; the heat is the design target of the cooling practice.

const EARTH := "EARTH"

static var _heat := {}

static func reckon(voyage: WfVoyage, id: String) -> Dictionary:
	var plan := voyage.estimate(id)
	if not plan["ok"]:
		return plan
	var there_at := minf(voyage.t + float(plan["days"]) * WfVoyage.DAY_S, voyage.end_t)
	plan["arrives_on"] = voyage.date_text(there_at)
	plan["light_s"] = light_time_s(voyage, id, there_at)
	plan["hot_days"] = float(plan["days"]) - float(plan["coast_days"])
	plan["heat_w"] = drive_heat_w(voyage)
	return plan

static func light_time_s(voyage: WfVoyage, id: String, at_s: float) -> float:
	return WfCelestialStates.length(WfCelestialStates.between(voyage.destination_place(id, at_s), voyage.body_place(EARTH, at_s))) / voyage.c_light

## The heat the drive leaves in the ship at full thrust; NAN while it is open for this engine.
static func drive_heat_w(voyage: WfVoyage) -> float:
	if _heat.is_empty():
		_heat = WfCoolingVoyage.load_exercise().get("heat", {"thrust_n": NAN})
	return float(_heat["drive_W"]) if is_equal_approx(float(_heat["thrust_n"]), voyage.thrust_n) else NAN

## A course the helm can offer: open now, or on the day the Sun is out of the way.
static func can_wait_at_the_helm(voyage: WfVoyage, plan: Dictionary) -> bool:
	return plan.get("ok", false) or voyage.phase in WfVoyage.STANDING and int(plan.get("opens_in_days", 0)) > 0
