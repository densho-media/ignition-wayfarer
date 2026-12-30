class_name WfShipScene
extends RefCounted
## The two habitat rings and the trunk between them, seen from the side, with every pair in the ring it lives in or on its way across. The rings
## are drawn large; the rest of the ship is left out because nobody goes there in these trainings.

const RING_INKS := {"A": Color("57a883"), "B": Color("4c8a9c")}
const TRUNK_PX := 12.0
const RIM_SHARE := 0.17

var pairs := []                         # {"letter", "ring": A, B or X (between), "to": ring or "", "busy": what they do}
var notes := {}                         # ring -> what stands under it
var _ring := {}                         # ring -> its Rect2
var _area := Rect2()

func _init(everyone: Array, said: Dictionary) -> void:
	pairs = everyone
	notes = said

func fit(within: Rect2, _room_outside_px := 0.0) -> void:
	_area = within
	var tall := minf(within.size.y - 44.0, within.size.x * 0.62)
	var wide := tall * RIM_SHARE * 2.0
	var top := within.get_center().y - tall * 0.5 - 10.0
	_ring = {"A": Rect2(within.position.x + within.size.x * 0.24 - wide * 0.5, top, wide, tall), "B": Rect2(within.position.x + within.size.x * 0.76 - wide * 0.5, top, wide, tall)}

func spot(ring: String) -> Vector2:
	var at: Rect2 = _ring.get(ring, _ring["B"])
	return Vector2(at.end.x, at.get_center().y + at.size.y * 0.2)

func way_down(ring: String, over: float) -> PackedVector2Array:
	var at: Rect2 = _ring.get(ring, _ring["B"])
	return PackedVector2Array([Vector2(at.get_center().x, at.end.y + 40.0), Vector2(at.get_center().x, over)])

func way_across(ring: String, to: Vector2) -> PackedVector2Array:
	var from := spot(ring)
	var way := PackedVector2Array()
	for i in 17:
		way.append(from.bezier_interpolate(Vector2(lerpf(from.x, to.x, 0.55), from.y), Vector2(lerpf(from.x, to.x, 0.45), to.y), to, i / 16.0))
	return way

func draw(on: CanvasItem) -> void:
	var y: float = _ring["A"].get_center().y
	on.draw_style_box(WfMenuLook.box(WfMenuLook.LIFTED, WfMenuLook.EDGE, 4), Rect2(_area.position.x, y - TRUNK_PX * 0.5, _area.size.x, TRUNK_PX))
	for ring in _ring:
		var at: Rect2 = _ring[ring]
		on.draw_style_box(WfMenuLook.box(Color(RING_INKS[ring], 0.28), RING_INKS[ring], 8, 2), at)
		for share in [0.33, 0.67]:
			on.draw_line(Vector2(at.position.x + at.size.x * share, at.position.y + 3.0), Vector2(at.position.x + at.size.x * share, at.end.y - 3.0), Color(RING_INKS[ring], 0.5), 1.0, true)
		WfMenuLook.write(on, "Ring " + ring, Vector2(at.get_center().x, at.end.y + 13.0), WfMenuLook.NAME_PX, WfMenuLook.INK)
		WfMenuLook.write(on, notes.get(ring, ""), Vector2(at.get_center().x, at.end.y + 30.0), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
	var taken := {}
	for pair in pairs:
		var n: int = taken.get(pair["ring"], 0)
		taken[pair["ring"]] = n + 1
		var ink: Color = WfRingScene.PAIR_INKS[pair["letter"]]
		if pair["ring"] == "X":
			var at := Vector2(_area.get_center().x + (n - 0.5) * 30.0, y)
			var ahead := 1.0 if pair["to"] == "B" else -1.0
			WfMenuLook.flow(on, PackedVector2Array([at, Vector2(_ring[pair["to"]].get_center().x - ahead * 12.0, y)]), ink, true, Time.get_ticks_msec() * 0.001)
			WfMenuLook.person(on, pair["letter"], at, ink, true)
		else:
			var at: Rect2 = _ring[pair["ring"]]
			WfMenuLook.person(on, pair["letter"], Vector2(at.get_center().x, at.position.y + 16.0 + n * 23.0), ink)
			if pair["busy"] != "":
				WfMenuLook.write(on, pair["busy"], Vector2(at.get_center().x, at.position.y - 9.0), WfMenuLook.NOTE_PX, ink)
