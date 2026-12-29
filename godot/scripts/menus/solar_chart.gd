class_name WfSolarChart
extends Control
## The Solar System as the voyage has it today, seen from above and tilted to fit the screen: every destination where it really stands round
## the Sun, the ship, and the way to the chosen one. Directions and the order of the orbits are true; distances are squeezed (each step
## outward multiplies the distance) and worlds are drawn by size class. SCHEMATIC, display only: it tells what is chosen and changes nothing.

signal looked_at(id: String)
signal picked(id: String)

const AU := WfFlightMap.AU
const SUN_PX := 7.0
const FIRST_AU := 0.3
const LAST_ORBIT_AU := 52.0
const FIRST_SHARE := 0.13
const LAST_ORBIT_SHARE := 0.90
const FINGER_PX := 26.0
const REACH_PX := 40.0
const LARGEST_WORLD_SHARE := 0.045
const MOON_BESIDE_THE_EARTH := Vector2(1.25, -1.05)
const NAMES_KEEP_APART_PX := 2.0
const WAY_POINTS := 72
const WAY_DRAWN_IN_S := 0.45
const BELTS := [{"name": "Asteroid belt", "from_au": 2.15, "to_au": 3.3, "dots": 230, "ink": "8a7763"}, {"name": "Kuiper Belt", "from_au": 36.0, "to_au": 50.0, "dots": 420, "ink": "7f8fa8"}]
const ORBIT_OF := {"MOON": "EARTH_MOON_BARYCENTRE"}
const DRAWN_AS := {"MOON": "EARTH", "PLUTO_BARYCENTRE": "PLUTO"}
const SMALL_ORBIT_INK := "8a8078"

var voyage: WfVoyage
var chosen := ""
var plans := {}
var places := {}                        # id -> WfChartPlace
var _worlds := {}                       # id -> WfWorldDisc
var _moon := WfWorldDisc.new()
var _ink := Control.new()
var _orbits := {}
var _taken: Array[Rect2] = []
var _way_shown := 1.0

class WfChartPlace extends Button:
	var chart: WfSolarChart
	var id := ""
	## Two worlds may stand close together: a finger belongs to the nearer one.
	func _has_point(point: Vector2) -> bool:
		return chart.nearest(position + point) == id

func setup(model: WfVoyage) -> WfSolarChart:
	voyage = model
	mouse_filter = Control.MOUSE_FILTER_PASS
	for id in voyage.destinations:
		var d: Dictionary = voyage.destinations[id]
		var body = d["body"]
		if body != null and not _orbits.has(_orbit_id(body)):
			_orbits[_orbit_id(body)] = WfVoyageMap.orbit_au(voyage, _orbit_id(body))
		var disc := WfWorldDisc.new()
		_worlds[id] = disc
		add_child(disc)
	add_child(_moon)
	_ink.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ink.draw.connect(_draw_names)
	for id in voyage.destinations:
		_add_place(id)
	add_child(_ink)
	resized.connect(refresh)
	return self

func _add_place(id: String) -> void:
	var place := WfChartPlace.new()
	place.chart = self
	place.id = id
	place.size = Vector2.ONE * 2.0 * FINGER_PX
	place.accessibility_name = voyage.destinations[id]["name"]
	for look in ["normal", "hover", "pressed", "focus", "disabled"]:
		place.add_theme_stylebox_override(look, StyleBoxEmpty.new())
	place.focus_entered.connect(func(): looked_at.emit(id))
	place.mouse_entered.connect(_ink.queue_redraw)
	place.mouse_exited.connect(_ink.queue_redraw)
	place.pressed.connect(func(): picked.emit(id))
	add_child(place)
	places[id] = place

## The arrow keys go from world to world, outward and back.
func link_keys(after: Button) -> void:
	var outward := voyage.destinations.keys()
	outward.sort_custom(func(a, b): return _from_sun_au(a) < _from_sun_au(b))
	for i in outward.size():
		var place: Button = places[outward[i]]
		var inner: Button = places[outward[maxi(i - 1, 0)]]
		var outer: Button = places[outward[i + 1]] if i + 1 < outward.size() else after
		place.focus_neighbor_left = place.get_path_to(inner)
		place.focus_neighbor_top = place.get_path_to(inner)
		place.focus_neighbor_right = place.get_path_to(outer)
		place.focus_neighbor_bottom = place.get_path_to(outer)

func follow(other: WfVoyage) -> void:
	voyage = other
	refresh()

func choose(id: String) -> void:
	if id != chosen:
		chosen = id
		_way_shown = 0.0
	refresh()

func _process(dt: float) -> void:
	if _way_shown < 1.0 and is_visible_in_tree():
		_way_shown = minf(1.0, _way_shown + dt / WAY_DRAWN_IN_S)
		queue_redraw()

# where things stand ----------------------------------------------------------------------------------------------------------------------------

func _orbit_id(body: String) -> String:
	return ORBIT_OF.get(body, body)

func world_of(id: String) -> String:
	var body = voyage.destinations[id]["body"]
	return "" if body == null else DRAWN_AS.get(body, body)

func _place_au(id: String, at_s: float) -> Vector2:
	var there := voyage.destination_place(id, minf(at_s, voyage.end_t))
	return Vector2(there[0], there[1]) / AU

func _from_sun_au(id: String) -> float:
	return _place_au(id, voyage.met).length()

func ship_au() -> Vector2:
	var r: Array = voyage.sample()["r"]
	return Vector2(float(r[0]), float(r[1])) / AU

func _middle() -> Vector2:
	return size * 0.5

func _rim() -> Vector2:
	var half := size * 0.5
	return Vector2(half.x, clampf(half.y, 0.0, half.x))

func _share(from_sun_au: float) -> float:
	if from_sun_au <= FIRST_AU:
		return FIRST_SHARE * from_sun_au / FIRST_AU
	if from_sun_au <= LAST_ORBIT_AU:
		return lerpf(FIRST_SHARE, LAST_ORBIT_SHARE, log(from_sun_au / FIRST_AU) / log(LAST_ORBIT_AU / FIRST_AU))
	return lerpf(LAST_ORBIT_SHARE, 1.0, clampf(log(from_sun_au / LAST_ORBIT_AU) / log(_farthest_au() / LAST_ORBIT_AU), 0.0, 1.0))

func _farthest_au() -> float:
	return voyage.destinations.values().reduce(func(most, d): return maxf(most, float(d.get("distance_au", 0.0))), LAST_ORBIT_AU * 2.0)

func to_screen(at_au: Vector2) -> Vector2:
	if at_au.length() < 1e-6:
		return _middle()
	var out := at_au.normalized()
	return _middle() + Vector2(out.x, -out.y) * _rim() * _share(at_au.length())

func nearest(point: Vector2) -> String:
	var best := ""
	var best_px := REACH_PX
	for id in places:
		var far := point.distance_to((places[id] as Control).position + Vector2.ONE * FINGER_PX)
		if far < best_px:
			best_px = far
			best = id
	return best

func refresh() -> void:
	if voyage == null or size.x < 1.0:
		return
	_ink.size = size
	var largest := clampf(size.x * LARGEST_WORLD_SHARE, 15.0, 34.0)
	for id in places:
		var at := to_screen(_place_au(id, voyage.met))
		(places[id] as Control).position = at - Vector2.ONE * FINGER_PX
		var disc: WfWorldDisc = _worlds[id]
		disc.visible = world_of(id) != ""
		if disc.visible:
			disc.position = at
			disc.show_world(world_of(id), WfWorldDisc.radius_on_a_chart(world_of(id), largest))
			disc.light_from(_middle() - at)
			disc.modulate = Color(1, 1, 1, 1.0 if _can_go(id) or _is_here(id) else 0.5)
	_place_the_moon(largest)
	queue_redraw()
	_ink.queue_redraw()

func _place_the_moon(largest: float) -> void:
	var earth: WfWorldDisc = _worlds["LUNA_YARD"]
	_moon.position = earth.position + MOON_BESIDE_THE_EARTH * earth.radius_px
	_moon.show_world("MOON", WfWorldDisc.radius_on_a_chart("MOON", largest))
	_moon.light_from(_middle() - _moon.position)

func _can_go(id: String) -> bool:
	return plans.get(id, {}).get("ok", false)

func _is_here(id: String) -> bool:
	return plans.get(id, {}).get("why", "") == "You are here."

func _opens_in_days(id: String) -> int:
	return int(plans.get(id, {}).get("opens_in_days", 0))

# the drawing -----------------------------------------------------------------------------------------------------------------------------------

func _draw() -> void:
	if voyage == null:
		return
	for belt in BELTS:
		_draw_belt(belt)
	for id in _orbits:
		var ink := Color(WfCelestialGuides.ORBITS.get(id, SMALL_ORBIT_INK))
		var path := PackedVector2Array()
		for p in _orbits[id]:
			path.append(to_screen(p))
		draw_polyline(path, Color(ink, 0.55), 1.2, true)
	WfMenuLook.dashes(self, _even(WfMenuLook.ellipse(_middle(), _rim() * 0.995, 240)), Color(WfMenuLook.QUIET, 0.4), 1.2, 7.0)
	_draw_sun()
	if chosen != "" and not _is_here(chosen):
		_draw_way()
	_draw_the_ship()

func _draw_sun() -> void:
	for halo in [[3.4, 0.05], [2.4, 0.09], [1.6, 0.18]]:
		draw_circle(_middle(), SUN_PX * halo[0], Color(WfMenuLook.SUN, halo[1]))
	draw_circle(_middle(), SUN_PX, WfMenuLook.SUN, true, -1.0, true)

func _draw_belt(belt: Dictionary) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(belt["name"])
	for i in belt["dots"]:
		var at := Vector2.from_angle(dice.randf() * TAU) * lerpf(belt["from_au"], belt["to_au"], dice.randf())
		draw_circle(to_screen(at), dice.randf_range(0.5, 1.1), Color(Color(belt["ink"]), dice.randf_range(0.25, 0.6)))

## The way is straight in space; the squeezed distances bend it round the Sun.
func way(id: String) -> PackedVector2Array:
	var from := ship_au()
	var days := float(plans.get(id, {}).get("days", 0.0))
	var to := _place_au(id, voyage.met + days * WfVoyage.DAY_S)
	var points := PackedVector2Array()
	for i in WAY_POINTS + 1:
		points.append(to_screen(from.lerp(to, pow(float(i) / WAY_POINTS, 2.0) if to.length() > 4.0 * from.length() else float(i) / WAY_POINTS)))
	return points

func _between_the_rings(points: PackedVector2Array) -> PackedVector2Array:
	var from := points[0]
	var to := points[-1]
	var free := PackedVector2Array()
	for p in _even(points, 1.5):
		if p.distance_to(from) > _ring_px("") and p.distance_to(to) > _ring_px(chosen) + 1.0:
			free.append(p)
	return free

func _draw_way() -> void:
	var points := _between_the_rings(way(chosen))
	if points.size() < 2:
		return
	var shown := points.slice(0, maxi(2, roundi(points.size() * ease(_way_shown, 0.4))))
	if not _can_go(chosen):
		if _opens_in_days(chosen) > 0:
			draw_circle(_middle(), SUN_PX * 2.6, Color(WfMenuLook.WARNING, 0.22))
			draw_arc(_middle(), SUN_PX * 2.6, 0.0, TAU, 32, WfMenuLook.WARNING, 1.4, true)
		WfMenuLook.dashes(self, shown, Color(WfMenuLook.WARNING if _opens_in_days(chosen) > 0 else WfMenuLook.SHUT, 0.85), 1.6, 5.0)
		return
	draw_polyline(shown, Color(WfMenuLook.SPACE, 0.9), 6.0, true)
	draw_polyline(shown, WfMenuLook.CHOSEN, 2.4, true)
	if _way_shown >= 1.0:
		_draw_arrival(points)

## Points at even steps along a line, so its dashes are even too.
static func _even(points: PackedVector2Array, step_px := 2.5) -> PackedVector2Array:
	var out := PackedVector2Array([points[0]])
	for p in points:
		while out[-1].distance_to(p) > step_px:
			out.append(out[-1].move_toward(p, step_px))
	return out

## Where the world will be when the ship gets there, and the stretch of its orbit until then.
func _draw_arrival(points: PackedVector2Array) -> void:
	var days := float(plans[chosen]["days"])
	var stretch := PackedVector2Array()
	for i in 13:
		stretch.append(to_screen(_place_au(chosen, voyage.met + days * WfVoyage.DAY_S * i / 12.0)))
	draw_polyline(stretch, Color(WfMenuLook.CHOSEN, 0.55), 3.0, true)
	var back := points[-1].direction_to(points[maxi(points.size() - 5, 0)])
	for turn in [0.5, -0.5]:
		draw_line(points[-1], points[-1] + back.rotated(turn) * 9.0, WfMenuLook.CHOSEN, 2.4, true)

func _draw_the_ship() -> void:
	var at := to_screen(ship_au())
	draw_arc(at, _ring_px("") - 2.0, 0.0, TAU, 40, Color(WfMenuLook.HERE, 0.9), 1.6, true)
	if not places.keys().any(_is_here):
		draw_circle(at, 4.0, WfMenuLook.HERE, true, -1.0, true)

func _ring_px(id: String) -> float:
	var world: WfWorldDisc = _worlds[id if id != "" else "LUNA_YARD"]
	return maxf(world.radius_px * (1.5 if world.world == "SATURN" else 1.0) + 5.0, 11.0)

func _draw_names() -> void:
	if voyage == null:
		return
	_taken.clear()
	_taken.append(Rect2(_middle(), Vector2.ZERO).grow(SUN_PX + 3.0))
	for id in places:
		_taken.append(Rect2(_at(id), Vector2.ZERO).grow(maxf(_worlds[id].radius_px, 5.0)))
	var order := places.keys()
	order.sort_custom(func(a, b): return _at(a).y < _at(b).y)
	for id in order:
		_draw_place(id)
	for belt in BELTS:
		_name_a_belt(belt)

func _at(id: String) -> Vector2:
	return (places[id] as Control).position + Vector2.ONE * FINGER_PX

func _draw_place(id: String) -> void:
	var place: Button = places[id]
	var at := _at(id)
	var is_chosen := id == chosen
	if is_chosen:
		_ink.draw_arc(at, _ring_px(id), 0.0, TAU, 48, WfMenuLook.CHOSEN, 2.4, true)
	elif place.is_hovered():
		_ink.draw_arc(at, _ring_px(id), 0.0, TAU, 48, WfMenuLook.EDGE, 1.4, true)
	if world_of(id) == "":
		_ink.draw_circle(at, 3.0, WfMenuLook.QUIET if not is_chosen else WfMenuLook.CHOSEN, true, -1.0, true)
	var name: String = voyage.destinations[id]["name"]
	var px := WfMenuLook.NAME_PX
	var number := number_of(id)
	var ink := WfMenuLook.CHOSEN if is_chosen else WfMenuLook.HERE if _is_here(id) else WfMenuLook.INK if _can_go(id) else WfMenuLook.QUIET
	var wide := maxf(WfMenuLook.size_of(name, px).x, WfMenuLook.size_of(number, WfMenuLook.NOTE_PX).x)
	var box := _free_place(at, Vector2(wide + 4.0, px + WfMenuLook.NOTE_PX + 5.0), _ring_px(id))
	_taken.append(box)
	WfMenuLook.write(_ink, name, box.position + Vector2(box.size.x * 0.5, px * 0.55), px, ink)
	WfMenuLook.write(_ink, number, box.position + Vector2(box.size.x * 0.5, px + 3.0 + WfMenuLook.NOTE_PX * 0.5), WfMenuLook.NOTE_PX, WfMenuLook.QUIET if not is_chosen else WfMenuLook.INK)

func number_of(id: String) -> String:
	if _can_go(id):
		return WfVoyage.days_text(plans[id]["days"])
	return "opens in %d days" % _opens_in_days(id) if _opens_in_days(id) > 0 else "you are here" if _is_here(id) else "out of reach"

## Beside its world, on the side with the most room.
func _free_place(at: Vector2, box: Vector2, gap: float) -> Rect2:
	var best := Rect2()
	var least := INF
	var spots := [Vector2(-box.x * 0.5, gap - 1.0), Vector2(-box.x * 0.5, -gap - box.y + 1.0), Vector2(gap, -box.y * 0.5), Vector2(-gap - box.x, -box.y * 0.5),
		Vector2(gap * 0.7, gap * 0.6), Vector2(-gap * 0.7 - box.x, gap * 0.6), Vector2(gap * 0.7, -gap * 0.6 - box.y), Vector2(-gap * 0.7 - box.x, -gap * 0.6 - box.y)]
	for i in spots.size():
		var there := Rect2(at + spots[i], box)
		var covered := _taken.reduce(func(sum, other): return sum + there.grow(NAMES_KEEP_APART_PX).intersection(other).get_area(), 0.0) as float
		covered += 4.0 * (box.x * box.y - there.intersection(Rect2(Vector2.ZERO, size)).get_area()) + 0.5 * i
		if covered < least:
			least = covered
			best = there
	return best

func _name_a_belt(belt: Dictionary) -> void:
	var box := WfMenuLook.size_of(belt["name"], WfMenuLook.NOTE_PX) + Vector2(4, 2)
	var out_au := (float(belt["from_au"]) + float(belt["to_au"])) * 0.5
	var best := Vector2.INF
	var least := 30.0
	for i in 24:
		var at := to_screen(Vector2.from_angle(TAU * i / 24.0) * out_au)
		var there := Rect2(at - box * 0.5, box)
		var covered := _taken.reduce(func(sum, other): return sum + there.grow(5.0).intersection(other).get_area(), 0.0) as float
		covered += 4.0 * (box.x * box.y - there.intersection(Rect2(Vector2.ZERO, size)).get_area())
		if covered < least:
			least = covered
			best = at
	if best.is_finite():
		_taken.append(Rect2(best - box * 0.5, box))
		WfMenuLook.write(_ink, belt["name"], best, WfMenuLook.NOTE_PX, Color(WfMenuLook.QUIET, 0.8))
