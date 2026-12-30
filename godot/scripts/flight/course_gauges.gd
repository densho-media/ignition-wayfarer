class_name WfCourseGauges
extends Control
## The price of a course as four pictures (#383): how long it takes, what it draws from the tanks, how long the blades shine, and how long a
## word to the Earth is on its way. Display only; the numbers come from WfCoursePlan.

const ROWS := 4
const ICON_PX := 18.0
const TEXT_LEFT_PX := 26.0
const TEXT_PX := 15
const LINE_PX := 19.0
const BAR_PX := 11.0
const DAY_ZONES := [["days", 1.0], ["weeks", 7.0], ["months", 30.0], ["years", 365.25], ["", 3652.5]]
const HOT := Color("ff7a3c")
const COLD := Color("33507e")

var voyage: WfVoyage
var plans := {}
var chosen := ""
var calm := WfWebPage.reduced_motion()
var _shown_s := 0.0

func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func show_course(model: WfVoyage, all: Dictionary, id: String) -> void:
	voyage = model
	plans = all
	chosen = id
	queue_redraw()

func plan() -> Dictionary:
	return plans.get(chosen, {})

func _process(dt: float) -> void:
	if is_visible_in_tree() and not calm:
		_shown_s += dt
		queue_redraw()

func readings() -> Array:
	var course := plan()
	if not course.get("ok", false):
		return []
	var heat_w: float = course["heat_w"]
	return [["clock", WfVoyage.days_text(course["days"]), "there on %s" % course["arrives_on"]],
		["tank", "%s t" % _whole(course["propellant_t"]), "of %s t aboard" % _whole(voyage.propellant_left_kg() / 1000.0)],
		["flame", "Blades hot %s" % WfVoyage.days_text(course["hot_days"]), "heat OPEN" if is_nan(heat_w) else "%.0f GW, target" % (heat_w / 1e9)],
		["dish", "%s to the Earth" % WfDelayExercise.span(course["light_s"]), "one way"]]

static func _whole(number: float) -> String:
	return WfFlightModel._num(roundf(number))

func _draw() -> void:
	var rows := readings()
	var row_px := size.y / ROWS
	for i in rows.size():
		var top := i * row_px
		var bar := Rect2(TEXT_LEFT_PX, top + LINE_PX + 1.0, size.x - TEXT_LEFT_PX, BAR_PX)
		WfMenuIcons.put(self, rows[i][0], Vector2(ICON_PX * 0.5, top + (LINE_PX + BAR_PX) * 0.5), ICON_PX, WfMenuLook.QUIET)
		var font := ThemeDB.fallback_font
		draw_string(font, Vector2(TEXT_LEFT_PX, top + 14.0), rows[i][1], HORIZONTAL_ALIGNMENT_LEFT, -1, TEXT_PX, WfMenuLook.INK)
		var note_wide := WfMenuLook.size_of(rows[i][2], WfMenuLook.NOTE_PX).x
		draw_string(font, Vector2(size.x - note_wide, top + 13.0), rows[i][2], HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
		[_draw_time, _draw_tanks, _draw_heat, _draw_message][i].call(bar)

## Days, weeks, months and years side by side, each as wide as the next: the chosen place in amber among the others.
func _draw_time(bar: Rect2) -> void:
	var wide := bar.size.x / (DAY_ZONES.size() - 1)
	for i in DAY_ZONES.size() - 1:
		var zone := Rect2(bar.position.x + i * wide, bar.position.y, wide - 2.0, bar.size.y)
		draw_rect(zone, WfMenuLook.LIFTED)
		WfMenuLook.write(self, DAY_ZONES[i][0], zone.get_center(), 10, WfMenuLook.SHUT, 0)
	for id in plans:
		if id != chosen and plans[id].get("ok", false):
			draw_circle(Vector2(_on_the_time_bar(bar, plans[id]["days"]), bar.end.y), 2.0, WfMenuLook.QUIET, true, -1.0, true)
	var at := _on_the_time_bar(bar, plan()["days"])
	draw_rect(Rect2(at - 2.0, bar.position.y - 2.0, 4.0, bar.size.y + 4.0), WfMenuLook.CHOSEN)

static func _on_the_time_bar(bar: Rect2, days: float) -> float:
	for i in DAY_ZONES.size() - 1:
		if days < DAY_ZONES[i + 1][1] or i == DAY_ZONES.size() - 2:
			var within := clampf(log(days / DAY_ZONES[i][1]) / log(DAY_ZONES[i + 1][1] / DAY_ZONES[i][1]), 0.0, 1.0)
			return bar.position.x + (i + within) * bar.size.x / (DAY_ZONES.size() - 1)
	return bar.end.x

## The tanks from empty to full: what stays, and in amber what this course takes.
func _draw_tanks(bar: Rect2) -> void:
	var full_kg := float(voyage.sc["ship"]["m0_kg"]) - voyage.m_dry
	var left_px := voyage.propellant_left_kg() / full_kg * bar.size.x
	var takes_px := minf(float(plan()["propellant_t"]) * 1000.0 / full_kg * bar.size.x, left_px)
	draw_rect(bar, WfMenuLook.LIFTED)
	draw_rect(Rect2(bar.position, Vector2(left_px - takes_px, bar.size.y)), WfMenuLook.EDGE)
	draw_rect(Rect2(bar.position + Vector2(left_px - takes_px, 0), Vector2(maxf(takes_px, 2.0), bar.size.y)), WfMenuLook.CHOSEN)

## The trip from start to stop: hot while the engine speeds the ship up and slows it down, cold between.
func _draw_heat(bar: Rect2) -> void:
	var out := float(plan()["burn_days"]) / float(plan()["days"]) * bar.size.x
	var cold := float(plan()["coast_days"]) / float(plan()["days"]) * bar.size.x
	draw_rect(bar, HOT)
	draw_rect(Rect2(bar.position + Vector2(out, 0), Vector2(cold, bar.size.y)), COLD)
	draw_line(bar.position + Vector2(out, -1), bar.position + Vector2(out, bar.size.y + 1), WfMenuLook.RAISED, 2.0)

func _draw_message(bar: Rect2) -> void:
	var middle := bar.get_center().y
	var way := PackedVector2Array([Vector2(bar.position.x + 9.0, middle), Vector2(bar.end.x - 9.0, middle)])
	WfMenuLook.flow(self, way, WfMenuLook.AIR, true, _shown_s)
	draw_circle(Vector2(bar.position.x + 4.0, middle), 4.0, WfMenuLook.CHOSEN, true, -1.0, true)
	draw_circle(Vector2(bar.end.x - 4.0, middle), 4.0, WfMenuLook.COOLANT, true, -1.0, true)
