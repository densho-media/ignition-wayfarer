class_name WfHabitatMentor
extends RefCounted
## The engineer in the walk (issue #200): comes to meet the visitor on ring A, offers two things to try (weight, then air and heat), leads
## the way when asked and is left standing without a word when the visitor wanders off. Nothing in the walk waits for the engineer; the
## levers can also be worked alone, with the engineer on the headset. Every act is the walk's own Use and Ops. SIMULATION_ONLY.

const PLACES := "res://generated/wf_habitat_mentor.json"
const RECORDS := "res://generated/characters/characters.json"
const FIGURES := "res://generated/characters"
const PACK := "engineer"
const TOPICS := ["weight", "life"]
const COMES_FROM_M := 5.6                # round the ring, behind the corridor door
const GREETS_WITHIN_M := 3.2
const TALKS_WITHIN_M := 2.4
const LEFT_BEHIND_M := 11.0
const VOICE_WITHIN_M := 6.0
const GREETING_FACE_M := 1.35
const LEVER_FOUND_M := 1.0
const ALREADY_THERE_M := 1.0

var host: WfExcursion
var kept: Dictionary = WfSession.habitat.get_or_add("engineer", {"done": {}, "met": false})
var card := WfMentorCard.new()
var engineer: WfDeckEngineer = null
var places := {}
var lessons := {}
var topic := ""                          # the lesson being tried now
var heading_for := ""                    # the topic the engineer leads the visitor to
var talk := ""                           # "greeting", "menu" or "" (nothing offered)

func _init(of: WfExcursion) -> void:
	host = of
	host.layer.add_child(card)
	places = JSON.parse_string(FileAccess.get_file_as_string(PLACES))
	_join()

static func available() -> bool:
	return FileAccess.file_exists(PLACES) and FileAccess.file_exists(RECORDS)

func _join() -> void:
	if not await WfPacks.fetch_optional(PACK) or not is_instance_valid(host) or not host.is_inside_tree():
		return
	if not ResourceLoader.exists(FIGURES.path_join(WfCrewFigure.VARIANTS["mobile"] % "engineer")):
		return
	var records: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(RECORDS))
	var body := WfDeckEngineer.new()
	if not body.setup(host, records["characters"], FIGURES):
		return
	engineer = body
	lessons = {"weight": WfWeightLesson.new(host, engineer, places), "life": WfLifeLesson.new(host, engineer, places)}
	var stand := _stand_of("weight")
	var from := engineer.on_deck(stand["at"]) + Vector2(0.0, COMES_FROM_M)
	engineer.stand_at(engineer.place_of(Vector2(engineer.lane_x, from.y)), -engineer.spinward_at(engineer.place_of(from)))
	engineer.walk_to(stand["at"], stand["faces"], false)

func _stand_of(which: String) -> Dictionary:
	return WfDeckEngineer.stand_in(places, which)

func lesson() -> RefCounted:
	return lessons.get(topic)

func _next_topic() -> String:
	for name in TOPICS:
		if not kept["done"].has(name):
			return name
	return ""

# The step ---------------------------------------------------------------------------------------------------------------------------------

func step(dt: float) -> void:
	if engineer == null:
		return
	engineer.step(dt)
	if heading_for != "":
		_lead()
	elif topic != "":
		_teach(dt)
	elif talk == "":
		if not kept["met"] and engineer.arrived() and _visitor_within(GREETS_WITHIN_M):
			talk = "greeting"
			if host.actor.linear_velocity.length() < WfExcursion.STANDING_M_S:
				_look_at_the_engineer()
	elif not _visitor_within(GREETS_WITHIN_M + 1.0):
		talk = ""
		kept["met"] = true

func _look_at_the_engineer() -> void:
	host.draw_the_eye_to(engineer.here() + engineer.up_at(engineer.here()) * GREETING_FACE_M)

func _visitor_within(reach_m: float) -> bool:
	return host.move == "WALK" and host.walk_zone == "RING_A" and engineer.apart_m(host.actor.global_position) < reach_m

func _lead() -> void:
	if not engineer.arrived() or not _visitor_within(GREETS_WITHIN_M + 0.8):
		return
	var here := heading_for
	heading_for = ""
	_begin(here)

func _begin(which: String) -> void:
	topic = which
	talk = ""
	kept["met"] = true
	if lesson().beat == "" or lesson().complete:
		lesson().complete = false
		lesson().begin()
	else:
		lesson().resume()

func _teach(dt: float) -> void:
	lesson().step(dt)
	if lesson().complete:
		lesson().pause()
		kept["done"][topic] = true
		topic = ""
		talk = "menu" if _visitor_within(VOICE_WITHIN_M) else ""
	elif _wandered_off():
		lesson().pause()
		topic = ""

func _wandered_off() -> bool:
	if topic == "weight" and lesson().beat in ["walk", "climb", "climbed"]:
		return not (host.move == "WALK" and host.walk_zone == "RING_A" or host.move == "LINE" and host.line.id == "ACCESS_A")
	return not (host.move == "WALK" and host.walk_zone == "RING_A" and engineer.between_m(host.actor.global_position, _stand_of(topic)["at"]) < LEFT_BEHIND_M)

## The topic whose lever or equipment the visitor stands at with nothing going on.
func _lever_at_hand() -> String:
	if engineer == null or topic != "" or host.move != "WALK" or host.walk_zone != "RING_A":
		return ""
	var life: WfLifeLesson = lessons["life"]
	for name in life.levers:
		if engineer.between_m(host.actor.global_position, life.levers[name]["at"]) < LEVER_FOUND_M:
			return name
	return ""

# What the visitor can do ------------------------------------------------------------------------------------------------------------------

## {use, ops, at}: the labels of the two acts now ("" none) and where the first one is done (the engineer or the lever).
func offer() -> Dictionary:
	if engineer == null or host.learning != null and host.learning.open >= 0:
		return {"use": "", "ops": "", "at": Vector3.INF}
	var at := engineer.here()
	if heading_for != "":
		return {"use": "", "ops": "Stay here", "at": at}
	if topic != "":
		var now: Dictionary = lesson().card()
		var name: String = lesson().lever_wanted() if topic == "life" else ""
		return {"use": now.get("use", ""), "ops": now.get("ops", ""), "at": lesson().levers[name]["at"] if name != "" else at}
	if talk != "":
		return {"use": _words_now()["use"], "ops": _words_now()["ops"], "at": at}
	var lever := _lever_at_hand()
	if lever != "":
		return {"use": "Try the %s lever" % {"air": "CO₂", "cooling": "cooling"}[lever], "ops": "", "at": lessons["life"].levers[lever]["at"]}
	return {"use": "Talk to the engineer" if engineer.arrived() and _visitor_within(TALKS_WITHIN_M) else "", "ops": "", "at": at}

func use_label() -> String:
	return offer()["use"]

func ops_label() -> String:
	return offer()["ops"]

func use_place() -> Vector3:
	return offer()["at"]

func has_the_word() -> bool:
	return engineer != null and host.ending.showing == "" and (talk != "" or teaches_or_leads())

func teaches_or_leads() -> bool:
	return topic != "" or heading_for != ""

func use() -> void:
	if topic != "":
		lesson().use()
	elif talk == "greeting" or talk == "menu":
		_go_to(_next_topic() if _next_topic() != "" else "weight")
	elif _lever_at_hand() != "":
		_start_at_the_lever(_lever_at_hand())
	else:
		talk = "menu" if kept["met"] else "greeting"

func ops() -> void:
	if heading_for != "":
		heading_for = ""
		engineer.walk_to(engineer.here(), engineer.heading, false)
	elif topic != "":
		lesson().ops()
	elif talk == "menu" and _next_topic() == "":
		_go_to("life")
	else:
		talk = ""
		kept["met"] = true

func _go_to(which: String) -> void:
	talk = ""
	var stand := _stand_of(which)
	if engineer.apart_m(stand["at"]) < ALREADY_THERE_M:
		_begin(which)
		return
	heading_for = which
	engineer.walk_to(stand["at"], stand["faces"], true)
	_look_at_the_engineer()

func _start_at_the_lever(name: String) -> void:
	var stand := _stand_of("life")
	if engineer.apart_m(stand["at"]) > 1.0:
		engineer.walk_to(stand["at"], stand["faces"], false)
	_begin("life")
	var life: WfLifeLesson = lessons["life"]
	if name == "cooling" and life.beat == "air":
		life.beat = "heat"

# Words ------------------------------------------------------------------------------------------------------------------------------------

func _words_now() -> Dictionary:
	if heading_for == "life":
		return {"words": "It is a third of the ring to the life-support bay. We walk against the spin, so your legs carry a little less.", "use": "", "ops": "Stay here"}
	if heading_for == "weight":
		return {"words": "Back to the ladder. It is a third of the ring, and all of it is floor.", "use": "", "ops": "Stay here"}
	if talk == "greeting":
		return {"words": "Hello. I look after the systems on this ring. Want to find out why you can stand here? Or look round alone, that is fine too.", "use": "Show me", "ops": "Look round alone"}
	match _next_topic():
		"life": return {"words": "Next I can show you what keeps us breathing and cool. It is in the next room but one, against the spin.", "use": _show_or_lead("life"), "ops": "Not now"}
		"weight": return {"words": "I can also show you why you can stand here at all. That is best tried by the ladder.", "use": _show_or_lead("weight"), "ops": "Not now"}
	return {"words": "Spin for weight, a machine for the air, light for the heat. That is this ring. Ask me again any time.", "use": "Weight again", "ops": "Air and heat again"}

func _show_or_lead(which: String) -> String:
	return "Show me" if engineer.apart_m(_stand_of(which)["at"]) < ALREADY_THERE_M else "Lead the way"

func update_card(screen: Vector2) -> void:
	if not has_the_word() or host.learning != null and host.learning.open >= 0 or host.ship_map != null and host.ship_map.visible:
		card.visible = false
		return
	var now: Dictionary = lesson().card() if topic != "" else _words_now()
	var near := _visitor_within(VOICE_WITHIN_M)
	card.show_words("Engineer" if near else "Engineer, on the headset", now["words"], "" if WfInput.compact() else _keys(now), now.get("certainty", ""), now.get("bars", []))
	card.place(screen)

func _keys(now: Dictionary) -> String:
	var acts := []
	for act in [["use", "exc.use"], ["ops", "exc.ops"]]:
		if str(now.get(act[0], "")) != "":
			acts.append("%s %s" % [host.key(act[1]), now[act[0]]])
	return "   ".join(acts)

func remote_camera() -> Dictionary:
	return card.beside_the_card(lesson().remote_camera(), host._upright()) if topic == "life" else {}

## The engineer on the way or the lever to go to, for the walk's pointer: {} when neither is wanted.
func pointer() -> Dictionary:
	if heading_for != "":
		var face := engineer.here() + engineer.up_at(engineer.here()) * GREETING_FACE_M
		return {"p": face, "distance_m": engineer.apart_m(host.actor.global_position), "frame": host.frames[host.ring_ids[0]], "label": "Engineer"}
	var name: String = lesson().lever_wanted() if topic == "life" else ""
	if name == "" or lesson().at_lever() or not lesson().levers.has(name):
		return {}
	var at: Vector3 = lesson().levers[name]["at"]
	return {"p": at, "distance_m": engineer.between_m(host.actor.global_position, at), "frame": host.frames[host.ring_ids[0]], "label": {"air": "CO₂ lever", "cooling": "Cooling lever"}[name]}

func record() -> Dictionary:
	return {"here": engineer != null, "topic": topic, "beat": lesson().beat if topic != "" else talk, "leads_to": heading_for, "done": kept["done"].keys(),
		"apart_m": snappedf(engineer.apart_m(host.actor.global_position), 0.01) if engineer != null else -1.0}
