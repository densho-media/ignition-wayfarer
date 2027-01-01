class_name WfWayIn
extends RefCounted
## One press at the hatch brings the astronaut in the way they came out: the backpack or the drone back to the station, hand over hand into
## the airlock, the hatch, the air, and on into the suit room. The visitor watches, looks round, and may stop it at any point.

const WAITS_AT_MOST_S := 8.0
const FLOATS_AT_MOST_S := 40.0
const HANDS_ABOVE_THE_RAIL_M := 0.5

var ops
var on := false
var _waited_s := 0.0
var _hands_sent := false
var _drone_sent := false

func _init(o) -> void:
	ops = o

func begin() -> void:
	on = true
	_waited_s = 0.0
	_hands_sent = false
	_drone_sent = false
	ops.hud.begun = true
	ops.airlock.open_for_somebody_outside()

func stop() -> void:
	on = false
	_hands_sent = false

func stop_and_hold() -> void:
	stop()
	ops.rail.goal_x = null
	ops.say("You stop and hold the rail." if ops.suit.held else "You stop where you float.")

func step(dt: float) -> void:
	if not on:
		return
	if ops.airlock.inside():
		_through_the_airlock()
	elif not ops.suit.held:
		_float_to_the_rail(dt)
	elif ops.backpack.worn:
		_hang_up_the_backpack(dt)
	elif not ops.drone_parked and not _drone_sent:
		_send_the_drone_to_its_socket()
	elif not ops.rail.lies_along_the_rail() and not _hands_sent:
		_lie_along_the_rail(dt)
	elif not ops.drone_station.stowing:
		_hand_over_hand_to(WfAirlockPassage.HOLDS[0])

func _hang_up_the_backpack(dt: float) -> void:
	if ops.backpack.refusal() == "":
		ops.backpack.take_off()
		ops.drone_station.leave_at_the_station()
		ops.say("The backpack is back in its frame at the station.")
		_waited_s = 0.0
		return
	_wait(dt, WAITS_AT_MOST_S, ops.backpack.refusal())

func _wait(dt: float, at_most_s: float, why_it_ends: String) -> void:
	_waited_s += dt
	if _waited_s > at_most_s:
		stop()
		ops.say(why_it_ends, false)

func _float_to_the_rail(dt: float) -> void:
	var above_the_hold: Vector3 = ops.world.exit_hold["p"] + ops.world.rail_up * HANDS_ABOVE_THE_RAIL_M
	if _waited_s == 0.0:
		ops.suit_ctl.mode = WfEvaControl.Mode.ASSIST
		ops.suit_ctl.hold_pos = true
		ops.suit_ctl.hold_point = above_the_hold
	elif not ops.suit_ctl.hold_pos:
		stop()
	elif ops.suit.global_position.distance_to(ops.world.exit_hold["p"]) < float(ops.pkg["rules"]["reach_m"]) and ops.grab():
		ops.suit_ctl.hold_pos = false
		_waited_s = 0.0
		return
	_wait(dt, FLOATS_AT_MOST_S, "Something stands between you and the rail. Fly to it yourself and hold on (%s)." % ops.key("evaops.grab"))

func _send_the_drone_to_its_socket() -> void:
	if not ops.airlock.open_behind():
		return
	_drone_sent = true
	if not ops.docked:
		ops.drone_station.send_to_the_socket()
	elif not ops.drone_station.use():
		stop()

func _lie_along_the_rail(dt: float) -> void:
	if not ops.rail.take():
		stop()
	_wait(dt, WAITS_AT_MOST_S, "Something stands between you and the rail. Let go (%s) and come closer." % ops.key("evaops.grab"))

func _hand_over_hand_to(hold: String) -> void:
	if not ops.airlock.open_behind():
		return
	if ops.airlock.why_not_in() != "":
		stop()
		ops.say(ops.airlock.why_not_in(), false)
	elif not _hands_sent:
		_hands_sent = true
		ops.airlock.turn_the_view_once_inside()
		ops.rail.go_to(WfRailGrip.place_of(ops.world.hold_by_id(hold)))
	elif ops.rail.goal_x == null:
		stop()

func _through_the_airlock() -> void:
	match ops.airlock.cycle.state():
		"OUTER_OPEN":
			if ops.airlock.hands_clear_of_the_hatch() and ops.rail.goal_x == null:
				ops.airlock.use()
			elif ops.rail.goal_x == null:
				stop()
		"OUTER_OPENING", "VENTING", "VACUUM":
			stop()
		"CABIN":
			stop()
			ops.airlock.go_inside()

func words() -> String:
	return "On your way in. %s stops here." % ops.key("evaops.go")
