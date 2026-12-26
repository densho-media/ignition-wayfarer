class_name WfFirstShift
extends RefCounted
## The optional first shift (#251): ring A with the systems engineer, the climb into the trunk, the inspection outside, the helm, free flight.
## The parts keep their own records (WfWorker, WfHabitatMentor, WfInspection, WfVoyage); this one joins them, says where the shift leads next
## and ends it. Nothing is locked: Outside and Helm skip ahead at any time. The Yard's scan is read from the page's own record and only
## repeated for the same fixture number. SIMULATION_ONLY, the fault at the Yard is simulated.

const PAGE_RECORD := "wayfarer-trainee"          # localStorage, written by web/play/trainee-state.js alone
const SCAN_ARGUMENT := "--yard-scan="            # native checks: --yard-scan=<fixture>:<pass|repair>
const SEEN_AT_THE_YARD := {"pass": "the one you saw pass its scan at Luna Yard", "repair": "the one you saw cracked, repaired and scanned again at Luna Yard"}
const YARD_RECORD := {"pass": "Its record from Luna Yard: sound at the first scan.",
	"repair": "Its record from Luna Yard: cracked, repaired, sound at the second scan. The repair is in the record, this model does not draw it."}

static func requested() -> bool:
	return "--shift" in OS.get_cmdline_user_args() or WfWebPage.start_variant() == "shift"

## The page opened the walk: the shift goes on, begins afresh after an ended one, or is left for the tour or the excursion.
static func opened_by_the_page() -> void:
	if not requested():
		WfSession.first_shift = {}
		return
	if WfSession.first_shift.has("ended_s"):
		WfSession.worker = {}
		WfSession.inspection = {}
		WfSession.first_shift = {}
	if WfSession.first_shift.is_empty():
		WfSession.first_shift = {"begun_s": snappedf(WfSession.clock_s, 0.01)}

static func under_way() -> bool:
	return not WfSession.first_shift.is_empty() and not WfSession.first_shift.has("ended_s")

static func heads_for_the_helm() -> bool:
	return under_way() and WfInspection.complete()

## The side line of the trunk the shift leads into next, "" where it leads elsewhere.
static func side_line() -> String:
	if heads_for_the_helm():
		return WfHelmVisit.LINE_ID
	return WfAirlockVisit.LINE_ID if under_way() and WfInspection.active() else ""

## Outside before the inspection was taken on, or before the airlock: the visitor skips there and the inspection comes along.
static func go_straight_outside() -> void:
	if not under_way() or WfInspection.complete():
		return
	if not WfInspection.selected():
		WfInspection.select(WfEvaPkg.load_package())
	if WfInspection.mark("suit"):
		WfInspection.set_flag("egress", true)

static func end() -> void:
	WfSession.first_shift["ended_s"] = snappedf(WfSession.clock_s, 0.01)
	WfSession.on_shift = false
	WfSession.publish()

static func welcome() -> String:
	return "Your first shift: feel the weight, climb out, check a fixture outside, take the ship out. %s and %s skip ahead at any time." % [
		"[" + WfInput.label("exc.eva") + "]", "[" + WfInput.label("exc.helm") + "]"]

static func minutes() -> int:
	return maxi(1, roundi((float(WfSession.first_shift.get("ended_s", WfSession.clock_s)) - float(WfSession.first_shift["begun_s"])) / 60.0))

# The fixture's way from the Yard ------------------------------------------------------------------------------------------------------------

## "pass", "repair", or "" when the visitor saw no scan of this fixture.
static func scan_seen(fixture: int) -> String:
	var seen := _page_record()
	var scan := str(seen.get("scan", ""))
	return scan if SEEN_AT_THE_YARD.has(scan) and int(seen.get("fixture", -1)) == fixture else ""

static func _page_record() -> Dictionary:
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with(SCAN_ARGUMENT):
			var said := argument.trim_prefix(SCAN_ARGUMENT).split(":")
			return {"fixture": int(said[0]), "scan": said[-1]}
	var text = WfWebPage.ask("(function(){try{return localStorage.getItem('%s')||''}catch(e){return ''}})()" % PAGE_RECORD)
	if text == null or str(text) == "":
		return {}
	var record = JSON.parse_string(str(text))
	return record["yard"] if record is Dictionary and record.get("yard") is Dictionary else {}
