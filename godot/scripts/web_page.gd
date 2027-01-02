class_name WfWebPage
extends RefCounted
## WEB-002: the few words the Godot scenes exchange with the browser page (web/play/shell.html). Native builds get the defaults.
## The page says which experience was chosen (its #hash: "interior" the walk, "exterior" or "eva" EVA Operations); the scenes tell the
## page when they change scene (so its title, Exit link and address follow) and publish a small state record once a second for the
## browser check (window.wayfarerWalk, window.wayfarerEva). Display plumbing only: no spacecraft fact lives here.

static func _web() -> bool:
	return OS.has_feature("web") and Engine.has_singleton("JavaScriptBridge")

## The experience the page asked for, from its hash: "exterior", "interior" or "" (no page, or no hash).
static func requested() -> String:
	if not _web():
		return ""
	var h = JavaScriptBridge.eval("location.hash", true)
	var s := String(h).to_lower() if h != null else ""
	if s.contains("helm"):                       # WF-9 (#93): #helm, fly the ship
		return "helm"
	if s.contains("eva") or s.contains("exterior"):
		return "exterior"
	if s.contains("interior"):
		return "interior"
	return ""

## LOCO-001: the start the page asked for within its experience: "deadship" (#interior-deadship: the ring start with the DS-1 training),
## "systems" (#interior-systems: the ring start with the SYS-001 proof), "airflow" (#interior-airflow: the ring start with the SYS-002 demo),
## "shared-air" (#interior-shared-air: the ring start with the DS-2B training), "borrowed-air" (#interior-borrowed-air: DS-2C), "dark-bus"
## (#interior-dark-bus: DS-3),
## "excursion" (#interior-excursion: the full walk from the station),
## "walkway" (#exterior-walkway: standing on the magnetic boots), "hatch" (#exterior-hatch or the older #eva: EVA Operations at the EVA hatch), or "" (each experience's default: its tour).
static func start_variant() -> String:
	if not _web():
		return ""
	var h = JavaScriptBridge.eval("location.hash", true)
	var s := String(h).to_lower() if h != null else ""
	if s.contains("tour"):                       # #interior-tour: the Habitat Tour; #exterior-tour: the flight round the ship
		return "tour"
	if s.contains("shift"):                      # #interior-shift: a worker's shift from ring A into the trunk (WF-6)
		return "shift"
	if s.contains("walkway"):
		return "walkway"
	if s.contains("shared-air"):                 # before "airflow" and "deadship": DS-2B's own start
		return "shared-air"
	if s.contains("borrowed-air"):
		return "borrowed-air"
	if s.contains("dark-bus"):
		return "dark-bus"
	if s.contains("deadship"):
		return "deadship"
	if s.contains("airflow"):
		return "airflow"
	if s.contains("systems"):
		return "systems"
	if s.contains("excursion") or s.contains("station"):
		return "excursion"
	if s.contains("ring-exit"):                  # #exterior-ring-exit: out of a turning ring, not linked yet (#382)
		return "ring-exit"
	if s.contains("first"):
		return "first_flight"
	if s.contains("hatch") or s == "#eva":
		return "hatch"
	return ""

## The short assignment the page asked for ("ball" for #interior-assignment-ball), or "".
static func assignment() -> String:
	var hash = ask("location.hash")
	return str(hash).to_lower().get_slice(WfAssignments.IN_THE_ADDRESS, 1) if hash != null and WfAssignments.IN_THE_ADDRESS in str(hash) else ""

static func reduced_motion() -> bool:
	return _web() and bool(JavaScriptBridge.eval("window.matchMedia('(prefers-reduced-motion: reduce)').matches", true))

## The page was opened again by a reload, not from a link.
static func reloaded() -> bool:
	return _web() and bool(JavaScriptBridge.eval("(performance.getEntriesByType('navigation')[0] || {}).type === 'reload'", true))

## The visit left from `perspective` is opened there again, by a reload or by Continue, and not at another start of its own.
static func goes_on(perspective: String) -> bool:
	return requested() == perspective and (reloaded() or start_variant() == "")

## The one visit the browser keeps (web/play/visit.js, #442).
static func kept_visit() -> String:
	var text = ask("window.wayfarerVisit ? window.wayfarerVisit.text() : ''")
	return str(text) if text != null else ""

static func keep_visit(record: String) -> void:
	ask("window.wayfarerVisit && void window.wayfarerVisit.keep(%s);" % JSON.stringify(record))

static func where_the_visit_is_kept() -> String:
	var words = ask("window.wayfarerVisit ? window.wayfarerVisit.where() : ''")
	return str(words) if words else "Kept while the game runs."

static func begin_anew(experience: String) -> void:
	ask("window.wayfarerScene && void window.wayfarerScene(%s, '', true);" % JSON.stringify(experience))

## A line for the visitor that waits on the page until they have read it.
static func tell(words: String) -> void:
	ask("window.wayfarerTell && void window.wayfarerTell(%s);" % JSON.stringify(words))

## The room of ring A the page asked the walk to start in ("A1" for #interior-room-a1, Ship 3D's cut-away), or "".
static func start_room() -> String:
	if not _web():
		return ""
	var h = JavaScriptBridge.eval("location.hash", true)
	var s := String(h).to_upper() if h != null else ""
	return s.get_slice("-ROOM-", 1) if s.contains("-ROOM-") else ""

## Tell the page which experience and start variant now run (it updates its title, Exit link and the address hash, which a reload opens).
static func scene(experience: String, variant := "") -> void:
	if _web():
		JavaScriptBridge.eval("window.wayfarerScene && window.wayfarerScene(%s, %s);" % [JSON.stringify(experience), JSON.stringify(WfAssignments.address(variant))], true)

## The page answers a press for another perspective at once, before the scene change holds the browser still;
## answer_painted() returns in the next frame, once the browser had its chance to draw it.
static func leaving_for(experience: String) -> void:
	if _web():
		JavaScriptBridge.eval("window.wayfarerLeavingFor && window.wayfarerLeavingFor(%s);" % JSON.stringify(experience), true)

static func arrived() -> void:
	if _web():
		JavaScriptBridge.eval("window.wayfarerArrived && window.wayfarerArrived();", true)

static func answer_painted(tree: SceneTree) -> void:
	if _web():
		var asked_in := Engine.get_process_frames()
		while Engine.get_process_frames() == asked_in:
			await tree.process_frame

## Publish a small state record to the page (the browser check reads it; nothing in the page acts on it).
static func publish(name: String, state: Dictionary) -> void:
	if _web():
		JavaScriptBridge.eval("window.%s = %s;" % [name, JSON.stringify(state)], true)

## Runs a line of page script and returns its answer, or null without a page.
static func ask(script: String):
	return JavaScriptBridge.eval(script, true) if _web() else null

## A visitor's setting: in the browser's own storage where there is one, and in a file.
static func keep(browser_key: String, path: String, text: String) -> void:
	ask("try{localStorage.setItem(%s,%s)}catch(e){}" % [JSON.stringify(browser_key), JSON.stringify(text)])
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file != null:
		file.store_string(text)

static func kept(browser_key: String, path: String) -> String:
	var text = ask("(function(){try{return localStorage.getItem(%s)||''}catch(e){return ''}})()" % JSON.stringify(browser_key))
	return str(text) if text else FileAccess.get_file_as_string(path) if FileAccess.file_exists(path) else "null"
