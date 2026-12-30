class_name WfRingExitHud
extends CanvasLayer
## The few signs of the way out of a turning ring: the line that says what is next, the arrow of what the body feels, the moment to step over,
## and after letting go how much speed each aid could take off. The menu is a drawn sheet.

const EDGE_PX := 16.0
const LINE_WIDE_PX := 460.0
const UNDER_THE_CORNER_BUTTONS_PX := 78.0

var mode: WfRingExit
var line: RichTextLabel
var gauge := WfRingGauge.new()
var marks := WfRingMarks.new()
var menu := WfTrainingConsole.new()
var keys: RichTextLabel

func setup(of: WfRingExit) -> void:
	mode = of
	layer = 1
	marks.mode = of
	marks.mouse_filter = Control.MOUSE_FILTER_IGNORE
	marks.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(marks)
	line = WfKeyText.label(15, WfMenuLook.INK, true)
	line.add_theme_stylebox_override("normal", WfKeyText.dark_panel())
	add_child(line)
	gauge.mode = of
	gauge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(gauge)
	keys = WfKeyText.label(14, WfMenuLook.QUIET.lightened(0.3), true)
	add_child(keys)
	menu.stand_over(self)
	menu.left_by_key.connect(mode.way_out)

func open_the_menu() -> void:
	visible = true
	var let_go: Dictionary = mode.spec["let_go"]
	var choices := [[WfMenuPlace.make("Way out", "outside", "HATCH", "from the ring's roof", WfMenuPlace.Tone.MAIN), mode.way_out],
		[WfMenuPlace.make("Way in", "inside", "AIRLOCK", "from the main airlock"), mode.way_in]]
	for place in let_go["places"]:
		choices.append([WfMenuPlace.make(LET_GO[place["id"]], "float", place["id"], "%.2f g · %.1f m/s" % [place["weight_g"], place["speed_m_s"]]),
			mode.let_go_at.bind(place["id"])])
	menu.show_page("Out of a turning ring", "Climb out while the ring turns, or let go and see where you fly. Practice only: a real rescue stops the ring first.",
		WfRingExitPicture.new(let_go), choices)

const LET_GO := {"HUB": "Let go at the hub", "SPOKE": "Let go halfway", "ROOF_EDGE": "Let go off the roof", "RIM": "Let go at the rim"}

func close_the_menu() -> void:
	menu.close()

func refresh() -> void:
	var playing := mode.stage != WfRingExit.Stage.CHOOSING
	line.visible = playing
	gauge.visible = playing
	marks.visible = mode.stage == WfRingExit.Stage.FLYING
	marks.queue_redraw()
	keys.visible = playing and not WfInput.uses_touch_labels()
	if menu.visible:
		menu.keep_layout()
	if not playing:
		return
	var size := get_viewport().get_visible_rect().size
	var left: float = EDGE_PX
	var top: float = EDGE_PX
	var wide := minf(LINE_WIDE_PX, size.x - 2.0 * EDGE_PX)
	if WfInput.compact():
		left = WfInput.touch.safe[0] + WfInput.touch.EDGE
		top = WfInput.touch.text_top()
		wide = size.x - left - WfInput.touch.safe[2] - WfInput.touch.EDGE if WfInput.touch.narrow() else clampf(size.x * 0.46, 240.0, 440.0)
	line.text = mode.said
	line.position = Vector2(left, top)
	line.custom_minimum_size = Vector2(wide, 0)
	line.size = Vector2(wide, 0)
	var flying := mode.stage == WfRingExit.Stage.FLYING
	gauge.size = WfRingGauge.SIZE_FLYING if flying else WfRingGauge.SIZE
	var stick_below := WfInput.compact() and size.x > size.y and not flying
	gauge.position = Vector2(size.x - gauge.size.x - EDGE_PX, UNDER_THE_CORNER_BUTTONS_PX) if stick_below else Vector2(left, top + line.get_content_height() + 26.0)
	gauge.queue_redraw()
	keys.text = " · ".join(mode.buttons().map(func(b): return "%s %s" % [_key(b[0]), b[1].to_lower()]) + [_key("evaops.map") + " menu"])
	keys.position = Vector2(EDGE_PX, size.y - 84.0)
	keys.size = Vector2(size.x - 2.0 * EDGE_PX, 24.0)

static func _key(id: String) -> String:
	return "[" + WfInput.label(id) + "]"
