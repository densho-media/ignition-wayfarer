extends WfMachine
## The power of a ring in its power bay: the ship's two lines, the tie between them and every load of the rings. A load's switch acts in both rings,
## because both hang on the same two lines.

const LOADS := {"CO2": ["filter", "CO₂ trap"], "P1": ["pump", "Loop 1"], "HP": ["heat_pump", "Heat pump"], "VENT": ["fan", "Fans"], "LIGHT": ["light", "Lights"], "LAB": ["workshop", "Lab"],
	"CHX": ["cooler", "Cooler"], "P2": ["pump", "Loop 2"], "TCC": ["science", "Trace filter"], "AV": ["screen", "Avionics"], "GALLEY": ["pot", "Galley"], "GARDEN": ["leaf", "Garden lights"]}
const VITAL := "CO2"
const HEAT_PUMP := "HP"

func _init() -> void:
	name = "Power"
	icon = "plug"
	sign_turns = false
	bay = "Prod_RA_POWER_Frame"
	stands_in = "Ring_1_Circ_Light_1_16"
	reach_m = 2.4
	sign_above_deck_m = 1.80

func runs() -> bool:
	return not live.ready() or WfRingServices.BUSES.all(live.line_is_live)

func in_ink() -> Color:
	return WfMenuLook.CHOSEN

func out_ink() -> Color:
	return WfMenuLook.CHOSEN if runs() else WfMenuLook.SHUT

func dial() -> Dictionary:
	return WfRingDials.heat(live, letter())

func also() -> Array:
	return [WfRingDials.air(live, letter())]

func levers() -> Array:
	var out := []
	for bus in WfRingServices.BUSES:
		var closed := live.line_is_closed(bus)
		out.append([WfMenuPlace.make("%s line %s" % ["Cut" if closed else "Close", bus], "shut" if closed else "run", "", "", WfMenuPlace.Tone.MAIN if out.is_empty() else WfMenuPlace.Tone.PLAIN),
			live.operate.bind("open" if closed else "reset", [bus])])
	var tied := live.lines_are_tied()
	out.append([WfMenuPlace.make("Tie", "tie", WfPowerPicture.TIE, "closed" if tied else "open", WfMenuPlace.Tone.ON if tied else WfMenuPlace.Tone.OFF), live.operate.bind("tie", [not tied])])
	for id in LOADS:
		out.append([_load(id), _switch.bind(id)])
	return out

func _load(id: String) -> WfMenuPlace:
	var fed := live.feed(letter(), id)
	var note: String = {"BUS": "%.1f kW" % _draws_kw(id), "PACK": "on the pack", "DARK": "no power", "": "off"}[fed]
	var tone: WfMenuPlace.Tone = {"BUS": WfMenuPlace.Tone.ON, "PACK": WfMenuPlace.Tone.PLAIN, "DARK": WfMenuPlace.Tone.BAD, "": WfMenuPlace.Tone.OFF}[fed]
	return WfMenuPlace.make(LOADS[id][1], LOADS[id][0], live.model.eq(id)["bus"], note, tone)

func _draws_kw(id: String) -> float:
	return (live.rate(letter(), WfLiveRing.HEAT_PUMP_DRAWS) if id == HEAT_PUMP else float(live.model.eq(id)["W"])) * 0.001

func _switch(id: String) -> void:
	var on := not live.is_on(letter(), id)
	for ring in WfRingServices.RINGS:
		live.switch(ring, id, on)

func state_now() -> String:
	return str([_lines_now(), LOADS.keys().map(func(id): return live.feed(letter(), id)), snappedf(_draws_kw(HEAT_PUMP), 0.5)])

func _lines_now() -> Dictionary:
	var needs := live.needs_W()
	var lines := {}
	for bus in WfRingServices.BUSES:
		lines[bus] = {"live": live.line_is_live(bus), "tripped": false, "converter_ok": true, "needs_kw": roundf(needs[bus] * 0.001)}
	return {"fusion": true, "battery_kwh": live.battery_kwh(), "tie": live.lines_are_tied(), "bus": lines}

func touch_picture() -> WfMenuPicture:
	return WfRingLines.new(self, _lines_now())

func said() -> String:
	var dead := WfRingServices.BUSES.filter(func(bus): return not live.line_is_live(bus))
	match live.waits():
		WfLiveRing.Waits.FOR_AIR: return "Headaches. Time waits until the CO₂ trap has power."
		WfLiveRing.Waits.FOR_COOLING: return "Too hot for people. Time waits until the heat is carried off."
	if dead.is_empty():
		if WfRingServices.BUSES.any(func(bus): return not live.line_is_closed(bus)):
			return "One line feeds both now, through the tie."
		return "Two lines feed the ring. Either one can carry the vital loads."
	if live.feed(letter(), VITAL) == "DARK":
		return "The pack is empty. Nothing cleans the air."
	var lasts := "" if live.pack_lasts_h(letter()) == INF else " The pack lasts %.1f h." % live.pack_lasts_h(letter())
	if dead.size() == 2:
		return "Both lines are dead. Only the pack is left." + lasts
	return ("Line A is dead: no heat pump, no lights." if "A" in dead else "Line B is dead: the cooler lives on the pack.") + lasts

func parts() -> Array:
	return [
		WfMachinePart.make("Two lines", "plug", "If one line fails, the other keeps the vital loads alive.", WfMenuLook.CHOSEN, WfPowerReasons.two_lines),
		WfMachinePart.make("Breakers", "shut", "A breaker opens before its wire burns.", WfMenuLook.CHOSEN, WfPowerReasons.breaker),
		WfMachinePart.make("Tie", "tie", "It joins the lines, so that one can feed both.", WfMenuLook.CHOSEN, WfPowerReasons.tie),
		WfMachinePart.make("Fire wall", "sections", "A fire in one line must not reach the other.", WfMenuLook.CHOSEN, WfPowerReasons.fire_wall),
		WfMachinePart.make("Survival pack", "battery", "When both lines are dead, it keeps the air moving for hours.", WfMenuLook.CHOSEN, WfPowerReasons.pack),
	]
