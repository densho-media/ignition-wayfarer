class_name WfShipOpsConsole
extends WfTrainingConsole
## What the trainee sees at a console of Borrowed Air and Dark Bus (WfShipOps): the bay's machines on their pipes, the loads on the two power
## lines, who goes to which ring, the report and the debrief. It reads the training and presses its own choices.

const MACHINES := [["CO2", "filter", "CO2 unit"], ["CABIN", "people", "Cabin air"], ["CHX", "cooler", "Heat exchanger"], ["P1", "pump", "Pump 1"], ["P2", "pump", "Pump 2"], ["HP", "heat_pump", "Heat pump"]]
const LOADS := {"CO2": ["filter", "CO2 unit"], "CHX": ["cooler", "Exchanger fan"], "P1": ["pump", "Pump 1"], "P2": ["pump", "Pump 2"], "HP": ["heat_pump", "Heat pump"], "TCC": ["science", "Trace gases"],
	"VENT": ["fan", "Fans"], "AV": ["screen", "Avionics"], "LIGHT": ["light", "Lights"], "GALLEY": ["pot", "Galley"], "LAB": ["workshop", "Lab"], "GARDEN": ["leaf", "Garden lights"]}
const STATES := {"RUN": "runs", "RUN (packs)": "on its pack", "ISOLATED": "isolated", "OFF": "off", "FAULT": "no flow", "NO PART": "part missing", "NO POWER": "no power", "-": "starting"}
const FAULTS := ["FAULT", "NO PART", "NO POWER"]
const PARTS := {"FAN_ECLSS": "fan", "PUMP_ITCS": "pump", "CONVERTER": "converter"}
const FETCHED := [["CO2.FAN", "filter", "CO2 unit's fan"], ["CHX.FAN", "cooler", "Exchanger's fan"], ["P1.PUMP", "pump", "Pump 1"], ["P2.PUMP", "pump", "Pump 2"]]
const DEBRIEF := [["Result", "flag"], ["The ship", "ship"], ["The crew", "people"], ["Other ways", "course"]]
const RESULTS := {"STABLE": "holds", "TEMPORARY": "holds for a while", "CO2_LIMIT": "too much CO2", "HEAT_LIMIT": "too hot", "HUMIDITY_LIMIT": "too damp", "COLD_LIMIT": "too cold", "RESTART_FAILED": "no restart"}
const LISTS := ["bay", "console", "intercom"]
const SIMULATED := "Simulation, not scored. The model's values are PROTOTYPE."

var ops: WfShipOps

func _init(of: WfShipOps) -> void:
	super()
	ops = of
	pointed_at.connect(func(i): if ops.page in LISTS: ops.sel = i)

func show_state() -> void:
	match ops.page:
		"bay":
			show_page("Air and cooling, ring A", _said("Press a machine to look at it. Isolate it before you take its part out."), _bay(), _choices_of_the_page())
		"console":
			show_page("Power, loads of ring %s" % ops.view_ring, _said(_power_advice()), WfPowerPicture.new(_power()), _choices_of_the_page())
		"intercom":
			show_page("Intercom", _said("Press a letter to send that pair. A is your partner."), WfErrandPicture.new(_rings(), _goals()), _choices_of_the_page())
		"report":
			show_reading("Crew and rings", _report(), WfScenePicture.new(_rings()), [[WfMenuPlace.make("Back", "previous", CLOSE), ops.use]])
		"debrief":
			show_reading(DEBRIEF[ops.deb_page][0], _debrief(), WfScenePicture.new(_rings()), _debrief_choices())
	if ops.page in LISTS:
		choose(ops.sel)

func _said(otherwise: String) -> String:
	if ops.said != "":
		return ops.said.trim_prefix("Bay: ").trim_prefix("Intercom: ")
	return otherwise

func _choices_of_the_page() -> Array:
	var items := ops._items()
	return range(items.size()).map(func(i): return [_place_of(items[i]), _press.bind(i)])

func _press(i: int) -> void:
	ops.sel = i
	ops.ops()

func _place_of(item: Array) -> WfMenuPlace:
	var tones := WfMenuPlace.Tone
	match str(item[0]):
		"inspect":
			return _look_at(item)
		"isolate":
			return WfMenuPlace.make("Isolate" if item[3] else "Put in service", "shut" if item[3] else "run", item[2])
		"remove":
			var part: Dictionary = ops.st["parts"][ops._part_at("A." + item[2])]
			return WfMenuPlace.make("Take out the %s" % PARTS[part["lru"]], "part_out", ops.equipment_of(item[2]))
		"install":
			return WfMenuPlace.make("Fit your part" if ops.hands != null else "Its part is out", "part_in", ops.equipment_of(item[2]), "", tones.ON if ops.hands != null else tones.OFF)
		"take":
			var part: Dictionary = ops.st["parts"][item[2]]
			return WfMenuPlace.make("Take the %s" % PARTS[part["lru"]], "hands", "CABIN", "ring %s's" % str(item[2]).left(1) if part["ok"] else "it has failed")
		"stow":
			return WfMenuPlace.make("Shelve the %s" % PARTS[ops.st["parts"][ops.hands]["lru"]], "shelf", "CABIN", "", tones.ON)
		"view":
			return WfMenuPlace.make("Show ring %s" % ("B" if ops.view_ring == "A" else "A"), "inside")
		"switch":
			return _switch_of(item)
		"economy":
			return WfMenuPlace.make("Heat pump: %s" % ("full cooling" if item[3] else "economy"), "heat_pump", "", "", tones.OFF if item[3] else tones.ON)
		"tie":
			return WfMenuPlace.make("Tie: %s" % ("open" if item[2] else "closed"), "tie", WfPowerPicture.TIE, "", tones.OFF if item[2] else tones.ON)
		"reset":
			return WfMenuPlace.make(item[1], "again", WfPowerPicture.RESET + item[2], "", tones.BAD)
		"order":
			return _letter(item, item[4])
		"everyone":
			return WfMenuPlace.make(item[1], "people", "B")
		"report":
			return WfMenuPlace.make("Crew and rings", "readings")
		"watch":
			return WfMenuPlace.make("Start the watch", "clock", "", "the ship is set", tones.MAIN)
		"intercom":
			return WfMenuPlace.make("Intercom", "voice")
	if ops.job != null and ops.page == "bay":
		return WfMenuPlace.make("Do the work, %d min" % ceili((float(ops.job["need_s"]) - float(ops.job["done_s"])) / 60.0), "run", "", "", tones.MAIN)
	return WfMenuPlace.make("Close", "close", CLOSE)

func _letter(item: Array, goal: String) -> WfMenuPlace:
	var place := WfMenuPlace.make(item[1], "dot", goal)
	place.letters = item[2]
	return place

func _switch_of(item: Array) -> WfMenuPlace:
	var id: String = item[3]
	var state := ops._state_of(item[2], id)
	var watts: float = float(ops.rs.eq(id)["W"]) if id != "HP" else ops.rs.coil_now(ops.st, item[2])["W_hp"]
	var tone := WfMenuPlace.Tone.OFF if state == "OFF" or state == "ISOLATED" else WfMenuPlace.Tone.BAD if state in FAULTS else WfMenuPlace.Tone.ON
	return WfMenuPlace.make(LOADS[id][1], LOADS[id][0], ops.rs.eq(id)["bus"], "%.1f kW" % (watts / 1000.0) if state == "RUN" else STATES[state], tone)

static func _icon_of(machine: String) -> String:
	return MACHINES.filter(func(row): return row[0] == machine)[0][1]

## The machine itself, in the colour of its state, until it has been looked at.
func _look_at(item: Array) -> WfMenuPlace:
	var place := WfMenuPlace.make(item[1], _icon_of(item[2]), WfMachinesPicture.ON + item[2], "", WfMenuPlace.Tone.BAD if ops._state_of("A", item[2]) in FAULTS else WfMenuPlace.Tone.PLAIN)
	place.badge = "inspect"
	return place

# the drawings -------------------------------------------------------------------------------------------------------------------------------------

func _bay() -> WfMachinesPicture:
	var row := MACHINES.map(func(machine): return _machine(machine[0], machine[1], machine[2]))
	var runs := func(id: String) -> bool: return ops._state_of("A", id).begins_with("RUN")
	var one: bool = runs.call("P1")
	var two: bool = runs.call("P2")
	return WfMachinesPicture.new(row, [
		_pipe("CABIN", "CO2", "air", runs.call("CO2"), -1, -1), _pipe("CO2", "CABIN", "air", runs.call("CO2"), -1, 1),
		_pipe("CABIN", "CHX", "air", runs.call("CHX"), -1, -1), _pipe("CHX", "CABIN", "air", runs.call("CHX"), -1, 1),
		_pipe("CHX", "P1", "coolant", one, 0), _pipe("CHX", "P2", "coolant", two, 0), _pipe("P1", "HP", "coolant", one, 1), _pipe("P2", "HP", "coolant", two, 1),
		_pipe("HP", "CHX", "coolant", one or two, 2)])

static func _pipe(from: String, to: String, kind: String, flows: bool, level: int, lane := 0) -> Dictionary:
	return {"from": from, "to": to, "kind": kind, "flows": flows, "level": level, "lane": lane}

func _machine(id: String, icon: String, name: String) -> Dictionary:
	if id == "CABIN":
		return {"id": id, "icon": icon, "name": name, "state": "%s, CO2 %s" % [_warmth("A"), _co2("A")], "ink": WfMenuLook.HERE}
	var state := ops._state_of("A", id)
	return {"id": id, "icon": icon, "name": name, "state": STATES[state],
		"ink": WfMenuLook.INK if state.begins_with("RUN") else WfMenuLook.SHUT if state in ["ISOLATED", "OFF"] else WfMenuLook.WARNING}

func _power() -> Dictionary:
	var st := ops.st
	var needs := ops.rs.demand_now(st)
	var lines := {}
	for bus in ops.rs.BUSES:
		lines[bus] = {"live": st.has("plan") and bool(st["plan"]["live"][bus]), "tripped": not bool(st["breaker"][bus]), "converter_ok": ops.rs.slot_ok(st, "BC-" + bus), "needs_kw": float(needs[bus]) / 1000.0}
	return {"fusion": bool(st["fusion"]), "battery_kwh": float(st["E"]) / 3.6e6, "tie": bool(st["tie"]), "bus": lines}

func _goals() -> Array:
	var minutes := "%d min across" % int(float(ops.sc["crew"]["transfer_s"]) / 60.0)
	return [{"id": "B", "icon": "next", "name": "Move to ring B", "note": minutes, "at": "B"}, {"id": "A", "icon": "previous", "name": "Move to ring A", "note": minutes, "at": "A"}] + \
		FETCHED.map(func(row): return {"id": "B." + row[0], "icon": row[1], "name": row[2], "note": "fetch from ring B", "at": "B"})

func _rings() -> WfShipScene:
	var pairs := ["A", "B", "C"].map(func(letter): return _pair(ops.people.filter(func(person): return str(person["pair"]) == letter)[-1]))
	var notes := {}
	for ring in ops.rs.RINGS:
		notes[ring] = "%d aboard, %s" % [int(ops.st["occ"][ring]), _warmth(ring)]
	return WfShipScene.new(pairs, notes)

func _pair(person: Dictionary) -> Dictionary:
	var to := ""
	var busy := ""
	if person["task"] != null:
		var step: Array = person["task"]["plan"][int(person["task"]["k"])]
		to = str(step[2]) if str(step[0]) == "cross" else ""
		busy = "at work" if str(step[0]) == "isolate" else ""
	return {"letter": str(person["pair"]), "ring": str(person["ring"]), "to": to, "busy": busy}

# readings -----------------------------------------------------------------------------------------------------------------------------------------

func _warmth(ring: String) -> String:
	return ops.warmth_text(float(ops.st["ring"][ring]["T"]) - 273.15)

func _damp(ring: String) -> String:
	var now: Dictionary = ops.st["ring"][ring]
	return ops.damp_text(float(now["T"]) - 273.15, ops.rs.rh(float(now["T"]), float(now["m_w"])))

func _co2(ring: String) -> String:
	var now: Dictionary = ops.st["ring"][ring]
	return "%.2f %%" % (100.0 * ops.rs.x_co2(float(now["T"]), float(now["m_c"])))

func _report() -> String:
	var rings := ["A", "B"]
	var idle := rings.map(func(ring): return ", ".join(ops.rs.equipment.filter(func(e): return ops._state_of(ring, e["id"]) != "RUN").map(func(e): return LOADS[e["id"]][1])))
	var moved: Array = ops.st["parts"].keys().filter(func(part): return str(ops.st["parts"][part]["at"]) != str(ops.start_parts[part]))
	return "\n\n".join([table([["", "Ring A", "Ring B", "should be"],
			["People"] + rings.map(func(ring): return ops.st["occ"][ring]) + [""],
			["Warmth"] + rings.map(_warmth) + ["18 to 27 °C"],
			["Humidity"] + rings.map(_damp) + ["40 to 50 %, never 75 %"],
			["CO2"] + rings.map(_co2) + ["0.3 %, never 0.5 %"]]),
		titled("Not running", "\n".join(range(2).map(func(i): return "Ring %s: %s" % [rings[i], idle[i] if idle[i] != "" else "everything runs"]))),
		titled("Power", _power_words()),
		titled("Parts moved", ", ".join(moved.map(func(part): return "%s, now %s" % [part, ops.st["parts"][part]["at"]])) if not moved.is_empty() else "none"), quiet(SIMULATED)])

func _power_advice() -> String:
	var tripped: Array = ops.rs.BUSES.filter(func(bus): return not bool(ops.st["breaker"][bus]))
	return "Press a load to switch it off or on." if tripped.is_empty() else "Line %s tripped: its loads asked for more than it gets. Switch some off, then press its red arrow." % " and ".join(tripped)

func _power_words() -> String:
	var now := _power()
	var lines: Array = ops.rs.BUSES.map(func(bus): return "Line %s %s" % [bus, "live" if now["bus"][bus]["live"] else "tripped" if now["bus"][bus]["tripped"] else "dead"])
	return "%s, tie %s. Battery %.0f kWh, survival packs %.1f and %.1f kWh, fusion %s." % [", ".join(lines), "closed" if now["tie"] else "open", now["battery_kwh"],
		float(ops.st["pack"]["A"]) / 3.6e6, float(ops.st["pack"]["B"]) / 3.6e6, "on" if now["fusion"] else "off"]

# the debrief --------------------------------------------------------------------------------------------------------------------------------------

func _debrief_choices() -> Array:
	var last := ops.deb_page == ops.DEB_PAGES - 1
	var out := range(DEBRIEF.size()).map(func(i): return [WfMenuPlace.make(DEBRIEF[i][0], DEBRIEF[i][1], "", "", WfMenuPlace.Tone.ON if i == ops.deb_page else WfMenuPlace.Tone.PLAIN), ops.show_debrief.bind(i)])
	return out + [[WfMenuPlace.make("Try another way", "again", "", "", WfMenuPlace.Tone.MAIN if last else WfMenuPlace.Tone.PLAIN), ops.replay], [WfMenuPlace.make("Close", "close", CLOSE), ops._close_page]]

func _debrief() -> String:
	var d := ops.debrief_cache
	if d.is_empty():
		return "The week ahead is still being worked out."
	return [_result, _ship_after_a_week, _crew_after_a_week, _other_ways][ops.deb_page].call(d)

func _result(d: Dictionary) -> String:
	var verdict: Dictionary = d["watch"]["verdict"]
	var ending := str(verdict["result"])
	var did: Array = d["decisions"].map(func(e): return "%s  %s" % [ops._hm(float(e[0]) * ops.H), _decision(str(e[1]), e[2])])
	return "\n\n".join([lead("It %s%s." % [RESULTS[ending] if ending in ["STABLE", "TEMPORARY"] else "does not hold: " + RESULTS[ending],
			", with damp or stale air for a time" if verdict["degraded"] else ""]) + "\n" + sentence(ops._verdict_text(ending)) + ".",
		titled("What happened", str(ops.sc["premise"]["basis"]).get_slice(". ", 0) + "."), titled("What you did", "\n".join(did) if not did.is_empty() else "Nothing."),
		titled("What you chose", _family(str(d["watch"]["family"]))), titled("What it cost", _cost(d["metrics"])), titled("Where people lived", _lived(verdict))])

func _cost(m: Dictionary) -> String:
	var out := []
	if not m["parts_from_ring_b"].is_empty():
		out.append("Parts taken from ring B: " + ", ".join(m["parts_from_ring_b"]))
	if float(m["shed_kWh"]) > 0.5:
		out.append("%.0f kWh of service switched off where people live" % float(m["shed_kWh"]))
	if not m["dark_rings"].is_empty():
		out.append("Ring %s left dark" % ", ".join(m["dark_rings"]))
	if not m["economy"].is_empty():
		out.append("Heat pump on economy in ring %s" % ", ".join(m["economy"]))
	var able: Array = ops.rs.RINGS.filter(func(ring): return m["hostable"][ring])
	out.append("Rings that can house the crew afterwards: %s" % (", ".join(able) if not able.is_empty() else "none"))
	return "\n".join(out)

func _lived(verdict: Dictionary) -> String:
	var over: Array = ["co2_limit", "heat_limit", "humidity_limit", "cold_limit"].filter(func(k): return float(verdict["crew_h"][k]) > 0.0).map(
		func(k): return "%s %.0f crew hours" % [k.replace("_limit", ""), float(verdict["crew_h"][k])])
	var gone_out = verdict.get("range_exit")
	if gone_out != null:
		return ops._range_exit_line(verdict, gone_out, over)
	return "Highest CO2 %.2f %%, %.1f °C, %d %% humidity.%s" % [float(verdict["peak"]["co2_pct"]), float(verdict["peak"]["T_C"]), int(round(100.0 * float(verdict["peak"]["rh"]))),
		"" if over.is_empty() else "\nOver a limit: " + ", ".join(over)]

func _ship_after_a_week(d: Dictionary) -> String:
	var m: Dictionary = d["metrics"]
	var ring := func(of: String, read: Callable): return read.call(d["rings"][of])
	var rows := [["After 7 days", "Ring A", "Ring B"]]
	for row in [["People", func(r): return int(r["occupants"])], ["Warmth", func(r): return ops.warmth_text(float(r["T_C"]))], ["Humidity", func(r): return ops.damp_text(float(r["T_C"]), float(r["rh"]))],
			["CO2", func(r): return "%.2f %%" % float(r["co2_pct"])]]:
		rows.append([row[0], ring.call("A", row[1]), ring.call("B", row[1])])
	var open_by := 0.0
	for k in d["ledgers"]:
		open_by = maxf(open_by, absf(float(d["ledgers"][k])))
	var out := [table(rows), titled("Battery", "%.0f kWh left, %.0f used" % [float(m["battery_kWh"]), float(m["battery_used_kWh"])])]
	if m["restart"] != null:
		out.append(titled("Restart of the plant", "%s, with %.0f kWh in the battery" % ["It fired" if m["restart"]["ok"] else "Not enough charge", float(m["restart"]["battery_kWh"])]))
	if not m["trips"].is_empty():
		out.append(titled("Tripped lines", ", ".join(m["trips"].map(func(trip): return "line %s at %s" % [trip[1], ops._hm(float(trip[0]) * ops.H)]))))
	out.append(titled("Still broken", ", ".join(m["unresolved"]) if not m["unresolved"].is_empty() else "nothing"))
	return "\n\n".join(out + [quiet("%d crossings, %d refused requests. Every inventory closes; the largest error is %s." % [int(m["crossings"]), int(m["refusals"]), String.num_scientific(snappedf(open_by, 1e-15))])])

func _crew_after_a_week(d: Dictionary) -> String:
	var verdict: Dictionary = d["watch"]["verdict"]
	var names := {"co2_limit": "CO2 over 0.5 %", "heat_limit": "Hotter than 27 °C", "humidity_limit": "Damper than 75 %", "cold_limit": "Colder than 18 °C", "humidity_band": "Humidity over 50 %", "co2_target": "CO2 over 0.3 %"}
	var rows := [["Where people lived", "crew hours"]]
	for k in verdict["crew_h"]:
		rows.append([names.get(k, k), "%.1f" % float(verdict["crew_h"][k])])
	var first: Array = verdict["first_cross_h"].keys().filter(func(k): return verdict["first_cross_h"][k] != null).map(func(k): return "%s at %s" % [{"co2": "CO2", "hot": "heat", "wet": "humidity", "cold": "cold"}[k], ops._hm(float(verdict["first_cross_h"][k]) * ops.H)])
	return "\n\n".join([table(rows), titled("First limit passed", ", ".join(first) if not first.is_empty() else "none"), quiet("These are limits for living well, not for injury.")])

func _other_ways(d: Dictionary) -> String:
	var out := [_way("Yours", d)]
	for case in ops.doc["references"]:
		if not str(case["name"]).begins_with("replay") and str(case["name"]) != "refused":
			out.append(_way(sentence(str(case["name"]).replace("_", " ")), case["debrief"]))
	return "\n\n".join(out + [quiet("The same model ran each of them. Nothing is graded. " + SIMULATED)])

static func _way(name: String, d: Dictionary) -> String:
	var borrowed: int = d["metrics"]["parts_from_ring_b"].size()
	return titled(name, "%s. %s from ring B, %.0f kWh switched off." % [sentence(RESULTS[str(d["watch"]["verdict"]["result"])]), "1 part" if borrowed == 1 else "%d parts" % borrowed if borrowed > 0 else "Nothing", float(d["metrics"]["shed_kWh"])])

func _family(id: String) -> String:
	var at := {"BORROW_FAN": 0, "BORROW_FAN_PUMP": 1, "RELOCATE": 2, "CANNIBALIZE": 3, "NO_REPAIR": 4, "SHED_GARDEN": 0, "SHED_DARK_B": 1, "SHED_ECONOMY": 2, "KEEP_GARDEN": 3, "PACKS_ONLY": 4}
	var families: Array = ops.sc["debrief"]["families"]
	return str(families[at[id]]) if at.has(id) and at[id] < families.size() else id

func _decision(kind: String, a: Array) -> String:
	match kind:
		"isolate": return "%s %s" % [LOADS[a[0]][1], "isolated" if a[1] else "back in service"]
		"removed": return "took out %s" % a[1]
		"installed": return "fitted %s in %s" % [a[1], str(a[0]).trim_prefix("A.")]
		"take": return "took %s" % a[0]
		"stow": return "part on the shelf"
		"switch": return "ring %s, %s %s" % [a[0], LOADS[a[1]][1].to_lower(), "on" if a[2] else "off"]
		"tie": return "tie %s" % ("closed" if a[0] else "opened")
		"reset": return "line %s reset" % a[0]
		"economy": return "ring %s heat pump on %s" % [a[0], "economy" if a[1] else "full cooling"]
		"order": return "%s: %s %s" % ["your partner" if str(a[0]) == "A" else "pair " + str(a[0]), a[1], a[2] if str(a[1]) == "fetch" else "to ring " + str(a[2])]
		"watch": return "watch started"
		"restart": return "restart %s" % ("fired" if a[0] else "failed")
	return kind
