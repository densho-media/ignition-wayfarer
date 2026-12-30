class_name WfGymPicture
extends WfMenuPicture
## Touch at the gym: a runner on the bent deck, the two speeds as arrows, one after the other, and the scale they stand on. The numbers are the
## ring's own turn and radius and the walk's running speed.

const LEVER_TALL_PX := 46.0
const G_SHOWN := 1.0
const TURNS_TO_S := 0.7

var machine: WfMachine
var _sense := 0.0
var _runs := false
var _on_the_belt := false
var _since_ms := Time.get_ticks_msec()
var _track := Rect2()
var _scale := Rect2()

func _init(of: WfMachine, sense: float, runs: bool, on_the_belt: bool) -> void:
	machine = of
	_sense = sense
	_runs = runs
	_on_the_belt = on_the_belt

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	var wide := minf(within.size.x, within.size.y * (0.85 if upright else 2.6))
	area = Rect2(within.position + Vector2((within.size.x - wide) * 0.5, 0), Vector2(wide, within.size.y))
	if upright:
		_track = Rect2(area.position, Vector2(wide, area.size.y - 160.0))
		_scale = Rect2(area.position.x, area.end.y - 150.0, wide, 90.0)
	else:
		_track = Rect2(area.position, Vector2(wide * 0.58, area.size.y))
		_scale = Rect2(area.position.x + wide * 0.62, area.position.y, wide * 0.38, area.size.y - LEVER_TALL_PX - 10.0)
	for place in places:
		if place.spot == WfMachineLoop.LEVER:
			var lever_wide := minf(place.wide_needed(), _scale.size.x)
			place.lay(Rect2(_scale.get_center().x - lever_wide * 0.5, area.end.y - LEVER_TALL_PX, lever_wide, LEVER_TALL_PX))

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	var own: float = _sense * machine.run_speed_m_s()
	var weight: float = machine.weight_g(own)
	var ink := _ink(own)
	var deck_at := Vector2(_track.get_center().x, _track.end.y - 62.0)
	WfGymRunner.deck(on, deck_at, _track.size.x * 0.5, _track.size.y * 0.16, now_s * (0.10 - 0.05 * _sense) if _runs and not _on_the_belt else now_s * 0.10, WfMenuLook.EDGE)
	var feet := deck_at - Vector2(0, 4.0)
	if _on_the_belt:
		on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE, 9, 2), Rect2(feet - Vector2(_track.size.y * 0.26, 16.0), Vector2(_track.size.y * 0.52, 16.0)))
		feet.y -= 16.0
	WfGymRunner.draw(on, feet, minf(_track.size.y * 0.52, _track.size.x * 0.62), 0.0 if not _runs else 1.0 if _on_the_belt else _sense, now_s if not WfMachineLook.is_calm() else 0.12, WfMenuLook.INK, weight)
	_draw_the_speeds(on, own)
	_draw_the_scale(on, weight, ink)

func _ink(own: float) -> Color:
	return WfMenuLook.CHOSEN if own > 0.0 else WfMenuLook.AIR if own < 0.0 else WfMenuLook.INK

func _draw_the_speeds(on: CanvasItem, own: float) -> void:
	var deck_speed: float = machine.deck_speed_m_s()
	var px_a_m_s: float = _track.size.x * 0.88 / (deck_speed + machine.run_speed_m_s())
	var from := Vector2(_track.position.x + _track.size.x * 0.06, _track.end.y - 30.0)
	var deck_ends := from + Vector2(deck_speed * px_a_m_s, 0)
	WfGymRunner.arrow(on, from, deck_ends, WfMenuLook.EDGE, 4.0)
	WfMenuLook.write(on, "deck %.1f m/s" % deck_speed, from.lerp(deck_ends, 0.3) + Vector2(0, 16), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	if own != 0.0:
		var line := Vector2(0, -10.0 if own < 0.0 else 0.0)
		WfGymRunner.arrow(on, deck_ends + line, deck_ends + line + Vector2(own * px_a_m_s, 0), _ink(own), 4.0)
		WfMenuLook.write(on, "%s %.1f" % ["+" if own > 0.0 else "−", absf(own)], deck_ends + Vector2(own * px_a_m_s * 0.5, 16), WfMenuLook.NOTE_PX, _ink(own))

func _draw_the_scale(on: CanvasItem, weight: float, ink: Color) -> void:
	var standing: float = machine.weight_g(0.0)
	var settles := 1.0 if WfMachineLook.is_calm() else smoothstep(0.0, 1.0, (Time.get_ticks_msec() - _since_ms) * 0.001 / TURNS_TO_S)
	var shown := lerpf(standing, weight, settles)
	var bar := Rect2(_scale.position.x, _scale.get_center().y + (4.0 if upright else 18.0), _scale.size.x, 18.0)
	WfMenuLook.write(on, "%.2f g" % shown, Vector2(_scale.get_center().x, bar.position.y - 34.0), 34, ink)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.LINE, 9, 1), bar)
	on.draw_style_box(WfMenuLook.box(ink, Color.TRANSPARENT, 9, 0), Rect2(bar.position, Vector2(bar.size.x * shown / G_SHOWN, bar.size.y)))
	for mark in [[standing, "standing"], [1.0, "Earth"]]:
		var x: float = bar.position.x + bar.size.x * mark[0] / G_SHOWN
		on.draw_line(Vector2(x, bar.position.y - 5.0), Vector2(x, bar.end.y + 5.0), WfMenuLook.INK, 2.0)
		WfMenuLook.write(on, mark[1], Vector2(minf(x, bar.end.x - 16.0), bar.end.y + 16.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
