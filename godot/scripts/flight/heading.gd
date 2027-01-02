class_name WfHeading
extends RefCounted
## Where the ship points at one moment, in ecliptic directions (x and y in the plane of the Earth's orbit, z to its north): the bow, the Sun
## and the goal. Space has no up of its own; up here is the north side of that plane, as on every chart of the Solar System.

const AT_THE_GOAL_DEG := 12.0
const LEVEL_WITHIN_DEG := 1.0

var bow := Vector3.RIGHT
var ship_to_ecliptic := Basis.IDENTITY
var to_sun := Vector3.LEFT
var to_goal := Vector3.ZERO
var goal_name := ""
var goal_is_the_course := false

static func of(model: WfFlightModel) -> WfHeading:
	var made := WfHeading.new()
	var bow_now := model.bow()
	made.bow = Vector3(bow_now[0], bow_now[1], bow_now[2]).normalized()
	made.ship_to_ecliptic = WfSolarView.ship_axes(bow_now).inverse()
	var from_sun: Array = model.sample()["r"]
	made.to_sun = -Vector3(float(from_sun[0]) / WfFlightMap.AU, float(from_sun[1]) / WfFlightMap.AU, float(from_sun[2]) / WfFlightMap.AU).normalized()
	return made

func off_goal_deg() -> float:
	return rad_to_deg(off_goal_rad())

func off_goal_rad() -> float:
	return bow.angle_to(to_goal)

func above_the_plane_deg() -> float:
	return rad_to_deg(asin(clampf(bow.z, -1.0, 1.0)))

func words(briefly := false) -> Array:
	var told := []
	if goal_name == "":
		told.append("No course" if briefly else "No course set")
	elif off_goal_deg() < AT_THE_GOAL_DEG:
		told.append(("Bow at %s" if briefly else "Bow points at %s") % goal_name)
	elif goal_is_the_course and off_goal_deg() > 180.0 - AT_THE_GOAL_DEG:
		told.append(("Engine at %s" if briefly else "Engine points at %s") % goal_name)
	else:
		told.append(("%d° off %s" if briefly else "Bow %d° off %s") % [roundi(off_goal_deg()), goal_name])
	var above := above_the_plane_deg()
	told.append("Level with the orbits" if absf(above) < LEVEL_WITHIN_DEG else "Bow %d° %s the orbits" % [roundi(absf(above)), "above" if above > 0.0 else "below"])
	told.append("Up: north of the orbits")
	return told
