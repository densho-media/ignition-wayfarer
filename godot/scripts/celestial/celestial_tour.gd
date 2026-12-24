class_name WfCelestialTour
extends Node3D
## A look round the Solar System on its own (#197): nine stops from the Earth to the Oort Cloud, with free look and distance. It shows
## WfCelestialView without the ship or a flight; a flight sets the same view with its own place. Drag to look, wheel or pinch for distance,
## arrow keys or the buttons for the stops.

const FIELD_OF_VIEW_DEG := 45.0
const START := [2035, 9, 1]
const TRAVEL_S := 5.0
const LOWEST_HEIGHT_SHARE := 0.02     # of the body's radius above its ground
const FARTHEST_M := 1.2e5 * WfSolarCatalogue.AU_M
const LIGHT_YEAR_M := 9.4607304725808e15

## `radii` or `au`: distance from the body's centre. `turn`, `rise`: where the eye stands about it, degrees from the sunward side.
const STOPS := [
	{"name": "Earth", "body": "EARTH", "radii": 5.2, "turn": 48.0, "rise": 14.0},
	{"name": "The Moon", "body": "MOON", "radii": 4.0, "turn": -58.0, "rise": 6.0},
	{"name": "Mars", "body": "MARS", "radii": 4.4, "turn": 42.0, "rise": 10.0},
	{"name": "Eros, an asteroid", "body": "EROS", "radii": 7.0, "turn": 55.0, "rise": 20.0},
	{"name": "Jupiter", "body": "JUPITER", "radii": 6.0, "turn": 35.0, "rise": 4.0},
	{"name": "Saturn", "body": "SATURN", "radii": 7.6, "turn": 52.0, "rise": -14.0},
	{"name": "Uranus", "body": "URANUS", "radii": 5.5, "turn": 40.0, "rise": 12.0},
	{"name": "Neptune", "body": "NEPTUNE", "radii": 5.0, "turn": 44.0, "rise": -10.0},
	{"name": "Pluto and Charon", "body": "PLUTO", "radii": 7.0, "turn": 40.0, "rise": 12.0},
	{"name": "The planets", "body": "SUN", "au": 62.0, "turn": 20.0, "rise": 42.0},
	{"name": "Kuiper Belt", "body": "SUN", "au": 125.0, "turn": 30.0, "rise": 28.0},
	{"name": "Oort Cloud", "body": "SUN", "au": 75000.0, "turn": 30.0, "rise": 18.0},
]
const DOT_NAMES := {"MAIN_BELT": "asteroid belt", "KUIPER_BELT": "Kuiper Belt", "SCATTERED_DISC": "scattered disc", "OORT_CLOUD": "Oort Cloud"}

var view: WfCelestialView
var camera: Camera3D
var jd := 0.0
var stop := 0
var focus := "EARTH"
var distance_m := 1.0
var turn_deg := 0.0
var rise_deg := 0.0
var eye := PackedFloat64Array([0.0, 0.0, 0.0])
var labels: WfCelestialLabels
var _from := {}
var _travelled := 1.0
var _touches := {}

func _ready() -> void:
	var catalogue := WfSolarCatalogue.from_file()
	if not catalogue.ok:
		push_error("celestial tour: the Solar System catalogue is missing")
		return
	jd = WfSolarCatalogue.jd_tdb(START[0], START[1], START[2])["jd"]
	camera = Camera3D.new()
	camera.fov = FIELD_OF_VIEW_DEG
	camera.near = 1.0
	camera.far = 5000.0
	camera.environment = WfHeroLook.environment({"background": [0.0012, 0.0017, 0.0030], "star_cells": 90.0, "star_radius_rad": 0.0011, "star_energy": 0.55,
		"sky_energy": 0.0})
	add_child(camera)
	view = WfCelestialView.new().setup(catalogue)
	add_child(view)
	labels = WfCelestialLabels.new().setup(self)
	add_child(labels)
	go_to(0, false)

func go_to(index: int, travel := true) -> void:
	_from = {"eye": eye.duplicate(), "aim": _aim_place()} if travel else {}
	_travelled = 0.0 if travel else 1.0
	stop = posmod(index, STOPS.size())
	var there: Dictionary = STOPS[stop]
	focus = there["body"]
	distance_m = float(there["au"]) * WfSolarCatalogue.AU_M if there.has("au") else float(there["radii"]) * _focus_radius()
	turn_deg = there["turn"]
	rise_deg = there["rise"]
	show_frame()

func _focus_radius() -> float:
	return WfCelestialLooks.radius(focus, view.states.catalogue.bodies[focus])["radius_m"]

func _aim_place() -> PackedFloat64Array:
	return view.states.place(focus, jd)

func _process(dt: float) -> void:
	if view == null:
		return
	_travelled = minf(_travelled + dt / TRAVEL_S, 1.0)
	show_frame()

## Place the eye round the focus and show the sky from there. While travelling, the distance to the goal shrinks by equal factors, so a
## trip across the Solar System stays readable from its first frame to its last.
func show_frame() -> void:
	var goal := _aim_place()
	var wanted := _orbit_place(goal)
	var look_at_m := goal
	eye = wanted
	if _travelled < 1.0:
		var share := smoothstep(0.0, 1.0, _travelled)
		var start: PackedFloat64Array = _from["eye"]
		var gone := WfCelestialStates.between(wanted, start)
		var whole := maxf(WfCelestialStates.length(gone), 1.0)
		var left := (pow(distance_m / (whole + distance_m), share) - distance_m / (whole + distance_m)) / (1.0 - distance_m / (whole + distance_m))
		eye = PackedFloat64Array([wanted[0] + gone[0] * left, wanted[1] + gone[1] * left, wanted[2] + gone[2] * left])
	var to_scene := WfCelestialView.facing(WfCelestialStates.between(eye, look_at_m))
	view.place(eye, jd, to_scene, pixel_rad())
	labels.queue_redraw()

func _orbit_place(goal: PackedFloat64Array) -> PackedFloat64Array:
	var sunward := Vector2(-goal[0], -goal[1]).angle() if focus != "SUN" else 0.0
	var turn := sunward + deg_to_rad(turn_deg)
	var rise := deg_to_rad(rise_deg)
	return PackedFloat64Array([goal[0] + distance_m * cos(rise) * cos(turn), goal[1] + distance_m * cos(rise) * sin(turn), goal[2] + distance_m * sin(rise)])

func pixel_rad() -> float:
	return 2.0 * tan(deg_to_rad(camera.fov) / 2.0) / maxf(_field_side_px(), 1.0)

func _field_side_px() -> float:
	var picture := get_viewport().get_visible_rect().size
	camera.keep_aspect = Camera3D.KEEP_WIDTH if picture.x < picture.y else Camera3D.KEEP_HEIGHT
	return minf(picture.x, picture.y)

func closer(factor: float) -> void:
	distance_m = clampf(distance_m * factor, _focus_radius() * (1.0 + LOWEST_HEIGHT_SHARE) * WfCelestialLooks.half_axes(focus).max(), FARTHEST_M)

func look(by: Vector2) -> void:
	turn_deg = fposmod(turn_deg - by.x * 0.25, 360.0)
	rise_deg = clampf(rise_deg + by.y * 0.25, -86.0, 86.0)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			_touches[event.index] = event.position
		else:
			_touches.erase(event.index)
	elif event is InputEventScreenDrag:
		_drag_finger(event)
	elif event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT and _touches.is_empty():
		look(event.relative)
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			closer(0.9)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			closer(1.0 / 0.9)
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_RIGHT:
			go_to(stop + 1)
		elif event.keycode == KEY_LEFT:
			go_to(stop - 1)

func _drag_finger(event: InputEventScreenDrag) -> void:
	if _touches.size() < 2:
		look(event.relative)
	else:
		var other := Vector2.ZERO
		for index in _touches:
			if index != event.index:
				other = _touches[index]
		var before: float = maxf((event.position - event.relative).distance_to(other), 1.0)
		closer(before / maxf(event.position.distance_to(other), 1.0))
	_touches[event.index] = event.position

## What the picture is, in words: how far the focus is and what the dots stand for.
func caption() -> Dictionary:
	var there: Dictionary = STOPS[stop]
	var from_sun := WfCelestialStates.length(eye)
	var lines := ["%s from the Sun" % distance_text(from_sun)]
	if focus != "SUN":
		var enlarged: bool = view.shown.get(focus, {"enlarged": true})["enlarged"]
		lines.insert(0, "%s above the surface, %s" % [distance_text(maxf(distance_m - _focus_radius(), 0.0)),
			"too small to see: the dot shows where it is" if enlarged else "drawn at its true size"])
	var dots := []
	for id in view.populations.shown:
		dots.append(DOT_NAMES[id])
	if not dots.is_empty():
		lines.append("Dots: estimated samples (%s), not known objects" % ", ".join(dots))
	return {"title": there["name"], "lines": lines}

static func distance_text(metres: float) -> String:
	if metres >= 0.2 * LIGHT_YEAR_M:
		return "%.1f light-years" % (metres / LIGHT_YEAR_M)
	if metres >= 0.1 * WfSolarCatalogue.AU_M:
		var au := metres / WfSolarCatalogue.AU_M
		return ("%.0f AU" if au >= 100.0 else "%.1f AU") % au
	if metres >= 1e9:
		return "%.1f million km" % (metres / 1e9)
	return "%s km" % WfFlightModel._num(roundf(metres / 1e3))
