class_name WfHelmThumbs
extends RefCounted
## The helm under two thumbs: the buttons that do something in this phase of the flight, the bow under the left thumb, two fingers for the
## distance of the view, and the flight in a few words. Presentation and commands only; every command goes through the voyage as a key's does.

const FULL_DEFLECTION := 0.6
const PRECISE_WARP_I := 1
const SWIFT_WARP_I := 2
const BOW_STEP_DEG := 1.19               # just under two seconds of the ship's own turn rate, so its clock counts two
const NEXT_STEP_BEFORE_THE_END_S := 1.0
const DEAD_AHEAD_DEG := 3.0
const BEHIND_THE_SHIP := Vector2(PI, 0.3)
const BEHIND_THE_SHIP_UPRIGHT := Vector2(PI, 0.2)     # the bow mark stays below the words
const NEAREST_VIEW_M := 300.0
const FARTHEST_VIEW_M := 3200.0
const ENGINE_STEP := 0.25
const STATUS_WIDEST_SHARE := 0.42
const STATUS_LEAST_PX := 44.0
const CHEVRON_PX := 16.0
const CHEVRON_ROOM_PX := 24.0

var details := false
var readings_button := Button.new()
var _of: WfVoyageHelm
var _helm: Node3D
var _turning := false
var _fingers_apart_px := 0.0

func _init(voyage_helm: WfVoyageHelm, helm: Node3D) -> void:
	_of = voyage_helm
	_helm = helm
	readings_button.focus_mode = Control.FOCUS_NONE
	readings_button.accessibility_name = "All readings"
	for look in ["normal", "hover", "pressed", "focus"]:
		readings_button.add_theme_stylebox_override(look, StyleBoxEmpty.new())
	readings_button.draw.connect(_draw_the_chevron)
	readings_button.pressed.connect(show_details)
	helm.texts.add_child(readings_button)

func _voyage() -> WfVoyage:
	return _of.voyage

func _phase() -> String:
	return _voyage().phase

func _own_flight_shown() -> bool:
	return _helm.practice == null and _of.preview == null and not _of.menu_open()

func steering() -> bool:
	return _phase() == "HAND" and _own_flight_shown() and not _helm.view_clear

# ------------------------------------------------------------------------------------------------------------------------------ each frame

func refresh() -> void:
	_turn_the_bow()

func take_the_controls() -> void:
	var voyage := _voyage()
	voyage.paused = false
	voyage.command_helm("steer", Vector2.ZERO)
	voyage.warp_i = 0
	_of.watch_from_the_flight()
	_helm.view.keep_with_visitor()
	_helm.view.ease_by_hand()
	var behind := BEHIND_THE_SHIP_UPRIGHT if _helm.held_upright() else BEHIND_THE_SHIP
	_helm.yaw = behind.x
	_helm.pitch = behind.y
	_helm._stand(1 if _helm.held_upright() else 0)

## The ship keeps its own slow turn rate; its clock runs faster while the thumb pushes, and at normal speed once it lets go.
func _turn_the_bow() -> void:
	var stick: Vector2 = WfInput.touch.stick if steering() else Vector2.ZERO
	var voyage := _voyage()
	if stick == Vector2.ZERO:
		if _turning:
			_turning = false
			voyage.warp_i = 0
		return
	_turning = true
	voyage.paused = false
	voyage.warp_i = SWIFT_WARP_I if stick.length() > FULL_DEFLECTION else PRECISE_WARP_I
	if voyage.turn_t1 - voyage.met < NEXT_STEP_BEFORE_THE_END_S:
		voyage.command_helm("steer", -stick.normalized() * BOW_STEP_DEG)

## True while two fingers lie on the view: they set its distance and do not turn it.
func two_fingers_set_the_distance() -> bool:
	var fingers: Array = WfInput.touch.claims.values().filter(func(claim): return claim["kind"] == "look")
	if fingers.size() != 2 or _helm.watch.watching() or not _own_flight_shown():
		_fingers_apart_px = 0.0
		return false
	var apart_px := maxf((fingers[0]["at"] as Vector2).distance_to(fingers[1]["at"]), 1.0)
	if _fingers_apart_px > 0.0 and apart_px != _fingers_apart_px:
		_helm.take_the_view()
		_helm.stand_at(clampf(_helm.wanted_distance_m() * _fingers_apart_px / apart_px, NEAREST_VIEW_M, FARTHEST_VIEW_M))
	_fingers_apart_px = apart_px
	return true

# --------------------------------------------------------------------------------------------------------------------------------- buttons

const NEXT_STEP := {"TOW": "Leave the yard", "TURN": "Light the engine", "BURN": "Turn round", "COAST": "Turn round", "FLIP": "Brake", "BRAKE": "Arrive"}

func touch_state() -> Dictionary:
	if _of.desk.visible:
		return {"move": "", "look": false, "actions": [], "close": ["helm.go", "Close"], "panels": [_of.desk]}
	if _of.table.visible:
		return {"move": "", "look": false, "actions": [], "close": ["helm.table", "Close"], "panels": [_of.table]}
	var panels := [_helm.hud, _helm.corner_map, _helm.note, _of.practice, readings_button, _of.stages] + ([_of.shift_over, _of.arrival].filter(func(card): return card.visible))
	var state := {"move": "", "look": true, "actions": [], "panels": panels,
		"local": {"helm.steer": take_the_controls, "helm.keep": _of.keep_the_voyage, "helm.onward": _of.go_on, "helm.home": _of.fly_home}}
	if _of.preview != null:
		state["actions"] = [["helm.go", "Go there", "primary"], ["helm.camera", "Distance", "game"]]
		state["close"] = ["helm.preview", "Close"]
		return state
	if _of.asked_to_be_sure() != "":
		state["actions"] = [[_of.asked_to_be_sure(), "Yes, do it", "primary"], ["helm.keep", "No, stay", "nav"]]
		return state
	state["actions"] = _of.arrival_actions() if _of.arrival.visible else _actions()
	state["menu"] = _menu().filter(func(line): return state["actions"].all(func(shown): return shown[0] != line[0]))
	if _voyage().phase == "HAND":
		state["time"] = _clock_buttons()
	if _voyage().phase in ["CLEAR", "BURN", "COAST", "FLIP", "BRAKE"]:
		state["left"] = [["helm.steer", "Steer"]]
	if steering():
		state.merge({"move": "2d", "stick_hint": "turn the bow", "help": ["Left thumb: turns the ship's bow. Let go and it holds its course."]}, true)
	return state

func _clock_buttons() -> Array:
	var voyage := _voyage()
	return [["helm.warp_down", "Slower", voyage.warp_i > 0 and not _turning], ["helm.pause", "Go on" if voyage.paused else "Pause", true],
		["helm.warp_up", "Faster", voyage.warp_i < voyage.warps().size() - 1]]

func _actions() -> Array:
	var voyage := _voyage()
	if voyage.phase == "LOST":
		return [["helm.back", "Go back", "primary"]]
	if voyage.waiting():
		return [["helm.go", "Stop waiting", "primary"]]
	var second := [["helm.view", "View", "nav"]] + ([["helm.camera", _of.camera_button(), "special"]] if _helm.watch.from_the_yard() else [])
	if voyage.phase in WfVoyage.STANDING:
		return [["helm.onward", next_step(), "primary"]] + ([["helm.berth", "To berth", "nav"]] if voyage.phase == "PORT" and voyage.port == "LUNA_YARD" else second)
	if voyage.phase == "HAND":
		return _actions_by_hand() + second
	return [["helm.onward", next_step(), "primary"]] + second

func next_step() -> String:
	var voyage := _voyage()
	if voyage.phase in WfVoyage.STANDING:
		return "Fly to %s" % voyage.destinations[voyage.planned]["name"] if voyage.planned != "" else "Choose where to go"
	return "Turn to %s" % voyage.target_name() if voyage.phase == "CLEAR" else NEXT_STEP[voyage.phase]

func _actions_by_hand() -> Array:
	var voyage := _voyage()
	return [["helm.guide", "Autopilot", "primary"] if voyage.target != "" else ["helm.go", "Choose where to go", "primary"],
		["helm.throttle_up", "Engine +", "special"], ["helm.throttle_down", "Engine −", "special"]]

func _menu() -> Array:
	var voyage := _voyage()
	var standing: bool = voyage.phase in WfVoyage.STANDING
	var menu := [["helm.table", "Star map"]] + ([["helm.outside", "Outside"]] if WfSession.eva_hold() == "" and not _turning else []) + [["helm.inside", "Inside"],
		["helm.go", "Choose where to go" if standing else "Fly somewhere else"], ["helm.preview", "Look ahead"], ["helm.view", "Watch from another place"],
		["helm.camera", "Camera"], ["helm.ship_map", "Ship map"], ["helm.map", "%s: %s" % ["Readings" if WfInput.compact() else "Flight map", "on" if map_shown() else "off"]], ["helm.clear", "Clear view"]]
	if WfCoolingExercise.available():
		menu.append(["helm.practice", _of.practice_words()])
	if voyage.phase != "LOST" and not voyage.last_port.is_empty() and not standing:
		menu.append(["helm.back", "Back to last stop"])
	if voyage.phase != "MOORED":
		menu.append(["helm.reset", "New voyage"])
	return menu

func map_shown() -> bool:
	return details if WfInput.compact() else _helm.map.visible

func show_details() -> void:
	details = not details
	_helm._layout()

# ----------------------------------------------------------------------------------------------------------------------- the flight in few words

func short() -> bool:
	return WfInput.compact() and not details and _helm.practice == null

func status() -> String:
	if _of.preview != null:
		return "Looking ahead to %s\n%s" % [_of.preview_name(), _of.preview_when()]
	if _helm.watch.watching():
		return _phase_words()
	return "\n".join(["" if _of.stages.visible and not _voyage().paused else _phase_words(), _second_line()].filter(func(line): return line != ""))

## What a command's answer says that the words at the top do not say already.
func news_in(what: String, answer: String) -> String:
	if what == "warp" and answer.begins_with("Time warp"):
		return answer.substr(answer.find(". ") + 2) if ". " in answer else ""
	if what in ["go", "guide"] and answer.begins_with("Course set"):
		return answer.get_slice(". ", 0).trim_suffix(".") + "." if _phase() == "TOW" else ""
	if ["You have the controls", "On to the next part", "Waiting "].any(func(start): return answer.begins_with(start)):
		return ""
	return answer

func place_words() -> String:
	var name: String = WfDepartureWatch.NAMES[_helm.watch.place].to_lower().replace("luna yard", "Luna Yard")
	return name.left(1).to_upper() + name.substr(1)

func _phase_words() -> String:
	var there := _voyage().target_name()
	match _phase():
		"MOORED": return "At the Luna Yard" if not _voyage().waiting() else "Waiting for the way to open"
		"TOW": return "Tugs pull the ship out"
		"CLEAR": return "Drifting clear of the Yard" if _voyage().last_port.get("texts", {}).get("phase", "") == "MOORED" else "Waiting for a clear course"
		"TURN": return "Turning toward %s" % there
		"BURN": return "Engine on, to %s" % there
		"COAST": return "Coasting to %s" % there
		"FLIP": return "Turning round to brake"
		"BRAKE": return "Braking for %s" % there
		"PORT": return "You are at %s" % there if not _voyage().waiting() else "Waiting for the way to open"
		"HAND": return "You steer, engine %s" % ("%d %%" % roundi(_voyage().throttle * 100.0) if _voyage().throttle > 0.0 else "off")
	return "The ship is lost"

func _second_line() -> String:
	var voyage := _voyage()
	if voyage.paused:
		return "Time stands still"
	if voyage.waiting():
		return "%s left" % WfVoyage.days_text((voyage.wait_until_t - voyage.met) / WfVoyage.DAY_S)
	if voyage.phase == "HAND":
		return _where_the_goal_is() if voyage.target != "" else ""
	var days := voyage.days_left()
	var parts := []
	if days == days:
		parts.append("%s: %s to go" % [voyage.target_name(), WfVoyageHelm._time_left(days)] if _of.stages.visible else "%s to go" % WfVoyageHelm._time_left(days))
	if voyage.warp() > 1.0 and not _of.stages.visible:
		parts.append("time %s×" % WfFlightModel._num(WfVoyage.one_digit(voyage.warp())))
	if parts.is_empty() and _of.stages.visible:
		return "To %s" % voyage.target_name()
	return " · ".join(parts)

func _where_the_goal_is() -> String:
	return "%s: %s" % [_voyage().target_name(), beside_the_bow(_of.goal_direction())]

## Scene axes: bow +X, dorsal +Y, so the right hand of somebody looking along the bow is +Z.
static func beside_the_bow(toward: Vector3) -> String:
	if rad_to_deg(toward.angle_to(Vector3.RIGHT)) < DEAD_AHEAD_DEG:
		return "dead ahead"
	var right_deg := rad_to_deg(atan2(toward.z, toward.x))
	var up_deg := rad_to_deg(asin(clampf(toward.normalized().y, -1.0, 1.0)))
	var parts := []
	if absf(right_deg) >= 1.0:
		parts.append("%d° %s" % [roundi(absf(right_deg)), "right" if right_deg > 0.0 else "left"])
	if absf(up_deg) >= 1.0:
		parts.append("%d° %s" % [roundi(absf(up_deg)), "up" if up_deg > 0.0 else "down"])
	return ", ".join(parts)

## The words take the room they need, and the whole field is the button that opens the readings.
func fit_the_status() -> void:
	var hud: Label = _helm.hud
	readings_button.visible = hud.visible and WfInput.compact() and _helm.practice == null and _of.preview == null
	if short():
		var style := hud.get_theme_stylebox("normal")
		var most: float = _helm.status_width()
		var words := _room_for(hud)
		if words.x + style.get_minimum_size().x + CHEVRON_ROOM_PX > most:
			hud.text = hud.text.replace(": ", ":\n")
			words = _room_for(hud)
		hud.custom_minimum_size = Vector2(minf(ceilf(words.x) + style.get_minimum_size().x + CHEVRON_ROOM_PX, most), STATUS_LEAST_PX)
		hud.size = hud.custom_minimum_size
	else:
		hud.custom_minimum_size.y = 0.0
	readings_button.position = hud.position
	readings_button.size = hud.size

static func _room_for(words: Label) -> Vector2:
	return words.get_theme_font("font").get_multiline_string_size(words.text, HORIZONTAL_ALIGNMENT_LEFT, -1, words.get_theme_font_size("font_size"))

func _draw_the_chevron() -> void:
	WfMenuIcons.put(readings_button, "close" if details else "readings", Vector2(readings_button.size.x - CHEVRON_ROOM_PX * 0.5 - 4.0, CHEVRON_ROOM_PX * 0.5 + 4.0), CHEVRON_PX, WfMenuLook.QUIET)
