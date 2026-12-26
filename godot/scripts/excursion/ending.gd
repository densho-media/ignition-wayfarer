class_name WfEnding
extends RefCounted
## The end of the habitat tour: once the visitor stands still, the view leaves the ring they walked, draws back until the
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
var told := false
var showing := false
var shown_for_s := 0.0
var _still_s := 0.0
var _looked := false

func _init(of: WfExcursion, layer: CanvasLayer) -> void:
	host = of
	layer.add_child(card)

func _is_over() -> bool:
	return host.tour != null and host.tour.complete()

func step(dt: float) -> void:
	if not _looked:
		_looked = true
		told = _is_over()
	if showing:
		shown_for_s += dt
		if _steps_off():
			close()
		return
	if told or not _is_over():
		return
	_still_s = _still_s + dt if host.actor.linear_velocity.length() < WfExcursion.STANDING_M_S and not _busy() else 0.0
	if _still_s > STANDS_STILL_FOR_S:
		told = true
		showing = true
		shown_for_s = 0.0
		_still_s = 0.0

func _busy() -> bool:
	return host.mentor != null and host.mentor.teaches_or_leads() or host.learning != null and host.learning.open >= 0 or host.set_view != null and host.set_view.active

func _steps_off() -> bool:
	return host.move_input().length() > TAKES_A_STEP

func close() -> void:
	showing = false
	card.visible = false

func words() -> String:
	return "%s\nThis is what you walked through. Fly round it next, take the helm, or see the rooms as film sets in the Set view." % host.tour.how_far()

func update_card(screen: Vector2) -> void:
	if not showing:
		return
	var acts := []
	if not WfInput.compact():
		acts = ["%s %s" % [host.key("exc.use"), "Go outside"], "%s Helm" % host.key("exc.helm"), "%s Back inside" % host.key("exc.ops")]
	card.show_words("Tour complete", words(), "   ".join(acts), "", [])
	card.place(screen)

## From beside the rings out to the whole ship, in the vehicle's axes.
func remote_camera() -> Dictionary:
	if not showing:
		return {}
	var share := smoothstep(0.0, 1.0, minf(shown_for_s / DRAWS_BACK_FOR_S, 1.0))
	var rings_x := (host.frames[host.ring_ids[0]]["rest"] as Vector3).x
	var bearing := lerpf(FIRST_BEARING_RAD, LAST_BEARING_RAD, share) + maxf(shown_for_s - DRAWS_BACK_FOR_S, 0.0) * DRIFT_RAD_S
	var screen := host.get_viewport().get_visible_rect().size
	var away := lerpf(NEAR_M, FAR_M * maxf(1.0, FAR_FITS_ASPECT / screen.aspect()), share)
	var target := Vector3(lerpf(rings_x, 0.0, share), 0.0, 0.0)
	var toward := Vector3(cos(bearing) * cos(RISES_RAD), sin(RISES_RAD), sin(bearing) * cos(RISES_RAD))
	return WfMentorCard.beside_the_card({"eye": WfLine.vehicle(target + toward * away), "target": WfLine.vehicle(target)}, host._upright())
