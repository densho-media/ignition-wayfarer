class_name WfSenseShipPicture
extends WfShipPicture
## The ship with its feeling points. Around a point that was asked run rings, the wider the stronger the strain there.

const RINGS := 3
const WIDEST_PX := 46.0

var room: WfSenseRoom

func _init(of: WfSenseRoom) -> void:
	room = of

func draw_scene(on: CanvasItem) -> void:
	super(on)
	for i in room.felt:
		waves(on, spot(room.PARTS[i][1]), room.felt[i], WIDEST_PX)

static func waves(on: CanvasItem, at: Vector2, strength: float, widest_px: float) -> void:
	var ink := WfMachineLook.GOOD.lerp(WfMenuLook.WARNING, strength)
	for i in RINGS:
		var out := float(i + 1) / RINGS if WfMachineLook.is_calm() else WfMachineLook.under_way(i, RINGS, WfMachineLook.seconds(), 2.4)
		on.draw_arc(at, 6.0 + out * widest_px * strength, 0.0, TAU, 40, Color(ink, 1.0 - 0.8 * out), 2.0, true)
	on.draw_circle(at, 4.5, ink, true, -1.0, true)
