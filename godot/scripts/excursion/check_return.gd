class_name WfReturnCheck
extends RefCounted
## Coming back to a kept place (-- --check-return): starts at places all round both rings from a body lying across the deck, and
## fails where the visitor does not end up standing on the deck nearby. Prints one WF_GODOT_RETURN line and quits.

const EVERY_M := 2.0
const SETTLE_TICKS := 40
const NEARBY_M := 3.0

var h: WfExcursion
var fails: Array = []
var places := 0

func run(host: WfExcursion) -> void:
	h = host
	await _ticks(20)
	for k in 2:
		await _round(k)
	print("WF_GODOT_RETURN " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "places": places, "fails": fails}))
	h.get_tree().quit(0 if fails.is_empty() else 1)

func _ticks(n: int) -> void:
	for i in n:
		await h.get_tree().physics_frame

func _round(k: int) -> void:
	var ring := "RING_" + "AB"[k]
	var last := Vector3.INF
	for q in h.stages["circuit"][ring]["circuit_m"]:
		var at := h._feet_on(WfLine.g(q))
		if last != Vector3.INF and last.distance_to(at) < EVERY_M:
			continue
		last = at
		places += 1
		_lie_across_the_deck()
		h._ring_start(k, {"on": ring, "at": [at.x, at.y, at.z], "heading": [1.0, 0.0, 0.0]})
		var started := h.actor.global_position
		await _ticks(SETTLE_TICKS)
		var moved := h.actor.global_position.distance_to(started)
		if h.put_back > 0 or not h.actor.standing or moved > NEARBY_M:
			fails.append({"ring": ring, "asked": h._vec(at), "started": h._vec(started), "ended": h._vec(h.actor.global_position), "standing": h.actor.standing})
		h.put_back = 0

## The attitude a body can be left in by the page before, a quarter turn off upright.
func _lie_across_the_deck() -> void:
	h.actor.global_basis = Basis(Vector3.RIGHT, PI * 0.5) * h.actor.global_basis
	PhysicsServer3D.body_set_state(h.actor.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, h.actor.global_transform)
