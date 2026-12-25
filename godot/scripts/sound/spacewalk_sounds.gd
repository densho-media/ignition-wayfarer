class_name WfSpacewalkSounds
extends WfSceneSounds
## In the suit: outside there is no air, so only the suit itself (breath, fan, radio) and what its gloves, boots and thrusters pass on
## through contact can be heard. A drone that flies free is silent. In the airlock the chamber's own sounds fade with its air.

const HELMET_LETS_THROUGH := 0.5
const RAIL_HAND_EVERY_M := 0.4
const HARD_BUMP_M_S := 1.0
const WORK_SETTLES_S := 12.0
const MESSAGE_KEPT_S := 2.0
const JUST_SAID_S := 1.0

var ops: WfEvaOps
var work := 0.0

func _init(spacewalk: WfEvaOps) -> void:
	ops = spacewalk

func _listen(dt: float) -> void:
	if ops.suit == null or not is_instance_valid(ops.cam) or not ops.cam.is_inside_tree():
		return
	ear = Transform3D(ops.cam.global_basis.orthonormalized(), ops.suit.global_position)
	var hands_move: bool = ops.rail.moving != 0
	var legs_move: bool = ops.suit.boots != null and ops.suit.boots.count() > 0 and ops.suit.walk_cmd.length() > 0.1
	work = lerpf(work, 0.8 if hands_move or legs_move else 0.1, 1.0 - exp(-dt / WORK_SETTLES_S))
	voice("breath", "breath", "suit", IN_AIR, 0.7, {"tone": breaths_per_minute(work)})
	voice("suit_fan", "fan", "suit", IN_AIR, 0.6)
	voice("thrusters", "jet", "suit", THROUGH_STRUCTURE, 0.5 * minf(1.0, ops.suit.alloc.duty_sum()))
	if ops.airlock.built() and (ops.airlock.inside() or ops.suit.held):
		airlock(ops.airlock.cycle, ops.airlock.chamber.global_transform * ops.airlock.chamber.at(4.0), HELMET_LETS_THROUGH if ops.airlock.inside() else 0.0, ops.suit.held)
	_contacts()
	_words()

func _contacts() -> void:
	if turned("held", ops.suit.held) and ops.suit.held:
		event("grip", "suit", THROUGH_STRUCTURE, 0.8)
	elif turned("hand", floori(ops.rail.place() / RAIL_HAND_EVERY_M)) and ops.rail.moving != 0:
		event("grip", "suit", THROUGH_STRUCTURE, 0.6)
	if ops.suit.boots != null:
		if rose("boots_on", ops.suit.boots.captures):
			event("boot", "suit", THROUGH_STRUCTURE, 0.9)
		if rose("boots_off", ops.suit.boots.lifts) or turned("boots_armed", ops.suit.boots.armed) and not ops.suit.boots.armed:
			event("unboot", "suit", THROUGH_STRUCTURE, 0.7)
	if rose("bump", -ops.feel._since_s):
		event("knock", "suit", THROUGH_STRUCTURE, 1.0, {"tone": minf(1.0, ops.feel.last_m_s / HARD_BUMP_M_S)})
	if turned("tether", ops.suit.tether_on):
		event("clip", "suit", THROUGH_STRUCTURE, 0.8)
	if turned("drone_on_suit", ops.docked) or turned("backpack", ops.backpack.worn):
		event("knock", "suit", THROUGH_STRUCTURE, 0.7, {"tone": 0.3})

func _words() -> void:
	if not ops.messages.is_empty():
		var last: Dictionary = ops.messages[-1]
		if turned("said", [last["at"], WfSpokenGuide.without_numbers(last["t"])]) and ops.t_sim - float(last["at"]) < JUST_SAID_S:
			message = last["t"]
			event("radio", "suit", IN_AIR, 0.5)
	guidance = ops.hud._card()

func keep_on_screen(text: String) -> void:
	for said in ops.messages:
		if said["t"] == text:
			said["at"] = maxf(said["at"], ops.t_sim - WfEvaHud.MESSAGE_SHOWN_S + MESSAGE_KEPT_S)
