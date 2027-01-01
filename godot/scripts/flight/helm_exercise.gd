class_name WfHelmExercise
extends Node
## An exercise at the helm on a flight of its own (#249, #253): the ship's real flight waits untouched, the engineer's card says what there
## is to decide, and two buttons decide it. What an exercise remembers stays in WfSession.practice. SIMULATION_ONLY.

const CARD_EDGE_PX := 10.0
const SPEAKER := "Engineer, on the headset"
const NOT_IN_AN_EXERCISE := ["helm.go", "helm.table", "helm.preview", "helm.guide", "helm.back", "helm.berth", "helm.throttle_up", "helm.throttle_down", "helm.yaw_left",
	"helm.yaw_right", "helm.pitch_up", "helm.pitch_down", "helm.warp_up", "helm.warp_down", "helm.test", "helm.view", "helm.skip"]

var card := WfMentorCard.new()
var beat := ""
var kept := {}                           # WfSession.practice
var _helm: Node3D

func setup(helm: Node3D) -> WfHelmExercise:
	_helm = helm
	kept = WfSession.practice
	helm.layer.add_child(card)
	_begin()
	WfSession.keeping.connect(keep)
	return self

func close() -> void:
	WfSession.keeping.disconnect(keep)
	WfSession.practice = _remembered()
	_clear_away()

func _clear_away() -> void:
	card.queue_free()

func _begin() -> void:
	pass

func keep() -> void:
	kept["beat"] = beat

func _remembered() -> Dictionary:
	return {}

func flown() -> WfVoyage:
	return null

func engine_share() -> float:
	return 0.0

func use() -> void:
	pass

func ops() -> void:
	pass

func act(id: String) -> bool:
	match id:
		"helm.use": use()
		"helm.ops": ops()
		"helm.camera": return has_the_camera()
		"helm.map": return not shows_the_map()
		_: return id in NOT_IN_AN_EXERCISE
	return true

# ---------------------------------------------------------------------------------------------------------------------------------- pictures

func refresh() -> void:
	var now := card_now()
	card.visible = not _helm.view_clear
	if card.visible:
		card.show_words(now["speaker"], now["words"], "" if WfInput.compact() else _keys(now), now["certainty"], now["bars"])
		_place_card(_helm.get_viewport().get_visible_rect().size)

## No walking stick stands at the helm, so on a phone held sideways the card may use the lower left corner.
func _place_card(picture: Vector2) -> void:
	card.place(picture)
	if WfInput.compact() and not _upright():
		card.position.y = picture.y - float(WfInput.touch.safe[3]) - CARD_EDGE_PX - card.size.y

func has_the_camera() -> bool:
	return false

func shows_the_map() -> bool:
	return true

func place_camera(_camera: Camera3D) -> void:
	pass

func _upright() -> bool:
	return _helm.held_upright()

# ------------------------------------------------------------------------------------------------------------------------------------ words

func card_now() -> Dictionary:
	var now := {"speaker": SPEAKER, "words": "", "use": "", "ops": "", "certainty": "", "bars": []}
	return now.merged(call("_card_" + beat), true)

func _keys(now: Dictionary) -> String:
	var parts := []
	for act_id in ["use", "ops"]:
		if now[act_id] != "":
			parts.append("[%s] %s" % [WfInput.label("helm." + act_id), now[act_id]])
	return "   ".join(parts)

func _leaving() -> String:
	return "Done" if WfAssignments.finished() else "Leave it" if WfAssignments.running("cooling") else "End practice"

func readings() -> String:
	return ""

func touch_state() -> Dictionary:
	var now := card_now()
	var actions := []
	if now["use"] != "":
		actions.append(["helm.use", now["use"], "primary"])
	if now["ops"] != "":
		actions.append(["helm.ops", now["ops"], "nav"])
	var camera_button := [] if has_the_camera() else [["helm.camera", "Cam"]]
	return {"move": "", "look": not has_the_camera(), "actions": actions, "menu": camera_button + [["helm.clear", "Clear view"], ["helm.inside", "Inside"]] + _menu(), "panels": [card, _helm.hud, _helm.corner_map]}

func _menu() -> Array:
	return [["helm.reset", "Start again"], ["helm.practice", "End practice"]]

func record() -> Dictionary:
	return {"beat": beat}
