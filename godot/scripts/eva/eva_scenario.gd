class_name WfEvaScenario
extends RefCounted
## "EVA — First Flight" (EVA-OPS-001): eight guided stages over the same bodies, gas and controls as free exploration. A stage moves on
## only when the scene's real state says it is done (events from the scene, or a polled condition), never on a timer. The one staged
## intervention, stage 7, vents the suit reserve to its emergency level and says so (counted as used gas, never created).

var ops
var running := false
var stage := 0
var done_flags := {}
var gas0 := 0.0
var rescues_before := 0
var t_stage := 0.0
var finished := false
var first_goal := ""

const STAGES := [
	{"title": "1 PREPARATION", "goal": "You are just outside the EVA hatch, holding the rail. The small unit on your back is your companion drone: while it is docked you fly on its nitrogen. Look at both nitrogen readings, then press %s."},
	{"title": "2 SURFACE", "goal": "Clip your tether (%s) and move hand over hand along the rail (%s). Reach %s."},
	{"title": "3 FREE FLIGHT", "goal": "Push off or thrust to the work site, the yellow fixtures on the tank beside the hatch, brake (%s, assisted) and grip one. Whatever speed you build you must take off again with gas."},
	{"title": "4 DRONE DEPLOYMENT", "goal": "Release the drone (%s): its tongue spring pushes it off your back. Now you fly on the suit's own small reserve."},
	{"title": "5 DRONE FLIGHT", "goal": "Take the drone (%s), fly to another fixture on the tank and inspect it: sensor nose on it within 2.5 m, then %s."},
	{"title": "6 PROPELLANT", "goal": "Bring the drone back to within 3 m of the astronaut and stop relative to it, on less than 0.20 kg of gas for this stage. Every metre per second you build you pay for twice."},
	{"title": "7 RESUPPLY", "goal": "For this exercise your suit has only its emergency nitrogen left. Ask the drone for nitrogen (%s), or fly it yourself: arms (%s), take a nitrogen cartridge from the rack beside the hatch (%s), bring it behind the astronaut and seat it (%s)."},
	{"title": "8 RETURN", "goal": "Return to the EVA hatch. Stow the cartridge at the rack (%s) if one is seated, dock the drone (%s) and grip the rail there (%s)."},
]

func _init(o) -> void:
	ops = o

func start() -> void:
	if not ops.training:
		ops.training = true
	running = false
	ops.training_reset()
	ops.start_free(false)
	running = true
	finished = false
	first_goal = ""
	stage = 0
	done_flags = {}
	t_stage = 0.0
	_remember_the_start()
	ops.tour.guide_on = true
	ops.say("First Flight: a guided spacewalk in eight steps. %s restarts the step you are in, with full tanks." % ops.key("evaops.reset"))

## The hatch start's one simple goal, open until the visitor holds that anchor or starts something else.
func offer_first_goal() -> void:
	first_goal = ops.pkg["exit"]["first_goal"]
	ops.tour.guide_on = true

func _first_goal_card() -> String:
	return "YOUR FIRST GOAL · %s\nLet go of the rail (%s), fly along it (%s) and take hold again (%s) at the number." % [
		ops.world.hold_by_id(first_goal)["label"], ops.key("evaops.grab"), ops.key("evaops.fwd"), ops.key("evaops.grab")]

func card() -> String:
	if not running and first_goal != "":
		return _first_goal_card()
	if not running:
		return "FREE SPACEWALK · %s starts First Flight, a guided spacewalk" % ops.key("evaops.scenario") if not finished else "FIRST FLIGHT COMPLETE · %s flies it again" % ops.key("evaops.scenario")
	var s: Dictionary = STAGES[stage]
	var k = func(id): return ops.key(id)
	var g: String = s["goal"]
	match stage:
		0: g = g % k.call("evaops.interact")
		1: g = g % [k.call("evaops.tether"), k.call("evaops.fwd"), _surface_goal()]
		2: g = g % k.call("evaops.brake")
		3: g = g % k.call("evaops.dock")
		4: g = g % [k.call("evaops.drone"), k.call("evaops.interact")]
		5: g = g + "  (stage gas %.3f kg)" % (gas0 - ops.drone_gas.n2_kg)
		6: g = g % [k.call("evaops.help"), k.call("evaops.arms"), k.call("evaops.gripper"), k.call("evaops.interact")]
		7: g = g % [k.call("evaops.interact"), k.call("evaops.dock"), k.call("evaops.grab")]
	return "FIRST FLIGHT · %s\n%s" % [s["title"], g]

## The buttons that a step of the guided flight needs on a touch screen.
const BUTTONS := [["evaops.interact"], ["evaops.tether"], ["evaops.push"], ["evaops.dock"], ["evaops.drone"], ["evaops.dock"],
	["evaops.help", "evaops.arms"], ["evaops.dock"]]

## The first two steps are done holding on.
func stays_on_the_rail() -> bool:
	return running and stage < 2

func asks_for(id: String) -> bool:
	return running and id in BUTTONS[stage]

const BRIEF := ["The drone rides on your back and carries your nitrogen. %s", "Tether on (%s), then left thumb up along the rail.",
	"Fly to the yellow fixture on the tank and grip it (%s).", "Release the drone: %s", "Steer the drone (%s) to another fixture and inspect it: nose on it, near.",
	"Fly the drone back to you and stop it there. Slowly saves nitrogen.", "Your nitrogen is nearly gone. Ask the drone: %s", "Back to the hatch: dock the drone (%s) and grip the rail (%s)."]
const BRIEF_KEYS := [["evaops.interact"], ["evaops.tether"], ["evaops.grab"], ["evaops.dock"], ["evaops.drone"], [], ["evaops.help"], ["evaops.dock", "evaops.grab"]]

## The step in one line, for a small screen.
func brief() -> String:
	if stage == 1 and ops.suit.tether_on:
		return "2 / 8 · Left thumb up: hand over hand to %s." % _surface_goal()
	if stage == 7 and ops.cartridge_seated != null:
		return "8 / 8 · Bring the empty cartridge to the rack at the hatch (%s)." % ops.key("evaops.interact")
	if stage == 7 and ops.docked:
		return "8 / 8 · Back to the hatch: grip the rail there (%s)." % ops.key("evaops.grab")
	return "%d / 8 · %s" % [stage + 1, BRIEF[stage] % BRIEF_KEYS[stage].map(func(id): return ops.key(id))]

func brief_first_goal() -> String:
	return "Let go (%s), fly along the rail and grip it again at %s." % [ops.key("evaops.grab"), ops.world.hold_by_id(first_goal)["label"]] if ops.suit.held \
		else "Fly along the rail and grip it (%s) at %s." % [ops.key("evaops.grab"), ops.world.hold_by_id(first_goal)["label"]]

func _surface_goal() -> String:
	return ops.world.hold_by_id(ops.pkg["first_flight"]["surface_goal"])["label"]

func event(ev: String) -> void:
	if not running and first_goal != "" and ev == "held:rail:" + first_goal:
		first_goal = ""
		ops.say("Well done: you can fly and hold on. %s starts First Flight, %s opens the map of the ship." % [ops.key("evaops.scenario"), ops.key("evaops.map")])
	if not running:
		return
	done_flags[ev] = true
	if ev.begins_with("held:"):
		done_flags["held_kind:" + ev.split(":")[1]] = true

func _next() -> void:
	stage += 1
	t_stage = 0.0
	done_flags = {}
	gas0 = ops.drone_gas.n2_kg
	rescues_before = ops.rescues
	if stage >= STAGES.size():
		running = false
		finished = true
		ops.say("FIRST FLIGHT COMPLETE: astronaut and drone back at the hatch, docked. Gas used: reserve %.3f kg, drone %.3f kg, cartridges %d."
			% [ops.reserve.used_kg, ops.drone_gas.used_kg, ops.cartridges.size()])
		return
	_remember_the_start()
	_let_the_reserve_out()
	ops.say("Stage " + STAGES[stage]["title"])

func _let_the_reserve_out() -> void:
	if stage == 6:
		var floor_kg: float = ops.reserve.usable_full() * float(ops.pkg["rules"]["emergency_floor_fraction"])
		ops.training_vent_reserve(floor_kg * 0.6)
		ops.say("For this exercise the suit's nitrogen is let out down to %.3f kg." % ops.reserve.usable(), false)

# ---- one step again ---------------------------------------------------------------------------------------------------------------------------

var _start := {}                     # how the step began: who held what where

func _remember_the_start() -> void:
	_start = {"suit": ops.rail.upright_frame() if ops.rail.on() else ops.suit_frame(), "held": ops.suit.held, "hold": ops.hold_id,
		"tether": ops.suit.tether_on, "clip": ops.suit.tether_anchor, "docked": ops.docked, "drone": ops.drone.global_transform,
		"cartridge": ops.cartridge_seated != null, "active": ops.active}

## The step from its beginning, everybody back in place and at rest, with full tanks.
func restart_stage() -> void:
	var step_again := stage
	running = false
	ops.refill()
	ops.start_free(false)
	if not _start["docked"]:
		ops.undock()
	ops.place_suit(_start["suit"])
	ops.suit.held = _start["held"]
	ops.hold_id = _start["hold"]
	ops.suit.hold_anchor = ops.world.hold_by_id(ops.hold_id)["p"] if ops.suit.held else ops.suit.global_position
	ops.suit.tether_on = _start["tether"]
	ops.suit.tether_anchor = _start["clip"]
	if not ops.docked:
		ops.place_drone(_start["drone"])
	if _start["cartridge"]:
		ops.seat_a_fresh_cartridge()
	ops.active = _start["active"]
	ops._checkpoint()
	stage = step_again
	running = true
	ops.tour.guide_on = true
	done_flags = {}
	t_stage = 0.0
	gas0 = ops.drone_gas.n2_kg
	rescues_before = ops.rescues
	_let_the_reserve_out()
	ops.say("Step %d again from its beginning, with full tanks." % (stage + 1))

# ---- where the step leads ---------------------------------------------------------------------------------------------------------------------

func waypoint() -> Dictionary:
	if not running:
		return _to_hold(ops.world.hold_by_id(first_goal)) if first_goal != "" else {}
	match stage:
		0, 1:
			return _to_hold(ops.world.hold_by_id(ops.pkg["first_flight"]["surface_goal"]))
		2:
			return _to_hold(_nearest_fixture(ops.suit.global_position, ""))
		3, 4:
			return _to_hold(_nearest_fixture(ops.drone.global_position, ops.hold_id))
		5:
			return _to(ops.suit.global_position, "Astronaut", ops.drone.global_position)
		6:
			if ops.dops.holding != null:
				return _to(ops.suit.global_position, "Astronaut", ops.drone.global_position)
			return _to(ops.world.station["rack"], "Nitrogen cartridges", ops.drone.global_position)
	if ops.cartridge_seated != null:
		return _to(ops.world.station["rack"], "Cartridge rack", ops.suit.global_position)
	return _to_hold(ops.world.exit_hold)

## A drone flown freely leads back to the astronaut who catches it.
func waypoint_of_the_drone() -> Dictionary:
	return {} if ops.docked else _to(ops.suit.global_position, "Astronaut", ops.drone.global_position)

func _nearest_fixture(from: Vector3, but_not: String) -> Dictionary:
	var best := {}
	for hold in ops.world.holds:
		if hold["kind"] == "work_fixture" and hold["id"] != but_not and (best.is_empty() or from.distance_to(hold["p"]) < from.distance_to(best["p"])):
			best = hold
	return best

func _to_hold(hold: Dictionary) -> Dictionary:
	var label := WfEvaHud._sentence(hold["label"]).replace(" on the tank beside the hatch", "")
	return _to(hold["p"], label, (ops.drone if ops.active == "drone" and not ops.docked else ops.suit).global_position)

func _to(p: Vector3, label: String, from: Vector3) -> Dictionary:
	return {"p": p, "label": label, "distance_m": from.distance_to(p)}

func step(dt: float) -> void:
	if not running:
		return
	t_stage += dt
	var s: WfEvaBody = ops.suit
	var d: WfEvaBody = ops.drone
	match stage:
		0:
			if done_flags.has("ack"):
				_next()
		1:
			if done_flags.has("tether") and s.held and ops.hold_id == ops.pkg["first_flight"]["surface_goal"]:
				_next()
		2:
			if s.held and ops._holds_fixture():
				_next()
		3:
			if not ops.docked and d.global_position.distance_to(s.global_position) > 1.0:
				_next()
		4:
			if done_flags.keys().any(func(x): return String(x).begins_with("inspect:")):
				_next()
		5:
			if not ops.docked and d.global_position.distance_to(s.global_position) < 3.0 and (d.linear_velocity - s.linear_velocity).length() < 0.05:
				if gas0 - ops.drone_gas.n2_kg <= 0.20:
					_next()
				elif t_stage > 1.0 and not done_flags.has("over"):
					done_flags["over"] = true
					ops.say("This step used %.3f kg of drone gas (limit 0.20). %s starts the step again: fly it slower." % [gas0 - ops.drone_gas.n2_kg, ops.key("evaops.reset")], false)
		6:
			if ops.rescues > rescues_before or (done_flags.has("seated") and ops.suit_dv_available() > 0.5):
				_next()
		7:
			if ops.docked and s.held and s.global_position.distance_to(ops.world.exit_hold["p"]) < 2.0:
				_next()
