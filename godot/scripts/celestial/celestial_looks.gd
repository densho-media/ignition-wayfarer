class_name WfCelestialLooks
extends RefCounted
## How each catalogue body is drawn (#197): colour, map, shape and reflectance. Where a body is comes only from WfSolarCatalogue.
## Reflectances, flattenings, three-axis shapes and the radii the catalogue leaves open are rounded published values; surface detail finer
## than a map, and every lump on a small body, is ILLUSTRATIVE (godot/solar/README.md, "Drawing it").

const MAP_FOLDER := "res://solar/maps/%s.jpg"
const SHARED_MAPS := {"EARTH": "res://textures/planets/earth.jpg", "MARS": "res://textures/planets/mars.jpg"}

const ROCK := {"dusty": 1.0, "relief": 0.45, "grain": 0.10}
const CLOUDS := {"dusty": 0.0, "relief": 0.0, "grain": 0.05, "banded": 1.0}
const OPEN_COLOUR := "8a8078"
const OPEN_ALBEDO := 0.08

## `half_axes` are in units of the body's radius: along its prime meridian, a quarter turn on, and its pole.
const LOOKS := {
	"SUN": {"colour": "fff1dc", "star": true},
	"MERCURY": {"colour": "7b7671", "map": "mercury", "albedo": 0.142, "surface": ROCK},
	"VENUS": {"colour": "e4bd7f", "map": "venus", "albedo": 0.689, "surface": CLOUDS, "air": ["fbe3ae", 0.55, 0.012]},
	"EARTH": {"colour": "4a5a78", "map": "EARTH", "albedo": 0.434, "surface": {"dusty": 0.0, "relief": 0.0, "grain": 0.10}, "sea_shine": 0.5,
		"air": ["5c99ff", 0.85, 0.016], "half_axes": [1.0, 1.0, 0.99665]},
	"MOON": {"colour": "6c6a68", "map": "moon", "albedo": 0.12, "surface": ROCK},
	"MARS": {"colour": "af6a43", "map": "MARS", "albedo": 0.170, "surface": {"dusty": 0.6, "relief": 0.30, "grain": 0.10},
		"air": ["f29e6b", 0.34, 0.012], "half_axes": [1.0, 1.0, 0.99411]},
	"PHOBOS": {"colour": "6b6157", "albedo": 0.071, "surface": ROCK, "half_axes": [1.173, 1.029, 0.821], "lumpy": true},
	"DEIMOS": {"colour": "7d7061", "albedo": 0.068, "surface": ROCK, "half_axes": [1.258, 0.968, 0.823], "lumpy": true},
	"JUPITER": {"colour": "aea8a0", "map": "jupiter", "albedo": 0.538, "surface": CLOUDS, "air": ["c9b79c", 0.22, 0.006], "half_axes": [1.0, 1.0, 0.93513]},
	"IO": {"colour": "908459", "map": "io", "albedo": 0.63, "surface": {"dusty": 0.9, "relief": 0.35, "grain": 0.08, "cratered": 0.0}},
	"EUROPA": {"colour": "adaa93", "map": "europa", "albedo": 0.67, "surface": {"dusty": 0.7, "relief": 0.18, "grain": 0.07, "cratered": 0.05}},
	"GANYMEDE": {"colour": "6e6b5e", "map": "ganymede", "albedo": 0.43, "surface": ROCK},
	"CALLISTO": {"colour": "5d544a", "albedo": 0.17, "surface": {"dusty": 1.0, "relief": 0.50, "grain": 0.30}},
	"SATURN": {"colour": "e0c9a4", "map": "saturn", "albedo": 0.499, "surface": CLOUDS, "air": ["e6d3a8", 0.22, 0.007], "half_axes": [1.0, 1.0, 0.90204], "ringed": true},
	"ENCELADUS": {"colour": "c9cbce", "map": "enceladus", "albedo": 1.0, "surface": {"dusty": 0.6, "relief": 0.30, "grain": 0.06, "cratered": 0.3}},
	"TETHYS": {"colour": "868682", "map": "tethys", "albedo": 0.8, "surface": ROCK},
	"DIONE": {"colour": "757574", "map": "dione", "albedo": 0.7, "surface": ROCK},
	"RHEA": {"colour": "5c5b53", "map": "rhea", "albedo": 0.7, "surface": ROCK},
	"TITAN": {"colour": "c08a3c", "albedo": 0.22, "surface": {"dusty": 0.0, "relief": 0.0, "grain": 0.02, "banded": 1.0}, "air": ["d9a55a", 0.75, 0.05]},
	"IAPETUS": {"colour": "8c8378", "albedo": 0.2, "surface": ROCK, "dark_side": 1.0},
	"URANUS": {"colour": "8fc4cc", "albedo": 0.488, "surface": {"dusty": 0.0, "relief": 0.0, "grain": 0.015, "banded": 1.0}, "air": ["b4e4ea", 0.30, 0.008],
		"half_axes": [1.0, 1.0, 0.97707]},
	"MIRANDA": {"colour": "8d8788", "map": "miranda", "albedo": 0.32, "surface": ROCK},
	"ARIEL": {"colour": "686666", "map": "ariel", "albedo": 0.39, "surface": ROCK},
	"UMBRIEL": {"colour": "5f6162", "map": "umbriel", "albedo": 0.21, "surface": ROCK},
	"TITANIA": {"colour": "766463", "map": "titania", "albedo": 0.27, "surface": ROCK},
	"OBERON": {"colour": "5b4540", "map": "oberon", "albedo": 0.23, "surface": ROCK},
	"NEPTUNE": {"colour": "4664a5", "map": "neptune", "albedo": 0.442, "surface": CLOUDS, "air": ["7fa8f0", 0.34, 0.008], "half_axes": [1.0, 1.0, 0.98292]},
	"TRITON": {"colour": "8e8d87", "map": "triton", "albedo": 0.76, "surface": {"dusty": 0.7, "relief": 0.22, "grain": 0.08, "cratered": 0.1}},
	"PLUTO": {"colour": "735a44", "map": "pluto", "albedo": 0.52, "surface": {"dusty": 0.7, "relief": 0.30, "grain": 0.09, "cratered": 0.4}, "air": ["7aa0d8", 0.10, 0.02]},
	"CHARON": {"colour": "776e68", "map": "charon", "albedo": 0.41, "surface": ROCK},
	"CERES": {"colour": "51504b", "map": "ceres", "albedo": 0.09, "surface": ROCK, "half_axes": [1.028, 1.028, 0.950]},
	"PALLAS": {"colour": "75767a", "albedo": 0.16, "surface": ROCK, "half_axes": [1.107, 1.053, 0.908]},
	"VESTA": {"colour": "6d6a66", "map": "vesta", "albedo": 0.42, "surface": ROCK, "half_axes": [1.090, 1.061, 0.850]},
	"HYGIEA": {"colour": "5c5a57", "albedo": 0.07, "surface": ROCK},
	"PSYCHE": {"colour": "86796a", "albedo": 0.16, "surface": ROCK, "half_axes": [1.23, 1.03, 0.76], "lumpy": true},
	"IDA": {"colour": "8a7763", "albedo": 0.24, "surface": ROCK, "half_axes": [1.87, 0.79, 0.58], "lumpy": true},
	"MATHILDE": {"colour": "4c4945", "albedo": 0.04, "surface": ROCK, "half_axes": [1.25, 0.91, 0.87], "lumpy": true},
	"EROS": {"colour": "95795c", "albedo": 0.25, "surface": ROCK, "half_axes": [2.04, 0.665, 0.665], "lumpy": true},
	"HEKTOR": {"colour": "5e4a3f", "albedo": 0.03, "surface": ROCK, "half_axes": [1.78, 0.84, 0.67], "lumpy": true, "two_lobes": 0.7},
	"GASPRA": {"colour": "8a7a64", "albedo": 0.25, "surface": ROCK, "half_axes": [1.49, 0.86, 0.73], "lumpy": true},
	"CHIRON": {"colour": "56585c", "albedo": 0.08, "surface": ROCK, "lumpy": true},
	"CHARIKLO": {"colour": "5a5048", "albedo": 0.04, "surface": ROCK, "lumpy": true},
	"ALBION": {"colour": "7c5240", "albedo": 0.10, "radius_m": 80000.0, "surface": ROCK, "lumpy": true},
	"VARUNA": {"colour": "6e4a3c", "albedo": 0.13, "surface": ROCK, "half_axes": [1.35, 0.90, 0.80]},
	"IXION": {"colour": "7a5344", "albedo": 0.11, "radius_m": 355000.0, "surface": ROCK},
	"QUAOAR": {"colour": "7d5647", "albedo": 0.12, "radius_m": 545000.0, "surface": ROCK},
	"SEDNA": {"colour": "8f4630", "albedo": 0.32, "radius_m": 500000.0, "surface": ROCK},
	"ORCUS": {"colour": "85878c", "albedo": 0.23, "radius_m": 455000.0, "surface": ROCK},
	"HAUMEA": {"colour": "c4c6ca", "albedo": 0.66, "radius_m": 798000.0, "surface": ROCK, "half_axes": [1.455, 1.068, 0.643]},
	"ERIS": {"colour": "cfcdc8", "albedo": 0.96, "radius_m": 1163000.0, "surface": {"dusty": 0.8, "relief": 0.18, "grain": 0.07}},
	"MAKEMAKE": {"colour": "b08064", "albedo": 0.81, "radius_m": 715000.0, "surface": {"dusty": 0.8, "relief": 0.18, "grain": 0.08}},
	"GONGGONG": {"colour": "7c3f30", "albedo": 0.14, "radius_m": 615000.0, "surface": ROCK},
	"ARROKOTH": {"colour": "7a4636", "albedo": 0.21, "radius_m": 9100.0, "surface": ROCK, "half_axes": [1.97, 1.09, 0.54], "lumpy": true, "two_lobes": 1.0},
	"HALLEY": {"colour": "4a4540", "albedo": 0.04, "surface": ROCK, "half_axes": [1.38, 0.75, 0.75], "lumpy": true, "two_lobes": 0.4},
	"ENCKE": {"colour": "4a4540", "albedo": 0.05, "surface": ROCK, "lumpy": true},
	"TEMPEL_TUTTLE": {"colour": "4a4540", "albedo": 0.06, "surface": ROCK, "lumpy": true},
	"CHURYUMOV_GERASIMENKO": {"colour": "4d4640", "albedo": 0.06, "surface": ROCK, "half_axes": [1.25, 0.85, 0.80], "lumpy": true, "two_lobes": 1.0},
	"SWIFT_TUTTLE": {"colour": "4a4540", "albedo": 0.04, "surface": ROCK, "lumpy": true},
	"HALE_BOPP": {"colour": "4a4540", "albedo": 0.04, "surface": ROCK, "lumpy": true},
}

static func of(id: String) -> Dictionary:
	return LOOKS.get(id, {"colour": OPEN_COLOUR, "albedo": OPEN_ALBEDO, "surface": ROCK})

static func map_path(id: String) -> String:
	var map: String = of(id).get("map", "")
	return "" if map == "" else SHARED_MAPS.get(map, MAP_FOLDER % map)

static func half_axes(id: String) -> Array:
	return of(id).get("half_axes", [1.0, 1.0, 1.0])

## {"radius_m", "measured"}: the catalogue's radius, or this table's estimate where the catalogue leaves it open.
static func radius(id: String, body: Dictionary) -> Dictionary:
	if body["radius_m"] != null:
		return {"radius_m": float(body["radius_m"]), "measured": true}
	return {"radius_m": float(of(id).get("radius_m", 0.0)), "measured": false}
