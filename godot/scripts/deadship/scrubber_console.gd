class_name WfScrubberConsole
extends WfTrainingConsole
## The air unit of the Scrubber training as it stands in the bay: power, fan, sorbent bed and the cabin on one loop of air. A part shows its
## reading once it has been looked at; when all have been, the unit's trouble can be named. It reads the training and presses its own choices.

const PARTS := [["supply", "plug", "Power"], ["fan", "fan", "Fan"], ["bed", "bed", "Sorbent bed"], ["cabin", "people", "Cabin air"]]
const SIMULATED := "Simulation, not scored. The model's values are PROTOTYPE."

var unit: WfDeadship
var _told_in_full := -1                # the run whose debrief is shown whole

func _init(of: WfDeadship) -> void:
	super()
	unit = of

func show_state() -> void:
	if unit.page == WfDeadship.DEBRIEF:
		show_reading("The ring is stable" if unit.result == "PASS" else "Too late", _debrief(), _drawing(), _after_the_end())
	elif unit.page == 0:
		show_reading("The air unit of ring A", _overview(), _drawing(), _parts_to_read())
	else:
		show_reading(PARTS[unit.page - 1][2] if unit.page < unit.sc["evidence"].size() else "What is wrong", _evidence(unit.sc["evidence"][unit.page - 1]), _drawing(), _parts_to_read())

func _choice(name: String, icon: String, what: Callable, tone := WfMenuPlace.Tone.PLAIN) -> Array:
	return [WfMenuPlace.make(name, icon, "", "", tone), what]

func _after_the_end() -> Array:
	var more := [] if _told_in_full == unit.runs else [_choice("What happened", "readings", tell_in_full)]
	return more + [_choice("Do it again", "again", unit.ops, WfMenuPlace.Tone.MAIN), _closing()]

func tell_in_full() -> void:
	_told_in_full = unit.runs
	show_state()

func _closing() -> Array:
	return [WfMenuPlace.make("Close", "close", CLOSE), unit._close]

func _parts_to_read() -> Array:
	var out := []
	var evidence: Array = unit.sc["evidence"]
	if unit.page < evidence.size():
		out.append(_choice("Next part" if unit.page < evidence.size() - 1 else "What is wrong?", "next", unit.use, WfMenuPlace.Tone.MAIN))
	for i in evidence.size() - 1:
		var part: Array = PARTS.filter(func(row): return row[0] == evidence[i]["id"])[0]
		var place := WfMenuPlace.make("Look at the %s" % part[2].to_lower(), part[1], WfMachinesPicture.ON + part[0], "", WfMenuPlace.Tone.ON if i == unit.page - 1 else WfMenuPlace.Tone.BAD if _failed(part[0]) else WfMenuPlace.Tone.PLAIN)
		place.badge = "" if unit.has_read(i + 1) else "inspect"
		out.append([place, unit.look_at.bind(i + 1)])
	if unit.flags.has("diagnosed") and unit.ops_label() != "":
		out.append(_choice(sentence(unit.ops_label().trim_prefix("Ops · ")), "shut" if unit.air.mode == "RUNNING" else "run", unit.work_from_the_page, WfMenuPlace.Tone.MAIN if unit.page == evidence.size() else WfMenuPlace.Tone.PLAIN))
	return out + [_closing()]

func _failed(part: String) -> bool:
	return part == "fan" and unit.has_read(2) and int(unit.air.diagnostics()["fan_speed_pct"]) == 0

func _drawing() -> WfMachinesPicture:
	var now := unit.air.diagnostics()
	var flows := float(now["scrubbed_flow_m3_h"]) > 0.0
	var states := {"supply": str(now["supply"]).to_lower().replace("energized", "on"), "fan": "turns" if int(now["fan_speed_pct"]) > 0 else "stands still", "bed": str(now["bed"]).to_lower(), "cabin": "CO2 %.2f %%" % (100.0 * unit.air.x())}
	var row := range(PARTS.size()).map(func(i): return {"id": PARTS[i][0], "icon": PARTS[i][1], "name": PARTS[i][2],
		"state": states[PARTS[i][0]] if i == PARTS.size() - 1 or unit.has_read(i + 1) else "not read yet",
		"ink": WfMenuLook.HERE if PARTS[i][0] == "cabin" else WfMenuLook.WARNING if _failed(PARTS[i][0]) else WfMenuLook.INK})
	var known := unit.has_read(2)
	return WfMachinesPicture.new(row, [_pipe("supply", "fan", "power", str(now["supply"]) == "ENERGIZED", -1), _pipe("cabin", "fan", "air", flows or not known, 0),
		_pipe("fan", "bed", "air", flows or not known, -1), _pipe("bed", "cabin", "air", flows or not known, -1)])

static func _pipe(from: String, to: String, kind: String, flows: bool, level: int) -> Dictionary:
	return {"from": from, "to": to, "kind": kind, "flows": flows, "level": level, "lane": 0}

func _overview() -> String:
	var now := unit.air.diagnostics()
	var p := unit.air.p
	return "\n\n".join([table([["", "CO2 per hour"], ["Six people add", "%.2f kg" % (float(p["occupants"]) * float(p["per_person_kg_s"]) * 3600.0)], ["The unit takes out", "%.2f kg" % float(now["removal_kg_h"])]]),
		"The cabin stands at %.2f %% CO2, %+.2f %% an hour. The limit is %.1f %%." % [100.0 * unit.air.x(), 100.0 * float(unit.air.readout()["dxdt_per_h"]), 100.0 * float(p["co2_max"])],
		quiet("Look at each part before you guess.")])

func _evidence(shown: Dictionary) -> String:
	return "%s\n\n%s" % [lead(unit.fill(str(shown["reading"]))), unit.fill(str(shown["meaning"]))]

func _debrief() -> String:
	if _told_in_full != unit.runs:
		return lead("The fan had failed. You found it, changed it, and the air stays good." if unit.result == "PASS" else "The CO2 passed %.1f %%. The fan had failed and its spare lay in sector 2." % (100.0 * float(unit.air.p["co2_max"]))) + "\n\n" + quiet(SIMULATED)
	var said: Array = unit.sc["debrief"]["pass" if unit.result == "PASS" else "fail"].map(func(line): return _headed(unit.fill(str(line))))
	return "\n\n".join(said + [quiet("%d min played, %.1f h of ship time. %s" % [int(unit.real_s / 60.0), (unit.air.t_s - unit.t0_ship) / 3600.0, SIMULATED])])

## "What failed: the fan." as a head and its text.
static func _headed(line: String) -> String:
	var at := line.find(": ")
	return line if at < 0 or at > 40 else titled(line.left(at), sentence(line.substr(at + 2)))
