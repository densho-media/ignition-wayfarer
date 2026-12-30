class_name WfBodyOpened
extends WfMachineOpened
## Open, where the parts belong to a body instead of a pipe: the body stands in the middle, its parts come out to both sides, a line joins each to
## its place on the body. `spots` holds those places, `draws_the_body` the drawing: call(on, within, seconds).

const NARROW_PX := 150.0
const COLUMN_SHARE := 0.36
const COLUMN_AT_MOST_PX := 300.0
const TALL_SHARE := 0.94

var spots: Array = []                   # for each part, 0 to 1 in the body's own frame
var draws_the_body: Callable
var body := Rect2()

func _init(of: WfMachine, already_out: bool, on_the_body: Array, drawn_by: Callable, wide_for_its_height: float) -> void:
	super(of, already_out)
	spots = on_the_body
	draws_the_body = drawn_by
	_wide_for_its_height = wide_for_its_height

var _wide_for_its_height := 0.4

func _on_the_body(i: int) -> Vector2:
	return body.position + body.size * (spots[i] as Vector2)

func _lay() -> void:
	var column := minf(area.size.x * COLUMN_SHARE, COLUMN_AT_MOST_PX)
	var tall := minf(area.size.y * TALL_SHARE, (area.size.x - 1.5 * column) / _wide_for_its_height)
	body = Rect2(area.get_center() - Vector2(tall * _wide_for_its_height, tall) * 0.5, Vector2(tall * _wide_for_its_height, tall))
	var sides := [[], []]
	for i in _places.size():
		sides[i % 2].append(i)
	for side in 2:
		sides[side].sort_custom(func(a, b): return spots[a].y < spots[b].y)
		var left: float = maxf(area.position.x, body.position.x - column - 26.0) if side == 0 else minf(body.end.x + 26.0, area.end.x - column)
		for row in sides[side].size():
			var place: WfMenuPlace = _places[sides[side][row]]
			var words_beside := column >= NARROW_PX
			var high := (WfMenuPlace.DISC_TARGET_PX if words_beside else WfMenuPlace.DISC_TARGET_PX + 34.0)
			var stands := Vector2(left, area.position.y + area.size.y * (row + 0.5) / sides[side].size() - high * 0.5)
			var hidden := _on_the_body(sides[side][row]) - Vector2.ONE * WfMenuPlace.DISC_TARGET_PX * 0.5
			place.wordless = _out < 1.0
			place.lay(Rect2(hidden.lerp(stands, _spread()), Vector2(column, high)), words_beside)

## Where a place's line starts: at the end of its words when they stand between it and the body.
func _leaves(place: WfMenuPlace) -> Vector2:
	var disc := place.disc_middle()
	if disc.x > body.get_center().x:
		return disc - Vector2(WfMenuPlace.DISC_PX, 0)
	return Vector2(place.position.x + place.wide_needed() + 4.0, disc.y) if place.beside and not place.wordless else disc + Vector2(WfMenuPlace.DISC_PX, 0)

func draw(on: CanvasItem) -> void:
	draws_the_body.call(on, body, WfMachineLook.seconds())
	var parts := machine.parts()
	for i in parts.size():
		WfMenuLook.join(on, _leaves(_places[i]), _on_the_body(i), Color(parts[i].hands_on, 0.8), true, 1.6)
		on.draw_circle(_on_the_body(i), 3.5, parts[i].hands_on, true, -1.0, true)
