class_name WfSenseSpinPicture
extends WfMenuPicture
## One fall, seen by somebody on the deck and by somebody outside who does not turn. Both halves follow the same reckoned fall, to scale.

const GAP_PX := 14.0
const REST_S := 1.2
const STEPS := 40
const SLOWER := 0.35
const FLOOR_BEYOND := 0.10

var fall: WfSpinFall
var stage: WfSenseStage
var _halves: Array[Rect2] = []

func _init(of: WfSpinFall, on_stage: WfSenseStage) -> void:
	fall = of
	stage = on_stage

func arrange(places: Array, within: Rect2) -> void:
	super(places, within)
	upright = within.size.y > within.size.x
	var half := Vector2(within.size.x, (within.size.y - GAP_PX) * 0.5) if upright else Vector2((within.size.x - GAP_PX) * 0.5, within.size.y)
	_halves = [Rect2(within.position, half), Rect2(within.end - half, half)]

func draw(on: CanvasItem) -> void:
	var lasts := fall.falls_for_s / SLOWER
	var flown := fall.falls_for_s if WfMachineLook.is_calm() else minf(fposmod(WfMachineLook.seconds(), lasts + REST_S) * SLOWER, fall.falls_for_s)
	_draw_half(on, _halves[0], "On the deck: it curves", true, flown)
	_draw_half(on, _halves[1], "From outside: it goes straight", false, flown)

## In metres as somebody sees it who looks to the bow: right, and up from the axis.
func _seen(place: Vector3, turned_rad: float) -> Vector2:
	var arm := (place - fall.axis_point).rotated(fall.spin_rad_s.normalized(), turned_rad)
	return Vector2(arm.z, arm.y).rotated(Vector2(fall.from_axis.z, fall.from_axis.y).angle_to(Vector2.UP))

func _ball_at(t: float, on_the_deck: bool) -> Vector2:
	return _seen(fall.place(t), 0.0 if on_the_deck else fall.spin_rad_s.length() * t)

func _draw_half(on: CanvasItem, half: Rect2, told: String, on_the_deck: bool, flown: float) -> void:
	on.draw_style_box(WfMenuLook.box(Color(WfMenuLook.AIR, 0.04), WfMenuLook.LINE, 14, 1), half)
	WfMenuLook.write(on, told, Vector2(half.get_center().x, half.position.y + 18.0), WfMenuLook.NAME_PX, WfMenuLook.INK, 0)
	var room := half.grow_individual(-16.0, -36.0, -16.0, -14.0)
	var top := _ball_at(0.0, on_the_deck)
	var end := _ball_at(fall.falls_for_s, on_the_deck)
	var mark := _seen(fall.straight_down(), 0.0 if on_the_deck else fall.spin_rad_s.length() * fall.falls_for_s)
	var reach := Rect2(top, Vector2.ZERO).expand(end).expand(mark).expand(_seen(fall.straight_down(), 0.0)).grow(0.35)
	var scale := minf(room.size.x / reach.size.x, room.size.y / reach.size.y)
	var to_px := func(p: Vector2) -> Vector2: return room.get_center() + (p - reach.get_center()) * Vector2(scale, -scale)
	_draw_the_floor(on, room, reach, scale, to_px)
	var turned := 0.0 if on_the_deck else fall.spin_rad_s.length() * flown
	var foot := _seen(fall.straight_down(), turned)
	var above := _seen(fall.axis_point + fall.from_axis, turned)
	on.draw_line(to_px.call(above), to_px.call(foot), Color(WfMenuLook.CHOSEN, 0.85), 1.8, true)
	on.draw_circle(to_px.call(foot), 5.0, WfMenuLook.CHOSEN, true, -1.0, true)
	var way := PackedVector2Array()
	for i in STEPS + 1:
		way.append(to_px.call(_ball_at(flown * i / STEPS, on_the_deck)))
	on.draw_polyline(way, WfMenuLook.AIR, 2.4, true)
	on.draw_circle(way[-1], 7.0, Color(0.90, 0.32, 0.12), true, -1.0, true)

func _draw_the_floor(on: CanvasItem, room: Rect2, reach: Rect2, scale: float, to_px: Callable) -> void:
	var points := PackedVector2Array()
	var widest := room.size.x / scale * 0.5 * (1.0 - FLOOR_BEYOND * 0.5)
	for i in STEPS + 1:
		var across := reach.get_center().x + lerpf(-widest, widest, float(i) / STEPS)
		points.append(to_px.call(Vector2(across, -sqrt(maxf(stage.floor_radius_m ** 2 - across ** 2, 0.0)))))
	on.draw_polyline(points, WfMenuLook.EDGE, 3.0, true)
