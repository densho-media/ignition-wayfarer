class_name WfShipColours
## The colours of the ship as it is built now, for every small drawing and map of it: silver and gold tanks, near-black radiators, light
## rings, a dark Bow Shield, copper engines. Lighter than the real finishes, because a map has no sun. Display only.

const OF_PART := {"structure": Color(0.52, 0.53, 0.56), "tank": Color(0.78, 0.79, 0.82), "radiator": Color(0.23, 0.23, 0.26),
	"ring": Color(0.76, 0.77, 0.79), "shield": Color(0.34, 0.35, 0.39), "drive": Color(0.60, 0.43, 0.31)}
const GOLD := Color(0.74, 0.56, 0.24)
const IN_GOLD := "HELIUM-3"

static func of(part: String) -> Color:
	return OF_PART.get(part, OF_PART["structure"])

static func of_tank(tank: Dictionary) -> Color:
	return GOLD if str(tank["name"]).ends_with(IN_GOLD) else OF_PART["tank"]
