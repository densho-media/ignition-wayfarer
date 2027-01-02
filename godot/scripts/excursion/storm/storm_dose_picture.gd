class_name WfStormDosePicture
extends WfMenuPicture
## What the storm gives in each place, from least to most, beside what the visitor got and the limit for one storm.

const PLACES := [["outside", "Outside", "outside"], ["ring", "In the ring", "walk"], ["refuge", "In the refuge", "shut"]]
const YOU := "you"
const NAME_PX := 148.0
const ICON_PX := 22.0
const SPAN_PX := 132.0
const LIMIT_ROW_PX := 22.0
const BAND_SHARE := 0.42
const BAND_AT_LEAST_PX := 3.0
const INKS := {"outside": WfMenuLook.WARNING, "ring": WfMenuLook.SUN, "refuge": WfMenuLook.HERE, YOU: WfMenuLook.CHOSEN}

static var _most_msv := 0.0

static func doses() -> Array:
	var late := WfStormPractice.came_late()
	var out := PLACES.map(func(row): return row + [WfStormPractice.dose_at_msv(row[0])])
	if not late:
		out.pop_back()
	return out + [[YOU, "You" if late else "You, in the refuge", "heart", WfStormPractice.own_dose_msv()]]

func arrange(places: Array, within: Rect2) -> void:
	super(places, within)
	upright = within.size.x < 480.0

func draw(on: CanvasItem) -> void:
	var shown := doses()
	var tall := minf((area.size.y - LIMIT_ROW_PX) / shown.size(), 64.0)
	var top := area.position.y + maxf((area.size.y - LIMIT_ROW_PX - tall * shown.size()) * 0.5, 0.0)
	var from := area.position.x + (ICON_PX + 8.0 if upright else ICON_PX + NAME_PX)
	var to := area.end.x - (6.0 if upright else SPAN_PX)
	for i in shown.size():
		_draw_row(on, shown[i], Rect2(from, top + tall * i, to - from, tall))
	_draw_the_limit(on, from + (to - from) * WfStormPractice.limit_msv() / most_msv(), top, top + tall * shown.size())

func _draw_row(on: CanvasItem, row: Array, bar: Rect2) -> void:
	var ink: Color = INKS[row[0]]
	var least := bar.size.x * float(row[3][0]) / most_msv()
	var most := maxf(bar.size.x * float(row[3][1]) / most_msv(), BAND_AT_LEAST_PX)
	var band := bar.size.y * BAND_SHARE
	var middle := bar.position.y + bar.size.y * (0.68 if upright else 0.5)
	on.draw_line(Vector2(bar.position.x, middle), Vector2(bar.end.x, middle), WfMenuLook.LINE, 1.0)
	on.draw_rect(Rect2(bar.position.x, middle - band * 0.5, most, band), Color(ink, 0.35))
	on.draw_rect(Rect2(bar.position.x, middle - band * 0.5, maxf(least, 1.0), band), ink)
	var font := ThemeDB.fallback_font
	var words := WfStormPractice.span_words(row[3])
	if upright:
		WfMenuIcons.put(on, row[2], Vector2(area.position.x + ICON_PX * 0.5, middle), ICON_PX, ink)
		on.draw_string(font, Vector2(bar.position.x, middle - band * 0.5 - 5.0), "%s · %s" % [row[1], words], HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, WfMenuLook.INK)
		return
	WfMenuIcons.put(on, row[2], Vector2(area.position.x + ICON_PX * 0.5, middle), ICON_PX, ink)
	on.draw_string(font, Vector2(area.position.x + ICON_PX + 8.0, middle + 5.0), row[1], HORIZONTAL_ALIGNMENT_LEFT, NAME_PX - 8.0, WfMenuLook.NAME_PX, WfMenuLook.INK)
	on.draw_string(font, Vector2(bar.end.x + 10.0, middle + 5.0), words, HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, WfMenuLook.QUIET)

func _draw_the_limit(on: CanvasItem, x: float, top: float, bottom: float) -> void:
	on.draw_dashed_line(Vector2(x, top), Vector2(x, bottom), WfMenuLook.INK, 1.5, 5.0)
	on.draw_string(ThemeDB.fallback_font, Vector2(x + 4.0, bottom + 14.0), "%d: the most for one storm" % roundi(WfStormPractice.limit_msv()), HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, WfMenuLook.INK)

## The scale stands still while the storm passes: it ends at the most somebody outside gets in the whole of it.
static func most_msv() -> float:
	if _most_msv == 0.0:
		var outside := WfRadiationStorm.load_package(WfStormPractice.package()["storm"], WfStormPractice.package()["place_in_space"])
		outside.stay("outside", WfStormPractice.lasts_h())
		_most_msv = float(outside.got_msv["marrow"][1])
	return _most_msv
