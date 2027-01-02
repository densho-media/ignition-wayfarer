extends Node
## WF-5 (#89): the one ship session the visitor's perspectives share (autoload WfSession). The walk (interior) and EVA Operations
## (exterior) are separate scenes of one package; this node outlives the scene change, so both read the same:
##  - clock: ship time since boarding, seconds. It runs in both perspectives, survives a switch and, in the browser, a reload of the
##    page or a closed browser (web/play/visit.js, #442), so a visitor who steps outside and back finds the time moved on, not reset.
##  - component IDs: where the visitor is, as the component ID (and export node WF_...) of the nearest part of the one exported
##    ship, resolved against the same manifest in either perspective.
##  - loading: the ship scene and its manifest are loaded once, on the first perspective that needs them, and kept while the session
##    lives; each perspective's own scene and characters are loaded when it opens and freed when it closes. Every load is timed.
## Presentation and session plumbing only: no spacecraft fact is computed here (positions, IDs and labels come from the package).

const SHIP := "res://generated/wayfarer_docked.glb"
const MANIFEST := "res://generated/manifest_docked.json"
const SCENES := {"interior": "res://scenes/excursion.tscn", "exterior": "res://scenes/eva_ops.tscn", "helm": "res://scenes/helm.tscn"}
const VISIT_PARTS := ["worker", "inspection", "walk", "habitat", "spacewalk", "airlock", "practice", "first_shift", "ring_exit"]
const EVA_CLEAR_OF_BURNS_S := 600.0
const PUBLISH_S := 2.0                  # window.wayfarerSession and the place lookup, every two seconds
const PLACE_SCAN_S := 0.5               # the lookup reads ~6k parts: spread over this time, so that no single frame pays for it
const NOT_A_PLACE := ["character", "drone_proxy"]   # the visitor's own body and the drones move with them: never "where" they are

var clock_s := 0.0                      # ship time since boarding (s), shared by every perspective
var perspective := ""                   # "interior" | "exterior" | "" before the first scene reports
var switches: Array = []                # [{from, to, clock_s, ms}] one per perspective change, ms = request to the new scene ready
var loads: Array = []                   # [{what, ms, reused}] the shared ship resources: loaded once, reused afterwards
var place := {}                         # {id, label, perspective, clock_s}: the nearest exported part to the visitor
var arrived_from := {}                  # the place the last perspective was left from (the new perspective names it on arrival)
var restored := false                   # the visit came back from the page's store
var left_out := ""                      # what of that visit this game could not take up, in words
var goes_on_in := ""                    # the perspective the kept visit was left in and is opened in again, until the visitor leaves it
var worker := {}                        # WF-6 (#90): the worker's shift steps and measured gravity profile (WfWorker), kept across perspectives
## #203: what the perspectives leave here, so that a trip to another one, to another page or a reload loses nothing
signal engine_waits
signal keeping                          # before the record is written or the perspective changes: a scene writes its part now
var walk := {}                          # where the visitor stood in the walk (WfWalkPlace)
var habitat := {}                       # {tour, engineer}: the habitat's places seen and what the engineer has shown
var spacewalk := {}                     # the stops seen on the flight round the ship (WfExteriorTour)
var airlock := {}                       # suited in or beyond the EVA airlock: its pressure cycle and what is outside (WfAirlockPassage)
var ring_exit := {}                    # out on or beyond a ring's roof (WfRingExit): the suit worn and where the visitor hangs
var on_shift := false                   # the walk is the crew shift, not the free tour
var first_shift := {}                   # the optional first shift from ring A to free flight (WfFirstShift): when it began and ended
var practice := {}                      # the cooling exercise at the helm (WfCoolingExercise): how often it was done and, while it waits, its own flight
var assignments := {}                   # the short assignments (WfAssignments): the one under way, the visit set aside for it, how often each was done
var flight_waits := false               # the mission clock stands: the next burn would start with the visitor outside
var inspection := {}                    # WF-7 (#91): the inspection task's target, steps (session clock) and result (WfInspection)
## WF-9 (#93): the ship's flight (WfFlightModel): one heliocentric state on its own mission clock, advanced here every tick in every
## perspective (the helm sets throttle, course and time warp; walking away leaves it flying at 1x). clock_s stays the crew's own time
## aboard (1x: the rings and the walk run on it); the flight's mission time runs at the helm's warp while someone is at the helm.
## #202: the ship starts at the Luna Yard and flies anywhere (WfVoyage); the earlier Earth to Mars flight serves the check `flight` only.
var flight: WfFlightModel = null
var flight_held := false                # the helm looks ahead: the mission clock waits, the ship stays where it is

var views: WfKeptViews = null           # #315: the walk, spacewalk and helm that stay loaded, and the one ship they share
var seen: WfSeenShip = null
var _ship: PackedScene
var walk_materials := {}                 # shared ship material -> the walk's dressed copy (WfWalkMaterials), made on its first opening
var _manifest := {}
var _labels := {}                       # export node (WF_...) -> [component ID, zone, assembly] from the manifest (places only)
var _indexed: Node = null
var _index: Array = []                  # [[Node3D, local centre]] the exported parts of the current perspective's ship instance
var locate_ms := 0.0                    # the last place lookup's cost
var _locator := Callable()              # the current perspective: returns the visitor's world position
var _switch_t0 := -1
var _switch_from := ""
var _leaving_for := ""
var _scan := {}                         # the place lookup under way: {next, node, distance2}
var _since_publish := 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	views = WfKeptViews.new(self)
	seen = WfSeenShip.new()
	add_child(seen)
	if "--probe" in OS.get_cmdline_user_args():
		add_child(WfTrialPage.new())
	fly("training" if "--training" in OS.get_cmdline_user_args() else "voyage")
	WfAssignments.opened_by_the_page(_restore())

func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and views != null:
		views.let_all_go()

var _clock_step_s := 0.0
var _clock_in_step := -1

## The clock as the picture shows it, between the last two physics steps (docs/SMOOTH_PICTURE.md).
func drawn_clock_s() -> float:
	return clock_s - _clock_step_s * (1.0 - WfSmoothPose.share_of_the_step(_clock_in_step))

func _physics_process(dt: float) -> void:
	clock_s += dt
	_clock_step_s = dt
	_clock_in_step = Engine.get_physics_frames()
	var burn_would_start := perspective == "exterior" and flight != null and flight.ok and flight.starts_a_burn_within(dt)
	if burn_would_start and not flight_waits:
		engine_waits.emit()
	flight_waits = burn_would_start
	if flight != null and not flight_held and not flight_waits:
		flight.tick(dt)

## Begins a new flight: "voyage" (moored at the Luna Yard) or "training" (the flight check's path from the Earth parking orbit to Mars).
func fly(kind: String) -> void:
	flight = WfFlightModel.new().setup(WfFlightModel.load_scenario()) if kind == "training" else WfVoyage.new().setup(WfVoyage.load_voyage())
	flight_held = false

func flight_kind() -> String:
	return "voyage" if flight is WfVoyage else "training"

## WF-9: why the crew may not go outside now ("" when they may): not while the main engine thrusts (0.1 g along the spine would carry
## a suited worker off the hull) or tugs pull. The walk and the helm ask before switching to the spacewalk.
func eva_hold() -> String:
	if flight is WfVoyage and (flight as WfVoyage).under_tow():
		return "EVA held: tugs are pulling the ship out of the Yard. Go outside once it drifts clear."
	if flight != null and flight.thrusting():
		return "EVA held: the main engine is thrusting (%s) and would leave you behind. Go outside in a coast." % flight.phase_name()
	if flight != null and flight.ok and flight.starts_a_burn_within(EVA_CLEAR_OF_BURNS_S):
		return "EVA held: the ship is about to fire its main engine. Go outside after the burn."
	return ""

## WF-9: one line on the flight for the walk and the spacewalk (mission time, phase, distance to where it goes).
func flight_line() -> String:
	if flight == null or not flight.ok:
		return ""
	var line := "Flight T+%s · %s" % [WfFlightModel.met_text(flight.met), flight.phase_name()]
	if flight is WfVoyage and (flight as WfVoyage).phase in ["MOORED", "PORT"]:
		return line
	if flight_waits:
		return line + " · waits with its engine until you are inside"
	return line + " · %s %s" % [flight.target_name(), WfFlightModel.dist_text(flight.target_distance_m())]

func _process(dt: float) -> void:
	_open_the_spacewalk_file_early(dt)
	_since_publish += dt
	if not _scan.is_empty():
		_scan_on(dt)
	elif _since_publish >= PUBLISH_S:
		_since_publish = 0.0
		if _locator.is_valid() and not _index.is_empty():
			_scan = _new_scan()
		else:
			publish()

const LOOKED_FOR_EVERY_S := 0.25
var _looked_s := 0.0

## The page has the spacewalk's file in its cache while the visitor walks: the game takes it over before the hatch is pressed.
func _open_the_spacewalk_file_early(dt: float) -> void:
	_looked_s += dt
	if _looked_s < LOOKED_FOR_EVERY_S:
		return
	_looked_s = 0.0
	if perspective == "interior" and _leaving_for == "" and WfTrial.on("early-file") and WfPacks.kept_by_the_page("eva"):
		WfPacks.fetch_optional("eva")

func _scan_on(dt: float) -> void:
	var p = _locator.call() if _locator.is_valid() else null
	if not p is Vector3 or _scan["next"] >= _index.size():
		if p is Vector3:
			_stand_near(_part_found(_scan))
		_scan = {}
		publish()
		return
	_scan_parts(_scan, p, ceili(_index.size() * dt / PLACE_SCAN_S))

## The ship scene of the package, loaded on first use and kept for the session (the other perspective reuses it).
func ship_scene() -> PackedScene:
	if _ship != null:
		ship_reused()
		return _ship
	if not ResourceLoader.exists(SHIP):
		return null
	var t0 := Time.get_ticks_usec()
	_ship = load(SHIP)
	WfPacks.release_file("ship")
	_note({"what": "ship", "ms": roundi((Time.get_ticks_usec() - t0) / 1000.0), "reused": false})
	return _ship

## The export manifest, parsed once for the session.
func manifest() -> Dictionary:
	if not _manifest.is_empty():
		_note({"what": "manifest", "ms": 0, "reused": true})
		return _manifest
	if not WfSharedJson.exists(MANIFEST):
		return {}
	var t0 := Time.get_ticks_usec()
	var m = WfSharedJson.read(MANIFEST)
	_manifest = m if m is Dictionary else {}
	for r in _manifest.get("nodes", []):
		if str(r.get("kind", "")) in NOT_A_PLACE:
			continue
		var lin: Array = r.get("lineage", [])
		_labels[str(r.get("node", ""))] = [str(r.get("component_id", r.get("source_name", ""))), str(r.get("zone", "")),
			str(lin[0]).trim_prefix("Assembly_") if not lin.is_empty() else ""]
	_note({"what": "manifest", "ms": roundi((Time.get_ticks_usec() - t0) / 1000.0), "reused": false})
	return _manifest

func ship_reused() -> void:
	_note({"what": "ship", "ms": 0, "reused": true})

func _note(rec: Dictionary) -> void:
	loads.append(rec)
	loads = loads.slice(-20)

## A perspective has opened: it names itself, its ship instance (for the component index) and how to find the visitor.
func enter(name: String, ship: Node, locator: Callable) -> void:
	if perspective != "" and perspective != name and not place.is_empty():
		arrived_from = place.duplicate()
	perspective = name
	WfInput.quality.view_changed()
	_leaving_for = ""
	if name != "helm":
		_run_at_ship_time()
	_locator = locator
	_scan = {}
	if ship == null or ship != _indexed:
		_index.clear()
		_indexed = ship
		if ship != null:
			_collect(ship)
	if _switch_t0 >= 0:
		switches.append({"from": _switch_from, "to": name, "clock_s": snappedf(clock_s, 0.01),
			"ms": roundi((Time.get_ticks_usec() - _switch_t0) / 1000.0)})
		switches = switches.slice(-20)
		_switch_t0 = -1
		WfInput.touch.arrive()
	if place.is_empty() or not WfTrial.on(WfTrial.KEPT_VIEWS):
		_locate()
	if name == "helm":                      # WF-9: the helm is a station, not a part the visitor stands beside
		place = {"node": "", "id": "the helm", "zone": "FLIGHT", "assembly": "helm", "distance_m": 0.0, "perspective": name,
			"clock_s": snappedf(clock_s, 0.01)}
	publish()
	WfWebPage.arrived()

## The visitor's own state aboard, whole, as the page's store keeps it and as an assignment sets it aside.
func visit() -> Dictionary:
	var kept := {"clock_s": clock_s, "perspective": perspective, "on_shift": on_shift, "flight": flight.save() if flight != null and flight.ok else {}, "flight_kind": flight_kind(),
		"flight_days": flight.met / 86400.0 if flight != null and flight.ok else 0.0}
	for part in VISIT_PARTS:
		kept[part] = get(part)
	return kept.duplicate(true)

## Another visit takes this one's place: what `kept` leaves out begins anew, the ship at its berth in the Yard.
func take_up_visit(kept: Dictionary) -> void:
	_take_up_parts(kept.duplicate(true))
	fly(flight_kind())
	if not kept.get("flight", {}).is_empty():
		_restore_flight(kept["flight"], str(kept["flight_kind"]))
	place = {}
	arrived_from = {"assignment": true}

func _take_up_parts(kept: Dictionary) -> void:
	clock_s = maxf(0.0, float(kept.get("clock_s", 0.0)))
	on_shift = bool(kept.get("on_shift", false))
	for part in VISIT_PARTS:
		set(part, kept.get(part, {}) if kept.get(part, {}) is Dictionary else {})

## Change perspective (the walk's Outside, EVA's Inside): the session, its clock and the loaded ship stay; the scene changes.
## In the split Web package the present scene goes on until the other one's resource packs are mounted (WfPacks) or the visitor stays.
func switch(to: String) -> void:
	if to == perspective:
		return
	if WfAssignments.under_way() != "":
		WfInput.touch.open_assignments()
		return
	if WfAssignments.goes_out_from_a_ship_at_rest():
		leave_for(to, WfAssignments._back_to_the_voyage)
		return
	leave_for(to)

## Opens the scene of `to`, also the present one anew; `take_up` puts another visit in place once the old scene can write nothing more.
func leave_for(to: String, take_up := Callable()) -> void:
	if not SCENES.has(to) or _leaving_for != "":
		return
	_leaving_for = to
	_switch_t0 = Time.get_ticks_usec()
	WfWebPage.leaving_for(to)
	if not await WfPacks.ensure(to):
		_leaving_for = ""
		_switch_t0 = -1
		return
	if not views.parked.has(to):
		if WfTrial.on("held-picture"):
			WfHeldPicture.put_the_readings_away(get_tree().root)
		await WfWebPage.answer_painted(get_tree())
		WfHeldPicture.take(get_tree().root)
	if not WfTrial.on(WfTrial.KEPT_VIEWS):
		_locate()
	keeping.emit()
	goes_on_in = ""
	_switch_from = perspective
	if not take_up.is_valid():
		_run_at_ship_time()
	_locator = Callable()
	_scan = {}
	# deferred: a switch arrives inside the old scene's input handler, which still marks the event handled after this returns
	_open_scene.call_deferred(to, take_up)

func _open_scene(to: String, take_up: Callable) -> void:
	var another_visit := take_up.is_valid()
	if another_visit:
		views.let_all_go()
		take_up.call()
	if another_visit or not WfTrial.on(WfTrial.KEPT_VIEWS):
		_index.clear()
		_indexed = null
	WfWebPage.scene(to)
	seen.look_again()
	if WfTrial.on(WfTrial.KEPT_VIEWS) or WfTrial.on("carried-view"):
		views.change(_switch_from, to, SCENES[to], another_visit)
	else:
		get_tree().change_scene_to_file(SCENES[to])

## Time warp belongs to the helm: a person walking or outside lives at 1x, whether they left the helm or opened another start.
func _run_at_ship_time() -> void:
	flight_held = false
	if flight != null:
		flight.warp_i = 0
		if flight is WfVoyage:
			(flight as WfVoyage).paused = false

## The line a perspective shows on arrival: the shared clock and where the visitor came from.
func arrival_line() -> String:
	if arrived_from.has("assignment"):
		return WfAssignments.arrival_line()
	if arrived_from.has("anew"):
		return "A new visit begins."
	var t := "Ship time %s." % clock_text()
	if not arrived_from.is_empty():
		if arrived_from.get("perspective") == "helm":
			t += " You left the helm; the ship flies on at normal time (%s)." % flight_line().trim_prefix("Flight ")
		else:
			t += " You were %s before." % ("inside" if arrived_from.get("perspective") == "interior" else "outside")
		if perspective == "helm" and flight != null:
			t += " Flight T+%s, as you left it to run." % WfFlightModel.met_text(flight.met)
	return t

func clock_text() -> String:
	var s := int(clock_s)
	return "%02d:%02d:%02d" % [s / 3600, (s / 60) % 60, s % 60]

func component(node: String) -> Array:
	return _labels.get(node, [node, "", ""])

func _collect(n: Node) -> void:
	for c in n.get_children():
		if c is Node3D and _labels.has(String(c.name)):
			var bb := (c as MeshInstance3D).get_aabb() if c is MeshInstance3D else AABB()
			_index.append([c, bb.get_center(), bb])
		_collect(c)

func _locate() -> void:
	if not _locator.is_valid() or _index.is_empty():
		return
	var p = _locator.call()
	if not p is Vector3:
		return
	var t0 := Time.get_ticks_usec()
	_stand_near(part_near(p))
	locate_ms = (Time.get_ticks_usec() - t0) / 1000.0

func _stand_near(near: Dictionary) -> void:
	if near.is_empty():
		return
	place = near
	place["perspective"] = perspective
	place["clock_s"] = snappedf(clock_s, 0.01)

## The exported part of the current perspective's ship nearest a world point, by its manifest component ID ({} without a ship index).
## WF-7: the inspection names the component the drone observed with this.
func part_near(p: Vector3) -> Dictionary:
	var scan := _new_scan()
	_scan_parts(scan, p, _index.size())
	return _part_found(scan)

func _new_scan() -> Dictionary:
	return {"next": 0, "node": null, "distance2": INF}

func _scan_parts(scan: Dictionary, p: Vector3, count: int) -> void:
	var nearest = scan["node"]
	var nearest2: float = scan["distance2"]
	var first: int = scan["next"]
	var after := mini(first + count, _index.size())
	for i in range(first, after):
		var n = _index[i][0]
		if not is_instance_valid(n) or not (n as Node3D).is_inside_tree():
			continue
		var d2 := ((n as Node3D).global_transform * (_index[i][1] as Vector3)).distance_squared_to(p)
		if d2 < nearest2:
			nearest2 = d2
			nearest = n
	scan["node"] = nearest
	scan["distance2"] = nearest2
	scan["next"] = after

func _part_found(scan: Dictionary) -> Dictionary:
	if not is_instance_valid(scan["node"]):
		return {}
	var node := String(scan["node"].name)
	var c := component(node)
	return {"node": node, "id": c[0], "zone": c[1], "assembly": c[2], "distance_m": snappedf(sqrt(float(scan["distance2"])), 0.01)}

## WF-7: the exported part a world point lies on: the part whose bounds are nearest the point (0 inside), the smallest of those within
## 5 cm. A point on a panel names the panel, not the nearest small part's centre. `prefix` limits it to component IDs that begin so.
func part_at(p: Vector3, prefix := "") -> Dictionary:
	var best: Node3D = null
	var bd := INF
	var bv := INF
	for e in _index:
		var n = e[0]
		if not is_instance_valid(n) or not (n as Node3D).is_inside_tree() or (e[2] as AABB).size == Vector3.ZERO:
			continue
		if prefix != "" and not str(component(String(n.name))[0]).begins_with(prefix):
			continue
		var bb: AABB = (n as Node3D).global_transform * (e[2] as AABB)
		var q := p.clamp(bb.position, bb.end)
		var d := q.distance_to(p)
		var v := bb.get_volume()
		if (d < 0.05 and (bd >= 0.05 or v < bv)) or (bd >= 0.05 and d < bd):
			best = n
			bd = d
			bv = v
	if best == null:
		return {}
	var node := String(best.name)
	var c := component(node)
	return {"node": node, "id": c[0], "zone": c[1], "assembly": c[2], "distance_m": snappedf(bd, 0.01)}

## window.wayfarerSession for the page and the checks, and the page's session store (the clock and place outlive a reload).
func publish() -> void:
	keeping.emit()
	var rec := {"schema": WfVisitRecord.SCHEMA, "clock_s": snappedf(clock_s, 0.01), "perspective": perspective, "place": place,
		"arrived_from": arrived_from, "switches": switches, "loads": loads, "restored": restored, "left_out": left_out, "parts": _index.size(), "locate_ms": snappedf(locate_ms, 0.1),
		"worker_steps": (worker.get("done", {}) as Dictionary).keys(), "inspection": inspection, "flight": flight_record(),
		"walk": walk, "habitat": habitat, "spacewalk": spacewalk, "airlock": airlock, "on_shift": on_shift, "first_shift": first_shift, "assignments": assignments,
		"flight_waits": flight_waits, "parts_on": WfTrial.chosen(), "kept_views": views.parked.keys(), "changes": views.log, "seen": seen.record()}
	WfWebPage.publish("wayfarerSession", rec)
	if OS.has_feature("web") and Engine.has_singleton("JavaScriptBridge"):
		WfWebPage.keep_visit(record())

## The whole visit as the page's store keeps it, in full precision: the flight resumes bit for bit.
func record() -> String:
	return JSON.stringify(visit().merged({"schema": WfVisitRecord.SCHEMA, "saved_at": Time.get_unix_time_from_system(), "place": place, "switches": switches.size(),
		"assignments": assignments}), "", true, true)

## The page's store is taken up; returns the perspective it was left from, "" without one.
func _restore() -> String:
	var left_from := take_up_record(WfWebPage.kept_visit())
	if left_from != "" and WfWebPage.goes_on(left_from):
		goes_on_in = left_from
	elif not WfWebPage.reloaded():
		airlock = {}
	if left_out != "":
		WfWebPage.tell(left_out)
	return left_from

## A kept visit goes on as far as this game can read it (WfVisitRecord); returns the perspective it was left from.
func take_up_record(text: String) -> String:
	var record := WfVisitRecord.read(text, (flight as WfVoyage).source_hash() if flight is WfVoyage else "")
	left_out = record.in_words()
	if record.visit.is_empty():
		return ""
	_take_up_parts(record.visit)
	assignments = record.visit["assignments"]
	if not record.visit["flight"].is_empty() and flight != null:
		_restore_flight(record.visit["flight"], record.visit["flight_kind"])
	restored = true
	return record.visit["perspective"]

## Everything done aboard is given up: the visitor begins where they are, at the Yard, as on their first day.
func start_anew() -> void:
	leave_for(perspective, _begin_anew)

func _begin_anew() -> void:
	take_up_visit({})
	assignments = {}
	arrived_from = {"anew": true}
	WfWebPage.begin_anew(perspective)

## The stored flight goes on. A visit from before there was one flight only may hold the other kind: then a new voyage begins.
func _restore_flight(stored: Dictionary, kind: String) -> void:
	if kind == flight_kind() and not flight.restore(stored):
		fly(kind)

## WF-9: the flight as the page and the checks read it (window.wayfarerSession.flight).
func flight_record() -> Dictionary:
	if flight == null or not flight.ok:
		return {}
	var smp := flight.sample()
	var on := flight.off_nominal()
	return {"kind": flight_kind(), "target": flight.target_name(), "target_m": flight.target_distance_m(), "held": flight_held,
		"met_s": snappedf(flight.met, 0.001), "t_s": flight.t, "phase": flight.phase_name(), "mode": flight.mode, "warp": flight.warp(),
		"throttle": flight.throttle, "yaw_deg": flight.yaw_deg, "pitch_deg": flight.pitch_deg, "thrusting": flight.thrusting(),
		"r_m": smp["r"], "v_m_s": smp["v"], "mass_kg": smp["m"], "mars_m": flight.dist_to("MARS"), "off_nominal_m": on[0],
		"off_nominal_m_s": on[1], "propellant_kg": flight.propellant_kg(), "hash": flight.state_hash(), "steps": flight.steps_total,
		"step_us": snappedf(flight.step_us, 0.1), "lag_ticks": flight.lag_ticks, "log": flight.log.slice(-8)}
