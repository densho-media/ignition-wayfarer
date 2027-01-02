class_name WfRefugeAirPicture
extends WfMachineLoop
## Touch for the refuge's air unit: the loop of the rings' air unit, with all twelve people in the one room and the two stores on the machine.

const VALVE := "valve"
const LEVER_TALL_PX := 46.0
const PILLS_PX := 32.0
const STORE_TALL_PX := 34.0

var _unit: WfRefugeMachine
var _free := Rect2()

func _init(of: WfRefugeMachine) -> void:
	super(of)
	_unit = of

func arrange(places: Array, within: Rect2) -> void:
	super(places, within)
	var levers := places.filter(func(place): return place.spot in [LEVER, VALVE])
	var is_wide := _case.size.x > 340.0
	var wide := minf((_case.size.x - 20.0) / (2.0 if is_wide else 1.0) - 4.0, 210.0)
	for i in levers.size():
		var at := Vector2(_case.get_center().x + ((i - 0.5) * (wide + 6.0) if is_wide else 0.0) - wide * 0.5, _case.end.y - 8.0 - LEVER_TALL_PX * (1 if is_wide else levers.size() - i))
		levers[i].lay(Rect2(at, Vector2(wide, LEVER_TALL_PX)))
	_free = Rect2(_case.position, _case.size - Vector2(0, 12.0 + LEVER_TALL_PX * (1 if is_wide else levers.size()))).grow(-10.0)

func _draw_the_case(on: CanvasItem, now_s: float) -> void:
	on.draw_style_box(WfMenuLook.box(WfMenuLook.RAISED, WfMenuLook.EDGE if _unit.runs() else WfMenuLook.WARNING, 14, 2), _case)
	var stores := Rect2(_free.position, Vector2(_free.size.x, 2.0 * STORE_TALL_PX))
	var blades := Rect2(_free.position + Vector2(0, stores.size.y), _free.size - Vector2(0, stores.size.y))
	if _free.size.x > _free.size.y * 1.6:
		blades = Rect2(_free.position, Vector2(_free.size.x * 0.4, _free.size.y))
		stores = Rect2(_free.position + Vector2(_free.size.x * 0.45, (_free.size.y - stores.size.y) * 0.5), Vector2(_free.size.x * 0.55, stores.size.y))
	_unit.draw_heart(on, blades.get_center(), maxf(minf(blades.size.x, blades.size.y) * 0.44, 12.0), now_s)
	_draw_a_store(on, Rect2(stores.position, Vector2(stores.size.x, STORE_TALL_PX)), "Cartridges", _unit.stay.cartridges_h(), WfMenuLook.CHOSEN)
	_draw_a_store(on, Rect2(stores.position + Vector2(0, STORE_TALL_PX), Vector2(stores.size.x, STORE_TALL_PX)), "Oxygen", _unit.stay.oxygen_h(), WfMachineLook.OXYGEN)

func _draw_a_store(on: CanvasItem, within: Rect2, named: String, hours: float, ink: Color) -> void:
	var font := ThemeDB.fallback_font
	on.draw_string(font, within.position + Vector2(0, 13), named, HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, WfMenuLook.INK)
	on.draw_string(font, within.position + Vector2(0, 13), "%d h" % roundi(hours), HORIZONTAL_ALIGNMENT_RIGHT, within.size.x, WfMenuLook.NOTE_PX, ink)
	var bar := Rect2(within.position + Vector2(0, 18), Vector2(within.size.x, 7))
	on.draw_style_box(WfMenuLook.box(WfMenuLook.SPACE, WfMenuLook.LINE, 4, 1), bar)
	on.draw_style_box(WfMenuLook.box(ink, Color.TRANSPARENT, 4, 0), Rect2(bar.position, Vector2(bar.size.x * clampf(hours / _unit.stay.planned_h(), 0.02, 1.0), bar.size.y)))

func _draw_the_ways(on: CanvasItem, now_s: float) -> void:
	WfMenuLook.flow(on, _way(-1.0), _unit.in_ink(), _unit.runs(), now_s)
	WfMenuLook.flow(on, _way(1.0), WfMachineLook.OXYGEN, _unit.valve_is_open(), now_s)

func _draw_the_room(on: CanvasItem, reads: Dictionary, now_s: float) -> void:
	var ink := WfMachineLook.ink_of(reads)
	on.draw_style_box(WfMenuLook.box(Color(ink, 0.10), ink, 14, 2), _room)
	WfRefugeLook.the_twelve(on, _room.grow_individual(-8.0, -PILLS_PX, -8.0, -6.0), _unit.people_feel())
	var inside := _room.grow(-8.0)
	for i in int(SPECKS_AT_MOST * clampf(float(reads["now"]) / float(reads["ends_at"]), 0.0, 1.0)):
		var drift := Vector2(sin(now_s * 0.5 + i), cos(now_s * 0.4 + i * 1.7)) * 4.0
		on.draw_circle(inside.position + WfMachineLook.scattered(i) * inside.size + drift, 2.6, ink, true, -1.0, true)
	WfMachineLook.pills(on, _unit.also(), Vector2(_room.get_center().x, _room.position.y + 16.0))
