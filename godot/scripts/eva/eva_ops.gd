class_name WfEvaOps
extends Node3D
## EVA Operations (EVA-OPS-001, docs/EVA_OPERATIONS.md): the suited astronaut and the companion drone outside Wayfarer, both live in one
## fixed-step simulation. SIMULATION_ONLY / TRAINING: FLIGHT_EVA is HOLD in the canon (45 O-07), so "operational" here means the
## operational rules are enforced, never that an EVA is cleared. Godot holds no EVA facts: masses, gas, nozzles, allocation, the Brow, the
## holds and the hazards come from the package (WfEvaPkg, data/simulations/wf_eva_ops.json); the ship frame and its modes from the rig.
##
## Switching control changes only which body reads the stick: the other keeps its position, attitude, velocities, gas and equipment and
## goes on under physics and whatever control it was explicitly given (assisted holds, a drone mode).

const LAYER_BODY := 2
const SUIT_VARIANT := "instructor"

const SHADOWS_SEEN_TO_M := 45.0
const ARMOUR_STILL_WARM := 0.5        # the engines' armour some time after the last burn (display)

var pkg: Dictionary
var rig: Dictionary
var world: WfEvaWorld
var field: WfFrameField
var suit: WfEvaBody
var drone: WfEvaBody
var suit_ctl: WfEvaControl
var drone_ctl: WfEvaControl
var dops: WfDroneOps
var scenario: WfEvaScenario
var hud: WfEvaHud
var cam: Camera3D
var ship: Node3D
var a_suit: WfAllocator
var a_free: WfAllocator
var a_near: WfAllocator
var a_docked: WfAllocator
var reserve: WfN2Tank
var drone_gas: WfN2Tank
var cartridges: Array = []          # every WfCartridge that has left the rack
var cartridge_seated: WfCartridge = null
var suit_vis: Node3D
var drone_vis: Node3D
var active := "suit"
var docked := false                 # start_free() captures the drone onto the suit (feeds, mass, inertia)
var docked_by_flight := false       # the drone flew back onto the suit itself, no restart put it there
var training := true
var frame_mode := "DRIFT"
var cam_mode := {"suit": 0, "drone": 0}
var cam_yaw := 0.0
var cam_pitch := -0.25
var cam_dist := 4.5
var rail_reminder_s := 0.0
var shows_vertical_buttons := false
var messages: Array = []
var hold_id := ""
var checkpoint := {}
var rescues := 0
var rescue_failures := 0
var hazard_now := {"suit": {}, "drone": {}}
var check                            # WfEvaCheck while a headless check runs
var t_sim := 0.0
var com_suit := Vector3.ZERO         # suit body origin in the suit frame (the suit's mass centre)
var pair_off := Vector3.ZERO         # pair mass centre from the suit mass centre (suit frame), docked
var dock_local := Transform3D.IDENTITY
var drone_com := Vector3.ZERO
var faults := 0
var walk_speed := 0.6
var stowed_cartridges := 0
var vented_kg := 0.0
var start_kind := "TOUR"
var suit_rig: WfCharacterRig = null
var suit_model_ok := false
var _boot_events_seen := 0
var _oneshot := ""
var backpack: WfEvaBackpack
var drone_parked := false            # the drone waits at the station while the backpack is worn
var rings := {}                      # rotor id -> {node, axis, rad_per_s}: the habitat rings turn with the session clock
var tour: WfExteriorTour
var engine_glow: WfEngineGlow
var pointer: WfFlightPointer
var thing_marks: WfThingMarks
var rail: WfRailGrip
var airlock: WfAirlockPassage
var ring_exit: WfRingExit
var arrival := WfViewCarry.new()
var opening: WfOpeningPicture
var drone_station: WfDroneStation
var refill_drone: WfRefillDrone
var stick_out := 0.0                  # how far the visitor holds a stick or key now, 0 to 1
var easy: WfEasyFlight
var transport: WfTransportDrone
var stick_view: WfStickView
var stick_picture: WfSmoothStickView
var smooth := WfSmoothSpacewalk.new(self)
var eye: WfEvaEye
var coach := WfFlightCoach.new()
var suit_solid: CollisionShape3D
var feel: WfContactFeel
var hand_reach: WfHandReach = null
var drone_sockets := {}
var ship_map: WfShipMap
var flight_goal := WfFlightGoal.new(self)
var way_in := WfWayIn.new(self)
var solar: WfSolarView = null                  # WF-9 (#93): the solar system around the ship from the session's flight

func _ready() -> void:
	pkg = WfEvaPkg.load_package()
	if pkg.is_empty():
		var l := Label.new()
		l.text = "EVA Operations: no package (data/simulations/wf_eva_ops.json). Run python3 src/wayfarer/eva_ops.py, then runtime-export."
		var cl := CanvasLayer.new()
		cl.add_child(l)
		add_child(cl)
		return
	rig = _json(["res://generated/wf_sim_rig.json", ProjectSettings.globalize_path("res://").path_join("../data/simulations/wf_sim_rig.json")])
	field = WfFrameField.new(rig["dynamics"], "SHIP", "EVA")
	_environment()
	_shadows_near_the_astronaut()
	_ship()
	solar = WfSolarView.new()                       # WF-9 (#93): the Sun, Earth, Mars and Jupiter where the flight has the ship now
	solar.with_light = false                        # EVA keeps its own lighting (its training presets set the scene)
	solar.model = WfSession.flight
	add_child(solar)
	if solar.names != null:
		solar.names.hidden_toward = _ship_stands_before
	world = WfEvaWorld.new()
	world.show_surfaces = ship == null
	world.name = "EvaWorld"
	add_child(world)
	world.build(pkg)
	engine_glow = WfEngineGlow.new(pkg.get("engines", {}))
	engine_glow.set_heat(ARMOUR_STILL_WARM)
	add_child(engine_glow)
	walk_speed = float(pkg["rules"]["walk_speed_m_s"])
	_bodies()
	backpack = WfEvaBackpack.new(self)
	rail = WfRailGrip.new(self)
	airlock = WfAirlockPassage.new(self)
	ring_exit = WfRingExit.new(self)
	drone_station = WfDroneStation.new(self)
	easy = WfEasyFlight.new(self)
	transport = WfTransportDrone.new(self)
	stick_view = WfStickView.new(easy.spec)
	stick_picture = WfSmoothStickView.new(stick_view)
	eye = WfEvaEye.new(self)
	for body: WfEvaBody in [suit, drone]:
		smooth.picture_of(body).add_child(WfBodyJets.new(body))
	add_child(WfDriftFrost.new(self))
	feel = WfContactFeel.new(self)
	cam = Camera3D.new()
	cam.near = 0.05
	cam.far = 4000.0
	cam.fov = 70.0
	add_child(cam)
	cam.current = true
	hud = WfEvaHud.new()
	add_child(hud)
	hud.setup(self)
	scenario = WfEvaScenario.new(self)
	_guidance()
	refill_drone = WfRefillDrone.new(self)
	WfInput.context = "evaops"
	WfInput.touch_provider = touch_state          # MOB-002: sticks and contextual buttons on a touch device (wf_touch.gd)
	tree_exiting.connect(func(): WfInput.touch_provider = Callable(); WfInput.release_touch())
	_begin()
	WfWebPage.scene("exterior")
	WfSession.keeping.connect(_keep_in_session)
	WfSession.engine_waits.connect(_engine_waits)
	WfSession.enter("exterior", ship, _place_of_the_active_body)
	if not WfSession.arrived_from.is_empty():
		say(WfSession.arrival_line())
	WfInspection.on_exterior(self)                   # WF-7 (#91): the inspection task carried out of the walk
	WfDroneRecovery.on_exterior(self)
	WfInput.begin("exterior")                        # CTRL-001: asks only what Explore Exterior still needs (turn, boots; moves are shared)
	print("WF_EVA_OPS ready")
	if "--check-eva-ops" in OS.get_cmdline_user_args():
		check = WfEvaCheck.new()
		check.run(self)
	elif "--check-ring-exit" in OS.get_cmdline_user_args():
		var ring_exit_check := WfRingExitCheck.new()
		add_child(ring_exit_check)
		ring_exit_check.run(self)
	elif "--first-flight" in OS.get_cmdline_user_args() or WfWebPage.start_variant() == "first_flight":
		scenario.start()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			_shots(a.substr(8))
		elif a.begins_with("--stop-stills="):
			_stop_stills(a.substr(14))

## Review stills (-- --shots=<dir>, needs a rendering display): the five camera modes at the hatch, then the drone undocked.
func _shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	if start_kind == "WALKWAY":
		# LOCO-002 the Explore Exterior start: standing on the boots, walking (W through the input layer), then released and drifting
		active = "suit"
		cam_mode["suit"] = 0
		for step in [["mag_1_stand", 60, ""], ["mag_2_walk", 300, "fwd"], ["mag_3_release", 150, "release"]]:
			if step[2] == "fwd":
				Input.action_press("evaops.fwd")
			elif step[2] == "release":
				Input.action_release("evaops.fwd")
				push_off()                  # Space with the boots attached: both release and the legs push off along the plate normal
			for i in step[1]:
				await get_tree().physics_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(dir.path_join(step[0] + ".png"))
			print("WF_EVA_OPS_SHOT ", step[0], " ", suit_rig.current if suit_model_ok else "(no model)")
		start_walkway(false)
		for i in 30:
			await get_tree().physics_frame
	var plan := [["suit", 0, "astronaut_third_person"], ["suit", 1, "astronaut_helmet"], ["undock", 0, ""], ["drone", 0, "drone_chase"],
		["drone", 1, "drone_sensor"], ["drone", 2, "drone_stabilized"], ["suit", 0, "astronaut_and_drone"]]
	for p in plan:
		if p[0] == "undock":
			undock()
			for i in 180:
				await get_tree().physics_frame
			continue
		active = p[0]
		cam_mode[active] = p[1]
		for i in 20:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(dir.path_join(p[2] + ".png"))
		print("WF_EVA_OPS_SHOT ", p[2])
	get_tree().quit()

## The view at every stop of the flight round the ship as a still picture without readings (-- --stop-stills=<dir>, needs a rendering display).
func _stop_stills(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	hud.shown = false
	pointer.visible = false
	suit.visible = false
	drone.visible = false
	let_go_for_flight()
	set_physics_process(false)
	solar.with_labels = false
	opening.skip()
	for i in tour.checkpoints.size():
		tour.stand_at(i)
		framed = 1.0
		cam_yaw = 0.0
		cam_pitch = 0.0
		cam_dist = FRAMING_DISTANCE_M
		for f in 3:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(dir.path_join("stop_%02d_%s.png" % [i + 1, str(tour.checkpoints[i]["id"]).to_lower()]))
		print("WF_EVA_OPS_STILL ", tour.checkpoints[i]["id"])
	get_tree().quit()

func _engine_waits() -> void:
	say("The ship would fire its main engine now. It waits until you are back inside: a burn would leave you behind.")

func _place_of_the_active_body():
	if not is_instance_valid(suit) or not suit.is_inside_tree():
		return null
	return suit.global_position if active == "suit" else drone.global_position

func _begin() -> void:
	start_kind = requested_start()
	airlock.stand_the_suit_room_outside()
	start_free(false)
	if start_kind == "WALKWAY":
		start_walkway(false)
	elif start_kind == "TOUR":
		start_tour()
		if WfVisitPlaceOutside.goes_on():
			WfVisitPlaceOutside.take_up(self, WfSession.spacewalk["at"])
			_look_toward_the_first_waypoint()
		else:
			tour.wait_before_the_hatch()
			opening.begin()
	elif start_kind == WfRingExit.START:
		if WfRingExit.came_through_the_roof():
			ring_exit.come_out(WfSession.ring_exit["outside"])
			if WfSession.views.just_left == "interior":
				arrival.take_over()
		else:
			ring_exit.start()
	elif start_kind == WfAirlockPassage.START:
		airlock.start(WfSession.airlock.get("outside", {}))
		if WfSession.views.just_left == "interior":
			arrival.take_over()
	else:
		_view_from_outside_the_hatch()
		scenario.offer_first_goal()

func resume() -> void:
	WfKeptViews.shadow_map(WfKeptViews.OUTDOOR_SHADOW_PX)
	_begin()
	cam.make_current()
	WfInput.context = "evaops"
	WfInput.touch_provider = touch_state
	WfWebPage.scene("exterior")
	WfSession.enter("exterior", ship, _place_of_the_active_body)
	say(WfSession.arrival_line())
	WfInspection.on_exterior(self)
	WfInput.begin("exterior")
	print("WF_EVA_OPS ready")

func _json(paths: Array) -> Dictionary:
	for p in paths:
		if WfSharedJson.exists(p):
			var d = WfSharedJson.read(p)
			if d is Dictionary:
				return d
	return {}

func _shadows_near_the_astronaut() -> void:
	var lights := find_children("*", "DirectionalLight3D", true, false)
	lights.sort_custom(func(a, b): return a.light_energy > b.light_energy)
	if lights.is_empty():
		return
	var sun := lights[0] as DirectionalLight3D
	WfKeptViews.shadow_map(WfKeptViews.OUTDOOR_SHADOW_PX)
	tree_exiting.connect(WfKeptViews.shadow_map.bind(WfKeptViews.INDOOR_SHADOW_PX))
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = SHADOWS_SEEN_TO_M
	sun.directional_shadow_fade_start = 0.7
	sun.shadow_normal_bias = 1.0

func _environment() -> void:
	var hero := _light_on_the_hatch_side(WfHeroLook.record())
	var we := WorldEnvironment.new()
	we.environment = WfHeroLook.environment(hero)
	add_child(we)
	add_child(WfHeroLook.key_light(hero))
	add_child(WfHeroLook.fill_light(hero))

const PORT_SIDE_FILL := 5.0           # the rings and the radiators are seen from the side the sun leaves dark

## The hero look lights the port side; the hatch, where every spacewalk begins, lies to starboard between two tanks.
func _light_on_the_hatch_side(hero: Dictionary) -> Dictionary:
	var mirrored := hero.duplicate()
	for direction in ["sun_runtime", "fill_runtime"]:
		if hero.has(direction):
			mirrored[direction] = [hero[direction][0], hero[direction][1], -hero[direction][2]]
	mirrored["fill_energy"] = float(hero.get("fill_energy", 0.0)) * PORT_SIDE_FILL
	return mirrored

func _ship() -> void:
	for p in ["res://generated/wayfarer_docked.glb"]:
		if ResourceLoader.exists(p):
			ship = WfSession.views.ship_for(self, WfSession.ship_scene())
			var man := WfSession.manifest()
			if not man.is_empty():
				WfSession.views.dress(ship, man)
				_turning_rings(man)
			return

## The rings and their crew tubes turn about the ship's axis exactly as in the walk (manifest mechanisms, the session clock).
func _turning_rings(man: Dictionary) -> void:
	if _found_turning(man.get("induction", {}).get("mechanisms", {}).get("rotors", {})):
		return
	var by_name := {}
	for node in ship.find_children("*", "Node3D", true, false):
		by_name[str(node.name)] = node
	var rotors: Dictionary = man.get("induction", {}).get("mechanisms", {}).get("rotors", {})
	for id in rotors:
		var pivot := Node3D.new()
		pivot.name = id
		pivot.position = WfEvaPkg.v(rotors[id]["pivot_runtime_m"])
		ship.add_child(pivot)
		rings[id] = {"node": pivot, "axis": WfEvaPkg.v(rotors[id]["axis_runtime"]).normalized(), "rad_per_s": float(rotors[id].get("rad_per_s", 0.0))}
	for record in man["nodes"]:
		if rings.has(record.get("frame", "")) and by_name.has(record["node"]):
			by_name[record["node"]].reparent(rings[record["frame"]]["node"], true)

func _found_turning(rotors: Dictionary) -> bool:
	for id in rotors:
		var pivot := ship.get_node_or_null(NodePath(str(id).validate_node_name())) as Node3D
		if pivot == null:
			return false
		rings[id] = {"node": pivot, "axis": WfEvaPkg.v(rotors[id]["axis_runtime"]).normalized(), "rad_per_s": float(rotors[id].get("rad_per_s", 0.0))}
	return true

func _turn_rings() -> void:
	for id in rings:
		var angle := fposmod(rings[id]["rad_per_s"] * WfSession.drawn_clock_s(), TAU)
		rings[id]["node"].basis = Basis(rings[id]["axis"], angle)
		WfShipSkin.turn(id, angle * rings[id]["axis"].x)

func _guidance() -> void:
	tour = WfExteriorTour.new(self)
	tree_exiting.connect(tour.release_time)
	var layer := CanvasLayer.new()
	layer.layer = 0                                 # behind the HUD
	add_child(layer)
	pointer = WfFlightPointer.new()
	pointer.host = self
	pointer.camera = cam
	layer.add_child(pointer)
	thing_marks = WfThingMarks.over(layer, WfThingsOutside.new(self), cam, marks_obstacles)
	opening = WfOpeningPicture.new(self)
	layer.add_child(opening)

## Where the next stop's mark and its words may not stand.
func pointer_obstacles() -> Array:
	return WfInput.touch.occupied() if WfInput.compact() else hud.covers()

func marks_obstacles() -> Array:
	return hud.panels().filter(func(panel): return panel.is_visible_in_tree()).map(func(panel): return panel.get_global_rect()) + [pointer.text_box] \
		+ (WfInput.touch.occupied() if WfInput.touch != null else [])

## The suit and drone visuals: the exported canonical GLBs when the package carries them, else labelled proxies of the same size.
func _visual(paths: Array) -> Node3D:
	for p in paths:
		if ResourceLoader.exists(p):
			var r = load(p)
			if r is PackedScene:
				return r.instantiate()
		var abs_p := ProjectSettings.globalize_path(p)
		if FileAccess.file_exists(abs_p):
			var doc := GLTFDocument.new()
			var st := GLTFState.new()
			if doc.append_from_file(abs_p, st) == OK:
				return doc.generate_scene(st)
	return null

func _bodies() -> void:
	var ve := float(pkg["gas"]["ve_m_s"])
	var sp: Dictionary = pkg["suit"]
	var dp: Dictionary = pkg["drone"]
	var al: Dictionary = pkg["allocation"]
	reserve = WfN2Tank.new("SUIT_RESERVE", "Suit N2 reserve", float(sp["reserve"]["n2_kg"]), float(sp["reserve"]["usable_kg"]), float(sp["reserve"]["feed_pa"]))
	drone_gas = WfN2Tank.new("DRONE_N2", "Drone N2 vessels", float(dp["vessels"]["n2_kg"]), float(dp["vessels"]["usable_kg"]), float(dp["vessels"]["feed_pa"]))
	a_suit = WfAllocator.new("suit_reserve", al["suit_reserve"], sp["nozzles"])
	a_free = WfAllocator.new("drone_free", al["drone_free"], dp["nozzles"])
	a_near = WfAllocator.new("drone_near_suit", al["drone_near_suit"], dp["nozzles"])
	a_docked = WfAllocator.new("docked", al["docked"], al["docked"]["nozzle_layout"])
	com_suit = WfEvaPkg.v(sp["com_suit_frame"])
	pair_off = WfEvaPkg.v(al["docked"]["pair_com_from_suit_com"])
	drone_com = WfEvaPkg.v(dp["com_local"])
	var B: Array = pkg["dock"]["basis_columns"]
	dock_local = Transform3D(Basis(WfEvaPkg.v(B[0]), WfEvaPkg.v(B[1]), WfEvaPkg.v(B[2])), WfEvaPkg.v(pkg["dock"]["origin"]))
	# ---- suit
	suit = WfEvaBody.new()
	suit.name = "Astronaut"
	suit.field = field
	suit.setup_eva("suit", float(sp["dry_kg"]), WfEvaPkg.v(sp["inertia_kg_m2"]), ve)
	suit.onboard = [reserve]
	suit.feeds = [reserve]
	suit.alloc = a_suit
	suit.walk_friction = float(pkg["rules"]["walk_friction"])
	suit.support_cos = float(pkg["rules"]["surface_normal_min"])
	suit.tether_len = float(pkg["rules"]["tether_length_m"])
	suit.collision_layer = LAYER_BODY
	suit.collision_mask = WfEvaWorld.LAYER_WORLD | LAYER_BODY
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.32
	cap.height = 1.84
	cs.shape = cap
	cs.position = Vector3(0, 0.92, 0.06) - com_suit
	suit.add_child(cs)
	suit_solid = cs
	var sv := Node3D.new()
	sv.name = "SuitVisual"
	sv.position = -com_suit
	smooth.picture_of(suit).add_child(sv)
	suit_vis = sv
	# LOCO-002: the Y155 suit model and its clips (WfCharacterRig strips root motion; the body's physics moves it). A missing suit is shown
	# as the labelled proxy and reported to the page (wayfarerEva.model false), never silently.
	var meta := _json(["res://generated/characters/eva_characters.json"])
	suit_rig = WfCharacterRig.new()
	suit_rig.name = "SuitRig"
	suit_model_ok = suit_rig.setup("res://generated/characters/eva_%s.glb" % SUIT_VARIANT, meta.get("variants", {}).get(SUIT_VARIANT, {}))
	if suit_model_ok:
		WfSuitSurface.prepare(suit_rig)
		sv.add_child(suit_rig)
		suit_rig.play("eva_mag_stand" if suit_rig.has("eva_mag_stand") else "eva_float", 1.0, 0.0)
	else:
		push_warning("LOCO-002: the Y155 suit model is missing from this package (%s)" % suit_rig.missing)
		_proxy_suit(sv)
		var tag := Label3D.new()
		tag.text = "SUIT MODEL MISSING (proxy shown)\n%s" % suit_rig.missing
		tag.font_size = 28
		tag.pixel_size = 0.002
		tag.position = Vector3(0, 2.1, 0)
		tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		tag.modulate = Color(1.0, 0.35, 0.25)
		sv.add_child(tag)
	add_child(suit)
	if pkg.has("mag_boots"):
		suit.boots = WfMagBoots.new(pkg["mag_boots"], world, [Vector3.ZERO, Vector3.ZERO], Vector3.ZERO)
		_boot_points()
	suit_ctl = WfEvaControl.new(suit, pkg["assist"], 0.2)
	# ---- drone
	drone = WfEvaBody.new()
	drone.name = "Drone"
	drone.field = field
	drone.setup_eva("drone", float(dp["dry_kg"]), WfEvaPkg.v(dp["inertia_kg_m2"]), ve)
	drone.onboard = [drone_gas]
	drone.feeds = [drone_gas]
	drone.alloc = a_free
	drone.collision_layer = LAYER_BODY
	drone.collision_mask = WfEvaWorld.LAYER_WORLD
	var dc := CollisionShape3D.new()
	var bx := BoxShape3D.new()
	bx.size = Vector3(0.47, 0.20, 0.55)
	dc.shape = bx
	dc.position = Vector3(0, 0.055, 0) - drone_com
	drone.add_child(dc)
	var dv := Node3D.new()
	dv.name = "DroneVisual"
	dv.position = -drone_com
	smooth.picture_of(drone).add_child(dv)
	drone_vis = dv
	var gd := _visual(["res://generated/characters/eva_drone.glb"])
	if gd != null:
		# the exported drone sits docked in the suit frame (export/eva_gltf.py keeps the system scene's placement): undo that pose so
		# the model lies in the drone's own LOCAL frame (otherwise the dock transform is applied twice and the drone floats beside the suit)
		gd.transform = dock_local.affine_inverse()
		dv.add_child(gd)
		_drone_details(gd, dv)
	else:
		_proxy_drone(dv)
	add_child(drone)
	drone.add_collision_exception_with(suit)        # the dock channel is not in the capsule: the approach is checked by the autopilot limits
	suit.add_collision_exception_with(drone)
	drone_ctl = WfEvaControl.new(drone, pkg["assist"], WfRefillDrone.OWN_TURN_RATE_RAD_S)
	dops = WfDroneOps.new(self, drone_ctl)

const DRONE_FAR_FROM_M := 8.0
const DRONE_CAMERAS := {"INSPECTION": 70.0, "DOCK": 90.0, "WRIST": 60.0}      # sockets of the drone model and their fields of view (deg)

func _drone_details(model: Node3D, parent: Node3D) -> void:
	for id in DRONE_CAMERAS:
		drone_sockets[id] = model.find_child("SOCKET_CAM_" + id, true, false)
	drone_arms = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if drone_arms != null and drone_arms.has_animation(ARM_POSES):
		drone_arms.play(ARM_POSES)
		drone_arms.speed_scale = 0.0
	else:
		drone_arms = null
	var far := _visual(["res://generated/characters/eva_drone_far.glb"])
	if far == null:
		return
	parent.add_child(far)
	drone_near = model
	drone_far = far
	far.visible = false

const ARM_POSES := "DRONE_ARM_POSES"
const ARMS_OUT_AT_S := 10.0 / 24.0
var drone_arms: AnimationPlayer = null
var drone_near: Node3D = null
var drone_far: Node3D = null

func _show_the_drone() -> void:
	if drone_far != null:
		var seen_from: float = cam.global_position.distance_to(drone_vis.global_position)
		drone_far.visible = seen_from > DRONE_FAR_FROM_M
		drone_near.visible = not drone_far.visible
	if drone_arms != null and absf(drone_arms.current_animation_position - dops.arms_t * ARMS_OUT_AT_S) > 1e-4:
		drone_arms.seek(dops.arms_t * ARMS_OUT_AT_S, true)

func _play_first(n: Node, names: Array) -> void:
	var ap := n.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if ap == null:
		return
	for nm in names:
		if ap.has_animation(nm):
			ap.play(nm)
			return

## The soles in the suit body's frame (its origin is the mass centre, of the pair when docked): the suit frame's origin is the sole plane.
func _boot_points() -> void:
	if suit.boots == null:
		return
	var sole := -body_offset()
	var h := float(pkg["mag_boots"]["foot_half_spacing_m"])
	suit.boots.sole_local = sole
	suit.boots.feet_local = [sole + Vector3(h, 0, 0), sole + Vector3(-h, 0, 0)]

## LOCO-002: the suit's clip follows its physics state: on the walkway the magnetic stand / walk (at the floor speed / the clip's speed),
## the attach and release clips once at each boot event, the burn presets' surface walk, and the neutral float otherwise.
func _animate_suit() -> void:
	if not suit_model_ok:
		return
	suit_rig.transform = Transform3D.IDENTITY.interpolate_with(rail.clip_to_body, smoothstep(0.0, 1.0, rail.swing))
	if rail.on():
		_animate_hands_on_the_rail()
		return
	if transport.riding():
		suit_rig.trail_behind(Vector3.ZERO, Vector3.ZERO, get_process_delta_time())
		suit_rig.play(WfTransportDrone.ANIMATION, 1.0, WfTransportDrone.LOCKS_OVER_S)
		return
	if hand_reach != null:
		hand_reach.share = 0.0
	var loose := not suit.held and not suit.standing and (suit.boots == null or suit.boots.count() == 0)
	suit_rig.trail_behind(suit.linear_velocity if loose else Vector3.ZERO, suit.angular_velocity if loose else Vector3.ZERO, get_process_delta_time())
	var b := suit.boots
	if b != null and b.events.size() != _boot_events_seen:
		var ev: Dictionary = b.events[b.events.size() - 1]
		_boot_events_seen = b.events.size()
		if ev["kind"] == "release" or ev["kind"] == "break_away":
			_oneshot = "eva_mag_release"
		elif ev["kind"] == "attach" and b.count() == 2 and not suit_rig.current.begins_with("eva_mag_walk"):
			_oneshot = "eva_mag_attach"
	if _oneshot != "":
		if suit_rig.current != _oneshot:
			suit_rig.play(_oneshot, 1.0, 0.12)
		elif suit_rig.finished():
			_oneshot = ""
		else:
			return
	var n := suit.support_normal
	var v := suit.linear_velocity - n * suit.linear_velocity.dot(n)
	if b != null and b.count() > 0:
		if v.length() > 0.03:
			suit_rig.play("eva_mag_walk", suit_rig.rate_for("eva_mag_walk", v.length()), 0.2)
		else:
			suit_rig.play("eva_mag_stand", 1.0, 0.3)
	elif suit.standing and not suit.held:
		if v.length() > 0.05 and suit_rig.has("walk"):
			suit_rig.play("walk", suit_rig.rate_for("walk", v.length()), 0.25)
		else:
			suit_rig.play("eva_mag_stand", 1.0, 0.3)
	else:
		suit_rig.play("eva_float", 1.0, 0.4)

func _animate_hands_on_the_rail() -> void:
	suit_rig.trail_behind(Vector3.ZERO, Vector3.ZERO, get_process_delta_time())
	if rail.swinging_upright():
		suit_rig.play("eva_float", 1.0, WfRailGrip.SWING_S)
		return
	var authored := float(suit_rig.meta["actions"][WfRailGrip.CLIP]["travel_speed_m_s"])
	var rate := float(pkg["rules"]["rail_pace_m_s"]) / authored
	var back := rail.moving < 0 or (rail.moving == 0 and suit_rig.reversed)
	if hand_reach == null and rail.bends_here():
		hand_reach = WfHandReach.new()
		hand_reach.bend = rail.bend
		suit_rig.model.find_children("*", "Skeleton3D", true, false)[0].add_child(hand_reach)
	if hand_reach != null:
		hand_reach.share = smoothstep(0.0, 1.0, rail.swing) if rail.bends_here() else 0.0
	suit_rig.play(WfRailGrip.CLIP, -rate if back else rate, WfRailGrip.SWING_S)
	if rail.moving == 0:
		suit_rig.anim.speed_scale = 0.0 if rail.settled() else 0.05

func _proxy_suit(root: Node3D) -> void:
	var white := _m(Color(0.88, 0.88, 0.84))
	var body := MeshInstance3D.new()
	var c := CapsuleMesh.new()
	c.radius = 0.28
	c.height = 1.6
	body.mesh = c
	body.position = Vector3(0, 0.85, 0)
	body.material_override = white
	root.add_child(body)
	var helm := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = 0.17
	s.height = 0.34
	helm.mesh = s
	helm.position = Vector3(0, 1.62, 0.04)
	helm.material_override = _m(Color(0.42, 0.56, 0.72))
	root.add_child(helm)
	var pack := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = Vector3(0.42, 0.6, 0.30)
	pack.mesh = b
	pack.position = Vector3(0, 1.24, -0.14)
	pack.material_override = _m(Color(0.44, 0.62, 0.44))
	root.add_child(pack)
	var tag := Label3D.new()
	tag.text = "PROXY SUIT (canonical GLB not in this package)"
	tag.font_size = 22
	tag.pixel_size = 0.002
	tag.position = Vector3(0, 2.0, 0)
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	root.add_child(tag)

func _proxy_drone(root: Node3D) -> void:
	var b := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.45, 0.17, 0.52)
	b.mesh = bm
	b.position = Vector3(0, 0.06, 0)
	b.material_override = _m(Color(0.84, 0.84, 0.8))
	root.add_child(b)
	var nose := MeshInstance3D.new()
	var nm := BoxMesh.new()
	nm.size = Vector3(0.3, 0.06, 0.04)
	nose.mesh = nm
	nose.position = Vector3(0, 0.08, -0.27)
	nose.material_override = _m(Color(0.08, 0.85, 0.9))
	root.add_child(nose)

func _m(c: Color) -> StandardMaterial3D:
	return WfShipPaint.matt(c)

# ------------------------------------------------------------------------------------------------------------------- frames and poses
## The suit frame (origin between the feet, astronaut faces +Z) in the world.
func suit_frame() -> Transform3D:
	return suit.global_transform * Transform3D(Basis.IDENTITY, -body_offset())

## The flying configuration's mass centre in the suit frame: the suit alone, the docked pair, or the suit wearing the backpack.
func body_offset() -> Vector3:
	if docked:
		return com_suit + pair_off
	return com_suit + (backpack.com_shift if backpack != null and backpack.worn else Vector3.ZERO)

## The drone LOCAL frame in the world.
func drone_frame() -> Transform3D:
	return drone.global_transform * Transform3D(Basis.IDENTITY, -drone_com)

## Where the drone's frame sits when docked (world).
func dock_world() -> Transform3D:
	return suit_frame() * dock_local

## Drone body transform (origin at its mass centre) that puts its frame on the dock.
func drone_docked_body() -> Transform3D:
	return dock_world() * Transform3D(Basis.IDENTITY, drone_com)

func place_suit(frame: Transform3D, v := Vector3.ZERO) -> void:
	suit.global_transform = frame * Transform3D(Basis.IDENTITY, body_offset())
	suit.linear_velocity = v
	suit.angular_velocity = Vector3.ZERO
	PhysicsServer3D.body_set_state(suit.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, suit.global_transform)
	PhysicsServer3D.body_set_state(suit.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, v)
	PhysicsServer3D.body_set_state(suit.get_rid(), PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY, Vector3.ZERO)
	suit_ctl.face(suit.global_transform.basis)
	smooth.jumped(suit)

func place_drone(body: Transform3D, moves_m_s := Vector3.ZERO) -> void:
	_set_body(drone, body, moves_m_s, Vector3.ZERO)

func _set_body(b: RigidBody3D, t: Transform3D, v: Vector3, w: Vector3) -> void:
	b.global_transform = t
	b.linear_velocity = v
	b.angular_velocity = w
	PhysicsServer3D.body_set_state(b.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, t)
	PhysicsServer3D.body_set_state(b.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, v)
	PhysicsServer3D.body_set_state(b.get_rid(), PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY, w)
	smooth.jumped(b)

# ------------------------------------------------------------------------------------------------------------------------- docking
func _inertia_shift(i: Basis, m: float, d: Vector3) -> Basis:
	# parallel-axis term m (|d|^2 E - d d^T)
	var dd := d.dot(d)
	return Basis(i.x + m * (Vector3(dd, 0, 0) - d * d.x), i.y + m * (Vector3(0, dd, 0) - d * d.y), i.z + m * (Vector3(0, 0, dd) - d * d.z))

## Capture: the drone becomes part of the suit body. Momentum is conserved; the body origin moves to the pair's mass centre; the
## pair flies on the drone's live near-suit nozzles and gas (the suit reserve is isolated: one propulsion system at a time).
func capture() -> void:
	var ms := suit.total_mass()
	var md := drone.total_mass()
	var p := suit.linear_velocity * ms + drone.linear_velocity * md
	var Ls := suit.world_inertia() * suit.angular_velocity
	var Ld := drone.world_inertia() * drone.angular_velocity
	var frame := suit_frame()
	docked = true
	var t := frame * Transform3D(Basis.IDENTITY, com_suit + pair_off)
	# pair inertia (suit frame): suit about its CoM moved by -pair_off, drone (rotated into the suit frame) moved by its offset
	var dfrom: Vector3 = WfEvaPkg.v(pkg["allocation"]["docked"]["drone_com_from_suit_com"]) - pair_off
	var i_s := _inertia_shift(suit.inertia_t, ms, -pair_off)
	var rd := dock_local.basis
	var i_d := _inertia_shift(rd * drone.inertia_t * rd.transposed(), md, dfrom)
	suit.inertia_t = Basis(i_s.x + i_d.x, i_s.y + i_d.y, i_s.z + i_d.z)
	suit.carried_kg = drone.dry_kg + drone.carried_kg
	suit.onboard = [reserve, drone_gas]
	if dops.holding != null:
		suit.onboard.append(dops.holding.tank)
	suit.feeds = [drone_gas]
	suit.alloc = a_docked
	var v := p / (ms + md)
	var r := t.basis.orthonormalized()
	var w := (r * suit.inertia_t * r.transposed()).inverse() * (Ls + Ld)
	_set_body(suit, t, v, w)
	suit_vis.position = -(com_suit + pair_off)
	_drone_passenger(true)
	suit_ctl.ref_vel = Vector3.ZERO
	scenario_event("docked")

func _drone_passenger(on: bool) -> void:
	drone.passenger = on
	drone.freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC
	drone.freeze = on
	drone.collision_layer = 0 if on else LAYER_BODY
	drone.collision_mask = 0 if on else WfEvaWorld.LAYER_WORLD
	if on:
		drone.global_transform = drone_docked_body()

func park_drone() -> void:
	drone_parked = true
	_drone_passenger(true)
	dops.set_mode(WfDroneOps.Mode.MANUAL)
	drone.global_transform = Transform3D(world._basis_y(world.rail_up), world.station["socket"])

## Release: the latch opens and the tongue spring pushes the drone straight off the channel at the retreat speed; the suit takes the
## opposite momentum. The suit reserve is armed again.
func undock() -> void:
	if not docked:
		return
	var frame := suit_frame()
	var v := suit.linear_velocity
	var w := suit.angular_velocity
	var md := drone.total_mass()
	docked = false
	var ms := suit.dry_kg + reserve.n2_kg + (cartridge_seated.wet_kg() if cartridge_seated != null else 0.0)
	var u: Vector3 = -frame.basis.orthonormalized().z                    # straight off the channel, behind the astronaut
	var sep := float(pkg["drone"]["near_suit"]["retreat_speed_m_s"])
	var r_s := frame * (com_suit)
	var r_d := (frame * dock_local) * drone_com
	suit.inertia_t = Basis(Vector3(WfEvaPkg.v(pkg["suit"]["inertia_kg_m2"]).x, 0, 0), Vector3(0, WfEvaPkg.v(pkg["suit"]["inertia_kg_m2"]).y, 0), Vector3(0, 0, WfEvaPkg.v(pkg["suit"]["inertia_kg_m2"]).z))
	suit.carried_kg = cartridge_seated.hardware_kg if cartridge_seated != null else 0.0
	suit.onboard = [reserve]
	suit.feeds = [reserve]
	if cartridge_seated != null:
		suit.onboard = [cartridge_seated.tank, reserve]
		suit.feeds = [cartridge_seated.tank, reserve]
	suit.alloc = a_suit
	docked_by_flight = false
	var pc := suit.global_position
	var vs := v + w.cross(r_s - pc) - u * sep * md / (ms + md)
	var vd := v + w.cross(r_d - pc) + u * sep * ms / (ms + md)
	_set_body(suit, frame * Transform3D(Basis.IDENTITY, com_suit), vs, w)
	suit_vis.position = -com_suit
	easy.coasting["drone"] = true
	_drone_passenger(false)
	_set_body(drone, (frame * dock_local) * Transform3D(Basis.IDENTITY, drone_com), vd, w)
	drone.alloc = a_near
	dops.set_mode(WfDroneOps.Mode.MANUAL)
	scenario_event("undocked")

# ---------------------------------------------------------------------------------------------------------------------- cartridges
## The cartridge arm B can close on: a free one, the seated one, or a fresh one from the rack. Returns a WfCartridge, a reason String,
## or null.
func cartridge_in_reach(sh: Vector3, reach: float):
	var best = null
	var bd := reach
	for c in cartridges:
		var cc: WfCartridge = c
		if cc.where == WfCartridge.Where.FREE or cc.where == WfCartridge.Where.SEATED:
			var p: Vector3 = cc.node.global_position
			var d := sh.distance_to(p)
			if d <= bd:
				var rel := (drone.linear_velocity - (cc.body.linear_velocity if cc.body != null else suit.linear_velocity)).length()
				if rel > 0.05:
					return "Too fast relative to the cartridge (%.3f m/s): match it first." % rel
				bd = d
				best = cc
	if best != null:
		if best.where == WfCartridge.Where.SEATED:
			_unseat(best)
		return best
	var rack: Vector3 = world.station["rack"]
	if sh.distance_to(rack) <= reach + 0.15:
		if int(world.station["cartridges"]) <= 0:
			return "The station rack is empty."
		if drone.linear_velocity.length() > 0.05:
			return "Hold still at the rack (%.3f m/s)." % drone.linear_velocity.length()
		return _take_from_the_rack()
	return null

func _take_from_the_rack() -> WfCartridge:
	world.station["cartridges"] = int(world.station["cartridges"]) - 1
	var c := WfCartridge.new("RC1-%d" % (cartridges.size() + 1), pkg["cartridge"])
	c.node = _cart_node()
	add_child(c.node)
	c.node.global_position = world.station["rack"]
	cartridges.append(c)
	return c

const RACK_SPACING_M := 0.17
const RACK_TOP_M := -0.13
var rack_stock: Array[Node3D] = []

func _show_the_rack_stock() -> void:
	while rack_stock.size() < int(pkg["station"]["cartridges"]):
		var stored := _cart_node()
		add_child(stored)
		var along := (rack_stock.size() - (int(pkg["station"]["cartridges"]) - 1) * 0.5) * RACK_SPACING_M
		var out := world.rail_up
		stored.global_transform = Transform3D(Basis(Vector3.RIGHT, out, Vector3.RIGHT.cross(out)), world.station["rack"] + Vector3.RIGHT * along + out * RACK_TOP_M)
		rack_stock.append(stored)
	for i in rack_stock.size():
		rack_stock[i].visible = i < int(world.station["cartridges"])

func _cart_node() -> Node3D:
	var n := Node3D.new()
	var mi := MeshInstance3D.new()
	var cm := CapsuleMesh.new()
	cm.radius = 0.052
	cm.height = 0.30
	mi.mesh = cm
	mi.rotation = Vector3(PI / 2, 0, 0)
	mi.material_override = _m(Color(0.12, 0.38, 0.95))
	n.add_child(mi)
	return n

func attach_cartridge_to_drone(c: WfCartridge) -> void:
	if c.body != null:
		c.body.queue_free()
		c.body = null
	c.where = WfCartridge.Where.HELD
	drone.carried_kg += c.hardware_kg
	drone.onboard.append(c.tank)

func release_cartridge(c: WfCartridge) -> void:
	drone.carried_kg -= c.hardware_kg
	drone.onboard.erase(c.tank)
	c.where = WfCartridge.Where.FREE
	var b := WfEvaBody.new()
	b.field = field
	b.setup_eva("cartridge", c.hardware_kg, Vector3(0.012, 0.012, 0.004), float(pkg["gas"]["ve_m_s"]))
	b.onboard = [c.tank]
	b.collision_layer = LAYER_BODY
	b.collision_mask = WfEvaWorld.LAYER_WORLD
	var cs := CollisionShape3D.new()
	var sh := CapsuleShape3D.new()
	sh.radius = 0.052
	sh.height = 0.30
	cs.shape = sh
	cs.rotation = Vector3(PI / 2, 0, 0)
	b.add_child(cs)
	add_child(b)
	b.add_collision_exception_with(drone)
	_set_body(b, c.node.global_transform, drone.linear_velocity, drone.angular_velocity)
	c.node.get_parent().remove_child(c.node)
	b.add_child(c.node)
	c.node.transform = Transform3D.IDENTITY
	c.body = b

func seat_cartridge(c: WfCartridge) -> void:
	drone.carried_kg -= c.hardware_kg
	drone.onboard.erase(c.tank)
	c.where = WfCartridge.Where.SEATED
	cartridge_seated = c
	suit.carried_kg += c.hardware_kg
	suit.onboard = [c.tank, reserve]
	suit.feeds = [c.tank, reserve]
	scenario_event("seated")

## A step of the training that begins with a cartridge in the dock channel takes a full one from the rack.
func seat_a_fresh_cartridge() -> void:
	var c := _take_from_the_rack()
	attach_cartridge_to_drone(c)
	seat_cartridge(c)

func _unseat(c: WfCartridge) -> void:
	suit.carried_kg -= c.hardware_kg
	suit.onboard.erase(c.tank)
	suit.feeds.erase(c.tank)
	cartridge_seated = null
	c.where = WfCartridge.Where.HELD

## At the rack: an empty (or used) seated cartridge goes back into its slot; the station keeps it (it is not refilled here).
func stow_cartridge() -> bool:
	if cartridge_seated == null:
		return false
	if suit.global_position.distance_to(world.station["rack"]) > 1.8:
		say("Stow the cartridge at the station rack (%.1f m away)." % suit.global_position.distance_to(world.station["rack"]), false)
		return false
	var c := cartridge_seated
	_unseat(c)
	c.where = WfCartridge.Where.STOWED
	c.node.queue_free()
	stowed_cartridges += 1
	say("Cartridge %s stowed in the rack with %.3f kg N2 left (the dock channel is free for the drone)." % [c.id, c.tank.n2_kg])
	scenario_event("stowed")
	return true

# ------------------------------------------------------------------------------------------------------------------------ simulation
func _physics_process(dt: float) -> void:
	if pkg.is_empty() or ring_exit.on():
		return
	t_sim += dt
	smooth.put_back()
	_boot_points()
	var held_active := active
	# ---- the astronaut
	var t_in := Vector3.ZERO
	var r_in := _turn_stick()
	if check == null or not check.drives_input:
		t_in = Vector3(WfInput.strength("evaops.left") - WfInput.strength("evaops.right"), WfInput.strength("evaops.up") - WfInput.strength("evaops.down"),
			WfInput.strength("evaops.fwd") - WfInput.strength("evaops.back"))
	else:
		t_in = check.t_in
	var fine := WfInput.held("evaops.fine")
	var k := 0.25 if fine else 1.0
	var braking := WfInput.held("evaops.brake")
	suit.alloc.strength = 1.0
	drone.alloc.strength = 1.0
	suit.ve = easy.exhaust_m_s(suit)
	if t_in != Vector3.ZERO or r_in != Vector3.ZERO or braking:
		hud.begin()
	stick_out = maxf(t_in.length(), r_in.length())
	airlock.step(dt)
	drone_station.step(dt)
	transport.step(dt)
	_let_go_to_fly(t_in, dt)
	_look_around_from_a_hold(r_in, dt)
	coach.watch(t_in, r_in, suit.linear_velocity.length(), active == "suit" and not suit.held and not tour.travelling, dt)
	tour.leave_the_stop(t_in)
	rail.step(t_in.z if active == "suit" else 0.0, dt)
	if active == "drone" and not docked and dops.mode != WfDroneOps.Mode.MANUAL and tour.takes_stick(t_in, r_in):
		dops.set_mode(WfDroneOps.Mode.MANUAL)
		say("You have the drone's controls.")
	_tell_the_edge(dt)
	# player stick to the active body; the other keeps its explicit control
	var scripted_suit: bool = check != null and check.suit_goal != null
	var scripted_drone: bool = check != null and check.drone_goal != null and not docked and not dops.flies_by_itself()
	if tour.travelling and (not training or tour.takes_stick(t_in, r_in)):
		tour.stop_travel()
		suit_ctl.hold_pos = false
		say("You have the controls.")
	elif suit_ctl.hold_pos and tour.touring and tour.takes_stick(t_in, r_in):
		suit_ctl.hold_pos = false
	if transport.steers_the_suit():
		transport.fly_the_suit(t_in)
	elif tour.travelling:
		tour.fly(dt)
	elif scripted_suit:
		suit_ctl.step_goto(check.suit_goal, Vector3.ZERO, check.suit_face, check.suit_vmax, check.suit_up)
		if scripted_drone:
			drone_ctl.step_goto(check.drone_goal, Vector3.ZERO, check.drone_face, check.drone_vmax, check.drone_up)
		elif not docked and not drone_parked:
			_drone_auto(dt)
	elif scripted_drone:
		_suit_auto_only()
		drone_ctl.step_goto(check.drone_goal, Vector3.ZERO, check.drone_face, check.drone_vmax, check.drone_up)
	elif held_active == "suit":
		if map_is_open():
			_suit_step(Vector3.ZERO, Vector3.ZERO, k, true)
		else:
			_suit_step(t_in, r_in, k, braking)
		if not docked and not drone_parked:
			_drone_auto(dt)
	else:
		_suit_auto_only()
		if docked:
			pass
		elif dops.mode == WfDroneOps.Mode.MANUAL:
			drone_ctl.throttle = k
			drone_ctl.brake = braking or (check != null and check.brake)
			_fly(drone_ctl, t_in, r_in)
			dops.step(dt)
		else:
			_drone_auto(dt)
	if not (_the_stick_can_lead_the_view() or _looks_around_from_a_hold()):
		stick_view.leads = false
	refill_drone.step(dt)
	if drone_parked:
		pass
	elif not docked:
		var near := drone.global_position.distance_to(suit.global_position) < float(pkg["drone"]["proximity_m"])
		var want := a_near if near else a_free
		if drone.alloc != want:
			want.failed = drone.alloc.failed
			drone.alloc = want
	else:
		drone.global_transform = drone_docked_body()
	# carried cartridges follow
	for c in cartridges:
		var cc: WfCartridge = c
		if cc.where == WfCartridge.Where.HELD and dops.holding == cc:
			var tip := dops.shoulder_b() + drone_frame().basis.orthonormalized() * Vector3(0, -0.02, -0.25)
			cc.node.global_transform = Transform3D(drone_frame().basis, tip)
		elif cc.where == WfCartridge.Where.SEATED:
			cc.node.global_transform = dock_world()
	# hazards
	var op := not training
	hazard_now["suit"] = world.hazard_at(suit.global_position, float(pkg["rules"]["hazard_margin_m"]), op)
	hazard_now["drone"] = world.hazard_at(drone.global_position, float(pkg["rules"]["hazard_margin_m"]), op) if not docked and not drone_parked else {}
	scenario.step(dt)
	flight_goal.step()
	way_in.step(dt)
	tour.step(dt)
	if transport.has_a_card():
		transport.pace(dt)
	elif not tour.travelling:
		tour.pace(dt, drone, _only_the_drone_is_under_way() or refill_drone.is_waited_for())
	WfInspection.step_exterior(self)
	WfDroneRecovery.step(self)
	feel.step(dt)
	if check != null:
		check.tick(dt)
	smooth.take(dt)

func _turn_stick() -> Vector3:
	if check != null and check.drives_input:
		return check.r_in
	return Vector3(WfInput.strength("evaops.pitch_down") - WfInput.strength("evaops.pitch_up"), WfInput.strength("evaops.yaw_left") - WfInput.strength("evaops.yaw_right"),
		WfInput.strength("evaops.roll_right") - WfInput.strength("evaops.roll_left"))

const DRONE_LONG_STRETCH_M := 5.0

func _only_the_drone_is_under_way() -> bool:
	return not docked and not drone_parked and dops.way.left_m() > DRONE_LONG_STRETCH_M and suit.held and rail.moving == 0 \
		and (rail.settled() or not rail.on())

const LET_GO_INPUT := 0.3
const RAIL_REMINDER_EVERY_S := 6.0

## Holding on, the move input cannot fly the suit: the flight round the ship lets go of the rail by itself, the other starts say how.
func _let_go_to_fly(t_in: Vector3, dt: float) -> void:
	rail_reminder_s = maxf(0.0, rail_reminder_s - dt)
	if (check != null and check.drives_input) or active != "suit" or not suit.held or transport.engaged() or t_in.length() < LET_GO_INPUT:
		return
	if tour.touring and backpack.worn:
		let_go_for_flight()
	elif absf(t_in.z) >= LET_GO_INPUT and (rail.on() or rail.take()):
		return
	elif rail_reminder_s <= 0.0:
		rail_reminder_s = RAIL_REMINDER_EVERY_S
		say("You are holding the rail: press %s to let go, or %s to push off." % [key("evaops.grab"), key("evaops.push")], false)

const LOOKS_AROUND_RAD_S := 1.5

## With both hands on a hold, or both boots on the hull, the turn stick moves the head.
func _looks_around_from_a_hold() -> bool:
	return active == "suit" and suit.held and cam_mode["suit"] == 0 and not rail.on() and not tour.travelling and not transport.riding()

func _look_around_from_a_hold(r_in: Vector3, dt: float) -> void:
	if active != "suit" or r_in == Vector3.ZERO or _check_moves_the_body_itself():
		return
	if _looks_around_from_a_hold():
		if not stick_view.leads:
			_hand_the_view_to_the_stick()
		stick_view.turn_in_a_step(r_in, dt, _picture_width_rad())

## The view that hands on the rail or boots on the hull leave to the stick turns with every picture, without waiting for a physics step.
func _turn_the_head(r_in: Vector3, dt: float) -> void:
	if active != "suit" or r_in == Vector3.ZERO or _check_moves_the_body_itself() or _looks_around_from_a_hold():
		return
	if suit.held:
		view_is_chosen = true
		cam_yaw += r_in.y * LOOKS_AROUND_RAD_S * dt
	if suit.held or suit.standing:
		cam_pitch = clampf(cam_pitch - r_in.x * LOOKS_AROUND_RAD_S * dt, -1.4, 1.4)

const EDGE_REMINDER_EVERY_S := 8.0
var edge_reminder_s := 0.0

func _tell_the_edge(dt: float) -> void:
	edge_reminder_s = maxf(0.0, edge_reminder_s - dt)
	if suit.boots != null and suit.boots.blocked == "edge" and edge_reminder_s <= 0.0:
		edge_reminder_s = EDGE_REMINDER_EVERY_S
		say("Edge of the hull. Press %s to push off." % key("evaops.push"))

func _suit_step(t_in: Vector3, r_in: Vector3, k: float, braking: bool) -> void:
	suit_ctl.throttle = k
	suit_ctl.brake = braking or (check != null and check.brake)
	if suit.standing and not suit.held:
		# feet on the surface under apparent gravity: the stick asks the feet for a walking velocity
		var r := suit.global_transform.basis.orthonormalized()
		var n := suit.support_normal
		var fwd := (r.z - n * r.z.dot(n)).normalized()
		var right := n.cross(fwd).normalized()
		var vw := walk_speed
		if suit.mag_a > 0.0:
			vw = float(pkg["mag_boots"]["gait"]["speed_m_s"])      # the magnetic gait: one boot always down (eva_mag_walk's speed)
		suit.walk_cmd = (fwd * t_in.z - right * t_in.x) * vw * (0.4 if k < 1.0 else 1.0)
		suit.turn_rate = r_in.y * 0.8
		suit_ctl.idle()
		if t_in.y > 0.5:
			suit_ctl.step_player(Vector3(0, t_in.y, 0), Vector3.ZERO)      # an upward thruster burst: far below weight at 1.1-1.5 g
	else:
		suit.walk_cmd = Vector3.ZERO
		suit.turn_rate = 0.0
		_fly(suit_ctl, t_in, r_in)

func _check_moves_the_body_itself() -> bool:
	return check != null and check.drives_input and not check.flies_by_the_view

## The stick flies along the view: forward is the middle of the picture, whichever way the body or the drone's nose points.
func _fly(ctl: WfEvaControl, t_in: Vector3, r_in: Vector3) -> void:
	if _check_moves_the_body_itself():
		ctl.step_player(t_in, r_in)
		return
	var view := cam.global_transform.basis.orthonormalized()
	var push := (view.y * t_in.y - view.x * t_in.x - view.z * t_in.z).limit_length(1.0)
	if easy.flies(ctl):
		easy.step(ctl, push, _turn_by_the_view(ctl, push, r_in) if ctl == (suit_ctl if active == "suit" else drone_ctl) else r_in, r_in != Vector3.ZERO)
	else:
		if ctl == (suit_ctl if active == "suit" else drone_ctl):
			stick_view.leads = false
		ctl.step_player(ctl.stick_along(push), r_in)

## The picture turns with the thumb and the body follows it. Through the helmet or the drone's camera the body itself turns.
func _turn_by_the_view(ctl: WfEvaControl, push: Vector3, r_in: Vector3) -> Vector3:
	if cam_mode[active] != 0:
		stick_view.leads = false
		return (r_in * stick_view.body_turn_rad_s() / ctl.rate_max).limit_length(MOST_TURN_STICK)
	if not _the_stick_can_lead_the_view():
		return r_in
	if not stick_view.leads:
		if push == Vector3.ZERO and r_in == Vector3.ZERO:
			return Vector3.ZERO
		_hand_the_view_to_the_stick()
	stick_view.turn_in_a_step(r_in, get_physics_process_delta_time(), _picture_width_rad())
	var leans_on_the_ship := ctl.body.contacts > 0
	ctl.face(ctl.body.global_transform.basis if leans_on_the_ship else _nose_along(stick_view.facing()), stick_view.body_turn_rad_s())
	return Vector3.ZERO

const MOST_TURN_STICK := 4.0

func _picture_width_rad() -> float:
	var size := get_viewport().get_visible_rect().size
	return 2.0 * atan(tan(deg_to_rad(cam.fov) * 0.5) * size.x / maxf(size.y, 1.0))

const STEEP_VIEW_SIN := 0.7           # from here on left and right are the picture's own, or the stick would only roll it

func _hand_the_view_to_the_stick() -> void:
	var picture := cam.global_transform.basis.orthonormalized()
	var is_steep := absf(picture.z.dot(eye.axes.y)) > STEEP_VIEW_SIN
	stick_view.take_over(-picture.z, picture.y if is_steep else eye.axes.y, WfEvaEye.BEHIND_PITCH_RAD)
	cam_yaw = 0.0
	cam_pitch = WfEvaEye.BEHIND_PITCH_RAD
	camera_turn = Vector2.ZERO
	camera_turn_wanted = Vector2.ZERO
	view_is_chosen = true
	framing = false
	framed = 0.0

func _the_stick_can_lead_the_view() -> bool:
	if active == "suit":
		return not (suit.held or suit.standing or tour.travelling or transport.engaged())
	return not docked and dops.mode == WfDroneOps.Mode.MANUAL

## The suit looks along its +Z, the drone along its -Z.
func _nose_along(frame: Basis) -> Basis:
	return frame if active == "suit" else frame.rotated(frame.y, PI)

## The astronaut while the player flies the drone: assisted holds continue (they fire thrusters), manual means nothing fires.
func _suit_auto_only() -> void:
	suit.walk_cmd = Vector3.ZERO
	suit.turn_rate = 0.0
	if suit_ctl.mode == WfEvaControl.Mode.ASSIST:
		suit_ctl.brake = false
		_fly(suit_ctl, Vector3.ZERO, Vector3.ZERO)
	else:
		suit_ctl.idle()

func _drone_auto(dt: float) -> void:
	if dops.mode == WfDroneOps.Mode.MANUAL:
		if drone_ctl.mode == WfEvaControl.Mode.ASSIST:
			drone_ctl.brake = false
			_fly(drone_ctl, Vector3.ZERO, Vector3.ZERO)
		else:
			drone_ctl.idle()
	dops.step(dt)

var _page_t := 0.0

func _process(dt: float) -> void:
	if pkg.is_empty():
		return
	_show_the_rack_stock()
	smooth.draw()
	if ring_exit.on():
		ring_exit.step(dt)
	else:
		_camera()
	if solar != null and is_instance_valid(cam):
		solar.position = cam.global_position           # WF-9: the sky follows the eye (true angular sizes)
	if not ring_exit.on():
		_animate_suit()
	airlock.draw_the_strap()
	_show_the_drone()
	backpack.show_what_is_left()
	refill_drone.show_what_is_drawn()
	_turn_rings()
	hud.refresh()
	_page_t += dt
	if _page_t >= 1.0:                   # the page's state record (browser check): who is controlled, docked, held, moving
		_page_t = 0.0
		WfWebPage.publish("wayfarerEva", {"active": active, "docked": docked, "held": suit.held, "hold": hold_id,
			"v_suit": snappedf(suit.linear_velocity.length(), 0.001), "v_drone": snappedf(drone.linear_velocity.length(), 0.001),
			"scenario": scenario.running, "training": training, "t": snappedf(t_sim, 0.1), "start": start_kind, "model": suit_model_ok,
			"clip": suit_rig.current if suit_model_ok else "", "boots": suit.boots.record() if suit.boots != null else {},
			"tether": suit.tether_on, "standing": suit.standing, "backpack": backpack.worn, "refill": refill_drone.status(), "gas": snappedf(backpack.tank.fraction(), 0.01), "tour": tour.record(), "transport": transport.record(),
			"map": map_is_open(), "inspection": WfInspection.record()})

# -------------------------------------------------------------------------------------------------------------------------- camera
const ASTRONAUT_FOV_DEG := 70.0
const EYE_IN_THE_SUIT := Vector3(0, 1.64, 0.12)
const CAMS := {"suit": ["THIRD PERSON", "HELMET"], "drone": ["CHASE", "SENSOR", "STABILIZED INSPECTION"]}

func _camera() -> void:
	_place_the_camera()
	airlock.ease_the_view(cam, get_process_delta_time())
	arrival.ease(cam, get_process_delta_time())
	opening.look(cam, get_process_delta_time())

func _place_the_camera() -> void:
	var lk := WfInput.take_look()
	if lk != Vector2.ZERO:
		framing = false
		view_is_chosen = true
		hud.begin()
	cam_yaw -= lk.x
	cam_pitch = clampf(cam_pitch - lk.y, -1.4, 1.4)
	cam.fov = ASTRONAUT_FOV_DEG
	_turn_the_head(_turn_stick(), get_process_delta_time())
	stick_picture.turn(Vector3.ZERO if map_is_open() else _turn_stick(), get_process_delta_time(), _picture_width_rad())
	var dt := get_process_delta_time() / maxf(Engine.time_scale, 1.0)
	var mode: String = CAMS[active][cam_mode[active]]
	if active == "suit":
		var f := smooth.suit_frame()
		var b := smooth.rail_basis() if rail.on() else f.basis.orthonormalized()
		if mode == "HELMET":
			eye.start_afresh()
			_show_the_figure(true)
			cam.global_transform = Transform3D(b.rotated(b.y, PI) * Basis(Vector3.UP, cam_yaw * 0.5) * Basis(Vector3.RIGHT, cam_pitch * 0.5), f * suit_frame().affine_inverse() * rail.eye_point(suit_frame() * EYE_IN_THE_SUIT))
		elif airlock.inside():
			eye.start_afresh()
			_show_the_figure(true)
			airlock.look(cam, f * Vector3(0, 1.1, 0), b, cam_yaw, cam_pitch, cam_dist)
		else:
			var what := "stick" if stick_view.leads else "way" if tour.travelling or transport.riding() else "rail" if rail.on() else "body"
			var frame := stick_picture.facing() if what == "stick" else transport.course() if transport.riding() else tour.course() if what == "way" else b
			if transport.riding():
				cam_dist = transport.view_distance_m(cam_dist, dt)
			_orbit(f * Vector3(0, 1.1, 0), _view_axes(eye.follow(what, frame, dt), dt), cam_dist, OVER_THE_SHOULDER)
	else:
		var f := smooth.drone_frame() if not docked else smooth.suit_frame() * dock_local
		var b := f.basis.orthonormalized()
		_show_the_figure(true)
		match mode:
			"SENSOR":
				eye.start_afresh()
				_through_the_drone(b, f * Vector3(0, 0.06, -0.3))
			"STABILIZED INSPECTION":
				eye.start_afresh()
				var p := f.origin
				cam.global_transform = Transform3D(Basis.IDENTITY, p + Vector3(-1.2, 0.8, 1.6)).looking_at(p, Vector3.UP)
			_:
				_orbit(f.origin, eye.follow("stick" if stick_view.leads else "drone", stick_picture.facing() if stick_view.leads else _nose_along(b), dt), 2.0)

func look_through_the_drone() -> void:
	cam_mode["drone"] = CAMS["drone"].find("SENSOR")

## What the drone's own cameras see: the wrist with the arms out, the dock face on the way to the dock, else the inspection camera.
func _through_the_drone(b: Basis, nose: Vector3) -> void:
	var id := "WRIST" if dops.arms_ready() else "DOCK" if dops.phase == "FINAL" else "INSPECTION"
	var socket = drone_sockets.get(id)
	cam.fov = DRONE_CAMERAS[id]
	cam.global_transform = (socket as Node3D).global_transform.orthonormalized() if socket != null else Transform3D(b, nose)

## Third person: an orbit about the body in its own frame (horizon independent: up is the body's up).
## `beside` moves the camera right and up by that share of the distance, so the body stands lower left and the view past it is free.
func _orbit(body: Vector3, b: Basis, dist: float, beside := Vector2.ZERO) -> void:
	var d := eye.stand_off(dist, get_process_delta_time())
	if WfInput.compact() and WfInput.touch.narrow():
		d *= UPRIGHT_CAMERA_PULL_BACK
		beside.x *= UPRIGHT_SHOULDER
		_at_station = 0.0
	elif beside != Vector2.ZERO:
		_at_station = move_toward(_at_station, 1.0 if _is_at_the_hatch() else 0.0, get_process_delta_time() / BESIDE_IN_S)
		beside = beside.lerp(OVER_THE_STATION, _at_station)
		d *= lerpf(1.0, STATION_PULL_BACK, _at_station)
	var turn := Vector2.ZERO if view_is_chosen else _turn_past_obstacles(body, b, d)
	var back := _camera_offset(b, turn, d + eye.gives_way(get_process_delta_time()))
	var right := (-back).cross(b.y).normalized()
	var aside := (right * beside.x + b.y * beside.y) * d
	beside_share = _share_beside(body, aside, back)
	var target := body + aside * beside_share
	var free_m := target.distance_to(_in_front_of_obstacles(target, target + back))
	var p := target + back.normalized() * eye.reach(free_m, get_process_delta_time())
	p += feel.camera_push()
	cam.global_transform = Transform3D(Basis.IDENTITY, p).looking_at(p - back, b.y)
	if active == "suit":
		_show_the_figure(p.distance_to(body) > (FIGURE_SHOWN_FROM_M if suit_vis.visible else FIGURE_BACK_FROM_M))

const OVER_THE_STATION := Vector2(0.1, 0.5)      # between the equipment box and the strut, neither of which a ray meets
const STATION_PULL_BACK := 1.2
var _at_station := 0.0
var beside_share := 1.0
const BESIDE_IN_S := 0.5

## The view goes back behind the body where something stands beside it or between it and the camera.
func _share_beside(body: Vector3, aside: Vector3, back: Vector3) -> float:
	if _at_station == 0.0 and not ray(body, body + aside).is_empty():
		return 0.0
	var is_free := _at_station > 0.0 or ray(body, body + aside + back).is_empty()
	return move_toward(beside_share, 1.0 if is_free else 0.0, get_process_delta_time() / BESIDE_IN_S)

const FIGURE_SHOWN_FROM_M := 2.5
const FIGURE_BACK_FROM_M := 3.0

## With the hull close behind, the astronaut would fill the picture: the visitor then sees past them until the camera has room.
func _show_the_figure(shown: bool) -> void:
	suit_vis.visible = shown

## At a stop the view settles on the part the stop shows, seen past the astronaut, until the visitor looks around or flies on.
func frame_view() -> void:
	framing = true
	cam_yaw = wrapf(cam_yaw, -PI, PI)

func _view_axes(b: Basis, dt: float) -> Basis:
	if stick_view.leads:
		return b
	if tour.viewing < 0:
		framing = false
	framed = move_toward(framed, 1.0 if tour.viewing >= 0 and (framing or framed > 0.0) else 0.0, dt / FRAMING_S)
	if framing:
		var k := minf(1.0, dt * 2.5)
		cam_yaw = lerpf(cam_yaw, 0.0, k)
		cam_pitch = lerpf(cam_pitch, 0.0, k)
		cam_dist = lerpf(cam_dist, FRAMING_DISTANCE_M, k)
	return b.slerp(tour.view_facing, smoothstep(0.0, 1.0, framed)) if framed > 0.0 else b

const OVER_THE_SHOULDER := Vector2(0.5, 0.2)
const UPRIGHT_SHOULDER := 0.0
const FLYING_VIEW_M := 5.5
const FRAMING_S := 2.0
const FRAMING_DISTANCE_M := 5.0

var framing := false
var framed := 0.0

var view_is_chosen := false           # by a thumb or for the first waypoint: then nothing but the visitor turns it

const UPRIGHT_CAMERA_PULL_BACK := 1.6
const CAMERA_CLEARANCE_M := 0.3
const CAMERA_NEAREST_M := 1.2
const CAMERA_TURNS := [Vector2(0, -0.4), Vector2(0.45, -0.2), Vector2(-0.45, -0.2), Vector2(0, -0.8), Vector2(0.9, -0.3), Vector2(-0.9, -0.3),
	Vector2(1.5, -0.3), Vector2(-1.5, -0.3)]     # yaw and pitch away from the chosen view, in the order they are tried
const BACK_TO_THE_CHOSEN_VIEW_S := 1.0
const CAMERA_SWINGS_PER_S := 5.0

var camera_turn := Vector2.ZERO
var camera_turn_wanted := Vector2.ZERO
var chosen_view_clear_since := 0.0

func _camera_offset(b: Basis, turn: Vector2, d: float) -> Vector3:
	return b * Basis(Vector3.UP, cam_yaw + PI + turn.x) * Basis(Vector3.RIGHT, clampf(cam_pitch + turn.y, -1.4, 1.4)) * Vector3(0, 0, d)

## Where a part of the ship stands between the camera and the body, the camera swings to the nearest free view and returns when the
## chosen one has been free for a moment.
func _turn_past_obstacles(target: Vector3, b: Basis, d: float) -> Vector2:
	var is_free := func(turn: Vector2) -> bool: return ray(target, target + _camera_offset(b, turn, d)).is_empty()
	if is_free.call(Vector2.ZERO):
		if t_sim - chosen_view_clear_since > BACK_TO_THE_CHOSEN_VIEW_S:
			camera_turn_wanted = Vector2.ZERO
	else:
		chosen_view_clear_since = t_sim
		if camera_turn_wanted == Vector2.ZERO or not is_free.call(camera_turn_wanted):
			var free := CAMERA_TURNS.filter(is_free)
			camera_turn_wanted = free[0] if not free.is_empty() else Vector2.ZERO
	camera_turn = camera_turn.lerp(camera_turn_wanted, 1.0 - exp(-CAMERA_SWINGS_PER_S * get_process_delta_time() / maxf(Engine.time_scale, 1.0)))
	return camera_turn

func _in_front_of_obstacles(target: Vector3, wanted: Vector3) -> Vector3:
	var hit := ray(target, wanted)
	if hit.is_empty():
		return wanted
	var room := target.distance_to(hit["position"]) - CAMERA_CLEARANCE_M
	return target + (wanted - target).normalized() * maxf(room, CAMERA_NEAREST_M)

# --------------------------------------------------------------------------------------------------------------------------- input
func _unhandled_input(e: InputEvent) -> void:
	if pkg.is_empty():
		return
	if e is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
		framing = false
		view_is_chosen = true
		cam_yaw -= e.relative.x * 0.005
		cam_pitch = clampf(cam_pitch - e.relative.y * 0.005, -1.4, 1.4)
	if e is InputEventMouseButton and e.pressed:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP:
			cam_dist = maxf(1.5, cam_dist * 0.9)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			cam_dist = minf(40.0, cam_dist * 1.1)
	if not WfInput.pressed(e):
		return
	hud.begin()
	for id in ["evaops.astronaut", "evaops.drone", "evaops.camera", "evaops.assist", "evaops.att_hold", "evaops.pos_hold", "evaops.grab",
			"evaops.tether", "evaops.push", "evaops.boots", "evaops.dock", "evaops.autopilot", "evaops.arms", "evaops.gripper", "evaops.interact", "evaops.help",
			"evaops.frame", "evaops.training", "evaops.scenario", "evaops.reset", "evaops.checkpoint", "evaops.fault", "evaops.exit", "evaops.helm",
			"evaops.backpack", "evaops.map", "evaops.next", "evaops.go", "evaops.speed", "evaops.fast", "evaops.guide", "evaops.details"] + ([WfTransportDrone.ACTION] if InputMap.has_action(WfTransportDrone.ACTION) else []):
		if e.is_action_pressed(id):
			do_action(id)
			get_viewport().set_input_as_handled()
			return

const NEEDS_DRONE := ["evaops.drone", "evaops.dock", "evaops.autopilot", "evaops.arms", "evaops.gripper", "evaops.help", "evaops.fault"]
const ENDS_TRAVEL := ["evaops.assist", "evaops.att_hold", "evaops.pos_hold", "evaops.grab", "evaops.tether", "evaops.boots", "evaops.frame",
	"evaops.training", "evaops.scenario", "evaops.reset", "evaops.checkpoint", "evaops.exit", "evaops.helm", "evaops.backpack"]

## Every player action, by registry id (the headless check uses the same entry point).
func do_action(id: String) -> void:
	if ring_exit.takes(id) or WfAssignments.takes(id):
		return
	if id == "evaops.go" and way_in.on:
		way_in.stop_and_hold()
		return
	if airlock.takes(id) or transport.takes(id):
		return
	if id == "evaops.exit" and flight_goal.can_go_in():
		way_in.begin()
		return
	if id == "evaops.dock" and drone_station.use():
		return
	if drone_station.waits_for_the_astronaut() and id in NEEDS_DRONE:
		say("The drone waits at the station beside the hatch: take it there first (%s)." % key("evaops.dock"), false)
		return
	if id == "evaops.help" and backpack.worn:
		refill_drone.call_it()
		return
	if drone_parked and id in NEEDS_DRONE:
		say("The drone waits at the station while you wear the backpack. Put the backpack back there first (%s)." % key("evaops.backpack"), false)
		return
	if tour.travelling and id in ENDS_TRAVEL:
		tour.stop_travel()
	match id:
		"evaops.backpack":
			rail.let_go(backpack.toggle)
		"evaops.map":
			toggle_map()
		"evaops.next":
			if _next_is_the_ring_exit():
				ring_exit.go_in_from_the_airlock()
			else:
				tour.next_suggestion()
		"evaops.go":
			_fly_there()
		"evaops.speed":
			tour.next_speed()
		"evaops.fast":
			tour.toggle_fast()
		"evaops.guide":
			tour.toggle_guide()
		"evaops.details":
			hud.shows_details = not hud.shows_details
		"evaops.astronaut":
			_steer_the("suit")
			say("You steer the astronaut.")
		"evaops.drone":
			_steer_the("drone")
			say("You steer the drone. The astronaut %s." % ("holds the rail" if suit.held else "floats"))
			if not docked and dops.flies_by_itself():
				say("Drone: %s. Your stick takes over." % dops.name().to_lower())
		"evaops.camera":
			cam_mode[active] = (cam_mode[active] + 1) % CAMS[active].size()
			say("Camera: " + CAMS[active][cam_mode[active]])
		"evaops.assist":
			_next_way_to_fly()
		"evaops.att_hold":
			var c := _ctl()
			c.attitude_hold = not c.attitude_hold
			say("Attitude hold " + ("on" if c.attitude_hold else "off"))
		"evaops.pos_hold":
			var c := _ctl()
			c.hold_pos = not c.hold_pos
			c.hold_point = c.body.global_position
			c.ref_vel = Vector3.ZERO
			say("Position hold " + ("on (station keeping uses gas)" if c.hold_pos else "off"))
		"evaops.grab":
			grab()
		"evaops.tether":
			tether()
		"evaops.push":
			push_off()
		"evaops.boots":
			toggle_boots()
		"evaops.dock":
			if docked:
				undock()
				say("Drone released. You fly on the suit's own small reserve now.")
			elif frame_mode != "DRIFT":
				say("No docking approach under thrust: the drone cannot hold position against the ship's acceleration.", false)
			else:
				dops.set_mode(WfDroneOps.Mode.RETURN_ASTRONAUT)
				say("The drone comes back and docks by itself.")
		"evaops.autopilot":
			if docked:
				say("The drone is docked.", false)
				return
			var order := [WfDroneOps.Mode.MANUAL, WfDroneOps.Mode.HOLD, WfDroneOps.Mode.FOLLOW, WfDroneOps.Mode.RETURN_ASTRONAUT, WfDroneOps.Mode.RETURN_SHIP]
			var i := order.find(dops.mode)
			dops.set_mode(order[(i + 1) % order.size()])
			say("Drone mode: " + dops.name())
		"evaops.arms":
			dops.toggle_arms()
		"evaops.gripper":
			dops.toggle_gripper()
		"evaops.interact":
			interact()
		"evaops.help":
			dops.request_rescue()
		"evaops.frame":
			cycle_frame()
		"evaops.training":
			training = not training
			if not training and frame_mode != "DRIFT":
				set_frame("DRIFT")
			say("Strict rules: the ship only drifts, every keep-out zone counts and nothing is refilled." if not training
				else "Training rules: restarts and refills are allowed. The physics is the same.")
		"evaops.scenario":
			if scenario.running:
				start_free(true)
			else:
				scenario.start()
		"evaops.reset":
			if scenario.running:
				scenario.restart_stage()
			else:
				training_reset()
		"evaops.checkpoint":
			to_checkpoint()
		"evaops.fault":
			if not training:
				say("Fault injection is a training tool.", false)
				return
			var a: WfAllocator = drone.alloc if not docked else a_docked
			var n := faults * 5 % a.count()
			for al in [a_free, a_near]:
				al.failed[n % al.count()] = true
			faults += 1
			say("TRAINING FAULT: drone valve %s failed closed (%d failed). Its share of every manoeuvre is lost." % [a.names[n % a.count()], faults], false)
		"evaops.exit":
			WfInspection.on_exterior_exit(self)     # WF-7: back in from the inspection at the hatch, the drone recovered
			airlock.leave_for_inside()
			WfSession.switch("interior")           # WF-5: one session; the page follows (title, Exit, hash), so a reload keeps the walk
		"evaops.helm":
			WfInspection.on_exterior_exit(self)
			airlock.leave_the_record_behind()
			WfSession.switch("helm")               # WF-9: back in to the helm; the flight has been flying all along

# --------------------------------------------------------------------------------------------------------------------------- touch
## MOB-002 touch controls now (wf_touch.gd draws and routes them; every button sends the same registry action as its key, so the
## same checks apply): the left stick translates (or walks on the boots), the right stick turns, the buttons are the actions that can
## act here, and the menu holds the rest of the keyboard list. Display and routing only: no physics input differs from a key press.
func touch_state() -> Dictionary:
	if pkg.is_empty():
		return {}
	if ring_exit.on():
		return ring_exit.touch_state()
	if map_is_open():
		return {"move": "", "look": false, "actions": [], "close": ["evaops.map", "Close"], "probe": touch_probe, "panels": ship_map.touch_panels()}
	if airlock.inside():
		return airlock.touch_state()
	if opening.is_on():
		return {"move": "", "look": false, "actions": [], "probe": touch_probe}
	var c := _ctl()
	var acts := _buttons_now()
	var util := _switches_now()
	var shown := (acts + util).map(func(b): return b[0])
	var menu := _more_buttons(c).filter(func(b): return b[0] not in shown)
	var help := [
		"Left thumb: fly forward, back and sideways; on magnetic boots it walks.",
		"Right thumb: turn; on the boots it turns your feet. Settings can switch it to looking around.",
		"Lift your thumb and you stop by yourself. Real flight, without that help, is under Settings.",
		"Buttons appear only when they can act: Grab near a hold, Release while holding on."]
	var is_carried := transport.riding()
	return {"move": "" if is_carried else "2d", "look": true,
		"turn": [] if is_carried else ["evaops.yaw_left", "evaops.yaw_right", "evaops.pitch_up", "evaops.pitch_down"],
		"actions": acts, "menu": util + menu, "help": help, "waits_for_the_first_move": not hud.begun, "probe": touch_probe, "panels": hud.panels(),
		"local": {"evaops.vertical": func(): shows_vertical_buttons = not shows_vertical_buttons, "evaops.look_around": tour.look_around}}

func _buttons_now() -> Array:
	var c := _ctl()
	var acts := _astronaut_buttons() if active == "suit" else _drone_buttons() + [["evaops.astronaut", "Astronaut", "game"]]
	if drone_station.use_label() != "" and drone_station.in_reach():
		acts.append(["evaops.dock", drone_station.use_label(), "game"])
	elif not drone_parked and (active == "drone" or _wants_the_dock_button()):
		acts.append(["evaops.dock", _dock_label(), "game"])
	var free_to_thrust := not (active == "suit" and (suit.held or suit.standing))
	if free_to_thrust and c.mode == WfEvaControl.Mode.ASSIST and not _stops_by_itself(c):
		acts.append(["evaops.brake", "Brake", "hold"])
	if free_to_thrust and shows_vertical_buttons:
		acts.append(["evaops.down", "Down", "hold"])          # the columns fill bottom up: Up stands above Down
		acts.append(["evaops.up", "Up", "hold"])
	return acts

func _switches_now() -> Array:
	var util := []
	if not drone_parked:
		util.append(["evaops.astronaut", "Astronaut"] if active == "drone" else ["evaops.drone", "Drone"])
	if _is_at_the_hatch():
		util.append(["evaops.exit", "Inside"])   # WF-5: back to the walk in the same session, one tap
	return util

const SEES_THE_RACK_WITHIN_M := 5.0

## What the astronaut can do at this place now, the next thing first. Everything else stands in the menu.
func _astronaut_buttons() -> Array:
	if transport.engaged():
		return transport.buttons()
	var acts := []
	var flying_the_tour := tour.touring and backpack.worn
	var hold := world.hold_near(suit.global_position, float(pkg["rules"]["reach_m"]) + (0.0 if suit.held else 0.6))
	if way_in.on:
		return [["evaops.go", "Stop", "game"]]
	if flight_goal.can_go_in():
		return [["evaops.exit", "Go inside", "primary_game"]]
	if flying_the_tour:
		if tour.viewing >= 0 and not tour.complete():
			acts.append(["evaops.next", "Next stop", "primary_game"])
			acts.append(["evaops.look_around", "Look around", "game"])
		elif not tour.resting():
			acts.append(["evaops.go", _go_label(), "primary_game"])
			if not tour.travelling:
				acts.append([WfTransportDrone.ACTION, transport.button_label(), "game"])
		if not suit.held and not hold.is_empty() and not tour.travelling and suit.linear_velocity.length() < SLOW_ENOUGH_TO_GRAB_M_S:
			acts.append(["evaops.grab", "Grab", "game"])
		if refill_drone.worth_a_call() and backpack.tank.fraction() < CALL_BUTTON_BELOW:
			acts.append(["evaops.help", "Call drone", "game"])
		return acts
	if flight_goal.puts_the_backpack_on() or suit.held and not _rail_goal().is_empty():
		acts.append(["evaops.go", _go_label(), "primary_game"])
	if _next_is_the_ring_exit():
		acts.append(["evaops.next", "To the ring exit", "game"])
	if suit.held and not scenario.stays_on_the_rail() or not suit.held and not hold.is_empty():
		acts.append(["evaops.grab", "Release" if suit.held else "Grab", "game"])
	if suit.boots != null and suit.boots.count() > 0 or scenario.asks_for("evaops.push") and suit.held:
		acts.append(["evaops.push", "Push off", "game"])
	if suit.boots != null and (suit.boots.armed or not suit.held and easy.over_the_walkway()):
		acts.append(["evaops.boots", "Boots off" if suit.boots.armed else "Boots on", "game"])
	if scenario.asks_for("evaops.tether") and not suit.tether_on:
		acts.append(["evaops.tether", "Tether", "primary_game"])
	if _use_label() != "":
		acts.append(["evaops.interact", _use_label(), "primary_game" if acts.is_empty() else "game"])
	if scenario.asks_for("evaops.help") and not docked and not dops.flies_by_itself():
		acts.append(["evaops.help", "Call drone", "primary_game"])
	return acts

const CALL_BUTTON_BELOW := 0.7
const SLOW_ENOUGH_TO_GRAB_M_S := 1.0

func _next_is_the_ring_exit() -> bool:
	return not (tour.touring and backpack.worn) and ring_exit.can_go_in()

func _drone_buttons() -> Array:
	if docked:
		return []
	var acts := []
	if _use_label() != "":
		acts.append(["evaops.interact", _use_label(), "primary_game"])
	if dops.mode == WfDroneOps.Mode.TO_SITE or WfInspection.sends_the_drone(self):
		acts.append(["evaops.go", _go_label(), "primary_game" if acts.is_empty() else "game"])
	if dops.arms_deployed or scenario.asks_for("evaops.arms") or drone.global_position.distance_to(world.station["rack"]) < SEES_THE_RACK_WITHIN_M:
		acts.append(["evaops.arms", "Arms in" if dops.arms_deployed else "Arms out", "special"])
	if dops.arms_ready():
		acts.append(["evaops.gripper", "Let go" if dops.holding != null else "Grip", "special"])
	return acts

func _wants_the_dock_button() -> bool:
	return not docked or scenario.asks_for("evaops.dock") or WfInspection.active() or WfInspection.drone_was_put_back(self)

func _stops_by_itself(c: WfEvaControl) -> bool:
	return easy.flies(c) and not easy.coasting[c.body.kind]

func _is_at_the_hatch() -> bool:
	return active == "suit" and suit.held and suit.global_position.distance_to(world.exit_hold["p"]) < WfEvaBackpack.STATION_REACH_M

func _use_label() -> String:
	if active == "drone" and not docked:
		if dops.holding != null:
			return "Seat it"
		return "" if _inspect_target().is_empty() else "Inspect"
	if scenario.asks_for("evaops.interact"):
		return "Go on"
	if cartridge_seated != null and suit.global_position.distance_to(world.station["rack"]) < WfEvaBackpack.STATION_REACH_M:
		return "Stow"
	return "Check" if suit.held and _holds_fixture() else ""

func _more_buttons(c: WfEvaControl) -> Array:
	var menu := [["evaops.map", "Map"], ["evaops.exit", "Inside"]]
	if tour.touring and backpack.worn:
		menu.append_array([["evaops.go", "Fly there"], ["evaops.next", "Another stop"],
			[WfTransportDrone.ACTION, "%s: transport drone" % transport.button_label()],
			["evaops.fast", "Long stretches: %s" % ("fast" if tour.time_runs_fast else "normal time")]])
		if refill_drone.worth_a_call():
			menu.append(["evaops.help", "Call drone (full bottles)"])
	elif active == "drone" and pkg.has("brow_inspection"):
		menu.append(["evaops.go", "Fly the drone to the shield fixture"])
	if suit.held:
		menu.append_array([["evaops.grab", "Let go of the rail"], ["evaops.push", "Push off"]])
	if suit.boots != null and not backpack.worn:
		menu.append(["evaops.boots", "Boots: %s" % ("on" if suit.boots.armed else "off")])
	menu.append_array([["evaops.tether", "Tether: %s" % ("on" if suit.tether_on else "off")],
		["evaops.details", "All readings: %s" % ("on" if hud.shows_details else "off")],
		["evaops.camera", "Camera: next view"],
		["evaops.vertical", "Up and Down buttons: %s" % ("on" if shows_vertical_buttons else "off")],
		["evaops.helm", "Helm"],
		["evaops.backpack", "Flight backpack: put back" if backpack.worn else "Flight backpack: put on"],
		["evaops.speed", "Travel speed: %.1f m/s" % tour.speed_m_s()],
		["evaops.guide", "Pointer and stops: %s" % ("on" if tour.guide_on else "off")],
		["evaops.scenario", "Free exploration" if scenario.running else "Start First Flight"],
		["evaops.assist", "Flying: %s" % way_to_fly()],
		["evaops.att_hold", "Attitude hold: %s" % ("on" if c.attitude_hold else "off")],
		["evaops.pos_hold", "Position hold: %s" % ("on" if c.hold_pos else "off")]])
	if not drone_parked:
		menu.append(["evaops.dock", "Drone: undock" if docked else "Drone: dock by itself"])
		if not docked:
			menu.append_array([["evaops.autopilot", "Drone mode: %s" % dops.name().to_lower()], ["evaops.arms", "Drone arms"], ["evaops.gripper", "Drone gripper"]])
		menu.append_array([["evaops.help", "Call drone (refill nitrogen)"], ["evaops.fault", "Inject valve fault"]])
	menu.append_array([
		["evaops.frame", "Ship: next drift / burn preset"],
		["evaops.training", "Strict rules" if training else "Training rules"],
		["evaops.reset", "Restart this step" if scenario.running else "Refill and start again"],
		["evaops.checkpoint", "Back to checkpoint"]])
	return menu

## The EVA state a browser check reads (-- --touch-probe).
func touch_probe() -> Dictionary:
	return {"scene": "eva_ops", "active": active, "docked": docked, "held": suit.held, "standing": suit.standing,
		"boots": suit.boots.armed if suit.boots != null else false, "scenario": scenario.running,
		"v_suit": snappedf(suit.linear_velocity.length(), 0.001), "cam_yaw": snappedf(cam_yaw, 0.001),
		"pos": [snappedf(suit.global_position.x, 0.001), snappedf(suit.global_position.y, 0.001), snappedf(suit.global_position.z, 0.001)]}

func way_to_fly() -> String:
	if _ctl().mode == WfEvaControl.Mode.MANUAL:
		return "by hand"
	return "easy" if WfEasyFlight.on else "real"

func _next_way_to_fly() -> void:
	match way_to_fly():
		"easy":
			WfEasyFlight.on = false
			say("Real flight: the thrusters are as weak as the real ones and nothing stops you by itself. Hold %s to brake; from 2 m/s that takes about 25 s." % key("evaops.brake"))
		"real":
			_ctl().mode = WfEvaControl.Mode.MANUAL
			say("By hand: the stick opens the valves, for turning too. Only your own counter-thrust stops you.")
		_:
			WfEasyFlight.on = true
			suit_ctl.mode = WfEvaControl.Mode.ASSIST
			drone_ctl.mode = WfEvaControl.Mode.ASSIST
			say("Easy flight: you fly where you look and brake by yourself when you let go of the stick.")

func _steer_the(body: String) -> void:
	active = body
	stick_view.leads = false
	eye.start_afresh()
	cam_yaw = 0.0
	cam_pitch = WfEvaEye.BEHIND_PITCH_RAD

func _ctl() -> WfEvaControl:
	return suit_ctl if active == "suit" or docked or drone_parked else drone_ctl

## The words a touch screen shows for an action at this moment: its button, or its line in the menu.
func _name_on_the_screen(id: String) -> String:
	if id == "evaops.interact" and airlock.use_label() != "":
		return airlock.use_label()
	if id == "evaops.go" and airlock.other_label() != "":
		return airlock.other_label()
	for button in _buttons_now() + _switches_now():
		if button[0] == id:
			return button[1]
	for line in _more_buttons(_ctl()):
		if line[0] == id:
			return "Menu > " + str(line[1]).get_slice(":", 0)
	return ""

func key(id: String) -> String:
	var name := _name_on_the_screen(id) if WfInput.uses_touch_labels() else ""
	if name == "":
		name = WfInput.label(id)
	return "[" + name.replace(" ", NO_BREAK_SPACE) + "]"

const NO_BREAK_SPACE := "\u00a0"

func _go_label() -> String:
	if way_in.on:
		return "Stop"
	if flight_goal.puts_the_backpack_on():
		return "Put on backpack"
	if active == "suit" and airlock.go_label() != "":
		return airlock.go_label()
	if active == "drone":
		return "Stop" if dops.mode == WfDroneOps.Mode.TO_SITE else "Fly there"
	if suit.held and not (tour.touring and backpack.worn) and not _rail_goal().is_empty():
		return "Stop" if rail.goal_x != null else "Along the rail"
	return "Stop" if tour.travelling else "Fly there"

func _dock_label() -> String:
	if drone_station.use_label() != "":
		return drone_station.use_label()
	return "Undock" if docked else "Dock"

var _digits := RegEx.create_from_string("[0-9.]+")

func say(t: String, ok := true) -> void:
	# a repeating status line (same words, new numbers) updates the last message instead of flooding the log
	if not messages.is_empty():
		var last: Dictionary = messages[-1]
		if _digits.sub(last["t"], "#", true) == _digits.sub(t, "#", true):
			var fresh: bool = t_sim - float(last["at"]) > 3.0
			last["t"] = t
			if not fresh:
				return
			last["at"] = t_sim
			if check != null:
				print("WF_EVA_OPS_SAY ", t)
			return
	messages.append({"t": t, "ok": ok, "at": t_sim})
	if messages.size() > 6:
		messages.pop_front()
	if check != null:
		print("WF_EVA_OPS_SAY ", t)

func scenario_event(ev: String) -> void:
	if scenario != null:
		scenario.event(ev)

# ----------------------------------------------------------------------------------------------------------------- astronaut actions
func let_go_for_flight() -> void:
	if suit.tether_on:
		suit.tether_on = false
	if suit.boots != null and suit.boots.armed:
		suit.boots.arm(false)
	if suit.held:
		cam_dist = FLYING_VIEW_M
	suit.held = false
	hold_id = ""
	rail.drop()

## Said at the first input, when the opening card gives way to the readings.
func greet() -> void:
	for m in messages:
		m["at"] = t_sim
	if active == "suit" and easy.flies(suit_ctl) and not scenario.running and not airlock.inside() and not WfInput.compact():
		say("Easy flight: you brake by yourself when you let go of the %s. %s changes to real flight." % [WfInput.movers(), key("evaops.assist")])

func map_is_open() -> bool:
	return ship_map != null and ship_map.visible

func toggle_map() -> void:
	if ship_map == null:
		ship_map = WfShipMap.new(self, WfFlightMapGuide.new(self))
		pointer.get_parent().add_child(ship_map)
	if ship_map.visible:
		ship_map.close_map()
	else:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		ship_map.open()

func _release_the_hold() -> void:
	suit.held = false
	hold_id = ""
	say("You let go. You float beside the ship until you push off or fly.")

## The hands have a new hold: at a grab, or at the next anchor along the rail.
func took_hold(h: Dictionary) -> void:
	easy.coasting["suit"] = false
	suit.hold_anchor = h["p"]
	_checkpoint()
	scenario_event("held:" + h["kind"] + ":" + h["id"])

## Where the hands go along the rail by themselves: the open task's anchor.
func _rail_goal() -> Dictionary:
	var id := airlock.rail_goal()
	if id == "" and not airlock.inside() and WfInspection.active():
		id = WfInspection.rail_goal(self)
	if id == "" or id == hold_id and rail.goal_x == null or not rail.can_take():
		return {}
	return world.hold_by_id(id)

func _fly_there() -> void:
	if active == "drone" and not docked:
		dops.toggle_site_flight()
		return
	if rail.goal_x != null:
		rail.goal_x = null
		say("You stop and hold the rail.")
		return
	if flight_goal.puts_the_backpack_on():
		do_action("evaops.backpack")
		return
	var goal := _rail_goal()
	if goal.is_empty() or backpack.worn:
		tour.toggle_travel()
		return
	rail.go_to(WfRailGrip.place_of(goal))
	say("Hand over hand to %s. Your %s take over at any time." % [goal["label"], WfInput.movers()])

func grab() -> bool:
	if suit.held:
		rail.let_go(_release_the_hold)
		return true
	var reach := float(pkg["rules"]["reach_m"])
	var h := world.hold_near(suit.global_position, reach + 0.6)
	if h.is_empty():
		say("No hold within reach (%.1f m)." % reach, false)
		return false
	var d := suit.global_position.distance_to(h["p"])
	if d > reach:
		say("%s is %.1f m away. Come closer." % [WfEvaHud._sentence(h["label"]), d], false)
		return false
	var v := suit.linear_velocity.length()
	if v > float(pkg["rules"]["grab_speed_max_m_s"]):
		say("Too fast to hold on (%.2f m/s): brake first." % v, false)
		return false
	suit.held = true
	hold_id = h["id"]
	say("Holding %s." % h["label"])
	took_hold(h)
	return true

## LOCO-002: V. The pads on (they attach where the soles meet the walkway) or off (both boots release at once; the suit floats with the
## velocity it has, and the EVA physics, thrusters and tether take over).
func toggle_boots() -> bool:
	if suit.boots == null:
		say("This suit has no magnetic boots in the package.", false)
		return false
	if suit.boots.armed:
		suit.boots.arm(false)
		say("Boot magnets off. You float beside the ship.")
	else:
		suit.boots.arm(true)
		say("Boot magnets on. Your thrusters bring you down to the walkway." if easy.flies(suit_ctl) and easy.comes_down()
			else "Boot magnets on. They hold when your soles touch the walkway.")
	scenario_event("boots:" + ("on" if suit.boots.armed else "off"))
	return true

func push_off() -> bool:
	if suit.boots != null and suit.boots.count() > 0 and not suit.held:
		# release both pads, then the legs push the body off the plate along its normal (the same push the hands give at a hold)
		var n := suit.boots.normal
		suit.boots.arm(false)
		easy.coasting["suit"] = true
		suit.add_impulse(n * float(pkg["rules"]["push_dv_m_s"]))
		say("Boots released and pushed off the walkway at %.2f m/s. You coast until you steer or brake (%s)." % [float(pkg["rules"]["push_dv_m_s"]), key("evaops.brake")])
		scenario_event("boots:push")
		return true
	if not suit.held:
		say("Push off needs a grip on a hold (%s)." % key("evaops.grab"), false)
		return false
	rail.let_go(_push_off_the_hold)
	return true

func _push_off_the_hold() -> void:
	suit.held = false
	hold_id = ""
	var dirn := -cam.global_transform.basis.z if active == "suit" else suit.global_transform.basis.z
	easy.coasting["suit"] = true
	suit.add_impulse(dirn.normalized() * float(pkg["rules"]["push_dv_m_s"]))
	say("Pushed off at %.2f m/s. You coast until you steer or brake (%s)." % [float(pkg["rules"]["push_dv_m_s"]), key("evaops.brake")])

func tether() -> bool:
	if suit.tether_on:
		suit.tether_on = false
		say("Tether unclipped.")
		return true
	var h := world.hold_by_id(hold_id) if suit.held else world.hold_near(suit.global_position, float(pkg["rules"]["reach_m"]))
	if h.is_empty() or h["kind"] == "station":
		say("Clip the tether to a rail anchor or Bow Shield fixture in reach.", false)
		return false
	suit.tether_on = true
	suit.tether_anchor = h["p"]
	say("Tether clipped to %s (%.0f m line)." % [h["label"], suit.tether_len])
	scenario_event("tether")
	return true

func interact() -> void:
	if active == "drone" and not docked:
		if dops.holding != null:
			if dops.try_seat():
				scenario_event("seated")
			return
		var tgt := _inspect_target()
		if not tgt.is_empty() and WfInspection.drone_observe(self, tgt):
			return
		if not tgt.is_empty():
			scenario_event("inspect:" + tgt["id"])
			thing_marks.used()
			say("Inspection recorded: %s." % tgt["label"])
		else:
			say("Nothing to inspect here: point the sensor nose at a fixture within 2.5 m.", false)
		return
	if cartridge_seated != null and stow_cartridge():
		return
	if suit.held and _holds_fixture():
		say("Fixture %s checked: post and target flange intact (visual check; no load test)." % hold_id)
		scenario_event("maintain:" + hold_id)
		thing_marks.used()
		return
	scenario_event("ack")

func _holds_fixture() -> bool:
	return hold_id.begins_with("BROW_FIX") or hold_id.begins_with("WORK_FIX")

func inspects(id: String) -> bool:
	return _inspect_target().get("id", "") == id

func _inspect_target() -> Dictionary:
	var f := drone_frame()
	var nose := -f.basis.orthonormalized().z
	for h in world.holds:
		if h["kind"] not in WfEvaWorld.FIXTURES:
			continue
		var d: Vector3 = h["p"] - f.origin
		if d.length() < 2.5 and nose.dot(d.normalized()) > cos(deg_to_rad(20.0)):
			return h
	return {}

# ---------------------------------------------------------------------------------------------------------------------- inventory
## The astronaut's delta-v from everything the suit can burn now (docked: the pair on drone gas).
func suit_dv_available() -> float:
	return suit.dv_left()

func drone_fault_valves() -> int:
	return a_free.failed.size()

func suit_status() -> String:
	var rules: Dictionary = pkg["rules"]
	var primary: WfN2Tank = drone_gas if docked else backpack.tank if backpack.worn else (cartridge_seated.tank if cartridge_seated != null else null)
	if primary != null and primary.usable() > 0.0:
		return "LOW PROPELLANT" if primary.usable() < way_home_kg() * float(rules["return_margin"]) else "NOMINAL"
	if reserve.usable() <= 0.0 or backpack.worn:
		return "MANEUVERING UNAVAILABLE"
	if reserve.fraction() <= float(rules["emergency_floor_fraction"]):
		return "EMERGENCY ONLY"
	return "MAIN SUPPLY DEPLETED" if primary != null else "RESERVE ONLY (drone away)"

## The nitrogen that the way back to the hatch takes from here: along the tour's lanes with the backpack, else straight there.
func way_home_kg() -> float:
	if tour != null and tour.touring and backpack.worn:
		return tour.way_home_kg
	return _straight_home_kg(suit)

func drone_gas_low() -> bool:
	return not docked and not drone_parked and drone_gas.usable() < _straight_home_kg(drone) * float(pkg["rules"]["return_margin"])

func _straight_home_kg(body: WfEvaBody) -> float:
	var near_home := body.global_position.distance_to(world.exit_hold["p"]) < float(pkg["rules"]["reach_m"]) + 1.0
	var dv := 2.0 * float(pkg["rules"]["return_speed_m_s"]) + body.linear_velocity.length() if not near_home else body.linear_velocity.length()
	return body.total_mass() * (1.0 - exp(-dv / body.ve))

func total_gas() -> float:
	var m := reserve.n2_kg + drone_gas.n2_kg + backpack.tank.n2_kg
	for c in cartridges:
		m += (c as WfCartridge).tank.n2_kg
	return m

# ---------------------------------------------------------------------------------------------------------------------- frames
func cycle_frame() -> void:
	var order := ["DRIFT", "BURN_HP", "BURNBROW_11"]
	set_frame(order[(order.find(frame_mode) + 1) % order.size()])

func set_frame(m: String) -> void:
	if m != "DRIFT" and not training:
		say("Operational rules: no EVA under thrust. Burn exists only as a training simulation (%s)." % WfInput.label("evaops.training"), false)
		return
	transport.stow()
	frame_mode = m
	var md: Dictionary = pkg["modes"][m]
	field.set_state("SHIP", "EVA")
	field.a_ship = WfFrames.v3(float(md["accel_g"]) * float(pkg["standard_gravity_m_s2"]), 0.0, 0.0)
	if m == "DRIFT":
		say("DRIFT: drive off. Microgravity: the Bow Shield is not a floor, only holds and thrust move you.")
	else:
		# training restart for the burn exercise: standing on the forward (ram) face, drone docked
		backpack.take_off()
		if not docked:
			_redock_training()
		var r := 18.0
		var x := world.face_x(r) + 0.02
		var up := Vector3.RIGHT
		var fwd := Vector3(0, 1, 0)
		var frame := Transform3D(Basis(up.cross(fwd), up, fwd), Vector3(x, r, 0.0))
		rail.drop()
		place_suit(frame)
		suit.held = false
		say("TRAINING SIMULATION %s: %.2f g toward the engines. Standing on the Bow Shield's ram face, repositioned for the exercise. Cold gas "
			% [md["label"], float(md["accel_g"])] + "cannot lift you: %.0f N of weight against about 18 N of thrust." % (suit.total_mass() * float(md["accel_g"]) * 9.81), false)
	scenario_event("frame:" + m)

func _redock_training() -> void:
	drone_parked = false
	drone_station.forget()
	drone.linear_velocity = suit.linear_velocity
	capture()
	docked_by_flight = false

# ---------------------------------------------------------------------------------------------------------------- resets / checkpoint
func _checkpoint() -> void:
	checkpoint = {"suit": rail.upright_frame() if rail.on() else suit_frame(), "hold": hold_id, "held": suit.held, "vs": Vector3.ZERO, "docked": docked, "backpack": backpack.worn, "drone": drone_frame(), "frame": frame_mode,
		"parked": drone_station.waits_for_the_astronaut(), "airlock": airlock.record() if airlock.inside() else {}}

func to_checkpoint() -> void:
	way_in.stop()
	if not training:
		say("Operational rules: no restarts.", false)
		return
	if checkpoint.is_empty():
		_checkpoint()
	if checkpoint["frame"] != frame_mode:
		set_frame(checkpoint["frame"])
	if checkpoint["backpack"] and not backpack.worn:
		if not docked:
			_redock_training()
		backpack.put_on()
	elif backpack.worn and not checkpoint["backpack"]:
		backpack.take_off()
	if checkpoint["docked"] and not docked:
		_redock_training()
	if checkpoint["parked"] and not drone_station.waits_for_the_astronaut():
		drone_station.leave_at_the_station()
	elif drone_station.waits_for_the_astronaut() and not checkpoint["parked"]:
		drone_station.release_from_the_socket()
	transport.stow()
	rail.drop()
	if airlock.built() and checkpoint["airlock"].is_empty():
		airlock.leave_open()
	place_suit(checkpoint["suit"])
	hold_id = checkpoint["hold"]
	suit.held = checkpoint["held"]
	suit.hold_anchor = suit.global_position
	airlock.back_to(checkpoint["airlock"])
	if not docked and not drone_parked:
		_set_body(drone, checkpoint["drone"] * Transform3D(Basis.IDENTITY, drone_com), Vector3.ZERO, Vector3.ZERO)
	say("Back at the last checkpoint. The tanks are not refilled.", false)

## Training reset: every vessel full, the rack full, both at the hatch, drone docked. Counted on each tank's ledger.
func training_reset() -> void:
	if not training:
		say("Operational rules: no training reset. Resupply only through the drone or the station.", false)
		return
	refill()
	start_free(true)
	if start_kind == "WALKWAY":
		start_walkway(false)
	elif start_kind == "TOUR":
		start_tour()
	elif start_kind == WfAirlockPassage.START:
		airlock.start({})
	else:
		scenario.offer_first_goal()
	say("Tanks refilled for training.")

func refill() -> void:
	reserve.training_reset()
	drone_gas.training_reset()
	backpack.tank.training_reset()
	world.station["cartridges"] = int(pkg["station"]["cartridges"])

func start_free(announce: bool) -> void:
	way_in.stop()
	for c in cartridges:
		var cc: WfCartridge = c
		if cc.body != null:
			cc.body.queue_free()
		elif cc.node != null and is_instance_valid(cc.node):
			cc.node.queue_free()
	if cartridge_seated != null:
		_unseat(cartridge_seated)
	cartridges.clear()
	dops.holding = null
	dops.arms_deployed = false
	dops.arms_t = 0.0
	dops.set_mode(WfDroneOps.Mode.MANUAL)
	for al in [a_free, a_near, a_docked, a_suit]:
		al.failed.clear()
	faults = 0
	if frame_mode != "DRIFT":
		frame_mode = "DRIFT"
		field.a_ship = WfFrames.v3(0, 0, 0)
	transport.stow()
	backpack.take_off()
	if tour != null:
		tour.stop_touring()
	if not docked:
		_redock_training()
	rail.drop()
	airlock.leave_open()
	var h := world.exit_hold
	var up := world.rail_up
	var fwd := Vector3.RIGHT
	var frame := Transform3D(Basis(up.cross(fwd).normalized(), up, fwd), (h["p"] as Vector3) + up * 0.2)
	place_suit(frame)
	suit.held = true
	suit.hold_anchor = h["p"]
	hold_id = h["id"]
	suit.tether_on = false
	if suit.boots != null:
		suit.boots.arm(false)
	suit_ctl.hold_pos = false
	suit_ctl.mode = WfEvaControl.Mode.ASSIST
	easy.coasting = {"suit": false, "drone": false}
	stick_view.leads = false
	eye.start_afresh()
	view_is_chosen = false
	active = "suit"
	_checkpoint()
	if scenario != null:
		scenario.running = false
	if announce:
		say("Free spacewalk: go where you like. The nitrogen is still limited.")

## Where Explore Exterior begins: the flight round the ship, unless the page or the command line names the walkway or the airlock hatch.
static func requested_start() -> String:
	var args := OS.get_cmdline_user_args()
	if WfRingExit.asked_for() or WfRingExit.came_through_the_roof():
		return WfRingExit.START
	if "--check-eva-ops" in args or "--hatch" in args or "--first-flight" in args or WfWebPage.start_variant() in ["hatch", "first_flight"]:
		return "HATCH"
	if WfAssignments.under_way() != "":
		return "HATCH"
	if WfAirlockPassage.arriving() and not "--walkway" in args and WfWebPage.start_variant() != "walkway":
		return WfAirlockPassage.START
	if WfInspection.wants_hatch():                   # WF-7 (#91): out through the EVA airlock for the inspection
		return "HATCH"
	return "WALKWAY" if "--walkway" in args or WfWebPage.start_variant() == "walkway" else "TOUR"

## The flight round the ship begins at the EVA hatch, holding on, with the backpack worn.
func start_tour() -> void:
	backpack.put_on()
	tour.start()
	tour.take_up(WfSession.spacewalk)
	_view_from_outside_the_hatch()
	_look_toward_the_first_waypoint()
	_checkpoint()

func _look_toward_the_first_waypoint() -> void:
	cam_dist = FLYING_VIEW_M
	eye.look_toward((tour.way[tour.leg] as Vector3) - suit.global_position, suit_frame().basis)
	view_is_chosen = false

func _view_from_outside_the_hatch() -> void:
	cam_yaw = 0.0
	cam_pitch = WfEvaEye.BEHIND_PITCH_RAD
	cam_dist = 3.0

## The walkway start (LOCO-002): Wayfarer in DRIFT (no field at all), the astronaut standing on the magnetic walkway beside the rail with
## both boots attached, facing the Brow, the drone docked, the tether clipped to the nearest rail anchor. Everything after it is the EVA
## physics: release (V) or push off (Space) and the thrusters, holds, tether, drone and rescue work as from the hatch.
func start_walkway(announce: bool) -> void:
	var m: Dictionary = pkg["mag_boots"]
	var phi := float(m["start_phi_rad"])
	var up := Vector3(0, cos(phi), sin(phi))
	var fwd := Vector3.RIGHT
	var frame := Transform3D(Basis(up.cross(fwd).normalized(), up, fwd), world.walkway_point(m, float(m["start_x_m"]), phi, 0.002))
	rail.drop()
	place_suit(frame)
	suit.held = false
	hold_id = ""
	suit.boots.arm(true)
	for a in pkg["ship"]["route"]["anchors"]:
		if a["id"] == m["tether_anchor"]:
			suit.tether_on = true
			suit.tether_anchor = WfEvaPkg.v(a["p"])
	cam_yaw = 0.6
	cam_pitch = -0.3
	_checkpoint()
	if announce:
		scenario_event("start:walkway")

func _keep_in_session() -> void:
	if not is_inside_tree():
		return
	if start_kind == WfAirlockPassage.START and suit != null and suit.is_inside_tree():
		var kept := airlock.record()
		WfSession.airlock = {} if kept.is_empty() else {"outside": kept}
	if tour != null and tour.touring:
		WfSession.spacewalk = tour.kept()
		var at := WfVisitPlaceOutside.of(self)
		if not at.is_empty():
			WfSession.spacewalk["at"] = at
	if ring_exit != null and ring_exit.on() and suit.is_inside_tree() and not ring_exit.record().is_empty():
		WfSession.ring_exit["outside"] = ring_exit.record()

const PAST_THE_SHIP_M := 500.0

func _ship_stands_before(direction: Vector3) -> bool:
	return not ray(cam.global_position, cam.global_position + direction * PAST_THE_SHIP_M).is_empty()

func ray(a: Vector3, b: Vector3) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(a, b, WfEvaWorld.LAYER_WORLD)
	return get_world_3d().direct_space_state.intersect_ray(q)

## A training stage only: vent gas from the suit reserve (the scenario's "low nitrogen" setup). Counted as used, never created.
func training_vent_reserve(to_kg: float) -> void:
	var take := maxf(0.0, reserve.usable() - to_kg)
	vented_kg += reserve.draw(take)
