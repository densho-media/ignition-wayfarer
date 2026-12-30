class_name WfSharedAirConsole
extends WfTrainingConsole
## What the trainee sees at a console of Shared Air (WfSharedAir): ring A with its dampers, fans and units, the leaking store, who goes to which
## sector, the report and the debrief. It reads the training and presses its own choices.

const SECTORS := [["A1", "berths", "Berths"], ["A2", "workshop", "Workshop"], ["A3", "leaf", "Garden"]]
const LISTS := ["bay", "intercom"]
const DEBRIEF := [["Result", "flag"], ["The ship", "ship"], ["The crew", "people"], ["Other ways", "course"]]
const WAYS := [["isolate", "Keep sector 1 shut"], ["purge", "Send it to the TCC"], ["separate_reconnect", "Part the crew, join the ducts later"], ["separate", "Part the crew"]]
const RESULTS := {"STABLE": "holds", "STABLE_RESIDUE": "holds, with ammonia shut in", "TEMPORARY": "holds for a while", "CO2_LIMIT": "too much CO2", "NOT_CONTAINED": "the store still leaks"}
const SIMULATED := "Simulation, not scored. The model's values are PROTOTYPE."

var air: WfSharedAir

func _init(of: WfSharedAir) -> void:
	super()
	air = of
	pointed_at.connect(func(i): if air.page in LISTS: air.sel = i)

func show_state() -> void:
	match air.page:
		"hygiene":
			show_reading("The leaking store", _store(), WfRingPicture.new(WfRingScene.new(air), "A1"), _store_choices())
		"bay":
			show_page("Ring A's air: %s" % _gas(), _said(_bay_advice()), WfRingPicture.new(WfRingScene.new(air)), _choices_of_the_page())
		"intercom":
			show_page("Intercom", _said("Press a letter to send that pair. A is your partner."), WfErrandPicture.new(WfRingScene.new(air), _goals()), _choices_of_the_page())
		"report":
			show_reading("Crew report", _report(), WfScenePicture.new(WfRingScene.new(air)), [[WfMenuPlace.make("Back", "previous", CLOSE), air.use]])
		"debrief":
			show_reading(DEBRIEF[air.deb_page][0], _debrief(), WfScenePicture.new(WfRingScene.new(air)), _debrief_choices())
	if air.page in LISTS:
		choose(air.sel)

func _gas() -> String:
	return "ammonia, ppm" if air.layer == "NH3" else "CO2, %"

func _bay_advice() -> String:
	if air.alerted and str(air.ring.source["state"]) == "LEAKING":
		return "The store in sector 1 still leaks. Bag it before you set the ring."
	return "Press a bulkhead to shut or open its dampers. With its door shut too, it is sealed."

func _said(otherwise: String) -> String:
	return sentence(air.said.trim_prefix("ECLSS: ").trim_prefix("Intercom: ")) if air.said != "" else otherwise

func _choices_of_the_page() -> Array:
	var items := air._items()
	return range(items.size()).map(func(i): return [_place_of(items[i]), _press.bind(i)])

func _press(i: int) -> void:
	air.sel = i
	air.ops()

func _goals() -> Array:
	return SECTORS.map(func(row): return {"id": row[0], "icon": row[1], "name": row[2], "note": "sector %s" % row[0].right(1), "at": row[0]})

func _place_of(item: Array) -> WfMenuPlace:
	var tones := WfMenuPlace.Tone
	var ring := air.ring
	match str(item[0]):
		"vent":
			return _unit("Fans", "fan", WfRingPicture.FANS, ring.vent)
		"removal":
			return _unit("CO2 unit", "filter", "A3", ring.removal)
		"tcc":
			return _unit("Trace gases (TCC)", "science", "A3", ring.tcc)
		"damper":
			var place := WfMenuPlace.make("%s the dampers of %s" % ["Open" if item[3] else "Shut", item[2]], "dot", item[2], "", tones.OFF if item[3] else tones.PLAIN)
			place.letters = item[2]
			return place
		"reconnect":
			return WfMenuPlace.make("Open all dampers: %s" % ("not planned" if air.schedule == null else air._sched_text()), "clock", "", "", tones.OFF if air.schedule == null else tones.ON)
		"intercom":
			return WfMenuPlace.make("Intercom", "voice")
		"layer":
			return WfMenuPlace.make("Show %s" % ("CO2" if air.layer == "NH3" else "ammonia"), "look")
		"order":
			var place := WfMenuPlace.make(item[1], "dot", item[3])
			place.letters = item[2]
			return place
		"hold":
			return WfMenuPlace.make("Stop %s" % ("your partner" if item[2] == "A" else "pair " + str(item[2])), "pause")
		"contain":
			return WfMenuPlace.make("Contain the spill", "bag", "", "only at the store", tones.OFF)
		"report":
			return WfMenuPlace.make("Crew report", "readings")
		"plan":
			return WfMenuPlace.make("After the watch: %s" % ("stay as it is" if air.plan == "NONE" else "open up again"), "again", "", "", tones.OFF if air.plan == "NONE" else tones.ON)
		"watch":
			var leaks := str(ring.source["state"]) == "LEAKING"
			return WfMenuPlace.make("Start the watch", "clock", "", "the store still leaks" if leaks else "the ring is set", tones.PLAIN if leaks else tones.MAIN)
	return WfMenuPlace.make("Close", "close", CLOSE)

static func _unit(name: String, icon: String, at: String, now: String) -> WfMenuPlace:
	return WfMenuPlace.make("%s: %s" % [name, now.to_lower()], icon, at, "", WfMenuPlace.Tone.ON if now == "ON" else WfMenuPlace.Tone.OFF)

# the store ----------------------------------------------------------------------------------------------------------------------------------------

func _store() -> String:
	var ring := air.ring
	var leaks := str(ring.source["state"]) == "LEAKING"
	var needed := int(float(air.sc["containment"]["work_s"]) / 60.0)
	var out := ["A bag of stored urine has split in the berths' hygiene room. It gives off ammonia." if leaks else "The store is bagged and sealed. It gives off nothing more.",
		table([["", "ammonia"], ["Still in the store", "%.2f g" % (ring.S * 1000.0)], ["Given off so far", "%.2f g" % (ring.released * 1000.0)], ["In the air here", "%.1f ppm" % ring.ppm(ring.index("A1"))]])]
	if leaks:
		out.append("It loses %.2f g an hour now. Bagging it takes %d min at the store, %d done." % [ring.S / float(ring.source["tau_s"]) * air.H * 1000.0, needed, int(float(air.contain["progress_s"]) / 60.0)])
	return "\n\n".join(out)

func _store_choices() -> Array:
	var close := [WfMenuPlace.make("Close", "close", CLOSE), air.ops]
	if str(air.ring.source["state"]) != "LEAKING" or air.phase != "LIVE":
		return [close]
	if str(air.contain["state"]) == "WORKING":
		return [[WfMenuPlace.make("Go on bagging, %d min" % ceili((float(air.sc["containment"]["work_s"]) - float(air.contain["progress_s"])) / 60.0), "bag", "", "", WfMenuPlace.Tone.MAIN), air.ops], close]
	return [[WfMenuPlace.make("Contain the spill", "bag", "", "", WfMenuPlace.Tone.MAIN), air.contain_from_the_page], close]

# the crew -----------------------------------------------------------------------------------------------------------------------------------------

func _who(id: String) -> String:
	return {"A-1": "You", "A-2": "Partner"}.get(id, id.replace("-", ""))

func _report() -> String:
	if air.report_cache.is_empty():
		air.report_cache = air._hypothetical(24.0 * air.H)
	var ahead := air.report_cache
	var smac: Dictionary = air.doc["smac"]
	var rows := [["", "where", "NH3", "1 h", "24 h", "CO2"]]
	for person in air.people:
		var here := int(person["node"])
		rows.append([_who(person["id"]), air.ids[here], "%.1f" % air.ring.ppm(here), "%.1f" % float(person["max1h"]) if air.t() >= air.H - air.EPS else "-", "%.1f" % float(ahead["mean"][person["id"]]), "%.2f" % (100.0 * air.ring.x(here))])
	return "\n\n".join([table(rows), "NH3 is ammonia, in ppm: now, in the worst hour so far (it should stay under %d) and over the next 24 h (under %d)." % [int(smac["1h"]), int(smac["24h"])],
		titled("If nothing changes for 24 h", "CO2 where people are rises to %.2f %%. It should stay under %.1f %%, never over %.1f %%." % [100.0 * float(ahead["co2"]), 100.0 * float(air.p["co2_target"]), 100.0 * float(air.p["co2_max"])]),
		quiet("What lies ahead is worked out, not measured. " + SIMULATED)])

# the debrief --------------------------------------------------------------------------------------------------------------------------------------

func _debrief_choices() -> Array:
	var last := air.deb_page == air.DEB_PAGES - 1
	var out := range(DEBRIEF.size()).map(func(i): return [WfMenuPlace.make(DEBRIEF[i][0], DEBRIEF[i][1], "", "", WfMenuPlace.Tone.ON if i == air.deb_page else WfMenuPlace.Tone.PLAIN), air.show_debrief.bind(i)])
	return out + [[WfMenuPlace.make("Try another way", "again", "", "", WfMenuPlace.Tone.MAIN if last else WfMenuPlace.Tone.PLAIN), air.replay], [WfMenuPlace.make("Close", "close", CLOSE), air._close]]

func _debrief() -> String:
	var d := air.debrief_cache
	if d.is_empty():
		return "The week ahead is still being worked out."
	return [_result, _ship_after_a_week, _crew_after_a_week, _other_ways][air.deb_page].call(d)

static func _worst(d: Dictionary, key: String) -> float:
	return d["people"].reduce(func(most, person): return maxf(most, float(person[key]) if person[key] != null else 0.0), 0.0)

static func _stale_hours(d: Dictionary) -> float:
	return d["people"].reduce(func(sum, person): return sum + float(person["co2_above_target_h"]), 0.0)

static func _reusable(d: Dictionary, room: String) -> String:
	var hours = d["clear_h"][room]
	return "not within 7 days" if hours == null else "always" if float(hours) == 0.0 else "after %.0f h" % float(hours)

func _result(d: Dictionary) -> String:
	var verdict: Dictionary = d["watch"]["verdict"]
	var ending := str(verdict["result"])
	var ok := ending.begins_with("STABLE") or ending == "TEMPORARY"
	var clean: Array = air.ids.filter(func(id): return d["clear_h"][id] != null and float(d["clear_h"][id]) == 0.0)
	var happened := "The store gave off all %.2f g of ammonia. It was never contained." % float(d["released_g"]) if d["contained_at_h"] == null else \
		"The store gave off %.2f g of ammonia before you had it bagged at %s. %.2f g stayed in the bag." % [float(d["released_g"]), air._hm(float(d["contained_at_h"]) * air.H), float(d["retained_g"])]
	return "\n\n".join([lead("It %s%s." % [RESULTS[ending] if ok else "does not hold: " + RESULTS[ending], ", with stale air for a time" if verdict.get("degraded", false) else ""]) + "\n" + sentence(air._verdict_text(ending)) + ".",
		titled("What happened", happened),
		titled("What stayed clean", ", ".join(clean) if not clean.is_empty() else "No compartment. The ducts carried the ammonia everywhere before the ring was set."),
		titled("What it cost", "Sector 1 usable again: %s.\nCO2 over %.1f %% for %.1f crew hours, %.2f %% at its highest." % [_reusable(d, "A1"), 100.0 * float(air.p["co2_target"]), float(verdict["co2_above_target_crew_h"]), float(d["co2_peak_pct"])])])

func _decisions(taken: Array) -> Array:
	var out := []
	for e in taken:
		var said := _decision(str(e[1]), e[2])
		if said != "" and not (str(e[1]) == "contain_start" and not out.is_empty() and out[-1].ends_with(said)):
			out.append("%s  %s" % [air._hm(float(e[0]) * air.H), said])
	return out

func _decision(kind: String, a: Array) -> String:
	var who := "" if a.is_empty() else "your partner" if str(a[0]) == "A" else "pair " + str(a[0])
	match kind:
		"contain_start": return "bagging the store"
		"contained": return "store contained"
		"order": return "%s to %s" % [who, a[1]]
		"hold": return "%s stopped" % who
		"damper": return "dampers %s %s" % [a[0], "open" if a[1] else "shut"]
		"vent": return "fans %s" % ("on" if a[0] else "off")
		"tcc": return "trace gas unit %s" % ("on" if a[0] else "off")
		"removal": return "CO2 unit %s" % ("on" if a[0] else "off")
		"schedule": return "no reopening planned" if a[0] == null else "reopening planned for %s" % air._hm(float(a[0]))
		"watch": return "watch started, then %s" % ("stay as it is" if str(a[0]) == "NONE" else "open up again")
		"reconnect": return "all dampers opened, as planned"
		"restore": return "opened up again"
		"stopped": return "%s stopped at a sealed door" % a[0]
	return ""

func _ship_after_a_week(d: Dictionary) -> String:
	var set_up: Dictionary = d["watch"]["config"]
	var shut: Array = set_up["dampers_closed"].map(func(id): return str(id).trim_prefix("IMV."))
	var open_doors: Array = set_up["doors_open"].map(func(id): return str(id).trim_prefix("CIRC."))
	var clear := [["Compartment", "usable again"]]
	for sector in SECTORS:
		clear.append(["%s %s" % [sector[0], sector[2]], _reusable(d, sector[0])])
	var did := _decisions(d["decisions"])
	return "\n\n".join([titled("What you did", "\n".join(did) if not did.is_empty() else "You walked."), titled("How you left the ring", "%s\nDoors open: %s. Dampers shut: %s.\nFans %s, CO2 unit %s, trace gas unit %s." % [sentence(air._family_text(str(d["watch"]["family"]))) + ".",
			", ".join(open_doors) if not open_doors.is_empty() else "none", ", ".join(shut) if not shut.is_empty() else "none", str(set_up["vent"]).to_lower(), str(set_up["removal"]).to_lower(), str(set_up["tcc"]).to_lower()]),
		table([["Ammonia after 7 days", ""], ["In the bag", "%.2f g" % float(d["retained_g"])], ["Removed", "%.2f g" % float(d["removed_g"])], ["Still in the air", "%.2f g" % float(d["airborne_g"])]]),
		table(clear), titled("CO2 after 7 days", "%.2f %% on average, %.2f %% at the highest%s." % [float(d["co2_mean_pct"]), float(d["co2_max_pct"]),
			"" if d["watch"]["verdict"]["co2_limit_crossed_at_h"] == null else ". It passed %.1f %% at %s" % [100.0 * float(air.p["co2_max"]), air._hm(float(d["watch"]["verdict"]["co2_limit_crossed_at_h"]) * air.H)]]),
		quiet("Usable again means under %.0f ppm, a rule of this training." % air.reuse)])

func _crew_after_a_week(d: Dictionary) -> String:
	var smac: Dictionary = air.doc["smac"]
	var rows := [["NH3, ppm", "peak", "1 h", "24 h", "7 d", "stale"]]
	for person in d["people"]:
		rows.append([_who(person["id"]), "%.1f" % float(person["peak_ppm"]), air._f(person["max_1h_ppm"]), air._f(person["max_24h_ppm"]), air._f(person["mean_7d_ppm"], "%.2f"), "%.0f h" % float(person["co2_above_target_h"])])
	rows.append([quiet("under"), "", quiet(str(int(smac["1h"]))), quiet(str(int(smac["24h"]))), quiet(str(int(smac["7d"]))), ""])
	return "\n\n".join([titled("What the crew breathed", "Worst hour %.1f ppm of %d, worst day %.1f of %d, week %.2f of %d." % [_worst(d, "max_1h_ppm"), int(smac["1h"]), _worst(d, "max_24h_ppm"), int(smac["24h"]), _worst(d, "mean_7d_ppm"), int(smac["7d"])]),
		table(rows), "Peak, worst hour, worst day and the week's mean, then the hours in stale air (CO2 over %.1f %%)." % (100.0 * float(air.p["co2_target"])), quiet("These are NASA's guidelines for how long people may breathe it, not levels that injure. During the watch the model keeps you where you stood.")])

func _other_ways(d: Dictionary) -> String:
	var out := [_way("Yours", d)]
	for way in WAYS:
		var case := air.case_named(way[0])
		if not case.is_empty():
			out.append(_way(way[1], case["debrief"]))
	return "\n\n".join(out + [quiet("The same model ran each of them. Nothing is graded. " + SIMULATED)])

static func _way(name: String, d: Dictionary) -> String:
	return titled(name, "%s. Worst hour %.1f ppm, CO2 up to %.2f %%. Sector 1 usable again: %s." % [sentence(RESULTS[str(d["watch"]["verdict"]["result"])]), _worst(d, "max_1h_ppm"), float(d["co2_peak_pct"]), _reusable(d, "A1")])
