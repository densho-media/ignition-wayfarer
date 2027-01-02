class_name WfGettingOutPicture
extends WfMenuPicture
## The heart of the spine cut open, to scale, bow to the right: trunk, refuge, storeroom and the lock with its gallery laid into one plane. It shows the
## air of every room, smoke, the doors and who is where; the dummy's way is the same drawing over a longer stretch of the trunk.

const HEART_M := Rect2(71.0, -4.3, 15.4, 7.5)
const WAY_M := Rect2(77.4, -1.5, 25.6, 4.6)
const COLUMN_SHARE := 0.34
const GAP_PX := 12.0
const INDENT_PX := 34.0
const ROOM_FOR_LINES_PX := 30.0
const WALL_PX := 2.0
const DOOR_PX := 4.0
const SPOT_PX := 3.5
const BEHIND_THE_TRUNK := 0.35
const FULL_OXYGEN_KPA := 20.0
const SMOKE_DIMS_M := 1.5
const DUMMY_ROUND_M := 0.5
const ROOMS := ["STORE", "REFUGE", "MIDDLE", "FRONT", "LOCK"]
const ARROWS := 3
const NAMES := {"STORE": "Storeroom", "REFUGE": "Refuge", "MIDDLE": "Trunk", "FRONT": "Front", "LOCK": "Lock"}

var sheet: WfGettingOut
var at := {}
var drawing := Rect2()
var _shown_m := HEART_M
var _places := []

func _init(of: WfGettingOut) -> void:
	sheet = of
	at = sheet.air.p["places_m"]
	_shown_m = WAY_M if sheet.carry != null else HEART_M

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	_places = places
	places = places.duplicate()
	if upright:
		_arrange_below(places)
		return
	var needed: float = places.reduce(func(most, place): return maxf(most, place.wide_needed()), 0.0)
	var wide := minf(minf(needed, WIDEST_PLACE_PX), within.size.x * COLUMN_SHARE)
	drawing = Rect2(within.position, within.size - Vector2(wide + 2.0 * GAP_PX if not places.is_empty() else 0.0, 0))
	places.sort_custom(func(a, b): return spot(a.spot).y < spot(b.spot).y)
	var heights: Array = places.map(func(place): return place.tall_for(wide))
	var gap: float = minf(GAP_PX, (within.size.y - heights.reduce(func(sum, tall): return sum + tall, 0.0)) / maxf(places.size() - 1, 1))
	var y: float = within.get_center().y - (heights.reduce(func(sum, tall): return sum + tall, 0.0) + gap * (places.size() - 1)) * 0.5
	for i in places.size():
		places[i].lay(Rect2(within.end.x - wide, y, wide, heights[i]))
		y += heights[i] + gap

## Each row further left than the one above it, so that its line goes up beside the others.
func _arrange_below(places: Array) -> void:
	drawing = Rect2(area.position, Vector2(area.size.x, area.size.x * _shown_m.size.y / _shown_m.size.x + 2.0 * GAP_PX))
	places.sort_custom(func(a, b): return spot(a.spot).x > spot(b.spot).x)
	var y := drawing.end.y + ROOM_FOR_LINES_PX
	for i in places.size():
		var left := (places.size() - 1 - i) * INDENT_PX
		var wide: float = minf(places[i].wide_needed(), area.size.x - left)
		places[i].lay(Rect2(area.position.x + left, y, wide, places[i].tall_for(wide)))
		y += places[i].size.y + GAP_PX

func px_per_m() -> float:
	return minf(drawing.size.x / _shown_m.size.x, drawing.size.y / _shown_m.size.y)

func on_screen(x_m: float, out_m: float) -> Vector2:
	var middle := _shown_m.get_center()
	return drawing.get_center() + Vector2(x_m - middle.x, middle.y - out_m) * px_per_m()

func spot(name: String) -> Vector2:
	if name in ROOMS:
		return _stands(name)
	if name == "DUMMY":
		return _on_the_way(sheet.carried_m) if sheet.carry != null else on_screen(float(at["bend_x"]), float(at["exit_out"]))
	var ends := _door(name)
	return (ends[0] + ends[1]) * 0.5

# ---- where things are --------------------------------------------------------------------------------------------------------------------------

func _stands(room: String) -> Vector2:
	match room:
		"REFUGE": return on_screen(float(at["refuge_port_x"]), -_refuge_middle_m())
		"MIDDLE": return on_screen((float(at["refuge_port_x"]) + float(at["hatches_x"][2])) * 0.5, 0.0)
		"STORE": return on_screen((float(at["store_x"][0]) + float(at["store_x"][1])) * 0.5, -(float(at["store_out"][0]) + float(at["store_out"][1])) * 0.5)
		"LOCK": return on_screen((float(at["lock_x"][0]) + float(at["lock_x"][1])) * 0.5, float(at["exit_out"]))
	return on_screen(float(at["on_axis_x"]) + 1.0, 0.0)

func _refuge_middle_m() -> float:
	return (float(at["refuge_r"][0]) + float(at["refuge_r"][1])) * 0.5

func _way_between(from: String, to: String) -> PackedVector2Array:
	var port_x := float(at["refuge_port_x"])
	var out := float(at["exit_out"])
	var pair := [from, to]
	pair.sort()
	var way := PackedVector2Array([_stands(pair[0])])
	match pair:
		["LOCK", "REFUGE"]: way.append(on_screen(port_x, out))
		["MIDDLE", "REFUGE"]: way.append(on_screen(port_x, 0.0))
		["FRONT", "LOCK"]: way.append_array([on_screen(float(at["on_axis_x"]), 0.0), on_screen(float(at["bend_x"]), out)])
	way.append(_stands(pair[1]))
	if pair[0] != from:
		way.reverse()
	return way

func _on_the_way(walked_m: float) -> Vector2:
	var out := float(at["exit_out"])
	var way := PackedVector2Array([on_screen(float(at["vestibule_x"][0]), out), on_screen(float(at["bend_x"]), out), on_screen(float(at["on_axis_x"]), 0.0), on_screen(float(at["airlock_opening_x"]), 0.0)])
	return WfMenuLook.along(way, walked_m * px_per_m())

## The two ends of a door's leaf on its seat.
func _door(name: String) -> Array:
	var half := float(at["port_clear_r"])
	var out := float(at["exit_out"])
	match name:
		"R": return _across(float(at["refuge_port_x"]), -(float(at["trunk_r"]) + float(at["refuge_r"][0])) * 0.5, Vector2(half, 0))
		"S": return _across(float(at["store_port_x"]), -float(at["store_out"][0]), Vector2(half, 0))
		"H3": return _across(float(at["hatches_x"][2]), 0.0, Vector2(0, float(at["hatch_clear_r"])))
		"L1": return _across((float(at["refuge_x"][1]) + float(at["lock_x"][0])) * 0.5, out, Vector2(0, float(at["gallery_r"])))
	return _across((float(at["lock_x"][1]) + float(at["vestibule_x"][0])) * 0.5, out, Vector2(0, float(at["gallery_r"])))

func _across(x_m: float, out_m: float, half: Vector2) -> Array:
	return [on_screen(x_m - half.x, out_m - half.y), on_screen(x_m + half.x, out_m + half.y)]

func _walls(room: String) -> Array:
	var r := float(at["trunk_r"])
	var out := float(at["exit_out"])
	var hatch: Array = at["hatches_x"]
	match room:
		"MIDDLE": return [_box(float(hatch[1]), float(hatch[2]), -r, r), _box(float(at["refuge_port_x"]) - float(at["port_clear_r"]), float(at["refuge_port_x"]) + float(at["port_clear_r"]), -float(at["refuge_r"][0]), -r)]
		"REFUGE": return [_box(float(at["refuge_x"][0]), float(at["refuge_x"][1]), float(at["refuge_r"][0]), float(at["refuge_r"][1])),
			_box(float(at["refuge_x"][0]), float(at["refuge_x"][1]), -float(at["refuge_r"][1]), -float(at["refuge_r"][0]))]
		"STORE": return [_box(float(at["store_x"][0]), float(at["store_x"][1]), -float(at["store_out"][1]), -float(at["store_out"][0])),
			_box(float(at["store_port_x"]) - float(at["port_clear_r"]), float(at["store_port_x"]) + float(at["port_clear_r"]), -float(at["store_out"][0]), -r)]
		"LOCK": return [_box(float(at["lock_x"][0]), float(at["lock_x"][1]), out - float(at["lock_r"]), out + float(at["lock_r"]))]
	return [_front()]

func _box(x0: float, x1: float, out0: float, out1: float) -> PackedVector2Array:
	x0 = maxf(x0, _shown_m.position.x)
	return PackedVector2Array([on_screen(x0, out0), on_screen(x1, out0), on_screen(x1, out1), on_screen(x0, out1)])

## Trunk ahead of the hatch, slanting gallery and the room behind the lock: one space without a door.
func _front() -> PackedVector2Array:
	var r := float(at["trunk_r"])
	var out := float(at["exit_out"])
	var wide := float(at["gallery_r"])
	var bow_x := minf(float(at["airlock_opening_x"]), _shown_m.end.x)
	var slant := Vector2(float(at["on_axis_x"]) - float(at["bend_x"]), -out).normalized()
	var side := Vector2(-slant.y, slant.x) * wide
	var bend := Vector2(float(at["bend_x"]), out)
	var upper := bend + side + slant * ((bend.y + side.y - r) / -slant.y)
	var lower := bend - side + slant * ((bend.y - side.y - r) / -slant.y)
	var upper_bend := bend + side + slant * ((bend.y + side.y - out - wide) / -slant.y)
	var lower_bend := bend - side + slant * ((bend.y - side.y - out + wide) / -slant.y)
	var corners := [Vector2(float(at["hatches_x"][2]), -r), Vector2(bow_x, -r), Vector2(bow_x, r), upper, upper_bend, Vector2(float(at["vestibule_x"][1]), out + wide),
		Vector2(float(at["vestibule_x"][1]), out + float(at["lock_r"])), Vector2(float(at["vestibule_x"][0]), out + float(at["lock_r"])), Vector2(float(at["vestibule_x"][0]), out - float(at["lock_r"])),
		Vector2(float(at["vestibule_x"][1]), out - float(at["lock_r"])), Vector2(float(at["vestibule_x"][1]), out - wide), lower_bend, lower, Vector2(float(at["hatches_x"][2]), r)]
	return PackedVector2Array(corners.map(func(corner): return on_screen(corner.x, corner.y)))

# ---- the drawing -------------------------------------------------------------------------------------------------------------------------------

func draw(on: CanvasItem) -> void:
	for room in ROOMS:
		if sheet.carry == null or room in ["FRONT", "LOCK", "MIDDLE"]:
			_draw_room(on, room)
	if sheet.carry == null:
		_draw_the_refuge_behind(on)
		_draw_the_trunk_aft(on)
		_draw_what_is_wrong(on)
		for door in sheet.air.p["doors"]:
			_draw_door(on, door)
		_draw_the_people(on)
	else:
		_draw_leaf(on, _door("H3"), WfMenuLook.INK)
		_draw_open_leaf(on, "L2")
		_draw_the_carry(on)
	_join_the_places(on)

func _draw_room(on: CanvasItem, room: String) -> void:
	var air := sheet.air
	var oxygen := 0.0 if sheet.carry != null else 1.0 - clampf((FULL_OXYGEN_KPA - air.oxygen_kpa(room)) / FULL_OXYGEN_KPA, 0.0, 1.0)
	var thin: bool = sheet.carry == null and room != "LOCK" and air.oxygen_kpa(room) < float(air.p["masks_on_oxygen_kpa"])
	var smoke := 0.0 if sheet.carry != null else 1.0 - exp(-SMOKE_DIMS_M / air.sight_m(room))
	for wall: PackedVector2Array in _walls(room):
		on.draw_colored_polygon(wall, WfMenuLook.RAISED)
		if sheet.carry == null:
			on.draw_colored_polygon(wall, Color(WfMenuLook.WARNING if thin else WfMenuLook.AIR, 0.04 + 0.26 * oxygen * oxygen))
			on.draw_colored_polygon(wall, Color(WfMenuLook.SHUT, 0.92 * smoke))
		var closed := wall.duplicate()
		closed.append(wall[0])
		on.draw_polyline(closed, WfMenuLook.EDGE, WALL_PX, true)
	_write_on_the_room(on, room, smoke)

## Its name, and beside it what a visitor would notice there.
func _write_on_the_room(on: CanvasItem, room: String, smoke: float) -> void:
	var air := sheet.air
	var above := Vector2(0, WfMenuLook.NOTE_PX)
	var place := Vector2.ZERO
	match room:
		"REFUGE": place = on_screen(float(at["refuge_port_x"]), -float(at["refuge_r"][1])) + above
		"LOCK": place = on_screen((maxf(float(at["lock_x"][0]), _shown_m.position.x) + float(at["lock_x"][1])) * 0.5, float(at["exit_out"]) + float(at["lock_r"])) - above
		"STORE": place = on_screen((float(at["store_x"][0]) + float(at["store_x"][1])) * 0.5, -float(at["store_out"][1])) - above
		"MIDDLE": place = on_screen(float(at["hatches_x"][1]) + 1.9, 0.5)
		"FRONT": place = on_screen(float(at["on_axis_x"]) + 0.4, -float(at["trunk_r"])) + above
	if sheet.carry != null:
		if room == "LOCK":
			WfMenuLook.write(on, NAMES[room], place, WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
		return
	var said: String = NAMES[room]
	if sheet.practice != "" and room != "STORE":
		said += " · " + ("sight %d m" % maxi(roundi(air.sight_m(room)), 1) if smoke > 0.15 else "%d kPa" % roundi(air.kpa_in(room)))
	WfMenuLook.write(on, said, place, WfMenuLook.NOTE_PX, WfMenuLook.INK)

## The refuge is one room round the trunk: what the cut hides of it, faintly.
func _draw_the_refuge_behind(on: CanvasItem) -> void:
	var r := float(at["refuge_r"][0])
	on.draw_colored_polygon(_box(float(at["refuge_x"][0]), float(at["refuge_x"][1]), -r, r), Color(WfMenuLook.AIR, 0.10))

func _draw_the_trunk_aft(on: CanvasItem) -> void:
	var aft := float(at["hatches_x"][1])
	_draw_leaf(on, _across(aft, 0.0, Vector2(0, float(at["hatch_clear_r"]))), WfMenuLook.EDGE)

func _draw_what_is_wrong(on: CanvasItem) -> void:
	var air := sheet.air
	var jammed: bool = sheet.practice == "" or air.is_jammed("H3")
	if jammed and sheet.practice != "":
		var beyond := on_screen(float(at["hatches_x"][2]) + 0.45, 0.0)
		var half := Vector2(0.4, 0.5) * px_per_m()
		on.draw_style_box(WfMenuLook.box(WfMenuLook.LIFTED, WfMenuLook.WARNING, 4, 2), Rect2(beyond - half, 2.0 * half))
	if air.q.has("fire") and sheet.practice != "":
		WfMenuIcons.put(on, "flame", _stands("STORE"), 30.0, WfMenuLook.CHOSEN)
	if air.q.has("hole") and sheet.practice != "":
		var hole := on_screen(float(at["hatches_x"][1]) + 1.0, float(at["trunk_r"]))
		on.draw_circle(hole, 5.0, WfMenuLook.WARNING, true, -1.0, true)
		for slant in [-0.35, 0.0, 0.35]:
			WfMenuLook.flow(on, PackedVector2Array([hole, hole + Vector2(slant, -1.0).normalized() * 34.0]), WfMenuLook.AIR, true, Time.get_ticks_msec() / 1000.0)

func _draw_door(on: CanvasItem, door: String) -> void:
	var air := sheet.air
	var ends := _door(door)
	if air.is_open(door):
		_draw_open_leaf(on, door)
		return
	_draw_leaf(on, ends, WfMenuLook.WARNING if air.is_jammed(door) and sheet.practice != "" else WfMenuLook.INK)
	if sheet.practice != "" and not air.is_level(door):
		_draw_the_push(on, door, ends)

func _draw_open_leaf(on: CanvasItem, door: String) -> void:
	var ends := _door(door)
	var along: Vector2 = ends[1] - ends[0]
	_draw_leaf(on, [ends[0], ends[0] + along.orthogonal() * (-1.0 if door in ["R", "S"] else 1.0)], WfMenuLook.HERE)

func _draw_leaf(on: CanvasItem, ends: Array, ink: Color) -> void:
	on.draw_line(ends[0], ends[1], WfMenuLook.SPACE, DOOR_PX + 3.0, true)
	on.draw_line(ends[0], ends[1], ink, DOOR_PX, true)

## Arrows from the side with more air onto the leaf.
func _draw_the_push(on: CanvasItem, door: String, ends: Array) -> void:
	var between: Array = sheet.air.p["doors"][door]["between"]
	var toward_the_bow := sheet.air.kpa_in(between[0]) > sheet.air.kpa_in(between[1])
	var push: Vector2 = (Vector2.RIGHT if toward_the_bow else Vector2.LEFT) if not door in ["R", "S"] else (Vector2.UP if toward_the_bow else Vector2.DOWN)
	for i in ARROWS:
		var tip: Vector2 = (ends[0] as Vector2).lerp(ends[1], (i + 0.5) / ARROWS) - push * DOOR_PX
		_draw_arrow(on, tip - push * 14.0, tip, WfMenuLook.AIR, 1.8)

func _draw_arrow(on: CanvasItem, from: Vector2, tip: Vector2, ink: Color, wide: float) -> void:
	var back := (from - tip).normalized() * (3.0 + 1.6 * wide)
	on.draw_line(from, tip, ink, wide, true)
	on.draw_polyline(PackedVector2Array([tip + back.rotated(0.6), tip, tip + back.rotated(-0.6)]), ink, wide, true)

func _draw_the_people(on: CanvasItem) -> void:
	if sheet.practice == "":
		return
	var others := int(sheet.air.p["people"]) - 1
	var in_a_row := ceili(others * 0.5)
	for i in others:
		var x := lerpf(float(at["refuge_x"][0]) + 0.25, float(at["refuge_x"][1]) - 0.55, float(i % in_a_row) / maxf(in_a_row - 1, 1.0))
		on.draw_circle(on_screen(x, float(at["refuge_r"][1]) - (0.35 if i < in_a_row else 0.95)), maxf(0.13 * px_per_m(), 2.5), Color(WfMenuLook.INK, 0.75), true, -1.0, true)
	var here := _stands(sheet.air.state["at"])
	var ink := WfMenuLook.HERE
	if sheet.air.is_busy() and sheet.air.verb_told() == "go":
		var way := _way_between(sheet.air.state["at"], sheet.air.target_told())
		WfMenuLook.dashes(on, _fine(way), Color(WfMenuLook.HERE, 0.5), 1.5, 5.0)
		var long := 0.0
		for i in way.size() - 1:
			long += way[i].distance_to(way[i + 1])
		here = WfMenuLook.along(way, long * sheet.air.share_done())
		if "REFUGE" in [sheet.air.state["at"], sheet.air.target_told()] and "LOCK" in [sheet.air.state["at"], sheet.air.target_told()] and absf(here.y - on_screen(0.0, 0.0).y) < float(at["refuge_r"][0]) * px_per_m():
			ink = Color(ink, BEHIND_THE_TRUNK)
	_draw_the_visitor(on, here, ink)

func _draw_the_visitor(on: CanvasItem, here: Vector2, ink: Color) -> void:
	on.draw_circle(here, 8.0, WfMenuLook.SPACE, true, -1.0, true)
	on.draw_circle(here, 6.5, ink, true, -1.0, true)
	WfMenuLook.write(on, "You", here + Vector2(0, 15), WfMenuLook.NOTE_PX, ink)

static func _fine(way: PackedVector2Array) -> PackedVector2Array:
	var fine := PackedVector2Array()
	for i in way.size() - 1:
		var parts := maxi(int(way[i].distance_to(way[i + 1]) / 4.0), 1)
		for k in parts:
			fine.append(way[i].lerp(way[i + 1], float(k) / parts))
	fine.append(way[-1])
	return fine

# ---- the dummy's way ---------------------------------------------------------------------------------------------------------------------------

func _draw_the_carry(on: CanvasItem) -> void:
	var carry := sheet.carry
	var scale := px_per_m()
	var dummy := _on_the_way(sheet.carried_m)
	var behind := _on_the_way(maxf(sheet.carried_m - 1.2, 0.0))
	var ahead := _on_the_way(sheet.carried_m + 1.2)
	var along := (ahead - behind).normalized()
	var you := dummy - along * 1.9 * scale
	if sheet.fallen_share > 0.0:
		var floor_at := on_screen(float(at["hatches_x"][2]) + 1.0, 0.0)
		WfMenuLook.dashes(on, _fine(PackedVector2Array([dummy, floor_at])), WfMenuLook.WARNING, 1.5, 5.0)
		dummy = dummy.lerp(floor_at, sheet.fallen_share * sheet.fallen_share)
	if carry.on_the_line and sheet.fallen_share == 0.0:
		on.draw_line(you, dummy, WfMenuLook.CHOSEN, 1.6, true)
	if carry.on_the_rail:
		var rail := dummy + Vector2(0, -float(at["trunk_r"]) * scale)
		for end in [-0.7, 0.7]:
			on.draw_line(dummy + along * end * scale, rail + along * end * scale, WfMenuLook.CHOSEN, 2.5, true)
	var half := along * 0.7 * scale
	on.draw_line(dummy - half, dummy + half, WfMenuLook.INK, DUMMY_ROUND_M * scale, true)
	for end in [-half, half]:
		on.draw_circle(dummy + end, DUMMY_ROUND_M * 0.5 * scale, WfMenuLook.INK, true, -1.0, true)
	_draw_the_visitor(on, you, WfMenuLook.HERE)
	WfMenuLook.write(on, "Airlock", on_screen(float(at["airlock_opening_x"]), 0.0) + Vector2(-18, -float(at["trunk_r"]) * scale - 12), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	if carry.engine == WfGettingOutCarry.Thrust.ON:
		_draw_arrow(on, dummy, dummy - Vector2(minf(3.0 * scale, 60.0), 0), WfMenuLook.WARNING, 3.0)
		WfMenuLook.write(on, "%d N" % roundi(carry.c["dummy_weighs_n"]), dummy + Vector2(1.3 * scale + 20.0, 0), WfMenuLook.NOTE_PX, WfMenuLook.WARNING)
		WfMenuLook.write(on, "floor", on_screen(float(at["hatches_x"][2]), -float(at["trunk_r"])) + Vector2(0, 12), WfMenuLook.NOTE_PX, WfMenuLook.WARNING)

func _join_the_places(on: CanvasItem) -> void:
	for place in _places:
		if not is_instance_valid(place):
			continue
		var to := spot(place.spot)
		var from: Vector2 = place.disc_middle() + (Vector2(0, -WfMenuPlace.DISC_PX) if upright else Vector2(-WfMenuPlace.DISC_PX, 0))
		WfMenuLook.join(on, from, to, Color(WfMenuLook.CHOSEN, 0.75), not upright)
		on.draw_circle(to, SPOT_PX + 2.0, WfMenuLook.SPACE, true, -1.0, true)
		on.draw_circle(to, SPOT_PX, WfMenuLook.CHOSEN, true, -1.0, true)
