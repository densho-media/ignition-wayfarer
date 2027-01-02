class_name WfVoyageHelm
extends Node3D
## What the helm shows and offers on a voyage (#202): where to go, the flight's readings, the look ahead and the Yard the ship leaves. The helm
## scene (helm.gd) keeps the camera, the ship and the keys; the flight itself is WfVoyage. Presentation and commands only.

const YARD_SEEN_WITHIN_M := 3.0e5
const YARD_NAMED_WITHIN_M := 2.0e9
const ARRIVAL_SHOWN_S := 20.0
const TONNE_KG := 1000.0
const SURE_WITHIN_S := 10.0
const VIEW_NAMED_S := 2.0
const SHIFT_OVER_SHOWN_S := 45.0
const FIRST_BUTTON_PX := Vector2(320, 60)

var voyage: WfVoyage
var desk: WfVoyageDesk
var table: WfChartTable
var yard: WfHelmYard
var preview: WfVoyagePreview = null
var thumbs: WfHelmThumbs
var stages := WfFlightStages.new()
var _helm: Node3D
var _phase := ""
var _ship_box := AABB()
var first := Button.new()               # moored or in port: the one thing to do next
var practice := Button.new()
var to_the_table := Button.new()
var _asked := ""                        # the command that ends a voyage, waiting for its second press
var _asked_left_s := 0.0
var _waited_for := ""
var _still_away := []
var _filmed_before_preview := false
var shift_over := WfMentorCard.new()
var _shift_over_left_s := 0.0
var arrival := WfMentorCard.new()

func setup(helm: Node3D, model: WfVoyage) -> WfVoyageHelm:
	_helm = helm
	voyage = model
	_phase = voyage.phase
	desk = WfVoyageDesk.new().setup(voyage)
	desk.course_wanted.connect(_set_course)
	desk.look_wanted.connect(look_ahead)
	desk.closed.connect(desk.close)
	desk.wait_wanted.connect(_wait_for_the_way)
	helm.layer.add_child(desk)
	_set_up_the_table()
	helm.layer.add_child(shift_over)
	helm.layer.add_child(arrival)
	thumbs = WfHelmThumbs.new(self, helm)
	stages.setup(self, helm)
	_first_button()
	_offer_practice()
	_offer_the_table()
	var hull := _hull(helm.ship) if helm.ship != null else AABB(Vector3(-190, -45, -45), Vector3(380, 90, 90))
	helm.solar.names.hull = hull
	_ship_box = hull
	yard = WfHelmYard.new().setup(hull)
	add_child(yard)
	add_child(yard.tugs())
	_keep_names_clear()
	tree_exiting.connect(func(): voyage.wait_until_t = 0.0)
	return self

func _keep_names_clear() -> void:
	var helm := _helm
	helm.solar.names.keep_clear = func(): return WfInput.touch.occupied() if WfInput.compact() else [helm.hud.get_global_rect(), helm.keys.get_global_rect(), helm.corner_map.get_global_rect()] + ([stages.get_global_rect()] if stages.visible else [])

func _first_button() -> void:
	WfVoyageDesk.dress_main(first)
	first.text = "Choose where to go"
	first.icon = WfMenuIcons.picture("map")
	first.add_theme_constant_override("icon_max_width", 30)
	first.add_theme_constant_override("h_separation", 10)
	first.custom_minimum_size = FIRST_BUTTON_PX
	first.focus_mode = Control.FOCUS_NONE
	first.pressed.connect(_next_thing)
	_helm.texts.add_child(first)

func _place_first_button() -> void:
	first.visible = voyage.phase in WfVoyage.STANDING and _helm.practice == null and preview == null and not menu_open() and not voyage.waiting() and not _helm.view_clear
	var picture: Vector2 = _helm.get_viewport().get_visible_rect().size
	first.text = "Fly to %s" % voyage.destinations[voyage.planned]["name"] if voyage.planned != "" else "Choose where to go"
	first.icon = WfMenuIcons.picture("course" if voyage.planned != "" else "map")
	first.size = FIRST_BUTTON_PX
	WfVoyageDesk._stand_in_the_middle(first)
	if WfInput.compact():
		first.visible = false
		practice.visible = false
		to_the_table.visible = false
		return
	var upright := picture.y > picture.x
	var above: float = _helm.note.position.y if _helm.note.visible else _helm.keys.position.y if _helm.keys.visible else picture.y
	first.position = Vector2((picture.x - first.size.x) * 0.5, minf(picture.y * (0.61 if upright else 0.7), above - first.size.y - practice.size.y * (2.0 if _stacked() else 1.0) - (28.0 if _stacked() else 20.0)))
	to_the_table.visible = first.visible
	_place_under(first, to_the_table, 0.0 if _stacked() else -0.5)
	_place_practice_button()

## The helm shows another flight from now on: the practice flight or the ship's own again.
func fly(other: WfVoyage) -> void:
	voyage = other
	desk.voyage = other
	table.voyage = other
	_phase = other.phase

func _offer_practice() -> void:
	practice.custom_minimum_size = Vector2(FIRST_BUTTON_PX.x, WfVoyageDesk.ROW_PX)
	practice.focus_mode = Control.FOCUS_NONE
	practice.add_theme_font_size_override("font_size", 15)
	WfVoyageDesk._dress(practice, WfVoyageDesk.PLAIN)
	practice.icon = WfMenuIcons.picture("cold")
	practice.add_theme_constant_override("icon_max_width", 18)
	practice.add_theme_constant_override("h_separation", 6)
	practice.pressed.connect(func(): _helm.begin_practice())
	_helm.texts.add_child(practice)

func _place_practice_button() -> void:
	practice.visible = first.visible and WfCoolingExercise.available()
	practice.text = practice_words()
	practice.custom_minimum_size.x = FIRST_BUTTON_PX.x
	if _stacked():
		_place_under(to_the_table, practice)
	else:
		_place_under(first, practice, 0.5)

func _stacked() -> bool:
	return _helm.get_viewport().get_visible_rect().size.x < 2.5 * FIRST_BUTTON_PX.x

func _place_under(upper: Button, lower: Button, widths_aside := 0.0) -> void:
	lower.size = lower.custom_minimum_size
	WfVoyageDesk._stand_in_the_middle(lower)
	lower.position = upper.position + Vector2((upper.size.x - lower.size.x) * 0.5 + widths_aside * (lower.size.x + 8.0), upper.size.y + 8.0)

func practice_words() -> String:
	return "Go on with the cooling practice" if WfCoolingExercise.waits() else "Practice: a blade stops cooling"

static func _hull(node: Node) -> AABB:
	var whole := AABB()
	for part: VisualInstance3D in node.find_children("*", "VisualInstance3D", true, false):
		if part.is_visible_in_tree() and part is GeometryInstance3D:
			var box := part.global_transform * part.get_aabb()
			whole = whole.merge(box) if whole.has_volume() else box
	return whole

func welcome() -> String:
	if WfFirstShift.under_way() and voyage.phase in WfVoyage.STANDING:
		return "The last part of your first shift: take the ship out. Choose where to go, and tugs pull it clear of its berth."
	if thumbs != null and thumbs.short():
		return ""
	if voyage.phase == "MOORED":
		return "The ship is moored at the Luna Yard, above the Moon."
	if voyage.target == "":
		return "You are at the helm. The ship is at %s." % voyage.target_name()
	return "You are at the helm. The ship is on its way to %s." % voyage.target_name()

static func _key(id: String) -> String:
	return "[" + WfInput.label(id) + "]"

# ------------------------------------------------------------------------------------------------------------------------------- each frame

func refresh(dt: float, eye: Vector3) -> void:
	if preview != null:
		preview.advance(dt)
		_helm.solar.override_sample = preview.sample()
	elif voyage.waiting():
		_helm.solar.override_sample = _still_beside_the_world()
	elif _watch().from_the_yard():
		_helm.solar.override_sample = _seen_from_the_yard()
	visible = preview == null and not table.visible
	_helm.solar.names.marks = [] if _watch().place == "lookout" else _marks()
	if preview == null:
		_helm.solar.names.hull = AABB(_ship_box.position * _watch().ship_scale, _ship_box.size * _watch().ship_scale)
	_place_yard(eye)
	_place_first_button()
	thumbs.refresh()
	stages.refresh()
	_asked_left_s -= dt
	if _waited_for != "" and not voyage.waiting():
		_way_is_open()
	if voyage.phase != _phase:
		_phase_changed(_phase)
		_phase = voyage.phase
	if WfFirstShift.under_way() and _helm.practice == null and voyage.phase in WfVoyage.UNDER_WAY + ["HAND"]:
		_end_the_first_shift()
	if arrival.visible:
		if voyage.phase != "PORT" or _helm.practice != null or _helm.view_clear or preview != null or menu_open() or _watch().watching():
			_close_the_arrival()
		else:
			var picture := _helm.get_viewport().get_visible_rect().size
			arrival.place(picture)
			if WfInput.compact() and not _helm.held_upright():
				arrival.position.y = picture.y - float(WfInput.touch.safe[3]) - WfHelmExercise.CARD_EDGE_PX - arrival.size.y
	if shift_over.visible:
		_shift_over_left_s -= dt
		if _shift_over_left_s <= 0.0 or _helm.view_clear or _helm.practice != null:
			_put_the_card_away()
		shift_over.place(_helm.get_viewport().get_visible_rect().size)
		if WfInput.compact() and _helm.held_upright():
			shift_over.position.y = _helm.hud.position.y

func _end_the_first_shift() -> void:
	WfFirstShift.end()
	var minutes := WfFirstShift.minutes()
	shift_over.show_words("First shift complete", "The ship flies free, %s after you came aboard. It is yours now: set any course, watch from the lookout or the Yard, or go back inside." % [
		"%d minutes" % minutes if minutes > 1 else "a minute"], "" if WfInput.compact() else "   ".join([_does("helm.go", "New course"), _does("helm.view", "Watch from"), _does("helm.inside", "Inside")]), "", [])
	_shift_over_left_s = SHIFT_OVER_SHOWN_S
	_helm.message_t = 0.0
	_helm._layout()

## The moment the way ends: what was reached, how, and what can be done from here.
func _tell_the_arrival() -> void:
	arrival.show_words(voyage.target_name(), _arrival_words(), "" if WfInput.compact() else "   ".join([_does("helm.outside", "Go outside"), _does("helm.go", "Fly somewhere else")]), "", [])
	_helm.message_t = 0.0
	_helm._layout()

func _arrival_words() -> String:
	var flown := voyage.flown()
	if flown.is_empty():
		return "You reached %s." % voyage.target_name()
	var reached := "You reached %s in %s." % [voyage.target_name(), WfVoyage.days_text(flown["days"])]
	if voyage.destinations[voyage.port]["region"] == "Kuiper Belt":
		reached += " The Oort Cloud lies far beyond."
	return reached + (" You pushed, turned the ship round and braked." if flown["turned"] and not flown["by_hand"] else "")

func arrival_actions() -> Array:
	return [["helm.outside", "Go outside", "primary"], ["helm.go", "Fly somewhere else", "nav"], ["helm.home", "Fly home", "special"]]

func fly_home() -> void:
	_close_the_arrival()
	_set_course("LUNA_YARD")

func _close_the_arrival() -> void:
	arrival.visible = false
	_helm._layout()

func _put_the_card_away() -> void:
	shift_over.visible = false
	_helm._layout()

func _place_yard(eye: Vector3) -> void:
	yard.tugs().visible = voyage.under_tow()
	var pose := yard_pose()
	yard.visible = pose["far_m"] < YARD_SEEN_WITHIN_M or _watch().from_the_yard()
	if _watch().from_the_yard():
		yard.place(eye - pose["turned"] * _watch()._post(), pose["turned"], eye)
	elif yard.visible:
		yard.place(pose["berth"], pose["turned"], eye)

## The Yard in the ship's scene: the way to its berth, its attitude and how far off it is.
func yard_pose() -> Dictionary:
	var way := voyage.rel_yard(voyage.sample())
	var to_scene: Basis = _helm.solar.ship_axes(voyage.bow())
	return {"berth": to_scene * Vector3(way[0], way[1], way[2]), "turned": to_scene * WfSolarView.ship_axes(voyage._yard_y).inverse(), "far_m": WfVoyage._length3(way[0], way[1], way[2])}

func _watch() -> WfDepartureWatch:
	return _helm.watch

func _seen_from_the_yard() -> Dictionary:
	var smp := voyage.sample()
	var here := voyage.yard_state(float(smp["t"]))
	return {"t": smp["t"], "r": [here[0], here[1], here[2]], "bow": voyage.bow(float(smp["t"]))}

func _phase_changed(before: String) -> void:
	_helm.view.phase_changed()
	if _helm.practice != null:
		return
	if _watch().place == "drone" and not _watch().drone_may_fly():
		_watch_from(WfDepartureWatch.FOLLOW)
	var text := ""
	match voyage.phase:
		"PORT":
			_helm.view.ease_by_hand()
			_helm.aim_at_goal()
			if voyage.port == "LUNA_YARD":
				text = "Back at the Moon on %s." % voyage.date_text() if WfInput.compact() else "Back at the Moon on %s. Press %s and tugs bring the ship to its berth and fill the tanks." % [voyage.date_text(), _key("helm.berth")]
		"LOST":
			text = "The ship hit %s." % voyage.tracks.catalogue.bodies.get(voyage.hit, {"name": "the Sun"})["name"]
			if not WfInput.compact():
				text += " Press %s to go back to where you last stopped." % _key("helm.back")
		"CLEAR":
			if before == "BRAKE":
				text = "The ship missed its arrival and tries again."
	if voyage.phase == "PORT" and voyage.port != "LUNA_YARD" and preview == null:
		if _watch().watching():
			_watch_from(WfDepartureWatch.FOLLOW)
		_tell_the_arrival()
		return
	var done_with_the_last := stages.wanted() and voyage.phase != "TOW"
	if (text != "" or done_with_the_last) and preview == null:
		_helm.say(text, ARRIVAL_SHOWN_S if voyage.phase in ["PORT", "LOST"] else _helm.MESSAGE_SHOWN_S)

func _marks() -> Array:
	var out := []
	var id: String = preview.id if preview != null else voyage.target if voyage.target != "" else voyage.port
	var smp: Dictionary = preview.sample() if preview != null else _seen_from_the_yard() if _watch().from_the_yard() else voyage.sample()
	var names_a_place := preview == null or not preview.is_point()
	if names_a_place and id != "" and (id != "LUNA_YARD" or voyage.phase != "MOORED"):
		out.append(_mark(id, smp))
	if preview == null and _watch().from_the_yard():
		if yard_pose()["far_m"] > yard.reach_m and _watch().hidden_by == "":
			out.append({"id": "SHIP", "text": "Wayfarer  %s" % WfFlightModel.dist_text(yard_pose()["far_m"]), "dir": -(_helm.cam.position as Vector3).normalized(), "radius_px": _ship_radius_px()})
	elif preview == null and voyage.phase != "MOORED":
		if voyage.under_tow():
			out.append({"id": "TUGS", "text": "Tugs", "dir": (yard.tugs_middle() - _helm.cam.position).normalized(), "radius_px": 0.0})
		if thumbs.steering():
			out.append({"id": "BOW", "text": "Bow", "dir": Vector3.RIGHT, "radius_px": 0.0})
		var way := voyage.rel_yard(smp)
		var far := WfVoyage._length3(way[0], way[1], way[2])
		if far > yard.reach_m and far < YARD_NAMED_WITHIN_M:
			out.append({"id": "YARD", "text": "Luna Yard  %s" % WfFlightModel.dist_text(far), "dir": _direction(way), "radius_px": 0.0 if far > YARD_SEEN_WITHIN_M / 10.0 else 20.0})
	return out

func _ship_radius_px() -> float:
	var seen_rad := atan(0.5 * _ship_box.size.x * _watch().ship_scale / _helm.cam.position.length())
	return seen_rad / deg_to_rad(_helm.cam.fov) * _helm.get_viewport().get_visible_rect().size.y

func _mark(id: String, smp: Dictionary) -> Dictionary:
	var d: Dictionary = voyage.destinations[id]
	var body := WfVoyage.body_shown(d["body"]) if d["kind"] != "POINT" else ""
	var there := voyage.body_place(body, float(smp["t"])) if body != "" else voyage.destination_place(id, float(smp["t"]))
	var way := [there[0] - float(smp["r"][0]), there[1] - float(smp["r"][1]), there[2] - float(smp["r"][2])]
	return {"id": body, "dir": _direction(way), "text": "%s  %s" % ["The Moon" if body == "MOON" else str(d["name"]),
		WfFlightModel.dist_text(WfVoyage._length3(way[0], way[1], way[2]))]}

func _direction(way: Array) -> Vector3:
	var unit := WfCelestialStates._unit(PackedFloat64Array(way))
	return _helm.solar.ecliptic_to_godot() * Vector3(unit[0], unit[1], unit[2])

## Where the camera should look: the goal, or the place the ship is at.
func goal_direction() -> Vector3:
	var id := voyage.target if voyage.target != "" else voyage.port
	if id == "":
		return -_direction(voyage.sample()["r"])
	return _mark(id, voyage.sample())["dir"]

## What the ship's small picture measures the bow against: the goal under way, else a world that happens to stand before it.
func name_the_goal(heading: WfHeading) -> void:
	if voyage.target != "" and voyage.phase not in WfVoyage.STANDING:
		heading.goal_is_the_course = true
		heading.goal_name = voyage.target_name()
		heading.to_goal = _helm.solar.ecliptic_to_godot().inverse() * goal_direction()
		return
	var from: Array = voyage.sample()["r"]
	for id in WfVoyageMap.NAMED:
		var there := voyage.body_place(id, voyage.met)
		var toward := Vector3((there[0] - float(from[0])) / WfFlightMap.AU, (there[1] - float(from[1])) / WfFlightMap.AU, (there[2] - float(from[2])) / WfFlightMap.AU).normalized()
		if rad_to_deg(heading.bow.angle_to(toward)) < WfHeading.AT_THE_GOAL_DEG and (heading.goal_name == "" or heading.bow.angle_to(toward) < heading.off_goal_rad()):
			heading.goal_name = WfVoyageMap.NAMED[id]
			heading.to_goal = toward

# -------------------------------------------------------------------------------------------------------------------------------- commands

## Carries out a helm action of the voyage; false when it is not one.
func act(id: String) -> bool:
	if desk.visible and id not in ["helm.go", "helm.table"] or table.visible and id != "helm.table":
		return true
	if id != "" and shift_over.visible:
		_put_the_card_away()
	match id:
		"helm.go":
			if desk.visible:
				desk.close()
			else:
				_end_preview()
				_stop_waiting()
				desk.open()
		"helm.table":
			if table.visible:
				leave_the_table()
			else:
				_stand_at_the_table()
		"helm.preview":
			if preview != null:
				_end_preview()
				_helm.say("" if WfInput.compact() else "Back at the ship. Nothing moved while you looked ahead.")
			else:
				look_ahead(voyage.target if voyage.target != "" else desk.chosen if desk.chosen != "" else "MARS")
		"helm.view": _next_view()
		"helm.skip": _skip()
		"helm.pause": _command("pause")
		"helm.practice": _helm.begin_practice()
		"helm.guide":
			_command("guide")
			if WfInput.compact() and voyage.phase != "HAND":
				_helm.view.film()
		"helm.berth": _command("berth")
		"helm.back":
			if voyage.phase == "LOST" or _sure(id, "The ship goes back to where it last stopped, and this trip is lost."):
				_command("back")
		"helm.throttle_up": _throttle(WfHelmThumbs.ENGINE_STEP if WfInput.compact() else 0.1)
		"helm.throttle_down": _throttle(-WfHelmThumbs.ENGINE_STEP if WfInput.compact() else -0.1)
		"helm.yaw_left": _command("yaw", 1.0)
		"helm.yaw_right": _command("yaw", -1.0)
		"helm.pitch_up": _command("pitch", 1.0)
		"helm.pitch_down": _command("pitch", -1.0)
		"helm.warp_up": _command("warp", voyage.warp_i + 1)
		"helm.warp_down": _command("warp", voyage.warp_i - 1)
		"helm.reset":
			if voyage.phase != "MOORED" and not _sure(id, "This voyage ends and the ship starts again at the Luna Yard."):
				return true
			_end_preview()
			voyage.reset()
			if not _watch().watching():
				_helm.view.film()
				_helm.view.cut()
			_helm.say("New voyage: the ship is back at its berth in the Luna Yard on %s." % voyage.date_text())
		"helm.map" when WfInput.compact(): thumbs.show_details()
		"helm.test": _helm.say("The distance test runs only in the project's own flight check.")
		"helm.camera":
			if _watch().watching():
				if not _watch().next_telescope():
					_watch_from(WfDepartureWatch.FOLLOW)
				return true
			if preview == null:
				return false
			preview.nearer_or_farther()
		"helm.outside", "helm.inside":
			_end_preview()
			return false
		_: return false
	return true

func _next_view() -> void:
	if preview != null:
		_end_preview()
	_watch().next_place()
	_helm.view.cut()
	if WfInput.compact():
		_helm.say(thumbs.place_words(), VIEW_NAMED_S)
	else:
		_helm.say(_watch().welcome())

func watch_from_the_flight() -> void:
	if _watch().watching():
		_watch_from(WfDepartureWatch.FOLLOW)

## Where the one button that moves the visit on stands: [x, y, width, height], or [] when none does.
func next_button() -> Array:
	if WfInput.compact() and not menu_open():
		for shown in WfInput.touch.buttons:
			if shown["id"] == "helm.onward" and voyage.phase in WfVoyage.STANDING:
				var at: Rect2 = WfInput.touch._rect(shown)
				return [at.position.x, at.position.y, at.size.x, at.size.y]
		return []
	var button: Button = desk._go if desk.visible else table.keep if table.visible else first
	var area := button.get_global_rect()
	return [area.position.x, area.position.y, area.size.x, area.size.y] if button.is_visible_in_tree() and not button.disabled else []

func camera_button() -> String:
	return _watch().camera_button()

func _watch_from(place: String) -> void:
	_watch().go_to(place)
	_helm.view.film()
	_helm.view.cut()

func _skip() -> void:
	if not voyage.phase in WfVoyage.LEAVING:
		_helm.say("There is nothing to skip now. %s and %s set how fast time runs." % [_key("helm.warp_up"), _key("helm.warp_down")])
		return
	_command("skip")
	_helm.view.cut()

## Whether the visitor asked for the same thing twice; the first time it says what would be lost.
func _sure(id: String, what_happens: String) -> bool:
	if _asked == id and _asked_left_s > 0.0:
		_asked = ""
		return true
	_asked = id
	_asked_left_s = SURE_WITHIN_S
	_helm.say("Are you sure? %s%s" % [what_happens, "" if WfInput.compact() else " Press %s again to do it." % _key(id)], SURE_WITHIN_S)
	return false

func asked_to_be_sure() -> String:
	return _asked if _asked_left_s > 0.0 else ""

func keep_the_voyage() -> void:
	_asked = ""
	_helm.say("")

func _throttle(change: float) -> void:
	if voyage.phase == "MOORED":
		_helm.say("Choose where to go first: press %s. The engine may light once the tugs have taken the ship clear of the Yard." % _key("helm.go"))
		return
	_command("throttle", (voyage.throttle if voyage.phase == "HAND" else voyage.last_thrust) + change)

## The clock runs fast to the day the way opens; the sky stands beside the ship as it was, so the world does not whirl.
func _wait_for_the_way(id: String, days: int) -> void:
	desk.close()
	_waited_for = id
	if voyage.planned != id:
		voyage.planned = ""
	_still_away = []
	var line := voyage.command_helm("wait", days)
	_helm.say(thumbs.news_in("wait", line) if thumbs.short() else line)

func _stop_waiting() -> void:
	if voyage.waiting():
		_waited_for = ""
		voyage.command_helm("warp", 0)
		_helm.solar.override_sample = {}

## The day was reckoned with today's flight time; when that day comes the way may need a few more.
func _way_is_open() -> void:
	var still_days := int(voyage.estimate(_waited_for).get("opens_in_days", 0))
	if still_days > 0 and voyage.phase in WfVoyage.STANDING and voyage.warp_i == 0 and not voyage.paused:
		voyage.command_helm("wait", still_days)
		return
	desk.chosen = _waited_for
	_waited_for = ""
	_helm.solar.override_sample = {}
	if voyage.phase in WfVoyage.STANDING and voyage.warp_i == 0 and not voyage.paused and is_inside_tree():
		desk.open()

func _still_beside_the_world() -> Dictionary:
	var day := floorf(voyage.met / WfVoyage.DAY_S) * WfVoyage.DAY_S
	if _still_away.is_empty():
		var here: Array = voyage.sample()["r"]
		var world := voyage.body_place(voyage._neighbour_id(), voyage.met)
		_still_away = [here[0] - world[0], here[1] - world[1], here[2] - world[2]]
	var now := voyage.body_place(voyage._neighbour_id(), day)
	return {"t": day, "r": [now[0] + _still_away[0], now[1] + _still_away[1], now[2] + _still_away[2]], "bow": Array(voyage.bow())}

func _command(what: String, value = null) -> void:
	if preview != null:
		_helm.say("You are looking ahead. Press %s to return to the ship first." % _key("helm.preview"))
		return
	if voyage.paused and what == "warp":
		voyage.command_helm("pause")
	var was_warping: bool = voyage.warp_i > 0
	var line := voyage.command_helm(what, value)
	if what in ["throttle", "yaw", "pitch"] and voyage.phase == "HAND" and was_warping:
		voyage.warp_i = 0
	if what in ["back", "berth"]:
		_phase = voyage.phase
		_helm.solar.refresh()
		_helm.aim_at_goal()
		_helm.view.cut()
	if thumbs.short() or what == "warp" and stages.visible:
		line = thumbs.news_in(what, line)
	if line != "":
		_helm.say(line)

func _set_course(id: String) -> void:
	var line := voyage.command_helm("go", id)
	if thumbs.short():
		line = thumbs.news_in("go", line)
	if WfFirstShift.under_way() and voyage.phase == "TOW":
		line += " Watch, or pull the time slider to let it go faster."
	desk.close()
	_helm.say(line)

func look_ahead(id: String) -> void:
	desk.close()
	_watch().go_to(WfDepartureWatch.FOLLOW)
	_filmed_before_preview = _helm.view.filming
	preview = WfVoyagePreview.new(voyage, id)
	WfSession.flight_held = true
	_helm.show_ship(false)
	_helm.solar.names.hull = AABB()
	_helm.look_at_bow()
	_helm.say("")

func _end_preview() -> void:
	if preview == null:
		return
	preview = null
	WfSession.flight_held = false
	_helm.show_ship(true)
	_helm.solar.names.hull = _ship_box
	_helm.solar.override_sample = {}
	_helm.solar.refresh()
	_helm.aim_at_goal()
	if _filmed_before_preview:
		_helm.view.film()
	_helm.view.cut()

# ------------------------------------------------------------------------------------------------------------------------------ chart table

func _set_up_the_table() -> void:
	table = WfChartTable.new().setup(voyage)
	table.see = _seen_through_the_eye
	table.course_kept.connect(_take_the_course_along)
	table.closed.connect(leave_the_table)
	_helm.layer.add_child(table)

func _offer_the_table() -> void:
	to_the_table.custom_minimum_size = practice.custom_minimum_size
	to_the_table.focus_mode = Control.FOCUS_NONE
	to_the_table.text = "Chart table: weigh a course"
	to_the_table.add_theme_font_size_override("font_size", 15)
	WfVoyageDesk._dress(to_the_table, WfVoyageDesk.PLAIN)
	to_the_table.icon = WfMenuIcons.picture("map")
	to_the_table.add_theme_constant_override("icon_max_width", 18)
	to_the_table.add_theme_constant_override("h_separation", 6)
	to_the_table.pressed.connect(act.bind("helm.table"))
	_helm.texts.add_child(to_the_table)

func menu_open() -> bool:
	return desk.visible or table.visible

func _stand_at_the_table() -> void:
	desk.close()
	_end_preview()
	_stop_waiting()
	_helm.show_ship(false)
	table.open()

func leave_the_table() -> void:
	if table.visible:
		table.close()
		_helm.show_ship(true)

func _take_the_course_along(id: String) -> void:
	leave_the_table()
	var there: String = voyage.destinations[id]["name"]
	_helm.say("Your course to %s waits here." % there if voyage.phase in WfVoyage.STANDING else "Your course to %s waits under %s." % [there, "New course" if WfInput.compact() else _key("helm.go")])

## The next part of the flight, or the way to a new one.
func go_on() -> void:
	if voyage.phase in WfVoyage.STANDING:
		_next_thing()
		return
	var leaves := voyage.phase in WfVoyage.LEAVING
	_command("onward")
	if leaves:
		_helm.view.cut()

## The one button at the helm: it flies the course that waits, or opens the chart when none does or its way is shut today.
func _next_thing() -> void:
	if voyage.planned != "" and voyage.estimate(voyage.planned)["ok"]:
		_set_course(voyage.planned)
	else:
		act("helm.go")

## The EYE looks along the bow: on a course under way that is where the ship points now, else where it will point once it has turned.
func _seen_through_the_eye(id: String) -> Dictionary:
	var mark := _mark(id, voyage.sample())
	var on_this_course: bool = id == voyage.target and voyage.phase in WfVoyage.UNDER_WAY
	return {"from": _helm.cam.position, "toward": Vector3.RIGHT if on_this_course else mark["dir"], "marked": not on_this_course and id != voyage.port,
		"text": "The EYE, looking back while the ship brakes" if on_this_course and voyage.phase == "BRAKE" else "The EYE, ahead now" if on_this_course else "The EYE toward %s" % mark["text"]}

# -------------------------------------------------------------------------------------------------------------------------------- readings

static func _tonnes(mass_kg: float) -> String:
	return WfFlightModel._num(roundf(mass_kg / TONNE_KG))

func readings(warp_note: String) -> String:
	if thumbs.short():
		return thumbs.status()
	if preview != null:
		return _preview_text()
	if _watch().watching():
		return _watch().readings(_clock_text(warp_note))
	var lines := ["%s · T+%s" % [voyage.date_text(), WfFlightModel.met_text(voyage.met)]]
	if not stages.visible:
		lines = [voyage.phase_name()] + lines + [_clock_text(warp_note)]
	if voyage.target != "":
		var days := voyage.days_left()
		lines.append("%s %s%s" % [voyage.target_name(), WfFlightModel.dist_text(voyage.target_distance_m()), " · arrives in %s" % _time_left(days) if days == days else ""])
	if voyage.phase == "MOORED":
		lines.append("Main engine locked at the Yard")
	lines.append("Engine %s · speed %s km/s round the Sun" % ["%d %%" % roundi(voyage.last_thrust * 100.0) if voyage.thrusting() else "off",
		"%.1f" % (WfVoyage._length3(voyage.sample()["v"][0], voyage.sample()["v"][1], voyage.sample()["v"][2]) / 1000.0)])
	lines.append("Propellant %s t of %s t" % [_tonnes(voyage.propellant_left_kg()), _tonnes(float(voyage.sc["ship"]["m0_kg"]) - voyage.m_dry)])
	lines.append_array(_sky_notes())
	return "\n".join(lines)

func _clock_text(warp_note: String) -> String:
	if voyage.paused:
		return "Time stands still (paused)"
	if voyage.waiting():
		return "Waiting: %s until the way opens%s" % [WfVoyage.days_text((voyage.wait_until_t - voyage.met) / WfVoyage.DAY_S), warp_note]
	var line := "Time warp %s×" % WfFlightModel._num(WfVoyage.one_digit(voyage.warp()))
	return line + (", slowed so you can watch" if voyage.shows_a_scene() else "") + warp_note

static func _time_left(days: float) -> String:
	return "%.1f hours" % (days * 24.0) if days < 2.0 else WfVoyage.days_text(days)

func _sky_notes() -> Array:
	var dots: String = _helm.solar.names.dots_text()
	return [dots] if dots != "" else []

func preview_name() -> String:
	return voyage.destinations[preview.id]["name"]

func preview_when() -> String:
	return "%s away" % WfFlightModel.dist_text(preview.distance_m()) if preview.is_point() else "in %s, from %s away" % [WfVoyage.days_text(preview.days_ahead()), WfFlightModel.dist_text(preview.distance_m())]

func _preview_text() -> String:
	var d: Dictionary = voyage.destinations[preview.id]
	var lines := ["LOOK AHEAD · the ship has not moved", "%s in %s, from %s away%s" % [d["name"], WfVoyage.days_text(preview.days_ahead()), WfFlightModel.dist_text(preview.distance_m()), preview.view_name()]]
	if d["kind"] == "POINT":
		lines[1] = "The Solar System from %s: the %s is inferred, nobody has seen it" % [WfFlightModel.dist_text(preview.distance_m()), d["region"]]
	if d.has("region_note"):
		lines.append(voyage.distance_felt(preview.from_home_m()))
	return "\n".join(lines + _sky_notes())

func touch_state() -> Dictionary:
	return thumbs.touch_state()

## The keys that make sense now, on one line; the codex lists them all.
func keys_text() -> String:
	var time := "%s %s time faster / slower" % [_key("helm.warp_up"), _key("helm.warp_down")]
	var steer := "%s %s throttle · %s %s steer" % [_key("helm.throttle_up"), _key("helm.throttle_down"), _key("helm.yaw_left"), _key("helm.yaw_right")]
	var watching := _does("helm.view", "watch from")
	var skip := _does("helm.skip", "skip")
	var camera := _does("helm.camera", "telescope" if _watch().from_the_yard() else "camera")
	var parts := []
	if preview != null:
		return " · ".join([_does("helm.preview", "back to the ship"), _does("helm.camera", "nearer / farther"), _does("helm.go", "where to go")])
	if _helm.practice != null:
		return " · ".join([_does("helm.practice", "end the practice"), _does("helm.reset", "start again"), _does("helm.pause", "pause"), _does("helm.camera", "camera")])
	match voyage.phase:
		"MOORED": parts = [_does("helm.go", "where to go"), _does("helm.table", "chart table"), time, _does("helm.practice", "practice"), watching, camera, _does("helm.inside", "inside")]
		"PORT": parts = [_does("helm.berth", "to the berth") if voyage.port == "LUNA_YARD" else _does("helm.go", "where to go next"), _does("helm.table", "chart table"), time, watching, camera, _does("helm.outside", "outside"), _does("helm.inside", "inside")]
		"TOW": parts = [skip, time, watching, camera, _does("helm.pause", "pause"), _does("helm.inside", "inside")]
		"HAND": parts = [steer, _does("helm.guide", "autopilot"), time]
		"LOST": parts = [_does("helm.back", "back to the last stop")]
		_: parts = ([skip] if voyage.phase in WfVoyage.LEAVING else []) + [time, _does("helm.pause", "pause"), watching, camera, steer]
	return " · ".join(parts + [_does("ui.codex", "all keys")])

static func _does(id: String, what: String) -> String:
	return "%s %s" % [_key(id), what]
