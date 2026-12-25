class_name WfEnding
extends RefCounted
## The end of the habitat tour and of the crew shift: once the visitor stands still, the view leaves the ring they walked, draws back until the
## whole ship is in the picture and says what to do next. The first step they take brings them back inside. SIMULATION_ONLY.

const STANDS_STILL_FOR_S := 1.5
const DRAWS_BACK_FOR_S := 9.0
const NEAR_M := 75.0
const FAR_M := 330.0
const FAR_FITS_ASPECT := 0.8
const RISES_RAD := 0.32
const FIRST_BEARING_RAD := 2.0
const LAST_BEARING_RAD := 1.25
const DRIFT_RAD_S := 0.012
const TAKES_A_STEP := 0.3

var host: WfExcursion
var card := WfMentorCard.new()
var told := {}
var showing := ""
var shown_for_s := 0.0
var _still_s := 0.0

func _init(of: WfExcursion, layer: CanvasLayer) -> void:
	host = of
	layer.add_child(card)

func _is_over(which: String) -> bool:
	return host.tour != null and host.tour.complete() if which == "tour" else host.worker != null and host.worker.complete()

func step(dt: float) -> void:
	if told.is_empty():
		for which in ["tour", "shift"]:
			told[which] = _is_over(which)
	if showing != "":
		shown_for_s += dt
		if _steps_off():
			close()
		return
	for which in told:
		if told[which] or not _is_over(which):
			continue
		_still_s = _still_s + dt if host.actor.linear_velocity.length() < WfExcursion.STANDING_M_S and not _busy() else 0.0
		if _still_s > STANDS_STILL_FOR_S:
			told[which] = true
			showing = which
			shown_for_s = 0.0
			_still_s = 0.0

func _busy() -> bool:
	return host.mentor != null and host.mentor.teaches_or_leads() or host.learning != null and host.learning.open >= 0 or host.set_view != null and host.set_view.active

func _steps_off() -> bool:
	return host.move_input().length() > TAKES_A_STEP

func close() -> void:
	showing = ""
	card.visible = false

func use_label() -> String:
	return "Go outside" if showing == "tour" else ""

func ops_label() -> String:
	return "Back inside" if showing != "" else ""

func words() -> String:
	if showing == "tour":
		return "%s\nThis is what you walked through. Fly round it next, take the helm, or see the rooms as film sets in the Set view." % host.tour.how_far()
	return "Shift done. You came from the turning ring to the still middle of this ship.\nNext: an inspection outside, the helm, or a walk round the ring."

func update_card(screen: Vector2) -> void:
	if showing == "":
		return
	var acts := []
	if not WfInput.compact():
		acts = ["%s %s" % [host.key("exc.use"), "Go outside" if showing == "tour" else "Inspection outside"], "%s Helm" % host.key("exc.helm"), "%s Back inside" % host.key("exc.ops")]
	card.show_words("Tour complete" if showing == "tour" else "Crew shift complete", words(), "   ".join(acts), "", [])
	card.place(screen)

## From beside the rings out to the whole ship, in the vehicle's axes.
func remote_camera() -> Dictionary:
	if showing == "":
		return {}
	var share := smoothstep(0.0, 1.0, minf(shown_for_s / DRAWS_BACK_FOR_S, 1.0))
	var rings_x := (host.frames[host.ring_ids[0]]["rest"] as Vector3).x
	var bearing := lerpf(FIRST_BEARING_RAD, LAST_BEARING_RAD, share) + maxf(shown_for_s - DRAWS_BACK_FOR_S, 0.0) * DRIFT_RAD_S
	var screen := host.get_viewport().get_visible_rect().size
	var away := lerpf(NEAR_M, FAR_M * maxf(1.0, FAR_FITS_ASPECT / screen.aspect()), share)
	var target := Vector3(lerpf(rings_x, 0.0, share), 0.0, 0.0)
	var toward := Vector3(cos(bearing) * cos(RISES_RAD), sin(RISES_RAD), sin(bearing) * cos(RISES_RAD))
	return WfMentorCard.beside_the_card({"eye": WfLine.vehicle(target + toward * away), "target": WfLine.vehicle(target)}, host._upright())
