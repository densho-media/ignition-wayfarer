extends SceneTree
## Native check of WfSolarCatalogue (#192): godot --headless --path godot --script res://scripts/solar/check_solar_catalogue.gd -- <samples.json>
## The samples come from `python3 tools/solar_catalogue.py samples`, so both evaluators must give the same positions and refuse the same dates.

const AGREEMENT_M := 1000.0
const AGREEMENT_SHARE := 1e-9

var failures := 0
var compared := 0

func _init() -> void:
	var catalogue := WfSolarCatalogue.from_file()
	var samples = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	_expect(catalogue.ok and samples is Dictionary, "the catalogue and the samples load")
	for sample in samples["bodies"]:
		var got := catalogue.heliocentric(sample["id"], sample["jd_tdb"])
		_expect(got["ok"] and absf(got["max_error_m"] - sample["max_error_m"]) < 1.0, "%s carries its stated error" % sample["id"])
		_same_place(got["position_m"], sample["position_m"], sample["id"])
	for sample in samples["members"]:
		var got := catalogue.population_sample(sample["population"], int(sample["index"]), sample["jd_tdb"])
		_expect(got["ok"] and got["inferred"], "%s members are marked inferred" % sample["population"])
		_same_place(got["position_m"], sample["position_m"], sample["population"])
	for id in catalogue.bodies:
		var valid: Array = catalogue.bodies[id]["valid_jd_tdb"]
		for outside in [valid[0] - 1.0, valid[1] + 1.0, NAN, INF]:
			_expect(not catalogue.heliocentric(id, outside)["ok"], "%s refuses JD %s" % [id, outside])
	_expect(not catalogue.heliocentric("VULCAN", 2464571.5)["ok"], "an unknown body is refused")
	_expect(not catalogue.population_sample("KUIPER_BELT", 0, NAN)["ok"], "a population refuses an invalid date")
	_expect(WfSolarCatalogue.jd_tdb(2035, 9, 1)["jd"] == 2464571.5, "2035-09-01 is JD 2464571.5")
	_expect(WfSolarCatalogue.jd_tdb(2000, 1, 1, 12.0)["jd"] == 2451545.0, "J2000 is JD 2451545")
	for bad in [[2035, 2, 30], [2035, 13, 1], [2035, 0, 1], [2035, 4, 31], [2100, 2, 29]]:
		_expect(not WfSolarCatalogue.jd_tdb(bad[0], bad[1], bad[2])["ok"], "%s is refused" % str(bad))
	print("solar catalogue in Godot: %s (%d positions)" % ["PASS" if failures == 0 else "FAIL, %d problems" % failures, compared])
	quit(1 if failures else 0)

func _expect(condition: bool, what: String) -> void:
	if not condition:
		failures += 1
		print("FAIL ", what)

func _same_place(got: PackedFloat64Array, wanted: Array, what: String) -> void:
	var off := 0.0
	var size := 0.0
	for i in 3:
		off += pow(got[i] - wanted[i], 2.0)
		size += pow(wanted[i], 2.0)
	compared += 1
	_expect(sqrt(off) <= AGREEMENT_M + AGREEMENT_SHARE * sqrt(size), "%s is %.3f m from the Python evaluator" % [what, sqrt(off)])
