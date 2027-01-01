class_name WfExcursionMap
extends Control
## The ring map of the excursion HUD (display only): the current ring seen from aft (dorsal up), its sectors, corridor halves, doors (green open,
## red shut), the stretch of circumference walked and the trainee; outside a ring, the ring the trainee last walked or ring A.
## Training starts: an amber diamond on the rim marks each equipment point (the ECLSS bay, the DS-1 workbench).
## SYS-002 (the airflow start): ring A's compartments coloured by the air model's CO2 and, inside each bulkhead, what joins its two sides
## now (green a door, blue the ventilation duct pair, red nothing); every mark is read from the model, nothing is drawn from the walk.
## DS-2B (Shared Air): two layers, never one merged scale: CO2 (%) or NH3 (ppm), the one shown named in the corner; the source and its
## state at hygiene A; each pair as a lettered icon in its compartment (hollow and with an arrow while walking to its destination); the
## compartment IDs where they fit.

const CREW_INSIDE_PX := 19.0
const CREW_LEAST_RADIUS_SHARE := 0.68
const PHONE_SIDE_PX := 112.0
const NAMES_FIT_FROM_PX := 140.0
const SMALLEST_NAME_PX := 8
const NAME_MARGIN_PX := 6.0
const FREE_MIDDLE_SHARE := 0.5           # of its side, between the marks of the small ring
const BAY_INSIDE_PX := 15.0
const BAY_OPEN := Color(0.62, 0.86, 0.78)
const BAY_BESIDE := Color(1.0, 1.0, 1.0)

var host: WfExcursion
var bay_names_drawn: Array = []
var _names_drawn_at: Array[Rect2] = []

func _process(_dt: float) -> void:
	queue_redraw()

func _draw() -> void:
	if host == null or host.actor == null:
		return
	var k := host.ring_index()
	if k < 0:
		k = 0
	var zone := "RING_" + "AB"[k]
	var c: Dictionary = host.stages["circuit"][zone]
	var ctr := size * 0.5
	var R := size.x * 0.40
	draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.45))
	var ph: float = c["phase_rad"]
	var to_xy := func(t: float, rr: float) -> Vector2: return ctr + Vector2(-cos(t + ph), -sin(t + ph)) * rr
	# the walked bins
	var bins: PackedByteArray = host.progress[zone]["bins"]
	for i in bins.size():
		var a0 := TAU * i / bins.size()
		var a1 := TAU * (i + 1) / bins.size()
		var col := Color(0.25, 0.85, 0.55, 0.9) if bins[i] == 1 else Color(0.35, 0.38, 0.42, 0.9)
		draw_line(ctr + Vector2(-cos(a0), -sin(a0)) * R, ctr + Vector2(-cos(a1), -sin(a1)) * R, col, 7.0)
	for q in c["segments"]:
		if q["kind"] == "corridor":
			draw_arc(ctr, R - 9.0, float(q["t_rad"][0]) + ph + PI, float(q["t_rad"][1]) + ph + PI, 12, Color(0.6, 0.85, 0.95, 0.8), 3.0)
	_names_drawn_at.clear()
	bay_names_drawn.clear()
	var rooms := _open_bays_by_name(k)
	var room := str(host.bay_fronts.beside().get("map_name", "")) if not rooms.is_empty() else ""
	_draw_open_bay(room, rooms, ph, ctr, R, BAY_BESIDE)
	var half := 0.104
	for s in 3:
		var t := TAU * s / 3.0
		var a: Vector2 = to_xy.call(t - half, R - 9.0)
		var b: Vector2 = to_xy.call(t + half, R - 9.0)
		draw_line(a, b, Color(0.95, 0.75, 0.45), 9.0)
		if size.x >= NAMES_FIT_FROM_PX:
			_room_name(to_xy.call(t, R - (24.0 if size.x < 200.0 else 34.0)), "%s%d" % ["AB"[k], s + 1], c, ctr)
	for other in rooms:
		if other != room:
			_draw_open_bay(other, rooms, ph, ctr, R, BAY_OPEN)
	var air_layer: bool = k == 0 and host.equipment is WfAirflow and (host.equipment as WfAirflow).ready()
	var only_the_signs_of_the_ship_map: bool = host.tour != null and host.equipment == null
	for d in c["doors"]:
		if air_layer or only_the_signs_of_the_ship_map:
			break                                                   # the air layer marks each bulkhead itself
		var rec: Dictionary = host.circ_doors[d["id"]]
		var p: Vector3 = WfLine.g(d["centre_m"]) - Vector3(c["centre_x_m"], 0, 0)
		var ang := atan2(p.y, -p.z)
		draw_circle(ctr + Vector2(-cos(ang), -sin(ang)) * (R - 9.0), 4.0, Color(0.3, 0.95, 0.4) if rec["value"] >= 0.999 else Color(0.95, 0.3, 0.25))
	if air_layer:
		_air(c, ctr, R)
	if host.equipment != null:                                     # the training's equipment points (the ECLSS bay, the workbench)
		for id in host.equipment.points:
			var pt: Dictionary = host.equipment.points[id]
			if str(pt["ring"]) != zone:
				continue
			var pp: Vector3 = host.equipment.centre(id) - Vector3(c["centre_x_m"], 0, 0)
			var a := atan2(pp.y, -pp.z)
			var at := ctr + Vector2(-cos(a), -sin(a)) * (R + 1.0)
			draw_colored_polygon(PackedVector2Array([at + Vector2(0, -7), at + Vector2(6, 0), at + Vector2(0, 7), at + Vector2(-6, 0)]), Color(1.0, 0.82, 0.30))
			draw_string(ThemeDB.fallback_font, at + Vector2(-14, -9), {"bay": "ECLSS", "bench": "bench", "hygiene": "HYG"}.get(id, str(id)), HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(1.0, 0.85, 0.45))
	elif host.tour == null:
		_learning_points(zone, c, ctr, R)
	if host.tour != null:
		_tour(zone, c, ctr, R)
	if not only_the_signs_of_the_ship_map:
		_people(zone, c, ctr, R)
	if host.move == "WALK":
		var pa := host.actor.global_position - Vector3(c["centre_x_m"], 0, 0)
		var ang := atan2(pa.y, -pa.z)
		draw_circle(ctr + Vector2(-cos(ang), -sin(ang)) * (R - 9.0), 6.0, Color(1, 1, 1))
	if air_layer:
		return                                                      # the air layer wrote its own caption
	var pct := int(100.0 * bins.count(1) / bins.size())
	if size.x < NAMES_FIT_FROM_PX:
		_in_the_middle("Ring %s" % "AB"[k], ctr.y - 1.0, 13)
		_in_the_middle(room if room != "" else "%d %%" % pct, ctr.y + 13.0, 12)
		return
	var cap := "Ring %s · %d %% walked" % ["AB"[k], pct]
	draw_string(ThemeDB.fallback_font, Vector2(8, size.y - 8), cap, HORIZONTAL_ALIGNMENT_LEFT, -1, 12)

func _open_bays_by_name(ring: int) -> Dictionary:
	var rooms := {}
	if host.equipment != null:
		return rooms
	for bay in host.bay_fronts.bays:
		if bay["ring"] == ring:
			rooms.get_or_add(bay["map_name"], []).append(bay["rec"]["t_rad"])
	return rooms

func _draw_open_bay(room: String, rooms: Dictionary, phase_rad: float, ctr: Vector2, R: float, colour: Color) -> void:
	if not rooms.has(room):
		return
	var middle := 0.0
	for t in rooms[room]:
		draw_arc(ctr, R - BAY_INSIDE_PX, float(t[0]) + phase_rad + PI, float(t[1]) + phase_rad + PI, 6, colour, 5.0)
		middle += (float(t[0]) + float(t[1])) * 0.5 / rooms[room].size()
	if size.x < NAMES_FIT_FROM_PX:
		return
	var at := ctr + Vector2(-cos(middle + phase_rad), -sin(middle + phase_rad)) * (R - (22.0 if size.x < 200.0 else 28.0))
	if _name_where_free(room, at, ctr, colour):
		bay_names_drawn.append(room)

func _in_the_middle(text: String, baseline_y: float, largest_px: int) -> void:
	var font := ThemeDB.fallback_font
	var font_px := largest_px
	while font_px > SMALLEST_NAME_PX and font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_px).x > size.x - NAME_MARGIN_PX:
		font_px -= 1
	var wide := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_px).x
	if wide > size.x * FREE_MIDDLE_SHARE:
		draw_rect(Rect2((size.x - wide) * 0.5 - 2.0, baseline_y - font.get_ascent(font_px), wide + 4.0, font.get_height(font_px)), Color(0, 0, 0, 0.8))
	draw_string(ThemeDB.fallback_font, Vector2(0, baseline_y), text, HORIZONTAL_ALIGNMENT_CENTER, size.x, font_px)

## The air model's layer (WfRingAir readout): each compartment's arc between its two bulkheads in its CO2 colour, its value, and per
## bulkhead the connection the model counts as open.
func _air(c: Dictionary, ctr: Vector2, R: float) -> void:
	var af := host.equipment as WfAirflow
	var air := af.ring
	var r := air.readout()
	var ang := {}                                                  # door id -> map angle
	for d in c["doors"]:
		var p: Vector3 = WfLine.g(d["centre_m"]) - Vector3(c["centre_x_m"], 0, 0)
		ang[d["id"]] = atan2(p.y, -p.z)
	var ends := {}                                                 # node index -> [angles of its two bulkheads]
	for e in air.edges:
		if str(e["kind"]) == "door" and ang.has(e["id"]):
			for i in [int(e["i"]), int(e["j"])]:
				if not ends.has(i):
					ends[i] = []
				ends[i].append(float(ang[e["id"]]))
	var font := ThemeDB.fallback_font
	var small := size.x < 200.0
	var sa: WfSharedAir = host.shared_air if host.shared_air != null and host.shared_air.verified else null
	var nh3 := sa != null and sa.layer == "NH3"
	var mids := {}
	for i in air.N:
		if not ends.has(i) or ends[i].size() != 2:
			continue
		var a0: float = ends[i][0] + PI
		var a1: float = ends[i][1] + PI
		var span := wrapf(a1 - a0, -PI, PI)                          # the short way between its bulkheads
		var q: Dictionary = r["nodes"][i]
		var col := _nh3_colour(air.ppm(i), sa.reuse, float(sa.doc["smac"]["24h"]), float(sa.doc["smac"]["1h"])) if nh3 else \
			_co2_colour(float(q["x"]), float(air.p["co2_target"]), float(air.p["co2_max"]))
		draw_arc(ctr, R - 20.0, a0 + 0.03 * signf(span), a0 + span - 0.03 * signf(span), 10, col, 8.0)
		var mid := a0 + span * 0.5
		mids[i] = mid
		var at := ctr + Vector2(cos(mid), sin(mid)) * (R - (44.0 if str(q["id"]).length() <= 2 else 36.0))
		if not small or str(q["id"]).length() <= 2:
			var s := ("%.1f" % air.ppm(i)) if nh3 else "%.2f" % (100.0 * float(q["x"]))
			draw_string(font, at - Vector2(12, -4), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 10 if small else 11, col)
			if sa != null and not small:
				draw_string(font, at - Vector2(12, 8), str(q["id"]), HORIZONTAL_ALIGNMENT_LEFT, -1, 9, Color(0.75, 0.8, 0.9))
	for e in air.edges:
		if str(e["kind"]) != "door" or not ang.has(e["id"]):
			continue
		var imv: Dictionary = {}
		for f in air.edges:
			if str(f["kind"]) == "imv" and str(f["door"]) == str(e["id"]):
				imv = f
		var p := ctr + Vector2(cos(float(ang[e["id"]]) + PI), sin(float(ang[e["id"]]) + PI)) * (R - 20.0)
		var through_door := air.flow(e) > 0.0
		var through_duct := not imv.is_empty() and air.flow(imv) > 0.0
		var mark := Color(0.3, 0.95, 0.4) if through_door else (Color(0.45, 0.7, 1.0) if through_duct else Color(0.95, 0.25, 0.2))
		draw_circle(p, 4.5, Color(0, 0, 0, 0.8))
		draw_circle(p, 3.5, mark)
	if sa != null:
		_crew(sa, mids, ctr, R)
	var cap := "Air · vent %s · %d group%s" % [r["vent"], r["groups"], "" if r["groups"] == 1 else "s"]
	if sa != null:
		cap = "Source %s · TCC %s · %d grp" % [str(air.source["state"]).to_lower(), air.tcc, r["groups"]]
	draw_string(font, Vector2(8, size.y - 8), cap, HORIZONTAL_ALIGNMENT_LEFT, -1, 12)
	var title := "NH3 ppm" if nh3 else "CO2 %"
	draw_string(font, Vector2(8, 16), title + ("" if small else "  (SIMULATION, PROTOTYPE)"), HORIZONTAL_ALIGNMENT_LEFT, -1, 12 if small else 11,
		Color(1.0, 0.85, 0.45) if nh3 else Color(0.8, 0.85, 0.95))

## DS-2B: each pair as a lettered disc in its compartment (two discs when a pair is split), hollow while walking, with a line to where it
## is going. Abstract icons, no figures.
func _crew(sa: WfSharedAir, mids: Dictionary, ctr: Vector2, R: float) -> void:
	var font := ThemeDB.fallback_font
	var cols := {"A": Color(1, 1, 1), "B": Color(0.55, 0.95, 0.65), "C": Color(0.65, 0.8, 1.0)}
	var slot := {}
	for q in sa.people:
		if str(q["id"]) == "A-1":
			continue                                              # the trainee is the white dot at the body's own place
		var n := int(q["node"])
		if not mids.has(n):
			continue
		var k: int = slot.get(n, 0)
		slot[n] = k + 1
		var a: float = mids[n] + 0.07 * (k - 1)
		var at := ctr + Vector2(cos(a), sin(a)) * (R - 62.0)
		var col: Color = cols.get(str(q["pair"]), Color.WHITE)
		var walking := not (q["route"] as Array).is_empty()
		if walking and mids.has(int(q["route"][-1])):
			var d: float = mids[int(q["route"][-1])]
			draw_line(at, ctr + Vector2(cos(d), sin(d)) * (R - 62.0), Color(col, 0.5), 1.5)
		draw_circle(at, 6.0, Color(0, 0, 0, 0.85))
		if walking:
			draw_arc(at, 5.0, 0.0, TAU, 12, col, 1.5)
		else:
			draw_circle(at, 5.0, col)
		draw_string(font, at + Vector2(-3, 4), str(q["pair"]), HORIZONTAL_ALIGNMENT_LEFT, -1, 9, Color(0, 0, 0) if not walking else col)

## NH3: teal at none to yellow at the reuse criterion, orange to the 24 h reference, red at the 1 h reference and beyond (its own scale).
static func _nh3_colour(ppm: float, reuse: float, r24: float, r1: float) -> Color:
	if ppm <= reuse:
		return Color(0.30, 0.75, 0.95).lerp(Color(0.98, 0.88, 0.30), clampf(ppm / reuse, 0.0, 1.0))
	if ppm <= r24:
		return Color(0.98, 0.88, 0.30).lerp(Color(0.98, 0.50, 0.20), (ppm - reuse) / (r24 - reuse))
	return Color(0.98, 0.50, 0.20).lerp(Color(1.0, 0.2, 0.2), clampf((ppm - r24) / (r1 - r24), 0.0, 1.0))

## Teal at no CO2 to yellow at the target, orange to the control limit, red beyond (the spec's WORKING bands): a ramp on the value, so
## 0.11 % and 0.23 % read apart.
static func _co2_colour(x: float, target: float, limit: float) -> Color:
	if x <= target:
		return Color(0.30, 0.75, 0.95).lerp(Color(0.98, 0.88, 0.30), clampf(x / target, 0.0, 1.0))
	if x <= limit:
		return Color(0.98, 0.88, 0.30).lerp(Color(0.98, 0.50, 0.20), (x - target) / (limit - target))
	return Color(1.0, 0.25, 0.20)

const SMALL_MAP_ROW_PX := 7.0

## The rooms by name; the trainings speak of the compartments by their code.
func _room_name(at: Vector2, sector_id: String, c: Dictionary, ctr: Vector2) -> void:
	_name_where_free(sector_id if host.equipment != null else WfRooms.short_name_of(c, sector_id), at, ctr, Color.WHITE)

func _name_where_free(text: String, at: Vector2, ctr: Vector2, colour: Color) -> bool:
	var place := _name_place(text, at, ctr)
	if _names_drawn_at.any(func(other: Rect2) -> bool: return other.intersects(place)):
		return false
	_names_drawn_at.append(place)
	var font := ThemeDB.fallback_font
	var px := _name_px()
	draw_string(font, place.position + Vector2(0, font.get_ascent(px)), text, HORIZONTAL_ALIGNMENT_LEFT, -1, px, colour)
	return true

func _name_place(text: String, at: Vector2, ctr: Vector2) -> Rect2:
	var font := ThemeDB.fallback_font
	var small := size.x < 200.0
	var extent := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, _name_px())
	var inward := clampf((ctr.x - at.x) / maxf(size.x * 0.25, 1.0), -1.0, 1.0)
	var own_row := -SMALL_MAP_ROW_PX * inward if small else 0.0
	var baseline := at + Vector2(extent.x * (inward * (0.45 if small else 0.35) - 0.5), 5 + own_row)
	return Rect2(baseline - Vector2(0, font.get_ascent(_name_px())), extent)

func _name_px() -> int:
	return 10 if size.x < 200.0 else 12

func _learning_points(zone: String, c: Dictionary, ctr: Vector2, R: float) -> void:
	if host.learning == null:
		return
	for i in host.learning.stations.size():
		var rec: Dictionary = host.learning.stations[i]["rec"]
		if rec["ring"] != zone:
			continue
		var p := host.learning.centre(i) - Vector3(c["centre_x_m"], 0, 0)
		var a := atan2(p.y, -p.z)
		draw_circle(ctr + Vector2(-cos(a), -sin(a)) * (R + 9.0), 3.0, WfLearning.POINT_COLOR if not host.learning.done.has(rec["id"]) else WfHabitatTour.COLOR_DONE)

## The ring's crew, each in the colour of their outfit; whoever the visitor talks to or walks with is circled.
func _people(zone: String, c: Dictionary, ctr: Vector2, R: float) -> void:
	if host.mentor == null or host.mentor.crew == null:
		return
	for m in host.mentor.crew.members:
		if m.body.zone() != zone:
			continue
		var p: Vector3 = m.body.here() - Vector3(c["centre_x_m"], 0, 0)
		var a := atan2(p.y, -p.z)
		var at := ctr + Vector2(-cos(a), -sin(a)) * maxf(R - CREW_INSIDE_PX, R * CREW_LEAST_RADIUS_SHARE)
		draw_circle(at, 4.0, WfRingCrew.map_colour(m.id))
		if m == host.mentor.crew.with:
			draw_arc(at, 6.5, 0.0, TAU, 16, Color.WHITE, 1.5)

func _tour(zone: String, c: Dictionary, ctr: Vector2, R: float) -> void:
	var t: WfHabitatTour = host.tour
	for i in t.checkpoints.size():
		var cp: Dictionary = t.checkpoints[i]
		if cp["zone"] != zone or cp["kind"] != "point":
			continue
		var p: Vector3 = (cp["p"] as Vector3) - Vector3(c["centre_x_m"], 0, 0)
		var a := atan2(p.y, -p.z)
		var at := ctr + Vector2(-cos(a), -sin(a)) * (R + 1.0)
		var col := WfHabitatTour.COLOR_NEXT if i == t.suggested else WfHabitatTour.COLOR_OPEN
		draw_circle(at, 5.5, col)
	if size.x < NAMES_FIT_FROM_PX:
		return
	draw_string(ThemeDB.fallback_font, Vector2(8, 16), "%d of %d" % [t.done_count(), t.checkpoints.size()], HORIZONTAL_ALIGNMENT_LEFT, -1, 12,
		WfHabitatTour.COLOR_NEXT)
