class_name WfCoolingExercise
extends Node
## The practice flight at the helm in which a blade stops cooling (#249): the engineer on the headset, two buttons and a drone. The visitor
## eases the engine, looks for the cold blade while the ship coasts, starts its pumps again and sees what each decision costs in arrival time.
## Everything happens on a flight of its own (WfCoolingVoyage); the ship's real flight waits untouched. Leaving the helm keeps the exercise in
## WfSession.practice, where it goes on from. The arrival times on the card are flown out by the same flight model. SIMULATION_ONLY.

const DRONE_SHOWN_S := 6.0
const PACE_CRUISE := 100.0
const PACE_CLIMB := 8.0
const PACE_TALK := 10.0
const PACE_COOLING_DOWN := 60.0
const PACE_WARMING := 30.0
const PACE_TO_MARS := 100000.0
const COLD_BLADE_TELLS_AFTER_S := 420.0
const WARM_WITHIN_K := 40.0
const FLOWN_OUT_US := 4000
const GUIDANCE_TELLS_APART_S := 900.0  # the guidance decides every 10 minutes, so two flights differ by that much anyway
const CHART_HEAT_W := 12e9
const CHART_FROM_K := 300.0
const CHART_TO_K := 2100.0
const CARD_EDGE_PX := 10.0
const FARTHER_ON_AN_UPRIGHT_PHONE := 1.8
const SPEAKER := "Engineer, on the headset"
const DRONE_SPEAKER := "Drone, heat camera"
const DRONE_BEATS := ["out", "look", "next", "found"]
const COLOURED_BEATS := ["look", "next", "found", "back", "relight", "warm"]
const DECIDING_BEATS := ["choice", "look", "found", "relight", "result"]
const NOT_IN_THE_EXERCISE := ["helm.go", "helm.preview", "helm.guide", "helm.back", "helm.berth", "helm.throttle_up", "helm.throttle_down", "helm.yaw_left",
	"helm.yaw_right", "helm.pitch_up", "helm.pitch_down", "helm.warp_up", "helm.warp_down", "helm.test", "helm.view", "helm.skip"]

var voyage: WfCoolingVoyage
var card := WfMentorCard.new()
var beat := ""
var blade := 0                           # the one before the drone
var kept := {}                           # WfSession.practice: {runs, beat, blade, failed, since, until, wrong, arrivals, to_fly, voyage}
var _helm: Node3D
var _numbers := {}
var _drone := {}
var _heat: WfBladeHeat
var _flying := {}                        # what is being flown out to its arrival: name -> WfCoolingVoyage
var _calm := WfWebPage.reduced_motion()

static func available() -> bool:
	return WfSession.flight is WfVoyage and WfSession.flight.ok and not WfCoolingVoyage.load_exercise().is_empty()

static func waits() -> bool:
	return WfSession.practice.has("voyage")

func setup(helm: Node3D) -> WfCoolingExercise:
	_helm = helm
	_numbers = WfCoolingVoyage.load_exercise()
	_drone = _numbers["drone"]
	voyage = WfCoolingVoyage.new().prepare(_numbers, WfSession.flight as WfVoyage)
	kept = WfSession.practice
	helm.layer.add_child(card)
	if helm.ship != null:
		_heat = WfBladeHeat.new().setup(helm.ship, WfSession.manifest(), _numbers["blades"])
	if not waits() or not _take_up():
		start()
	WfSession.keeping.connect(keep)
	return self

func start() -> void:
	var runs := int(kept.get("runs", 0))
	kept.clear()
	kept.merge({"runs": runs, "failed": (runs + 1) % (_numbers["blades"] as Array).size(), "arrivals": {}, "to_fly": {}})
	_flying.clear()
	blade = 0
	voyage.reset()
	voyage.fly_into_the_burn()
	_enter("cruise")
	_fly_out("planned")

func _take_up() -> bool:
	if not voyage.restore(kept["voyage"]):
		return false
	beat = str(kept["beat"])
	blade = int(kept["blade"])
	for name in kept["to_fly"]:
		var copy := WfCoolingVoyage.new().prepare(_numbers, voyage)
		if copy.restore(kept["to_fly"][name]):
			_flying[name] = copy
	return true

func keep() -> void:
	kept.merge({"beat": beat, "blade": blade, "voyage": voyage.save()}, true)

## The exercise is over; only how often it was done stays.
func close() -> void:
	WfSession.keeping.disconnect(keep)
	WfSession.practice = {"runs": int(kept["runs"]) + 1}
	_clear_away()

func _clear_away() -> void:
	if _heat != null:
		_heat.hide()
	card.queue_free()

# ------------------------------------------------------------------------------------------------------------------------------ each step

func _physics_process(dt: float) -> void:
	_fly_on_to_the_arrivals()
	voyage.pace = _pace()
	if beat in DECIDING_BEATS and _near_freezing():
		voyage.paused = true
	voyage.tick(dt)
	match beat:
		"fault":
			if voyage.protected:
				_eased()
		"out", "next":
			if voyage.met >= float(kept["until"]):
				_enter("look")
		"back":
			if voyage.met >= float(kept["until"]):
				_enter("relight")
		"warm":
			if voyage.phase == "BURN" and voyage.loop_k_now() > voyage.settled_k(voyage.blades_fed, float(_numbers["heat"]["drive_W"])) - WARM_WITHIN_K:
				_enter("result")
		"flight":
			if voyage.phase == "PORT":
				_enter("arrived")

func _pace() -> float:
	match beat:
		"cruise": return PACE_CRUISE
		"fault": return PACE_CLIMB
		"choice": return PACE_COOLING_DOWN if voyage.met - float(kept["since"]) < COLD_BLADE_TELLS_AFTER_S else PACE_TALK
		"out", "back", "next": return maxf(PACE_TALK, float(_drone["next_blade_s" if beat == "next" else "out_s"]) / DRONE_SHOWN_S)
		"warm": return PACE_WARMING
		"flight": return PACE_TO_MARS
		"arrived": return 1.0
	return PACE_TALK

## The clock waits for a slow decision rather than let the lithium freeze, which this model leaves out.
func _near_freezing() -> bool:
	return voyage.coldest_k() < float(_numbers["heat"]["clock_waits_K"])

func _enter(next: String) -> void:
	beat = next
	voyage.paused = false
	if next == "result" and WfAssignments.running("cooling"):
		WfAssignments.finish("You found the cold blade and started its pumps. The engine may run at full power again." if repaired()
			else "You fly on with two blades. The engine runs at %d %%, and the ship arrives later." % _percent_allowed())
	kept["since"] = voyage.met
	if next in ["out", "back", "next"]:
		kept["until"] = voyage.met + float(_drone["next_blade_s" if next == "next" else "out_s"])
	if next == "out" or next == "back":
		_helm.view.cut()

func _eased() -> void:
	_enter("choice")
	_fly_out("slowed")

## Flies a copy of the flight as it stands to its arrival, a little in each step, so that the card can name the arrival it really has.
func _fly_out(name: String) -> void:
	kept["to_fly"][name] = voyage.save()
	_flying[name] = voyage.copy()

func _fly_on_to_the_arrivals() -> void:
	if _flying.is_empty():
		return
	var name: String = _flying.keys()[0]
	var ahead: WfCoolingVoyage = _flying[name]
	var began := Time.get_ticks_usec()
	while ahead.phase in WfVoyage.UNDER_WAY and Time.get_ticks_usec() - began < FLOWN_OUT_US:
		ahead.step()
	if not ahead.phase in WfVoyage.UNDER_WAY:
		kept["arrivals"][name] = ahead.t
		kept["to_fly"].erase(name)
		_flying.erase(name)

func later_s(name: String) -> float:
	var arrivals: Dictionary = kept["arrivals"]
	return float(arrivals[name]) - float(arrivals["planned"]) if arrivals.has(name) and arrivals.has("planned") else NAN

# ----------------------------------------------------------------------------------------------------------------- what the visitor decides

func act(id: String) -> bool:
	match id:
		"helm.use": use()
		"helm.ops": ops()
		"helm.reset":
			_begin_again()
		"helm.camera": return has_the_camera()
		_: return id in NOT_IN_THE_EXERCISE
	return true

func _begin_again() -> void:
	start()
	_helm.practice_flight_changed()

func use() -> void:
	if card_now()["use"] == "":
		return
	match beat:
		"cruise":
			voyage.stop_the_pumps_of_a_blade()
			_enter("fault")
		"fault":
			voyage.ease_the_engine()
			_eased()
		"choice": _send_the_drone()
		"look": _name_this_blade()
		"found":
			voyage.start_the_pumps_again()
			_enter("back")
		"relight":
			voyage.engine_on()
			_fly_out("repaired")
			_enter("warm")
		"result": _enter("flight")
		"arrived" when WfAssignments.running("cooling"): WfAssignments.begin_again()
		"arrived":
			kept["runs"] = int(kept["runs"]) + 1
			_begin_again()

func ops() -> void:
	if card_now()["ops"] == "":
		return
	match beat:
		"choice": _enter("result")
		"look":
			blade = (blade + 1) % (_numbers["blades"] as Array).size()
			kept["wrong"] = false
			_enter("next")
		"result" when not repaired(): _send_the_drone()
		_: _helm.end_practice()

func _send_the_drone() -> void:
	voyage.engine_off()
	blade = 0
	kept["wrong"] = false
	_enter("out")

func _name_this_blade() -> void:
	kept["wrong"] = blade != int(kept["failed"])
	if not kept["wrong"]:
		_enter("found")

func repaired() -> bool:
	return not voyage.a_blade_is_shut()

func blade_k(which: int) -> float:
	return voyage.shut_k_now() if voyage.a_blade_is_shut() and which == int(kept["failed"]) else voyage.loop_k_now()

# ---------------------------------------------------------------------------------------------------------------------------------- pictures

func refresh() -> void:
	if _heat != null:
		if beat in COLOURED_BEATS:
			_heat.show(range((_numbers["blades"] as Array).size()).map(blade_k))
		else:
			_heat.hide()
	var now := card_now()
	card.visible = not _helm.view_clear
	if card.visible:
		card.show_words(now["speaker"], now["words"], "" if WfInput.compact() else _keys(now), now["certainty"], now["bars"])
		_place_card(_helm.get_viewport().get_visible_rect().size)

## No walking stick stands at the helm, so on a phone held sideways the card may use the lower left corner.
func _place_card(picture: Vector2) -> void:
	card.place(picture)
	if WfInput.compact() and not _upright():
		card.position.y = picture.y - float(WfInput.touch.safe[3]) - CARD_EDGE_PX - card.size.y

func has_the_camera() -> bool:
	return beat in DRONE_BEATS

## The drone's eye: along the hull to the first blade, round the ship from blade to blade, always beside the sheet it looks at.
func place_camera(camera: Camera3D) -> void:
	var share := 1.0
	if beat in ["out", "next"] and not _calm:
		share = smoothstep(0.0, 1.0, clampf(inverse_lerp(float(kept["since"]), float(kept["until"]), voyage.met), 0.0, 1.0))
	var x := lerpf(float(_drone["hatch_x_m"]), float(_drone["view_x_m"]), share if beat == "out" else 1.0)
	var here := _azimuth_rad(blade)
	if beat == "next":
		here = lerp_angle(_azimuth_rad(blade - 1), here, share)
	var away := FARTHER_ON_AN_UPRIGHT_PHONE if _upright() else 1.0
	camera.position = WfBladeHeat.place(x, float(_drone["view_radius_m"]) * away, here + deg_to_rad(float(_drone["view_beside_blade_deg"])))
	var target := WfBladeHeat.place(float(_drone["view_x_m"]), float(_drone["view_r_m"]), here)
	var outward := WfBladeHeat.place(0.0, 1.0, here)
	camera.look_at(target, Vector3.RIGHT if _upright() else outward)

func _azimuth_rad(which: int) -> float:
	var blades: Array = _numbers["blades"]
	return deg_to_rad(float(blades[posmod(which, blades.size())]["azimuth_deg"]))

func _upright() -> bool:
	var picture: Vector2 = _helm.get_viewport().get_visible_rect().size
	return picture.y > picture.x

# ------------------------------------------------------------------------------------------------------------------------------------ words

static func later_text(seconds: float) -> String:
	if is_nan(seconds):
		return "…"
	if seconds < GUIDANCE_TELLS_APART_S:
		return "less than %d minutes" % roundi(GUIDANCE_TELLS_APART_S / 60.0)
	var minutes := roundi(seconds / 60.0)
	return "%d minutes" % minutes if minutes < 100 else "%d hours" % roundi(seconds / 3600.0)

static func _gigawatts(watts: float) -> String:
	return "%.1f GW" % (watts / 1e9)

static func _kelvin(temperature_k: float) -> String:
	return "%s K" % WfFlightModel._num(roundf(temperature_k))

func _percent_allowed() -> int:
	return roundi(voyage.engine_allowed() * 100.0)

func _keys(now: Dictionary) -> String:
	var parts := []
	for act_id in ["use", "ops"]:
		if now[act_id] != "":
			parts.append("[%s] %s" % [WfInput.label("helm." + act_id), now[act_id]])
	return "   ".join(parts)

func card_now() -> Dictionary:
	var now := {"speaker": SPEAKER, "words": "", "use": "", "ops": "", "certainty": "", "bars": []}
	return now.merged(call("_card_" + beat), true)

func _heat_bars() -> Array:
	var limit := voyage.limit_w()
	var temperature := voyage.loop_k_now()
	var highest := float(_numbers["heat"]["highest_K"])
	var too_much := voyage.drive_heat_w() > limit * (1.0 + 1e-6)
	var heat_share := voyage.drive_heat_w() / CHART_HEAT_W
	return [["Heat from the drive", heat_share if too_much else minf(heat_share, limit / CHART_HEAT_W - 0.001), _gigawatts(voyage.drive_heat_w()), limit / CHART_HEAT_W],
		["Lithium", inverse_lerp(CHART_FROM_K, CHART_TO_K, temperature), _kelvin(temperature), inverse_lerp(CHART_FROM_K, CHART_TO_K, highest)]]

func _card_cruise() -> Dictionary:
	return {"words": "This is a practice flight to Mars. Your own flight waits. The drive heats liquid lithium, and three long blades radiate that heat away. They can take %s." % _gigawatts(voyage.limit_w()),
		"use": "Begin", "ops": _leaving(), "bars": _heat_bars(),
		"certainty": "Design target: only 4 parts in 100,000 of the drive's power heat the ship. Research has not shown this yet."}

func _card_fault() -> Dictionary:
	return {"words": "The pumps of one blade have stopped. The other two can take only %s, so the lithium gets hotter. Bring the engine down to %d %%." % [_gigawatts(voyage.limit_w()), _percent_allowed()],
		"use": "Ease the engine", "bars": _heat_bars(), "certainty": "Simple model: one temperature for all the lithium. How much heat it may store is still open."}

func _card_choice() -> Dictionary:
	var opening := "The engine eased itself before the lithium got too hot." if voyage.protected else "Good, the lithium settles."
	return {"words": "%s At %d %% we arrive %slater. I would look for the cold blade: the readings do not agree which one it is. The drone can only fly with the engine off." % [
			opening, _percent_allowed(), "" if is_nan(later_s("slowed")) else later_text(later_s("slowed")) + " "],
		"use": "Engine off, send the drone", "ops": "Fly on slower", "bars": _heat_bars()}

func _card_out() -> Dictionary:
	return {"words": "Engine off. We keep our speed and coast. The drone flies along the hull to the blades."}

func _card_next() -> Dictionary:
	return {"speaker": DRONE_SPEAKER, "words": "On the way to blade %d." % _blade_number()}

func _blade_number() -> int:
	return int(_numbers["blades"][blade]["number"])

func _card_look() -> Dictionary:
	var words := "Blade %d of 3: %s. All of them cool down now, but the one without flow has been cooling for longer." % [_blade_number(), _kelvin(blade_k(blade))]
	if kept["wrong"]:
		words = "Blade %d of 3: %s. Not this one: it still had warm lithium until the engine stopped. Look at the others." % [_blade_number(), _kelvin(blade_k(blade))]
	return {"speaker": DRONE_SPEAKER, "words": words, "use": "" if kept["wrong"] else "This is the cold one", "ops": "Next blade",
		"certainty": "Colours show temperature, not visible light." + _clock_note()}

func _clock_note() -> String:
	return " The practice clock waits, or the lithium in the cold blade would freeze." if voyage.paused and _near_freezing() else ""

func _card_found() -> Dictionary:
	return {"words": "That is it: %s, and the others are at %s. Both pumps of blade %d stand still. I can start them from here." % [_kelvin(voyage.shut_k_now()), _kelvin(voyage.loop_k_now()), _blade_number()],
		"use": "Start the pumps", "certainty": _clock_note().strip_edges()}

func _card_back() -> Dictionary:
	return {"words": "Lithium flows through all three blades again. The drone flies home. The engine stays off until it is inside."}

func _card_relight() -> Dictionary:
	return {"words": "The drone is inside. Three blades can take %s again, enough for the full engine." % _gigawatts(voyage.limit_w()), "use": "Light the engine", "bars": _heat_bars()}

func _card_warm() -> Dictionary:
	return {"words": "Full engine. Watch the blades warm up together.", "bars": _heat_bars()}

func _card_result() -> Dictionary:
	var slowed := later_text(later_s("slowed"))
	var words := "The ship can live with two blades. Its lithium freezes on the way, and we arrive %s later than planned." % slowed
	if repaired():
		words = "Repaired. The look outside costs us %s. Flying on with two blades would have cost %s." % [later_text(later_s("repaired")), slowed]
	return {"words": words, "use": "Fly on to Mars", "ops": _leaving() if repaired() else "Send the drone after all", "bars": _arrival_bars(),
		"certainty": "Arrivals flown out by this model. The fault itself is made up for practice."}

func _leaving() -> String:
	return "Done" if WfAssignments.finished() else "Leave it" if WfAssignments.running("cooling") else "End practice"

func _arrival_bars() -> Array:
	var rows := [["As planned", 0.0, "on time", -1.0]]
	var most := later_s("slowed")
	for row in [["Two blades", "slowed"], ["Repaired", "repaired"]]:
		if kept["arrivals"].has(row[1]) and not is_nan(most):
			rows.append([row[0], maxf(0.0, later_s(row[1]) / most), later_text(later_s(row[1])) + " later", -1.0])
	return rows

func _card_flight() -> Dictionary:
	return {"words": "On to Mars, with the engine at %d %%." % roundi(voyage.engine_limit * 100.0), "ops": _leaving()}

func _card_arrived() -> Dictionary:
	return {"words": "Mars, %s after we left the Yard: %s later than planned." % [_days_and_hours(voyage.t), later_text(voyage.t - float(kept["arrivals"].get("planned", voyage.t)))],
		"use": "Practise again", "ops": _leaving(), "bars": _arrival_bars()}

static func _days_and_hours(seconds: float) -> String:
	return "%d days and %d hours" % [int(seconds / WfVoyage.DAY_S), int(fmod(seconds, WfVoyage.DAY_S) / 3600.0)]

## The flight's readings beside the engineer's words.
func readings() -> String:
	var engine := "off" if not voyage.thrusting() else "%d %%" % roundi(voyage.engine_share() * 100.0)
	var limit := "" if voyage.engine_allowed() >= 1.0 else " (cooling allows %d %%)" % _percent_allowed()
	var way_left := "Mars in about %.1f days" % (maxf(0.0, voyage.arrives_met() - voyage.met) / WfVoyage.DAY_S) if voyage.phase != "PORT" else "Mars reached"
	if WfInput.compact():
		return "PRACTICE · %s\nEngine %s · %s" % [voyage.phase_name(), engine, "time stands still" if voyage.paused else way_left]
	var lines := ["PRACTICE · %s" % voyage.phase_name(), "T+%s%s" % [WfFlightModel.met_text(voyage.met), " · time stands still" if voyage.paused else ""],
		"Engine %s%s" % [engine, limit], way_left]
	return "\n".join(lines)

func touch_state() -> Dictionary:
	var now := card_now()
	var actions := []
	if now["use"] != "":
		actions.append(["helm.use", now["use"], "primary"])
	if now["ops"] != "":
		actions.append(["helm.ops", now["ops"], "nav"])
	var camera_button := [] if has_the_camera() else [["helm.camera", "Cam"]]
	return {"move": "", "look": not has_the_camera(), "actions": actions, "utility": camera_button + [["helm.clear", "Clear"], ["helm.inside", "Inside"]],
		"menu": [["helm.reset", "Start again"], ["helm.practice", "End practice"], ["helm.pause", "Run" if voyage.paused else "Pause"]], "panels": [card, _helm.hud]}

func record() -> Dictionary:
	return {"beat": beat, "blade": blade, "failed": int(kept.get("failed", 0)), "engine": voyage.engine_share(), "loop_k": voyage.loop_k_now(),
		"arrivals": kept.get("arrivals", {}), "hash": voyage.state_hash()}
