class_name WfSenseDockPicture
extends WfMenuPicture
## The Robocrat in its dock: power flows in, warmth flows out to the fins. On the arm's pages the worn arm hangs apart and the new one goes on.

const FINS := 6
const WORN := Color("8b7f6d")

var room: WfSenseRoom

func _init(of: WfSenseRoom) -> void:
	room = of

func draw(on: CanvasItem) -> void:
	var tall := minf(area.size.y * 0.96, area.size.x * 1.1)
	var feet := Vector2(area.get_center().x, area.get_center().y + tall * 0.48)
	var dock := Rect2(feet - Vector2(tall * 0.21, tall * 1.0), Vector2(tall * 0.42, tall * 1.02))
	on.draw_style_box(WfMenuLook.box(Color("202a36"), WfMenuLook.EDGE, 14, 2), dock)
	var now_s := WfMachineLook.seconds()
	var chest := feet - Vector2(0, tall * 0.70)
	var plug := Vector2(maxf(area.position.x + 22.0, dock.position.x - tall * 0.42), chest.y)
	var fins := Vector2(minf(area.end.x - 48.0, dock.end.x + tall * 0.30), chest.y)
	if room.beat in ["docked", "talk"]:
		WfMenuIcons.put(on, "plug", plug, 34.0, WfMenuLook.CHOSEN)
		WfMenuLook.write(on, "power", plug + Vector2(0, 32.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
		for i in FINS:
			on.draw_line(fins + Vector2(i * 8.0, -26.0), fins + Vector2(i * 8.0, 26.0), WfMenuLook.WARNING, 3.0, true)
		WfMenuLook.write(on, "heat", fins + Vector2(FINS * 4.0 - 4.0, 42.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
		WfMenuLook.flow(on, PackedVector2Array([plug + Vector2(24.0, 0), chest]), WfMenuLook.CHOSEN, true, now_s)
		WfMenuLook.flow(on, PackedVector2Array([chest, fins - Vector2(8.0, 0)]), WfMenuLook.WARNING, true, now_s)
		WfSenseRobocrat.body(on, feet, tall * 0.94, Vector2.ZERO, WfSenseRobocrat.SHELL)
		return
	var away := Vector2(minf(tall * 0.36, area.size.x * 0.5 - tall * 0.20), 0)
	if room.beat == "arm":
		WfSenseRobocrat.body(on, feet, tall * 0.94, Vector2.ZERO, WORN)
		_spare(on, feet, tall, away)
	else:
		WfSenseRobocrat.body(on, feet, tall * 0.94, away * (1.0 - ease(room.arm_on, -2.0)), WfSenseRobocrat.SHELL)

func _spare(on: CanvasItem, feet: Vector2, tall: float, away: Vector2) -> void:
	var u := tall * 0.94 / 19.0
	WfSenseRobocrat._arm(on, feet + Vector2(3.0, -14.6) * u + away, u, WfSenseRobocrat.SHELL)
