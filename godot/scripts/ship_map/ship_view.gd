class_name WfShipView
extends RefCounted
## How the maps look at the ship: which part of it, from which side and how near. One choice for every map of the visit, small or large, in
## every experience.

enum Area {SHIP, HABITAT, RING_A, RING_B, YOU}
const NAMES := {Area.SHIP: "Ship", Area.HABITAT: "Habitat", Area.RING_A: "Ring A", Area.RING_B: "Ring B", Area.YOU: "You"}
const FROM_M := {Area.SHIP: 400.0, Area.HABITAT: 105.0, Area.RING_A: 78.0, Area.RING_B: 78.0, Area.YOU: 45.0}
const ANGLES := [{"name": "Slanted", "yaw": 0.95, "pitch": 0.25}, {"name": "From the bow", "yaw": PI / 2.0, "pitch": 0.0},
	{"name": "From the side", "yaw": 0.0, "pitch": 0.0}, {"name": "From above", "yaw": 0.0, "pitch": 1.5}]
const FOV_DEG := 50.0
const END_ON_FOV_DEG := 27.0
const NEAREST_M := 25.0
const FARTHEST_M := 900.0
const STEEPEST := 1.5
const UPRIGHT_SHIP_FARTHER := 1.2
const TOWARD_THE_BOW_M := 30.0

static var chosen_area := -1
static var chosen_angle := 0

static func ring_of(area: Area) -> int:
	return 0 if area == Area.RING_A else 1 if area == Area.RING_B else -1

## Zoomed out every view turns round the whole ship, zoomed in round its own part. Seen slanted the near bow end takes more of the picture
## than the far stern, so the view looks nearer to it.
static func focus(area: Area, from_m: float, you: Vector3, yaw: float) -> Vector3:
	var plan := WfShipPlan.of_the_ship()
	var part := you
	if area == Area.HABITAT:
		part = plan.rings_centre()
	elif ring_of(area) >= 0:
		part = plan.ring_centre(ring_of(area))
	var middle := WfShipHologram.whole().get_center()
	var own_from_m: float = FROM_M[Area.HABITAT if area == Area.SHIP else area] * 1.4
	return Vector3(middle.x + TOWARD_THE_BOW_M * absf(sin(2.0 * yaw)), 0, 0).lerp(part, clampf(inverse_lerp(FROM_M[Area.SHIP], own_from_m, from_m), 0.0, 1.0))

static func hull_share(from_m: float) -> float:
	return clampf(inverse_lerp(FROM_M[Area.HABITAT], FROM_M[Area.SHIP], from_m), 0.0, 1.0)

## Seen end on the long ship is small, so the whole of it is looked at through a narrower field.
static func fov_deg(area: Area) -> float:
	return END_ON_FOV_DEG if area == Area.SHIP and ANGLES[chosen_angle]["name"] == "From the bow" else FOV_DEG

static func pose(at: Vector3, yaw: float, pitch: float, from_m: float) -> Transform3D:
	var turned := Basis.from_euler(Vector3(-pitch, yaw, 0))
	return Transform3D(turned, at + turned.z * from_m)

static func eye_in(sub: SubViewport) -> Camera3D:
	sub.own_world_3d = true
	sub.msaa_3d = Viewport.MSAA_2X
	var surroundings := WorldEnvironment.new()
	surroundings.environment = Environment.new()
	surroundings.environment.background_mode = Environment.BG_COLOR
	surroundings.environment.background_color = Color(0.012, 0.02, 0.038)
	sub.add_child(surroundings)
	var eye := Camera3D.new()
	eye.fov = FOV_DEG
	eye.far = 2000.0
	sub.add_child(eye)
	return eye
