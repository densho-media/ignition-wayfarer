class_name WfGlanceMenu
extends RefCounted
## The picture of the whole ship as a menu (#445): eight parts to press, a name and one line for the pressed one, and the way to the place that
## helps. The same over the walk, the spacewalk and the helm. Switched off in the published game; --with-ship-glance shows it.

const PART := "ship-glance"
const NAME := "The ship now"
const NOTE := "How it is"
const ICON := "readings"

var chosen := ""
var before_leading := Callable()        # what the place it was opened from puts away first

static func is_on() -> bool:
	return WfTrial.on(PART) and not WfGlanceState.read_samples().is_empty()

func show_on(sheet: WfMenuSheet, scene: Node, close: Callable, again: Callable) -> void:
	var guide := guide_of(scene)
	var state := WfGlanceState.now()
	var picture := WfGlancePicture.of(state, chosen, guide.here().get("p", Vector3.INF) if guide != null else Vector3.INF)
	sheet.begin(_title(state), "" if chosen == "" else picture.told[chosen]["says"], picture)
	for place: WfGlancePlace in picture.places():
		place.pressed.connect(_choose.bind(place.spot, again))
		sheet.add(place)
	if chosen != "" and guide != null:
		_offer_the_help(sheet, picture.told[chosen]["helps"], scene, guide, close)
	if state.is_sample:
		_button(sheet, "Another example", "again", func(): WfGlanceState.show_the_next_moment(); chosen = ""; again.call()).note = "Not your visit"

func hand_the_keyboard_what_matters(sheet: WfMenuSheet) -> void:
	var marks := sheet.map.places().filter(func(place): return place is WfGlancePlace and not place.is_queued_for_deletion())
	if sheet.get_viewport().gui_get_focus_owner() in marks:
		marks.sort_custom(func(a, b): return a.radius() > b.radius())
		(marks.filter(func(mark): return mark.spot == chosen) + marks)[0].grab_focus()

func _title(state: WfGlanceState) -> String:
	return WfGlanceState.NAMES[chosen] if chosen != "" else "The ship waits for you" if state.people_wait() else NAME

func _choose(id: String, again: Callable) -> void:
	chosen = "" if chosen == id else id
	again.call()

func _offer_the_help(sheet: WfMenuSheet, helps: Array, scene: Node, guide: WfMapGuide, close: Callable) -> void:
	for i in helps.size():
		_button(sheet, helps[i][1], helps[i][2], _lead_to.bind(helps[i][0], scene, guide, close), WfMenuPlace.Tone.MAIN if i == 0 else WfMenuPlace.Tone.PLAIN)

func _button(sheet: WfMenuSheet, name: String, icon: String, does: Callable, tone := WfMenuPlace.Tone.PLAIN) -> WfMenuPlace:
	var place := WfMenuPlace.make(name, icon, "", "", tone)
	place.pressed.connect(does)
	return sheet.add(place)

func _lead_to(place: Dictionary, scene: Node, guide: WfMapGuide, close: Callable) -> void:
	close.call()
	if before_leading.is_valid():
		before_leading.call()
	if place["zone"] == WfShipPlan.HELM and guide is WfHelmMapGuide:
		return
	guide.go(place)

static func guide_of(scene: Node) -> WfMapGuide:
	var map = scene.get("ship_map") if scene != null else null
	if map != null:
		return map.guide
	return WfFlightMapGuide.new(scene) if scene is WfEvaOps else null
