class_name WfVoyageHelm
extends Node3D
## What the helm shows and offers on a voyage (#202): where to go, the flight's readings, the look ahead and the Yard the ship leaves. The helm
## scene (helm.gd) keeps the camera, the ship and the keys; the flight itself is WfVoyage. Presentation and commands only.

const YARD_SEEN_WITHIN_M := 3.0e5
const YARD_NAMED_WITHIN_M := 2.0e9
const ARRIVAL_SHOWN_S := 20.0
const TONNE_KG := 1000.0

var voyage: WfVoyage
var desk: WfVoyageDesk
var yard: WfHelmYard
var preview: WfVoyagePreview = null
var _helm: Node3D
var _phase := ""
var _ship_box := AABB()

func setup(helm: Node3D, model: WfVoyage) -> WfVoyageHelm:
	_helm = helm
	voyage = model
	_phase = voyage.phase
	desk = WfVoyageDesk.new().setup(voyage)
	desk.course_wanted.connect(_set_course)
	desk.look_wanted.connect(look_ahead)
	desk.closed.connect(desk.close)
	helm.layer.add_child(desk)
	var hull := _hull(helm.ship) if helm.ship != null else AABB(Vector3(-190, -45, -45), Vector3(380, 90, 90))
	helm.solar.names.hull = hull
	_ship_box = hull
	yard = WfHelmYard.new().setup(hull)
	add_child(yard)
	add_child(yard.tugs())
	_keep_names_clear()
	return self

func _keep_names_clear() -> void:
	var helm := _helm
	helm.solar.names.keep_clear = func(): return WfInput.touch.occupied() if WfInput.compact() else [helm.hud.get_global_rect(), helm.keys.get_global_rect(), helm.map.get_global_rect()]

static func _hull(node: Node) -> AABB:
	var whole := AABB()
	for part: VisualInstance3D in node.find_children("*", "VisualInstance3D", true, false):
		if part.is_visible_in_tree() and part is GeometryInstance3D:
			var box := part.global_transform * part.get_aabb()
			whole = whole.merge(box) if whole.has_volume() else box
	return whole

func welcome() -> String:
	if voyage.phase == "MOORED":
		return "The ship is moored at the Luna Yard, above the Moon. Press %s to choose where to go." % _key("helm.go")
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
	visible = preview == null
	_helm.solar.names.marks = _marks()
	_place_yard(eye)
	if voyage.phase != _phase:
		_phase_changed(_phase)
		_phase = voyage.phase

func _place_yard(eye: Vector3) -> void:
	yard.tugs().visible = voyage.under_tow()
	var way := voyage.rel_yard(voyage.sample())
	var far := WfVoyage._length3(way[0], way[1], way[2])
	yard.visible = far < YARD_SEEN_WITHIN_M
	if not yard.visible:
		return
	var to_scene: Basis = _helm.solar.ecliptic_to_godot()
	var moored := _runtime_axes(voyage._yard_y)
	yard.place(to_scene * Vector3(way[0], way[1], way[2]), to_scene * moored.inverse(), eye)

static func _runtime_axes(bow: PackedFloat64Array) -> Basis:
	var body := WfSolarView.hci_to_body(bow)
	var columns: Array = [Vector3(1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, 1)].map(func(axis): return body * axis)
	columns = columns.map(func(b): return Vector3(b.x, b.z, -b.y))
	return Basis(columns[0], columns[1], columns[2])

func _phase_changed(before: String) -> void:
	var text := ""
	match voyage.phase:
		"PORT":
			_helm.aim_at_goal()
			text = "You have reached %s on %s. %s t of propellant left. Press %s for the next course or %s to look from outside." % [voyage.target_name(),
				voyage.date_text(), _tonnes(voyage.propellant_left_kg()), _key("helm.go"), _key("helm.outside")]
			if voyage.destinations[voyage.port]["region"] == "Kuiper Belt":
				text = "You have reached %s in the Kuiper Belt. %s The Oort Cloud lies far beyond: press %s and look ahead to it." % [voyage.target_name(),
					voyage.distance_felt(WfVoyage._length3(voyage.sample()["r"][0], voyage.sample()["r"][1], voyage.sample()["r"][2])), _key("helm.go")]
			if voyage.port == "LUNA_YARD":
				text = "Back at the Moon on %s. Press %s and tugs bring the ship to its berth and fill the tanks." % [voyage.date_text(), _key("helm.berth")]
		"LOST":
			text = "The ship hit %s. Press %s to go back to where you last stopped." % [voyage.tracks.catalogue.bodies.get(voyage.hit, {"name": "the Sun"})["name"], _key("helm.back")]
		"CLEAR":
			if before == "BRAKE":
				text = "The ship missed its arrival and tries again."
			elif before == "TOW":
				text = "The tugs let go. The ship drifts until the Yard is %s behind; only then may the main engine light." % WfFlightModel.dist_text(float(voyage.yard["standoff_m"]))
		"BURN":
			text = "Main engine on: %s in about %s." % [voyage.target_name(), WfVoyage.days_text(voyage.days_left())]
		"FLIP":
			text = "The ship turns round to brake with the same engine."
	if text != "" and preview == null:
		_helm.say(text, ARRIVAL_SHOWN_S if voyage.phase in ["PORT", "LOST"] else _helm.MESSAGE_SHOWN_S)

func _marks() -> Array:
	var out := []
	var id: String = preview.id if preview != null else voyage.target if voyage.target != "" else voyage.port
	var smp: Dictionary = preview.sample() if preview != null else voyage.sample()
	var names_a_place := preview == null or not preview.is_point()
	if names_a_place and id != "" and (id != "LUNA_YARD" or voyage.phase != "MOORED"):
		out.append(_mark(id, smp))
	if preview == null and voyage.phase != "MOORED":
		var way := voyage.rel_yard(smp)
		var far := WfVoyage._length3(way[0], way[1], way[2])
		if far > yard.reach_m and far < YARD_NAMED_WITHIN_M:
			out.append({"id": "YARD", "text": "Luna Yard  %s" % WfFlightModel.dist_text(far), "dir": _direction(way), "radius_px": 0.0 if far > YARD_SEEN_WITHIN_M / 10.0 else 20.0})
	return out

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

# -------------------------------------------------------------------------------------------------------------------------------- commands

## Carries out a helm action of the voyage; false when it is not one.
func act(id: String) -> bool:
	if desk.visible and id != "helm.go":
		return true
	match id:
		"helm.go":
			if desk.visible:
				desk.close()
			else:
				_end_preview()
				desk.open()
		"helm.preview":
			if preview != null:
				_end_preview()
				_helm.say("Back at the ship. Nothing moved while you looked ahead.")
			else:
				look_ahead(voyage.target if voyage.target != "" else desk.chosen if desk.chosen != "" else "MARS")
		"helm.pause": _command("pause")
		"helm.guide": _command("guide")
		"helm.berth": _command("berth")
		"helm.back": _command("back")
		"helm.throttle_up": _command("throttle", (voyage.throttle if voyage.phase == "HAND" else voyage.last_thrust) + 0.1)
		"helm.throttle_down": _command("throttle", (voyage.throttle if voyage.phase == "HAND" else voyage.last_thrust) - 0.1)
		"helm.yaw_left": _command("yaw", 1.0)
		"helm.yaw_right": _command("yaw", -1.0)
		"helm.pitch_up": _command("pitch", 1.0)
		"helm.pitch_down": _command("pitch", -1.0)
		"helm.warp_up": _command("warp", voyage.warp_i + 1)
		"helm.warp_down": _command("warp", voyage.warp_i - 1)
		"helm.reset":
			_end_preview()
			voyage.reset()
			_helm.say("New voyage: the ship is back at its berth in the Luna Yard on %s." % voyage.date_text())
		"helm.test": _helm.say("The distance test belongs to the Mars training flight.")
		"helm.camera":
			if preview == null:
				return false
			preview.nearer_or_farther()
		"helm.outside", "helm.inside", "helm.kind":
			_end_preview()
			return false
		_: return false
	return true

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
	if line != "":
		_helm.say(line)

func _set_course(id: String) -> void:
	var line := voyage.command_helm("go", id)
	desk.close()
	_helm.say(line)

func look_ahead(id: String) -> void:
	desk.close()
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

# -------------------------------------------------------------------------------------------------------------------------------- readings

static func _tonnes(mass_kg: float) -> String:
	return WfFlightModel._num(roundf(mass_kg / TONNE_KG))

func readings(warp_note: String) -> String:
	if preview != null:
		return _preview_text()
	var lines := [voyage.phase_name(), "%s · T+%s" % [voyage.date_text(), WfFlightModel.met_text(voyage.met)],
		"Time stands still (paused)" if voyage.paused else "Time warp %s×%s" % [WfFlightModel._num(voyage.warp()), warp_note]]
	if voyage.target != "":
		var days := voyage.days_left()
		lines.append("%s %s%s" % [voyage.target_name(), WfFlightModel.dist_text(voyage.target_distance_m()), " · arrives in %s" % _time_left(days) if days == days else ""])
	if voyage.phase == "CLEAR" and voyage.why_waiting != "":
		lines.append(voyage.why_waiting)
	elif voyage.phase in ["MOORED", "TOW"]:
		lines.append("Main engine locked at the Yard")
	lines.append("Engine %s · speed %s km/s round the Sun" % ["%d %%" % roundi(voyage.last_thrust * 100.0) if voyage.thrusting() else "off",
		"%.1f" % (WfVoyage._length3(voyage.sample()["v"][0], voyage.sample()["v"][1], voyage.sample()["v"][2]) / 1000.0)])
	lines.append("Propellant %s t of %s t" % [_tonnes(voyage.propellant_left_kg()), _tonnes(float(voyage.sc["ship"]["m0_kg"]) - voyage.m_dry)])
	lines.append_array(_sky_notes())
	return "\n".join(lines)

static func _time_left(days: float) -> String:
	return "%.1f hours" % (days * 24.0) if days < 2.0 else WfVoyage.days_text(days)

func _sky_notes() -> Array:
	var dots: String = _helm.solar.names.dots_text()
	return [dots] if dots != "" else []

func _preview_text() -> String:
	var d: Dictionary = voyage.destinations[preview.id]
	var lines := ["LOOK AHEAD · the ship has not moved", "%s in %s, from %s away%s" % [d["name"], WfVoyage.days_text(preview.days_ahead()), WfFlightModel.dist_text(preview.distance_m()), preview.view_name()]]
	if d["kind"] == "POINT":
		lines[1] = "The Solar System from %s: the %s is inferred, nobody has seen it" % [WfFlightModel.dist_text(preview.distance_m()), d["region"]]
	if d.has("region_note"):
		lines.append(voyage.distance_felt(preview.from_home_m()))
	return "\n".join(lines + _sky_notes())

func touch_state() -> Dictionary:
	if desk.visible:
		return {"move": "", "look": false, "actions": [], "utility": [["helm.go", "Close"]], "panels": [desk]}
	var panels := [_helm.hud, _helm.map, _helm.note]
	if preview != null:
		return {"move": "", "look": true, "actions": [["helm.preview", "Back to ship", "primary"], ["helm.go", "Go to", "nav"], ["helm.camera", "Distance", "game"]],
			"utility": [["helm.map", "Map"], ["helm.clear", "Clear"]], "panels": panels}
	var actions := []
	match voyage.phase:
		"LOST": actions = [["helm.back", "Go back", "primary"]]
		"MOORED", "PORT": actions = [["helm.go", "Go to", "primary"], ["helm.warp_up", "Warp +", "nav"], ["helm.warp_down", "Warp −", "nav"]]
		_: actions = [["helm.warp_up", "Warp +", "primary"], ["helm.warp_down", "Warp −", "nav"], ["helm.pause", "Run" if voyage.paused else "Pause", "nav"], ["helm.go", "Go to", "nav"]]
	if voyage.phase == "PORT" and voyage.port == "LUNA_YARD":
		actions.append(["helm.berth", "To berth", "nav"])
	if not voyage.phase in ["LOST", "MOORED", "TOW"]:
		actions += [["helm.throttle_up", "Thr +", "game"], ["helm.throttle_down", "Thr −", "game"], ["helm.yaw_right", "Right", "game"], ["helm.yaw_left", "Left", "game"]]
	if voyage.phase == "HAND" and voyage.target != "":
		actions.append(["helm.guide", "Guide", "game"])
	var menu := [["helm.map", "Map"], ["helm.preview", "Look ahead"], ["helm.back", "Back to last stop"], ["helm.reset", "New voyage"], ["helm.kind", "Mars training flight"]]
	if voyage.phase in ["MOORED", "PORT"]:
		menu.append(["helm.pause", "Run" if voyage.paused else "Pause"])
	elif voyage.phase != "LOST":
		menu = [["helm.pitch_up", "Course up"], ["helm.pitch_down", "Course down"]] + menu
	var utility := [["helm.camera", "Cam"], ["helm.outside", "Outside"], ["helm.inside", "Inside"]]
	if _helm.held_upright():
		actions.append(["helm.clear", "Clear", "nav"])
	else:
		utility.insert(1, ["helm.clear", "Clear"])
	return {"move": "", "look": true, "actions": actions, "utility": utility, "menu": menu, "panels": panels}

func keys_text() -> String:
	return "%s where to go · %s look ahead · %s %s faster / slower time · %s pause · %s camera · %s map · %s clear view · %s inside · %s outside\n%s %s throttle · %s %s %s %s steer · %s guidance · %s back to last stop · %s all keys" % [
		"helm.go", "helm.preview", "helm.warp_up", "helm.warp_down", "helm.pause", "helm.camera", "helm.map", "helm.clear", "helm.inside", "helm.outside",
		"helm.throttle_up", "helm.throttle_down", "helm.yaw_left", "helm.yaw_right", "helm.pitch_up", "helm.pitch_down", "helm.guide", "helm.back", "ui.codex"].map(_key)
