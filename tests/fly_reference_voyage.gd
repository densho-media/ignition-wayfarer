extends SceneTree
## Flies the reference voyages of data/ship_state.toml with the game's own flight (WfVoyage, and WfCoolingVoyage for the one that loses a
## blade) and writes what the Python twin has to repeat, together with the numbers it was flown with (tests/test_ship_state.py):
##   godot --headless --path godot --script res://../tests/fly_reference_voyage.gd -- <seconds of the stay> <second the blade stops> <out.json>

const EVERY_STEPS := 97
const COLDEST_K := 478.65

var rows := []

func _init() -> void:
	var given := OS.get_cmdline_user_args()
	var scenario := WfVoyage.load_voyage()
	var exercise := WfCoolingVoyage.load_exercise()
	var calm := WfVoyage.new().setup_with(scenario, WfSolarCatalogue.from_file())
	var blade := WfCoolingVoyage.new().prepare(exercise, WfVoyage.new().setup_with(scenario, WfSolarCatalogue.from_file()))
	blade.loop_k = COLDEST_K
	var flown := {"calm": _there_and_back(calm, float(given[0]), INF), "blade": _there_and_back(blade, float(given[0]), float(given[1]))}
	var out := {"stay_s": float(given[0]), "blade_stops_s": float(given[1]), "voyage": scenario, "heat": exercise["heat"],
		"blades": blade.blade_count, "flown": flown}
	var file := FileAccess.open(given[2], FileAccess.WRITE)
	file.store_string(JSON.stringify(out, "", false, true) + "\n")
	file.close()
	quit()

func _there_and_back(v: WfVoyage, stay_s: float, blade_stops_s: float) -> Dictionary:
	rows = []
	_fly(v, "MARS", blade_stops_s)
	var leaves_s := v.t + stay_s
	while v.t < leaves_s:
		_step(v)
	v.met = leaves_s
	_fly(v, "LUNA_YARD", INF)
	return {"phases": v.log, "steps": v.steps_total, "rows": rows}

func _fly(v: WfVoyage, place: String, blade_stops_s: float) -> void:
	v.command_helm("go", place)
	while v.phase != "PORT" and v.phase != "LOST":
		_step(v)
		if v.prev_t < blade_stops_s and blade_stops_s <= v.t:
			v.met = blade_stops_s
			(v as WfCoolingVoyage).stop_the_pumps_of_a_blade()
			_note(v)
	_note(v)

func _step(v: WfVoyage) -> void:
	v.step()
	if v is WfCoolingVoyage:
		v.loop_k = maxf(v.loop_k, COLDEST_K)
	if v.steps_total % EVERY_STEPS == 0:
		_note(v)

func _note(v: WfVoyage) -> void:
	var row := [v.t, v.phase]
	for x: float in v.s:
		row.append(x)
	rows.append(row + ([v.loop_k, v.engine_limit] if v is WfCoolingVoyage else []))
