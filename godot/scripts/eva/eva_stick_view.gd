class_name WfStickView
extends RefCounted
## Where the turn stick looks in easy flight: the picture turns with the thumb at once, about a steady up, and the body follows on its own
## thrusters (package `easy_flight`, PROTOTYPE). It turns only the view; the body's turn stays thrust, inertia and nitrogen.

const STICK_CURVE := 1.8
const STEEPEST_RAD := 1.25
const TURNS_FASTER_WHEN_STEEP := 0.7
const PICTURES_PER_S := 1.1            # a narrow upright picture would else sweep past what the visitor aims at

var leads := false
var spec: Dictionary
var _up := Vector3.UP
var _heading := Vector3.BACK
var _elevation_rad := 0.0
var step_s := 0.0
var turned_in_step := -1

func _init(easy_flight: Dictionary) -> void:
	spec = easy_flight

## Goes on from the picture as it stands: the camera looks along `sight` and stands `camera_pitch_rad` steeper than what it follows.
func take_over(sight: Vector3, up: Vector3, camera_pitch_rad: float) -> void:
	leads = true
	_up = up.normalized()
	var level := sight - _up * sight.dot(_up)
	if level.length() < 0.02:
		level = _up.cross(Vector3.RIGHT if absf(_up.x) < 0.9 else Vector3.UP)
	_heading = level.normalized()
	_elevation_rad = asin(clampf(sight.normalized().dot(_up), -1.0, 1.0)) - camera_pitch_rad

func turn(stick: Vector3, dt: float, picture_width_rad := PI) -> void:
	if stick == Vector3.ZERO:
		return
	var turn_rad_s := minf(deg_to_rad(float(spec["view_turn_deg_s"])), PICTURES_PER_S * picture_width_rad) / maxf(cos(_elevation_rad), TURNS_FASTER_WHEN_STEEP)
	_heading = _heading.rotated(_up, _eased(stick.y) * turn_rad_s * dt).normalized()
	var climb := -_eased(stick.x) * deg_to_rad(float(spec["view_climb_deg_s"])) * dt
	_elevation_rad = clampf(_elevation_rad + climb, minf(-STEEPEST_RAD, _elevation_rad), maxf(STEEPEST_RAD, _elevation_rad))
	if stick.z != 0.0:
		var ahead := _ahead()
		var roll := stick.z * deg_to_rad(float(spec["view_climb_deg_s"])) * dt
		_up = _up.rotated(ahead, roll).normalized()
		_heading = _heading.rotated(ahead, roll).normalized()

## Turns with the stick as one physics step does; the picture goes on from here until the next one (WfSmoothStickView).
func turn_in_a_step(stick: Vector3, dt: float, picture_width_rad: float) -> void:
	step_s = dt
	turned_in_step = Engine.get_physics_frames()
	turn(stick, dt, picture_width_rad)

func close_in_on(other: WfStickView, share: float) -> void:
	_up = _up.slerp(other._up, share).normalized()
	_heading = _heading.slerp(other._heading, share).normalized()
	_elevation_rad = lerpf(_elevation_rad, other._elevation_rad, share)

## A body frame of the suit's kind: +Z ahead, +Y up.
func facing() -> Basis:
	var ahead := _ahead()
	var left := _up.cross(ahead).normalized()
	return Basis(left, ahead.cross(left), ahead)

func body_turn_rad_s() -> float:
	return deg_to_rad(float(spec["body_turn_deg_s"]))

func _ahead() -> Vector3:
	return _heading * cos(_elevation_rad) + _up * sin(_elevation_rad)

static func _eased(push: float) -> float:
	return signf(push) * pow(absf(push), STICK_CURVE)
