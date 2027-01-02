class_name WfExcursion
extends Node3D
## EXC-001 (owner direction 2026-10-26): one continuous, player-controlled excursion from the development station into Wayfarer, round a whole
## habitat ring and back, for either ring, without a reset. SIMULATION_ONLY; Godot holds no spacecraft facts: geometry, lines, doors, frames and
## modes come from the DOCKED package and the rig (`dynamics.stages`: boarding, trunk, access / access_b, tube / tube_b, circuit; `transitions`).
##
## How the trainee moves (the technique follows the field, never a key that adds force, DYN-016):
##   weightless (station, airlock, trunk, drum, crew tube) - hand over hand along the body lines of the rig (the M2 line technique): W/S pull the
##     body along the rails toward the view; where no rail is in reach it coasts at the speed it pushed off with and cannot stop or turn back;
##   spin gravity (a ring's sectors and corridors) - walking on the deck, a friction-limited foot contact, WASD and the mouse;
##   the crew-tube and landing-well ladders - the same line technique, rung by rung, with the spin load carried by the hands.
## E operates what is in reach (a hatch, a corridor or sector door, the drum's transfer cycle at the restraint pose, the ladder, a branch of the
## trunk); O asks the ship for its operating change at a trunk panel (DOCKED -> COAST: undock, spin up; COAST -> DOCKED: spin down, lock, dock),
## in the owner's step order (46 DYN-026) with the 1800 s study ramp time-lapsed x90 (PROTOTYPE display). Docked, the rings are stopped and
## locked (14_HULL_SERVICE!A8), so a ring walk always begins with an undock and ends with a dock before the station can be reached again.
## Closed hatches and doors are colliders across their openings and stop the line; an open one is open in both the collider and the mesh.

const LAYER := 1 << 9
const OBSTACLE_LAYER := 1 << 10   # the ring decks' furniture and fittings: they stop the walking body and the camera, never the hands' lines
const TIMELAPSE := 90.0          # PROTOTYPE display: simulated seconds of the ring ramp per real second (the 1800 s study ramp in 20 s)
const SYNC_S := 4.0              # PROTOTYPE display: the drum's synchronization ramp (MEC-019 cycle OPEN)
const FITTINGS_NEED := 2
const CLOSURE_S := 1.5           # PROTOTYPE display: a hatch, gate or door from closed to open
const USE_REACH_S := 2.6         # PROTOTYPE: a hatch on the line is worked from its panel at the nearest rail stop, this far along the line
const BRANCH_REACH_S := 2.0       # the ring B branch is taken from this far along the trunk (the hands carry the body to it)
const OPENING_PACE_M_S := 0.25     # PROTOTYPE: the hands slow to this within BRANCH_REACH_S of ring B's opening when the guide leads into it
const MENTOR_REACH_M := 3.2
const USE_REACH_M := 1.4         # a corridor door or the ladder foot from this far
const TOUCH_WALK_PUSH := 0.6
const LADDER_LOOK_DOWN := 0.5    # LOCO-003: without a route, forward descends the ladder only with the view this far down the tube (cos 60 deg)
const ARM_REACH_M := 0.65
const SHOULDER_HEIGHT_M := 1.45
const SHOULDER_HALF_WIDTH_M := 0.25
const LEAN_FREE := 0.6
const LEAN_RETURN_RAD_S := 1.0
const ARM_PROBE_HEIGHTS_M := [1.12, 0.95, 0.78]
const ARM_PROBE_ACROSS_M := [-0.4, -0.25, -0.12, 0.0, 0.12, 0.25, 0.4]
const WALK_RADIUS_M := 0.30      # PROTOTYPE: shoulders and arms on a deck; the lines keep the rig profile's radius their clearances are derived for
const NEAR_M := 0.03
const LOOK_REST_S := 1.2         # the view turns along the path again this long after the visitor last turned it
const EYE_DRAWN_RATE_S := 3.0
const PAGE_BELOW_THE_VIEW_RAD := 0.22
const PAGE_BESIDE_THE_VIEW_RAD := 0.45
const PATH_VIEW_AHEAD_M := 0.5
const STANDING_VIEW_PITCH := -0.12
const LADDER_VIEW_PITCH := 0.95
const CLIMB_HASTE := 0.8         # PROTOTYPE: a weightless climber pulls this much faster than one at the deck's full load
const CLIMB_DRIFT_M := 0.06      # PROTOTYPE display: how far the unloaded body swings off the rungs
const SKIP_FADE_S := 0.35
const SET_VIEW_BUTTON_ROW_PX := 66.0
const GOAL_LINE_ROW_PX := 52.0
const LOOK_SENS := 0.0035
const EYE_UP := 0.62             # eye above the body centre, along the body axis (display)
const STATION_MOVE_S := 4.0      # PROTOTYPE display: the station's stand-off move at undock / dock
const FLOAT_PUSH_DV := 0.4       # WF-6 PROTOTYPE: a gentle push off a trunk rail into free float (m/s; DYN-024's 1.0 m/s is a test value, not a habit)

var manifest: Dictionary
var rig: Dictionary
var dyn: Dictionary
var stages: Dictionary
var ship: Node3D
var frames := {}                  # pivot id -> {node, rest, axis, angle, rate}
var closures := {}                # manifest closure name -> {node, binding, axis, base, value, target}
var corridor_fittings: WfCorridorFittings = null
var ring_ids := ["", ""]          # rotor id of ring A, ring B
var drum_ids := ["", ""]
var check: WfExcursionCheck = null
var loco_check: WfLocomotionCheck = null
var systems_check: WfSystemsCheck = null
var circ_doors := {}              # CIRC door id -> {node, rest, travel, value, target, collider, rec, ring}
var world := Node3D.new()
var builder: WfExcursionBuild
var hatch_colliders := {}         # STATION_HATCH / OUTER_HATCH / INNER_HATCH -> slab
var hatch := {}                   # id -> {value, target, gate: [s0, s1], kind}
var access_patch := [{}, {}]      # per ring: {port: [...], door: [...]}
var lines := {}
var actor: WfCrewBody
var field: WfFrameField
var ctl: WfModeController
var vest: Array = []              # WfVestibule per ring
var drum := [{}, {}]              # per ring: {mode: DESPUN / CLOSING / WAIT / RAMP / OPENING / SYNCED, to: side, t, from}
var station_root := Node3D.new()
var station_leaf: Node3D = null
var station_offset := 0.0         # 0 docked .. 1 at the stand-off
var station_target := 0.0
var boom_movers := []             # STN-002: [node, retract_m] per boom stage; the head (station_root) retracts by the whole stroke
var view_root := Node3D.new()
var body_vis := Node3D.new()
var _figure_stands_clear := true
var automatic_doors: WfAutomaticDoors = null
var door_light: WfDoorLight = null
var bay_fronts: WfBayFronts = null
var living_rooms: WfRoomsOfBothRings = null
var ring_places: WfRingPlaces = null     # #397: the exit room of ring A and the chart table of ring B
var living_rooms_check: WfLivingRoomsCheck = null
var camera := Camera3D.new()
var lamp := OmniLight3D.new()
var lamps: Array = []
var world_env := WorldEnvironment.new()

# the trainee
var move := "LINE"                # LINE or WALK
var line: WfLine = null
var ls := 0.0
var lv := 0.0                     # the hands' speed along the line (m/s, + toward increasing s)
var _lv_before := 0.0            # the line speed at the start of this step (arriving at the deck end while still moving down steps off)
var forward_held := 0.0          # the way along s that Forward was given when the key went down; 0 with no key held
static var climbed_before := false
var _climb_from := ""
var _view_levels := false
var _skipping := false
var _clear_of_ladder := false
var coasting := false
var walk_zone := ""
var yaw := 0.0
var pitch := 0.0
var view_out := false
var arrival := WfViewCarry.new()
var map_hidden_by_page := false   # a training page on a phone set the ring map aside (_page_hud)
var prompt := ""
var refusal := ""
var refusal_t := 0.0
var cmd_override := INF           # check: the line command instead of the keys
var walk_override := Vector3.INF  # check: the walk direction instead of the keys
var run_override := false         # check: Shift held with the walk override
var log: Array = []

# the excursion's own record (what the HUD's checklist shows)
var visits := {"RING_A": {}, "RING_B": {}}
var progress := {}                # ring -> {boarded, entered, bins: PackedByteArray, circuit, back_in_ring, returned}
const BINS := 72
const EXTERIOR_LAYER := 1 << 1
const SUN_SEEN_FROM_INSIDE := 0.28
const OPEN_SPACE_LAYER := 1 << 6     # the exterior alone, without the shells that are also seen from inside
const LAMPS_ON := 8              # #148: Compatibility lights at most 8 omni lights per mesh; more lamps on leave a near wall lit by far ones
const AMBIENT_FILL := 0.14       # #148 PROTOTYPE display: the flat fill under the lamps
const HEADLAMP_ENERGY := 0.3     # #148 PROTOTYPE display: the view's own soft light

# HUD
var layer := CanvasLayer.new()
var hud_goal := WfKeyText.label(16)        # rich text: the keys to press show as coloured chips (WfKeyText)
var hud_prompt := WfKeyText.label(17)
var hud_status := Label.new()
var hud_check := WfKeyText.label(15)
var hud_width := {}               # HUD label -> the widest it may get before its text wraps
var _ring_seen := false
var _greeting := ""
var ring_map: Control = null
var learning: WfMachinePoints = null   # UJ-013 learning stations (WHAT / WHY / SHOW ME), from the package, and the machines' panels
var equipment: WfEquipment = null # SYS-001 Phase 0 proof (`--systems`, #interior-systems): the ECLSS bay operates ring A's CO2 model
var deadship: WfDeadship = null   # Deadship DS-1 "Scrubber" training (`--deadship`, #interior-deadship): owns `equipment` when present
var deadship_check: WfDeadshipCheck = null
var airflow_check: WfAirflowCheck = null   # SYS-002 (`--airflow`, #interior-airflow): `equipment` is then a WfAirflow
var shared_air: WfSharedAir = null   # Deadship DS-2B "Shared Air" (`--shared-air`, #interior-shared-air): owns `equipment` (its WfAirflow)
var shared_air_check: WfSharedAirCheck = null
var ship_ops: WfShipOps = null   # Deadship DS-2C "Borrowed Air" / DS-3 "Dark Bus" (`--borrowed-air`, `--dark-bus`): owns `equipment` (its bay and console)
var ship_ops_check: WfShipOpsCheck = null
var worker_check: WfWorkerCheck = null
var lap_check: WfLapCheck = null
var bays_check: WfBaysCheck = null
var return_check: WfReturnCheck = null
var helm_check: WfHelmLookoutCheck = null
var refuge_store_check: WfRefugeStoreCheck = null
var forward_check: WfForwardCheck = null
# LOCO-001 (docs/LOCOMOTION.md): the start (RING: on ring A's deck with the rings turning, the default; STATION: the full excursion from the
# development station), the trainee's visible MPFB body and its locomotion on the decks.
var start_mode := "RING"
var char_rig: WfCharacterRig = null
var loco: WfLocomotion = null
var loco_params := {}
var jump_queued := false
var spawn_at := Vector3.ZERO
var follow_cam := WfFollowCamera.new()
var way_cam := WfWayCameras.new(self)
var fittings: WfNearbyFittings = null
var see_through: WfSeeThrough = null
var own_materials: WfWalkMaterials = null
var arm_clearance: WfArmClearance = null
var _lean_allowed := LEAN_FREE
var gravity_dial: WfGravityDial = null
var _look_rest_s := INF
var _eye_drawn_to := Vector3.INF
var _view_basis := Basis.IDENTITY
var _view_kept := false
var _room := ""
var field_of_view_deg := 75.0
var field_of_view_now := 75.0
var resets := 0
var worker: WfWorker = null        # WF-6 (#90): the generic worker's shift route on the default ring start
var tour: WfHabitatTour = null     # the Habitat Tour (`--tour`, #interior-tour): checkpoints round both rings and back
var tour_pointer: WfTourPointer = null
var mentor: WfHabitatMentor = null
var ending: WfEnding = null
var mentor_check: WfMentorCheck = null
var crew_routines_check: WfCrewRoutinesCheck = null
var thing_marks: WfThingMarks = null   # what the visitor can use, as quiet marks in the picture (scripts/guide)
var ship_map: WfShipMap = null
var map_goal := WfWalkGoal.new(self)
var _map_holds_body := false
var set_view: WfSetView = null
var handholds: Array = []          # WF-6: the trunk's marked handholds (rig dynamics.stages.trunk.handholds) a free-floating hand closes on
var airlock_x := INF               # WF-7 (#91): the trunk's EVA airlock connector (WfInspection.AIRLOCK_OPENING), where the worker suits up
var inspection_check: Node = null  # WF-7: the inspection check (-- --check-inspection) spans both perspectives, so it lives on the tree root

## EVA Operations (EVA-OPS-001) is a sibling scene: `-- --eva` (native) or `#exterior` (`#eva`) on the browser page, the Explore
## Exterior experience, opens it instead of the walk (WfWebPage).
static func eva_requested() -> bool:
	return "--eva" in OS.get_cmdline_user_args() or WfWebPage.requested() == "exterior"

## LOCO-001: where the walk begins. The excursion check and `--excursion` (web: #interior-excursion) run the full station-to-ring walk;
## everything else starts on ring A's deck.
## SYS-001: the Phase 0 systems proof rides on the ring start; the default start never creates it.
static func systems_requested() -> bool:
	return "--systems" in OS.get_cmdline_user_args() or WfWebPage.start_variant() == "systems"

## Deadship DS-1: the training rides on the ring start (simulated COAST); the default and systems starts never create it.
static func deadship_requested() -> bool:
	return "--deadship" in OS.get_cmdline_user_args() or WfWebPage.start_variant() == "deadship"

## SYS-002 (Deadship Phase 2A): ring A's air by compartment rides on the ring start; the default, systems and DS-1 starts never create it.
static func shared_air_requested() -> bool:
	return "--shared-air" in OS.get_cmdline_user_args() or WfWebPage.start_variant() == "shared-air"

## Deadship Phases 2C and 3 on the ring services model (SYS-003): "" or the scenario's package key.
static func ship_ops_requested() -> String:
	var args := OS.get_cmdline_user_args()
	if "--borrowed-air" in args or WfWebPage.start_variant() == "borrowed-air":
		return "ds2c"
	if "--dark-bus" in args or WfWebPage.start_variant() == "dark-bus":
		return "ds3"
	return ""

static func airflow_requested() -> bool:
	return "--airflow" in OS.get_cmdline_user_args() or WfWebPage.start_variant() == "airflow"

static func training_requested() -> bool:
	return systems_requested() or deadship_requested() or shared_air_requested() or airflow_requested() or ship_ops_requested() != ""

func _start_tour() -> void:
	tour = WfHabitatTour.new(self)
	door_light = WfDoorLight.new(self)
	tour.take_up(WfSession.habitat.get("tour", {}))
	_add_the_pointer()
	_greet("Welcome aboard. The yellow marker leads you round both rings; blue dots are things to try." if tour.done_count() == 0 else
		"Welcome back: %d of %d places visited. The yellow marker leads to the next one." % [tour.done_count(), tour.checkpoints.size()])

func _add_the_pointer() -> void:
	if tour_pointer != null:
		return
	tour_pointer = WfTourPointer.new()
	tour_pointer.host = self
	tour_pointer.camera = camera
	layer.add_child(tour_pointer)

func _start_exploring() -> void:
	_start_tour()
	_bring_the_engineer()

func _bring_the_engineer() -> void:
	if mentor == null and WfHabitatMentor.available():
		mentor = WfHabitatMentor.new(self)

static func tour_requested() -> bool:
	return "--tour" in OS.get_cmdline_user_args() or WfWebPage.start_variant() == "tour"

static func shift_requested() -> bool:
	var args := OS.get_cmdline_user_args()
	return (WfFirstShift.requested() if WfSession.perspective == "" else WfSession.on_shift) or ["--check-worker", "--check-inspection", "--check-locomotion"].any(func(a): return a in args)

static func requested_start() -> String:
	var args := OS.get_cmdline_user_args()
	if "--check-excursion" in args or "--excursion" in args or WfWebPage.start_variant() == "excursion":
		return "STATION"
	# WF-7 (#91): the inspection check starts at the trunk work station; a visitor coming back in from the inspection at the EVA airlock
	if "--check-inspection" in args and WfSession.inspection.is_empty():
		return "TRUNK_STATION"
	if WfInspection.wants_airlock():
		return "EVA_AIRLOCK"
	return "RING"

## The walk's member nodes are made with the script but enter the tree only in _ready; when EVA Operations opens instead, free
## them, or they outlive the scene change and leak their light, camera and font resources at exit.
func _free_unused() -> void:
	var roots: Array[Node] = []
	for n in [world, station_root, view_root, body_vis, camera, lamp, world_env, layer, hud_goal, hud_prompt, hud_status, hud_check]:
		if is_instance_valid(n) and not n.is_inside_tree() and n.get_parent() == null:
			roots.append(n)
	for n in roots:
		n.free()

func _ready() -> void:
	if WfSession.perspective == "" and ("--helm" in OS.get_cmdline_user_args() or WfWebPage.requested() == "helm") and not "--check-excursion" in OS.get_cmdline_user_args():
		_free_unused()
		get_tree().change_scene_to_file.call_deferred("res://scenes/helm.tscn")   # WF-9 (#93): #helm opens at the helm
		return
	var opens_outside := eva_requested() and WfSession.perspective == ""
	if opens_outside and WfSession.eva_hold() != "" and WfAssignments.under_way() == "":
		WfAssignments.go_out_from_a_ship_at_rest()
	if opens_outside and not "--check-excursion" in OS.get_cmdline_user_args():
		get_tree().change_scene_to_file.call_deferred("res://scenes/eva_ops.tscn")
		_free_unused()
		return
	if not WfSharedJson.exists(WfSession.MANIFEST):
		var missing := Label.new()
		missing.text = "Generate the runtime package from the repository root:\npython3 tools/workflow.py runtime-export"
		missing.position = Vector2(32, 32)
		layer.add_child(missing)
		add_child(layer)
		return
	manifest = WfSession.manifest()                  # WF-5: parsed once per session, shared with EVA Operations
	rig = WfSharedJson.read("res://generated/wf_sim_rig.json")
	dyn = rig["dynamics"]
	stages = dyn["stages"]
	if not stages.has("boarding") or not stages.has("circuit") or not stages.has("access_b"):
		push_error("EXC-001: the rig carries no excursion stages (contract 43); run runtime-export")
		return
	ship = WfSession.views.ship_for(self, WfSession.ship_scene())
	WfSession.views.dress(ship, manifest)
	var by_name := {}
	_collect(ship, by_name)
	own_materials = WfInteriorLook.apply(ship, by_name, manifest)
	_mechanisms(by_name)
	_circ_doors(by_name)
	if not training_requested():
		automatic_doors = WfAutomaticDoors.new(self)
	_door_signs()
	_shut_ladder_signs()
	add_child(world)
	builder = WfExcursionBuild.new(world, LAYER)
	_build_world()
	_build_station()
	_build_lines()
	_opening_bands()
	helm_visit = WfHelmVisit.new(self)
	add_child(helm_visit)
	if lines.has(WfAirlockVisit.LINE_ID):
		airlock_visit = WfAirlockVisit.of(self)
		add_child(airlock_visit)
	refuge_store = WfRefugeStoreVisit.of(self, by_name)
	if refuge_store != null:
		add_child(refuge_store)
	living_rooms = WfRoomsOfBothRings.open(self, by_name)
	ring_places = WfRingPlaces.open(self, by_name)
	_environment(by_name)
	field = WfFrameField.new(dyn, "SHIP", "DOCKED")
	ctl = WfModeController.new(dyn, WfFrameField.new(dyn, "SHIP", "DOCKED"), "DOCKED")
	for k in 2:
		var v := WfVestibule.new(dyn, k)
		v.dp_equalized = true             # PROTOTYPE display input: the threshold is OPEN (PRESS-004)
		vest.append(v)
		drum[k] = {"mode": "DESPUN", "to": "", "t": 0.0, "from": 0.0}
	for r in ["RING_A", "RING_B"]:
		var bins := PackedByteArray()
		bins.resize(BINS)
		progress[r] = {"boarded": false, "entered": false, "bins": bins, "circuit": false, "back": false, "returned": false}
	if WfSession.perspective == "":
		WfFirstShift.opened_by_the_page()
	start_mode = requested_start()
	_spawn()
	for o in stages["trunk"]["openings"]:
		if str(o["name"]) == WfInspection.AIRLOCK_OPENING:
			airlock_x = float(o["x_m"])
	if start_mode == "RING":
		_start_where_left()
		if refuge_store != null:
			refuge_store.begin()
	elif start_mode in ["EVA_AIRLOCK", "TRUNK_STATION"]:
		_trunk_start(start_mode)
	bay_fronts.begin()
	if ring_places != null:
		ring_places.arrive()
	_hud()
	learning = WfMakingPoints.of(by_name, layer, self, manifest)
	if deadship_requested():
		deadship = WfDeadship.new(by_name, manifest, self, layer)
		equipment = deadship.eq
		if not deadship.verified:
			push_error("DEADSHIP: the training is unavailable: %s" % str(deadship.errors))
		else:
			say(deadship.opening())
	elif shared_air_requested():
		shared_air = WfSharedAir.new(by_name, manifest, self, layer)
		equipment = shared_air.eq
		if not shared_air.verified:
			push_error("SHARED AIR: the training is unavailable: %s" % str(shared_air.errors))
		else:
			say(shared_air.opening())
	elif ship_ops_requested() != "":
		ship_ops = WfShipOps.new(ship_ops_requested(), by_name, manifest, self, layer)
		equipment = ship_ops.eq
		if not ship_ops.verified:
			push_error("SHIP OPS: the training is unavailable: %s" % str(ship_ops.errors))
		else:
			say(ship_ops.opening())
	elif airflow_requested():
		equipment = WfAirflow.new(by_name, manifest, self)
		var af := equipment as WfAirflow
		if af.ring != null and not af.ring.verified:
			push_error("SYS-002: the runtime air model does not reproduce its reference: %s" % str(af.ring.errors))
		elif af.ready():
			say("RING A AIR (simulation): the ring map colours each compartment by its CO2. Ventilation is on, so closed doors still exchange air. Walk to the sector 3 ECLSS bay and press %s to switch it off." % key("exc.ops"))
	elif systems_requested():
		equipment = WfEquipment.new(by_name, manifest, self)
		if equipment.air != null and not equipment.air.verified:
			push_error("SYS-001: the runtime CO2 model does not reproduce its reference: %s" % str(equipment.air.errors))
		elif equipment.ready():
			say("SYSTEMS PROOF (simulation): ring A's CO2-removal unit lives in the sector 3 ECLSS bay. Walk there and press %s." % key("exc.ops"))
	if start_mode in ["RING", "EVA_AIRLOCK", "TRUNK_STATION"] and equipment == null and deadship == null and shared_air == null and ship_ops == null:
		if start_mode == "TRUNK_STATION":           # the inspection check: the shift route itself is the worker check's (#90)
			var dn := {}
			for st in WfWorker.STEPS:
				dn[st] = 0.0
			WfSession.worker = {"done": dn, "profile": {}, "catch": {}, "log": {}}
		if start_mode == "EVA_AIRLOCK":
			WfInspection.on_interior()
		var exploring := start_mode == "RING" and (tour_requested() or not shift_requested())
		if not exploring:
			worker = WfWorker.new(self)
		if WfAssignments.under_way() != "":
			_bring_the_engineer()
		elif WfFirstShift.under_way():
			_add_the_pointer()
			_bring_the_engineer()
		elif exploring or WfInspection.complete():
			_start_exploring()
		WfSession.on_shift = worker != null and tour == null
		_airlock_marker()
	elif start_mode == "STATION" and tour_requested():
		_start_tour()
	WfInput.context = "excursion"
	WfInput.touch_provider = touch_state            # MOB-001: the stick, the look drag and the contextual buttons on a touch device
	tree_exiting.connect(func(): WfInput.touch_provider = Callable(); WfInput.release_touch())
	WfWebPage.scene("interior", "shift" if WfSession.on_shift else "")
	WfSession.keeping.connect(_keep_in_session)
	WfSession.enter("interior", ship, _place_of_the_body)
	if start_mode == "EVA_AIRLOCK":
		say(WfInspection.back_inside_line())
	elif not WfSession.arrived_from.is_empty():
		say(WfSession.arrival_line())
	elif WfFirstShift.under_way() and WfSession.worker.get("done", {}).is_empty():
		say(WfFirstShift.welcome())
	set_view = WfSetView.new(self, by_name)
	add_child(set_view)
	thing_marks = WfThingMarks.over(layer, WfThingsAboard.new(self), camera, marks_obstacles)
	if not set_view.active:
		WfInput.begin("interior")                        # CTRL-001: the controls setup opens first if Move forward, run or jump has no key yet
	print("WF_EXCURSION ready")                      # the web check waits for this line
	if "--check-excursion" in OS.get_cmdline_user_args():
		check = WfExcursionCheck.new()       # held: a RefCounted nobody holds is freed at its first await
		check.run(self)
	elif "--check-locomotion" in OS.get_cmdline_user_args():
		loco_check = WfLocomotionCheck.new()
		loco_check.run(self)
	elif "--check-systems" in OS.get_cmdline_user_args():
		systems_check = WfSystemsCheck.new()
		systems_check.run(self)
	elif "--check-deadship" in OS.get_cmdline_user_args():
		deadship_check = WfDeadshipCheck.new()
		deadship_check.run(self)
	elif "--check-airflow" in OS.get_cmdline_user_args():
		airflow_check = WfAirflowCheck.new()
		airflow_check.run(self)
	elif "--check-shared-air" in OS.get_cmdline_user_args():
		shared_air_check = WfSharedAirCheck.new()
		shared_air_check.run(self)
	elif "--check-ship-ops" in OS.get_cmdline_user_args():
		ship_ops_check = WfShipOpsCheck.new()
		ship_ops_check.run(self)
	elif "--check-helm" in OS.get_cmdline_user_args():
		helm_check = WfHelmLookoutCheck.new()
		helm_check.run(self)
	elif "--check-refuge-store" in OS.get_cmdline_user_args():
		refuge_store_check = WfRefugeStoreCheck.new()
		refuge_store_check.run(self)
	elif "--check-mentor" in OS.get_cmdline_user_args():
		mentor_check = WfMentorCheck.new()
		mentor_check.run(self)
	elif "--check-crew-routines" in OS.get_cmdline_user_args():
		crew_routines_check = WfCrewRoutinesCheck.new()
		crew_routines_check.run(self)
	elif "--check-lap" in OS.get_cmdline_user_args():
		lap_check = WfLapCheck.new()
		lap_check.run(self)
	elif "--check-bays" in OS.get_cmdline_user_args():
		bays_check = WfBaysCheck.new()
		bays_check.run(self)
	elif "--check-living-rooms" in OS.get_cmdline_user_args():
		living_rooms_check = WfLivingRoomsCheck.new()
		living_rooms_check.run(self)
	elif "--check-return" in OS.get_cmdline_user_args():
		return_check = WfReturnCheck.new()
		return_check.run(self)
	elif "--check-forward" in OS.get_cmdline_user_args():
		forward_check = WfForwardCheck.new()
		forward_check.run(self)
	elif "--check-worker" in OS.get_cmdline_user_args():
		worker_check = WfWorkerCheck.new()
		worker_check.run(self)
	if "--check-shared-ship" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfSharedShipCheck") == null:
		var shared_check := WfSharedShipCheck.new()
		shared_check.name = "WfSharedShipCheck"
		get_tree().root.add_child.call_deferred(shared_check)
	if "--check-kept-views" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfKeptViewsCheck") == null:
		var kept_check := WfKeptViewsCheck.new()
		kept_check.name = "WfKeptViewsCheck"
		get_tree().root.add_child.call_deferred(kept_check)
	if "--check-inspection" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfInspectionCheck") == null:
		inspection_check = WfInspectionCheck.new()
		inspection_check.name = "WfInspectionCheck"
		get_tree().root.add_child.call_deferred(inspection_check)
	if "--check-journey" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfJourneyCheck") == null:
		var journey_check := WfJourneyCheck.new()
		journey_check.name = "WfJourneyCheck"
		get_tree().root.add_child.call_deferred(journey_check)
	if "--check-visit" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfVisitCheck") == null:
		var visit_check := WfVisitCheck.new()
		visit_check.name = "WfVisitCheck"
		get_tree().root.add_child.call_deferred(visit_check)
	if "--check-flight-exercises" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfFlightExercisesCheck") == null:
		var exercises_check := WfFlightExercisesCheck.new()
		exercises_check.name = "WfFlightExercisesCheck"
		get_tree().root.add_child.call_deferred(exercises_check)
	if "--check-assignments" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfAssignmentsCheck") == null:
		var assignments_check := WfAssignmentsCheck.new()
		assignments_check.name = "WfAssignmentsCheck"
		get_tree().root.add_child.call_deferred(assignments_check)
	if "--check-storm-practice" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfStormPracticeCheck") == null:
		var storm_check := WfStormPracticeCheck.new()
		storm_check.name = "WfStormPracticeCheck"
		get_tree().root.add_child.call_deferred(storm_check)
	if "--check-first-shift" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfFirstShiftCheck") == null:
		var first_shift_check := WfFirstShiftCheck.new()
		first_shift_check.name = "WfFirstShiftCheck"
		get_tree().root.add_child.call_deferred(first_shift_check)
	if "--check-airlock" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfAirlockCheck") == null:
		var passage_check := WfAirlockCheck.new()
		passage_check.name = "WfAirlockCheck"
		get_tree().root.add_child.call_deferred(passage_check)
	if "--check-suit-room" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfSuitRoomCheck") == null:
		var suit_room_check := WfSuitRoomCheck.new()
		suit_room_check.name = "WfSuitRoomCheck"
		get_tree().root.add_child.call_deferred(suit_room_check)
	if "--check-loop" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfLoopCheck") == null:
		var loop_check := WfLoopCheck.new()
		loop_check.name = "WfLoopCheck"
		get_tree().root.add_child.call_deferred(loop_check)
	if "--check-sound" in OS.get_cmdline_user_args() and get_tree().root.get_node_or_null("WfSoundCheck") == null:
		var sound_check := WfSoundCheck.new()
		sound_check.name = "WfSoundCheck"
		get_tree().root.add_child.call_deferred(sound_check)

## The model's own name of a drawn mesh of the package.
func source_name(mesh: Node) -> String:
	for record in manifest["nodes"]:
		if record["node"] == str(mesh.name).get_slice(".", 0):
			return record["source_name"]
	return str(mesh.name)

# ---- package ---------------------------------------------------------------------------------------------------------------------------------

func _collect(node: Node, out: Dictionary) -> void:
	out[str(node.name)] = node
	for child in node.get_children():
		_collect(child, out)

func _mechanisms(by_name: Dictionary) -> void:
	# One pivot per ring and drum at its exported pivot (boarding.gd): the meshes each carries keep their placement when reparented.
	var mech: Dictionary = manifest["induction"]["mechanisms"]
	for group in ["rotors", "drums"]:
		for id in mech[group]:
			var b: Dictionary = mech[group][id]
			var pivot := ship.get_node_or_null(NodePath(str(id).validate_node_name())) as Node3D
			if pivot == null:
				pivot = Node3D.new()
				pivot.name = id
				pivot.position = Vector3(b["pivot_runtime_m"][0], b["pivot_runtime_m"][1], b["pivot_runtime_m"][2])
				ship.add_child(pivot)
			pivot.basis = Basis.IDENTITY
			var axis := Vector3(b["axis_runtime"][0], b["axis_runtime"][1], b["axis_runtime"][2]).normalized()
			frames[id] = {"node": pivot, "rest": pivot.position, "axis": axis, "angle": 0.0, "rate": float(b.get("rad_per_s", 0.0))}
	frames["STATIONARY"] = {"node": ship, "rest": Vector3.ZERO, "axis": Vector3.RIGHT, "angle": 0.0, "rate": 0.0}
	for k in 2:
		var cx: float = dyn["rings"][k]["centre_x_m"]
		for id in mech["rotors"]:
			if absf(float(mech["rotors"][id]["pivot_runtime_m"][0]) - cx) < 0.01:
				ring_ids[k] = id
		for id in mech["drums"]:
			if str(mech["drums"][id].get("rotor", "")) == ring_ids[k]:
				drum_ids[k] = id
	var members := {}
	for record in manifest["nodes"]:
		if record.has("frame") and by_name.has(record["node"]):
			by_name[record["node"]].reparent(frames[record["frame"]]["node"], true)
		if record.has("closure"):
			members[record["closure"]] = members.get(record["closure"], []) + [record["node"]]
	_corridor_fittings(frames[ring_ids[0]])
	for name in mech["closures"]:
		var b: Dictionary = mech["closures"][name]
		var f: Dictionary = frames[b["frame"]]
		var pivot := Node3D.new()
		pivot.name = name + "_Pivot"
		f["node"].add_child(pivot)
		var base := Vector3.ZERO
		var axis := Vector3.ZERO
		if b["kind"] == "turn":
			base = Vector3(b["pivot_runtime_m"][0], b["pivot_runtime_m"][1], b["pivot_runtime_m"][2]) - f["rest"]
			axis = Vector3(b["axis_runtime"][0], b["axis_runtime"][1], b["axis_runtime"][2]).normalized()
		pivot.position = base
		for node_name in members.get(name, []):
			by_name[node_name].reparent(pivot, true)
		# the snapshot shows every closure open; the excursion starts with them shut (normally closed)
		closures[name] = {"node": pivot, "binding": b, "axis": axis, "base": base, "value": 0.0, "target": 0.0}
	_apply_mechanisms()

func _circ_doors(by_name: Dictionary) -> void:
	# The package names its nodes by export id (WF_...); the rig names a door leaf by its source object, so map through the manifest.
	# (Looking the leaf up by its source name found nothing: E dropped the invisible collider and the leaf never moved, LOCO-003.)
	var by_source := {}
	for record in manifest["nodes"]:
		if by_name.has(record["node"]):
			by_source[str(record.get("source_name", ""))] = by_name[record["node"]]
	for k in 2:
		var c: Dictionary = stages["circuit"]["RING_" + "AB"[k]]
		for d in c["doors"]:
			var node: Node3D = by_source.get(str(d["name"]), by_name.get(str(d["name"])))
			if node == null:
				push_error("LOCO-003: circulation door %s has no leaf in the package" % d["id"])
			circ_doors[d["id"]] = {"node": node, "rest": node.position if node != null else Vector3.ZERO, "travel": float(d["travel_m"]),
				"value": 0.0, "target": 0.0, "collider": null, "rec": d, "ring": k}
	bay_fronts = WfBayFronts.new(self, by_source)

const SIGN_GROUP := "door_signs"
const SIGN_FONT_PX := 48
const SIGN_LETTER_M := 0.0016
const SIGN_WIDEST_M := 0.74
const SIGN_PLATE := Color(0.045, 0.055, 0.07)
const SIGN_LINE := Color(1.0, 0.62, 0.16)
const SIGN_TEXT := Color(0.96, 0.97, 0.98)

## A sign plate over each circulation door, on both faces, naming the room the door leads to. Carried by the ring. The trainings' texts
## speak of the compartments by their code, so there the plates show the codes.
func _door_signs() -> void:
	for id in circ_doors:
		var rec: Dictionary = circ_doors[id]["rec"]
		var f: Dictionary = frames[ring_ids[int(circ_doors[id]["ring"])]]
		var c := WfLine.g(rec["centre_m"])
		var up := Vector3(0.0, c.y - f["rest"].y, c.z - f["rest"].z).normalized() * -1.0
		var n := WfLine.g(rec["axes"][2]).normalized()
		var top := c + up * (float(rec["half_m"][1]) + 0.14)
		var pair: Array = rec["between"]
		for side in 2:
			var z: Vector3 = n if side == 0 else -n
			var text := "%s  >  %s" % [pair[1 - side], pair[side]] if training_requested() else _beyond(id, side)
			var plate := _sign_plate(text)
			plate.transform = Transform3D(Basis(up.cross(z), up, z).orthonormalized(), top + z * 0.08 - f["rest"])
			f["node"].add_child(plate)

const LADDER_SIGN_UP_M := 1.95
const LADDER_SIGN_BEFORE_THE_CLIMBER_M := 0.56
const LADDER_SIGN_SCALE := 0.6
const SHUT_LADDER_NEAR_M := 0.6

func _shut_ladder_signs() -> void:
	if training_requested():
		return
	for k in 2:
		var f: Dictionary = frames[ring_ids[k]]
		for ladder in WfDeckWay.shut_ladders(self, k):
			var foot: Vector3 = ladder["foot"]
			var out: Vector3 = ladder["faces"]
			var up := -Vector3(0.0, foot.y, foot.z).normalized()
			var plate := _sign_plate("Hatch shut")
			plate.transform = Transform3D(Basis(up.cross(out), up, out).orthonormalized().scaled(Vector3.ONE * LADDER_SIGN_SCALE), foot + up * LADDER_SIGN_UP_M - out * LADDER_SIGN_BEFORE_THE_CLIMBER_M - f["rest"])
			f["node"].add_child(plate)

func _at_a_shut_ladder() -> bool:
	return WfDeckWay.shut_ladders(self, WfFrames.ring_index(walk_zone)).any(func(ladder): return actor.global_position.distance_to(ladder["foot"]) < SHUT_LADDER_NEAR_M)

func _beyond(door_id: String, side: int) -> String:
	var d: Dictionary = circ_doors[door_id]
	return WfRooms.beyond(stages["circuit"]["RING_" + "AB"[int(d["ring"])]], d["rec"]["between"], side)

## The room behind a door for the body standing at it.
func _room_behind(door_id: String) -> String:
	var rec: Dictionary = circ_doors[door_id]["rec"]
	var from_door := actor.global_position - WfLine.g(rec["centre_m"])
	return _beyond(door_id, 0 if from_door.dot(WfLine.g(rec["axes"][2])) > 0.0 else 1)

func _sign_plate(text: String) -> Node3D:
	var root := Node3D.new()
	root.add_to_group(SIGN_GROUP)
	var natural_m := ThemeDB.fallback_font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, SIGN_FONT_PX).x * SIGN_LETTER_M
	var fit := minf(1.0, (SIGN_WIDEST_M - 0.08) / maxf(natural_m, 0.01))
	var width := natural_m * fit + 0.08
	for part in [[Vector3(width, 0.13, 0.012), Vector3.ZERO, SIGN_PLATE], [Vector3(width, 0.01, 0.014), Vector3(0, -0.06, 0), SIGN_LINE]]:
		var mi := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = part[0]
		mi.mesh = box
		mi.position = part[1]
		mi.material_override = _sign_material(part[2])
		root.add_child(mi)
	var label := Label3D.new()
	label.text = text
	label.font_size = SIGN_FONT_PX
	label.pixel_size = SIGN_LETTER_M * fit
	label.outline_size = 0
	label.modulate = SIGN_TEXT
	label.position = Vector3(0, 0.006, 0.009)
	root.add_child(label)
	return root

var _sign_materials := {}
func _sign_material(c: Color) -> StandardMaterial3D:
	if not _sign_materials.has(c):
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.albedo_color = c
		_sign_materials[c] = m
	return _sign_materials[c]

const BAND_COLORS := [Color(0.05, 0.50, 1.0), Color(0.50, 0.22, 1.0)]

func _outward_at(opening: Dictionary) -> Vector3:
	var th := deg_to_rad(float(opening["theta_deg"]))
	return Vector3(0, sin(th), -cos(th))

func _ring_opening(k: int) -> Dictionary:
	for o in stages["trunk"]["openings"]:
		if str(o["name"]) == "Crew_Port_%d_%d" % [k + 1, _sector(k)]:
			return o
	return {}

## The middle of ring k's opening in the trunk wall.
func opening_point(k: int) -> Vector3:
	var o := _ring_opening(k)
	return Vector3(float(o["x_m"]), 0, 0) + _outward_at(o) * float(stages["trunk"]["clear_radius_m"])

## Each ring's opening in the trunk wears a band and a name in that ring's colour, the same as on the ship map.
func _opening_bands() -> void:
	var wall_m := float(stages["trunk"]["clear_radius_m"]) - 0.015
	for k in 2:
		var o := _ring_opening(k)
		var centre := Vector3(float(o["x_m"]), 0, 0)
		var outward := _outward_at(o)
		var across := Vector3.RIGHT.cross(outward)
		var r := minf(float(o["radius_m"]), wall_m * 0.98)
		var rim := []
		for i in 48:
			var a := TAU * i / 48.0
			var side_m := r * sin(a)
			rim.append(centre + Vector3.RIGHT * r * cos(a) + across * side_m + outward * sqrt(wall_m * wall_m - side_m * side_m))
		var band := MeshInstance3D.new()
		band.name = "Opening_Band_" + "AB"[k]
		band.mesh = WfShipMap.tube_mesh(rim, 0.032, true)
		band.material_override = _sign_material(BAND_COLORS[k])
		world.add_child(band)
		var tag := Label3D.new()
		tag.text = "Ring %s" % "AB"[k]
		tag.font_size = 48
		tag.pixel_size = 0.0022
		tag.outline_size = 12
		tag.modulate = WfShipHologram.RINGS[k]
		tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		tag.position = centre + outward * wall_m * 0.8
		world.add_child(tag)

func _apply_mechanisms() -> void:
	for id in frames:
		if id != "STATIONARY":
			frames[id]["node"].basis = Basis(frames[id]["axis"], frames[id]["angle"])
			WfShipSkin.turn(id, frames[id]["angle"] * frames[id]["axis"].x)
	for name in closures:
		var c: Dictionary = closures[name]
		if c.get("shown_value") == c["value"]:
			continue
		c["shown_value"] = c["value"]
		var b: Dictionary = c["binding"]
		if b["kind"] == "slide":
			var d: Array = b["closed_offset_runtime_m"]
			c["node"].position = c["base"] + Vector3(d[0], d[1], d[2]) * (1.0 - c["value"])
		else:
			c["node"].basis = Basis(c["axis"], float(b["closed_angle_rad"]) * (1.0 - c["value"]))
	for id in circ_doors:
		var d: Dictionary = circ_doors[id]
		if d["node"] != null and d.get("shown_value") != d["value"]:
			d["shown_value"] = d["value"]
			d["node"].position = d["rest"] + Vector3(-d["travel"] * d["value"], 0, 0)

# ---- colliders ------------------------------------------------------------------------------------------------------------------------------

func _corridor_fittings(ring: Dictionary) -> void:
	if WfTrial.on("dense-corridor"):
		corridor_fittings = WfCorridorFittings.build(ring["node"], ring["rest"], FITTINGS_NEED)

func _build_world() -> void:
	var open := ["Crew_Connector_Dock_Primary"]
	for k in 2:
		open.append("Crew_Port_%d_%d" % [k + 1, int(stages["circuit"]["RING_" + "AB"[k]]["landing_sector"])])
	builder.trunk(stages["trunk"], open)
	builder.hatch_frames(stages["trunk"].get("hatch_frames", []))
	for hh in stages["trunk"]["handholds"]:
		var h := WfHandhold.new()
		h.anchor_id = str(hh["anchor_id"])
		h.seg_a = WfLine.g(hh["rail_start"])
		h.seg_b = WfLine.g(hh["rail_end"])
		h.anchor_local = (h.seg_a + h.seg_b) * 0.5
		h.collision_layer = 0                 # a grip anchor only: the rail itself is too thin to matter to the capsule
		h.collision_mask = 0
		world.add_child(h)
		handholds.append(h)
	hatch_colliders = builder.boarding(stages["boarding"], float(stages["trunk"]["clear_radius_m"]))
	for h in stages["boarding"]["hatches"]:
		hatch[h["id"]] = {"value": 0.0, "target": 0.0, "gate": [float(h["s"][0]), float(h["s"][1])], "kind": h["kind"]}
	access_patch[0] = builder.access(stages["access"])
	access_patch[1] = builder.access(stages["access_b"])
	for k in 2:
		var doors := builder.circuit(stages["circuit"]["RING_" + "AB"[k]])
		for id in doors:
			circ_doors[id]["collider"] = doors[id]
	bay_fronts.build(builder)
	_closure_colliders()

## Colliders follow the closures: shut (any part not fully open) blocks.
func _closure_colliders() -> void:
	for id in hatch:
		WfExcursionBuild.set_enabled(hatch_colliders[id], hatch[id]["value"] < 0.999)
	for k in 2:
		var v: WfVestibule = vest[k] if vest.size() > k else null
		var port_open: bool = closures.get(_port_gate(k), {"value": 0.0})["value"] >= 0.999
		var door_open: bool = closures.get(_drum_door(k), {"value": 0.0})["value"] >= 0.999 and closures.get(_tube_hatch(k), {"value": 0.0})["value"] >= 0.999
		for b in access_patch[k]["port"]:
			WfExcursionBuild.set_enabled(b, not port_open)
		for b in access_patch[k]["door"]:
			WfExcursionBuild.set_enabled(b, not door_open)
	for id in circ_doors:
		var d: Dictionary = circ_doors[id]
		if d["collider"] != null:
			WfExcursionBuild.set_enabled(d["collider"], d["value"] < 0.999)

func _sector(k: int) -> int:
	return int(stages["circuit"]["RING_" + "AB"[k]]["landing_sector"])

func _port_gate(k: int) -> String:
	return "Crew_Port_%d_%d_Gate" % [k + 1, _sector(k)]

func _drum_door(k: int) -> String:
	return "Crew_Vestibule_%d_Door_%d" % [k + 1, _sector(k)]

func _tube_hatch(k: int) -> String:
	return "Crew_Tube_%d_%d_Hatch" % [k + 1, _sector(k)]

func _sector_leaf(k: int) -> String:
	return "Sector_Hatch_Leaf_%d_%d" % [k + 1, _sector(k)]

# ---- lines ------------------------------------------------------------------------------------------------------------------------------------

func _build_lines() -> void:
	var dt := 1.0 / Engine.physics_ticks_per_second
	var b: Dictionary = stages["boarding"]
	var L := WfLine.new()
	L.id = "BOARD"
	for q in b["line"]:
		L.add(WfLine.g(q["p"]), WfLine.g(q["up"]), str(q["phase"]), float(q["s_m"]))
		if q.has("junction"):
			L.marks[q["junction"]] = float(q["s_m"])
	for c in b["coasts_s_m"]:
		L.coasts.append([float(c[0]), float(c[1])])
	for h in b["hatches"]:
		L.gates.append({"id": h["id"], "s": [float(h["s"][0]), float(h["s"][1])]})
	L.finish(dt)
	lines["BOARD"] = L
	WfHelmVisit.add_line(self, dt)
	if not WfAirlockVisit.package().is_empty():
		WfAirlockVisit.add_line(self, WfAirlockVisit.package(), dt)
	for k in 2:
		lines["ACCESS_" + "AB"[k]] = _access_line(k, dt)

func _access_line(k: int, dt: float) -> WfLine:
	var a: Dictionary = stages["access" if k == 0 else "access_b"]
	var t: Dictionary = stages["tube" if k == 0 else "tube_b"]
	var L := WfLine.new()
	L.id = "ACCESS_" + "AB"[k]
	L.zone = "RING_" + "AB"[k]
	for q in a["line"]:
		L.add(WfLine.g(q["p"]), WfLine.g(q["up"]), str(q["phase"]), float(q["s_m"]))
	for c in a.get("coasts_s_m", []):
		L.coasts.append([float(c[0]), float(c[1])])
	L.marks["port"] = float(a["port_s_m"])
	L.marks["hold"] = float(a["hold_s_m"])
	L.marks["run"] = float(a["run_s_m"])
	# the tube's radial run down to the landing well's deck (body_tour.build_tube): the climber line from the run top to standing on the deck
	var top: Vector3 = L.p[-1]
	var axis0 := WfLine.g(t["axis_m"][0])
	var axis1 := WfLine.g(t["axis_m"][1])
	var out := (axis1 - axis0).normalized()
	var cx: float = dyn["rings"][k]["centre_x_m"]
	var centre := Vector3(cx, 0, 0)
	var floor_r: float = dyn["rings"][k]["floor_radius_m"]
	var prof: Dictionary = dyn["profiles"]["human_iva"]
	var bottom: Vector3 = top + out * ((floor_r - float(prof["height_m"]) * 0.5 - 0.01) - (top - centre).dot(out))
	L.add(bottom, -out, "run", float(L.s[-1]) + (bottom - top).length())
	L.marks["deck"] = L.length()
	L.finish(dt)
	return L

# ---- the trainee --------------------------------------------------------------------------------------------------------------------------------

func _spawn() -> void:
	actor = WfCrewBody.new()
	actor.configure(dyn, "human_iva", field)
	actor.collision_layer = LAYER
	actor.collision_mask = LAYER
	world.add_child(actor)
	for ch in actor.get_children():
		if ch is MeshInstance3D:
			ch.visible = false
	add_child(view_root)
	view_root.add_child(camera)
	camera.near = NEAR_M
	camera.far = 2000.0
	camera.current = true
	lamp.omni_range = 9.0
	lamp.light_energy = HEADLAMP_ENERGY
	camera.add_child(lamp)
	_character()
	view_root.add_child(body_vis)
	enter_line("BOARD", 0.0)
	# start looking down the boarding line (toward the tunnel and Wayfarer)
	var d := ref_basis().inverse() * line.tangent(0.0)
	yaw = atan2(-d.x, -d.z)
	pitch = asin(clampf(d.y, -1.0, 1.0))

## LOCO-001: the trainee's visible body is the newcomer MPFB character (generated/characters, characters.json); the capsule stays the
## physics body and is never drawn. A missing character is reported on screen and to the page, not replaced by a proxy.
func _character() -> void:
	var meta_path := "res://generated/characters/characters.json"
	var meta: Dictionary = {}
	if FileAccess.file_exists(meta_path):
		meta = JSON.parse_string(FileAccess.get_file_as_string(meta_path))
	loco_params = meta.get("locomotion", {})
	var who := str(loco_params.get("player", "newcomer"))
	char_rig = WfCharacterRig.new()
	char_rig.name = "Trainee"
	if not char_rig.setup("res://generated/characters/%s.glb" % who, meta.get("characters", {}).get(who, {})):
		push_warning("LOCO-001: the trainee character is missing from this package (%s)" % char_rig.missing)
		var tag := Label3D.new()
		tag.text = "CHARACTER MISSING: %s\n(run python3 tools/workflow.py characters, then runtime-export)" % char_rig.missing
		tag.font_size = 28
		tag.pixel_size = 0.002
		tag.position = Vector3(0, 1.9, 0)
		tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		tag.modulate = Color(1.0, 0.35, 0.25)
		body_vis.add_child(tag)
	body_vis.add_child(char_rig)
	if char_rig.ok and not char_rig.enable_gait():                # LOCO-003: idle / walk / run as one speed-indexed, phase-synced blend
		push_warning("LOCO-003: no gait tree (idle, walk or run clip missing): clips crossfade by speed")
	loco = WfLocomotion.new(actor, char_rig, loco_params)
	if char_rig.ok:
		for skeleton: Skeleton3D in char_rig.find_children("*", "Skeleton3D", true, false):
			arm_clearance = WfArmClearance.new()
			skeleton.add_child(arm_clearance)

## LOCO-001 development start: the trainee stands on ring A's deck at the foot of its crew-tube ladder (the landing in the landing sector),
## Wayfarer undocked in COAST with both rings at 4 rpm, ring A's transfer drum synchronized and open to its tube, as the full excursion
## leaves them on arrival. The field is the ring frame's (WfFrameField RING_A, COAST): about 0.50 g at the deck from the rotation, with
## Coriolis; no other gravity exists. The ladder (E) leads back up into the full excursion.
func _ring_start(k0 := 0, place := {}) -> void:
	var ring := "RING_" + "AB"[k0]
	ctl = WfModeController.new(dyn, WfFrameField.new(dyn, "SHIP", "DOCKED"), "COAST")
	# WF-6: the rings' phase follows the session clock, so the spin the worker sees outside continues across a perspective switch
	for k in 2:
		frames[ring_ids[k]]["angle"] = fposmod(float(frames[ring_ids[k]]["rate"]) * WfSession.clock_s, TAU)
	station_offset = 1.0
	station_target = 1.0
	var w: float = ctl.omega_full(k0)
	vest[k0].drum_w = w
	vest[k0].closures = {"STATIONARY": true, "RING": false}
	drum[k0] = {"mode": "SYNCED", "to": "RING", "t": 0.0, "from": 0.0}
	for n in [_drum_door(k0), _tube_hatch(k0), _sector_leaf(k0)]:
		if closures.has(n):
			closures[n]["value"] = 1.0
			closures[n]["target"] = 1.0
	progress[ring]["boarded"] = true
	var L: WfLine = lines["ACCESS_" + "AB"[k0]]
	enter_line(L.id, L.length())
	enter_walk(ring)
	spawn_at = _landing_stand(0)
	# out of the landing well (its chase leaves little headroom) onto the passage at the well's mouth, feet on the deck, facing along the
	# circuit: the same point the excursion's walk leaves the well by
	var c: Dictionary = stages["circuit"][ring]
	var left_at := WfWalkPlace.vector(place, "at")
	var stand := _landing_stand(k0)
	if left_at != Vector3.INF:
		var on_the_circuit := _feet_on(WfWalkPlace.free_spot(self, k0, left_at))
		if left_at.distance_to(on_the_circuit) < left_at.distance_to(stand):
			stand = on_the_circuit
	_stand_at(stand)
	view_out = true
	var nxt := WfLine.g(c["circuit_m"][1]) - actor.global_position if left_at == Vector3.INF else WfWalkPlace.vector(place, "heading")
	nxt -= loco.deck_up() * nxt.dot(loco.deck_up())
	loco.heading = nxt.normalized() if nxt.length() > 0.1 else loco.deck_up().cross(Vector3.RIGHT).normalized()
	var dv := ref_basis().inverse() * loco.heading
	yaw = atan2(-dv.x, -dv.z)
	pitch = STANDING_VIEW_PITCH
	_last_pos = Vector3.ZERO
	_closure_colliders()
	_apply_mechanisms()
	_log("ring_start", {"pos": _vec(actor.global_position)})

## Upright on the deck there: a capsule left lying in another part of the ring's attitude reaches through the walls beside it.
func _stand_at(place: Vector3) -> void:
	var up := -Vector3(0, place.y, place.z).normalized()
	actor.global_transform = Transform3D(Basis(Vector3.RIGHT, up, Vector3.RIGHT.cross(up)), place)
	actor.linear_velocity = Vector3.ZERO
	actor.angular_velocity = Vector3.ZERO
	PhysicsServer3D.body_set_state(actor.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, actor.global_transform)
	PhysicsServer3D.body_set_state(actor.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, Vector3.ZERO)
	PhysicsServer3D.body_set_state(actor.get_rid(), PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY, Vector3.ZERO)
	_last_stand = place

const THROUGH_THE_DECK_M := 0.3
var _last_stand := Vector3.INF
var put_back := 0

func through_the_deck() -> bool:
	if move != "WALK":
		return false
	var outward := Vector2(actor.global_position.y, actor.global_position.z).length()
	return outward > float(stages["circuit"][walk_zone]["floor_radius_m"]) + THROUGH_THE_DECK_M

## No crew member can pass the deck, so a body beyond it goes back to where it last stood.
func _keep_inside_the_ring() -> void:
	if through_the_deck():
		put_back += 1
		_log("through_the_deck", {"pos": _vec(actor.global_position), "back_to": _vec(_last_stand)})
		_stand_at(_last_stand if _last_stand != Vector3.INF else _landing_stand(WfFrames.ring_index(walk_zone)))
		_last_pos = Vector3.ZERO
	elif actor.standing:
		_last_stand = actor.global_position

func _landing_stand(k: int) -> Vector3:
	var c: Dictionary = stages["circuit"]["RING_" + "AB"[k]]
	var mouth := WfLine.g(c["landing_m"][1])
	var axis_pt := Vector3(mouth.x, 0, 0)
	return axis_pt + (mouth - axis_pt).normalized() * (float(c["floor_radius_m"]) - _feet_below_centre_m())

func _feet_on(deck: Vector3) -> Vector3:
	return deck - Vector3(0, deck.y, deck.z).normalized() * _feet_below_centre_m()

func _feet_below_centre_m() -> float:
	return float(actor.profile["height_m"]) * 0.5 + 0.01

## The room a new visit asks for with its address or --room=A1, else the place `kept`.
func room_requested(kept: Dictionary) -> Dictionary:
	var room := WfWebPage.start_room() if WfSession.perspective == "" else ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--room="):
			room = a.trim_prefix("--room=")
	var middle := WfDeckWay.room_middle(self, 0, int(room.right(1))) if room != "" else Vector3.INF
	if middle == Vector3.INF:
		return kept
	var spot := WfWalkPlace.free_spot(self, 0, middle)
	return {"on": "RING_A", "at": [spot.x, spot.y, spot.z], "heading": [0.0, spot.z, -spot.y]}

## Where the session last had the visitor in the walk; without such a place, or on a shift that has not come that far, ring A's landing.
func _start_where_left() -> void:
	var place: Dictionary = {} if training_requested() else room_requested(WfSession.walk)
	var at := str(place.get("on", "RING_A"))
	var shift_in_the_trunk: bool = (WfSession.worker.get("done", {}) as Dictionary).has("trunk")
	if shift_requested() and not WfInspection.complete() and at != "RING_A" and not (shift_in_the_trunk and at in ["RAIL", "HELM", WfAirlockVisit.LINE_ID]):
		_ring_start()
	elif at.begins_with("RING_"):
		_ring_start(WfFrames.ring_index(at), place)
	elif at == "HELM":
		_trunk_at("HELM", lines[WfHelmVisit.LINE_ID].length())
	elif at == WfAirlockVisit.LINE_ID and airlock_visit != null:
		arrival.take_over()
		_trunk_at(at, lines[at].length())
	elif at == WfAirlockVisit.LINE_ID:
		_ring_start()
	else:
		_trunk_at("BOARD", float(place["s"]))

func _place_of_the_body():
	return actor.global_position if is_instance_valid(actor) and actor.is_inside_tree() else null

var _resting := {}
var _velocity_kept := Vector3.ZERO

func shows_another_place() -> bool:
	return set_view.active or not _remote_picture.is_empty()

func park() -> void:
	set_view.leave()
	ending.close()
	if mentor != null:
		mentor.set_aside()
	if see_through != null:
		see_through.show_all()
	own_materials.take_off()
	view_root.reparent(self, false)
	for part in WfSession.views.hung_on_the_ship():
		_resting[part] = [part.visible, part.process_mode]
		part.visible = false
		part.process_mode = Node.PROCESS_MODE_DISABLED
	_velocity_kept = actor.ladder_v if move == "LINE" else actor.linear_velocity

func resume() -> void:
	own_materials.put_on()
	for part in _resting:
		if is_instance_valid(part):
			part.visible = _resting[part][0]
			part.process_mode = _resting[part][1]
	_resting.clear()
	if ctl.spin_frac > 0.0:
		for k in 2:
			frames[ring_ids[k]]["angle"] = fposmod(float(frames[ring_ids[k]]["rate"]) * WfSession.clock_s, TAU)
	_apply_mechanisms()
	PhysicsServer3D.body_set_state(actor.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, actor.global_transform)
	actor.linear_velocity = _velocity_kept
	_last_pos = Vector3.ZERO
	camera.make_current()
	WfInput.context = "excursion"
	WfInput.touch_provider = touch_state
	var through_the_airlock: bool = WfSession.walk.get("on", "") == WfAirlockVisit.LINE_ID and airlock_visit != null
	if through_the_airlock:
		airlock_visit.suiting = false
		arrival.take_over()
		if airlock_visit.on_the_way():
			airlock_visit.arrive(ls)
		else:
			_trunk_at(WfAirlockVisit.LINE_ID, lines[WfAirlockVisit.LINE_ID].length())
	if WfSession.walk.get("on", "") == WfHelmVisit.LINE_ID and not (move == "LINE" and line.id == WfHelmVisit.LINE_ID):
		_trunk_at(WfHelmVisit.LINE_ID, lines[WfHelmVisit.LINE_ID].length())
	_come_back_to_the_exit_room()
	var inspecting := WfInspection.wants_airlock()
	if inspecting:
		start_mode = "EVA_AIRLOCK"
		if not through_the_airlock:
			_trunk_start("EVA_AIRLOCK")
		WfInspection.on_interior()
	_explore_once_the_shift_is_over()
	WfWebPage.scene("interior", "shift" if WfSession.on_shift else "")
	if mentor != null:
		mentor.come_back()
	WfSession.enter("interior", ship, _place_of_the_body)
	say(WfInspection.back_inside_line() if inspecting else WfSession.arrival_line())
	WfInput.begin("interior")
	print("WF_EXCURSION ready")

func _come_back_to_the_exit_room() -> void:
	if ring_places == null:
		return
	if WfSession.walk.get(WfRingExitRoom.CAME_IN, false) and move != "WALK":
		_ring_start(0, WfSession.walk)
	ring_places.arrive()

func _explore_once_the_shift_is_over() -> void:
	if worker == null or tour != null or WfFirstShift.under_way():
		return
	if WfSession.on_shift and not WfInspection.complete():
		return
	_start_exploring()
	WfSession.on_shift = false

func _keep_in_session() -> void:
	if actor == null or not actor.is_inside_tree() or _training():
		return
	WfSession.walk = WfWalkPlace.of(self)
	if tour != null:
		WfSession.habitat["tour"] = tour.kept()
	if mentor != null:
		mentor.keep_in_session()

## WF-7 (#91): in the stationary trunk with Wayfarer in COAST, held on the rail: at the EVA airlock's node (back in from the inspection)
## or at the work station (the inspection check). The rings' phase follows the session clock, as on the ring start.
func _trunk_start(kind: String) -> void:
	if kind == "EVA_AIRLOCK" and airlock_visit != null and WfSession.walk.get("on", "") == WfAirlockVisit.LINE_ID:
		arrival.take_over()
		_trunk_at(WfAirlockVisit.LINE_ID, lines[WfAirlockVisit.LINE_ID].length())
		return
	var x := airlock_x - WfInspection.AIRLOCK_REACH_X_M + 0.5
	if kind == "TRUNK_STATION":
		for o in stages["trunk"]["openings"]:
			if str(o["name"]) == WfWorker.STATION_PORT:
				x = float(o["x_m"])
	_trunk_at("BOARD", lines["BOARD"].nearest_s(Vector3(x, 0, 0)))

func _trunk_at(line_id: String, s0: float, mode := "COAST") -> void:
	ctl = WfModeController.new(dyn, WfFrameField.new(dyn, "SHIP", "DOCKED"), mode)
	for k in 2:
		frames[ring_ids[k]]["angle"] = fposmod(float(frames[ring_ids[k]]["rate"]) * WfSession.clock_s, TAU)
	station_offset = 1.0
	station_target = 1.0
	progress["RING_A"]["boarded"] = true
	if line_id == WfHelmVisit.LINE_ID:
		var hatch_to_the_helm: Dictionary = closures[stages["helm"]["closure"]]
		hatch_to_the_helm["value"] = 1.0
		hatch_to_the_helm["target"] = 1.0
	elif line_id == WfAirlockVisit.LINE_ID:
		s0 = airlock_visit.arrive(s0)
	enter_line(line_id, s0)
	var d := ref_basis().inverse() * line.tangent(ls)
	yaw = atan2(-d.x, -d.z)
	pitch = 0.0
	_last_pos = Vector3.ZERO
	_closure_colliders()
	_apply_mechanisms()
	_log("trunk_start", {"line": line_id, "s": snappedf(ls, 0.001), "pos": _vec(actor.global_position)})

## WF-7: the suit rack's tag at the trunk's EVA airlock connector (PROTOTYPE placement, as the work station's).
func _airlock_marker() -> void:
	if airlock_x == INF:
		return
	for o in stages["trunk"]["openings"]:
		if str(o["name"]) == WfInspection.AIRLOCK_OPENING:
			var th := deg_to_rad(float(o["theta_deg"]))
			var m := Label3D.new()
			m.text = "EVA AIRLOCK
suits · go outside"
			m.font_size = 40
			m.pixel_size = 0.0025
			m.modulate = Color(1.0, 0.82, 0.35)
			m.outline_size = 8
			m.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			m.position = Vector3(airlock_x - 0.6, 0, 0) + Vector3(0, sin(th), -cos(th)) * 0.45
			world.add_child(m)

## In the trunk's way to a room of its own (the helm, the EVA airlock), or null.
func _side_visit() -> Node3D:
	for visit in [helm_visit, airlock_visit, refuge_store]:
		if visit != null and visit.on_the_way():
			return visit
	return null

## WF-7: what Use does for the inspection now ("" when nothing): select it at the work station after check-in.
func inspection_use_label() -> String:
	if worker == null:
		return ""
	if not WfInspection.selected() and worker.complete() and worker.station_in_reach():
		return "Use · select inspection"
	return ""

func _inspection_use() -> String:
	match inspection_use_label():
		"Use · select inspection":
			say(WfInspection.select(WfEvaPkg.load_package()))
			return "select inspection"
	return ""

## TRAINING RESET (R): back to the ring A landing, standing still. A training aid, not a crew capability; counted.
func training_reset() -> void:
	if move != "WALK" or walk_zone != "RING_A":
		say("Training reset: walk back to ring A first (the reset only returns you to its landing).")
		return
	actor.global_position = spawn_at
	actor.linear_velocity = Vector3.ZERO
	PhysicsServer3D.body_set_state(actor.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, actor.global_transform)
	PhysicsServer3D.body_set_state(actor.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, Vector3.ZERO)
	_last_pos = Vector3.ZERO
	resets += 1
	_log("training_reset", {"n": resets})
	say("TRAINING RESET: back at the ring A landing (a training aid; counted %d)." % resets)

## snap: the body is already at the line's pose there (a line handover); otherwise (the ladder taken from the deck) the hands draw it onto
## the line at no more than the line's pace (_step_line), never by a jump.
func enter_line(id: String, s0: float, snap := true) -> void:
	line = lines[id]
	move = "LINE"
	ls = clampf(s0, 0.0, line.length())
	lv = 0.0
	forward_held = 0.0
	_climb_from = ""
	coasting = false
	var at := line.at(ls)
	if snap:
		actor.global_position = at[0]
	actor.linear_velocity = Vector3.ZERO
	actor.angular_velocity = Vector3.ZERO
	actor.walk_dir = Vector3.ZERO
	actor.on_ladder(Vector3.ZERO)
	actor.ladder_up = at[1]
	_clear_of_ladder = false
	_set_body_height(id)
	_field_for_line()
	_log("line", {"line": id, "s": snappedf(ls, 0.001)})

## Ring B's access is the tucked technique (excursion.tuck): the proxy capsule takes the line's body length there and unfolds on the run.
func _set_body_height(id: String) -> void:
	var h: float = actor.profile["height_m"]
	if id == WfHelmVisit.LINE_ID:
		h = float(stages["helm"]["body_height_m"])
	if id == WfAirlockVisit.LINE_ID:
		h = WfAirlockVisit.BODY_HEIGHT_M
	if refuge_store != null and refuge_store.has_line(id):
		h = WfRefugeStoreVisit.BODY_HEIGHT_M
	if id == "ACCESS_B" and stages["access_b"].get("tucked", false) and ls < float(lines[id].marks["run"]) - 1e-6:
		h = float(stages["access_b"]["body_height_m"])
	var r: float = WALK_RADIUS_M if _clear_of_ladder else float(actor.profile["radius_m"])
	for ch in actor.get_children():
		if ch is CollisionShape3D and ch.shape is CapsuleShape3D:
			var capsule := ch.shape as CapsuleShape3D
			if absf(capsule.height - h) > 1e-6:
				capsule.height = h
			if absf(capsule.radius - r) > 1e-6:
				capsule.radius = r
	actor.collision_mask = 0 if id in [WfHelmVisit.LINE_ID, WfAirlockVisit.LINE_ID] or refuge_store != null and refuge_store.has_line(id) else (LAYER | OBSTACLE_LAYER) if _clear_of_ladder else LAYER

## Off the ladder's foot the body stands among the rungs: it takes its walking width, and the fittings become solid, once it has stepped clear.
func _step_clear_of_ladder() -> void:
	var q := PhysicsShapeQueryParameters3D.new()
	var wide := CapsuleShape3D.new()
	wide.radius = WALK_RADIUS_M
	wide.height = float(actor.profile["height_m"])
	q.shape = wide
	q.transform = Transform3D(actor.global_transform.basis, actor.global_position)
	q.collision_mask = OBSTACLE_LAYER
	if get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty():
		_clear_of_ladder = true
		_set_body_height("")

func tucked() -> bool:
	for ch in actor.get_children():
		if ch is CollisionShape3D and ch.shape is CapsuleShape3D:
			return (ch.shape as CapsuleShape3D).height < float(actor.profile["height_m"]) - 1e-6
	return false

func enter_walk(zone: String) -> void:
	move = "WALK"
	_last_stand = Vector3.INF
	_clear_of_ladder = false
	walk_zone = zone
	actor.off_ladder()
	_set_body_height("")
	field.set_state(zone, "COAST")
	field.alpha = PackedFloat64Array([0.0, 0.0, 0.0])
	if loco != null:
		loco.axis_point = Vector3(float(dyn["rings"][WfFrames.ring_index(zone)]["centre_x_m"]), 0, 0)
	_log("walk", {"zone": zone, "pos": _vec(actor.global_position)})

func ring_index() -> int:
	if move == "WALK":
		return WfFrames.ring_index(walk_zone)
	return WfFrames.ring_index(line.zone)

## The field the line's body feels: the SHIP frame (zero in DOCKED and COAST), or on an access line the drum frame (the drum's fraction of the
## ring's spin, with its Euler term), which is the ring's own frame once synchronized.
func _field_for_line() -> void:
	if line.zone == "SHIP":
		field.set_state("SHIP", ctl.mode if ctl != null else "DOCKED")
		return
	var k := WfFrames.ring_index(line.zone)
	field.set_state(line.zone, "COAST")
	var w0 := WfFrames.ring_omega(dyn, k, "COAST")
	var rw: float = w0[0]
	var v: WfVestibule = vest[k] if vest.size() > k else null
	var frac := 0.0 if v == null or absf(rw) < 1e-12 else v.drum_w / rw
	var dfrac := 0.0 if v == null or absf(rw) < 1e-12 else v.alpha() / rw
	if ls > float(line.marks["hold"]) + 1e-6 and drum[k]["mode"] == "SYNCED":
		frac = 1.0
	field.w = WfFrames.mul(w0, frac)
	field.alpha = WfFrames.mul(w0, dfrac)

# ---- input ---------------------------------------------------------------------------------------------------------------------------------------

func _unhandled_input(e: InputEvent) -> void:
	if actor == null:
		return
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		return
	if e is InputEventMouseMotion and (Input.mouse_mode == Input.MOUSE_MODE_CAPTURED or e.button_mask & MOUSE_BUTTON_MASK_RIGHT):
		_turn_view(e.relative * LOOK_SENS)
		return
	if e.is_action_pressed("ui.cancel") and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		get_viewport().set_input_as_handled()
		return
	if not WfInput.pressed(e):
		return
	# CTRL-001: dispatch on the action the player's binding names, never on a key.
	var action: String = WfInput.action_of(e, ["excursion"])
	if (_at_a_console() or _held_by_a_place()) and not action in ["exc.use", "exc.ops"]:
		return
	if WfAssignments.takes(action):
		get_viewport().set_input_as_handled()
		return
	match action:
		"exc.use":
			if use() != "":
				thing_marks.used()
		"exc.ops":
			if ops() != "":
				thing_marks.used()
		"exc.view": view_out = not view_out
		"exc.jump":
			if move == "WALK":
				jump_queued = true
			elif can_skip_climb():
				skip_climb()
			else:
				float_push()
		"exc.reset": training_reset()
		"exc.eva":
			_go_outside()
		"exc.helm":
			WfSession.switch("helm")                 # WF-9: to the helm; the flight has been flying all along
		"exc.next":
			if WfMapGoal.is_set():
				WfMapGoal.forget()
				say("The way there is no longer shown.")
			elif tour != null:
				tour.next_suggestion()
		"exc.guide":
			if tour != null:
				tour.toggle_guide()
			elif worker != null:
				worker.guide_on = not worker.guide_on
			map_goal.guide_on = _tour_or_worker().guide_on if _tour_or_worker() != null else not map_goal.guide_on
		"exc.map":
			if ship_map != null:
				_toggle_ship_map()
			elif ring_map != null:
				if map_hidden_by_page:
					map_hidden_by_page = false              # Map pressed while a page set it aside: the player keeps it hidden
				else:
					_cycle_map()
		_: return
	get_viewport().set_input_as_handled()

func _tour_or_worker():
	return tour if tour != null else worker

## The ring map steps aside for a page on a phone (_page_hud); the ship map opens over it.
func _map_can_show() -> bool:
	return ship_map != null or not (WfInput.compact() and _page() != null)

func _toggle_ship_map() -> void:
	_texts_read_again()
	if ship_map.visible:
		ship_map.close_map()
	else:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		ship_map.open()

func _cycle_map() -> void:
	_texts_read_again()
	ring_map.visible = not ring_map.visible

func _hold_body_for_map() -> void:
	var open := ship_map != null and ship_map.visible
	if open:
		walk_override = Vector3.ZERO
		cmd_override = 0.0
	elif _map_holds_body:
		walk_override = Vector3.INF
		cmd_override = INF
	_map_holds_body = open

func _greet(text: String) -> void:
	_greeting = text
	say(text)

func _is_greeting() -> bool:
	return refusal_t > 0.0 and refusal == _greeting

func say(text: String) -> void:
	refusal = text
	refusal_t = 6.0
	hud_prompt.set_meta("read_for_s", 0.0)
	_log("say", {"text": text})

## The reference frame of the view: up is the body's up (the field's, on a deck; the line's head direction, weightless); forward the ship axis
## projected on the plane across it, so the view never flips as the ring turns or the body pivots.
func ref_basis() -> Basis:
	var up: Vector3 = loco.deck_up() if move == "WALK" else (line.at(ls)[1] as Vector3)
	var fwd := Vector3.RIGHT - up * Vector3.RIGHT.dot(up)
	if fwd.length() < 0.2:
		fwd = Vector3.BACK - up * Vector3.BACK.dot(up)
	return Basis.looking_at(fwd.normalized(), up)

func _turn_view(by: Vector2) -> void:
	if by.length() <= 1e-6:
		return
	if way_cam.on_the_way:
		way_cam.turn(by)
		return
	yaw -= by.x
	pitch = clampf(pitch - by.y, -1.45, 1.45)
	_look_rest_s = 0.0
	_view_levels = _view_levels and absf(by.y) <= absf(by.x)

func look_basis() -> Basis:
	return ref_basis() * Basis.from_euler(Vector3(pitch, yaw, 0))

# ---- the step ---------------------------------------------------------------------------------------------------------------------------------

func _physics_process(dt: float) -> void:
	if actor == null:
		return
	if ship_ops != null:
		ship_ops.step(dt)
	elif shared_air != null:
		shared_air.step(dt)
	elif deadship != null:
		deadship.step(dt)
	elif equipment != null:
		equipment.step(dt)
	_hold_body_for_map()
	_step_modes(dt)
	_step_drums(dt)
	_step_closures(dt)
	if move == "LINE":
		_step_line(dt)
	elif move == "FLOAT":
		_step_float(dt)
	else:
		_step_walk(dt)
	if worker != null:
		worker.step()
	if tour != null:
		tour.step()
	if mentor != null:
		mentor.step(dt)
	ending.step(dt)
	_record()

func _step_modes(dt: float) -> void:
	# The operating change runs in the owner's step order; a ring ramp waits for the occupant to be secured (holding still on a rail in
	# the SHIP frame) and, spinning down, for the ring to reach the phase from which the ramp ends at its index (the lock).
	ctl.occupants_securable = move == "LINE" and line.zone == "SHIP" and not coasting and absf(lv) < 1e-6
	if ctl.hold_reason != "":
		ctl.resume()
	if ctl.busy():
		var step: String = ctl.queue[0] if not ctl.queue.is_empty() else ""
		if step == "RINGS_SPIN_DOWN" and ctl.ramp_t <= 0.0 and not _ring_phase_ready(dt):
			pass
		else:
			ctl.advance(dt * TIMELAPSE)
	# the station stands off while Wayfarer is undocked (the controller's UNDOCK / DOCK steps), a display move of STATION_MOVE_S
	var want := 0.0 if ctl.docked else 1.0
	if want != station_target:
		station_target = want
		_log("station", {"standoff": want})
	# the station's own hatch: open while Wayfarer is docked at rest, shut by the station before it separates (the station's procedure)
	var in_span: bool = move == "LINE" and line.id == "BOARD" and ls > float(hatch["STATION_HATCH"]["gate"][0]) and ls < float(hatch["STATION_HATCH"]["gate"][1])
	if not in_span:
		hatch["STATION_HATCH"]["target"] = 1.0 if ctl.docked and station_offset <= 0.0 and not ctl.busy() else 0.0
	if hatch["STATION_HATCH"]["value"] <= 0.0:
		station_offset = move_toward(station_offset, station_target, dt / STATION_MOVE_S)
	var u := WfLine.g(stages["boarding"]["axis"]["radial"]).normalized()
	var k_off := smoothstep(0.0, 1.0, station_offset)
	station_root.position = u * float(stages["boarding"]["station"]["standoff_m"]) * k_off
	for bm in boom_movers:
		(bm[0] as Node3D).position = u * float(bm[1]) * k_off
	for k in 2:
		var f: Dictionary = frames[ring_ids[k]]
		var w: float = f["rate"] * ctl.spin_frac
		f["angle"] = fposmod(f["angle"] + w * dt, TAU) if ctl.spin_frac > 0.0 else 0.0

func _ring_phase_ready(dt: float) -> bool:
	# both rings: the angle plus half the display ramp's turn crosses a whole turn now (boarding.gd crossed), so the ramp ends at the index
	var T := ctl.ramp_s() / TIMELAPSE
	var ok := true
	for k in 2:
		var f: Dictionary = frames[ring_ids[k]]
		var w: float = f["rate"]
		var a: float = f["angle"] + w * T / 2.0
		ok = ok and floor(a / TAU) != floor((a + w * dt) / TAU)
	return ok or _ring_wait_t(dt)

var _wait_t := 0.0
func _ring_wait_t(dt: float) -> bool:
	# the two rings turn opposite ways and meet their phase at different moments: after one ring has waited a full turn, take the other's
	_wait_t += dt
	if _wait_t > 60.0 / 4.0 + 1.0:
		_wait_t = 0.0
		return true
	return false

## Display drum cycles (the DYN-027 interlock gates every change, WfVestibule): close the open side, wait for the ring's phase so the
## constant-rate ramp meets the tube (spin-up) or ends at the index (spin-down), ramp in SYNC_S, open the matched side.
func _step_drums(dt: float) -> void:
	for k in 2:
		var d: Dictionary = drum[k]
		var v: WfVestibule = vest[k]
		var ring: Dictionary = frames[ring_ids[k]]
		var df: Dictionary = frames[drum_ids[k]]
		var w: float = ring["rate"] * ctl.spin_frac
		v.restrained = move == "LINE" and line.zone == "RING_" + "AB"[k] and absf(ls - float(line.marks["hold"])) < 1e-6 and absf(lv) < 1e-9
		v.step(dt)
		match str(d["mode"]):
			"CLOSING":
				var names := [_port_gate(k)] if d["to"] == "RING" else [_drum_door(k), _tube_hatch(k), _sector_leaf(k)]
				var shut := true
				for n in names:
					if closures.has(n):
						closures[n]["target"] = 0.0
						shut = shut and closures[n]["value"] <= 0.0
				if shut:
					v.close("STATIONARY" if d["to"] == "RING" else "RING")
					d["mode"] = "WAIT"
			"WAIT":
				var before: float = ring["angle"] + w * SYNC_S / 2.0
				if floor(before / TAU) != floor((before + w * dt) / TAU) or absf(w) < 1e-9:
					var e := v.start_sync(d["to"], w, SYNC_S)
					_log("vestibule", e)
					if e["ok"]:
						d["mode"] = "RAMP"
						d["t"] = 0.0
						d["from"] = ring["angle"]
					else:
						say("Transfer drum: " + str(e["reason"]))
						d["mode"] = "DESPUN" if d["to"] == "RING" else "SYNCED"
			"RAMP":
				d["t"] = minf(float(d["t"]) + dt, SYNC_S)
				var t: float = d["t"]
				var wf: float = ring["rate"]
				if d["to"] == "RING":
					df["angle"] = 0.5 * wf / SYNC_S * t * t
				else:
					df["angle"] = float(d["from"]) + wf * t - 0.5 * wf / SYNC_S * t * t
				if t >= SYNC_S and not v.ramping:
					var side: String = d["to"]
					var e := v.open(side, w)
					_log("vestibule", e)
					if e["ok"]:
						d["mode"] = "OPENING"
					else:
						say("Transfer drum: " + str(e["reason"]))
			"OPENING":
				var names := [_port_gate(k)] if d["to"] == "STATIONARY" else [_drum_door(k), _tube_hatch(k), _sector_leaf(k)]
				var open := true
				for n in names:
					if closures.has(n):
						closures[n]["target"] = 1.0
						open = open and closures[n]["value"] >= 1.0
				if open:
					d["mode"] = "SYNCED" if d["to"] == "RING" else "DESPUN"
					_log("drum", {"ring": k, "mode": d["mode"]})
		# the drum's display angle: at rest at the index while despun or leaving it, the ring's while synchronized or leaving the ring
		var m: String = d["mode"]
		if m == "DESPUN" or (m in ["CLOSING", "WAIT"] and d["to"] == "RING") or (m == "OPENING" and d["to"] == "STATIONARY"):
			df["angle"] = 0.0
		elif m == "SYNCED" or (m in ["CLOSING", "WAIT"] and d["to"] == "STATIONARY") or (m == "OPENING" and d["to"] == "RING"):
			df["angle"] = ring["angle"]

func _step_closures(dt: float) -> void:
	if automatic_doors != null:
		automatic_doors.step()
	bay_fronts.step(dt)
	if learning != null:
		learning.pass_time(dt)
	if living_rooms != null:
		living_rooms.step(dt)
	if ring_places != null:
		ring_places.step(dt)
	for name in closures:
		var c: Dictionary = closures[name]
		c["value"] = move_toward(c["value"], c["target"], dt / CLOSURE_S)
	for id in hatch:
		var h: Dictionary = hatch[id]
		h["value"] = move_toward(h["value"], h["target"], dt / CLOSURE_S)
	# the airlock's visible leaves follow the boarding hatches
	if closures.has("Dock_Primary_Outer_Hatch"):
		closures["Dock_Primary_Outer_Hatch"]["value"] = hatch["OUTER_HATCH"]["value"]
		closures["Dock_Primary_Outer_Hatch"]["target"] = hatch["OUTER_HATCH"]["target"]
	if closures.has("Dock_Primary_Inner_Hatch"):
		closures["Dock_Primary_Inner_Hatch"]["value"] = hatch["INNER_HATCH"]["value"]
		closures["Dock_Primary_Inner_Hatch"]["target"] = hatch["INNER_HATCH"]["target"]
	for id in circ_doors:
		var d: Dictionary = circ_doors[id]
		d["value"] = move_toward(d["value"], d["target"], dt / CLOSURE_S)
	if station_leaf != null:
		station_leaf.position = Vector3(0, 0, 0) + station_leaf.get_meta("slide") * hatch["STATION_HATCH"]["value"]
	_closure_colliders()
	_apply_mechanisms()

## The way along s that a fresh press of Forward moves the body now: on a ladder the way the climb began, elsewhere
## toward the tour's next checkpoint, without one the way the view looks. 0 at a checkpoint that is itself on this line.
func forward_sign() -> float:
	if _side_visit() != null:
		return 1.0
	if on_ladder() and (_climb_from == "deck" or ls >= line.length() - 0.02):
		return -1.0
	if on_ladder() and _climb_from == "top":
		return 1.0
	var route := _route_sign()
	if route != 0.0:
		return route
	var view_along := line.tangent(ls).dot(-look_basis().z)
	if on_ladder():
		return 1.0 if view_along > LADDER_LOOK_DOWN else -1.0
	return -1.0 if view_along < 0.0 else 1.0

func _route_sign() -> float:
	if side_line_wanted() != "" and line.id == "BOARD":
		return signf(float(line.marks[side_line_wanted()]) - ls)
	var goal := _zone_wanted()
	if goal == "":
		return 0.0
	var goal_ring := WfFrames.ring_index("RING_" + goal.right(1))
	if line.zone != "SHIP":
		if goal == "ACCESS_" + line.zone.right(1):
			return signf(float(line.marks["hold"]) - ls)
		return 1.0 if goal == line.zone else -1.0
	if goal == "SHIP":
		return 0.0
	if goal_ring == 0:
		return 1.0
	return signf(float(line.marks["RING_B"]) - ls)

## The side line of the trunk the visitor is led into, by the map or by the shift, "" where the way leads elsewhere.
func side_line_wanted() -> String:
	return map_goal.side_line() if map_goal.leads() else WfFirstShift.side_line()

## The zone the visitor is led to, by the map or by the tour; past the trunk itself the tour looks on to its next place.
func _zone_wanted() -> String:
	if map_goal.leads():
		return map_goal.goal_zone()
	if tour == null or tour.complete():
		return ""
	var next: Dictionary = tour.checkpoints[tour.suggested]
	if tour._goal_zone(next) == "SHIP" and tour.current_zone() == "SHIP":
		next = tour.checkpoints[tour._first_open_from(tour.suggested + 1)]
	return tour._goal_zone(next)

func _leads_to_ring(k: int) -> bool:
	return map_goal.wants_ring(k) if map_goal.leads() else tour != null and tour.wants_ring(k)

func _forward_enters_ring_b() -> bool:
	if _zone_wanted() == "" or line.id != "BOARD" or absf(ls - float(line.marks["RING_B"])) > 1e-3:
		return false
	return _zone_wanted().ends_with("_B")

## The line command: W/S along the line (the hands pull the body), or the check's command. The way is decided once when the key goes down
## and again only where the body changes lines, so a bend can never turn the body round under a held key.
func _line_cmd() -> float:
	if branch_to >= 0.0:
		return signf(branch_to - ls)
	if cmd_override != INF:
		return cmd_override
	var fwd := WfInput.strength("player.move_forward") - WfInput.strength("player.move_back")
	if absf(fwd) < 1e-6 or _skipping or _at_a_console():
		forward_held = 0.0
		return 0.0
	if forward_held == 0.0:
		if fwd > 0.0 and _forward_enters_ring_b():
			branch_to = float(line.marks["RING_B"])
			return 0.0
		forward_held = forward_sign()
	return fwd * forward_held

## The furthest s the closures allow from here (a shut gate stops the body before it; an access line's hold pose is a stop both ways).
func _limits() -> Array:
	var lo := 0.0
	var hi := line.length()
	for gate in line.gates:
		var h: Dictionary = hatch[gate["id"]]
		if h["value"] < 0.999:
			var s0: float = gate["s"][0]
			var s1: float = gate["s"][1]
			if ls <= s0 + 1e-9:
				hi = minf(hi, s0)
			elif ls >= s1 - 1e-9:
				lo = maxf(lo, s1)
	if _side_visit() != null and not _side_visit().hatch_open():
		if ls <= float(line.marks["hatch"]) + 1e-9:
			hi = minf(hi, float(line.marks["hatch"]))
		else:
			lo = maxf(lo, float(line.marks["hatch"]))
	if refuge_store != null and refuge_store.on_the_way():
		lo = refuge_store.free_stretch()[0]
		hi = refuge_store.free_stretch()[1]
	if line.zone != "SHIP":
		var k := WfFrames.ring_index(line.zone)
		var hold: float = line.marks["hold"]
		var port: float = line.marks["port"]
		var port_open: bool = closures[_port_gate(k)]["value"] >= 0.999
		var door_open: bool = closures[_drum_door(k)]["value"] >= 0.999 and closures[_tube_hatch(k)]["value"] >= 0.999
		if ls <= port + 1e-9 and not port_open:
			hi = minf(hi, port)
		if ls <= hold + 1e-9 and not door_open:
			hi = minf(hi, hold)
		if ls >= hold - 1e-9 and not port_open:
			lo = maxf(lo, hold)
		if ls < hold - 1e-9:
			hi = minf(hi, hold)             # the restraint pose is a stop on the way in: the hands hold there for the drum's cycle
		elif ls > hold + 1e-9:
			lo = maxf(lo, hold)             # and on the way out
	var stop_at := branch_to if branch_to >= 0.0 else opening_stop
	if stop_at >= 0.0:
		if ls <= stop_at + 1e-9:
			hi = minf(hi, stop_at)
		if ls > stop_at + 1e-9 or (ls >= stop_at - 1e-9 and branch_to < 0.0):
			lo = maxf(lo, stop_at)
	# a stop is only possible where a grip is in reach: before a coast, not in it
	for c in line.coasts:
		if ls <= float(c[0]) + 1e-9 and hi > float(c[0]) and hi < float(c[1]):
			hi = float(c[0])
		if ls >= float(c[1]) - 1e-9 and lo < float(c[1]) and lo > float(c[0]):
			lo = float(c[1])
	return [lo, hi]

## On the ladder: an access line's radial run, from its top down to the deck.
func on_ladder() -> bool:
	return move == "LINE" and line.zone != "SHIP" and line.marks.has("run") and ls >= float(line.marks["run"]) - 1e-6

func _brake(v_end: float, gap: float, dt: float) -> float:
	var ad := line.accel * dt
	return maxf(0.0, -ad + sqrt(ad * ad + v_end * v_end + 2.0 * line.accel * maxf(gap, 0.0)))

func _step_line(dt: float) -> void:
	# body_tour._step_ladder, both ways: the hands carry the body at the review pace toward the command, braked to rest at the closures'
	# limits and slowed before each turn so the velocity never changes faster than the line's accel; across a coast the speed holds.
	_field_for_line()
	_lv_before = lv
	var pace: float = stages["tube"]["review_speed_m_s"]
	if on_ladder():
		pace *= 1.0 + CLIMB_HASTE * weightlessness()
	var cmd := _line_cmd()
	pace = minf(pace, _catch_at_the_place_wanted(cmd, pace))
	var lim := _limits()
	var lo: float = lim[0]
	var hi: float = lim[1]
	var dir := signf(lv) if absf(lv) > 1e-9 else signf(cmd)
	coasting = absf(lv) > 1e-9 and not line.coast_at(ls, signf(lv)).is_empty()
	if not coasting:
		var room := hi - ls if cmd > 0.0 else ls - lo
		var speed := minf(absf(cmd) * pace, _brake(0.0, room, dt))
		var ahead := pace * pace / (2.0 * line.accel) + pace * dt
		for c in line.coasts:
			ahead += float(c[1]) - float(c[0])
		for k in range(line.s.size()):
			var gap: float = (float(line.s[k]) - ls) * signf(cmd)
			if gap > 1e-9 and gap <= ahead:
				speed = minf(speed, _brake(float(line.vmax[k]), line.held_length(ls, float(line.s[k])), dt))
		var target := signf(cmd) * speed
		# pushing off into a coast: refused while a shut closure lies inside the coast ahead (the body could not stop before it)
		var next_coast := line.coast_at(ls + signf(target) * 1e-4, signf(target)) if absf(target) > 1e-9 else []
		if not next_coast.is_empty():
			var far: float = next_coast[1] if target > 0.0 else next_coast[0]
			if (target > 0.0 and far > hi + 1e-6) or (target < 0.0 and far < lo - 1e-6):
				target = 0.0
				if absf(cmd) > 0.0:
					prompt = "No rail in reach ahead and a closure is shut on the way: open it first, then push off."
		# a push-off at the coast's edge: the arms bring the body to the speed before letting go (the last grip is behind the hands)
		lv = target if not next_coast.is_empty() and absf(target) > absf(lv) else move_toward(lv, target, line.accel * dt)
	var next := clampf(ls + lv * dt, minf(lo, ls), maxf(hi, ls))
	if not coasting and absf(next - (hi if lv > 0.0 else lo)) < 2e-3 and absf(lv) < line.accel * dt * 1.01:
		next = hi if lv > 0.0 else lo
		lv = 0.0
	if coasting and (next >= hi - 1e-9 or next <= lo + 1e-9):
		lv = 0.0                             # a coast never ends at a shut closure (refused above); this guards the line's ends
	var here := line.at(ls)
	var there := line.at(next)
	var v: Vector3 = ((there[0] as Vector3) - (here[0] as Vector3)) / dt
	if coasting:
		actor.ladder_v = v
	else:
		actor.ladder_v = v + (((there[0] as Vector3) - (actor.global_position + v * dt)) / dt * 0.1).limit_length(pace)
	actor.ladder_up = there[1]
	_note_climb(ls, next)
	ls = next
	_set_body_height(line.id)
	_line_transitions(cmd)

## 0 under the ring deck's full spin load, 1 at the axis.
func weightlessness() -> float:
	return clampf(1.0 - actor.field_now.length() / _deck_load(), 0.0, 1.0)

func _deck_load() -> float:
	var ring: Dictionary = dyn["rings"][ring_index()]
	var w: float = WfFrames.ring_omega(dyn, ring_index(), "COAST")[0]
	return maxf(w * w * float(ring["floor_radius_m"]), 0.1)

func _note_climb(from: float, to: float) -> void:
	if line.zone == "SHIP":
		return
	var run: float = line.marks["run"]
	var deck := line.length()
	if from >= deck - 0.02 and to < from:
		_climb_from = "deck"
	elif from <= run and to > run:
		_climb_from = "top"
	elif (_climb_from == "deck" and to <= run and from > run) or (_climb_from == "top" and to >= deck - 0.02):
		_climb_from = ""
		climbed_before = true

func can_skip_climb() -> bool:
	return climbed_before and on_ladder() and not _skipping and ls > float(line.marks["run"]) + 0.5

## The rest of a climb already made once, behind a short fade: to the end of the ladder that Forward leads to.
func skip_climb() -> void:
	if not can_skip_climb():
		return
	_skipping = true
	var down := (signf(lv) if absf(lv) > 1e-6 else forward_sign()) > 0.0
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(shade)
	var fade := create_tween()
	fade.tween_property(shade, "color:a", 1.0, SKIP_FADE_S)
	fade.tween_callback(_finish_skip.bind(down))
	fade.tween_property(shade, "color:a", 0.0, SKIP_FADE_S)
	fade.tween_callback(shade.queue_free)

func _finish_skip(down: bool) -> void:
	_skipping = false
	var id := line.id
	var zone := line.zone
	enter_line(id, line.length() if down else float(line.marks["run"]))
	PhysicsServer3D.body_set_state(actor.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, actor.global_transform)
	_last_pos = Vector3.ZERO
	follow_cam.restart()
	if down:
		enter_walk(zone)

## Ring B's opening catches a visitor whom the guide leads into it: the hands slow down on the way in and stop at the opening until the
## key is let go, so holding Forward does not carry the body past it. Returns the pace allowed here.
func _catch_at_the_place_wanted(cmd: float, pace: float) -> float:
	opening_stop = -1.0
	if cmd_override != INF or branch_to >= 0.0 or line.id != "BOARD":
		return pace
	var opening := _place_wanted_on_the_rail()
	if opening < 0.0:
		return pace
	var gap := absf(ls - opening)
	if gap > BRANCH_REACH_S:
		opening_passed = false
		return pace
	if gap < 1e-3 and absf(cmd) < 1e-6:
		opening_passed = true
	if opening_passed:
		return pace
	opening_stop = opening
	return OPENING_PACE_M_S

func _place_wanted_on_the_rail() -> float:
	if side_line_wanted() != "":
		return float(line.marks[side_line_wanted()])
	if tour != null or map_goal.leads():
		return float(line.marks["RING_B"]) if _leads_to_ring(1) else -1.0
	return line.nearest_s(Vector3(worker.station_x, 0, 0)) if worker != null and worker.wants_the_station() else -1.0

## The line graph: the boarding line runs on into ring A's access at its aft end; an access line runs back into the boarding line at its start
## (its junction) and onto the deck at its end.
func _line_transitions(cmd: float) -> void:
	if refuge_store != null and refuge_store.changes_line(cmd):
		return
	if line.id == "BOARD" and branch_to >= 0.0:
		if absf(ls - branch_to) < 1e-6 and absf(lv) < 1e-9:
			branch_to = -1.0
			enter_line(branch_line, 0.0)
			branch_line = "ACCESS_B"
		return
	if line.id == WfAirlockVisit.LINE_ID:
		if ls <= 1e-6 and cmd < 0.0 and airlock_visit.leads_to_the_trunk():
			airlock_visit.leave_for_the_trunk()
			enter_line("BOARD", float(lines["BOARD"].marks[WfAirlockVisit.LINE_ID]))
		return
	if line.id == WfHelmVisit.LINE_ID:
		if ls <= 1e-6 and cmd < 0.0:
			closures[stages["helm"]["closure"]]["target"] = 0.0
			enter_line("BOARD", float(lines["BOARD"].marks[WfHelmVisit.LINE_ID]))
		return
	if line.id == "BOARD":
		if ls >= line.length() - 1e-6 and cmd > 0.0:
			enter_line("ACCESS_A", 0.0)
			return
		if ls < float(line.gates[0]["s"][0]) and ctl.mode == "DOCKED" and not ctl.busy():
			for r in progress:
				if progress[r]["back"] and not progress[r]["returned"]:
					progress[r]["returned"] = true
					_log("returned", {"ring": r})
					say("Back aboard the station: the %s excursion is complete." % ("Ring A" if r == "RING_A" else "Ring B"))
	else:
		var k := WfFrames.ring_index(line.zone)
		if ls > float(line.marks["hold"]):
			progress[line.zone]["boarded"] = true
		if ls <= 1e-6 and cmd < 0.0:
			if progress[line.zone]["circuit"]:
				progress[line.zone]["back"] = true
			enter_line("BOARD", float(lines["BOARD"].marks["RING_" + "AB"[k]]))
			lv = 0.0
			return
		# onto the deck only by climbing down off the ladder's foot: taken from the deck (E at the foot) the body starts there, and must
		# stay on the rungs until the trainee climbs (LOCO-003; it stepped straight back onto the deck before); arriving from above it steps off
		if ls >= line.length() - 1e-6 and (cmd > 0.0 or _lv_before > 0.0):
			enter_walk(line.zone)
			_view_levels = true

const SIDESTEPS_M := [0.2, 0.4, 0.6]
const FREE_AHEAD_M := 0.7
const HELD_UP_BELOW_M_S := 0.3
const FEET_CLEAR_M := 0.05

## A ladder or a post held square on stops the capsule dead; where the way on is free within a short sidestep, the walk goes round it.
## A wall or a shut door has no such way and still stops the body.
func _round_a_narrow_obstacle(wish: Vector3) -> Vector3:
	if wish.length() < 0.1 or not actor.standing or actor.linear_velocity.dot(wish.normalized()) > HELD_UP_BELOW_M_S:
		return wish
	var up := loco.deck_up()
	var ahead := (wish - up * wish.dot(up)).normalized()
	var stance := actor.global_transform.translated(up * FEET_CLEAR_M)
	var met := KinematicCollision3D.new()
	if not actor.test_move(stance, ahead * FREE_AHEAD_M, met) or not (met.get_collider() as CollisionObject3D).collision_layer & OBSTACLE_LAYER:
		return wish
	var across := up.cross(ahead)
	for step_m: float in SIDESTEPS_M:
		for way: float in [1.0, -1.0]:
			var aside := across * way * step_m
			if not actor.test_move(stance, aside) and not actor.test_move(stance.translated(aside), ahead * FREE_AHEAD_M):
				return (across * way + ahead * 0.2).normalized() * wish.length()
	return wish

## The part of ring k's circuit the body stands in, counted by the vehicle angle from +Y about +X (Godot (y, z) = (z, -y)).
func deck_bin(k: int) -> int:
	var p := actor.global_position - Vector3(float(dyn["rings"][k]["centre_x_m"]), 0, 0)
	return int(fposmod(atan2(p.y, -p.z), TAU) / TAU * BINS) % BINS

func _walk_pace() -> float:
	return loco.num("walk_speed_m_s", 1.0)

func _run_pace() -> float:
	return loco.num("run_speed_m_s", 2.4)

## The farther a thumb pushes the stick, the faster the body goes (m/s): a walk up to TOUCH_WALK_PUSH, a run at the rim, no step between them.
func _pace_of_a_push(push: float) -> float:
	if push <= TOUCH_WALK_PUSH:
		return _walk_pace() * push / TOUCH_WALK_PUSH
	return remap(minf(push, 1.0), TOUCH_WALK_PUSH, 1.0, _walk_pace(), _run_pace())

func _step_walk(dt: float) -> void:
	_keep_inside_the_ring()
	if not _clear_of_ladder:
		_step_clear_of_ladder()
	var b := ref_basis() * Basis.from_euler(Vector3(0, yaw, 0))
	var d := Vector3.ZERO
	var back_only := false
	var run := false
	if walk_override != Vector3.INF:
		d = walk_override
		run = run_override
	elif _at_a_console():
		d = bay_fronts.way_out()
	elif not _held_by_a_place():
		var f := WfInput.strength("player.move_forward") - WfInput.strength("player.move_back")
		var r := WfInput.strength("player.move_right") - WfInput.strength("player.move_left")
		d -= b.z * f
		d += b.x * r
		back_only = f < -0.1 and absf(r) < 0.1
		var push := Vector2(r, f).length()
		run = not back_only and push > 0.1 and WfInput.held("exc.run")
		if WfInput.device == "touch" and not back_only and push > 0.0:
			var pace := _pace_of_a_push(push)
			run = pace > _walk_pace()
			d = d.normalized() * pace / (_run_pace() if run else _walk_pace())
	loco.step(dt, _round_a_narrow_obstacle(d), run, back_only, jump_queued)
	jump_queued = false
	# the circuit record: the ring angle the body has covered
	var k := WfFrames.ring_index(walk_zone)
	var rec: Dictionary = progress[walk_zone]
	rec["entered"] = true
	rec["bins"][deck_bin(k)] = 1
	if not rec["circuit"] and rec["bins"].count(1) == BINS:
		rec["circuit"] = true
		_log("circuit", {"ring": walk_zone})
		if tour == null:
			say("[x] Once round ring %s. Walk back to the ladder and climb to the trunk." % "AB"[k])

# ---- actions --------------------------------------------------------------------------------------------------------------------------------

## E: the nearest thing in reach, in this order: the drum's transfer cycle at the restraint pose; a line closure ahead (or the airlock's other
## hatch, when the rule needs it shut first); the trunk's ring B branch; a corridor or sector door; the ladder foot in a landing well.
func _go_outside() -> void:
	if WfSession.eva_hold() != "":            # WF-9: no spacewalk while the main engine thrusts
		say(WfSession.eva_hold())
	elif refuge_store != null and refuge_store.under_thrust():
		say("Nobody goes outside while the engines push.")
	else:
		WfFirstShift.go_straight_outside()
		WfSession.switch("exterior")             # WF-5: one session; the clock, the loaded ship and the place carry over

## What the visitor's hands ask for: along a line or over the deck.
func move_input() -> Vector2:
	return Vector2(WfInput.strength("player.move_right") - WfInput.strength("player.move_left"), WfInput.strength("player.move_forward") - WfInput.strength("player.move_back"))

func use() -> String:
	var goes_outside := ending.showing
	ending.close()
	if goes_outside:
		_go_outside()
		return "go outside"
	if move == "FLOAT":
		return _float_use()
	var iu := _inspection_use()
	if iu != "":
		return iu
	if worker != null and worker.station_in_reach():
		var r := worker.use_station()
		say(r)
		return "work station"
	if move == "LINE":
		if line.zone != "SHIP" and absf(ls - float(line.marks["hold"])) < 1e-6 and absf(lv) < 1e-9:
			return _cycle_drum(WfFrames.ring_index(line.zone))
		var h := _hatch_in_reach()
		if h != "":
			return _toggle_hatch(h)
		var hv := helm_visit.use()
		if hv != "":
			return hv
		var av := airlock_visit.use() if airlock_visit != null else ""
		if av != "":
			return av
		var rv := refuge_store.use() if refuge_store != null else ""
		if rv != "":
			return rv
		if ring_b_in_reach():
			branch_to = float(line.marks["RING_B"])     # the hands carry the body to the opening (_step_line), then it turns in
			return "branch RING_B"
		if line.zone != "SHIP" and ls < float(line.marks["port"]) + 1e-6:
			var k := WfFrames.ring_index(line.zone)
			if float(line.marks["port"]) - ls < USE_REACH_S:
				return _open_port_gate(k)
		if mentor != null and mentor.use_label() != "":
			mentor.use()
			return "mentor"
		say(_nothing_here())
		return ""
	if _held_by_a_place():
		return ring_places.use()
	if deadship != null:
		var dr := deadship.use()
		if dr != "":
			return dr
	if shared_air != null:
		var sr := shared_air.use()
		if sr != "":
			return sr
	if ship_ops != null:
		var so := ship_ops.use()
		if so != "":
			return so
	var w := _walk_target()
	var ls_i := _learning_in_reach()
	if ls_i >= 0 and (learning.open == ls_i or w == ""):
		return "learn " + learning.advance(ls_i)
	if w == WfLivingRooms.WALK_TARGET:
		return living_rooms.use()
	if w == "sight":
		_tour_sight().use()
		return "sight"
	if w == WfRingPlaces.WALK_TARGET:
		return ring_places.use()
	if w == "mentor":
		mentor.use()
		return "mentor"
	if w == "ladder":
		var L: WfLine = lines["ACCESS_" + "AB"[WfFrames.ring_index(walk_zone)]]
		enter_line(L.id, L.length(), false)
		return "ladder"
	if w != "":
		return _toggle_door(w)
	say(_nothing_here())
	return ""

func _hatch_in_reach() -> String:
	var best := ""
	var bd := INF
	var look_t := signf(line.tangent(ls).dot(-look_basis().z))
	for gate in line.gates:
		if gate["id"] == "STATION_HATCH":
			continue                         # the station works its own hatch
		var s0: float = gate["s"][0]
		var s1: float = gate["s"][1]
		var d := s0 - ls if ls <= s0 else (ls - s1 if ls >= s1 else 0.0)
		if d > USE_REACH_S:
			continue
		var ahead := 1.0 if ls <= s0 else -1.0
		var score := d + (0.0 if ahead == look_t else 0.8)
		if score < bd:
			bd = score
			best = gate["id"]
	# the airlock rule: to open a hatch whose partner is open, shut the partner first (if it is in reach too)
	if best in ["OUTER_HATCH", "INNER_HATCH"] and hatch[best]["target"] < 1.0:
		var other := "INNER_HATCH" if best == "OUTER_HATCH" else "OUTER_HATCH"
		if hatch[other]["target"] > 0.0:
			for gate in line.gates:
				if gate["id"] == other:
					var d2 := float(gate["s"][0]) - ls if ls <= float(gate["s"][0]) else ls - float(gate["s"][1])
					if d2 <= USE_REACH_S:
						return other
	return best

func _toggle_hatch(id: String) -> String:
	var h: Dictionary = hatch[id]
	var opening: bool = h["target"] < 1.0
	if opening:
		if id == "OUTER_HATCH" and (ctl.mode != "DOCKED" or ctl.busy()):
			say("Outer hatch: Wayfarer is not docked; it stays shut until the dock is complete.")
			return ""
		var other: String = {"OUTER_HATCH": "INNER_HATCH", "INNER_HATCH": "OUTER_HATCH"}.get(id, "")
		if other != "" and hatch[other]["value"] > 0.0:
			say("Airlock: the %s hatch is open. The two hatches are never open together: shut it first." % ("inner" if other == "INNER_HATCH" else "outer"))
			return ""
		h["target"] = 1.0
		_log("hatch", {"id": id, "open": true})
		return "open " + id
	var gs: Array = []
	for gate in line.gates:
		if gate["id"] == id:
			gs = gate["s"]
	if ls > float(gs[0]) and ls < float(gs[1]):
		say("You are in the hatchway: move clear before it closes.")
		return ""
	h["target"] = 0.0
	_log("hatch", {"id": id, "open": false})
	return "close " + id

func _open_port_gate(k: int) -> String:
	var d: Dictionary = drum[k]
	if d["mode"] != "DESPUN" or absf(wrapf(frames[drum_ids[k]]["angle"], -PI, PI)) > 1e-6:
		say("Spine-port gate: the drum is not despun at the index.")
		return ""
	var v: WfVestibule = vest[k]
	if not v.closures["STATIONARY"]:
		return ""
	var e := v.open("STATIONARY", frames[ring_ids[k]]["rate"] * ctl.spin_frac)
	_log("vestibule", e)
	if not e["ok"]:
		say("Spine-port gate: " + str(e["reason"]))
		return ""
	closures[_port_gate(k)]["target"] = 1.0
	return "open port gate"

func _cycle_drum(k: int) -> String:
	var d: Dictionary = drum[k]
	if d["mode"] == "DESPUN":
		if ctl.mode != "COAST" or ctl.busy():
			say("The rings are stopped and locked: request ring spin-up at a trunk panel first (O).")
			return ""
		d["to"] = "RING"
	elif d["mode"] == "SYNCED":
		d["to"] = "STATIONARY"
	else:
		say("The transfer drum is already cycling.")
		return ""
	d["mode"] = "CLOSING"
	_log("drum", {"ring": k, "cycle": d["to"]})
	return "cycle drum to " + str(d["to"])

## Walking: what E works, a circulation door id or "ladder" (the ladder foot): the nearest in reach, one the trainee faces before one behind.
func _tour_sight() -> WfStopSight:
	return tour.sight if tour != null and move == "WALK" else null

func _walk_target() -> String:
	if _tour_sight() != null and _tour_sight().wants_use_first():
		return "sight"
	var best := ""
	var bd := INF
	var fwd := -look_basis().z
	var cand := {}
	var dd := _door_in_reach()
	if dd != "" and not learning.is_looked_at_before((circ_doors[dd]["collider"] as Node3D).global_position):
		cand[dd] = (circ_doors[dd]["collider"] as Node3D).global_position
	var L: WfLine = lines["ACCESS_" + "AB"[WfFrames.ring_index(walk_zone)]]
	if actor.global_position.distance_to(L.p[-1]) < USE_REACH_M:
		cand["ladder"] = L.p[-1]
	var mentor_acts := mentor != null and mentor.use_label() != ""
	if mentor_acts and actor.global_position.distance_to(mentor.use_place()) < MENTOR_REACH_M and not learning.is_looked_at_before(mentor.use_place()):
		cand["mentor"] = mentor.use_place()
	if mentor != null and mentor.keeps_use() or mentor_acts and mentor.has_the_word() and cand.has("mentor"):
		return "mentor"
	if living_rooms != null and living_rooms.use_label() != "":
		cand[WfLivingRooms.WALK_TARGET] = living_rooms.place_in_reach()
	if ring_places != null and ring_places.use_label() != "":
		cand[WfRingPlaces.WALK_TARGET] = ring_places.place_in_reach()
	for id in cand:
		var to: Vector3 = (cand[id] as Vector3) - actor.global_position
		var score := to.length() + (0.0 if to.dot(fwd) > 0.0 or to.length() < 0.6 else 0.8)     # within 0.6 m: at hand whichever way
		if score < bd:
			bd = score
			best = id
	if best == "" and _tour_sight() != null and _tour_sight().use_label() != "":
		return "sight"
	return "mentor" if best == "" and mentor_acts and _learning_in_reach() < 0 else best

func _door_in_reach() -> String:
	var best := ""
	var bd := USE_REACH_M
	var k := WfFrames.ring_index(walk_zone)
	for id in circ_doors:
		var d: Dictionary = circ_doors[id]
		if d["ring"] != k or d["collider"] == null:
			continue
		var c: Vector3 = (d["collider"] as Node3D).global_position
		var dist := actor.global_position.distance_to(c)
		if dist < bd:
			bd = dist
			best = id
	return best

func _toggle_door(id: String) -> String:
	var d: Dictionary = circ_doors[id]
	if shared_air != null:                          # DS-2B: the watch holds the ring as declared; an ordered pair in the doorway blocks a close
		var why := shared_air.door_refusal(id, d["target"] < 1.0)
		if why != "":
			say(why)
			return ""
	if d["target"] < 1.0 and learning.holds_shut(id) != "":
		say(learning.holds_shut(id))
		return ""
	if d["target"] < 1.0:
		d["target"] = 1.0
		_tell_the_automatic_doors(id)
		_log("door", {"id": id, "open": true})
		return "open " + id
	# never close on the body: the doorway (the leaf's slab and a body radius round it) must be clear
	var col: Node3D = d["collider"]
	var loc := col.global_transform.affine_inverse() * actor.global_position
	var half: Vector3 = ((col.get_child(0) as CollisionShape3D).shape as BoxShape3D).size * 0.5
	if absf(loc.z) < half.z + float(actor.profile["radius_m"]) + 0.05 and absf(loc.x) < half.x + 0.3:
		say("The doorway is occupied: step through before closing the door.")
		return ""
	d["target"] = 0.0
	_tell_the_automatic_doors(id)
	_log("door", {"id": id, "open": false})
	return "close " + id

func _tell_the_automatic_doors(id: String) -> void:
	if automatic_doors != null:
		automatic_doors.worked_by_hand(id)

## O: the ship's operating change, asked at a trunk panel (the trainee holding still on a rail inside Wayfarer, in the SHIP frame).
func ops() -> String:
	if ending.showing:
		ending.close()
		return "back inside"
	if airlock_visit != null and airlock_visit.ops() != "":
		return "suit"
	if _tour_sight() != null and _tour_sight().is_open():
		_tour_sight().ops()
		return "sight"
	if ring_places != null and ring_places.ops() != "":
		return "ring place"
	if mentor != null and mentor.ops_label() != "":
		mentor.ops()
		return "mentor"
	if ship_ops != null:
		var so := ship_ops.ops()
		if so != "":
			return so
	elif shared_air != null:
		var sr := shared_air.ops()
		if sr != "":
			return sr
	elif deadship != null:
		var dr := deadship.ops()
		if dr != "":
			return dr
	elif equipment != null and move == "WALK" and equipment.in_reach(actor.global_position, walk_zone):
		var r := equipment.operate()
		_log("equipment", equipment.record())
		say(r)
		return equipment.air.mode
	if not (move == "LINE" and line.id == "BOARD" and ls > float(hatch["OUTER_HATCH"]["gate"][1])):
		say("Operations: ask from a panel inside Wayfarer's trunk (past the airlock).")
		return ""
	if ctl.busy():
		say("Operations: %s in progress." % ctl.target)
		return ""
	if ctl.mode == "DOCKED":
		if hatch["OUTER_HATCH"]["value"] > 0.0:
			say("Undock refused: Wayfarer's outer hatch is open.")
			return ""
		var e := ctl.request("COAST")
		_log("mode", e)
		if e.get("refused", false):
			say("Operations: " + str(e["reason"]))
			return ""
		say("Undocking, then the rings unlock and spin up (1800 s study ramp, x90). Hold still on the rail.")
		return "COAST"
	if ctl.mode == "COAST":
		for k in 2:
			if drum[k]["mode"] != "DESPUN":
				say("Spin-down refused: ring %s's transfer drum is not despun." % "AB"[k])
				return ""
		var e := ctl.request("DOCKED")
		_log("mode", e)
		if e.get("refused", false):
			say("Operations: " + str(e["reason"]))
			return ""
		say("The rings spin down and lock, then Wayfarer docks. Hold still on the rail.")
		return "DOCKED"
	return ""

# ---- free float (WF-6, #90) ---------------------------------------------------------------------------------------------------------------

## Where a push into free float is offered: holding still or moving on the trunk's line inside Wayfarer (the SHIP frame), with no field to
## speak of (drive off) and no operating change running (an occupant is then to be secured on the rail); or holding a handhold afloat.
func float_push_label() -> String:
	if move == "FLOAT":
		return "Push off" if actor.grip != null else ""
	if move == "LINE" and line.id == "BOARD" and where() == "trunk" and not ctl.busy() and not ctl.drive_on and not coasting:
		return "Let go"
	return ""

## Space / Jump off the walk: let go of the trunk's rail with a push along the view, or push off a gripped handhold. The push is the only
## input that changes the body's motion in free fall (DYN-016): it is an impulse m dv through the centre of mass, so it adds no spin.
func float_push() -> String:
	var lbl := float_push_label()
	var dir := -look_basis().z
	if lbl == "":
		if move == "FLOAT":
			say("Nothing to push from: in free fall only a push from a hold changes your motion. Catch a rail (%s)." % key("exc.use"))
		elif move == "LINE":
			say("Let go only in Wayfarer's trunk, with the drive off and no operating change running.")
		return ""
	if lbl == "Push off":
		actor.push(dir, float(actor.profile["mass_kg"]) * FLOAT_PUSH_DV, Vector3.ZERO)
		_log("float", {"push": _vec(dir), "dv": FLOAT_PUSH_DV})
		return "push off"
	var v := line.tangent(ls) * lv + dir * FLOAT_PUSH_DV
	move = "FLOAT"
	coasting = false
	lv = 0.0
	actor.off_ladder()
	actor.release()
	field.set_state("SHIP", ctl.mode)
	actor.linear_velocity = v
	actor.angular_velocity = Vector3.ZERO
	PhysicsServer3D.body_set_state(actor.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY, v)
	PhysicsServer3D.body_set_state(actor.get_rid(), PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY, Vector3.ZERO)
	_log("float", {"let_go": _vec(actor.global_position), "v": _vec(v)})
	say("Free float: you drift at %.2f m/s and nothing will slow you. Catch a rail (%s) to stop." % [v.length(), key("exc.use")])
	return "let go"

func _step_float(_dt: float) -> void:
	ls = line.nearest_s(actor.global_position)          # the view keeps the trunk line's reference (its up), not the body's attitude
	lv = 0.0
	if cmd_override == INF and absf(WfInput.strength("player.move_forward") - WfInput.strength("player.move_back")) > 0.1:
		prompt = "No thrust in free fall: push off a hold (%s) or catch a rail (%s)." % [key("exc.jump"), key("exc.use")]

## E afloat: catch the nearest handhold in reach (the grip stops the body; the hand takes m v), or, holding one, the work station in reach
## or back onto the trunk's line (the hands draw the body onto it at the line's pace, as from the ladder foot).
func _float_use() -> String:
	if actor.grip == null:
		var hh := actor.nearest_reachable(handholds)
		if hh == null:
			say("No handhold within reach (%.2f m): you keep drifting at %.2f m/s." % [actor.reach(), actor.linear_velocity.length()])
			return ""
		var speed := actor.linear_velocity.length()
		actor.grab(hh)
		var j := float(actor.profile["mass_kg"]) * speed
		_log("float", {"catch": hh.anchor_id, "speed": snappedf(speed, 0.001), "impulse": snappedf(j, 0.01)})
		if worker != null:
			worker.on_catch(hh.anchor_id, speed, j)
		say("Caught %s at %.2f m/s: your hand took %.0f N s to stop you." % [hh.anchor_id.replace("_", " "), speed, j])
		return "catch " + hh.anchor_id
	var iu := _inspection_use()
	if iu != "":
		return iu
	if worker != null and worker.station_in_reach():
		say(worker.use_station())
		return "work station"
	actor.release()
	enter_line("BOARD", lines["BOARD"].nearest_s(actor.global_position), false)
	if worker != null:
		worker.on_recover()
	say("Back on the trunk's rail: hand over hand again (%s/%s)." % [key("player.move_forward"), key("player.move_back")])
	return "recover"

# ---- display ---------------------------------------------------------------------------------------------------------------------------------

func _frame_pivot() -> Dictionary:
	if move == "FLOAT":
		return frames["STATIONARY"]
	if move == "WALK":
		return frames[ring_ids[WfFrames.ring_index(walk_zone)]]
	if line.zone == "SHIP":
		return frames["STATIONARY"]
	var k := WfFrames.ring_index(line.zone)
	if ls > float(line.marks["hold"]) + 1e-6 and drum[k]["mode"] == "SYNCED":
		# past the open door: drum and ring at the same angle, so the ring's frame carries the body (no jump)
		return frames[ring_ids[k]]
	if ls >= float(line.marks["port"]) - 1e-6 or drum[k]["mode"] != "DESPUN":
		return frames[drum_ids[k]]
	return frames["STATIONARY"]

var _page_t := 0.0
var _remote_picture := {}

func _remote_camera() -> Dictionary:
	for shows in [tour.sight if tour != null else null, learning, mentor, ending, way_cam]:
		var picture: Dictionary = shows.remote_camera() if shows != null else {}
		if not picture.is_empty():
			return picture
	return {}

func _process(dt: float) -> void:
	if actor == null:
		return
	_page_t += dt
	if _page_t >= 1.0:                   # the page's state record (browser check): where the body is and how it moves
		_page_t = 0.0
		var p := actor.global_position
		var rec := {"move": move, "x": snappedf(p.x, 0.01), "y": snappedf(p.y, 0.01), "z": snappedf(p.z, 0.01),
			"goal": _goal_text().left(80), "start": start_mode, "zone": walk_zone if move == "WALK" else line.zone,
			"g": snappedf(actor.field_now.length() / 9.80665, 0.001), "third_person": view_out}
		if loco != null:
			rec.merge(loco.record())
		if equipment != null:
			rec["systems"] = equipment.record()
		if deadship != null:
			rec["deadship"] = deadship.record()
		if shared_air != null:
			rec["sharedAir"] = shared_air.record()
		if ship_ops != null:
			rec["shipOps"] = ship_ops.record()
		if tour != null:
			rec["tour"] = tour.record()
		if mentor != null:
			rec["mentor"] = mentor.record()
		if worker != null:
			rec["worker"] = worker.record()
		if WfInspection.selected():
			rec["inspection"] = WfInspection.record()
		rec["place"] = WfWalkPlace.of(self)
		WfWebPage.publish("wayfarerWalk", rec)
	way_cam.step_outside_view(dt)
	var rc := _remote_camera()
	_remote_picture = rc
	var f: Dictionary = _frame_pivot() if rc.is_empty() else frames[rc.get("frame", "STATIONARY")]     # a station's remote camera rides the stationary ship
	if view_root.get_parent() != f["node"]:
		view_root.reparent(f["node"], false)
	view_root.transform = Transform3D(Basis.IDENTITY, -f["rest"])
	_look_rest_s += dt
	_turn_view(WfInput.take_look())
	_keep_view_through_a_turn_of_the_body()
	_turn_view_along_the_path(dt)
	_raise_the_view_off_the_ladder(dt)
	_follow_the_eye(dt)
	var look := look_basis()
	var up: Vector3 = loco.deck_up() if move == "WALK" else (line.at(ls)[1] as Vector3)
	_body_visual(up)
	_lean_clear_of_walls(up, dt)
	var eye := actor.global_position + up * (EYE_UP if not tucked() else 0.2)
	var local := Transform3D(look, eye)
	var seen_from_outside := view_out and _side_visit() == null
	way_cam.step(dt)
	var way_view := way_cam.view(f) if way_cam.on_the_way and rc.is_empty() else {}
	if not way_view.is_empty():
		local = way_view["place"]
		follow_cam.restart()
	elif seen_from_outside:
		local = _follow_camera(look, up, dt)
	else:
		follow_cam.restart()
	body_vis.visible = seen_from_outside
	camera.near = way_view.get("near_m", NEAR_M)
	_see_the_figure(local.translated_local(Vector3.FORWARD * camera.near), up, dt)
	if not rc.is_empty():
		var ce := Vector3(rc["eye"][0], rc["eye"][2], -rc["eye"][1])
		var ct := Vector3(rc["target"][0], rc["target"][2], -rc["target"][1])
		local = Transform3D(Basis.looking_at(ct - ce, rc.get("up", Vector3.UP)), ce)
		body_vis.visible = false
	camera.transform = local
	camera.fov = field_of_view_now + (WfFollowCamera.ROOM_VIEW_WIDER_DEG * follow_cam.wide if seen_from_outside else 0.0)
	if way_view.has("fov_deg"):
		camera.fov = way_view["fov_deg"]
	elif rc.has("fov_deg") and not _upright():
		camera.fov = rc["fov_deg"]
	arrival.ease(camera, dt)
	_give_way_to_the_camera()
	_show_gravity_dial()
	refusal_t = maxf(refusal_t - dt, 0.0)
	_update_lamps()
	if door_light != null:
		door_light.step(dt)
	_update_hud()

## LOCO-001: the trainee model under the capsule, facing its heading on a deck; on a line it hangs along the line's up, facing along it,
## in the climbing clip on a ladder run and the floating posture elsewhere.
func _body_visual(up: Vector3) -> void:
	if char_rig != null and char_rig.ok:
		char_rig.look_toward(view_root.get_parent().global_basis * -look_basis().z)
	if move == "WALK":
		loco.ground = body_vis.get_parent()
		loco.animate(get_process_delta_time())
		body_vis.transform = loco.model_transform()
		return
	if move == "FLOAT":                                # WF-6: the free body's own attitude (no field defines an up)
		var bb := actor.global_transform.basis.orthonormalized()
		body_vis.transform = Transform3D(bb, actor.global_position - bb.y * float(actor.profile["height_m"]) * 0.5)
		if char_rig != null and char_rig.ok:
			char_rig.weightless("glide" if actor.grip == null and actor.linear_velocity.length() > 0.05 else "drift", 0.0, get_process_delta_time())
		return
	var tube: Dictionary = stages.get("tube_b" if line.id == "ACCESS_B" else "tube", {})
	var fwd := _facing_on_line(up)
	var x := up.cross(fwd).normalized()
	var afloat := weightlessness() if on_ladder() else 0.0
	var swing := sin(ls * 1.7) * CLIMB_DRIFT_M * afloat
	var sway := Basis(fwd, swing * 1.5) * Basis(x, -absf(swing))
	body_vis.transform = Transform3D(sway * Basis(x, up, fwd),
		actor.global_position - up * float(actor.profile["height_m"]) * 0.5 + x * swing)
	if char_rig != null and char_rig.ok:
		var ph := str(line.phase[clampi(line.s.bsearch(ls), 0, line.phase.size() - 1)])
		if ph == "run" or ph == "ladder":
			var rung: Vector3 = WfLine.g(tube["rungs"][-1]["rail_start"]) if tube.has("rungs") else Vector3.ZERO
			char_rig.weightless("climb", up.dot(body_vis.position - rung), get_process_delta_time())
		else:
			var along := line.tangent(ls).dot(up)
			var state := "tuck" if tucked() else ("glide" if coasting else ("pull" if absf(lv) > 0.02 and absf(along) > 0.5 else "drift"))
			char_rig.weightless(state, ls * signf(along), get_process_delta_time())

const PHONE_UPRIGHT_ACROSS_DEG := 48.0

func _upright() -> bool:
	var sz := get_viewport().get_visible_rect().size
	return sz.y > sz.x

func _fit_field_of_view() -> void:
	var sz := get_viewport().get_visible_rect().size
	var up_down := rad_to_deg(2.0 * atan(tan(deg_to_rad(PHONE_UPRIGHT_ACROSS_DEG) * 0.5) * sz.y / maxf(sz.x, 1.0)))
	field_of_view_now = clampf(up_down, field_of_view_deg, 95.0) if _upright() else field_of_view_deg
	camera.fov = field_of_view_now

const TURNING_ROUND_FROM_M_S := 0.05
const BODY_TURN_DEG_S := 150.0
var _way_on_line := 1.0
var _facing_shown := Vector3.ZERO

## Which way the body on a line faces: the rungs in a crew tube, else the way it travels, turning round without a jump.
func _facing_on_line(up: Vector3) -> Vector3:
	if absf(lv) > TURNING_ROUND_FROM_M_S:
		_way_on_line = signf(lv)
	var fwd := line.tangent(ls) * _way_on_line
	if line.zone != "SHIP" and ls > float(line.marks["hold"]):
		fwd = _toward_ladder()
	fwd -= up * fwd.dot(up)
	fwd = fwd.normalized() if fwd.length() > 0.1 else WfLocomotion._any_perp(up)
	var was := _facing_shown - up * _facing_shown.dot(up)
	if was.length() < 0.1:
		_facing_shown = fwd
		return fwd
	var most := deg_to_rad(BODY_TURN_DEG_S) * get_process_delta_time()
	_facing_shown = was.normalized().rotated(up, clampf(was.signed_angle_to(fwd, up), -most, most))
	return _facing_shown

func _toward_ladder() -> Vector3:
	return WfLine.g(stages["tube" if line.zone == "RING_A" else "tube_b"]["toward_ladder"])

func _look_along(direction: Vector3) -> Vector2:
	var d := (ref_basis().inverse() * direction).normalized()
	return Vector2(atan2(-d.x, -d.z), asin(clampf(d.y, -1.0, 1.0)))

## Turns the view gently to a place (index pose) worth seeing now, beside the page on a phone; the visitor's own look ends it at once.
func draw_the_eye_to(place: Vector3) -> void:
	_eye_drawn_to = place
	_look_rest_s = INF

func _a_thumb_steers() -> bool:
	return WfInput.touch != null and WfInput.touch.stick_touch >= 0

func _follow_the_eye(dt: float) -> void:
	if _eye_drawn_to == Vector3.INF:
		return
	var stopped_on_a_rail := move == "LINE" and absf(lv) < 1e-3
	if _look_rest_s < LOOK_REST_S or _a_thumb_steers() or move != "WALK" and not stopped_on_a_rail:
		_eye_drawn_to = Vector3.INF
		return
	var up: Vector3 = loco.deck_up() if move == "WALK" else line.at(ls)[1]
	var want := _look_along(_eye_drawn_to - actor.global_position - up * EYE_UP)
	if WfInput.compact():
		want += Vector2(0.0, -PAGE_BELOW_THE_VIEW_RAD) if _upright() else Vector2(PAGE_BESIDE_THE_VIEW_RAD, 0.0)
	var share := 1.0 - exp(-dt * EYE_DRAWN_RATE_S)
	var turn := Vector2(angle_difference(yaw, want.x), want.y - pitch)
	yaw += turn.x * share
	pitch += turn.y * share
	if turn.length() < 0.01:
		_eye_drawn_to = Vector3.INF

## The view keeps its direction in space where the body's own up swings through the reference axis (the drum, the tube's elbows).
func _keep_view_through_a_turn_of_the_body() -> void:
	var basis_now := ref_basis()
	if _view_kept and move == "LINE" and basis_now.get_rotation_quaternion().angle_to(_view_basis.get_rotation_quaternion()) > 0.25:
		var was := _view_basis * Basis.from_euler(Vector3(pitch, yaw, 0))
		var view := _look_along(-was.z)
		yaw = view.x
		pitch = view.y
	_view_basis = basis_now
	_view_kept = true

## Off the ladder the view comes up from the rungs to the room; a look up or down by the visitor ends it at once.
func _raise_the_view_off_the_ladder(dt: float) -> void:
	if not _view_levels:
		return
	pitch = lerpf(pitch, STANDING_VIEW_PITCH, 1.0 - exp(-dt * EYE_DRAWN_RATE_S))
	_view_levels = move == "WALK" and absf(pitch - STANDING_VIEW_PITCH) > 0.01

func _turn_view_along_the_path(dt: float) -> void:
	if move != "LINE" or absf(lv) < 1e-6 or _look_rest_s < LOOK_REST_S or cmd_override != INF:
		return
	var way := signf(lv)
	var ahead := line.at(clampf(ls + way * PATH_VIEW_AHEAD_M, 0.0, line.length()))[0] as Vector3
	var travel := ahead - (line.at(ls)[0] as Vector3)
	if travel.length() < 0.02:
		travel = line.tangent(ls) * way
	if helm_visit.faces_forward():
		travel = Vector3.RIGHT
	if refuge_store != null and refuge_store.on_the_way():
		travel = refuge_store.gaze()
	var view := _look_along(travel)
	if on_ladder():
		view = Vector2(_look_along(_toward_ladder()).x, -way * LADDER_VIEW_PITCH)
	var ease_view := 1.0 - exp(-dt * 3.0)
	if absf(view.y) < 1.3:
		yaw = lerp_angle(yaw, view.x, ease_view)
	pitch = lerpf(pitch, clampf(view.y, -1.2, 1.2), ease_view)

func _follow_camera(look: Basis, up: Vector3, dt: float) -> Transform3D:
	var room := _room_here()
	if room != _room:
		_room = room
		if room != "":
			follow_cam.open_room()
	var at := actor.global_position + up * float(loco_params.get("camera_height_m", 0.55))
	follow_cam.thing_to_see = ring_places.place_in_reach() if move == "WALK" and ring_places != null and ring_places.use_label() != "" else Vector3.INF
	return follow_cam.follow(get_world_3d().direct_space_state, actor.get_rid(), at, look, up,
		float(loco_params.get("camera_distance_m", 2.4)), dt)

func _give_way_to_the_camera() -> void:
	var eye := get_viewport().get_camera_3d().global_position
	_figure_stands_clear = WfSeeThrough.stands_clear(body_vis, eye, _figure_stands_clear)
	body_vis.visible = body_vis.visible and _figure_stands_clear
	if mentor != null:
		for person: WfDeckPerson in mentor.people():
			person.give_way_to_the_camera(eye)

func _see_the_figure(eye: Transform3D, up: Vector3, dt: float) -> void:
	if fittings == null:
		fittings = WfNearbyFittings.new(self, WfNearbyFittings.LONGEST_FADED_M)
		see_through = WfSeeThrough.new(fittings)
	var shown := []
	if view_out:
		for height_m: float in [0.0, 0.6, -0.5]:
			shown.append(view_root.global_transform * (actor.global_position + up * height_m))
	see_through.step(view_root.get_parent(), view_root.global_transform * eye.origin, shown, dt)
	_make_room_for_the_arms()

## The figure leans into its turns and stops: beside a wall or a shelf only as far as its shoulders have room.
func _lean_clear_of_walls(up: Vector3, dt: float) -> void:
	if move != "WALK":
		return
	var leaning := body_vis.transform.basis.y
	var angle := leaning.angle_to(up)
	if angle < 0.01:
		_lean_allowed = LEAN_FREE
		return
	var toward := (leaning - up * leaning.dot(up)).normalized()
	var sole := body_vis.transform.origin
	var across := up.cross(toward)
	var room := INF
	for across_m: float in ARM_PROBE_ACROSS_M:
		var from := sole + up * SHOULDER_HEIGHT_M + across * across_m
		var q := PhysicsRayQueryParameters3D.create(from, from + toward * ARM_REACH_M, LAYER | OBSTACLE_LAYER, [actor.get_rid()])
		var met := get_world_3d().direct_space_state.intersect_ray(q)
		if not met.is_empty():
			room = minf(room, toward.dot((met["position"] as Vector3) - from))
	var allowed := clampf((room - SHOULDER_HALF_WIDTH_M) / SHOULDER_HEIGHT_M, 0.0, LEAN_FREE)
	_lean_allowed = minf(allowed, move_toward(_lean_allowed, allowed, dt * LEAN_RETURN_RAD_S))
	if angle > _lean_allowed:
		body_vis.transform.basis = Basis(up.cross(leaning).normalized(), _lean_allowed - angle) * body_vis.transform.basis

func _make_room_for_the_arms() -> void:
	if arm_clearance == null:
		return
	var left := body_vis.transform.basis.x
	var ahead := body_vis.transform.basis.z
	arm_clearance.room_m = [_free_width(left, ahead), _free_width(-left, ahead)]
	arm_clearance.room_ahead_m = _free_width(ahead, left)

## The free width from the (leaning) figure's middle toward a side, between hand and elbow height; INF beyond the arms' reach.
func _free_width(toward: Vector3, across: Vector3) -> float:
	var room := INF
	if move != "WALK":
		return room
	for height_m: float in ARM_PROBE_HEIGHTS_M:
		var from := body_vis.transform * Vector3(0.0, height_m, 0.0)
		for across_m: float in ARM_PROBE_ACROSS_M:
			var q := PhysicsRayQueryParameters3D.create(from, from + toward * ARM_REACH_M + across * across_m, LAYER | OBSTACLE_LAYER, [actor.get_rid()])
			var met := get_world_3d().direct_space_state.intersect_ray(q)
			if not met.is_empty():
				room = minf(room, toward.dot((met["position"] as Vector3) - from))
	return room

## The sector the walking body stands in ("A1" .. "B3"), "" in a corridor or off the decks.
func _room_here() -> String:
	if move != "WALK":
		return ""
	var c: Dictionary = stages["circuit"][walk_zone]
	var p := actor.global_position
	var t := atan2(p.y, -p.z) - float(c["phase_rad"])
	for q in c["segments"]:
		var mid := (float(q["t_rad"][0]) + float(q["t_rad"][1])) * 0.5
		if absf(angle_difference(t, mid)) <= (float(q["t_rad"][1]) - float(q["t_rad"][0])) * 0.5:
			return ""
	for q in c["compartments"]:
		if q["kind"] == "sector":
			var sector_t := TAU / 3.0 * (int(str(q["id"]).right(1)) - 1)
			if absf(angle_difference(t, sector_t)) < PI / 3.0:
				return q["id"]
	return ""

const DIAL_PX := Vector2(150, 160)
const UPRIGHT_PHONE_DIAL_PX := Vector2(130, 140)

func _show_gravity_dial() -> void:
	if gravity_dial == null:
		gravity_dial = WfGravityDial.new()
		gravity_dial.skip_pressed.connect(skip_climb)
		layer.add_child(gravity_dial)
	gravity_dial.visible = move == "LINE" and line.zone != "SHIP" and ls >= float(line.marks["port"]) and (_page() == null or mentor != null and _page() == mentor.card)
	if not gravity_dial.visible:
		return
	gravity_dial.size = UPRIGHT_PHONE_DIAL_PX if WfInput.compact() and _upright() else DIAL_PX
	var under_the_buttons := ring_map.position + Vector2(ring_map.size.x - gravity_dial.size.x, ring_map.size.y + SET_VIEW_BUTTON_ROW_PX)
	var fits_below := WfInput.compact() and _upright() or under_the_buttons.y + gravity_dial.size.y < get_viewport().get_visible_rect().size.y * 0.6
	gravity_dial.position = under_the_buttons if fits_below else ring_map.position + Vector2(-gravity_dial.size.x - 10.0, GOAL_LINE_ROW_PX)
	gravity_dial.show_field(actor.field_now.length() / 9.80665, _deck_load() / 9.80665, Vector2(actor.global_position.y, actor.global_position.z).length(),
		"%s skip the climb" % key("exc.jump") if can_skip_climb() else "")

# ---- record ----------------------------------------------------------------------------------------------------------------------------------

var _last_pos := Vector3.ZERO
var max_jump := 0.0
var opening_stop := -1.0          # s of the place wanted on the rail while it catches the body (_catch_at_the_place_wanted)
var opening_passed := false       # the visitor let go at the opening: the next press may go on past it
var branch_to := -1.0             # s of the junction on the boarding line while the hands carry the body to it
var branch_line := "ACCESS_B"
var helm_visit: WfHelmVisit = null
var airlock_visit: WfAirlockVisit = null
var refuge_store: WfRefugeStoreVisit = null
var max_jump_at := ""
func _record() -> void:
	# a frame change never moves the body: the step from the last physics position (the check reads max_jump)
	var p := actor.global_position
	if _last_pos != Vector3.ZERO:
		var j := (p - _last_pos).length() - actor.linear_velocity.length() / Engine.physics_ticks_per_second
		if j > max_jump:
			max_jump = j
			max_jump_at = "%s %s s=%.3f frame %d" % [move, line.id if move == "LINE" else walk_zone, ls, Engine.get_physics_frames()]
	_last_pos = p

func _log(kind: String, data: Dictionary) -> void:
	var e := {"t": snappedf(Time.get_ticks_msec() / 1000.0, 0.01), "kind": kind}
	e.merge(data)
	log.append(e)

static func _vec(v: Vector3) -> Array:
	return [snappedf(v.x, 0.001), snappedf(v.y, 0.001), snappedf(v.z, 0.001)]

# ---- the station whitebox (display: from the rig's boarding stage) ------------------------------------------------------------------------

func _mat(c: Color, emit := 0.0, double := true) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.7
	if emit > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = emit
	if double:
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

## A tube surface of radius r about c + n a from a0 to a1 (seen from both sides).
func _tube(c: Vector3, n: Vector3, r: float, a0: float, a1: float, mat: Material, sides := 48) -> MeshInstance3D:
	var u := n.cross(Vector3.RIGHT).normalized()
	var v := n.cross(u)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in sides:
		var p0 := TAU * i / sides
		var p1 := TAU * (i + 1) / sides
		var e0 := u * cos(p0) + v * sin(p0)
		var e1 := u * cos(p1) + v * sin(p1)
		var q := [c + n * a0 + e0 * r, c + n * a1 + e0 * r, c + n * a1 + e1 * r, c + n * a0 + e1 * r]
		for idx in [0, 1, 2, 0, 2, 3]:
			var e := e0 if idx in [0, 1] else e1
			st.set_normal(-e)
			st.add_vertex(q[idx])
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = mat
	station_root.add_child(mi)
	return mi

func _ring_disc(c: Vector3, n: Vector3, a: float, r0: float, r1: float, mat: Material, sides := 48) -> MeshInstance3D:
	var u := n.cross(Vector3.RIGHT).normalized()
	var v := n.cross(u)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in sides:
		var p0 := TAU * i / sides
		var p1 := TAU * (i + 1) / sides
		var e0 := u * cos(p0) + v * sin(p0)
		var e1 := u * cos(p1) + v * sin(p1)
		var q := [c + n * a + e0 * r0, c + n * a + e0 * r1, c + n * a + e1 * r1, c + n * a + e1 * r0]
		for idx in [0, 1, 2, 0, 2, 3]:
			st.set_normal(n)
			st.add_vertex(q[idx])
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = mat
	station_root.add_child(mi)
	return mi

func _rod(a: Vector3, b: Vector3, r: float, mat: Material, parent: Node3D = null) -> MeshInstance3D:
	var cm := CylinderMesh.new()
	cm.top_radius = r
	cm.bottom_radius = r
	cm.height = a.distance_to(b)
	cm.radial_segments = 10
	var mi := MeshInstance3D.new()
	mi.mesh = cm
	mi.material_override = mat
	var d := (b - a).normalized()
	var side := d.cross(Vector3.RIGHT if absf(d.x) < 0.9 else Vector3.UP).normalized()
	mi.transform = Transform3D(Basis(side, d, side.cross(d)), (a + b) * 0.5)
	(parent if parent != null else station_root).add_child(mi)
	return mi

func _build_station() -> void:
	ship.add_child(station_root)
	station_root.name = "STATION_BOARDING_AREA"
	var b: Dictionary = stages["boarding"]
	var st: Dictionary = b["station"]
	var c := WfLine.g(b["axis"]["origin_m"])
	var n := WfLine.g(b["axis"]["radial"]).normalized()
	var t := WfLine.g(b["axis"]["tangent"]).normalized()
	var wall := _mat(Color(0.80, 0.81, 0.79))
	var tunnel := _mat(Color(0.70, 0.72, 0.74))
	var deck := _mat(Color(0.30, 0.34, 0.42))
	var rail := _mat(Color(0.92, 0.78, 0.22))
	var trim := _mat(Color(0.38, 0.40, 0.43))
	var nr: float = st["node_clear_radius_m"]
	var node: Array = st["node_a_m"]
	var tun: Array = st["tunnel_a_m"]
	_tube(c, n, nr, float(node[0]), float(node[1]), wall)
	_tube(c, n, nr + float(st["wall_m"]), float(node[0]), float(node[1]), _mat(Color(0.55, 0.57, 0.58)))
	_tube(c, n, 0.8, float(tun[0]), float(tun[1]), tunnel)
	_tube(c, n, 0.86, float(tun[0]), float(tun[1]), _mat(Color(0.55, 0.57, 0.58)))
	var face: float = float(b["bores"][3]["a_m"][1])       # the docking face (station_adapter starts there)
	for q in b["bores"]:
		if q["name"] == "station_adapter":
			face = float(q["a_m"][0])
			_tube(c, n, 0.8, float(q["a_m"][0]), float(q["a_m"][1]), trim)
	_ring_disc(c, n, face + 0.02, 0.8, 1.4, trim)                     # the station half of the soft-capture ring, mated
	_ring_disc(c, n, float(node[1]), 0.0, nr, wall)
	_ring_disc(c, n, float(node[0]), 0.8, nr, wall)
	# the painted deck band: an orientation convention on the node's wall (no gravity: nothing stands on it)
	# dock-local angles (human_entry.world): phi from the ship's +X toward the port's tangent
	var u := Vector3.RIGHT
	var v := t
	for q in b["fixtures"]:
		match str(q["shape"]):
			"rod":
				_rod(WfLine.g(q["points"][0]), WfLine.g(q["points"][1]), float(q["radius"]), rail)
			"box":
				var e := u * cos(float(q["phi"])) + v * sin(float(q["phi"]))
				var bm := BoxMesh.new()
				bm.size = Vector3(q["size"][0], q["size"][1], q["size"][2])
				var mi := MeshInstance3D.new()
				mi.mesh = bm
				var emit := 6.0 if str(q["role"]) == "light strip" else 0.0
				mi.material_override = _mat(Color(1.0, 0.95, 0.85) if emit > 0.0 else Color(0.18, 0.22, 0.30), emit)
				mi.transform = Transform3D(Basis(n, e.cross(n), e), c + n * float(q["a"]) + e * float(q["rho"]))
				station_root.add_child(mi)
				if emit > 0.0:
					var l := OmniLight3D.new()
					l.light_color = Color(1.0, 0.95, 0.88)
					l.light_energy = 1.0
					l.omni_range = 4.5
					l.position = c + n * float(q["a"]) + e * (float(q["rho"]) - 0.3)
					station_root.add_child(l)
			"window":
				var e := u * cos(float(q["phi"])) + v * sin(float(q["phi"]))
				var cyl := CylinderMesh.new()
				cyl.top_radius = q["radius"]
				cyl.bottom_radius = q["radius"]
				cyl.height = 0.03
				var mi := MeshInstance3D.new()
				mi.mesh = cyl
				var glass := _mat(Color(0.05, 0.12, 0.22))
				glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				glass.albedo_color.a = 0.35
				mi.material_override = glass
				mi.transform = Transform3D(Basis(e, n, e.cross(n)), c + n * (float(q["a"]) + 0.01) + e * float(q["rho"]))
				station_root.add_child(mi)
			"disc":
				var cyl := CylinderMesh.new()
				cyl.top_radius = q["radius"]
				cyl.bottom_radius = q["radius"]
				cyl.height = 0.06
				var mi := MeshInstance3D.new()
				mi.mesh = cyl
				mi.material_override = _mat(Color(0.45, 0.50, 0.56))
				mi.transform = Transform3D(Basis(u, n, u.cross(n)), c + n * float(q["a"]))
				station_root.add_child(mi)
	# a deck band down the node opposite the panel (an orientation convention only)
	var pa := deg_to_rad(195.0 + 180.0)
	var e2 := u * cos(pa) + v * sin(pa)
	var band := BoxMesh.new()
	band.size = Vector3(float(node[1]) - float(node[0]) - 0.2, 0.01, 0.9)
	var bmi := MeshInstance3D.new()
	bmi.mesh = band
	bmi.material_override = deck
	bmi.transform = Transform3D(Basis(n, e2, n.cross(e2)), c + n * (float(node[0]) + float(node[1])) * 0.5 + e2 * (nr - 0.01))
	station_root.add_child(bmi)
	# the station's own hatch: a disc leaf in the adapter that slides sideways (along the port's tangent) into the collar
	for h in b["hatches"]:
		if h["id"] == "STATION_HATCH":
			var leaf := MeshInstance3D.new()
			var cyl := CylinderMesh.new()
			cyl.top_radius = 0.85
			cyl.bottom_radius = 0.85
			cyl.height = 0.05
			leaf.mesh = cyl
			leaf.material_override = _mat(Color(0.25, 0.42, 0.62))
			var holder := Node3D.new()
			holder.position = c + n * float(h["a"])
			station_root.add_child(holder)
			leaf.transform = Transform3D(Basis(u, n, u.cross(n)), Vector3.ZERO)
			holder.add_child(leaf)
			station_leaf = holder
			holder.set_meta("rest", holder.position)
			holder.set_meta("slide", t * 1.75)
	# signage: what this place is and where the ship is
	var sign := Label3D.new()
	sign.text = "DEVELOPMENT STATION · BOARDING NODE\nTO WAYFARER 001: tunnel, hatch, airlock"
	sign.font_size = 48
	sign.pixel_size = 0.004
	sign.modulate = Color(0.85, 0.9, 1.0)
	var pe := u * cos(deg_to_rad(195.0)) + v * sin(deg_to_rad(195.0))
	# facing into the node (-pe), right-handed so the text does not read mirrored
	sign.transform = Transform3D(Basis(pe.cross(n), n, -pe).orthonormalized(), c + n * (float(node[1]) - 0.4) + pe * (nr - 0.05))
	sign.billboard = BaseMaterial3D.BILLBOARD_DISABLED
	station_root.add_child(sign)
	WfStationDressing.build(self, b)
	_build_boom(c, n)

## STN-002 (display only, not walkable): the telescoping boarding boom behind the node's far-end hatch and the station hub it hangs from. Each
## stage is a coaxial tube on its own mover; the outer stage and the hub stay with the station, the inner stage retracts with the head.
func _build_boom(c: Vector3, n: Vector3) -> void:
	var st: Dictionary = stages["boarding"]["station"]
	if not st.has("boom"):
		return
	var bm: Dictionary = st["boom"]
	var metal := _mat(Color(0.56, 0.58, 0.60))
	var blanket := _mat(Color(0.74, 0.71, 0.64))
	for q in bm["stages"]:
		var mover := Node3D.new()
		mover.name = "STN_" + str(q["name"])
		ship.add_child(mover)
		boom_movers.append([mover, float(q["retract_m"])])
		var r: float = q["radius_m"]
		var a0: float = q["a_m"][0]
		var a1: float = q["a_m"][1]
		for mi in [_tube(c, n, r, a0, a1, metal, 32), _ring_disc(c, n, a0, r - 0.08, r + 0.06, metal, 32)]:
			station_root.remove_child(mi)
			mover.add_child(mi)
	var hub: Dictionary = bm["hub"]
	var cyl := CylinderMesh.new()
	cyl.top_radius = hub["radius_m"]
	cyl.bottom_radius = hub["radius_m"]
	cyl.height = hub["length_m"]
	cyl.radial_segments = 48
	var hmi := MeshInstance3D.new()
	hmi.name = "STN_Hub"
	hmi.mesh = cyl
	hmi.material_override = blanket
	hmi.transform = Transform3D(Basis(Vector3(0, 0, 1), Vector3(1, 0, 0), Vector3(0, 1, 0)), c + n * float(hub["centre_a_m"]))
	ship.add_child(hmi)

# ---- lights ------------------------------------------------------------------------------------------------------------------------------------

func _environment(by_name: Dictionary) -> void:
	world_env.environment = Environment.new()
	var env := world_env.environment
	var hero := WfHeroLook.record()
	env.background_mode = Environment.BG_SKY
	env.sky = WfHeroLook.environment(hero).sky
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("b6c8dc")
	env.ambient_light_energy = AMBIENT_FILL
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	WfInput.quality.ambient_occlusion_on(env)
	add_child(world_env)
	# FUT-003 (boarding.gd): each emitting surface of a light class carries a point light; only the nearest are on
	for record in manifest["nodes"]:
		if not record.has("light") or not by_name.has(record["node"]):
			continue
		var q: Dictionary = record["light"]
		var l := OmniLight3D.new()
		l.light_color = Color(q["color"][0], q["color"][1], q["color"][2]).linear_to_srgb()
		l.light_energy = float(q["energy"]) * 0.65
		l.omni_range = float(q["range_m"])
		l.visible = false
		var nd: Node3D = by_name[record["node"]]
		nd.add_child(l)
		var cc: Array = q["centre_local_runtime_m"]
		l.position = Vector3(cc[0], cc[1], cc[2])
		lamps.append(l)
	var sun := DirectionalLight3D.new()                # a dim inspection key light on the exterior (display only, no sourced sun)
	sun.rotation = Vector3(-0.6, 0.8, 0.0)
	sun.light_energy = 0.35
	sun.light_cull_mask = EXTERIOR_LAYER
	add_child(sun)
	for l: DirectionalLight3D in [WfHeroLook.key_light(hero), WfHeroLook.fill_light(hero)]:
		l.light_cull_mask = OPEN_SPACE_LAYER
		l.light_energy *= SUN_SEEN_FROM_INSIDE
		add_child(l)
		sunlight.append(l)
	_exterior_on_own_layer()

## #148: the key light is a display light for the hull, so only the exterior and shell meshes take it; inside the pressure hull the
## lamps and the fill alone model the space.
func _exterior_on_own_layer() -> void:
	var outside := {}
	for record in manifest["nodes"]:
		if str(record.get("zone", "")) in ["EXTERIOR", "SHELL"]:
			outside[record["node"]] = EXTERIOR_LAYER | (OPEN_SPACE_LAYER if record["zone"] == "EXTERIOR" else 0)
	for mesh in ship.find_children("WF_*", "GeometryInstance3D", true, false):
		var node_name := str(mesh.name).get_slice(".", 0)
		if outside.has(node_name):
			mesh.layers = outside[node_name]

var sunlight: Array[DirectionalLight3D] = []
var _lamp_t := 0.0
func _update_lamps() -> void:
	_lamp_t += get_process_delta_time()
	if _lamp_t < 0.25:
		return
	_lamp_t = 0.0
	var eye := camera.global_position - camera.global_basis.z * camera.near
	var near: Array = []
	for l in lamps:
		l.visible = false
		var d: float = l.global_position.distance_to(eye)
		if d < 14.0:
			near.append([d, l])
	near.sort_custom(func(a, b): return a[0] < b[0])
	for i in range(mini(near.size(), LAMPS_ON)):
		near[i][1].visible = true

# ---- HUD ---------------------------------------------------------------------------------------------------------------------------------------

func _label(l: Control, size: int, pos: Vector2) -> void:
	l.add_theme_font_size_override("normal_font_size" if l is RichTextLabel else "font_size", size)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", 4)
	l.position = pos
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.set("autowrap_mode", TextServer.AUTOWRAP_WORD_SMART)
	l.add_theme_stylebox_override("normal", WfKeyText.dark_panel())
	layer.add_child(l)

func _hud() -> void:
	add_child(layer)
	ending = WfEnding.new(self, layer)
	_label(hud_goal, 17, Vector2(18, 14))
	_label(hud_check, 15, Vector2(18, 150))
	_label(hud_prompt, 17, Vector2(18, 640))
	_label(hud_status, 13, Vector2(18, 720))
	for box in [hud_goal, hud_prompt]:
		box.visible = false
	hud_status.autowrap_mode = TextServer.AUTOWRAP_OFF
	hud_status.modulate = Color(1, 1, 1, 0.75)
	if training_requested():
		ring_map = WfExcursionMap.new()
		ring_map.host = self
		ring_map.size = Vector2(238, 238)
	else:
		_ship_map()
	ring_map.visible = false
	layer.add_child(ring_map)
	get_viewport().size_changed.connect(_layout)
	_layout()

func _ship_map() -> void:
	var guide := WfWalkMapGuide.new(self)
	ring_map = WfCornerMap.new(guide)
	ring_map.wants_open.connect(_toggle_ship_map)
	ship_map = WfShipMap.new(self, guide)
	layer.add_child.call_deferred(ship_map)

func _layout() -> void:
	var sz := get_viewport().get_visible_rect().size
	_fit_field_of_view()
	for l in [hud_goal, hud_prompt, hud_check]:
		l.set_meta("shown", "")
	if WfInput.compact():
		# phone or tablet (MOB-001): the goal and prompt under the page's Exit row on the left, the map under the touch utility row on
		# the right; the stick and the action buttons keep the lower corners; the checklist and status line give way (the map shows %)
		var narrow: bool = WfInput.touch != null and WfInput.touch.narrow()
		var w := sz.x - 150.0 - 36.0 if narrow else minf(sz.x * 0.5, 420.0)
		hud_width = {hud_goal: w, hud_prompt: w, hud_check: w}
		var text_y: float = WfInput.touch.text_top() if WfInput.touch != null else 66.0
		hud_goal.add_theme_font_size_override("normal_font_size", 14)
		hud_goal.position = Vector2(12, text_y)
		hud_prompt.add_theme_font_size_override("normal_font_size", 14)
		hud_prompt.position.x = 12.0
		hud_check.visible = false
		hud_status.visible = false
		if ring_map is WfExcursionMap:
			ring_map.size = Vector2(150, 150)
		var map_y := 74.0
		if WfInput.touch != null:                 # under the touch utility row (an upright phone drops it below the page's Exit row)
			map_y = maxf(map_y, WfInput.touch.text_top())
		_place_the_map(Vector2(sz.x - 12.0, map_y))
		return
	hud_width = {hud_goal: minf(760.0, sz.x - 290.0), hud_prompt: minf(900.0, sz.x - 36.0 - (WfMentorCard.WIDE_PX + 48.0 if mentor != null and mentor.card.visible else 0.0)), hud_check: 420.0}
	_place_the_map(Vector2(sz.x - 12, 12))

func _place_the_map(top_right: Vector2) -> void:
	if ring_map is WfCornerMap:
		ring_map.place(top_right - Vector2(WfCornerMap.size_here().x, 0))
	else:
		ring_map.position = top_right - Vector2(ring_map.size.x, 0)

## Text into a HUD box no wider than its words; it wraps at the box's widest (hud_width).
func _show_text(box: RichTextLabel, plain: String) -> void:
	box.size.y = 0.0                             # shrinks back to the text once it has wrapped
	if box.get_meta("shown", "") == plain:
		return
	box.set_meta("shown", plain)
	box.autowrap_mode = TextServer.AUTOWRAP_OFF
	box.custom_minimum_size.x = 0.0
	box.text = WfKeyText.rich(plain)
	var widest: float = hud_width.get(box, 600.0)
	if box.get_combined_minimum_size().x > widest:
		box.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		box.custom_minimum_size.x = widest
	box.size = Vector2(box.custom_minimum_size.x, 0.0)

const TEXT_READ_IN_S := 5.0
const TEXT_FADES_IN_S := 0.6

## On a phone the goal and the prompt give the picture back once they have been read, and return when they say something new; a changed
## number alone is nothing new.
func _let_read_texts_fade(dt: float) -> void:
	for box in [hud_goal, hud_prompt]:
		var says := _without_numbers(str(box.get_meta("shown", "")))
		if says != box.get_meta("says", "") or not box.visible:
			box.set_meta("says", says)
			box.set_meta("read_for_s", 0.0)
		box.set_meta("read_for_s", float(box.get_meta("read_for_s", 0.0)) + dt)
		var left := 1.0 - (float(box.get_meta("read_for_s")) - TEXT_READ_IN_S) / TEXT_FADES_IN_S
		box.modulate.a = clampf(left, 0.0, 1.0) if WfInput.compact() else 1.0

func _texts_read_again() -> void:
	for box in [hud_goal, hud_prompt]:
		box.set_meta("read_for_s", 0.0)

static func _without_numbers(text: String) -> String:
	var out := ""
	for c in text:
		if not c in "0123456789.":
			out += c
	return out

## The open training page (a learning station or Deadship), or null.
func _page() -> Control:
	if airlock_visit != null and airlock_visit.suit_view != null:
		return airlock_visit.suit_view
	if ring_places != null and ring_places.page() != null:
		return ring_places.page()
	if deadship != null and deadship.panel.visible:
		return deadship.panel
	if shared_air != null and shared_air.panel.visible:
		return shared_air.panel
	if ship_ops != null and ship_ops.panel.visible:
		return ship_ops.panel
	if learning != null and learning.page().visible:
		return learning.page()
	if mentor != null and mentor.card.visible:
		return mentor.card
	if ending.card.visible:
		return ending.card
	return airlock_visit.page() if airlock_visit != null else null

func _at_a_console() -> bool:
	return _page() is WfTrainingConsole or _page() is WfChartTable

## In a suit below a ring's roof hatch, or at the chart table: the place moves the body and says what comes next.
func _held_by_a_place() -> bool:
	return ring_places != null and ring_places.busy()

func _in_the_suit_room() -> bool:
	return airlock_visit is WfSuitRoomVisit and airlock_visit.on_the_way() and airlock_visit.place() != "trunk"

## Somebody at a machine, a table or a suit, or about to start with one, sees only what that moment needs; the engineer's lessons keep their marker and map.
func _busy_with_one_thing() -> bool:
	if _training():
		return false
	return _held_by_a_place() or _in_the_suit_room() or _at_a_console() or _reads_a_prompt() or _page() != null and (mentor == null or _page() != mentor.card)

## In front of a machine, at the Atlas or in one of the rooms, before the first press.
func _reads_a_prompt() -> bool:
	if _page() != null or not _something_to_do_here() or mentor != null and mentor.has_the_word():
		return false
	return _walk_target() in [WfLivingRooms.WALK_TARGET, WfRingPlaces.WALK_TARGET] or learning != null and learning.stands_in_a_bay(_learning_in_reach())

## On a phone a page takes the band between the top row and the touch buttons (WfPagePanel): the goal, prompt and map step aside while
## it is open (the page names the step and the next action, the touch buttons the actions) and come back when it closes. The player's
## own Map choice is kept.
func _page_hud() -> void:
	if not _ring_seen and (ring_index() >= 0 or ring_map is WfCornerMap):
		_ring_seen = true
		ring_map.visible = true
	var one_thing := _busy_with_one_thing()
	var greeting := _is_greeting()
	var hide := WfInput.compact() and _page() != null or one_thing or greeting or ending.showing or _tour_sight() != null and _tour_sight().is_open()
	var among_the_suits := _in_the_suit_room() and _page() == null
	hud_goal.visible = not hide or among_the_suits and map_goal.leads()
	hud_prompt.visible = not hide or (greeting or _held_by_a_place() or _in_the_suit_room() or _reads_a_prompt()) and _page() == null
	hud_status.modulate.a = 0.0 if one_thing or greeting else 1.0
	if tour_pointer != null:
		tour_pointer.visible = not one_thing
	var hide_map := hide and not among_the_suits or ship_map != null and ship_map.visible or WfInput.compact() and move != "WALK" and ring_map is WfExcursionMap
	if hide_map and ring_map.visible:
		ring_map.visible = false
		map_hidden_by_page = true
	elif not hide_map and map_hidden_by_page:
		ring_map.visible = true
		map_hidden_by_page = false

func key(id: String) -> String:
	return "[" + (_jump_button_name() if id == "exc.jump" and WfInput.uses_touch_labels() else WfInput.label(id)) + "]"

func _jump_button_name() -> String:
	if can_skip_climb():
		return "Tap"
	if float_push_label() != "":
		return float_push_label()
	return "Jump" if move == "WALK" else "Push off"

func where() -> String:
	if move == "FLOAT":
		return "trunk"
	if move == "WALK":
		return "ring " + walk_zone.right(1)
	if line.id == WfHelmVisit.LINE_ID:
		return "helm" if helm_visit.inside() else "trunk"
	if line.id == WfAirlockVisit.LINE_ID:
		return airlock_visit.place()
	if refuge_store != null and refuge_store.on_the_way():
		return refuge_store.place()
	if line.id == "BOARD":
		var s1: float = hatch["STATION_HATCH"]["gate"][0]
		if ls < s1:
			return "station"
		if ls < float(hatch["INNER_HATCH"]["gate"][1]):
			return "airlock"
		return "trunk"
	var k := WfFrames.ring_index(line.zone)
	if ls < float(line.marks["port"]):
		return "trunk"
	if ls <= float(line.marks["hold"]) + 1e-6:
		return "drum " + "AB"[k]
	if ls < float(line.marks["run"]):
		return "drum door / tube elbows " + "AB"[k]
	return "crew tube " + "AB"[k]

func _training() -> bool:
	return equipment != null or deadship != null or shared_air != null or ship_ops != null

## The one goal line: where the visitor is heading. What to do for it now is _step_text().
func _goal_text() -> String:
	if ship_ops != null:
		return ship_ops.goal_text()
	if shared_air != null:
		return shared_air.goal_text()
	if deadship != null:
		return deadship.goal_text()
	if equipment != null and equipment.goal_text() != "":
		return equipment.goal_text()
	if refuge_store != null and refuge_store.goal_text() != "":
		return refuge_store.goal_text()
	if ctl.busy():
		return "Undocking and spinning up the rings" if ctl.target == "COAST" else "Stopping the rings and docking"
	if WfAssignments.under_way() != "":
		return WfAssignments.goal_line()
	if map_goal.leads():
		return map_goal.goal_text()
	if tour != null:
		return tour.goal_text()
	var line_out := _excursion_goal()
	if worker != null:
		var outside := WfInspection.walk_goal(self) if WfInspection.selected() and (worker.complete() or WfFirstShift.under_way()) else ""
		line_out = outside if outside != "" else worker.goal_text()
	return line_out

func _homeward() -> bool:
	return progress.values().any(func(rec): return rec["back"] and not rec["returned"])

func _excursion_goal() -> String:
	var docked := ctl.mode == "DOCKED"
	if move == "WALK":
		if learning != null and learning.done.has("LS-UJ011-DEBRIEF"):     # UJ-011: checked out, the trainee leaves the way they came
			return "Debrief done: go back to the station before First Ignition"
		return "Ring %s walked: back to the trunk" % walk_zone.right(1) if progress[walk_zone]["circuit"] \
			else "Walk once round ring %s · %d %% done" % [walk_zone.right(1), int(walked_percent(WfFrames.ring_index(walk_zone)))]
	if line.zone != "SHIP":
		var k := WfFrames.ring_index(line.zone)
		return "Down to ring %s's deck" % "AB"[k] if _goes_down(k) else "Up to the trunk"
	if _homeward():
		return "Back to the station"
	if where() == "station":
		return "Float from the station into Wayfarer" if docked else "On the station: Wayfarer has undocked"
	if where() == "airlock":
		return "Through the airlock into Wayfarer's trunk"
	return "Set the rings turning" if docked else "Visit a ring: float to its opening"

func walked_percent(k: int) -> float:
	return 100.0 * progress["RING_" + "AB"[k]]["bins"].count(1) / BINS

## Whether the visitor on ring k's access line is heading down to its deck: where the tour leads, else until the ring has been walked round.
func _goes_down(k: int) -> bool:
	if _zone_wanted() != "":
		return _leads_to_ring(k)
	return worker == null and not progress["RING_" + "AB"[k]]["circuit"]

func _hold_key(way: float) -> String:
	return key("player.move_forward" if forward_sign() * way > 0.0 else "player.move_back")

## What to do now, in terms of what the visitor sees; it follows the state directly, so it changes the moment a step is done. It names
## the Use key only where Use does that step here (_prompt_text then drops the plain action line).
func _step_text() -> String:
	if ctl.busy():
		return "Hold still on the rail until the rings are ready."
	if _held_by_a_place():
		return ring_places.step_text()
	if move == "WALK":
		if _training() or mentor != null and (mentor.has_the_word() or _walk_target() == "mentor"):
			return ""
		if _at_a_shut_ladder():
			return "The hatch above this ladder is shut. The way up is in %s." % WfDeckWay.ladder_room(self, WfFrames.ring_index(walk_zone))
		if map_goal.leads():
			return map_goal.deck_step()
		if tour != null:
			return tour.deck_step()
		if worker != null:
			return worker.step_text()
		return "Walk back to the ladder." if progress[walk_zone]["circuit"] else ""
	if _side_visit() != null:
		return _side_visit().step_text()
	if worker != null and worker.step_text() != "" and not map_goal.leads():
		return worker.step_text()
	if move == "FLOAT":
		return "Nothing slows you now: catch a rail before you drift on." if actor.grip == null else ""
	if line.id == "BOARD":
		return _boarding_step() if where() != "trunk" else _trunk_step()
	var k := WfFrames.ring_index(line.zone)
	return _access_step(k, _goes_down(k))

func _boarding_step() -> String:
	if where() == "airlock":
		return _airlock_step()
	if ctl.mode != "DOCKED":
		return "The hatch opens again when Wayfarer docks."
	return "" if _homeward() else "There is no floor here: hold %s to pull yourself along the rails to Wayfarer's hatch." % _hold_key(1.0)

## Both hatches of the airlock are never open together, so the one behind is shut before the one ahead opens.
func _airlock_step() -> String:
	var way := -1.0 if _homeward() else 1.0
	var ahead := _hatches_ahead(way)
	if ahead.is_empty() or hatch[ahead[0]]["target"] >= 1.0:
		return "Hold %s: float on through the open hatch." % _hold_key(way)
	var partner := "INNER_HATCH" if ahead[0] == "OUTER_HATCH" else "OUTER_HATCH"
	var next: String = partner if hatch[partner]["target"] > 0.0 else ahead[0]
	var step := "close the hatch behind you. Only one of the two may be open at a time." if next == partner else "open the hatch ahead."
	if _hatch_in_reach() == next:
		return "Press %s: %s" % [key("exc.use"), step]
	return "Hold %s: float on to the next hatch." % _hold_key(way) if next == ahead[0] else "Look back at the open hatch and press %s: %s" % [key("exc.use"), step]

func _hatches_ahead(way: float) -> Array:
	return (["OUTER_HATCH", "INNER_HATCH"] if way > 0.0 else ["INNER_HATCH", "OUTER_HATCH"]).filter(func(id):
		var gate: Array = hatch[id]["gate"]
		return ls < float(gate[1]) if way > 0.0 else ls > float(gate[0]))

func _trunk_step() -> String:
	if branch_to >= 0.0:
		if refuge_store != null and refuge_store.on_the_rail_to_it() != "":
			return refuge_store.on_the_rail_to_it()
		return "Into the helm room." if branch_line == WfHelmVisit.LINE_ID else airlock_visit.on_the_rail_to_it() if branch_line == WfAirlockVisit.LINE_ID else "Into ring B's violet opening."
	if ctl.mode == "DOCKED":
		return "Float back through the airlock to the station: hold %s." % _hold_key(-1.0) if _homeward() \
			else "Press %s: Wayfarer undocks and its rings start to turn." % key("exc.ops")
	if tour == null and _homeward():
		return "Press %s: the rings stop and Wayfarer docks." % key("exc.ops")
	if tour != null and tour.complete() and not map_goal.leads():
		return ""
	if side_line_wanted() != "":
		return _step_to_the_side_line()
	if ring_b_in_reach() and (tour == null and not map_goal.leads() or _leads_to_ring(1)):
		return "Press %s: float into ring B's violet opening right beside you." % key("exc.use")
	if _leads_to_ring(1):
		return "Hold %s: float to the violet opening of ring B." % _hold_key(signf(float(line.marks["RING_B"]) - ls))
	if _leads_to_ring(0):
		return "Hold %s: float to the blue opening of ring A at the end of the trunk." % _hold_key(1.0)
	return "The violet opening leads to ring B, the blue one at the end of the trunk to ring A."

func _step_to_the_side_line() -> String:
	var to_the_helm := side_line_wanted() == WfHelmVisit.LINE_ID
	if side_line_wanted() == WfShipPlan.REFUGE:
		return _step_to_the_refuge()
	var visit: Node3D = helm_visit if to_the_helm else airlock_visit
	var place := "helm room" if to_the_helm else "suit room" if WfSuitRoomPlan.on() else "EVA airlock"
	if visit != null and visit.in_reach():
		return "Press %s: into the %s." % [key("exc.use"), place]
	return "Hold %s: float to the %s." % [_hold_key(signf(float(line.marks[side_line_wanted()]) - ls)), place]

func _step_to_the_refuge() -> String:
	if refuge_store.port_in_reach() == WfShipPlan.REFUGE:
		return "Press %s: into the refuge." % key("exc.use")
	return "Hold %s: float to the refuge." % _hold_key(signf(float(line.marks[WfShipPlan.REFUGE]) - ls))

func ring_b_in_reach() -> bool:
	return move == "LINE" and line.id == "BOARD" and branch_to < 0.0 and absf(ls - float(line.marks["RING_B"])) < BRANCH_REACH_S

## The way between the trunk and ring k's deck: the opening's gate, the drum (which turns with the ring or stands with the trunk), the ladder.
func _access_step(k: int, down: bool) -> String:
	var ring: String = "AB"[k]
	var on := _hold_key(1.0 if down else -1.0)
	var hold := float(line.marks["hold"])
	if on_ladder():
		return "Climb down the ladder (hold %s): you get heavier with every rung." % on if down \
			else "Climb the ladder (hold %s): you get lighter with every rung." % on
	var mode: String = drum[k]["mode"]
	if not mode in ["DESPUN", "SYNCED"]:
		return "Hold on: the drum is %s." % ("starting to turn with ring %s" % ring if drum[k]["to"] == "RING" else "coming to rest")
	if ls > hold + 1e-6:
		return "Hold %s: %s." % [on, "on to the ladder" if down else "into the drum, the round lock between ring and trunk"]
	if ls < hold - 1e-6:
		if not down:
			return "Hold %s: float out into the trunk." % on
		if closures[_port_gate(k)]["value"] < 0.999:
			return "Press %s: open the gate to ring %s." % [key("exc.use"), ring] if closures[_port_gate(k)]["target"] < 1.0 else "The gate is opening."
		return "Hold %s: float into the drum, the round lock between trunk and ring." % on
	if down:
		return "Press %s: the drum starts to turn with ring %s." % [key("exc.use"), ring] if mode == "DESPUN" \
			else "Hold %s: the door to ring %s is open, float on to the ladder." % [on, ring]
	return "Press %s: the drum comes to rest and opens to the trunk." % key("exc.use") if mode == "SYNCED" \
		else "Hold %s: float out into the trunk." % on

func _nothing_here() -> String:
	if move == "WALK":
		return "Nothing to use here. Walk up to a door, a ladder or a console first."
	return "Nothing to use here yet. Float on first."

const LADDER_LABEL := "Use · climb ladder"
const RING_B_LABEL := "Use · into ring B"

## On a phone a door that is open and shuts behind the visitor asks for no button.
func _shuts_by_itself(door: String) -> bool:
	return WfInput.uses_touch_labels() and automatic_doors != null and circ_doors[door]["target"] >= 1.0

## The short label of what E (the Use button) works now, "" when nothing is in reach (the same order as use()).
func use_label() -> String:
	if ending.showing:
		return "Use · go outside"
	if move == "FLOAT":
		if actor.grip != null:
			if inspection_use_label() != "":
				return inspection_use_label()
			return "Use · work station" if worker != null and worker.station_in_reach() else "Use · back to the rail"
		return "Use · catch rail" if actor.nearest_reachable(handholds) != null else ""
	if inspection_use_label() != "":
		return inspection_use_label()
	if worker != null and worker.station_in_reach():
		return "Use · work station"
	if move == "LINE":
		if line.zone != "SHIP" and absf(ls - float(line.marks["hold"])) < 1e-6 and absf(lv) < 1e-9:
			return {"DESPUN": "Use · turn the drum", "SYNCED": "Use · stop the drum"}.get(drum[WfFrames.ring_index(line.zone)]["mode"], "")
		var h := _hatch_in_reach()
		if h != "":
			return "Use · %s %s hatch" % ["close" if hatch[h]["target"] > 0.0 else "open", "outer" if h == "OUTER_HATCH" else "inner"]
		if helm_visit.use_label() != "":
			return helm_visit.use_label()
		if airlock_visit != null and airlock_visit.use_label() != "":
			return airlock_visit.use_label()
		if refuge_store != null and refuge_store.use_label() != "":
			return refuge_store.use_label()
		if ring_b_in_reach():
			return RING_B_LABEL
		if line.zone != "SHIP" and ls < float(line.marks["port"]) + 1e-6 and float(line.marks["port"]) - ls < USE_REACH_S \
				and closures[_port_gate(WfFrames.ring_index(line.zone))]["value"] < 0.999:
			return "Use · open gate"
		if mentor != null and mentor.use_label() != "":
			return "Use · " + mentor.use_label()
		return ""
	if _held_by_a_place():
		return ring_places.use_label()
	if deadship != null and deadship.use_label() != "":
		return deadship.use_label()
	if shared_air != null and shared_air.use_label() != "":
		return shared_air.use_label()
	if ship_ops != null and ship_ops.use_label() != "":
		return ship_ops.use_label()
	var w := _walk_target()
	var ls_i := _learning_in_reach()
	if ls_i >= 0 and (learning.open == ls_i or w == ""):
		return "Use · %s" % (learning.next_label() if learning.open == ls_i else learning.short_offer(ls_i))
	if w == WfLivingRooms.WALK_TARGET:
		return living_rooms.use_label()
	if w == "sight":
		return "Use · " + _tour_sight().use_label()
	if w == WfRingPlaces.WALK_TARGET:
		return ring_places.use_label()
	if w == "mentor":
		return "Use · " + mentor.use_label() if mentor.use_label() != "" else ""
	if w == "ladder":
		return LADDER_LABEL
	if w != "" and not _shuts_by_itself(w):
		return "Use · %s door" % ("close" if circ_doors[w]["target"] > 0.0 else "open")
	return ""

## MOB-001 touch controls now: the stick along the line (1d) or on the deck (2d), the look drag, the buttons that do something here and now, and
## everything else in the menu (wf_touch.gd draws and routes them; the buttons send the same actions as the keys).
func touch_state() -> Dictionary:
	var now := _touch_controls()
	now["training"] = _training()
	now["asks"] = mentor != null and mentor.has_the_word() and mentor.use_label() != ""
	return now if actor != null else {}

func _touch_controls() -> Dictionary:
	if actor == null:
		return {}
	if ship_map != null and ship_map.visible:
		return {"move": "", "look": false, "actions": [], "close": ["exc.map", "Close"], "probe": touch_probe, "panels": ship_map.touch_panels()}
	if _page() is WfChartTable:
		return {"move": "", "look": false, "actions": [], "close": ["exc.use", "Close"], "probe": touch_probe, "panels": [_page()]}
	if _at_a_console():
		return {"move": "", "look": false, "actions": [], "whole_screen": true, "probe": touch_probe, "panels": [_page()]}
	if _tour_sight() != null and _tour_sight().is_open():
		return {"move": "2d", "look": false, "actions": [["exc.use", _tour_sight().use_label(), "primary_game"], ["exc.ops", _tour_sight().ops_label(), "game"]],
			"menu": [["exc.map", "Map"]], "stick_hint": "walk on", "probe": touch_probe, "panels": [_tour_sight().card]}
	var acts := []
	var u := use_label()
	if u != "":
		acts.append(["exc.use", on_a_button(u), "primary_game"])
	var listens := mentor != null and mentor.has_the_word()
	if ship_ops != null:
		if ship_ops.ops_label() != "":
			acts.append(["exc.ops", on_a_button(ship_ops.ops_label()), "game"])
	elif shared_air != null:
		if shared_air.ops_label() != "":
			acts.append(["exc.ops", on_a_button(shared_air.ops_label()), "game"])
	elif deadship != null:
		if deadship.ops_label() != "":
			acts.append(["exc.ops", on_a_button(deadship.ops_label()), "game"])
	elif equipment != null and move == "WALK" and equipment.in_reach(actor.global_position, walk_zone):
		acts.append(["exc.ops", on_a_button(equipment.op_label()), "game"])
	if ending.showing:
		return {"move": "1d" if move == "LINE" else "2d", "look": false, "actions": [["exc.use", on_a_button(u), "primary_game"], ["exc.ops", "Back inside", "game"]],
			"menu": [["exc.eva", "Outside"], ["exc.helm", "Helm"]], "stick_hint": "back inside", "probe": touch_probe, "panels": [ending.card]}
	if _held_by_a_place():
		if ring_places.ops_label() != "":
			acts.append(["exc.ops", on_a_button(ring_places.ops_label()), "game"])
		return {"move": "", "look": true, "actions": acts, "probe": touch_probe, "panels": [hud_prompt].filter(_can_be_read)}
	if mentor != null and mentor.ops_label() != "":
		acts.append(["exc.ops", on_a_button(mentor.ops_label()), "game"])
	elif ring_places != null and ring_places.ops_label() != "":
		acts.append(["exc.ops", on_a_button(ring_places.ops_label()), "game"])
	elif airlock_visit != null and airlock_visit.ops_label() != "":
		acts.append(["exc.ops", on_a_button(airlock_visit.ops_label()), "game"])
	elif move == "LINE" and line.id == "BOARD" and ls > float(hatch["OUTER_HATCH"]["gate"][1]) and not ctl.busy():
		if ctl.mode == "DOCKED" or tour == null:
			acts.append(["exc.ops", "Undock" if ctl.mode == "DOCKED" else "Dock", "game"])
	if move == "WALK" and not _training() and not listens:
		acts.append(["exc.jump", "Jump", "game"])
	elif float_push_label() != "":
		acts.append(["exc.jump", on_a_button(float_push_label()), "game"])
	var now := {"move": "1d" if move == "LINE" else ("" if move == "FLOAT" else "2d"), "look": true, "actions": acts,
		"menu": [["exc.map", "Map"]] if _map_can_show() else [],
		"stick_hint": ("climb / down" if on_ladder() else "up / down") if move == "LINE" else "walk",
		"probe": touch_probe, "panels": [hud_goal, hud_prompt].filter(_can_be_read) + [ring_map] + ([_page()] if _page() != null else [])}
	if not _training():
		var more := _more_controls()
		now["menu"] += more["menu"]
		now["local"] = more["local"]
	return now

static func on_a_button(label: String) -> String:
	var words := label.trim_prefix("Use · ").trim_prefix("Ops · ")
	return words.left(1).to_upper() + words.substr(1)

func _can_be_read(box: Control) -> bool:
	return box.modulate.a > 0.0

func _more_controls() -> Dictionary:
	var here := [["exc.view", "From your eyes" if view_out else "From behind"]]
	if tour != null:
		here.append(["exc.next", "Another place first"])
		if move == "LINE" and line.id == "BOARD" and where() == "trunk" and ctl.mode == "COAST" and not ctl.busy():
			here.append(["exc.ops", "Dock at the station"])
	return {"menu": here + [["exc.eva", "Outside"], ["exc.helm", "Helm"], ["set_view.open", "Rooms"]], "local": {"set_view.open": set_view.open}}

## The excursion state a browser check reads (-- --touch-probe).
func touch_probe() -> Dictionary:
	return {"scene": "excursion", "move": move, "line": line.id if move == "LINE" else "", "s": snappedf(ls, 0.001), "zone": walk_zone,
		"mode": ctl.mode, "use": use_label(), "yaw": snappedf(yaw, 0.001), "pitch": snappedf(pitch, 0.001),
		"pos": [snappedf(actor.global_position.x, 0.001), snappedf(actor.global_position.y, 0.001), snappedf(actor.global_position.z, 0.001)]}

## The one prompt: a passing message, then what to do now, else what the keys do here.
func _prompt_text() -> String:
	var step := prompt if prompt != "" else "" if _something_to_do_here() else _step_text()
	prompt = ""
	var actions := _action_lines()
	if step.contains(key("exc.use")):
		actions = actions.filter(func(a): return not str(a).begins_with(key("exc.use")))
	if WfInput.compact() and refusal_t > 0.0:
		return refusal
	return "\n".join([refusal if refusal_t > 0.0 else "", step, "  ·  ".join(actions)].filter(func(l): return l != ""))

## At a machine, a table or a suit the way to the next stop would hide what a press does here.
func _something_to_do_here() -> bool:
	if move != "WALK" or _training() or _held_by_a_place():
		return false
	var target := _walk_target()
	return target in [WfLivingRooms.WALK_TARGET, WfRingPlaces.WALK_TARGET] or target == "" and _learning_in_reach() >= 0

func _action_lines() -> Array:
	var the_buttons_say_it := WfInput.uses_touch_labels()
	if the_buttons_say_it:
		return []
	var out: Array = []
	var use_now := use_label().trim_prefix("Use · ")
	if move == "LINE":
		var said_on_the_card := mentor != null and mentor.card.visible and use_now == mentor.use_label()
		if use_now != "" and not use_now.ends_with(" the drum") and not said_on_the_card:          # the step names what the drum does next
			out.append("%s %s" % [key("exc.use"), use_now])
		if float_push_label() != "" and worker != null:
			out.append("%s let go" % key("exc.jump"))
		return out
	if move == "FLOAT":
		if use_now != "":
			out.append("%s %s" % [key("exc.use"), use_now])
		if float_push_label() != "":
			out.append("%s push off" % key("exc.jump"))
		return out
	if _held_by_a_place():
		return [["exc.use", use_now], ["exc.ops", ring_places.ops_label()]].filter(func(act): return act[1] != "") \
			.map(func(act): return "%s %s" % [key(act[0]), act[1]])
	var target := _walk_target()
	var ls_i := _learning_in_reach()
	if deadship != null and deadship.use_label() != "" or shared_air != null and shared_air.use_label() != "" or ship_ops != null and ship_ops.use_label() != "":
		out.append("%s %s" % [key("exc.use"), use_now])
	elif ls_i >= 0 and (learning.open == ls_i or target == ""):
		out.append("%s %s" % [key("exc.use"), learning.next_label() if learning.open == ls_i else learning.offer(ls_i)])
	elif target == "mentor":
		if use_now != "" and not mentor.card.visible:
			out.append("%s %s" % [key("exc.use"), use_now])
	elif target == "sight":
		if not _tour_sight().is_open():
			out.append("%s %s" % [key("exc.use"), use_now])
	elif target in [WfLivingRooms.WALK_TARGET, WfRingPlaces.WALK_TARGET]:
		out.append("%s %s" % [key("exc.use"), use_now])
	elif target == "ladder":
		out.append("%s climb the ladder" % key("exc.use"))
	elif target != "":
		var shut: bool = circ_doors[target]["target"] < 1.0
		var which := "door " + target.trim_prefix("CIRC.") if _training() else "the door"
		out.append("%s %s %s%s" % [key("exc.use"), "open" if shut else "close", which, ": " + _room_behind(target) if shut and not _training() else ""])
	var ops_now := ring_places.ops_label() if ring_places != null else ""
	if ship_ops != null:
		ops_now = ship_ops.ops_label()
	elif shared_air != null:
		ops_now = shared_air.ops_label()
	elif deadship != null:
		ops_now = deadship.ops_label()
	elif equipment != null and equipment.in_reach(actor.global_position, walk_zone):
		out.append(equipment.prompt(key("exc.ops")))
	if ops_now != "":
		out.append("%s %s" % [key("exc.ops"), ops_now.trim_prefix("Ops · ")])
	return out

## The learning station in reach while walking a ring, -1 none.
func _learning_in_reach() -> int:
	if learning == null or move != "WALK" or mentor != null and mentor.has_the_word() and learning.open < 0:
		return -1
	return learning.in_reach(actor.global_position, walk_zone)

const PAGE_BUTTONS_PX := 48.0              # the page's Exit link and the Controls button stand in the bottom left corner

func _place_desktop_hud() -> void:
	var sz := get_viewport().get_visible_rect().size
	hud_status.reset_size()
	hud_status.position = Vector2(sz.x - 18.0 - hud_status.size.x, sz.y - 12.0 - hud_status.size.y)
	hud_prompt.position = Vector2(18, minf(sz.y - PAGE_BUTTONS_PX, hud_status.position.y - 8.0) - hud_prompt.size.y)
	hud_check.position.y = hud_goal.position.y + hud_goal.size.y + 8.0

## Where the tour's marker may not stand: the HUD's boxes and the ring map.
func pointer_obstacles() -> Array:
	return [hud_goal, hud_prompt, hud_check, hud_status, ring_map, gravity_dial, _page(), set_view.open_button if set_view != null else null].filter(func(c): return c != null and c.is_visible_in_tree() and c.modulate.a > 0.0) \
		.map(func(c): return (c as Control).get_global_rect())

## Beside those, the tour pointer's words and a phone's own buttons and sticks.
func marks_obstacles() -> Array:
	return pointer_obstacles() + _pointer_words() + (WfInput.touch.occupied() if WfInput.touch != null else [])

func _pointer_words() -> Array:
	return [tour_pointer.text_box] if tour_pointer != null and tour_pointer.is_visible_in_tree() else []

func _step_list() -> Array:
	var out: Array = []
	for r in progress:
		if worker != null or tour != null:
			break
		var rec: Dictionary = progress[r]
		if r == "RING_B" and not rec["boarded"] and not progress["RING_A"]["returned"]:
			continue
		var ring: String = str(r).right(1)
		out.append_array(["%s Reach ring %s" % [_tick(rec["boarded"]), ring], "%s Once round ring %s" % [_tick(rec["circuit"]), ring],
			"%s Back aboard the station" % _tick(rec["returned"])])
	if worker != null:
		out.append_array(worker.lines())
		out.append_array(WfInspection.walk_lines())
	if learning != null and not learning.stations.is_empty():
		out.append(learning.count_line())
	return out

func _tick(yes: bool) -> String:
	return "[x]" if yes else "[ ]"

var _quiet_g := 0.0
var _g_standing := 0.0
var _spin_told := false
var _learning_told := false

const STANDING_M_S := 0.3
const RUNNING_M_S := 2.0
const FELT_CHANGE_G := 0.06

## Said once, when it first happens: why running changes the visitor's weight.
func _tell_about_the_spin(g: float) -> void:
	if _spin_told or _training() or move != "WALK":
		return
	var speed := actor.linear_velocity.length()
	if speed < STANDING_M_S:
		_g_standing = g
	elif speed > RUNNING_M_S and _g_standing > 0.0 and absf(g - _g_standing) > FELT_CHANGE_G:
		_spin_told = true
		say("You feel %s: running with the ring's spin makes you heavier, against it lighter." % ("heavier" if g > _g_standing else "lighter"))

func _tell_about_learning_points() -> void:
	if _learning_told or _training() or _walk_target() != "" or _learning_in_reach() < 0 or learning.is_machine(_learning_in_reach()):
		return
	_learning_told = true
	say("This is a learning point: a console that explains itself.")

func _update_hud() -> void:
	_show_text(hud_goal, _goal_text())
	if learning != null:
		if move == "WALK":
			learning.update(actor.global_position, walk_zone, get_viewport().get_visible_rect().size)
			_tell_about_learning_points()
		elif learning.open >= 0:
			learning.close()
	var lines_out: Array = []
	if equipment != null:
		equipment.update()
	if deadship != null and deadship.verified:
		lines_out.append_array(deadship.lines())
		deadship.update_panel(get_viewport().get_visible_rect().size)
	if shared_air != null and shared_air.verified:
		lines_out.append_array(shared_air.lines())
		shared_air.update_panel(get_viewport().get_visible_rect().size)
	if ship_ops != null and ship_ops.verified:
		lines_out.append_array(ship_ops.lines())
		ship_ops.update_panel(get_viewport().get_visible_rect().size)
	map_goal.step()
	if tour != null:
		tour.sight.update_card(get_viewport().get_visible_rect().size)
	if mentor != null:
		var talked := mentor.card.visible
		mentor.update_card(get_viewport().get_visible_rect().size)
		if mentor.card.visible != talked:
			_layout()
	var was_over := ending.card.visible
	ending.update_card(get_viewport().get_visible_rect().size)
	if ending.card.visible != was_over:
		_layout()
	_page_hud()
	hud_check.visible = not lines_out.is_empty() and not WfInput.compact()
	_show_text(hud_check, "\n".join(lines_out))
	_show_text(hud_prompt, _prompt_text())
	if hud_prompt.get_meta("shown") == "":
		hud_prompt.visible = false
	if WfInput.compact():
		hud_prompt.position.y = hud_goal.position.y
		hud_goal.visible = hud_goal.visible and not hud_prompt.visible
	else:
		_place_desktop_hud()
	_let_read_texts_fade(get_process_delta_time())
	var g := actor.field_now.length() / 9.80665
	_tell_about_the_spin(g)
	_quiet_g = lerpf(_quiet_g, g, minf(1.0, get_process_delta_time() * 1.5))
	hud_status.text = " · ".join(["Simulation", where(), str(bay_fronts.here().get("name", "")), "%.1f g" % _quiet_g, "ring spin-up shown %d× faster" % int(TIMELAPSE) if ctl.busy() else "",
		WfSession.flight_line()].filter(func(t): return t != ""))      # WF-9: the ship flies on while the visitor walks
