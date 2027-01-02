class_name WfStormCrew
extends Node3D
## Whom the visitor meets on the way: the ring's crew leave their work for the ladder, and some are in the refuge already. Roles, never named
## persons; without the crew's models nobody is shown.

const BY_THE_LADDER_M := 1.1
const SPEAKS_WITHIN_M := 4.5
const FLOATS_AT_R_M := 2.42
const ALREADY_THERE := [{"look": "engineer", "round_deg": 28.0, "points": true}, {"look": "grower", "round_deg": 150.0}, {"look": "medic", "round_deg": 205.0}, {"look": "fabricator", "round_deg": 292.0}]
const SEEN_WITHIN_M := 14.0

var host: WfExcursion
var _floating: Array[WfCrewFigure] = []
var _called := false
var _has_spoken := false
var _asked_for := false

func _init(of: WfExcursion) -> void:
	host = of

func step(dt: float) -> void:
	var near := host.move == "LINE" and host.actor.global_position.distance_to(WfRefugeStorePlan.middle_of_the_port("refuge")) < SEEN_WITHIN_M
	if near and not _asked_for:
		_asked_for = true
		_float_in_the_refuge()
	for figure in _floating:
		figure.visible = near
		figure.process_mode = Node.PROCESS_MODE_INHERIT if near else Node.PROCESS_MODE_DISABLED
	if host.mentor != null and host.mentor.crew != null:
		_lead_the_ring_to_the_ladder(host.mentor.crew, dt)

func _lead_the_ring_to_the_ladder(crew: WfRingCrew, dt: float) -> void:
	if not _called and WfStormPractice.beat() == WfStormPractice.ON_THE_WAY:
		_called = true
		for i in crew.members.size():
			_send_to_the_ladder(crew, crew.members[i], i)
	for m in crew.members:
		if m.on_shift:
			continue
		if m.id != "engineer":
			m.body.step(dt)
		if not _has_spoken and m.in_sight and m.body.apart_m(host.actor.global_position) < SPEAKS_WITHIN_M:
			_has_spoken = true
			host.say("%s: To the refuge! Up the ladder, I come right behind you." % m.role.capitalize())

func _send_to_the_ladder(crew: WfRingCrew, m: WfRingCrew.Member, turn: int) -> void:
	crew.call_away(m.id)
	var foot := WfDeckWay.ladder_foot(host, m.ring)
	var beside := m.body.on_deck(foot) + Vector2(0.0, BY_THE_LADDER_M * (1.0 if turn % 2 == 0 else -1.0) * (1.0 + turn / 2))
	var at := m.body.place_of(beside)
	m.body.walk_to(at, foot - at, false)

func _float_in_the_refuge() -> void:
	if not WfHabitatMentor.available() or not await WfPacks.fetch_optional(WfHabitatMentor.PACK) or not await WfPacks.fetch_optional(WfHabitatMentor.CREW_PACK) or not is_inside_tree():
		return
	var records: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(WfHabitatMentor.RECORDS))["characters"]
	for person in ALREADY_THERE:
		var look: Dictionary = WfRingCrew.LOOKS[person["look"]]
		if not ResourceLoader.exists(WfRingCrew.model_file(look["figure"], WfHabitatMentor.FIGURES)):
			return
		var figure := WfCrewFigure.new()
		add_child(figure)
		if not figure.setup(look["figure"], records, WfHabitatMentor.FIGURES, "mobile", look.get("kit", [])):
			figure.queue_free()
			return
		if look.has("colour"):
			WfCrewKit.recolour(figure, look["colour"])
		figure.transform = _place_round_the_refuge(deg_to_rad(person["round_deg"]), figure.anatomy.rest("pelvis").origin.y)
		figure.drift()
		figure.watch(host.actor)
		if person.get("points", false):
			figure.point_at("r", _far_side_of_the_refuge())
		_floating.append(figure)

func _place_round_the_refuge(angle: float, waist_m: float) -> Transform3D:
	var middle := WfRefugeStorePlan.middle_of_the_port("refuge")
	var outward := _outward(angle)
	var head := Vector3.RIGHT
	return Transform3D(Basis(head.cross(-outward), head, -outward), middle + outward * FLOATS_AT_R_M - head * waist_m)

func _far_side_of_the_refuge() -> Vector3:
	return WfRefugeStorePlan.middle_of_the_port("refuge") + _outward(deg_to_rad(110.0)) * 2.0

static func _outward(angle: float) -> Vector3:
	return WfLine.g([0.0, cos(angle), sin(angle)])
