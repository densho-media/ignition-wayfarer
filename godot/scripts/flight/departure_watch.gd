class_name WfDepartureWatch
extends RefCounted
## Four places to watch one flight from (#250): the helm's forward picture, the lookout in ring A, a drone beside the hull and the Luna Yard.
## Every place only reads the flight of the helm scene, so choosing one moves the eye and never the ship. FOLLOW is the camera that films the
## flight (WfHelmCamera). Seen from the Yard the ship is drawn nearer and smaller by the same factor, which leaves its apparent size true.
## PROTOTYPE: the Yard's place, its observation post and the drone's rules are chosen. Scene axes: bow +X, dorsal +Y.

const FOLLOW := "follow"
const ORDER := [FOLLOW, "helm", "lookout", "drone", "yard"]
const NAMES := {FOLLOW: "FOLLOWING THE FLIGHT", "helm": "FROM THE HELM", "lookout": "FROM THE LOOKOUT", "drone": "FROM THE DRONE", "yard": "FROM THE LUNA YARD"}
const FOLLOW_FOV_DEG := 55.0
const FOLLOW_NEAR_M := 1.0
const UPRIGHT_FOV_DEG := 78.0
const HELM_FOV_DEG := 58.0
const HELM_TURN_MOST := Vector2(0.9, 0.6)
const LOOKOUT_TURN_MOST := Vector2(0.5, 0.45)
const LOOKOUT_NEAR_M := 0.05
const DRONE_FLIES_IN := ["MOORED", "TOW", "CLEAR", "COAST", "PORT"]
const DRONE_CLEARANCE_M := 35.0
const DRONE_FROM_X_M := 120.0
const DRONE_TO_X_M := -130.0
const DRONE_LOOKS_AHEAD_M := 30.0
const DRONE_LAP_S := 150.0
const DRONE_AWAY := Vector2(0.75, 0.42)
const DRONE_FOV_DEG := 52.0
const YARD_POST := Vector3(60.0, 38.0, 150.0)       # from the berth's end at the bow
const YARD_TURN_MOST := Vector2(PI, 1.2)
const YARD_FOV_DEG := 50.0
const YARD_UPRIGHT_FOV_DEG := 96.0
const TELESCOPE := [1.0, 8.0, 40.0]       # Godot draws no picture narrower than 1 degree
const SHIP_DRAWN_WITHIN_M := 1500.0
const NO_DELAY_BELOW_S := 1.0

var place := FOLLOW
var calm := false
var telescope_i := 0
var ship_scale := 1.0
var hidden_by := ""
var _helm: Node3D
var _turned := Vector2.ZERO
var _flown_s := 0.0

func _init(helm: Node3D) -> void:
	_helm = helm
	calm = WfWebPage.reduced_motion()

func watching() -> bool:
	return place != FOLLOW

func from_the_yard() -> bool:
	return place == "yard"

func offered() -> Array:
	return ORDER.filter(func(name): return name != "helm" and (name != "drone" or drone_may_fly()) and (name != "yard" or _yard_is_near()))

func _yard_is_near() -> bool:
	return _helm.voyage_helm.yard_pose()["far_m"] < WfVoyageHelm.YARD_SEEN_WITHIN_M

## The drone keeps to the rule of the spacewalk: engine off, and home before the ship turns for a burn.
func drone_may_fly() -> bool:
	return _voyage().phase in DRONE_FLIES_IN and not _voyage().thrusting()

func next_place() -> void:
	var places := offered()
	go_to(places[(places.find(place) + 1) % places.size()])

func go_to(name: String) -> void:
	place = name
	telescope_i = 0
	_turned = Vector2.ZERO
	_flown_s = 0.0
	_show_the_ship_as_it_is()

func _show_the_ship_as_it_is() -> void:
	hidden_by = ""
	_scale_ship(1.0)
	_helm.show_ship(true)
	_helm.cam.fov = FOLLOW_FOV_DEG
	_helm.cam.near = FOLLOW_NEAR_M
	_helm.solar.override_sample = {}

func look(by: Vector2) -> void:
	var finer: float = 1.0 / TELESCOPE[telescope_i]
	var most: Vector2 = {"helm": HELM_TURN_MOST, "lookout": LOOKOUT_TURN_MOST, "drone": Vector2(INF, 1.2), "yard": YARD_TURN_MOST}[place]
	_turned = (_turned + by * finer).clamp(-most, most)
	if place == "drone" and _beside_the_cradle():
		_turned = _turned.clamp(Vector2(-0.9, -0.35), Vector2(0.45, 0.7))

func next_telescope() -> bool:
	if not from_the_yard():
		return false
	telescope_i = (telescope_i + 1) % TELESCOPE.size()
	_turned = Vector2.ZERO
	return true

func camera_button() -> String:
	return "Zoom" if from_the_yard() else "Cam"

func welcome() -> String:
	match place:
		"helm": return "The helm has no window. This is the picture of its forward camera."
		"lookout": return "The lookout in ring A. You look up through its window, across the ship. The rings stand still in this picture."
		"drone": return "A drone flies beside the hull and keeps %d m clear. It comes home before the main engine lights." % int(DRONE_CLEARANCE_M)
		"yard": return "You stand at the Luna Yard and see the ship go. %s changes the telescope." % (camera_button() if WfInput.compact() else WfVoyageHelm._key("helm.camera"))
	return "The camera follows the flight."

# ----------------------------------------------------------------------------------------------------------------------------- where the eye is

func place_camera(dt: float, camera: Camera3D) -> void:
	if not calm:
		_flown_s += dt
	camera.near = LOOKOUT_NEAR_M if place == "lookout" else FOLLOW_NEAR_M
	match place:
		"helm": _from_the_helm(camera)
		"lookout": _from_the_lookout(camera)
		"drone": _from_the_drone(camera)
		"yard": _from_the_yard(camera)

func _from_the_helm(camera: Camera3D) -> void:
	var picture: Dictionary = WfHelmVisit.VIEWS["VIEW_AHEAD"]
	camera.fov = _fov(HELM_FOV_DEG)
	camera.position = picture["at"]
	_aim(camera, picture["look"] - picture["at"], Vector3.UP)

func _from_the_lookout(camera: Camera3D) -> void:
	var window := lookout_window()
	if window.is_empty():
		_from_the_helm(camera)
		return
	camera.fov = _fov(float(window["fov_deg"]))
	camera.position = WfHeroLook.vector(window["at"])
	_aim(camera, WfHeroLook.vector(window["look"]) - camera.position, WfHeroLook.vector(window["up"]))

static func lookout_window() -> Dictionary:
	for film_set in WfSession.manifest().get("look", {}).get("film_sets", {}).get("sets", []):
		if film_set["id"] == "lookout":
			for camera in film_set["cameras"]:
				if camera["id"] == "table":
					return camera
	return {}

## Along the hull and back, always outside the ship's box by the clearance and on the open side of the cradle.
func _from_the_drone(camera: Camera3D) -> void:
	var hull: AABB = _helm.voyage_helm._ship_box
	var x := lerpf(DRONE_FROM_X_M, DRONE_TO_X_M, 0.5 - 0.5 * cos(TAU * _flown_s / DRONE_LAP_S))
	var angle := DRONE_AWAY + _turned
	var away := Vector3(sin(angle.x) * cos(angle.y), sin(angle.y), cos(angle.x) * cos(angle.y))
	camera.fov = _fov(DRONE_FOV_DEG)
	camera.position = Vector3(x, 0, 0) + away * _clear_distance(hull, x, away)
	camera.look_at(Vector3(x - DRONE_LOOKS_AHEAD_M, 0, 0), Vector3.UP)

static func _clear_distance(hull: AABB, x: float, away: Vector3) -> float:
	var kept_clear := hull.grow(DRONE_CLEARANCE_M)
	var farthest := kept_clear.size.length()
	var entry = kept_clear.intersects_ray(Vector3(x, 0, 0) + away * farthest, -away)
	return (entry as Vector3).distance_to(Vector3(x, 0, 0)) if entry != null else farthest

func _beside_the_cradle() -> bool:
	return _helm.voyage_helm.yard_pose()["far_m"] < 2.0 * _helm.voyage_helm.yard.reach_m

func _from_the_yard(camera: Camera3D) -> void:
	var pose: Dictionary = _helm.voyage_helm.yard_pose()
	var post: Vector3 = pose["turned"] * _post()
	var eye: Vector3 = pose["berth"] + post
	_scale_ship(minf(1.0, SHIP_DRAWN_WITHIN_M / eye.length()))
	camera.fov = rad_to_deg(2.0 * atan(tan(deg_to_rad(_fov(YARD_FOV_DEG, YARD_UPRIGHT_FOV_DEG) * 0.5)) / TELESCOPE[telescope_i]))
	camera.position = eye * ship_scale
	_aim(camera, -eye, pose["turned"] * Vector3.UP)
	hidden_by = _voyage().hides_the_ship_from_the_yard(_voyage().sample())
	_helm.show_ship(hidden_by == "")

func _post() -> Vector3:
	return Vector3((_helm.voyage_helm._ship_box as AABB).end.x, 0, 0) + YARD_POST

func _scale_ship(share: float) -> void:
	ship_scale = share
	for drawn: Node3D in [_helm.ship, _helm.engine_glow, _helm.voyage_helm.yard.tugs()]:
		if drawn != null:
			drawn.scale = Vector3.ONE * share

func _aim(camera: Camera3D, toward: Vector3, up: Vector3) -> void:
	var rest := Basis.looking_at(toward, up if absf(toward.normalized().dot(up)) < 0.99 else Vector3.RIGHT)
	camera.basis = rest * Basis(Vector3.UP, _turned.x) * Basis(Vector3.RIGHT, _turned.y)

func _fov(wide_deg: float, upright_deg := UPRIGHT_FOV_DEG) -> float:
	var picture: Vector2 = _helm.get_viewport().get_visible_rect().size
	return upright_deg if picture.y > picture.x else wide_deg

func _voyage() -> WfVoyage:
	return _helm.voyage_helm.voyage

# ----------------------------------------------------------------------------------------------------------------------------------- readings

func readings(clock: String) -> String:
	var voyage := _voyage()
	var smp := voyage.sample()
	var far := voyage.yard_distance_m(smp)
	var delay_s := far / voyage.c_light
	var on_a_phone: bool = WfInput.compact()
	var lines := [NAMES[place], "%s · T+%s" % [voyage.phase_name(), WfFlightModel.met_text(voyage.met)]]
	if not on_a_phone or voyage.warp() != 1.0 or voyage.paused or voyage.waiting():
		lines.append(clock)
	lines += [
		"At its berth in the Yard" if voyage.phase == "MOORED" else "Yard to ship %s · signal %s" % [WfFlightModel.dist_text(far), delay_text(delay_s)]]
	if not on_a_phone or voyage.phase != "MOORED":
		lines.append(_size_text())
	lines.append(sunlight_text(voyage.sunlight(smp)))
	if from_the_yard() and hidden_by != "":
		lines.append("%s hides the ship: no sight, no signal" % hidden_by)
	elif from_the_yard() and delay_s >= NO_DELAY_BELOW_S:
		lines.append("Drawn where the ship is now; its light arrives %s later" % delay_text(delay_s))
	if not on_a_phone and voyage.phase in ["MOORED", "TOW"] or voyage.why_waiting != "" and voyage.phase == "CLEAR":
		lines.append("Main engine locked until %s from the Yard" % WfFlightModel.dist_text(float(voyage.yard["standoff_m"])))
	lines.append("Prototype: Yard, tugs and clearances are chosen")
	return "\n".join(lines)

## The ship's angle in the Yard's sky: its length seen aslant, and its breadth where it shows the drive or the bow.
func _size_text() -> String:
	var pose: Dictionary = _helm.voyage_helm.yard_pose()
	var eye: Vector3 = pose["berth"] + pose["turned"] * _post()
	var ship: Vector3 = (_helm.voyage_helm._ship_box as AABB).size
	var along := absf(eye.normalized().x)
	var shown_m := ship.x * sqrt(maxf(0.0, 1.0 - along * along)) + maxf(ship.y, ship.z) * along
	var telescope := " · telescope %d×" % int(TELESCOPE[telescope_i]) if from_the_yard() and telescope_i > 0 else ""
	return "Seen from the Yard the ship fills %s%s" % [angle_text(2.0 * atan(0.5 * shown_m / eye.length())), telescope]

static func angle_text(angle_rad: float) -> String:
	var degrees := rad_to_deg(angle_rad)
	if degrees >= 1.0:
		return "%.0f°" % degrees if degrees >= 10.0 else "%.1f°" % degrees
	var seconds := degrees * 3600.0
	return "%.0f′" % (degrees * 60.0) if seconds >= 60.0 else "%.0f″" % seconds if seconds >= 1.0 else "less than 1″"

static func delay_text(seconds: float) -> String:
	if seconds < 0.001:
		return "under 1 ms"
	if seconds < 1.0:
		return "%.0f ms" % (seconds * 1000.0)
	return "%.1f s" % seconds if seconds < 120.0 else "%.0f min" % (seconds / 60.0) if seconds < 7200.0 else "%.1f h" % (seconds / 3600.0)

static func sunlight_text(sunlight: Dictionary) -> String:
	if sunlight["lit"] <= 0.0:
		return "In the shadow of %s" % sunlight["shaded_by"]
	var line := "Sunlight %s of that at the Earth" % _percent(sunlight["share"])
	return line + ", half in the shadow of %s" % sunlight["shaded_by"] if sunlight["lit"] < 1.0 else line

static func _percent(share: float) -> String:
	return "%.0f %%" % (share * 100.0) if share >= 0.1 else "%.1f %%" % (share * 100.0) if share >= 0.001 else "under 0.1 %"
