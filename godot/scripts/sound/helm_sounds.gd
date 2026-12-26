class_name WfHelmSounds
extends WfSceneSounds
## At the helm: the picture stands outside in the vacuum, the ears stay on the bridge. The bridge's own sounds, and whatever the hull
## passes on: clamps, the tugs' pull, the ship turning, the main engine.

const LEAVING := {"MOORED": true, "PORT": true}

var helm: Node
var _phase := ""
var _opening := ""

func _init(of: Node) -> void:
	helm = of
	_opening = of.message

func _listen(_dt: float) -> void:
	var flight: WfFlightModel = helm.model
	if flight == null or not flight.ok:
		return
	if turned("flight", flight.get_instance_id()):
		_seen.clear()
	var practice: WfCoolingExercise = helm.practice
	var held := WfSession.flight_held and practice == null
	voice("bridge", "console", "ship", IN_AIR, 0.7)
	voice("ventilation", "air", "ship", IN_AIR, 0.22)
	var burns := flight.thrusting() and not held
	if burns:
		engine_at(helm.engine_glow.power, 1.0)
	if turned("burns", burns) and burns:
		event("ignition", "ship", THROUGH_STRUCTURE, 1.0)
	if flight is WfVoyage:
		_voyage(flight, held)
	if turned("said", helm.message) and helm.message_t > 0.0:
		message = helm.message
	guidance = practice.card.words if practice != null else _opening

func _voyage(voyage: WfVoyage, held: bool) -> void:
	if voyage.under_tow():
		voice("tow", "strain", "ship", THROUGH_STRUCTURE, 0.8)
	if voyage.phase in ["TURN", "FLIP"] and not held:
		voice("turning", "motor", "ship", THROUGH_STRUCTURE, 0.3, {"tone": 0.6, "caption": "turning"})
	if turned("phase", voyage.phase) and not held:
		event("chime", "ship", IN_AIR, 0.6)
		if voyage.phase == "TOW" and LEAVING.has(_phase):
			event("clamps", "ship", THROUGH_STRUCTURE, 1.0)
			event("departure", "cue", IN_AIR, 0.8)
	_phase = voyage.phase

func keep_on_screen(text: String) -> void:
	if text == helm.message:
		helm.message_t = maxf(helm.message_t, 0.5)
