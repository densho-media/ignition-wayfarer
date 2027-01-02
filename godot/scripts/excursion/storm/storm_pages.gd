class_name WfStormPages
extends RefCounted
## The pages of the storm practice in the panel of the missions: where the warning finds the visitor, the warning, what stays on, the doses.

const STARTS := "storm-starts"
const WARNING := "storm-warning"
const KEEP := "storm-keep"
const MODES := [STARTS, WARNING, KEEP]
const HERE_NOTE := "You are here"

static var _asked_to_shut := false

static func open(touch, page: String) -> void:
	touch.mouse_before = Input.mouse_mode
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_asked_to_shut = false
	touch._open(page)

static func offer(touch) -> void:
	if WfStormPractice.on():
		touch._panel_button("A radiation storm", touch._open.bind(STARTS), "sunlight", "", WfMenuPlace.Tone.PLAIN, "The way to the refuge")

static func show(touch, page: String) -> void:
	match page:
		STARTS: _show_the_starts(touch)
		WARNING: _show_the_warning(touch)
		KEEP: _show_what_stays_on(touch)
		"reason": _show_the_reason(touch)
		_: _show_how_it_stands(touch)

static func _show_the_starts(touch) -> void:
	WfSession.keeping.emit()
	var here := WfStormPractice.start_where_the_visitor_is()
	touch.panel.begin("A radiation storm", "A practice. Where does the warning find you?", WfStormWayPicture.of_the_starts())
	for start in WfStormPractice.STARTS:
		var is_here: bool = start["id"] == here
		touch._panel_button(start["title"], touch._answered.bind(WfAssignments.begin.bind(start["id"])), start["icon"], start["at"],
			WfMenuPlace.Tone.MAIN if is_here else WfMenuPlace.Tone.PLAIN, HERE_NOTE if is_here else "")
	touch._close_button("Back", touch._open.bind("assignments" if WfAssignments.under_way() == "" else "assignment"))

static func _show_the_warning(touch) -> void:
	var way := way_to_the_refuge()
	touch.panel.begin("Radiation storm", "%s. The refuge is %d m away." % [WfStormPractice.time_words(), roundi(WfDeckWay.length_m(way))], WfStormWayPicture.of_a_way(way))
	touch._panel_button("Go now", touch._answered.bind(WfStormPractice.go), "run", "", WfMenuPlace.Tone.MAIN)
	touch._panel_button("Finish the work first", touch._answered.bind(WfStormPractice.finish_the_work_first), "clock", "", WfMenuPlace.Tone.PLAIN,
		"%d more hours here" % roundi(float(WfStormPractice.package()["late_h"])))

static func way_to_the_refuge() -> Array:
	var at: Vector3 = WfSession._locator.call()
	var zone := WfShipPlan.OUTSIDE if WfSession.perspective == "exterior" else WfStormInside.zone_now()
	return WfShipPlan.of_the_ship().way({"zone": zone, "p": at}, WfShipPlaces.by_id(WfStormPractice.REFUGE))

static func _show_what_stays_on(touch) -> void:
	touch.panel.begin("What stays on for three days?", "Nobody leaves the refuge until the storm is over.", WfListPicture.new())
	for load in WfStormPractice.LOADS:
		var asleep := WfStormPractice.is_asleep(load["id"])
		var wrong: bool = _asked_to_shut and asleep and WfStormPractice.has_to_run(load["id"])
		touch._panel_button(load["title"], _switch.bind(touch, load["id"]), load["icon"], "list",
			WfMenuPlace.Tone.BAD if wrong else WfMenuPlace.Tone.OFF if asleep else WfMenuPlace.Tone.ON, load["without_it"] if asleep else "On")
	touch._panel_button("Shut the door", _shut.bind(touch), "shut", "", WfMenuPlace.Tone.MAIN)
	touch._close_button()

static func _switch(touch, load_id: String) -> void:
	WfStormPractice.switch_load(load_id)
	touch._show_panel()

static func _shut(touch) -> void:
	if WfStormPractice.missing().is_empty():
		touch.close_panel()
		WfStormPractice.shut_the_door()
		return
	_asked_to_shut = true
	touch._show_panel()

static func _show_how_it_stands(touch) -> void:
	if not WfAssignments.finished():
		touch.panel.begin("A radiation storm", WfStormPractice.goal_line() + ".", WfStormWayPicture.of_a_way(way_to_the_refuge()))
		touch._panel_button("Go on", touch.close_panel, "run", "", WfMenuPlace.Tone.MAIN)
		_offer_the_rest(touch)
		touch._panel_button("End, back to your visit", touch._answered.bind(WfAssignments.end), "leave")
		return
	touch.panel.begin("The storm is over", WfAssignments.words() + _what_ran_for_nobody(), WfStormDosePicture.new())
	touch._panel_button("End, back to your visit", touch._answered.bind(WfAssignments.end), "leave", "", WfMenuPlace.Tone.MAIN)
	_offer_the_rest(touch)
	touch._close_button()

static func _what_ran_for_nobody() -> String:
	var idle := WfStormPractice.runs_for_nobody().map(func(load): return str(load["title"]).to_lower())
	return "" if idle.is_empty() else " %s ran for nobody." % " and ".join(idle).capitalize()

static func _offer_the_rest(touch) -> void:
	touch._panel_button("Start again", touch._answered.bind(WfAssignments.begin_again), "again")
	touch._panel_button("Start elsewhere", touch._open.bind(STARTS), "map")
	touch._panel_button("Why?", touch._open.bind("reason"), "why")

static func _show_the_reason(touch) -> void:
	touch.panel.begin("A radiation storm", WfAssignments.explanation(), WfStormDosePicture.new() if WfAssignments.finished() else WfStormWayPicture.of_a_way(way_to_the_refuge()), true)
	touch._close_button("Back", touch._open.bind("assignment"))
