class_name WfSunlightExercise
extends WfPlacesExercise
## Sunlight far out (#253): the Sun shrinks on the way to the place chosen, and the solar panels the coasting ship would need grow.

const SHOWN_FOR_S := 5.0
const PICTURES_UNTIL_THE_SUN_STANDS := 3
const LOOKS_LIKE := [[40000.0, "a sunny day"], [1000.0, "a cloudy day"], [50.0, "a room in the evening"], [0.0, "less than a full moon gives"]]

var _from := {}
var _arrived_pictures := PICTURES_UNTIL_THE_SUN_STANDS

func _get_ready() -> void:
	if _from.is_empty():
		voyage.stand_at(place_id() if beat == "result" else place_id(0))
		_from = voyage.sample()

func shows_the_map() -> bool:
	return false

func _run_lasts_s() -> float:
	return 0.1 if _calm else SHOWN_FOR_S

func _run_begins() -> void:
	_from = voyage.sample()
	voyage.stand_at(place_id())
	_watch_the_sun()

func _run_ends() -> void:
	_from = voyage.sample()
	_arrived_pictures = 0

func _watch_the_sun() -> void:
	_helm.view.keep_with_visitor()
	_helm.aim_toward(_helm.solar.shown.get("SUN", {"dir": Vector3.RIGHT})["dir"])

func refresh() -> void:
	super()
	if beat == "run":
		_helm.solar.override_sample = _on_the_way()
		_helm.solar.names.marks = []
		_watch_the_sun()
	elif _arrived_pictures < PICTURES_UNTIL_THE_SUN_STANDS:
		_arrived_pictures += 1
		_watch_the_sun()

## The distance to the Sun grows by equal factors in equal times, so that every part of the way is seen.
func _on_the_way() -> Dictionary:
	var share := smoothstep(0.0, 1.0, run_share())
	var from := PackedFloat64Array(_from["r"])
	var to := PackedFloat64Array(voyage.sample()["r"])
	var toward := WfVoyage._turned(WfVoyage._unit3(from), WfVoyage._unit3(to), share)
	var far_m := exp(lerpf(log(_length(from)), log(_length(to)), share))
	return {"t": voyage.met, "r": [far_m * toward[0], far_m * toward[1], far_m * toward[2]], "bow": voyage.bow()}

static func _length(v: PackedFloat64Array) -> float:
	return WfVoyage._length3(v[0], v[1], v[2])

func _outcome() -> Dictionary:
	return {"share": pow(float(voyage.sc["constants"]["au_m"]) / voyage.from_sun_m(), 2.0)}

func _panel_side_m(share: float) -> float:
	return sqrt(float(numbers["coast_load_w"]) / (float(numbers["w_m2_at_1_au"]) * share * float(numbers["cell_efficiency"])))

static func _side(metres: float) -> String:
	return "%s km" % short_number(metres / 1000.0) if metres >= 1000.0 else "%s m" % short_number(metres)

func _looks_like(share: float) -> String:
	var lux := float(numbers["lux_at_1_au"]) * share
	return LOOKS_LIKE.filter(func(step): return lux >= step[0])[0][1]

func _card_ask() -> Dictionary:
	return {"words": "Could the ship live on sunlight with its engine off? That depends on where it is. Set now: %s." % place_name(),
		"use": "Go there", "ops": "Other place", "bars": _bars_of_the_tries(), "certainty": "The trip is skipped. Only the light changes."}

func _card_run() -> Dictionary:
	return {"words": "On the way to %s. Twice as far from the Sun, the same light spreads over four times the area." % place_name(), "use": "Skip ahead"}

func _card_result() -> Dictionary:
	return super().merged({"certainty": "Measured: sunlight and how it thins. Estimates: cells that keep %d %%, and about %s MW for the coasting ship. The picture is brighter than your eye would see it." % [
		roundi(float(numbers["cell_efficiency"]) * 100.0), short_number(float(numbers["coast_load_w"]) / 1e6)]})

func _result_words() -> String:
	var did := _this_try()
	return "At %s, %s W fall on each square metre. To an eye: %s. To run the coasting ship, the solar panels would have to be %s on each side." % [
		place_name(int(did["option"])), short_number(float(numbers["w_m2_at_1_au"]) * float(did["share"])), _looks_like(did["share"]), _side(_panel_side_m(did["share"]))]

func _bar(did: Dictionary) -> Array:
	return [_heading(int(did["option"])), minf(1.0, float(did["share"])), "%s W/m², panels %s" % [short_number(float(numbers["w_m2_at_1_au"]) * float(did["share"])), _side(_panel_side_m(did["share"]))], -1.0]

func _readings() -> Array:
	var here := _on_the_way() if beat == "run" else voyage.sample()
	return ["The Sun is %s away" % WfFlightModel.dist_text(_length(PackedFloat64Array(here["r"])))]
