class_name WfAtlasCheck
extends RefCounted
## The Atlas as a visitor uses it (-- --check-atlas --with-atlas --tour [--shots=DIR]): walk to its table, pick up every rule and try to break it,
## meet the rule of the berths in its bay, open the air unit, and find both kept in the session. Prints one WF_GODOT_ATLAS line and quits.

const PATIENCE_FRAMES := 60 * 90
const SCENE_FRAMES := 3

var host: WfExcursion
var points: WfAtlasPoints:
	get: return host.learning as WfAtlasPoints
var fails: Array = []
var notes := {}
var player: WfCheckPlayer

static func asked() -> bool:
	return "--check-atlas" in OS.get_cmdline_user_args()

func run(of: WfExcursion) -> void:
	host = of
	if DisplayServer.get_name() == "headless":
		host.get_tree().root.size = WfMachinesCheck.HEADLESS_WINDOW
	await _frames(30)
	player = WfCheckPlayer.new(host)
	_check_the_rules()
	await _visit_the_table()
	for i in range(points._first_place() + 1, points._first_place() + points.places.size()):
		await _meet_in_its_bay(i)
	await _open_a_machine()
	_check_what_is_kept()
	fails.append_array(player.fails)
	print("WF_GODOT_ATLAS " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	host.get_tree().quit(0 if fails.is_empty() else 1)

func _check_the_rules() -> void:
	var bays := {}
	for rule in points.atlas.rules:
		_expect(rule.name != "" and rule.says != "" and rule.room != "" and not rule.tries.is_empty(), "%s is not filled in" % rule.name)
		_expect(WfMenuIcons.has(rule.icon) and rule.tries.all(func(one): return WfMenuIcons.has(one["icon"])), "%s names an icon that is not drawn" % rule.name)
		_expect(rule.ring in WfAtlas.RINGS and rule.bay_deg % int(WfAtlas.BAY_DEG) == 0, "%s stands in no bay" % rule.name)
		bays[WfAtlas.bay_id(rule.ring, rule.bay_deg)] = true
	_expect(bays.size() == WfAtlas.files().size() and not bays.is_empty(), "%d bays for %d rules" % [bays.size(), WfAtlas.files().size()])
	for ring in WfAtlas.RINGS:
		for i in WfAtlas.BAYS_A_RING:
			var deg := int(i * WfAtlas.BAY_DEG)
			_expect(points.atlas.bay_at(ring, points.atlas.place_in(ring, deg, 0.0, 28.0)) == deg, "%s %d is taken for another bay" % [ring, deg])
	notes["rules"] = points.atlas.rules.size()

func _walk_to(i: int) -> bool:
	var ring: String = points._place(i)["ring"]
	var reached := await player.walk_until(func():
		_leave_the_lesson()
		return host._learning_in_reach() == i, func(): return points.centre(i), WfAtlasPoints.REACH_M, ring)
	host.walk_override = Vector3.ZERO
	if not reached:
		fails.append("%s was not reached" % points.title(i))
		return false
	await _frames(20)
	player.ex.face(points.centre(i) - (host.actor.global_position + host.ref_basis().y * host.EYE_UP))
	await _frames(3)
	await _let_the_crew_walk_on()
	_expect(host.use_label() == "Use · " + points.short_offer(i), "at %s Use offers '%s'" % [points.title(i), host.use_label()])
	notes[points.title(i)] = {"distance_m": snappedf(host.actor.global_position.distance_to(points.centre(i)), 0.01)}
	return true

func _let_the_crew_walk_on() -> void:
	for _frame in PATIENCE_FRAMES:
		if host._walk_target() != "mentor":
			return
		await _frames(1)

func _leave_the_lesson() -> void:
	if host.mentor != null and host.mentor.has_the_word():
		host.mentor.ops()

func _visit_the_table() -> void:
	var table := points._first_place()
	if not await _walk_to(table):
		return
	await player.shot("atlas_room", points.centre(table))
	host.use()
	await _frames(SCENE_FRAMES)
	var sheet := points.atlas_sheet
	_expect(sheet.visible and host._at_a_console(), "Use does not open the Atlas")
	_expect(points.atlas.is_explored(WfAtlasPoints.TABLE_RING, WfAtlasPoints.TABLE_BAY_DEG), "the Atlas' own bay stays dark")
	for n in points.atlas.rules.size():
		host.use()
		await _frames(SCENE_FRAMES)
		var rule := sheet.rule
		_expect(rule != null and not points.atlas.is_met(rule), "%s is lit before it was met" % sheet.title.text)
		if rule == null:
			return
		for i in rule.tries.size():
			host.use()
			await _frames(SCENE_FRAMES)
			_expect(sheet.tried == i and sheet.words.text.begins_with(rule.tries[i]["said"]), "Use does not try %s" % rule.tries[i]["name"])
		await _press("ui.cancel")
		_expect(sheet.rule == rule and sheet.tried == WfAtlasRule.NO_TRY, "Esc does not let go of what was tried")
		host.use()
		await _frames(SCENE_FRAMES)
		_expect(sheet.rule == null and sheet.visible, "%s is not put back" % rule.name)
	_expect(sheet._picked.size() == points.atlas.rules.size(), "Use picks up %d of %d rules" % [sheet._picked.size(), points.atlas.rules.size()])
	await _press("ui.cancel")
	_expect(not sheet.visible and points.open < 0, "Esc does not leave the Atlas")

func _meet_in_its_bay(i: int) -> void:
	var rule: WfAtlasRule = points._place(i)["rule"]
	_expect(points.atlas.bay_at(rule.ring, points.centre(i)) == rule.bay_deg, "%s stands at %d degrees" % [rule.name, points.atlas.bay_at(rule.ring, points.centre(i))])
	_expect(points.atlas.can_be_met(rule) and not points.atlas.is_met(rule), "%s cannot be met" % rule.name)
	if not await _walk_to(i):
		return
	host.use()
	await _frames(SCENE_FRAMES)
	_expect(points.atlas_sheet.rule == rule and points.atlas.is_met(rule), "%s does not light up in its bay" % rule.name)
	await _press("ui.cancel")
	_expect(not points.atlas_sheet.visible, "Esc does not leave %s" % rule.name)

func _open_a_machine() -> void:
	var i := points.stations.size()
	var bay := points.atlas.bay_at(points.machine_at(i).ring, points.centre(i))
	points.atlas._explored.erase(WfAtlas.bay_id(points.machine_at(i).ring, bay))      # the walk's Use may have opened a learning point there
	points.advance(i)
	_expect(points.sheet.visible and points.atlas.is_explored(points.machine_at(i).ring, bay), "opening %s lights no bay" % points.machine_at(i).name)
	points.close()

func _check_what_is_kept() -> void:
	var kept = JSON.parse_string(JSON.stringify(WfSession.visit()))
	var before := points.atlas._explored.keys()
	WfSession.habitat = kept["habitat"]
	var again := WfAtlas.new(host.stages["circuit"])
	_expect(again._explored.keys() == before, "the session keeps %s, not %s" % [again._explored.keys(), before])
	notes["lit"] = before

func _press(action: String) -> void:
	for down in [true, false]:
		var key := InputEventAction.new()
		key.action = action
		key.pressed = down
		Input.parse_input_event(key)
		await _frames(2)

func _frames(count: int) -> void:
	for i in count:
		await host.get_tree().process_frame

func _expect(holds: bool, otherwise: String) -> void:
	if not holds:
		fails.append(otherwise)
