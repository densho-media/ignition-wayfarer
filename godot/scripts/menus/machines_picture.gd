class_name WfMachinesPicture
extends WfMenuPicture
## Machines in the order in which air and coolant pass through them, with the pipes between them and what can be done to each under it. A pipe's
## strokes travel while something flows. On a tall screen the row stands upright. A place whose spot is ON + a machine's id is the machine itself.

const ON := "="
const DISC_PX := 21.0
const HEADER_PX := [31.0, 39.0, 47.0]    # the pipes that pass over other machines, one level each
const LANE_PX := 8.0
const WORDS_TALL_PX := 34.0
const PLACE_TALL_PX := 47.0
const SIDE_WAY_PX := 98.0                # upright: the pipes' own strip on the left
const COLUMN_GAP_PX := 6.0
const KINDS := {"air": WfMenuLook.AIR, "coolant": WfMenuLook.COOLANT, "power": WfMenuLook.CHOSEN}

var machines := []                      # {"id", "icon", "name", "state", "ink"}, in the order of the flow
var pipes := []                         # {"from", "to", "kind", "flows", "level": -1 straight at a lane, 0.. over the machines, "lane": -1 | 0 | 1}
var _at := {}                           # id -> middle of its disc
var _wide := 0.0
var _plates := []

func _init(row: Array, joined: Array) -> void:
	machines = row
	pipes = joined

func _deepest() -> float:
	return pipes.reduce(func(most, pipe): return maxf(most, HEADER_PX[pipe["level"]] + 4.0 if pipe["level"] >= 0 else DISC_PX), DISC_PX)

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	_at.clear()
	_plates.clear()
	if upright:
		_stand_upright(places)
	else:
		_lie(places)

func _hanging(places: Array, id: String) -> Array:
	return places.filter(func(place): return place.spot == id)

func _put_on_the_machine(places: Array, id: String) -> void:
	for place in _hanging(places, ON + id):
		place.lay_disc(_at[id])

func _lie(places: Array) -> void:
	_wide = area.size.x / machines.size()
	var most: int = machines.reduce(func(n, machine): return maxi(n, _hanging(places, machine["id"]).size()), 0)
	var tall := _deepest() + DISC_PX + WORDS_TALL_PX + most * PLACE_TALL_PX + 10.0
	var top := area.position.y + maxf((area.size.y - tall) * 0.5, 0.0)
	for i in machines.size():
		var id: String = machines[i]["id"]
		var column := Rect2(area.position.x + i * _wide, top, _wide, 0)
		_at[id] = Vector2(column.get_center().x, top + _deepest())
		_put_on_the_machine(places, id)
		var own := _hanging(places, id)
		var y: float = _at[id].y + DISC_PX + WORDS_TALL_PX + 8.0
		var needed: float = own.reduce(func(most_wide, place): return maxf(most_wide, place.wide_needed()), 0.0)
		var wide := minf(needed, _wide - 2.0 * COLUMN_GAP_PX)
		for j in own.size():
			own[j].lay(Rect2(column.get_center().x - wide * 0.5, y + j * PLACE_TALL_PX, wide, PLACE_TALL_PX))
		if not own.is_empty():
			_plates.append(Rect2(column.position.x + COLUMN_GAP_PX * 0.5, _at[id].y + DISC_PX + 4.0, _wide - COLUMN_GAP_PX, WORDS_TALL_PX + 6.0 + own.size() * PLACE_TALL_PX))

func _stand_upright(places: Array) -> void:
	_wide = area.size.x - SIDE_WAY_PX
	var rows: Array = machines.map(func(machine): return ceili(_hanging(places, machine["id"]).size() / 2.0))
	var needed: float = machines.size() * 48.0 + rows.reduce(func(sum, n): return sum + n, 0) * PLACE_TALL_PX
	var between := clampf((area.size.y - needed) / machines.size(), 2.0, 22.0)
	var y := area.position.y
	for i in machines.size():
		var id: String = machines[i]["id"]
		_at[id] = Vector2(area.position.x + SIDE_WAY_PX - DISC_PX - 26.0, y + 24.0)
		_put_on_the_machine(places, id)
		var own := _hanging(places, id)
		for j in own.size():
			own[j].lay(Rect2(area.position.x + SIDE_WAY_PX - 20.0 + (j % 2) * (_wide + 20.0) * 0.5, y + 46.0 + (j / 2) * PLACE_TALL_PX, (_wide + 20.0) * 0.5, PLACE_TALL_PX - 2.0))
		y += 48.0 + rows[i] * PLACE_TALL_PX + between

## A point beside a machine: along the row and across it (towards the pipes that pass over the others).
func _beside(id: String, along: float, across: float) -> Vector2:
	return _at[id] + (Vector2(-across, along) if upright else Vector2(along, -across))

func _way(pipe: Dictionary) -> PackedVector2Array:
	var from: String = pipe["from"]
	var to: String = pipe["to"]
	var ahead := signf((_at[to] - _at[from]).dot(Vector2(1, 1)))
	if pipe["level"] < 0:
		return PackedVector2Array([_beside(from, ahead * DISC_PX * 0.9, pipe["lane"] * LANE_PX), _beside(to, -ahead * DISC_PX * 0.9, pipe["lane"] * LANE_PX)])
	var over: float = HEADER_PX[pipe["level"]]
	return PackedVector2Array([_beside(from, ahead * LANE_PX, DISC_PX * 0.92), _beside(from, ahead * LANE_PX, over), _beside(to, -ahead * LANE_PX, over), _beside(to, -ahead * LANE_PX, DISC_PX * 0.92)])

func draw(on: CanvasItem) -> void:
	for plate in _plates:
		on.draw_style_box(WfMenuLook.box(Color(WfMenuLook.RAISED, 0.55), Color(WfMenuLook.LINE, 0.55), 10), plate)
	var seconds := Time.get_ticks_msec() * 0.001
	for pipe in pipes:
		WfMenuLook.flow(on, _way(pipe), KINDS[pipe["kind"]], pipe["flows"], seconds)
	for machine in machines:
		_draw_machine(on, machine)

func _draw_machine(on: CanvasItem, machine: Dictionary) -> void:
	var at: Vector2 = _at[machine["id"]]
	var ink: Color = machine["ink"]
	on.draw_circle(at, DISC_PX, WfMenuLook.RAISED, true, -1.0, true)
	on.draw_arc(at, DISC_PX, 0.0, TAU, 44, ink, 2.0, true)
	WfMenuIcons.put(on, machine["icon"], at, 25.0, ink)
	var font := ThemeDB.fallback_font
	var left := at.x + DISC_PX + 12.0 if upright else at.x - _wide * 0.5 + 2.0
	var wide := area.end.x - left if upright else _wide - 4.0
	var top := at.y - 17.0 if upright else at.y + DISC_PX + 4.0
	var aligned := HORIZONTAL_ALIGNMENT_LEFT if upright else HORIZONTAL_ALIGNMENT_CENTER
	on.draw_string(font, Vector2(left, top + font.get_ascent(WfMenuLook.NAME_PX)), machine["name"], aligned, wide, WfMenuLook.NAME_PX, WfMenuLook.INK)
	on.draw_string(font, Vector2(left, top + 18.0 + font.get_ascent(WfMenuLook.NOTE_PX)), machine["state"], aligned, wide, WfMenuLook.NOTE_PX, ink if ink != WfMenuLook.INK else WfMenuLook.QUIET)
