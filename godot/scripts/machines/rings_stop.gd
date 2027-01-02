class_name WfRingsStop
extends RefCounted
## The page that says why ship time waits (WfRingVoyage): both rings with what runs short, the way to the machine that helps, and the last port.
## It stands over whatever view the visitor is in.

var _voyage: WeakRef
var _sheet: WfTrainingConsole = null
var _over: CanvasLayer = null

func _init(of: WfRingVoyage) -> void:
	_voyage = weakref(of)

func is_shown() -> bool:
	return _sheet != null and _sheet.visible

func show_why() -> void:
	var voyage: WfRingVoyage = _voyage.get_ref()
	if _sheet == null:
		_sheet = WfTrainingConsole.new()
		_sheet.visible = false
		_sheet.left_by_key.connect(close)
		_over = CanvasLayer.new()
		WfSession.add_child(_over)
		_sheet.stand_over(_over)
	var choices := []
	var place := voyage.rings.helps_at()
	if not place.is_empty():
		choices.append([WfMenuPlace.make("Go to the " + str(place["title"]).to_lower(), "map", "", "", WfMenuPlace.Tone.MAIN), _go_to.bind(place)])
	if not voyage.last_port.is_empty():
		choices.append([WfMenuPlace.make("Back to the last port", "berth", "", "as you left it"), func(): voyage.command_helm("back")])
	_sheet.show_page("Ship time waits", voyage.rings.why().replace(". ", ".\n"), WfRingsStopPicture.new(voyage.rings), choices + [[WfMenuPlace.make("Close", "close", WfMenuSheet.CLOSE), close]])
	_sheet.choose(0)

func close() -> void:
	if is_shown():
		_sheet.close()

func _go_to(place: Dictionary) -> void:
	WfMapGoal.lead_to(place)
	close()
	if WfSession.perspective == "helm":
		WfSession.switch("interior")

func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and is_instance_valid(_over):
		_over.queue_free()
