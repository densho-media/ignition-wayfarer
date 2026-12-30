class_name WfContactFeel
extends RefCounted
## What a visitor notices of a contact with the ship: what they touched and how fast, a short push of the camera and loose arms and legs
## swinging on. Display only; the contact itself is the physics'.

const TOLD_FROM_M_S := 0.15
const AGAIN_AFTER_S := 1.5
const STEPS_REMEMBERED := 4
const CAMERA_PUSH_M_PER_M_S := 0.10
const CAMERA_PUSH_MAX_M := 0.35
const PUSH_PEAK_S := 0.09
const PUSH_OVER_S := 0.8
const TANK_SKIN_M := 1.5
const NAMES := {"SHIP_TANK": "a tank", "SHIP_SHIELD": "the Bow Shield", "SHIP_DRIVE": "a drive engine", "SHIP_STRUCTURE": "the ship's frame",
	"SHIP_RADIATOR": "a radiator", "SHIP_RING": "a habitat ring", "HULL_COLLAR": "the hull", "BROW_FRONT": "the Bow Shield", "BROW_AFT": "the Bow Shield",
	"BROW_RIM": "the Bow Shield's rim", "BROW_TRUSS": "the frame behind the Bow Shield", "DUST_LANCE": "the Dust Lance",
	"AIRLOCK_EVA_FITTING": "the airlock", "SUIT_ROOM_HULL": "the suit room", "EVA_STATION_RACK": "the equipment station", "Drone": "the drone"}

var ops                              # WfEvaOps
var last_m_s := 0.0
var last_part := ""
var _velocities: Array[Vector3] = []
var _since_s := INF
var _push := Vector3.ZERO
var _calm := WfWebPage.reduced_motion()

func _init(o) -> void:
	ops = o

func step(dt: float) -> void:
	_since_s += dt
	var body: WfEvaBody = ops.suit
	var now := body.linear_velocity
	if body.contacts > 0 and not body.held and not body.standing and _since_s > AGAIN_AFTER_S:
		var before := now
		for earlier in _velocities:
			if (earlier - now).length() > (before - now).length():
				before = earlier
		var into := (before - now).normalized()
		if before.dot(into) >= TOLD_FROM_M_S:
			_touched(into, before.dot(into))
	_velocities.append(now)
	if _velocities.size() > STEPS_REMEMBERED:
		_velocities.pop_front()

func _touched(into: Vector3, approach_m_s: float) -> void:
	_since_s = 0.0
	last_m_s = approach_m_s
	last_part = part_name(ops.suit.contact_with, ops.suit.global_position)
	_push = into * minf(last_m_s * CAMERA_PUSH_M_PER_M_S, CAMERA_PUSH_MAX_M)
	ops.suit_rig.swing_limbs()
	ops.say("You touched %s at %.1f m/s." % [last_part, last_m_s])

## The solid's name for a visitor: tanks by the number painted on them.
func part_name(solid: String, at: Vector3) -> String:
	if solid == "SHIP_TANK":
		for tank in ops.pkg.get("tank_names", []):
			var a := WfEvaPkg.v(tank["a"])
			var nearest := Geometry3D.get_closest_point_to_segment(at, a, WfEvaPkg.v(tank["b"]))
			if at.distance_to(nearest) < float(tank["radius_m"]) + TANK_SKIN_M:
				return "tank " + str(tank["name"]).split(" ")[1]
	return NAMES.get(solid, "the ship")

func camera_push() -> Vector3:
	if _calm or _since_s > PUSH_OVER_S:
		return Vector3.ZERO
	return _push * (_since_s / PUSH_PEAK_S) * exp(1.0 - _since_s / PUSH_PEAK_S)
