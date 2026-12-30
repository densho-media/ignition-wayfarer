class_name WfAtlasRulePicture
extends WfMenuPicture
## A rule as one scene, amber around it while something is tried against it.

const TALL_FOR_WIDE_UPRIGHT := 0.95
const TALL_FOR_WIDE := 0.42
const INSIDE_PX := 16.0

var rule: WfAtlasRule
var tried: int

func _init(of: WfAtlasRule, under_way: int) -> void:
	rule = of
	tried = under_way

func arrange(places: Array, within: Rect2) -> void:
	super(places, within)
	upright = within.size.y > within.size.x
	var tall := minf(within.size.y, within.size.x * (TALL_FOR_WIDE_UPRIGHT if upright else TALL_FOR_WIDE))
	var wide := minf(within.size.x, tall / TALL_FOR_WIDE)
	area = Rect2(within.position + (within.size - Vector2(wide, tall)) * 0.5, Vector2(wide, tall))

func draw(on: CanvasItem) -> void:
	var ink := WfMenuLook.EDGE if tried == WfAtlasRule.NO_TRY else WfMenuLook.CHOSEN
	on.draw_style_box(WfMenuLook.box(Color(ink, 0.05), Color(ink, 0.8), 14, 2), area)
	rule.draw(on, area.grow(-INSIDE_PX), tried, WfMachineLook.seconds())
