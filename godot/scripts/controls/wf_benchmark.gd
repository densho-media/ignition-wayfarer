extends Node
## #145: the opt-in browser benchmark (-- --benchmark, Status › Benchmark). It moves the visitor the same way in every run and on
## every device, through the touch layer's own channels (WfInput.set_virtual, add_look, trigger), so a measured window always draws
## a moving view and never waits for a person. WfInput keeps prompts off and uses a separate profile, so a benchmark visit neither
## asks the first-visit questions nor changes the visitor's saved controls.

const WALK_PERIOD_S := 10.0
const WALK_TURN_S := 2.0
const WALK_SWAY_RAD_PER_S := 0.12
const EVA_THRUST := 0.25
const EVA_PULSE_PERIOD_S := 8.0
const EVA_PULSE_S := 1.5
const EVA_LOOK_RAD_PER_S := 0.25
const HELM_LOOK_RAD_PER_S := 0.08
const HELM_WARP_STEPS := 1
const HELM_WARP_AFTER_S := 2.0

var I: Node
var perspective := ""
var in_perspective_s := 0.0
var warp_steps_done := 0

func _ready() -> void:
	I = get_parent()
	process_mode = Node.PROCESS_MODE_ALWAYS

func _process(delta: float) -> void:
	if WfSession.perspective != perspective:
		perspective = WfSession.perspective
		in_perspective_s = 0.0
		warp_steps_done = 0
		I.release_touch()
	in_perspective_s += delta
	match perspective:
		"interior": _walk(delta)
		"exterior": _drift(delta)
		"helm": _fly(delta)

func _walk(delta: float) -> void:
	var phase_s := fmod(in_perspective_s, WALK_PERIOD_S)
	var turning := phase_s >= WALK_PERIOD_S - WALK_TURN_S
	I.set_virtual("player.move_forward", 0.0 if turning else 1.0)
	var yaw_rad_per_s := PI / WALK_TURN_S if turning else WALK_SWAY_RAD_PER_S * sin(TAU * phase_s / WALK_PERIOD_S)
	I.add_look(Vector2(yaw_rad_per_s * delta, 0.0))

func _drift(delta: float) -> void:
	var pulsing := fmod(in_perspective_s, EVA_PULSE_PERIOD_S) < EVA_PULSE_S
	I.set_virtual("evaops.fwd", EVA_THRUST if pulsing else 0.0)
	I.add_look(Vector2(EVA_LOOK_RAD_PER_S * delta, 0.05 * sin(in_perspective_s / 3.0) * delta))

func _fly(delta: float) -> void:
	if warp_steps_done < HELM_WARP_STEPS and in_perspective_s >= HELM_WARP_AFTER_S and I.trigger("helm.warp_up"):
		warp_steps_done += 1
	I.add_look(Vector2(HELM_LOOK_RAD_PER_S * delta, 0.0))
