class_name WfSoundPicture
extends WfMenuPicture
## Where sound comes from and how it reaches you: each source runs into the one main switch, from there over the volume to the ear, and the
## captions branch off for the eye. A line is lit while something is heard along it.

const SOURCES := ["ship", "suit", "cue", "voice"]
const SOURCE_WIDE_PX := 196.0

var _by_row := {}

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	for place in places:
		_by_row[place.spot] = place
	if upright:
		_arrange_down()
	else:
		_arrange_across()

func _arrange_across() -> void:
	var tall := minf(area.size.y / SOURCES.size(), 96.0)
	var top := area.position.y + (area.size.y - tall * SOURCES.size()) * 0.5
	_lay_sources(top, tall)
	var middle := top + tall * SOURCES.size() * 0.5
	var step := (area.size.x - SOURCE_WIDE_PX) / 3.0
	for at in [["on", 0.75, -8.0], ["volume", 1.75, -8.0], ["captions", 1.75, tall * 1.2]]:
		_lay_under(at[0], Vector2(area.position.x + SOURCE_WIDE_PX + step * at[1], middle + at[2]))

func _arrange_down() -> void:
	var tall := minf(area.size.y * 0.13, 72.0)
	_lay_sources(area.position.y, tall)
	var right := area.end.x - 62.0
	var middle := area.position.y + tall * SOURCES.size() * 0.5
	_lay_under("on", Vector2(right, middle))
	_lay_under("volume", Vector2(right, middle + tall * 3.1))
	_lay_under("captions", Vector2(area.position.x + SOURCE_WIDE_PX * 0.5, middle + tall * 3.1))

func _lay_sources(top: float, tall: float) -> void:
	for i in SOURCES.size():
		_by_row[SOURCES[i]].lay(Rect2(area.position.x, top + i * tall, SOURCE_WIDE_PX, tall))

func _lay_under(row: String, disc_at: Vector2) -> void:
	_by_row[row].lay(Rect2(disc_at - Vector2(60.0, WfMenuPlace.DISC_PX + WfMenuPlace.PAD_PX), Vector2(120.0, 82.0)), false)

func _is_lit(row: String) -> bool:
	return WfSound.value_text(row) == "on"

func draw(on: CanvasItem) -> void:
	if _by_row.is_empty() or _by_row.values().any(func(place): return not is_instance_valid(place)):
		return
	var main: Vector2 = _by_row["on"].disc_middle()
	for row in SOURCES:
		var from := Vector2(_by_row[row].position.x + SOURCE_WIDE_PX, _by_row[row].disc_middle().y)
		on.draw_circle(from, 3.0, _ink(_is_lit(row)), true, -1.0, true)
		_run(on, from, main, _is_lit(row), true)
	var volume: Vector2 = _by_row["volume"].disc_middle()
	_run(on, _leaves("on"), volume, WfSound.on, not upright)
	_run(on, _leaves("on"), _by_row["captions"].disc_middle(), WfSound.captions, not upright)
	_draw_the_ear(on, volume + (Vector2(0, 128) if upright else Vector2(minf(area.end.x - volume.x - 26.0, 130.0), 0)))

## Where a line goes on from a place: from its disc, or upright from under its words.
func _leaves(row: String) -> Vector2:
	return _by_row[row].disc_middle() + (Vector2(0, 64) if upright else Vector2.ZERO)

static func _ink(lit: bool) -> Color:
	return WfMenuLook.CHOSEN if lit else WfMenuLook.LINE

func _run(on: CanvasItem, from: Vector2, to: Vector2, lit: bool, sideways: bool) -> void:
	WfMenuLook.join(on, from, to, _ink(lit), sideways, 2.4 if lit else 1.6)

func _draw_the_ear(on: CanvasItem, at: Vector2) -> void:
	_run(on, _leaves("volume"), at, WfSound.on, not upright)
	on.draw_circle(at, 20.0, WfMenuLook.HERE if WfSound.on else WfMenuLook.RAISED, true, -1.0, true)
	WfMenuIcons.put(on, "ear", at, 24.0, WfMenuLook.ON_CHOSEN if WfSound.on else WfMenuLook.SHUT)
	WfMenuLook.write(on, "You", at + Vector2(0, 32), WfMenuLook.NOTE_PX, WfMenuLook.QUIET)
