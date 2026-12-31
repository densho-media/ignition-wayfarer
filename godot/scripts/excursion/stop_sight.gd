class_name WfStopSight
extends RefCounted
## The one thing worth knowing at a room of the habitat tour: Use shows the room through its film set's saved cameras with a sentence about
## it, and the stop counts as visited after that, not after walking past. Display only.

const SET_OF := {"HABITATION": "berths", "WORK_MEDICAL_OPS": "workshop", "LIFE_SUPPORT_GARDEN_COMMON": "garden"}
const WORTH_KNOWING := {
	"berths": "Six beds, and all of them lie along the ship. That way, rolling over in your sleep does not make you dizzy in the turning ring.",
	"workshop": "One room for repairs and for the doctor. Things have weight here, so tools, parts and patients stay where you put them.",
	"garden": "Fresh food grows beside the table where the crew eats. The garden is too small to clean the air: a machine does that."}
const VIEWS := ["wide", "table"]
const STEPS_AWAY := 0.35

var host: WfExcursion
var card := WfMentorCard.new()
var shown := {}                          # the checkpoint being looked at, {} for none
var view_i := 0

func _init(of: WfExcursion) -> void:
	host = of
	host.layer.add_child(card)

func is_open() -> bool:
	return not shown.is_empty()

func _set_of(cp: Dictionary) -> Dictionary:
	var wanted: String = SET_OF.get(cp.get("function", ""), "")
	for q in host.manifest.get("look", {}).get("film_sets", {}).get("sets", []):
		if q["id"] == wanted:
			return q
	return {}

func has_something(cp: Dictionary) -> bool:
	return not _set_of(cp).is_empty()

## The tour's stop at hand that still has something to show, {} for none.
func at_hand() -> Dictionary:
	if host.move != "WALK" or host.mentor != null and host.mentor.has_the_word():
		return {}
	for cp in host.tour.checkpoints:
		if cp["kind"] == "point" and not host.tour.is_done(cp) and host.tour.stands_at(cp) and has_something(cp):
			return cp
	return {}

func wants_use_first() -> bool:
	return is_open() or not at_hand().is_empty()

func use_label() -> String:
	if is_open():
		return "Next stop" if not host.tour.complete() else "Done"
	return "Look closer" if not at_hand().is_empty() else ""

func ops_label() -> String:
	return "Another view" if is_open() else ""

func use() -> void:
	if is_open():
		close()
		return
	shown = at_hand()
	view_i = 0
	host.tour.tick_off(shown)

func ops() -> void:
	view_i = (view_i + 1) % VIEWS.size()

func close() -> void:
	shown = {}
	card.visible = false

func step() -> void:
	if is_open() and (host.move != "WALK" or host.move_input().length() > STEPS_AWAY):
		close()

func update_card(screen: Vector2) -> void:
	if not is_open():
		return
	var keys := "" if WfInput.compact() else "%s %s   %s %s" % [host.key("exc.use"), use_label(), host.key("exc.ops"), ops_label()]
	card.show_words(shown["title"], WORTH_KNOWING[_set_of(shown)["id"]], keys, "", [])
	card.place(screen)

func remote_camera() -> Dictionary:
	if not is_open():
		return {}
	var q := _set_of(shown)
	for c in q["cameras"]:
		if c["id"] == VIEWS[view_i]:
			return {"eye": WfLine.vehicle(_point(c["at"])), "target": WfLine.vehicle(_point(c["look"])), "up": _point(c["up"]), "fov_deg": c["fov_deg"], "frame": host.ring_ids[int(q["ring"]) - 1]}
	return {}

func _point(p: Array) -> Vector3:
	return Vector3(p[0], p[1], p[2])
