class_name WfRefugeSheet
extends WfMachineSheet
## The machine panel in the refuge: its machines bring their own time, and the rings go on meanwhile as they do while nobody looks.

func _process(dt: float) -> void:
	if visible and page == Page.TOUCH:
		machine.goes_its_own_pace(dt)
	super(dt)

func _let_time_pass(dt: float) -> void:
	if live.waits() == WfLiveRing.Waits.FOR_NOTHING:
		live.pass_time(dt, live.unwatched_s_per_s)

## The keys stay on the switch they have just thrown, so that it can be thrown back.
func pull(lever: int) -> void:
	super(lever)
	choose(lever)
