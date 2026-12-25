class_name WfVoyagePreview
extends RefCounted
## A look ahead (#202): the camera alone travels to a destination and to the day the ship would arrive, while the ship and its clock stay
## where they are. The distance left shrinks by equal factors, so the whole way stays readable. It reads the flight and changes nothing in it.

const TRAVEL_S := 6.0
const SIDE_OF_SUN_DEG := 50.0
const RISE_DEG := 12.0
const FRAMED_RADII := 5.0
const FAR_ORBITS := 4.0
const POINT_SHARES := [30.0, 1.0, 0.03]
const VIEWS := ["", " (the arrival orbit)", ""]
const AU_M := 149597870700.0

var id := ""
var distance_i := 0
var _voyage: WfVoyage
var _from := PackedFloat64Array()
var _from_t := 0.0
var _to_t := 0.0
var _travelled := 0.0

func _init(voyage: WfVoyage, destination: String) -> void:
	_voyage = voyage
	id = destination
	var smp := voyage.sample()
	_from = PackedFloat64Array(smp["r"])
	_from_t = float(smp["t"])
	var days := voyage.days_left() if destination == voyage.target else float(voyage.estimate(destination).get("days", 0.0))
	_to_t = minf(_from_t + (days if days == days else 0.0) * WfVoyage.DAY_S, voyage.end_t)

func advance(dt: float) -> void:
	_travelled = minf(1.0, _travelled + dt / TRAVEL_S)

func arrived() -> bool:
	return _travelled >= 1.0

func nearer_or_farther() -> void:
	distance_i = (distance_i + 1) % VIEWS.size()

func is_point() -> bool:
	return _voyage.destinations[id]["kind"] == "POINT"

func distance_m() -> float:
	var d: Dictionary = _voyage.destinations[id]
	if is_point():
		return float(d["distance_au"]) * AU_M * float(POINT_SHARES[distance_i])
	var framed := FRAMED_RADII * _voyage._radius_m(d["body"])
	return [framed, float(d["radius_m"]), FAR_ORBITS * float(d["radius_m"])][distance_i]

## How far the place looked at (for a region: the eye itself) is from the Sun.
func from_home_m() -> float:
	return distance_m() if is_point() else WfCelestialStates.length(_voyage.body_place(WfVoyage.body_shown(_voyage.destinations[id]["body"]), _to_t))

func view_name() -> String:
	return VIEWS[distance_i] if not is_point() else ""

func days_ahead() -> float:
	return (_to_t - _from_t) / WfVoyage.DAY_S

## What WfSolarView draws instead of the flight's own place: the eye, the day, and the body straight ahead.
func sample() -> Dictionary:
	var share := smoothstep(0.0, 1.0, _travelled)
	var t := lerpf(_from_t, _to_t, share)
	var focus := PackedFloat64Array([0.0, 0.0, 0.0]) if is_point() else _voyage.body_place(WfVoyage.body_shown(_voyage.destinations[id]["body"]), t)
	var stand := _stand(focus)
	var gone := WfCelestialStates.between(stand, _from)
	var whole := maxf(WfCelestialStates.length(gone), 1.0)
	var least := distance_m() / (whole + distance_m())
	var left := (pow(least, share) - least) / (1.0 - least)
	var eye := PackedFloat64Array([stand[0] + gone[0] * left, stand[1] + gone[1] * left, stand[2] + gone[2] * left])
	return {"t": t, "r": [eye[0], eye[1], eye[2]], "bow": WfCelestialStates._unit(WfCelestialStates.between(eye, focus))}

func _stand(focus: PackedFloat64Array) -> PackedFloat64Array:
	var d: Dictionary = _voyage.destinations[id]
	var turn := deg_to_rad(float(d["longitude_deg"])) if is_point() else Vector2(-focus[0], -focus[1]).angle() + deg_to_rad(SIDE_OF_SUN_DEG)
	var rise := deg_to_rad(float(d["latitude_deg"]) if is_point() else RISE_DEG)
	var far := distance_m()
	return PackedFloat64Array([focus[0] + far * cos(rise) * cos(turn), focus[1] + far * cos(rise) * sin(turn), focus[2] + far * sin(rise)])
