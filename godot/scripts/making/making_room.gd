class_name WfMakingRoom
extends WfMachine
## A room of ring B where a visitor makes, tests or trains something: the page follows the steps of the work, and one rule stands behind it.
## A practice piece of its own; it reads and changes nothing of the running ship. A room is one file in making/rooms.

signal changed

const REAL_TIME_HOURS_A_SECOND := 1.0 / WfLiveRing.HOUR_S

var id := ""                            # of its numbers in wf_ring_b_making.json
var at_deg := 0.0
var numbers := {}
var _told: Variant = null

func _init() -> void:
	ring = "RING_B"
	hours_a_second = REAL_TIME_HOURS_A_SECOND

func begin() -> void:
	pass

## [[WfMenuPlace, what it does], ...]; empty while something moves on its own.
func choices() -> Array:
	return []

func rule() -> WfMachinePart:
	return null

func pass_seconds(_dt: float) -> void:
	pass

## Shows the page again when what can be done next is no longer what it was.
func tell_if_new(state: Variant) -> void:
	if state != _told:
		_told = state
		changed.emit()

static func main(called: String, drawn_as: String, does: Callable) -> Array:
	return [WfMenuPlace.make(called, drawn_as, "", "", WfMenuPlace.Tone.MAIN), does]

static func also(called: String, drawn_as: String, does: Callable, spot := "") -> Array:
	return [WfMenuPlace.make(called, drawn_as, spot), does]
