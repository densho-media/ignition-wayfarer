class_name WfBurnmodPicture
extends WfMenuPicture
## Touch at the clinic: the body with the layers it wears now, and the weight it stands lying down, for a minute and for a week, beside what a body
## without Burnmods stands.

const LEVER_TALL_PX := 46.0
const SCALES := [["minute_g", "for a minute, lying down", 20.0], ["week_g", "for a week, lying down", 6.0]]
const SETTLES_S := 0.7

var stage: Dictionary
var natural: Dictionary
var added: Array
var _body := Rect2()
var _bars := Rect2()
var _since_ms := Time.get_ticks_msec()

func _init(of: Dictionary, without_any: Dictionary, new_layers: Array) -> void:
	stage = of
	natural = without_any
	added = new_layers

func arrange(places: Array, within: Rect2) -> void:
	upright = within.size.y > within.size.x
	var wide := minf(within.size.x, within.size.y * (0.85 if upright else 2.2))
	area = Rect2(within.position + Vector2((within.size.x - wide) * 0.5, 0), Vector2(wide, within.size.y))
	var stands := Rect2(area.position, Vector2(wide, area.size.y - 196.0) if upright else Vector2(wide * 0.45, area.size.y))
	var tall := minf(stands.size.y, stands.size.x / WfBurnmodBody.WIDE_FOR_ITS_HEIGHT)
	_body = Rect2(stands.get_center() - Vector2(tall * WfBurnmodBody.WIDE_FOR_ITS_HEIGHT, tall) * 0.5, Vector2(tall * WfBurnmodBody.WIDE_FOR_ITS_HEIGHT, tall))
	_bars = Rect2(area.position.x, area.end.y - 186.0, wide, 130.0) if upright else Rect2(area.position.x + wide * 0.5, area.position.y, wide * 0.5, area.size.y - LEVER_TALL_PX - 10.0)
	for place in places:
		if place.spot == WfMachineLoop.LEVER:
			var lever_wide := minf(place.wide_needed(), _bars.size.x)
			place.lay(Rect2(_bars.get_center().x - lever_wide * 0.5, area.end.y - LEVER_TALL_PX, lever_wide, LEVER_TALL_PX))

func draw(on: CanvasItem) -> void:
	var now_s := WfMachineLook.seconds()
	WfBurnmodBody.draw(on, _body, stage["wears"], now_s, stage.get("hurts", ""))
	for mod in added:
		var at: Vector2 = _body.position + _body.size * WfBurnmodBody.spot(mod)
		var waited := (Time.get_ticks_msec() - _since_ms) * 0.001
		on.draw_arc(at, _body.size.y * 0.055, 0.0, TAU, 32, Color(WfBurnmodBody.INKS[mod], 1.0 if WfMachineLook.is_calm() else 0.6 + 0.4 * cos(waited * 4.0)), 2.4, true)
	for i in SCALES.size():
		_draw_a_scale(on, SCALES[i], Rect2(_bars.position + Vector2(0, _bars.size.y * i * 0.5), Vector2(_bars.size.x, _bars.size.y * 0.5)))

func _draw_a_scale(on: CanvasItem, scale: Array, within: Rect2) -> void:
	var stands: float = stage[scale[0]]
	var without: float = natural[scale[0]]
	var settles := 1.0 if WfMachineLook.is_calm() else smoothstep(0.0, 1.0, (Time.get_ticks_msec() - _since_ms) * 0.001 / SETTLES_S)
	var ink := WfMenuLook.WARNING if stands < without else WfMachineLook.GOOD if stands > without else WfMenuLook.INK
	var bar := Rect2(within.position.x, within.get_center().y + 2.0, within.size.x, 14.0)
	WfMenuLook.write(on, "%.1f g" % stands, bar.position + Vector2(34, -17), 22, ink)
	WfMenuLook.write(on, scale[1], bar.position + Vector2(72.0 + 0.5 * WfMenuLook.size_of(scale[1], WfMenuLook.NAME_PX).x, -15), WfMenuLook.NAME_PX, WfMenuLook.QUIET)
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.LINE, 7, 1), bar)
	on.draw_style_box(WfMenuLook.box(ink, Color.TRANSPARENT, 7, 0), Rect2(bar.position, Vector2(bar.size.x * lerpf(without, stands, settles) / scale[2], bar.size.y)))
	var mark: float = bar.position.x + bar.size.x * without / scale[2]
	on.draw_line(Vector2(mark, bar.position.y - 4.0), Vector2(mark, bar.end.y + 4.0), WfMenuLook.INK, 2.0)
	WfMenuLook.write(on, "no Burnmods", Vector2(mark, bar.end.y + 13.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
