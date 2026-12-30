class_name WfRingLines
extends WfPowerPicture
## Touch, for the ring's power: the ship's two lines with the ring's loads on them (WfPowerPicture), and above them how the ring fares.

const READS_TALL_PX := 30.0
const PACE_WIDE_PX := 92.0

var machine: WfMachine
var _reads_at := Vector2.ZERO

func _init(of: WfMachine, now: Dictionary) -> void:
	super(now)
	machine = of

func arrange(places: Array, within: Rect2) -> void:
	_reads_at = Vector2(within.get_center().x, within.position.y + READS_TALL_PX * 0.4)
	super(places, within.grow_side(SIDE_TOP, -READS_TALL_PX))

func draw(on: CanvasItem) -> void:
	super(on)
	WfMachineLook.pills(on, [machine.dial()] + machine.also(), _reads_at - Vector2(PACE_WIDE_PX * 0.5, 0))
	WfMenuLook.write(on, machine.live.pace_in_words(), _reads_at + Vector2(PACE_WIDE_PX, 0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
