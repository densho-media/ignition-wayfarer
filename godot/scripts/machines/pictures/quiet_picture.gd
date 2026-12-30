class_name WfQuietPicture
extends WfMenuPicture
## Touch at a quiet cabin: the hum's way from the pump on its springs, a long way round the ring, through the door to the sleeper's ear.

const SLIDES_S := 0.6
const WAVES := 7
const WAVE_PX_S := 34.0
const PUMP_AT := 0.13
const DOOR_AT := 0.62
const BED_AT := 0.85
const LEVER_TALL_PX := 46.0

var machine: WfMachine
var _shut := false
var _since_ms := Time.get_ticks_msec()
var _lever := Rect2()

func _init(of: WfMachine, is_shut: bool) -> void:
	machine = of
	_shut = is_shut

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	var wide := minf(within.size.x, within.size.y * (0.8 if upright else 2.8))
	area = Rect2(within.position + Vector2((within.size.x - wide) * 0.5, 0), Vector2(wide, within.size.y))
	for place in places:
		if place.spot == WfMachineLoop.LEVER:
			var lever_wide: float = place.wide_needed()
			var middle := _at(DOOR_AT - 0.13, 0.5) if upright else Vector2(_at(DOOR_AT, 0.0).x, area.end.y - LEVER_TALL_PX * 0.5)
			_lever = Rect2(middle - Vector2(lever_wide, LEVER_TALL_PX) * 0.5, Vector2(lever_wide, LEVER_TALL_PX))
			place.lay(_lever)

## Along the sound's way and across it, both 0 to 1.
func _at(along: float, across: float) -> Vector2:
	return area.position + (Vector2(across, along) if upright else Vector2(along, across)) * area.size

func _long() -> float:
	return area.size.y if upright else area.size.x

func _unit() -> float:
	return minf(area.size.x, area.size.y) * (0.1 if upright else 0.13)

func _closed_share() -> float:
	if WfMachineLook.is_calm():
		return 1.0 if _shut else 0.0
	var moved := smoothstep(0.0, 1.0, (Time.get_ticks_msec() - _since_ms) * 0.001 / SLIDES_S)
	return moved if _shut else 1.0 - moved

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	var closed := _closed_share()
	var across := 0.5 if upright else 0.42
	_draw_the_cabin(on, closed)
	_draw_the_hum(on, _at(PUMP_AT, across), closed, now_s)
	WfQuietReasons.pump(on, _at(PUMP_AT, across), _unit() * 1.25, true, now_s)
	WfMachineLook.person(on, _at(BED_AT, across) - Vector2(0, _unit() * 0.6), _unit() * 0.85, 0.55 * (1.0 - closed))
	if closed > 0.9:
		for i in 3:
			WfMenuLook.write(on, "z", _at(BED_AT, across) + Vector2(1.1 + i * 0.55, -1.5 - i * 0.6) * _unit(), 12 + i * 4, WfMachineLook.GOOD)
	var below := Vector2(0, _unit() * 2.6)
	WfMenuLook.write(on, "pumps, on springs", _at(PUMP_AT, across) + below, WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	if closed > 0.9:
		WfMenuLook.write(on, "about 35 dB less, estimated", _at(BED_AT, across) + below + Vector2(0, 4), WfMenuLook.NOTE_PX, WfMachineLook.GOOD)

func _draw_the_cabin(on: CanvasItem, closed: float) -> void:
	var from := _at(DOOR_AT, 0.02)
	var to := _at(0.995, 0.98 if upright else 0.84)
	on.draw_style_box(WfMenuLook.box(Color(WfMachineLook.GOOD, 0.03 + 0.07 * closed), Color(WfMachineLook.GOOD, 0.35), 14, 2), Rect2(from, to - from))
	var low := 0.28 if upright else 0.16
	var high := 0.72 if upright else 0.7
	on.draw_line(_at(DOOR_AT, low), _at(DOOR_AT, high), WfMenuLook.SPACE, 7.0)
	var slid := (high - low) * (1.0 - closed)
	on.draw_line(_at(DOOR_AT, maxf(low - slid, 0.0)), _at(DOOR_AT, high - slid), Color("a06a3c"), 9.0, true)

func _draw_the_hum(on: CanvasItem, from: Vector2, closed: float, now_s: float) -> void:
	var ahead := PI * 0.5 if upright else 0.0
	var way := _long() * (BED_AT - PUMP_AT) - _unit() * 1.4
	var door := _long() * (DOOR_AT - PUMP_AT)
	for i in WAVES:
		var gone := fposmod(now_s * WAVE_PX_S + way * i / WAVES, way)
		var strength := 0.85 * (1.0 - 0.72 * gone / way) * (1.0 - closed if gone > door else 1.0)
		if gone > _unit() * 1.7 and strength > 0.02:
			on.draw_arc(from, gone, ahead - 0.24, ahead + 0.24, 24, Color(WfMenuLook.CHOSEN, strength), 2.4, true)
