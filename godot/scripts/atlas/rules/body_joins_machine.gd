extends WfAtlasRule

const STACK := 7
const ALONE := 3
const TAKEN := 4

enum {ONE, GAP}

func _init() -> void:
	name = "Body joins machine"
	says = "Seven Burnmods work as one stack. Together they carry a body through a hard burn."
	icon = "people"
	room = "clinic"
	ring = "RING_A"
	bay_deg = 90
	add_try("Fit only one", "dot", "One alone hurts its partner.")
	add_try("Take one out", "part_out", "The stack has a gap. The ones beside it suffer.")

func draw(on: CanvasItem, within: Rect2, tried: int, seconds: float) -> void:
	var head := WfAtlasLook.unit(within) * 0.17
	var person := WfAtlasLook.at(within, 0.28, 0.36)
	WfMachineLook.person(on, person, head, 0.0 if tried == NO_TRY else 0.8)
	var x := WfAtlasLook.at(within, 0.68, 0.0).x
	var step := within.size.y * 0.94 / STACK
	var fitted := range(STACK).filter(func(i): return tried == NO_TRY or (i == ALONE if tried == ONE else i != TAKEN))
	for i in STACK:
		var disc := WfAtlasLook.box_at(Vector2(x, within.position.y + within.size.y * 0.03 + step * (i + 0.5)), minf(within.size.x * 0.24, step * 4.0), step * 0.72)
		if not i in fitted:
			WfAtlasLook.missing(on, disc)
			continue
		var is_hurt := tried != NO_TRY and [i - 1, i + 1].any(func(beside): return beside in range(STACK) and not beside in fitted)
		var ink := WfMenuLook.WARNING if is_hurt else WfMachineLook.GOOD
		WfAtlasLook.body(on, disc, ink, 0.30)
		WfMenuLook.flow(on, PackedVector2Array([Vector2(disc.position.x, disc.get_center().y), person + Vector2(head * 1.7, head * 1.9)]), ink, true, seconds)
		if i + 1 in fitted:
			on.draw_line(Vector2(x, disc.end.y), Vector2(x, disc.end.y + step * 0.28), WfMachineLook.GOOD, 5.0, true)
