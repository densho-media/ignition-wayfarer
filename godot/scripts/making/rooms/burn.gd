extends WfMakingRoom
## The burn deck: practise the moment when down moves. The ring stops, weight fades; the engine fires and the aft wall is the floor. The room itself
## never turns. Practice only: the ship's own ring and engine do nothing here.

enum Step {READY, STRAPPED, STOPPING, FLOATS, FIRES, BURNS, ENDS, FLOATS_AGAIN, SPINS_UP, DONE}
enum Side {FLOOR, CEILING, AFT, FRONT}

const SHOWN_AS := {Side.FLOOR: "the floor", Side.CEILING: "the ceiling", Side.AFT: "the aft wall", Side.FRONT: "the front wall"}
const ENDS_S := 2.0

var step := Step.READY
var share := 0.0
var guess := -1

func _init() -> void:
	super()
	id = "burn"
	name = "Burn deck"
	icon = "down"

func begin() -> void:
	step = Step.READY
	share = 0.0
	guess = -1

func floor_g() -> float:
	var full: float = numbers["floor_g"]
	match step:
		Step.STOPPING: return full * (1.0 - share) ** 2
		Step.SPINS_UP: return full * share ** 2
		Step.READY, Step.STRAPPED, Step.DONE: return full
	return 0.0

func aft_g() -> float:
	var full: float = numbers["thrust_g"]
	match step:
		Step.FIRES: return full * share
		Step.BURNS: return full
		Step.ENDS: return full * (1.0 - share)
	return 0.0

func in_ink() -> Color:
	return WfMenuLook.AIR if aft_g() == 0.0 else WfMenuLook.CHOSEN

func out_ink() -> Color:
	return in_ink()

func said() -> String:
	match step:
		Step.READY: return "The ring turns. It presses you to the floor. Down is the floor."
		Step.STRAPPED: return "Strapped in, your back to the aft wall. Watch the ball."
		Step.STOPPING: return "The ring slows for half an hour, shown in seconds. Weight fades."
		Step.FLOATS: return "No down at all. The engine will fire soon. Where will down be?" if guess < 0 else ("Right. " if guess == Side.AFT else "You say %s. " % SHOWN_AS[guess]) + "Fire the engine and see."
		Step.FIRES: return "The ship pushes forward. Everything loose falls aft."
		Step.BURNS: return "Down is the aft wall now. The room has not turned."
		Step.ENDS: return "The engine stops. Down goes away."
		Step.FLOATS_AGAIN: return "Everything floats. Start the ring again."
		Step.SPINS_UP: return "The ring turns again. Weight comes back."
	return "Down is the floor again. You stayed in the same seat."

func choices() -> Array:
	match step:
		Step.READY: return [next_step("Strap in", "hands", go_to.bind(Step.STRAPPED))]
		Step.STRAPPED: return [next_step("Stop the ring", "pause", go_to.bind(Step.STOPPING))]
		Step.FLOATS:
			if guess >= 0:
				return [next_step("Fire the engine", "flame", go_to.bind(Step.FIRES))]
			return [other_step("Ceiling", "up", say_down_is.bind(Side.CEILING), "ceiling"), other_step("Front wall", "next", say_down_is.bind(Side.FRONT), "front"),
				other_step("Floor", "down", say_down_is.bind(Side.FLOOR), "floor"), other_step("Aft wall", "previous", say_down_is.bind(Side.AFT), "aft")]
		Step.BURNS: return [next_step("Stop the engine", "shut", go_to.bind(Step.ENDS))]
		Step.FLOATS_AGAIN: return [next_step("Turn the ring", "again", go_to.bind(Step.SPINS_UP))]
		Step.DONE: return [next_step("Once more", "again", start_again)]
	return []

func say_down_is(side: Side) -> void:
	guess = side
	changed.emit()

func start_again() -> void:
	begin()
	changed.emit()

func go_to(next: Step) -> void:
	step = next
	share = 0.0
	changed.emit()

func lasts_s() -> float:
	match step:
		Step.STOPPING, Step.SPINS_UP: return numbers["ring_stop_shown_s"]
		Step.FIRES: return numbers["thrust_s"]
		Step.ENDS: return ENDS_S
	return 0.0

func pass_seconds(dt: float) -> void:
	if lasts_s() <= 0.0:
		return
	share = minf(share + dt / lasts_s(), 1.0)
	if share >= 1.0:
		go_to((step + 1) as Step)

func touch_picture() -> WfMenuPicture:
	return WfBurnPicture.new(self)

func rule() -> WfMachinePart:
	return WfMachinePart.make("Rooms never turn", "down", "When the engine fires, the aft wall is the floor. So everything holds in both.", WfMenuLook.CHOSEN, WfBurnPicture.reason)
