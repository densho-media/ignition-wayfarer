class_name WfHelmCamera
extends RefCounted
## The helm's camera. On a voyage it films the flight by itself, one shot for each phase; a drag or the wheel hands it to the visitor, and
## the film goes on at the next phase once the visitor has let go. A shot is {focus, away, up, frame_m}: the point looked at, the unit
## vector from there to the eye, the picture's upper side and the radius that has to fit. Scene axes: bow +X, dorsal +Y. Presentation only.

const RESTS_S := 6.0
const BLEND_S := 2.6
const HAND_BLEND_S := 0.7
const MIDDLE := Vector3(-5, 0, 0)
const TUGS := Vector3(170, 0, 0)
const ENGINES := Vector3(-205, 0, 0)
const TUGS_FRAME_M := 125.0
const SHIP_FRAME_M := 235.0
const BURN_FRAME_M := 185.0
const ENGINES_FRAME_M := 75.0
const TURN_FRAME_M := 260.0
const LEAVING_AWAY := Vector3(0.72, 0.24, 0.65)
const ENGINES_WATCHED_S := 6.0
const DRIFT_RAD_S := 0.012
const ARRIVAL_FRAME_M := 250.0
const ARRIVED_FOV_DEG := 32.0
const ARRIVED_UPRIGHT_FOV_DEG := 40.0
const FOV_FOLLOWS_S := 0.9
const LIFT_A_SECOND := 0.12
const LIFT_OF_THE_COVERED := 0.25
const WORLD_ASIDE_RAD := deg_to_rad(32.0)
const SHIP_ASIDE_RAD := deg_to_rad(11.0)
const SHIP_ASIDE_ON_A_PHONE_RAD := deg_to_rad(3.0)
const MOST_DRIFT_RAD := 0.5
const BESIDE_TURN := 0.55

var filming := false
var calm := WfWebPage.reduced_motion()
var _helm: Node3D
var _shot := ""
var _shot_s := 0.0
var _phase_s := INF
var _still := {}
var _from := {}
var _blend_s := 0.0
var _blend_of_s := 0.0
var _rested_s := 0.0
var _pose := {}
var _film_waits := false
var _hull_side := Vector3.ZERO
var _dt := 0.0
var _lifted_share := 0.0

func _init(helm: Node3D) -> void:
	_helm = helm

func film() -> void:
	filming = true
	_film_waits = false
	_shot = ""

func give_to_visitor() -> void:
	_rested_s = 0.0
	if not filming:
		return
	filming = false
	_film_waits = true
	_start("hand", HAND_BLEND_S)

func keep_with_visitor() -> void:
	give_to_visitor()
	_film_waits = false

func cut() -> void:
	_blend_s = 0.0
	_pose = {}
	_shot = ""

## The visitor's own view turns to something new without a jump.
func ease_by_hand() -> void:
	if not filming:
		_start("hand", BLEND_S)

func phase_changed() -> void:
	_phase_s = 0.0
	if _film_waits and _rested_s > RESTS_S:
		film()

## Places the camera for this frame. `by_hand` is the visitor's own view as a shot.
func place(dt: float, camera: Camera3D, by_hand: Dictionary) -> void:
	_dt = dt
	if calm:
		_blend_s = 0.0
	_rested_s += dt
	_shot_s += dt
	_phase_s += dt
	var wanted := by_hand
	if filming:
		var name := _shot_name()
		if name != _shot:
			_start(name, BLEND_S)
		wanted = _film_shot()
	wanted["distance_m"] = wanted.get("distance_m", _distance_for(camera, wanted.get("frame_m", SHIP_FRAME_M)))
	_blend_s = maxf(0.0, _blend_s - dt)
	camera.fov = lerpf(camera.fov, _wanted_fov_deg(), 1.0 if calm or _pose.is_empty() else 1.0 - exp(-dt / FOV_FOLLOWS_S))
	_pose = wanted if _blend_s <= 0.0 or _from.is_empty() else _between(_seen_from_the_ship(_from), wanted, smoothstep(0.0, 1.0, 1.0 - _blend_s / _blend_of_s))
	camera.position = _pose["focus"] + _pose["away"] * _pose["distance_m"]
	camera.look_at(_pose["focus"], _pose["up"])
	_keep_the_ship_above_the_stages(dt, camera)

func _keep_the_ship_above_the_stages(dt: float, camera: Camera3D) -> void:
	var wanted: float = _helm.voyage_helm.stages.covered_share() * LIFT_OF_THE_COVERED if _helm.voyage_helm != null else 0.0
	_lifted_share = wanted if calm else move_toward(_lifted_share, wanted, dt * LIFT_A_SECOND)
	var picture_height_m: float = 2.0 * _pose["distance_m"] * tan(deg_to_rad(camera.fov) * 0.5)
	camera.position -= camera.basis.y * picture_height_m * _lifted_share

## In orbit the picture is narrower, so the world that was reached is large in it.
func _wanted_fov_deg() -> float:
	if _helm.model is WfVoyage and _helm.model.phase == "PORT" and _helm.model.port != "LUNA_YARD" and _helm.voyage_helm.preview == null:
		return ARRIVED_UPRIGHT_FOV_DEG if _upright() else ARRIVED_FOV_DEG
	return WfDepartureWatch.FOLLOW_FOV_DEG

func away() -> Vector3:
	return _pose.get("away", Vector3.BACK)

func distance_m() -> float:
	return _pose.get("distance_m", 0.0)

func _start(name: String, blend_s: float) -> void:
	_shot = name
	_shot_s = 0.0
	_still = {}
	if name != "world":
		_hull_side = Vector3.ZERO
	_from = _fixed_to_the_stars(_pose) if not _pose.is_empty() else {}
	_blend_of_s = blend_s
	_blend_s = blend_s

func _fixed_to_the_stars(pose: Dictionary) -> Dictionary:
	var to_stars: Basis = _helm.solar.ecliptic_to_godot().inverse()
	return pose.merged({"away": to_stars * pose["away"], "up": to_stars * pose["up"]}, true)

func _seen_from_the_ship(pose: Dictionary) -> Dictionary:
	var to_scene: Basis = _helm.solar.ecliptic_to_godot()
	return pose.merged({"away": (to_scene * pose["away"]).normalized(), "up": (to_scene * pose["up"]).normalized()}, true)

static func _between(a: Dictionary, b: Dictionary, share: float) -> Dictionary:
	var toward := _turned(a["away"], b["away"], share)
	var up := _turned(a["up"], b["up"], share)
	if absf(up.dot(toward)) > 0.99:
		up = toward.cross(Vector3.RIGHT if absf(toward.x) < 0.9 else Vector3.BACK)
	return {"focus": (a["focus"] as Vector3).lerp(b["focus"], share), "away": toward, "up": up,
		"distance_m": exp(lerpf(log(a["distance_m"]), log(b["distance_m"]), share))}

static func _turned(a: Vector3, b: Vector3, share: float) -> Vector3:
	if a.dot(b) < -0.999:
		a = (a + a.cross(Vector3.UP if absf(a.y) < 0.9 else Vector3.RIGHT).normalized() * 0.05).normalized()
	return a.slerp(b, share).normalized()

static func _distance_for(camera: Camera3D, frame_m: float) -> float:
	var picture := camera.get_viewport().get_visible_rect().size
	var half_height := tan(deg_to_rad(camera.fov) * 0.5)
	return frame_m / minf(half_height, half_height * picture.x / picture.y)

# --------------------------------------------------------------------------------------------------------------------------------- the film

func _drift_rad() -> float:
	return 0.0 if calm else DRIFT_RAD_S * _shot_s

func _shot_name() -> String:
	var voyage: WfVoyage = _helm.model
	match voyage.phase:
		"TOW": return "tugs"
		"CLEAR": return "leaving" if _helm.voyage_helm.yard.visible else "world"
		"TURN", "FLIP": return "turn %d" % voyage.turn_t0
		"BURN", "BRAKE":
			return ("engines " if _phase_s < ENGINES_WATCHED_S and not voyage.scene_hurried else "flight ") + voyage.phase
		"COAST": return "flight BURN"
		"HAND", "LOST": return _shot if _shot != "" else "world"
	return "world"

func _film_shot() -> Dictionary:
	match _shot.get_slice(" ", 0):
		"tugs": return {"focus": TUGS, "away": LEAVING_AWAY.normalized().rotated(Vector3.UP, _drift_rad()), "up": Vector3.UP, "frame_m": TUGS_FRAME_M}
		"leaving": return {"focus": MIDDLE, "away": LEAVING_AWAY.normalized().rotated(Vector3.UP, _drift_rad()), "up": Vector3.UP, "frame_m": SHIP_FRAME_M}
		"turn": return _seen_from_the_ship(_kept(_beside_the_turn))
		"engines": return {"focus": ENGINES, "away": _on_the_sunny_side(Vector3(-0.72, 0.24, 0.65)), "up": Vector3.UP, "frame_m": ENGINES_FRAME_M}
		"flight":
			if _shot == "flight BRAKE":
				return _toward_the_goal()
			var drift := minf(_drift_rad(), MOST_DRIFT_RAD)
			return {"focus": MIDDLE, "away": _on_the_sunny_side(Vector3(-0.62, 0.28, 0.73).rotated(Vector3.UP, drift)), "up": Vector3.UP, "frame_m": SHIP_FRAME_M if _upright() else BURN_FRAME_M}
	return _kept(_toward_the_goal).duplicate() if _helm.model.phase == "MOORED" else _toward_the_goal()

## The ship on the left, the world it goes to large on the right; upright pictures have no room beside, so there it stands above.
func _toward_the_goal() -> Dictionary:
	var world: Vector3 = _helm.voyage_helm.goal_direction()
	if _helm.model.phase == "MOORED" or _upright():
		return _toward(world)
	var beside := _beside_the_line_to(world)
	var away := -world * cos(WORLD_ASIDE_RAD) + beside * sin(WORLD_ASIDE_RAD)
	var right := (world - away * world.dot(away)).normalized()
	var distance := _distance_for(_helm.cam, ARRIVAL_FRAME_M)
	return {"focus": MIDDLE + right * distance * tan(SHIP_ASIDE_ON_A_PHONE_RAD if WfInput.compact() else SHIP_ASIDE_RAD), "away": away, "up": away.cross(right), "distance_m": distance}

## The side from which the hull shows its length. It follows the turning ship slowly, because with the bow on the line every side is as good.
## In orbit the view goes round with the world.
func _beside_the_line_to(world: Vector3) -> Vector3:
	var shows_length := (Vector3.RIGHT - world * world.x) * (1.0 if world.x > 0.0 else -1.0)
	if _hull_side == Vector3.ZERO:
		_hull_side = shows_length if shows_length.length() > 0.1 else _helm.away_from(world)
	if _helm.model.phase != "PORT":
		_hull_side += shows_length * _dt
	_hull_side = (_hull_side - world * _hull_side.dot(world)).normalized()
	return _hull_side

func _upright() -> bool:
	var picture: Vector2 = _helm.get_viewport().get_visible_rect().size
	return picture.y > picture.x

func _kept(shot: Callable) -> Dictionary:
	if _still.is_empty():
		_still = shot.call()
	return _still

func _toward(place: Vector3) -> Dictionary:
	return {"focus": MIDDLE, "away": _helm.away_from(place), "up": Vector3.UP, "frame_m": SHIP_FRAME_M}

func _on_the_sunny_side(away_m: Vector3) -> Vector3:
	var sun: Vector3 = _helm.solar.shown.get("SUN", {"dir": Vector3.BACK})["dir"]
	return Vector3(away_m.x, away_m.y, away_m.z * (1.0 if sun.z >= 0.0 else -1.0)).normalized()

## Looks along the axis the ship turns about, from the side the Sun lights, and holds still among the stars while the ship swings round.
func _beside_the_turn() -> Dictionary:
	var voyage: WfVoyage = _helm.model
	var from := _vector(voyage.turn_from)
	var axis := from.cross(_vector(voyage.turn_to))
	axis = axis.normalized() if axis.length() > 1e-3 else Vector3(0, 0, 1)
	var place: Array = voyage.sample()["r"]
	var sun := -Vector3(place[0], place[1], place[2]).normalized()
	if axis.dot(sun) < -0.1 or absf(axis.dot(sun)) <= 0.1 and axis.z < 0.0:
		axis = -axis
	var beside := sun - axis * sun.dot(axis)
	var toward := (axis + (beside.normalized() if beside.length() > 0.1 else from) * BESIDE_TURN).normalized()
	return {"focus": MIDDLE, "away": toward, "up": toward.cross(from).normalized(), "frame_m": TURN_FRAME_M}

static func _vector(unit: PackedFloat64Array) -> Vector3:
	return Vector3(unit[0], unit[1], unit[2])
