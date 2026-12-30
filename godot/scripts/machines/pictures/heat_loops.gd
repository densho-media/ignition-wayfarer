class_name WfHeatLoops
extends WfMachineLoop
## Touch, for the ring's cooling: two loops carry the room's heat to the heat pump, and the rim beside it sends it off as light. Each loop has its
## own pump; a shut one stands still.

const RAYS_LONG_PX := 40.0
const RIM_PX := 11.0
const PIPES_APART_PX := 13.0
const PUMP_PX := 14.0
const RAYS_AT_MOST := 9

var _moves: Callable                    # (loop 0 or 1) -> bool
var _leaves_kw: Callable                # () -> float

func _init(of: WfMachine, moves: Callable, leaves_kw: Callable) -> void:
	super(of)
	_moves = moves
	_leaves_kw = leaves_kw

func arrange(places: Array, within: Rect2) -> void:
	super(places, within)
	if upright:
		_case.size.y -= RAYS_LONG_PX
	else:
		_case = _case.grow_side(SIDE_LEFT, -RAYS_LONG_PX)

func _draw_the_ways(on: CanvasItem, now_s: float) -> void:
	for loop in 2:
		var side := -1.0 if loop == 0 else 1.0
		var across := Vector2(side, 0) if upright else Vector2(0, side)
		var there := _way(side)
		if side > 0.0:
			there.reverse()
		var back := PackedVector2Array([there[1] + across * PIPES_APART_PX, there[0] + across * PIPES_APART_PX])
		var moves: bool = _moves.call(loop)
		WfMenuLook.flow(on, there, WfMachineLook.ink_of_heat(0.5 + 0.5 * machine.people_feel()), moves, now_s)
		WfMenuLook.flow(on, back, WfMenuLook.COOLANT, moves, now_s)
		var pump := (there[0] + there[1]) * 0.5 + across * PIPES_APART_PX * 0.5
		WfMachineLook.fan(on, pump, PUMP_PX, now_s if moves else 0.0, WfMenuLook.INK if moves else WfMenuLook.WARNING)
		var beside := (Vector2(side, 0) if upright else Vector2(0, side)) * (PUMP_PX + 14.0)
		WfMenuLook.write(on, str(loop + 1), pump + beside, WfMenuLook.NAME_PX, WfMenuLook.INK if moves else WfMenuLook.WARNING)

func _draw_the_case(on: CanvasItem, now_s: float) -> void:
	var kw: float = _leaves_kw.call()
	var out := Vector2.DOWN if upright else Vector2.LEFT
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE if machine.runs() else WfMenuLook.WARNING, 14, 2), _case)
	var rim := Rect2(_case.position.x + 14.0, _case.end.y - RIM_PX, _case.size.x - 28.0, RIM_PX) if upright else Rect2(_case.position.x, _case.position.y + 14.0, RIM_PX, _case.size.y - 28.0)
	var glow := WfMachineLook.ink_of_heat(0.75) if kw > 0.0 else WfMenuLook.SHUT
	on.draw_style_box(WfMenuLook.box(WfMenuLook.SPACE.lerp(glow, 0.45 if kw > 0.0 else 0.1), glow, 4, 2), rim)
	var rays := clampi(ceili(kw), 0, RAYS_AT_MOST)
	for i in rays:
		var share := (i + 0.5) / rays
		var from := Vector2(rim.position.x + rim.size.x * share, rim.end.y) if upright else Vector2(rim.position.x, rim.position.y + rim.size.y * share)
		WfMachineLook.ray(on, from + out * 4.0, from + out * (RAYS_LONG_PX - 4.0), now_s, glow)
	var middle := _case.get_center() - out * RIM_PX * 0.5 - Vector2(0, 16.0)
	var heart := clampf(minf(_case.size.x, _case.size.y) * 0.22, 14.0, 44.0)
	on.draw_circle(middle, heart, WfMenuLook.SPACE, true, -1.0, true)
	on.draw_arc(middle, heart, 0.0, TAU, 48, glow, 2.0, true)
	WfMenuIcons.put(on, "heat_pump", middle, heart * 1.2, glow)
	var under := middle + Vector2(0, heart + 15.0)
	WfMenuLook.write(on, "%.1f kW" % kw, under, WfMenuLook.NAME_PX, WfMenuLook.INK if kw > 0.0 else WfMenuLook.WARNING)
	WfMenuLook.write(on, "leave as light" if kw > 0.0 else "nothing leaves", under + Vector2(0, 17.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
