extends Node3D
## The helm (#93, #202). The visitor flies G.U. WAYFARER 001 from the Luna Yard to any destination: throttle, course and time warp act on
## the session's one flight state (WfSession.flight, a WfVoyage), which keeps flying while the visitor walks the ship or goes outside, and is
## the same when they come back. The view is the ship from outside (WfHelmCamera) with the sky drawn around it from the flight state
## (WfSolarView: ship-centred, float64 until relative) and a map. WfVoyageHelm holds what a voyage shows and offers.
## Presentation and input only: the flight's physics lives in the flight model; the ship geometry is the session's one exported ship.
## The earlier Earth to Mars flight (WfFlightModel alone, --training) is no visitor's choice; the check `flight` proves the integrator on it.

const CAM_DIST := [520.0, 1000.0, 1900.0]

var model: WfFlightModel = null
var voyage_helm: WfVoyageHelm = null
var ship: Node3D = null
var cam: Camera3D = null
var view: WfHelmCamera = null
var watch: WfDepartureWatch = null
var solar: WfSolarView = null
var map: WfFlightMap = null
var ship_map: WfShipMap = null
var corner_map: WfFlightCorner = null
var hud: Label = null
var note: RichTextLabel = null
var keys: RichTextLabel = null
var arrived := false
var layer: CanvasLayer = null
var texts := Control.new()
var marker: MeshInstance3D = null
var engine_glow: WfEngineGlow = null
var front_layers: WfFrontLayers
var still_ship: WfStillShip = null
var cam_i := 0
var yaw := 2.4
var pitch := -0.32
var hand_distance_m: float = CAM_DIST[0]
var _wanted_distance_m: float = CAM_DIST[0]
var test: WfDistanceTest = null
var test_i := -1
var tests_done: Array = []
var message := ""
var message_t := 0.0
var fps_frames := 0
var fps_time := 0.0
var fps := 0.0
var clock_reached := WfClockReached.new()
var check: Node = null
var view_clear := false
var practice: WfHelmExercise = null

func _ready() -> void:
	model = WfSession.flight
	_environment()
	layer = CanvasLayer.new()
	add_child(layer)
	if model == null or not model.ok:
		var l := Label.new()
		l.text = "Helm: no flight scenario in the package (data/simulations/wf_flight_v1.json, wf_voyage_v1.json). Run runtime-export."
		layer.add_child(l)
		return
	var ps := WfSession.ship_scene()
	if ps != null:
		ship = WfSession.views.ship_for(self, ps)
		var man := WfSession.manifest()
		if not man.is_empty():                  # the exterior look EVA Operations applies (production layer, fractal shield)
			WfSession.views.dress(ship, man)
		_hide_station(ship)
	front_layers = WfFrontLayers.new(ship, WfSession.manifest())
	front_layers.move_to(1.0 if _front_layers_are_out() else 0.0)
	engine_glow = WfEngineGlow.new(WfEvaPkg.load_package().get("engines", {}))
	add_child(engine_glow)
	cam = Camera3D.new()
	cam.near = 1.0
	cam.far = 5000.0
	cam.fov = 55.0
	add_child(cam)
	cam.current = true
	var picture := get_viewport().get_visible_rect().size
	view = WfHelmCamera.new(self)
	watch = WfDepartureWatch.new(self)
	_stand(1 if picture.y > picture.x else 0)
	hand_distance_m = _wanted_distance_m
	solar = WfSolarView.new()
	solar.model = model
	add_child(solar)
	marker = MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(4, 4, 4)
	marker.mesh = bm
	var mm := StandardMaterial3D.new()
	mm.albedo_color = Color(0.95, 0.8, 0.3)
	mm.emission_enabled = true
	mm.emission = Color(0.4, 0.3, 0.05)
	marker.material_override = mm
	marker.visible = false
	add_child(marker)
	_hud()
	if model is WfVoyage:
		voyage_helm = WfVoyageHelm.new().setup(self, model)
		add_child(voyage_helm)
		view.film()
		map.visible = _map_has_a_place()
		_layout()
	arrived = _in_mars_orbit()
	solar.refresh()
	aim_at_goal()
	WfInput.context = "helm"
	WfInput.begin("helm")
	WfInput.touch_provider = touch_state
	tree_exiting.connect(func(): WfInput.touch_provider = Callable(); WfInput.release_touch())
	WfWebPage.scene("helm")
	WfSession.enter("helm", ship, func(): return null)
	say(voyage_helm.welcome() if _on_the_first_shift() else WfSession.arrival_line() if not WfSession.arrived_from.is_empty() else voyage_helm.welcome() if voyage_helm != null else
		"The flight check's path from Earth orbit to Mars, flown by the flight study's earlier ship of %s t at departure." % WfFlightModel._num(roundf(float(model.sc["ship"]["m0_kg"]) / 1000.0)))
	_process(0.0)
	if WfAssignments.at_the_helm():
		begin_practice()
	still_ship = WfStillShip.asked_for(self)
	print("WF_HELM ready")
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			_shots(a.substr(8))
	if voyage_helm != null and "--check-voyage-helm" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfVoyageHelmCheck") == null:
		check = WfVoyageHelmCheck.new()
		check.name = "WfVoyageHelmCheck"
		get_tree().root.add_child.call_deferred(check)
	if voyage_helm != null and "--check-cooling-practice" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfCoolingPracticeCheck") == null:
		check = WfCoolingPracticeCheck.new()
		check.name = "WfCoolingPracticeCheck"
		get_tree().root.add_child.call_deferred(check)
	if voyage_helm != null and "--check-departure" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfDepartureCheck") == null:
		check = WfDepartureCheck.new()
		check.name = "WfDepartureCheck"
		get_tree().root.add_child.call_deferred(check)
	if "--check-flight" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfFlightCheck") == null:
		check = WfFlightCheck.new()                 # the check spans the walk and the spacewalk, so it lives on the tree root
		check.name = "WfFlightCheck"
		get_tree().root.add_child.call_deferred(check)

func _on_the_first_shift() -> bool:
	return voyage_helm != null and WfFirstShift.under_way()

var _left_behind: Array[Node3D] = []

func park() -> void:
	if practice != null:
		practice.wait()
		practice.free()
		practice = null
		_show_flight(WfSession.flight)
	if watch.watching():
		watch.go_to(WfDepartureWatch.FOLLOW)
	if voyage_helm != null:
		voyage_helm.leave_the_table()
	if still_ship != null:
		still_ship.off()
	front_layers.move_to(0.0)
	for part in _left_behind:
		part.visible = true

func resume() -> void:
	front_layers.move_to(1.0 if _front_layers_are_out() else 0.0)
	clock_reached = WfClockReached.new()
	for part in _left_behind:
		part.visible = false
	cam.make_current()
	WfInput.context = "helm"
	WfInput.begin("helm")
	WfInput.touch_provider = touch_state
	WfWebPage.scene("helm")
	WfSession.enter("helm", ship, func(): return null)
	solar.refresh()
	say(voyage_helm.welcome() if _on_the_first_shift() else WfSession.arrival_line())
	still_ship = WfStillShip.asked_for(self)
	print("WF_HELM ready")

func _environment() -> void:
	var hero := WfHeroLook.record()
	var we := WorldEnvironment.new()
	we.environment = WfHeroLook.environment(hero)
	add_child(we)
	add_child(WfHeroLook.fill_light(hero))

## In flight the ship is away from the station: the docking context of the exported scene (the station and its boom) is hidden.
func _hide_station(n: Node) -> void:
	for c in n.get_children():
		var nm := String(c.name).to_lower()
		if nm.contains("station") or nm.contains("stn_") or nm.contains("boarding_boom"):
			if c is Node3D and c.visible:
				_left_behind.append(c)
				c.visible = false
			continue
		_hide_station(c)

func _hud() -> void:
	texts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(texts)
	hud = _panel_label(Color(0.86, 0.93, 1.0))
	note = _key_panel(14 if WfInput.compact() else 16, Color(1.0, 0.92, 0.7))
	keys = _key_panel(15, Color(0.85, 0.9, 0.95))
	map = WfVoyageMap.new() if model is WfVoyage else WfFlightMap.new()
	map.setup(model)
	var guide := WfHelmMapGuide.new(self)
	corner_map = WfFlightCorner.new(guide, map)
	corner_map.wants_open.connect(toggle_ship_map)
	corner_map.wants_the_chart_table.connect(func(): WfInput.trigger("helm.table"))
	texts.add_child(corner_map)
	ship_map = WfShipMap.new(self, guide)
	layer.add_child.call_deferred(ship_map)
	_layout()
	get_viewport().size_changed.connect(_layout)

func _key_panel(font_size: int, color: Color) -> RichTextLabel:
	var l := WfKeyText.label(font_size, color)
	l.add_theme_stylebox_override("normal", WfKeyText.dark_panel())
	texts.add_child(l)
	return l

func _panel_label(color: Color) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", 14 if WfInput.compact() else 16)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	l.add_theme_constant_override("outline_size", 4)
	l.add_theme_stylebox_override("normal", WfKeyText.dark_panel())
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	texts.add_child(l)
	return l

var _keys_shown := ""

const EDGE_PX := 12.0
const KEY_ICON_PX := 12
const PHONE_THUMB_PX := 132.0              # the lower left corner of a phone, left to the thumb
const PAGE_BUTTONS_PX := 48.0              # the page's Exit link and the Controls button stand in the bottom left corner

func _layout() -> void:
	var vs := get_viewport().get_visible_rect().size
	var compact: bool = WfInput.compact()
	var left := EDGE_PX + (float(WfInput.touch.safe[0]) if compact else 0.0)
	var wide := vs.x - left - EDGE_PX
	var ending_told := voyage_helm != null and voyage_helm.shift_over.visible
	hud.visible = not view_clear and not (compact and ending_told)
	hud.position = Vector2(left, WfInput.touch.text_top() if compact else EDGE_PX)
	hud.custom_minimum_size.x = minf(wide, 420.0) if not compact else status_width()
	hud.size = Vector2(hud.custom_minimum_size.x, 0)
	corner_map.visible = not view_clear
	corner_map.map_button.disabled = voyage_helm == null or practice != null
	corner_map.place(_corner_map_place(vs))
	keys.visible = not compact and not view_clear
	_keys_shown = _keys_text()
	keys.text = WfKeySymbols.rich(_keys_shown, KEY_ICON_PX)
	keys.custom_minimum_size.x = minf(wide - (WfMentorCard.WIDE_PX + 60.0 if practice != null or ending_told else 0.0), 980.0)
	keys.size = Vector2(keys.custom_minimum_size.x, 0)
	_place_bottom_texts()
	if voyage_helm != null:
		voyage_helm.desk.layout()
		voyage_helm.table.layout()

func _corner_map_place(screen: Vector2) -> Vector2:
	var compact: bool = WfInput.compact()
	return Vector2(screen.x - EDGE_PX - corner_map.room().x - (float(WfInput.touch.safe[2]) if compact else 0.0),
		WfInput.touch.text_top() if compact else EDGE_PX)

func heading() -> WfHeading:
	var now := WfHeading.of(model)
	if voyage_helm != null:
		voyage_helm.name_the_goal(now)
	elif solar.shown.has("MARS"):
		now.goal_name = "Mars"
		now.to_goal = solar.ecliptic_to_godot().inverse() * (solar.shown["MARS"]["dir"] as Vector3)
	return now

func toggle_ship_map() -> void:
	if ship_map.visible:
		ship_map.close_map()
	else:
		ship_map.open()

func status_width() -> float:
	var vs := get_viewport().get_visible_rect().size
	return minf(corner_map.position.x - hud.position.x - EDGE_PX, INF if WfInput.touch.narrow() else vs.x * WfHelmThumbs.STATUS_WIDEST_SHARE)

func _place_bottom_texts() -> void:
	var vs := get_viewport().get_visible_rect().size
	keys.size.y = 0.0
	keys.position = Vector2(hud.position.x, vs.y - PAGE_BUTTONS_PX - keys.get_combined_minimum_size().y)
	note.visible = note.text != "" and not view_clear
	_place_the_stages(vs)
	if voyage_helm != null and voyage_helm.thumbs.short():
		_place_note_under_the_status()
		return
	var beside_the_thumb: bool = not WfInput.compact() or not WfInput.touch.narrow()
	note.position.x = hud.position.x + (PHONE_THUMB_PX if WfInput.compact() and beside_the_thumb else 0.0)
	note.custom_minimum_size.x = clampf(_free_right_edge(vs) - note.position.x, 160.0, 620.0)
	note.size = Vector2(note.custom_minimum_size.x, 0)
	var bottom := stages_top() - 8.0 if voyage_helm != null and voyage_helm.stages.visible else keys.position.y - 8.0 if keys.visible else vs.y - EDGE_PX if beside_the_thumb else vs.y - PHONE_THUMB_PX - 8.0
	note.position.y = bottom - note.get_combined_minimum_size().y

func stages_top() -> float:
	return voyage_helm.stages.position.y

func _place_the_stages(screen: Vector2) -> void:
	if voyage_helm == null or not voyage_helm.stages.visible:
		return
	if not WfInput.compact():
		var right := screen.x - EDGE_PX - (WfMentorCard.WIDE_PX + 48.0 if voyage_helm.shift_over.visible else 0.0)
		voyage_helm.stages.lay_out(keys.position.x, right - keys.position.x, 0.0, keys.position.y - 8.0)
		return
	var lower: Array = WfInput.touch.buttons.map(func(button): return WfInput.touch._rect(button)).filter(func(area): return area.position.y > screen.y * 0.5)
	if held_upright():
		var left := EDGE_PX + float(WfInput.touch.safe[0])
		var above: float = lower.reduce(func(least, area): return minf(least, area.position.y), screen.y)
		voyage_helm.stages.lay_out(left, screen.x - EDGE_PX - float(WfInput.touch.safe[2]) - left, 0.0, above - 8.0)
		return
	var from: float = lower.reduce(func(most, area): return maxf(most, area.end.x) if area.get_center().x < screen.x * 0.35 else most, EDGE_PX) + 8.0
	var to: float = lower.reduce(func(least, area): return minf(least, area.position.x) if area.get_center().x > screen.x * 0.5 else least, screen.x - EDGE_PX) - 8.0
	voyage_helm.stages.lay_out(from, to - from, 0.0, screen.y - EDGE_PX - float(WfInput.touch.safe[3]))

func _place_note_under_the_status() -> void:
	note.custom_minimum_size.x = status_width()
	note.size = Vector2(note.custom_minimum_size.x, 0)
	note.position = Vector2(hud.position.x, hud.position.y + (hud.size.y + 8.0 if hud.visible else 0.0))

## Where the touch buttons of the lower half begin (the window's edge without them).
func _free_right_edge(vs: Vector2) -> float:
	var x := vs.x - EDGE_PX
	if WfInput.compact():
		for b in WfInput.touch.buttons:
			if (b["node"] as Control).position.y > vs.y * 0.5:
				x = minf(x, (b["node"] as Control).position.x - EDGE_PX)
	return x

func _key(id: String) -> String:
	return "[" + WfInput.label(id) + "]"

func _keys_text() -> String:
	if voyage_helm != null:
		return voyage_helm.keys_text()
	return _training_keys_text()

func _training_keys_text() -> String:
	return "%s %s faster / slower time · %s camera · %s map · %s inside · %s outside\n%s %s throttle · %s %s course · %s guidance · %s all keys" % [
		_key("helm.warp_up"), _key("helm.warp_down"), _key("helm.camera"), _key("helm.map"), _key("helm.inside"), _key("helm.outside"),
		_key("helm.throttle_up"), _key("helm.throttle_down"), _key("helm.yaw_left"), _key("helm.yaw_right"), _key("helm.guide"), _key("ui.codex")]

const MESSAGE_SHOWN_S := 8.0
const ARRIVAL_SHOWN_S := 20.0

func say(t: String, shown_s := MESSAGE_SHOWN_S) -> void:
	message = t
	message_t = shown_s
	print("WF_HELM ", t)

func _process(dt: float) -> void:
	if model == null or not model.ok:
		return
	fps_frames += 1
	fps_time += dt
	if fps_time >= 1.0:
		fps = fps_frames / fps_time
		fps_frames = 0
		fps_time = 0.0
	var lk := WfInput.take_look()
	if voyage_helm != null and voyage_helm.thumbs.two_fingers_set_the_distance():
		lk = Vector2.ZERO
	var drone_looks := practice != null and practice.has_the_camera()
	if watch.watching():
		watch.look(-lk)
	else:
		if lk != Vector2.ZERO and not drone_looks:
			take_the_view()
		yaw -= lk.x
		pitch = clampf(pitch - lk.y, -1.45, 1.45)
	hand_distance_m = lerpf(_wanted_distance_m, hand_distance_m, exp(-dt / ZOOM_FOLLOWS_S))
	if drone_looks:
		practice.place_camera(cam)
		view.cut()
	elif watch.watching():
		watch.place_camera(dt, cam)
	else:
		view.place(dt, cam, {"focus": WfHelmCamera.MIDDLE if test == null else Vector3(100, 0, 0), "up": Vector3.UP, "distance_m": hand_distance_m,
		"away": Vector3(cos(pitch) * cos(yaw), sin(pitch), cos(pitch) * sin(yaw))})
	solar.position = cam.position          # the sky follows the eye: bodies keep their true angular size and direction
	clock_reached.look(model.met, model.warp(), _what_runs())
	if test != null:
		test.advance(dt)
		solar.override_sample = test.sample(model)
		var rel := test.marker_rel()
		var b := solar.basis_body * Vector3(rel[0], rel[1], rel[2])     # float32 only now: a 400 m offset
		marker.position = Vector3(b.x, b.z, -b.y)
		marker.visible = true
	else:
		solar.override_sample = {}
		marker.visible = false
	if voyage_helm != null:
		voyage_helm.refresh(dt, cam.position)
	if not view_clear:
		message_t -= dt
	note.text = WfKeySymbols.rich(message, KEY_ICON_PX) if message_t > 0.0 else ""
	engine_glow.power = _engine_power()
	front_layers.go_toward(_front_layers_are_out(), dt)
	if practice != null:
		practice.refresh()
	hud.text = hud_text()
	hud.size.y = 0.0
	if voyage_helm != null:
		voyage_helm.thumbs.fit_the_status()
	texts.visible = not (voyage_helm != null and voyage_helm.menu_open()) and not ship_map.visible
	if keys.visible and _keys_text() != _keys_shown:
		_layout()
	_place_bottom_texts()
	if not arrived and _in_mars_orbit():
		_arrive()

func _what_runs() -> Array:
	var what := [model, model.warp_i, WfSession.flight_held]
	return what + [model.paused, model.wait_until_t] if model is WfVoyage else what

func _front_layers_are_out() -> bool:
	return not (model is WfVoyage and (model.phase in ["MOORED", "TOW"] or model.port == "LUNA_YARD" and model.phase == "PORT"))

func _engine_power() -> float:
	if practice != null:
		return practice.engine_share()
	return model.last_thrust if model.thrusting() and test == null and not WfSession.flight_held else 0.0

## The practice flight takes the helm; the ship's own flight stands still until it is given back.
func begin_practice() -> void:
	if practice != null:
		end_practice()
		return
	var exercise: WfHelmExercise = WfFlightExercise.asked()
	if exercise == null and not WfCoolingExercise.available():
		return
	voyage_helm._end_preview()
	watch.go_to(WfDepartureWatch.FOLLOW)
	WfSession.flight_held = true
	practice = (exercise if exercise != null else WfCoolingExercise.new()).setup(self)
	add_child(practice)
	_show_flight(practice.flown())

func end_practice() -> void:
	if WfAssignments.at_the_helm():
		WfInput.touch.open_assignments()
		return
	practice.close()
	practice.queue_free()
	practice = null
	WfSession.flight_held = false
	_show_flight(WfSession.flight)
	say("Practice over. Your own flight is as you left it.")

func _map_has_a_place() -> bool:
	return practice == null or practice.shows_the_map()

func practice_flight_changed() -> void:
	_show_flight(practice.flown())

func _show_flight(shown: WfFlightModel) -> void:
	model = shown
	front_layers.move_to(1.0 if _front_layers_are_out() else 0.0)
	solar.model = shown
	map.follow(shown)
	map.visible = not view_clear and _map_has_a_place()
	voyage_helm.fly(shown as WfVoyage)
	message_t = 0.0
	solar.refresh()
	aim_at_goal()
	view.film()
	view.cut()
	_layout()

func _in_mars_orbit() -> bool:
	return voyage_helm == null and model.mode == "ORBIT" and model.dist_to("MARS") < 1e9

## The arrival is a moment to see: time runs normally again and the view turns to the planet.
func _arrive() -> void:
	arrived = true
	model.warp_i = 0
	_stand(0)
	solar.refresh()
	aim_at_goal()
	say("You have reached Mars. The flight took %d days and %.0f t of propellant. Press %s to look from outside." % [
		roundi(model.met / 86400.0), model.propellant_kg() / 1000.0, _key("helm.outside")], ARRIVAL_SHOWN_S)

func hud_text() -> String:
	if test != null:
		var r := test.record()
		return "DISTANCE TEST · %s\nSun %s · sector cell %s\nTest marker 400 m ahead: error %.3f mm, frame jump %.3f mm\nNaive float32 frame would be off by %s\nF6 / Menu > Distance test: next place" % [
			test.label, WfSolarView.dist_text(r["sun_m"]), str(r["cell"]), float(r["max_err_m"]) * 1000.0, float(r["max_jump_m"]) * 1000.0,
			("%.1f m" % float(r["naive_err_m"])) if float(r["naive_err_m"]) >= 0.1 else ("%.1f mm" % (float(r["naive_err_m"]) * 1000.0))]
	var warp_note := clock_reached.note(model.warp())
	if practice != null:
		return practice.readings()
	if voyage_helm != null:
		return voyage_helm.readings(warp_note)
	var smp := model.sample()
	var v: Array = smp["v"]
	var sp := sqrt(float(v[0]) * float(v[0]) + float(v[1]) * float(v[1]) + float(v[2]) * float(v[2]))
	var on := model.off_nominal()
	var lines := [
		"%s · T+%s" % [model.phase_name(), WfFlightModel.met_text(model.met)],
		"Time warp %s×%s · %s" % [WfFlightModel._num(model.warp()), warp_note,
			"following the flight plan" if model.mode == "PLAN" else ("guidance steers to Mars" if model.mode == "GUIDE" else "engines off")],
		"Throttle %d %% · course %+.0f° / %+.0f° · engine %s" % [roundi(model.throttle * 100.0), model.yaw_deg, model.pitch_deg,
			"%d %%" % roundi(model.last_thrust * 100.0) if model.thrusting() else "off"],
		"Speed %.1f km/s around the Sun" % (sp / 1000.0),
		"Mars %s · Earth %s" % [WfSolarView.dist_text(model.dist_to("MARS")), WfSolarView.dist_text(model.dist_to("EARTH"))],
		"Propellant used %.1f t" % (model.propellant_kg() / 1000.0),
	]
	if model.deviated:
		lines.append("Off the planned path by %s, %.1f m/s" % [WfSolarView.dist_text(on[0]) if on[0] >= 1e6 else "%.1f km" % (on[0] / 1000.0), on[1]])
	return "\n".join(lines)

func _unhandled_input(e: InputEvent) -> void:
	if model == null or not model.ok:
		return
	if e is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):   # as EVA Operations: right drag turns the view
		WfInput.add_look((e as InputEventMouseMotion).relative * 0.005)
		return
	if e is InputEventMouseButton and e.pressed and (e as InputEventMouseButton).button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		if watch.watching():
			voyage_helm.act("helm.camera")
			return
		take_the_view()
		_stand(clampi(cam_i + (1 if (e as InputEventMouseButton).button_index == MOUSE_BUTTON_WHEEL_DOWN else -1), 0, CAM_DIST.size() - 1))
		return
	if not WfInput.pressed(e):
		return
	var action: String = WfInput.action_of(e, ["helm"])
	if action == "helm.ship_map" and not (voyage_helm != null and voyage_helm.menu_open()):
		toggle_ship_map()
		get_viewport().set_input_as_handled()
		return
	if ship_map.visible:
		return
	if WfAssignments.takes(action):
		get_viewport().set_input_as_handled()
		return
	if practice != null and practice.act(action):
		get_viewport().set_input_as_handled()
		return
	if voyage_helm != null and voyage_helm.act(action):
		get_viewport().set_input_as_handled()
		return
	match action:
		"helm.throttle_up": _cmd("throttle", model.throttle + 0.1)
		"helm.throttle_down": _cmd("throttle", model.throttle - 0.1)
		"helm.yaw_left": _cmd("yaw", 1.0)
		"helm.yaw_right": _cmd("yaw", -1.0)
		"helm.pitch_up": _cmd("pitch", 1.0)
		"helm.pitch_down": _cmd("pitch", -1.0)
		"helm.warp_up": _cmd("warp", model.warp_i + 1)
		"helm.warp_down": _cmd("warp", model.warp_i - 1)
		"helm.guide": _cmd("plan" if model.mode == "GUIDE" else "guide")
		"helm.camera": next_camera()
		"helm.map":
			map.visible = not map.visible
			_layout()
		"helm.clear": clear_view(not view_clear)
		"helm.test": next_test()
		"helm.reset":
			model.reset()
			arrived = false
			test = null
			say("New flight: back in the Earth parking orbit at the epoch.")
		"helm.outside": go("exterior")
		"helm.inside": go("interior")
		_: return
	get_viewport().set_input_as_handled()

## An upright phone's top row has no room for every button, so the one that clears the view joins the thumb's.
func held_upright() -> bool:
	var screen := get_viewport().get_visible_rect().size
	return screen.y > screen.x

func clear_view(clear: bool) -> void:
	view_clear = clear
	hud.visible = not clear
	map.visible = not clear and _map_has_a_place()
	_layout()

const BODY_OFF_CENTRE_MAX := deg_to_rad(24.0)
const ZOOM_FOLLOWS_S := 0.25

func _stand(i: int) -> void:
	cam_i = i
	_wanted_distance_m = CAM_DIST[i]

func wanted_distance_m() -> float:
	return _wanted_distance_m

func stand_at(distance_m: float) -> void:
	_wanted_distance_m = distance_m

## The visitor's hand on the view: it goes on from where the film stands.
func take_the_view() -> void:
	if view.filming:
		var from := view.away()
		pitch = asin(clampf(from.y, -1.0, 1.0))
		yaw = atan2(from.z, from.x)
		hand_distance_m = view.distance_m()
		_wanted_distance_m = hand_distance_m
		cam_i = 0
		while cam_i < CAM_DIST.size() - 1 and CAM_DIST[cam_i + 1] <= hand_distance_m:
			cam_i += 1
	view.give_to_visitor()

## Each press looks past the ship toward where it goes, from farther off; on a voyage the film comes after the farthest.
func next_camera() -> void:
	if voyage_helm != null and not view.filming and cam_i == CAM_DIST.size() - 1:
		view.film()
		say("The camera follows the flight.")
		return
	var from_film := view.filming
	view.keep_with_visitor()
	view.ease_by_hand()
	_stand(0 if from_film else (cam_i + 1) % CAM_DIST.size())
	aim_at_goal()

func aim_at_goal() -> void:
	if voyage_helm != null:
		aim_toward(voyage_helm.goal_direction())
	elif solar.shown.has("MARS"):
		aim_toward(solar.shown["MARS"]["dir"])

func look_at_bow() -> void:
	view.keep_with_visitor()
	pitch = 0.0
	yaw = PI
	view.cut()

func show_ship(there: bool) -> void:
	if ship != null:
		ship.visible = there
	engine_glow.visible = there

## Put the camera on the far side of the ship from a place in the sky, so it stands beyond the ship and to its right, clear of the readings.
func aim_toward(d: Vector3) -> void:
	var v := away_from(d)
	pitch = asin(clampf(v.y, -1.0, 1.0))
	yaw = atan2(v.z, v.x)

func away_from(d: Vector3) -> Vector3:
	var vs := get_viewport().get_visible_rect().size
	var upright := vs.y > vs.x
	var half_view := deg_to_rad(cam.fov * 0.5) if upright else atan(tan(deg_to_rad(cam.fov * 0.5)) * vs.x / vs.y)
	var off_centre := minf(BODY_OFF_CENTRE_MAX, half_view * (0.3 if upright else 0.55))
	var side := d.cross(Vector3.UP)
	side = side.normalized() if side.length() > 0.1 else Vector3.FORWARD
	var beside := (side * (0.25 if upright else 1.0) + Vector3.UP * (1.0 if upright else 0.1))
	beside = (beside - d * beside.dot(d)).normalized()
	return -d * cos(off_centre) + beside * sin(off_centre)

func _cmd(what: String, value = null) -> void:
	var line := model.command_helm(what, value)
	if line != "":
		if what in ["throttle", "yaw", "pitch"] and model.mode == "PLAN" and not model.thrusting():
			line += " (acts in the next burn)"
		elif what in ["throttle", "yaw", "pitch"] and model.mode == "GUIDE":
			line += " (guidance flies the burns; Plan hands them back)"
		say(line)

func go(to: String) -> void:
	if to == "exterior" and WfSession.eva_hold() != "":
		say(WfSession.eva_hold())
		return
	WfSession.switch(to)

## The distance test: Jupiter, 40 AU, 324 AU, 4.24 ly, then back to the flight.
func next_test() -> void:
	if test != null:
		tests_done.append(test.record())
	test_i += 1
	if test_i >= WfDistanceTest.CASES.size():
		test_i = -1
		test = null
		map.visible = true
		_layout()
		say("Distance test done: back to the flight.")
		return
	test = WfDistanceTest.create(WfDistanceTest.CASES[test_i][0], model)
	map.visible = false
	_layout()
	var v := Vector3(-0.55, 0.3, 0.78).normalized()                  # from behind and above the stern: the marker beyond the bow
	pitch = asin(v.y)
	yaw = atan2(v.z, v.x)
	_stand(1)
	say("Distance test: %s. The ship is the origin; the yellow marker holds 400 m ahead." % test.label)

func touch_state() -> Dictionary:
	if model == null or not model.ok:
		return {}
	if ship_map != null and ship_map.visible:
		return {"move": "", "look": false, "actions": [], "close": ["helm.ship_map", "Close"], "probe": touch_probe, "panels": ship_map.touch_panels()}
	if view_clear:
		return {"move": "", "look": true, "actions": [], "close": ["helm.clear", "Show all"], "probe": touch_probe, "panels": []}
	if practice != null:
		return practice.touch_state().merged({"probe": touch_probe})
	if voyage_helm != null:
		return voyage_helm.touch_state().merged({"probe": touch_probe})
	var acts := [["helm.warp_up", "Warp +", "primary"], ["helm.warp_down", "Warp −", "nav"],
		["helm.throttle_up", "Thr +", "game"], ["helm.throttle_down", "Thr −", "game"],
		["helm.yaw_right", "Right", "game"], ["helm.yaw_left", "Left", "game"],
		["helm.guide", "Plan" if model.mode == "GUIDE" else "Guide", "game"]]
	var menu := [["helm.camera", "Camera"], ["helm.clear", "Clear view"], ["helm.outside", "Outside"], ["helm.inside", "Inside"], ["helm.map", "Map"], ["helm.pitch_up", "Course up"], ["helm.pitch_down", "Course down"],
		["helm.test", "Distance test" if test == null else "Next distance"], ["helm.reset", "New flight"]]
	return {"move": "", "look": true, "actions": acts, "menu": menu, "probe": touch_probe, "panels": [hud, note, corner_map]}

func touch_probe() -> Dictionary:
	return {"scene": "helm", "met": model.met, "warp": model.warp(), "mode": model.mode, "test": test.name if test != null else "", "clear": view_clear, "practice": practice.beat if practice != null else "", "chart": voyage_helm != null and voyage_helm.desk.visible, "next": voyage_helm.next_button() if voyage_helm != null else [], "pace": voyage_helm.stages.pace_slider_area() if voyage_helm != null else [],
		"fps": snappedf(fps, 0.1)}

## Review stills (-- --shots=<dir>, needs a rendering display): the parking orbit, burn 1, the coast with the map, the Mars orbit and
## the distance test at 4.24 ly.
func _shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var plan := model.plan
	for st in [["1_parking", 3600.0, 1], ["2_burn_1", float(plan["t_ign"]) + 7200.0, 0], ["3_coast", 400000.0, 1],
			["4_braking", float(plan["t_arr"]) - 30000.0, 2], ["5_mars_orbit", float(plan["t_arr"]) + 7200.0, 0]]:
		model.advance_to(st[1])
		model.met = st[1]
		_stand(st[2])
		solar.refresh()
		aim_at_goal()
		for i in 20:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(dir.path_join("helm_%s.png" % st[0]))
	test_i = WfDistanceTest.CASES.size() - 2
	next_test()
	for i in 40:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir.path_join("helm_6_distance_alpha.png"))
	get_tree().quit()
