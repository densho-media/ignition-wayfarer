class_name WfFirePicture
extends WfMachineLoop
## Touch for a fire practice: the bay with its fire, its air and the gas that takes its place; the front beside it; and the ring's people, who go on.
## Schematic, not to scale.

const GAS_AT_MOST := 60
const FLAMES := [0.3, 0.5, 0.7]

var _drill: WfFireDrill

func _init(of: WfFireDrill) -> void:
	super(of)
	_drill = of

func _draw_the_ways(on: CanvasItem, now_s: float) -> void:
	var beside_the_dial := _dial_px * 1.32
	if not _drill.is_shut():
		for side in [-1.0, 1.0]:
			WfMenuLook.flow(on, _way(side), WfMenuLook.AIR, true, now_s)
		return
	var across := Vector2.RIGHT if upright else Vector2.DOWN
	var before_the_bay := Vector2(_dial_at.x, _case.position.y - 8.0) if upright else Vector2(_case.end.x + 8.0, _dial_at.y)
	var half := maxf(beside_the_dial, (_case.size.x if upright else _case.size.y) * 0.42)
	on.draw_line(before_the_bay - across * half, before_the_bay + across * half, WfMenuLook.CHOSEN, 6.0, true)

func _draw_the_case(on: CanvasItem, now_s: float) -> void:
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.CHOSEN if _drill.is_shut() else WfMenuLook.EDGE, 14, 2), _case)
	var free := Rect2(_case.position, _case.size - Vector2(0, 58.0)).grow(-10.0)
	for i in roundi(GAS_AT_MOST * _drill.fire.co2_share()):
		var drift := Vector2(sin(now_s * 0.5 + i), cos(now_s * 0.4 + i * 1.7)) * 4.0
		WfMachineLook.co2(on, free.position + WfMachineLook.scattered(i) * free.size + drift, 4.0)
	if _drill.burns():
		_draw_the_fire(on, free, now_s)
	elif not _drill.is_shut():
		WfMenuIcons.put(on, _drill.of_machine().icon, free.get_center(), minf(free.size.x, free.size.y) * 0.5, WfMenuLook.QUIET)

func _draw_the_fire(on: CanvasItem, free: Rect2, now_s: float) -> void:
	var dies_at := float(_drill.fire.p["fire_dies_at_oxygen_share"])
	var strong := (_drill.fire.oxygen_share() - dies_at) / (float(_drill.fire.p["oxygen_share"]) - dies_at)
	for across: float in FLAMES:
		var licks := 1.0 + 0.1 * sin(now_s * 7.0 + across * 20.0)
		WfMenuIcons.put(on, "flame", free.position + free.size * Vector2(across, 0.55), minf(free.size.x * 0.26, free.size.y * 0.7) * licks * sqrt(strong), WfMenuLook.WARNING)

func _draw_the_room(on: CanvasItem, _reads: Dictionary, now_s: float) -> void:
	super(on, WfRingDials.air(_drill.live, _drill.letter()), now_s)
