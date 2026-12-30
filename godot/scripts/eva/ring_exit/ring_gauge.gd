class_name WfRingGauge
extends Control
## What the body feels on the ring as one arrow from a small figure: down is away from the axis, the lean is the push to the side. Beside the
## hub it shows the drum from the front with the place where the step fits, and after letting go the speed each aid could take off.

const SIZE := Vector2(132, 150)
const SIZE_FLYING := Vector2(232, 128)
const FULL_G := 0.54
const ARROW_PX := 62.0
const NOTHING_G := 0.004
const BAR_LEFT_PX := 34.0
const BAR_WIDE_PX := 150.0
const BAR_TALL_PX := 11.0
const ROW_PX := 30.0
const ICONS := {"JETS": "flame", "DRONE": "drone", "BACKPACK": "backpack"}

var mode: WfRingExit

func _draw() -> void:
	draw_style_box(WfMenuLook.box(Color(WfMenuLook.SPACE, 0.62), WfMenuLook.LINE, 10), Rect2(Vector2.ZERO, size))
	match mode.stage:
		WfRingExit.Stage.FLYING:
			_draw_the_aids()
		WfRingExit.Stage.WAITING, WfRingExit.Stage.STEPPING:
			_draw_the_drum()
		_:
			_draw_what_is_felt()

func _draw_what_is_felt() -> void:
	var from := Vector2(size.x * 0.5, 40.0)
	WfMenuIcons.put(self, "outside", from - Vector2(0, 14), 26.0, WfMenuLook.INK)
	var down := mode.weight_g()
	var side := mode.side_g()
	var felt := Vector2(side, down)
	if felt.length() < NOTHING_G:
		draw_arc(from + Vector2(0, 40), 15.0, 0.0, TAU, 32, WfMenuLook.HERE, 1.8, true)
	else:
		var tip := from + felt / FULL_G * ARROW_PX + felt.normalized() * 10.0
		draw_dashed_line(from + Vector2(0, 4), from + Vector2(0, ARROW_PX + 12.0), WfMenuLook.LINE, 1.2, 4.0)
		draw_line(from, tip, WfMenuLook.CHOSEN, 3.0, true)
		var head := felt.normalized() * 9.0
		draw_colored_polygon(PackedVector2Array([tip + head, tip + head.orthogonal() * 0.6, tip - head.orthogonal() * 0.6]), WfMenuLook.CHOSEN)
	WfMenuLook.write(self, "%.2f g" % down if down >= NOTHING_G else "no weight", Vector2(size.x * 0.5, size.y - 30.0), WfMenuLook.NAME_PX, WfMenuLook.INK)
	var note := "side push %.0f°" % rad_to_deg(atan2(absf(side), down)) if absf(side) > 0.001 and down >= NOTHING_G else "%.1f m/s" % mode.speed_m_s
	WfMenuLook.write(self, note, Vector2(size.x * 0.5, size.y - 13.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)

func _draw_the_drum() -> void:
	var middle := Vector2(size.x * 0.5, 58.0)
	var r := 38.0
	draw_arc(middle, r, 0.0, TAU, 64, WfRingGear.STILL_RAIL, 2.5, true)
	draw_circle(middle, 13.0, WfMenuLook.LINE, true, -1.0, true)
	var gate := _seen(float(mode.spec["step"]["lands_deg"]))
	draw_line(middle + gate * r, middle + gate * (r + 13.0), WfMenuLook.HERE, 4.0, true)
	var spoke := _seen(mode.spoke_deg_now())
	draw_line(middle + spoke * 13.0, middle + spoke * (r - 5.0), WfRingGear.RAIL, 3.0, true)
	draw_circle(middle + spoke * (r - 5.0), 5.0, WfRingGear.RAIL, true, -1.0, true)
	var now := mode.stage == WfRingExit.Stage.STEPPING
	WfMenuLook.write(self, "Step!" if now else "%d s" % ceili(mode.step_waits_s()), Vector2(size.x * 0.5, size.y - 22.0), WfMenuLook.NAME_PX, WfMenuLook.HERE if now else WfMenuLook.INK)

## A direction round the ship's axis as the camera at the hub sees it, looking aft.
static func _seen(deg: float) -> Vector2:
	var a := deg_to_rad(deg)
	return Vector2(cos(a), -sin(a))

func _draw_the_aids() -> void:
	var flight := mode.flight
	if flight == null:
		return
	var needs := flight.speed_m_s
	var full := BAR_LEFT_PX + BAR_WIDE_PX
	WfMenuLook.write(self, "%.1f m/s to lose" % flight.speed_at(flight.t), Vector2(size.x * 0.5, 15.0), WfMenuLook.NAME_PX, WfMenuLook.INK)
	for i: int in mode.spec["aids"].size():
		var aid: Dictionary = mode.spec["aids"][i]
		var top: float = 34.0 + i * ROW_PX
		var enough: bool = flight.enough(aid)
		var used: bool = flight.aid.get("id", "") == aid["id"]
		var ink := WfMenuLook.HERE if enough else WfMenuLook.WARNING
		WfMenuIcons.put(self, ICONS[aid["id"]], Vector2(18.0, top + BAR_TALL_PX * 0.5), 20.0, WfMenuLook.CHOSEN if used else WfMenuLook.INK)
		draw_rect(Rect2(BAR_LEFT_PX, top, BAR_WIDE_PX, BAR_TALL_PX), WfMenuLook.LINE, false, 1.0)
		draw_rect(Rect2(BAR_LEFT_PX, top, BAR_WIDE_PX * minf(float(aid["dv_m_s"]) / needs, 1.0), BAR_TALL_PX), Color(ink, 0.9 if used else 0.55), true)
		WfMenuLook.write(self, "%.0f s" % (needs / float(aid["push_m_s2"])) if enough else "✕", Vector2(full + 24.0, top + BAR_TALL_PX * 0.5), WfMenuLook.NOTE_PX, ink)
	draw_line(Vector2(full, 28.0), Vector2(full, 34.0 + 2.0 * ROW_PX + BAR_TALL_PX + 4.0), WfMenuLook.INK, 1.6, true)
