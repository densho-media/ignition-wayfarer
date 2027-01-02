class_name WfVoyageMap
extends WfFlightMap
## The voyage's map from above the ecliptic: the planets' orbits and places, the ship, the track it has flown and the way to its goal. It
## widens as the ship goes out, so the whole way always fits. Presentation of the flight state only.

const INNER_SPAN_AU := 1.8
const SPAN_MARGIN := 1.25
const SPAN_FOLLOWS_S := 0.8
const ORBIT_POINTS := 96
const SMALLEST_ORBIT_PX := 5.0
const TRAIL_POINTS := 600
const TRAIL_SHARE_OF_SPAN := 0.004
const NAMED := {"EARTH_MOON_BARYCENTRE": "Earth", "MARS": "Mars", "JUPITER": "Jupiter", "SATURN": "Saturn", "URANUS": "Uranus", "NEPTUNE": "Neptune", "PLUTO_BARYCENTRE": "Pluto"}
const SUN_COLOR := Color(1.0, 0.93, 0.7)
const SHIP_COLOR := Color(0.6, 1.0, 0.85)
const GOAL_COLOR := Color(0.95, 0.8, 0.3, 0.95)
const TEXT_COLOR := Color(0.78, 0.87, 0.96, 0.9)

var voyage: WfVoyage

func setup(m: WfFlightModel) -> void:
	model = m
	voyage = m as WfVoyage
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true
	span_au = _span_wanted()
	for id in WfCelestialGuides.ORBITS:
		orbits[id] = _orbit(id)

func follow(other: WfFlightModel) -> void:
	model = other
	voyage = other as WfVoyage
	trail.clear()
	span_au = _span_wanted()

func _orbit(id: String) -> PackedVector2Array:
	return orbit_au(voyage, id)

static func orbit_au(of: WfVoyage, id: String) -> PackedVector2Array:
	var shape := WfSolarCatalogue.ellipse_shape(of.tracks.catalogue.bodies[id]["orbit"], of.tracks.jd(of.t))
	var a_au: float = shape["a_m"] / AU
	var points := PackedVector2Array()
	for i in ORBIT_POINTS + 1:
		var turn := TAU * i / ORBIT_POINTS
		var along: float = a_au * (cos(turn) - shape["e"])
		var across: float = a_au * sqrt(1.0 - shape["e"] * shape["e"]) * sin(turn)
		points.append(Vector2(along * shape["along"][0] + across * shape["across"][0], along * shape["along"][1] + across * shape["across"][1]))
	return points

func _place_au(state: PackedFloat64Array) -> Vector2:
	return Vector2(state[0] / AU, state[1] / AU)

func _ship_au() -> Vector2:
	var r: Array = voyage.sample()["r"]
	return Vector2(float(r[0]) / AU, float(r[1]) / AU)

## Where the goal will be when the ship gets there.
func _goal_au() -> Vector2:
	var left := voyage.days_left()
	return _place_au(voyage.destination_place(voyage.target, minf(voyage.met + (left if left == left else 0.0) * WfVoyage.DAY_S, voyage.end_t)))

func _span_wanted() -> float:
	var reach := _ship_au().length()
	if voyage.target != "":
		reach = maxf(reach, _goal_au().length())
	return maxf(INNER_SPAN_AU, SPAN_MARGIN * reach)

func _process(dt: float) -> void:
	if voyage == null:
		return
	span_au = exp(lerpf(log(span_au), log(_span_wanted()), 1.0 - exp(-dt / SPAN_FOLLOWS_S)))
	if voyage.met < _last_trail_t:
		trail.clear()
	var ship := _ship_au()
	if trail.is_empty() or trail[-1].distance_to(ship) > TRAIL_SHARE_OF_SPAN * span_au:
		trail.append(ship)
		_last_trail_t = voyage.met
		if trail.size() > TRAIL_POINTS:
			trail = trail.slice(-TRAIL_POINTS)
	queue_redraw()

func _draw() -> void:
	if voyage == null:
		return
	var centre := _to(Vector2.ZERO)
	var px_per_au := minf(size.x, size.y) * 0.5 / span_au
	var taken := []
	draw_circle(centre, 3.5, SUN_COLOR)
	for id in orbits:
		var ink := Color(WfCelestialGuides.ORBITS[id])
		var points := PackedVector2Array()
		for p in orbits[id]:
			points.append(_to(p))
		if points[0].distance_to(centre) < SMALLEST_ORBIT_PX:
			continue
		draw_polyline(points, Color(ink, 0.45), 1.0, true)
		var at := _to(_place_au(voyage.body_place(id, voyage.met)))
		draw_circle(at, 3.0, ink)
		if NAMED.has(id) and points[0].distance_to(centre) > 4.0 * SMALLEST_ORBIT_PX:
			_write_beside(at, NAMED[id], TEXT_COLOR, taken)
	var ship := _to(_ship_au())
	if trail.size() > 1:
		var points := PackedVector2Array()
		for p in trail:
			points.append(_to(p))
		draw_polyline(points, Color(SHIP_COLOR, 0.9), 1.5, true)
	if voyage.target != "":
		var goal := _to(_goal_au())
		if ship.distance_to(goal) > 8.0:
			draw_dashed_line(ship, goal, Color(GOAL_COLOR, 0.7), 1.0, 5.0)
		draw_arc(goal, 6.0, 0.0, TAU, 18, GOAL_COLOR, 1.5, true)
	_draw_the_ship(ship)
	if small:
		return
	var font := get_theme_default_font()
	draw_string(font, Vector2(6, 16), "Seen from above · ring: arrival" if voyage.target != "" else "Seen from above",
		HORIZONTAL_ALIGNMENT_LEFT, size.x - 12.0, 12, TEXT_COLOR)
	draw_string(font, Vector2(6, size.y - 6.0), "%s AU across" % (("%.1f" if span_au < 5.0 else "%.0f") % (2.0 * span_au)), HORIZONTAL_ALIGNMENT_LEFT, -1, 12, TEXT_COLOR)

func _draw_the_ship(at: Vector2) -> void:
	var bow := voyage.bow()
	var along := Vector2(bow[0], -bow[1]).normalized() * (4.0 if small else 6.0)
	if along == Vector2.ZERO:
		draw_circle(at, 3.0, SHIP_COLOR)
		return
	draw_colored_polygon(PackedVector2Array([at + along * 1.3, at - along + along.orthogonal() * 0.75, at - along * 0.5, at - along - along.orthogonal() * 0.75]), SHIP_COLOR)

func _write_beside(at: Vector2, text: String, ink: Color, taken: Array) -> void:
	var font := get_theme_default_font()
	var box := Rect2(at + Vector2(6, -11), font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, _name_px()) + Vector2(0, 2))
	if taken.any(func(other): return other.intersects(box)) or not Rect2(Vector2.ZERO, size).encloses(box):
		return
	taken.append(box)
	draw_string(font, at + Vector2(6, 0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, _name_px(), ink)

func _name_px() -> int:
	return 10 if small else 12
