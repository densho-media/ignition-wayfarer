class_name WfRingCrew
extends RefCounted
## The crew at work in both rings (issue #244, docs/LOCOMOTION.md): everybody goes round their duties on the ship's clock (WfCrewShift), and
## only somebody the visitor can see has a figure. Beside a crew member the visitor can talk, watch the hands at work or walk along; the
## person's own time stands still while they talk, wait or step aside, and then the round goes on from there. Roles, never named persons.

const ROUTINES := "res://generated/wf_crew_routines.json"
const SEEN_WITHIN_M := 24.0              # the ring's ceiling hides a deck farther round than 21.7 m
const TALKS_WITHIN_M := 2.4
const TALK_ENDS_AT_M := 4.2
const TALK_ENDS_AFTER_S := 30.0
const HANDS_SHOWN_S := 6.5
const WORK_LEFT_TO_SHOW_S := 9.0
const WAITS_FROM_M := 6.0
const WAITS_AT_MOST_S := 8.0
const LOST_AT_M := 13.0
const STEPS_ASIDE_WITHIN_M := 0.75
const STEPS_ASIDE_AT_MOST_S := 3.0
const FACE_M := 1.45
const ENGINEER_COLOUR := Color(0.12, 0.30, 0.62)
const MAP_LIGHTER := 0.45
const LOOKS := {
	"engineer": {"figure": "engineer"},
	"grower": {"figure": "trainee", "colour": Color(0.09, 0.21, 0.11), "kit": ["forearm_tablet"]},
	"fabricator": {"figure": "engineer", "colour": Color(0.25, 0.09, 0.03), "kit": ["tool_belt"]},
	"medic": {"figure": "trainee", "colour": Color(0.04, 0.23, 0.25), "kit": ["headset"]},
	"medic_a": {"figure": "trainee", "colour": Color(0.04, 0.23, 0.25), "kit": ["headset"]}}

class Member:
	var id := ""
	var role := ""
	var ring := 0
	var shift: WfCrewShift
	var body: WfDeckPerson
	var now: WfCrewShift.Moment
	var on_shift := true
	var in_sight := false
	var waited_s := 0.0
	var halted := false                   # stopped on the way: a door, the visitor in front of them or far behind

	func duty() -> Dictionary:
		return shift.duties[now.duty]

	func next_duty() -> Dictionary:
		return shift.duties[shift.after(now.duty)]

var host: WfExcursion
var members: Array[Member] = []
var stood_still_s: Dictionary = WfSession.habitat.get_or_add("crew", {})    # id -> how much of the ship's time the person's round stood still
var with: Member = null                  # who the visitor talks to, watches or walks along with
var beat := ""                           # doing, hands, why, along or there
var _beat_s := 0.0
var _records := {}
var _dir := ""

func _init(of: WfExcursion, records: Dictionary, dir: String) -> void:
	host = of
	_records = records
	_dir = dir
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ROUTINES))
	for person in doc["crew"]:
		var m := Member.new()
		m.id = person["id"]
		m.role = person["role"]
		m.ring = WfFrames.ring_index(person["ring"])
		m.body = WfDeckPerson.new()
		m.body.setup(host, m.ring)
		m.shift = WfCrewShift.new(person, float(doc["walks_m_s"]), m.body)
		stood_still_s.get_or_add(m.id, 0.0)
		m.now = m.shift.moment_at(own_time_s(m))
		m.body.deck = m.now.deck
		members.append(m)

static func available() -> bool:
	return FileAccess.file_exists(ROUTINES)

func member(id: String) -> Member:
	for m in members:
		if m.id == id:
			return m
	return null

func own_time_s(m: Member) -> float:
	return WfSession.clock_s - float(stood_still_s[m.id])

func _put_forward(m: Member, by_s: float) -> void:
	stood_still_s[m.id] -= by_s
	m.now = m.shift.moment_at(own_time_s(m))

# The step ---------------------------------------------------------------------------------------------------------------------------------

func step(dt: float) -> void:
	_step_the_talk(dt)
	for m in members:
		if m.on_shift and host.bay_fronts.wanted_shut():
			_leave_the_bay(m)
		m.halted = m.on_shift and _halts(m, dt)
		if not m.on_shift or m.halted or _speaks(m):
			stood_still_s[m.id] += dt
		m.now = m.shift.moment_at(own_time_s(m))
		_show(m, dt)
		if m != with:
			m.body.shut_doors_behind()

func show_at_once() -> void:
	for m in members:
		m.in_sight = false
	step(0.0)

func _speaks(m: Member) -> bool:
	return m == with and beat in ["doing", "why"]

func _leave_the_bay(m: Member) -> void:
	if m.now.walking or not _keeps_a_front_open(m):
		return
	if m == with:
		_end_the_talk()
	_put_forward(m, m.now.left_s + 1e-3)

func _keeps_a_front_open(m: Member) -> bool:
	return host.bay_fronts.waits_for(m.ring, m.body.place_of(m.now.deck))

func _halts(m: Member, dt: float) -> bool:
	if m.now.walking and host.bay_fronts.wanted_shut() and not _keeps_a_front_open(m):
		return true
	if not m.in_sight or not m.now.walking:
		m.waited_s = 0.0
		return false
	if m.body.door_ahead_shut(m.now.round_left_m):
		return true
	var behind_m := _visitor_behind_m(m)
	if m == with and behind_m > WAITS_FROM_M and m.waited_s < WAITS_AT_MOST_S \
			or _visitor_in_the_way(m) and m.waited_s < STEPS_ASIDE_AT_MOST_S:
		m.waited_s += dt
		return true
	if not _visitor_in_the_way(m) and behind_m <= WAITS_FROM_M:
		m.waited_s = 0.0
	return false

func _visitor_behind_m(m: Member) -> float:
	var on := m.body.on_deck(host.actor.global_position)
	return m.body.round_the_ring(on.y, m.now.deck.y) * signf(m.now.round_left_m)

func _visitor_in_the_way(m: Member) -> bool:
	if host.move != "WALK" or host.ring_index() != m.ring:
		return false
	var on := m.body.on_deck(host.actor.global_position)
	var to := Vector2(on.x - m.now.deck.x, m.body.round_the_ring(m.now.deck.y, on.y))
	return to.length() < STEPS_ASIDE_WITHIN_M and to.dot(m.now.ahead) > 0.0

func _show(m: Member, dt: float) -> void:
	var seen := _in_the_visitors_ring(m) and m.body.apart_m(host.actor.global_position) < SEEN_WITHIN_M
	if seen and m.body.figure == null:
		seen = m.body.embody(LOOKS[m.id], _records, _dir) if _model_is_here(LOOKS[m.id]["figure"]) else false
	var comes_into_sight := seen and not m.in_sight
	m.in_sight = seen
	m.body.show_figure(seen)
	if not m.on_shift:
		return
	if not seen:
		m.body.deck = m.now.deck
	elif _speaks(m) or m.halted:
		m.body.deck = m.now.deck
		m.body.attend(dt)
	else:
		m.body.follow_round(m.shift, m.now, dt, comes_into_sight)

func _in_the_visitors_ring(m: Member) -> bool:
	return host.ring_index() == m.ring and (host.move == "WALK" or host.on_ladder())

static func model_file(figure: String, dir: String) -> String:
	return dir.path_join(WfCrewFigure.VARIANTS["mobile"] % figure)

func _model_is_here(figure: String) -> bool:
	return ResourceLoader.exists(model_file(figure, _dir))

# Off the round and back (the engineer's lessons) ------------------------------------------------------------------------------------------

func call_away(id: String) -> void:
	var m := member(id)
	if not m.on_shift:
		return
	m.on_shift = false
	if with == m:
		_end_the_talk()
	m.body.let_go()
	m.body.arrives_facing = m.body.heading
	if not m.now.walking:
		m.body.leaves_by.assign(_floor_places(m.duty()).slice(1, -1))
		m.body.leaves_by.reverse()

## Sends somebody back to where their round stands: on at once when they are still there, else on foot to the duty that comes next.
func send_back(id: String) -> void:
	var m := member(id)
	if m.on_shift:
		return
	if _is_in_place(m):
		m.on_shift = true
		return
	if m.now.walking:
		_put_forward(m, m.now.left_s + 1e-3)
	m.body.walk_through(_floor_places(m.duty()), WfLine.g(m.duty()["faces"]))

## Off the round while the walk was closed: the round stood still.
func let_the_round_stand(id: String, for_s: float) -> void:
	var m := member(id)
	stood_still_s[id] += for_s
	m.now = m.shift.moment_at(own_time_s(m))

func on_the_way_back(id: String) -> void:
	var m := member(id)
	if not m.on_shift and m.body.arrived() and _is_in_place(m):
		m.on_shift = true

func _is_in_place(m: Member) -> bool:
	return Vector2(m.body.deck.x - m.now.deck.x, m.body.round_the_ring(m.body.deck.y, m.now.deck.y)).length() < 0.05

static func _floor_places(duty: Dictionary) -> Array:
	return duty["from_passage_m"].map(func(p): return WfLine.g(p))

# Talking, watching, walking along ---------------------------------------------------------------------------------------------------------

func _beside_the_visitor() -> Member:
	if host.move != "WALK":
		return null
	var nearest: Member = null
	for m in members:
		if m.on_shift and m.in_sight and m.body.figure != null and m.body.apart_m(host.actor.global_position) < TALKS_WITHIN_M \
				and (nearest == null or m.body.apart_m(host.actor.global_position) < nearest.body.apart_m(host.actor.global_position)):
			nearest = m
	return nearest

func talks() -> bool:
	return with != null

func _begin(which: String) -> void:
	beat = which
	_beat_s = 0.0

func _end_the_talk() -> void:
	with = null
	beat = ""

func _step_the_talk(dt: float) -> void:
	if with == null:
		return
	_beat_s += dt
	var apart := with.body.apart_m(host.actor.global_position)
	if host.move != "WALK" or host.ring_index() != with.ring:
		_end_the_talk()
	elif beat == "along":
		if not with.now.walking and _beat_s > 1.0:
			_begin("there")
		elif apart > LOST_AT_M:
			_end_the_talk()
	elif apart > TALK_ENDS_AT_M or _beat_s > TALK_ENDS_AFTER_S:
		_end_the_talk()
	elif beat == "hands" and (_beat_s > HANDS_SHOWN_S or with.now.walking):
		_begin("why")

func _hands_at_work() -> bool:
	return not with.now.walking and not with.duty()["acts"].is_empty()

## {use, ops, at, words, certainty}: what is said and what the visitor can do now.
func offer() -> Dictionary:
	if with == null:
		var near := _beside_the_visitor()
		var talk := "Talk" if WfInput.compact() else "Talk to the %s"
		return {"use": talk.replace("%s", near.role.to_lower()) if near != null else "", "ops": "", "at": face(near) if near != null else Vector3.INF}
	var out := {"use": "", "ops": "Carry on", "at": face(with), "words": with.duty()["doing"], "certainty": ""}
	match beat:
		"doing", "there":
			if with.now.walking:
				out["words"] = "I am on my way to the %s. Come along if you like." % with.next_duty()["name"]
				out["use"] = "Walk along"
			else:
				out["use"] = "Show me" if _hands_at_work() else "Tell me more"
		"hands":
			out["ops"] = "Enough"
		"why":
			out["words"] = with.duty()["why"]
			out["use"] = "What can I try?" if with.id == "engineer" else "Walk along"
			out["certainty"] = "A crew role, not a person. The round is a prototype."
		"along":
			out["words"] = "Next stop: the %s." % (with.next_duty() if with.now.walking else with.duty())["name"]
			out["ops"] = "Stay here"
	return out

func use() -> void:
	if with == null:
		with = _beside_the_visitor()
		if with != null:
			_begin("doing")
			host.draw_the_eye_to(face(with))
		return
	match beat:
		"doing", "there":
			if with.now.walking:
				_walk_along()
			elif _hands_at_work():
				_show_the_hands()
			else:
				_begin("why")
		"why":
			_walk_along()

func ops() -> void:
	if beat == "hands":
		_begin("why")
	else:
		_end_the_talk()

func _walk_along() -> void:
	if not with.now.walking:
		_put_forward(with, with.now.left_s + 1e-3)
	_begin("along")
	host.draw_the_eye_to(face(with))

func _show_the_hands() -> void:
	if with.now.left_s < WORK_LEFT_TO_SHOW_S:
		_put_forward(with, with.now.left_s - WORK_LEFT_TO_SHOW_S)
	_begin("hands")

func face(m: Member) -> Vector3:
	return m.body.here() + m.body.up_at(m.body.here()) * FACE_M

## Close by the hand that works, while it is shown.
func remote_camera() -> Dictionary:
	if beat != "hands":
		return {}
	var act := _act_shown()
	var place := with.body.contact_of(act)
	var up := with.body.up_at(place.origin)
	var ahead := WfLine.g(with.duty()["faces"])
	var outward := ahead.cross(up) * (1.0 if act["hand"] == "r" else -1.0)
	var from_m: Array = with.duty()["hands_seen_from_m"]
	var eye := place.origin + outward * float(from_m[0]) + up * float(from_m[1]) + ahead * float(from_m[2])
	return {"eye": WfLine.vehicle(eye), "target": WfLine.vehicle(WfLine.g(act["at_m"])), "up": up, "frame": host.ring_ids[with.ring]}

func _act_shown() -> Dictionary:
	for side in ["r", "l"]:
		if not with.body.hands_at[side].is_empty():
			return with.body.hands_at[side]
	return with.duty()["acts"][0]

## The person walked along with, for the walk's pointer.
func pointer() -> Dictionary:
	if beat != "along":
		return {}
	return {"p": face(with), "distance_m": with.body.apart_m(host.actor.global_position), "frame": host.frames[host.ring_ids[with.ring]], "label": with.role}

static func map_colour(id: String) -> Color:
	return (LOOKS[id].get("colour", ENGINEER_COLOUR) as Color).lightened(MAP_LIGHTER)

func record() -> Array:
	return members.map(func(m: Member) -> Dictionary:
		return {"id": m.id, "ring": m.body.zone(), "duty": m.duty()["id"], "walks_to": m.next_duty()["id"] if m.now.walking else "", "into_s": snappedf(m.now.into_s, 0.01),
			"at_m": [snappedf(m.now.deck.x, 0.001), snappedf(m.now.deck.y, 0.001)], "on_round": m.on_shift, "in_sight": m.in_sight, "with_visitor": beat if m == with else ""})
