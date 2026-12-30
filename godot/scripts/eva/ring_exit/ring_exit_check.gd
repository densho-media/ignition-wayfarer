class_name WfRingExitCheck
extends Node
## Headless check of the way out of a turning ring (-- --check-ring-exit): out to the main airlock by the buttons, on into the ordinary
## spacewalk, back in to the hatch, then the four places to let go against the ring exit numbers of the package. One WF_GODOT_RING_EXIT line.

const MOST_FRAMES := 60000
const JUMP_ROOM_M := 0.05
const TIME_WITHIN_S := 0.05
const SPEED_WITHIN_M_S := 0.1

var ops
var fails := []
var notes := {}
var _was := Vector3.INF

func _process(dt: float) -> void:
	var way: WfRingExit = ops.ring_exit
	if not way.on() or way.stage in [WfRingExit.Stage.CHOOSING, WfRingExit.Stage.FLYING]:
		_was = Vector3.INF
		return
	var here: Vector3 = ops.suit.global_position
	var allowed := absf(way._rate()) * way.radius_m() * dt + float(ops.pkg["rules"]["walk_speed_m_s"]) * dt * 2.0 + JUMP_ROOM_M
	if _was != Vector3.INF and _was.distance_to(here) > allowed:
		_expect(false, "the body jumps %.2f m at %s, %.2f m along" % [_was.distance_to(here), WfRingExit.Stage.keys()[way.stage], way.along_m])
	_was = here

func run(o) -> void:
	ops = o
	await _frames(5)
	var way: WfRingExit = ops.ring_exit
	_expect(way.on() and way.stage == WfRingExit.Stage.CHOOSING and way.hud.menu.visible, "the menu of the ring exit does not open")
	way.way_out()
	await _frames(2)
	_near(way.weight_g(), way.radius_m() * pow(way._rate(), 2) / float(ops.pkg["standard_gravity_m_s2"]), 1e-3, "weight on the roof")
	ops.do_action("evaops.go")
	await _until(func(): return way.stage == WfRingExit.Stage.STILL)
	_expect(way.stage == WfRingExit.Stage.STILL, "the way out does not reach the still rail")
	_expect(way.weight_g() < 1e-6, "weight on the still rail")
	ops.do_action("evaops.fast")
	await _until(func(): return way.arrived)
	_expect(way.at_the_airlock(), "the way out does not reach the main airlock")
	ops.do_action("evaops.interact")
	await _frames(30)
	_expect(not way.on() and ops.suit.held and ops.hold_id == way.spec["ends_at"] and ops.rail.on(), "the spacewalk does not go on from the main airlock")
	_expect(Engine.time_scale == 1.0 and is_equal_approx(ops.cam.near, WfRingExit.NEAR_M) and ops.hud.visible, "the spacewalk keeps something of the ring exit")
	way.start()
	way.way_in()
	ops.do_action("evaops.go")
	await _until(func(): return way.arrived)
	_expect(way.arrived and way.stage == WfRingExit.Stage.ROOF, "the way in does not reach the hatch")
	for place in way.spec["let_go"]["places"]:
		await _let_go(way, place)
	ops.do_action("evaops.map")
	await _frames(2)
	_expect(way.stage == WfRingExit.Stage.CHOOSING, "the menu does not come back")
	print("WF_GODOT_RING_EXIT ", JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	get_tree().quit(0 if fails.is_empty() else 1)

## Beyond the roof the flight can also meet the still keel beside the rings, so the open flights start where they pass it.
const LETS_GO_AT_DEG := 180.0

func _turn_to(way: WfRingExit, deg: float) -> void:
	await _until(func(): return absf(wrapf(way.spoke_deg_now() - deg, -180.0, 180.0)) < 2.0)

const AID_THAT_STOPS_AT_THE_HUB := "evaops.frame"

func _let_go(way: WfRingExit, place: Dictionary) -> void:
	await _turn_to(way, LETS_GO_AT_DEG)
	way.let_go_at(place["id"])
	await _frames(1)
	_near(way.flight.speed_m_s, float(place["speed_m_s"]), SPEED_WITHIN_M_S, "speed %s" % place["id"])
	if place["id"] == "HUB":
		ops.do_action(AID_THAT_STOPS_AT_THE_HUB)
		await _until(func(): return way.flight.ends != WfRingFlight.Ends.FLIES)
		_expect(way.flight.ends == WfRingFlight.Ends.STOPS, "the suit jets do not stop the flight from the hub")
	else:
		await _until(func(): return way.flight.ends != WfRingFlight.Ends.FLIES)
		if place["meets"] == "ROOF":
			_expect(way.flight.ends == WfRingFlight.Ends.ROOF, "%s does not meet the roof" % place["id"])
			_near(way.flight.t, float(place["after_s"]), TIME_WITHIN_S, "time to the roof")
			_near(way.flight.meets_with_m_s, float(place["onto_the_ring_m_s"]), SPEED_WITHIN_M_S, "speed onto the roof")
		else:
			_expect(way.flight.ends == WfRingFlight.Ends.SHADE, "%s does not fly out of the shadow" % place["id"])
			_near(way.flight.left_the_shade_s, float(place["after_s"]), TIME_WITHIN_S, "time to the shadow's edge %s" % place["id"])
			_expect(float(way.spec["aids"][0]["push_m_s2"]) < float(place["stay_m_s2"]), "suit jets hold somebody beside the ring")
	notes[place["id"]] = [snappedf(way.flight.t, 0.01), way.how_it_ended()]

func _expect(holds: bool, else_say: String) -> void:
	if not holds and else_say not in fails:
		fails.append(else_say)

func _near(value: float, wanted: float, within: float, what: String) -> void:
	_expect(absf(value - wanted) <= within, "%s is %.3f, not %.3f" % [what, value, wanted])

func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func _until(done: Callable) -> void:
	for i in MOST_FRAMES:
		if done.call():
			return
		await get_tree().process_frame
	_expect(false, "waited in vain at %s" % str(ops.ring_exit.probe()))
