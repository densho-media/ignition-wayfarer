class_name WfAtlas
extends RefCounted
## What a visitor has met of the universe's rules: every file in atlas/rules is one (WfAtlasRule), a bay counts as explored once something in it
## was opened, and a rule is met once its own bay is explored. Kept in the session; nothing here opens or shuts anything.

signal changed

const FOLDER := "res://scripts/atlas/rules"
const KEPT_AS := "atlas"
const BAYS_A_RING := 24
const BAY_DEG := 360.0 / BAYS_A_RING
const RINGS := ["RING_A", "RING_B"]

var rules: Array = []
var circuits: Dictionary                # ring -> its walking circuit in the package
var _explored := {}
var _open := {}                         # bays in which something can be opened today

func _init(of: Dictionary) -> void:
	circuits = of
	for file in files():
		rules.append(load(FOLDER.path_join(file)).new())
	rules.sort_custom(func(a, b): return [a.ring, a.bay_deg] < [b.ring, b.bay_deg])
	for bay in WfSession.habitat.get(KEPT_AS, []):
		_explored[str(bay)] = true

static func files() -> Array:
	return Array(ResourceLoader.list_directory(FOLDER)).filter(func(file): return file.ends_with(".gd"))

static func bay_id(ring: String, deg: int) -> String:
	return "%s %d" % [ring, deg]

## The bay a place of the scene lies in, the ring at its index pose.
func bay_at(ring: String, place: Vector3) -> int:
	return posmod(roundi(rad_to_deg(angle_at(ring, place)) / BAY_DEG), BAYS_A_RING) * int(BAY_DEG)

func angle_at(ring: String, place: Vector3) -> float:
	return atan2(place.y, -place.z) - float(circuits[ring]["phase_rad"])

## `forward_m` from the ring's middle plane, `radius_m` from its axis.
func place_in(ring: String, deg: float, forward_m: float, radius_m: float) -> Vector3:
	var angle := deg_to_rad(deg) + float(circuits[ring]["phase_rad"])
	return Vector3(float(circuits[ring]["centre_x_m"]) + forward_m, radius_m * sin(angle), -radius_m * cos(angle))

func note_open(ring: String, deg: int) -> void:
	_open[bay_id(ring, deg)] = true

func is_open(ring: String, deg: int) -> bool:
	return _open.has(bay_id(ring, deg))

func explore(ring: String, deg: int) -> void:
	_explored[bay_id(ring, deg)] = true
	WfSession.habitat[KEPT_AS] = _explored.keys()
	changed.emit()

func is_explored(ring: String, deg: int) -> bool:
	return _explored.has(bay_id(ring, deg))

func is_met(rule: WfAtlasRule) -> bool:
	return is_explored(rule.ring, rule.bay_deg)

func can_be_met(rule: WfAtlasRule) -> bool:
	return is_open(rule.ring, rule.bay_deg)

func where_to_meet(rule: WfAtlasRule) -> String:
	if is_met(rule):
		return "Met in the %s." % rule.place_name()
	return ("Meet it in the %s." if can_be_met(rule) else "Not open yet: you will meet it in the %s.") % rule.place_name()
