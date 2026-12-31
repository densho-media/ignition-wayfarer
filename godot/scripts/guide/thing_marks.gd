class_name WfThingMarks
extends Control
## Shows on the screen what a visitor can do something with (WfThings): a small dot on everything in sight, the name of the one looked at, and a
## ring round the one the Use button works now. What was tried keeps an empty dot. Never more than one name, and nothing while the visitor reads.

const DOTS_AT_MOST := 6
const LOOKS_EVERY_S := 0.1
const LOOKED_AT_WITHIN := 0.17           # of the picture's shorter side, from its middle
const NAMED_WITHIN := 0.75               # of the distance a thing is seen from
const FADES_PER_S := 6.0
const APART_PX := 30.0
const DOT_PX := 4.0
const RING_PX := 8.0
const DISC_PX := 14.0
const ICON_PX := 18.0
const NAME_GAP_PX := 7.0
const EDGE_PX := 24.0
const INVITES := WfMenuLook.AIR
const AT_HAND := WfMenuLook.CHOSEN
const SHADE := Color(0.02, 0.03, 0.045, 0.72)

var things: WfThings
var camera: Camera3D
var obstacles: Callable                 # the screen's texts, maps and buttons as rectangles
var named: WfThing = null
var hand: WfThing = null
var shown: Array[WfThing] = []
var _strength := {}                     # thing -> 0..1, how far its mark has come in
var _grown := {}                        # thing -> 0..1, how far it has opened into its icon
var _until_a_look_s := 0.0

static func over(layer: CanvasLayer, things_: WfThings, camera_: Camera3D, obstacles_: Callable) -> WfThingMarks:
	var marks := WfThingMarks.new()
	marks.things = things_
	marks.camera = camera_
	marks.obstacles = obstacles_
	marks.mouse_filter = Control.MOUSE_FILTER_IGNORE
	marks.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(marks)
	layer.move_child(marks, 0)
	return marks

## The things ask their list and the list holds the things, so neither would ever be freed by itself.
func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and things != null:
		things.all.clear()

## Use did something: the thing it worked counts as tried.
func used() -> void:
	WfThings.note_tried(hand)

func _physics_process(dt: float) -> void:
	_until_a_look_s -= dt
	if _until_a_look_s <= 0.0:
		_until_a_look_s = LOOKS_EVERY_S
		look_round()

func look_round() -> void:
	shown.clear()
	named = null
	hand = null
	if things.rests():
		return
	hand = things.at_hand()
	if hand != null:
		shown.append(hand)
	if things.only_at_hand():
		return
	for thing in _nearest_first():
		if shown.size() >= DOTS_AT_MOST:
			break
		if thing != hand and _in_the_picture(thing) and not _too_close_to_another(thing) and not things.is_hidden(thing):
			shown.append(thing)
	if hand == null:
		named = _looked_at()

func _nearest_first() -> Array:
	var away := {}
	for thing in things.around():
		var m := things.from_m(thing)
		if m < thing.seen_from_m:
			away[thing] = m
	var near := away.keys()
	near.sort_custom(func(a: WfThing, b: WfThing): return away[a] < away[b])
	return near

func _looked_at() -> WfThing:
	var middle := get_viewport_rect().size * 0.5
	var best: WfThing = null
	var nearest := LOOKED_AT_WITHIN * minf(middle.x, middle.y) * 2.0
	for thing in shown:
		var off := _on_screen(thing).distance_to(middle)
		if off < nearest and things.from_m(thing) < NAMED_WITHIN * thing.seen_from_m:
			nearest = off
			best = thing
	return best

func _on_screen(thing: WfThing) -> Vector2:
	return camera.unproject_position(things.place_in_the_picture(thing))

func _in_the_picture(thing: WfThing) -> bool:
	return not camera.is_position_behind(things.place_in_the_picture(thing)) and get_viewport_rect().grow(-EDGE_PX).has_point(_on_screen(thing))

func _too_close_to_another(thing: WfThing) -> bool:
	var at := _on_screen(thing)
	return shown.any(func(other: WfThing): return _in_the_picture(other) and _on_screen(other).distance_to(at) < APART_PX)

# Drawing ----------------------------------------------------------------------------------------------------------------------------------------

func _process(dt: float) -> void:
	for thing in shown:
		_strength.get_or_add(thing, 0.0)
	for thing in _strength.keys():
		_strength[thing] = move_toward(_strength[thing], 1.0 if thing in shown else 0.0, FADES_PER_S * dt)
		_grown[thing] = move_toward(_grown.get(thing, 0.0), 1.0 if thing == named or thing == hand else 0.0, FADES_PER_S * dt)
		if _strength[thing] == 0.0:
			_strength.erase(thing)
			_grown.erase(thing)
	queue_redraw()

func _draw() -> void:
	if camera == null or not camera.is_inside_tree():
		return
	var covered: Array = obstacles.call()
	for thing: WfThing in _strength:
		if not _in_the_picture(thing):
			continue
		var at := _on_screen(thing)
		if not covered.any(func(area: Rect2): return area.grow(RING_PX).has_point(at)):
			_mark(thing, at, covered)

func _mark(thing: WfThing, at: Vector2, covered: Array) -> void:
	var here: float = _strength[thing] * clampf(3.0 * (1.0 - things.from_m(thing) / thing.seen_from_m) + 0.25, 0.0, 1.0)
	var open: float = smoothstep(0.0, 1.0, _grown[thing])
	var tried := WfThings.was_tried(thing)
	var ink := AT_HAND if thing == hand else INVITES
	if open > 0.0:
		_disc(thing, at, ink, here, open)
	if open < 1.0:
		var quiet := here * (1.0 - open) * (0.55 if tried else 1.0)
		draw_circle(at, RING_PX, Color(SHADE, SHADE.a * 0.6 * quiet))
		draw_arc(at, RING_PX, 0.0, TAU, 24, Color(ink, 0.75 * quiet), 1.4, true)
		if not tried:
			draw_circle(at, DOT_PX, Color(ink, quiet))
	if thing == named and open > 0.5:
		_name(thing, at, ink, here * (2.0 * open - 1.0), covered)

func _disc(thing: WfThing, at: Vector2, ink: Color, here: float, open: float) -> void:
	var wide := lerpf(RING_PX, DISC_PX, open)
	draw_circle(at, wide, Color(SHADE, SHADE.a * here))
	draw_arc(at, wide, 0.0, TAU, 32, Color(ink, here), 2.0, true)
	WfMenuIcons.put(self, thing.icon, at, ICON_PX * open, Color(ink, here))

## The name stands beside the mark, on the side where the picture and the panels leave it room.
func _name(thing: WfThing, at: Vector2, ink: Color, here: float, covered: Array) -> void:
	var font := ThemeDB.fallback_font
	var px := WfMenuLook.NAME_PX if WfInput.compact() else WfMenuLook.NAME_PX + 2
	var title := thing.title
	var invites := " · " + thing.invites
	var title_wide := font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	var size_px := Vector2(title_wide + font.get_string_size(invites, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x + 14.0, px + 11.0)
	var beside := DISC_PX + NAME_GAP_PX
	var box := Rect2()
	for corner: Vector2 in [Vector2(beside, -size_px.y * 0.5), Vector2(-beside - size_px.x, -size_px.y * 0.5), Vector2(-size_px.x * 0.5, beside), Vector2(-size_px.x * 0.5, -beside - size_px.y)]:
		var tried := Rect2(at + corner, size_px)
		if get_viewport_rect().encloses(tried) and not covered.any(func(area: Rect2): return area.intersects(tried)):
			box = tried
			break
	if not box.has_area():
		return
	draw_style_box(_plate(here), box)
	var line := box.position + Vector2(7.0, size_px.y * 0.5 + px * 0.36)
	draw_string(font, line, title, HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color(WfMenuLook.INK, here))
	draw_string(font, line + Vector2(title_wide, 0.0), invites, HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color(ink, here))

var _back := StyleBoxFlat.new()

func _plate(here: float) -> StyleBoxFlat:
	_back.bg_color = Color(SHADE, SHADE.a * here)
	_back.set_corner_radius_all(7)
	return _back
