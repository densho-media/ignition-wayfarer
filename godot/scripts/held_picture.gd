class_name WfHeldPicture
extends CanvasLayer
## A view that opens for the first time needs dozens of new shaders, and the browser stands still until they are ready. The last picture of
## the old view stays under the new readings meanwhile, and the new view draws one part of each kind a few at a time, so that input and
## readings go on. The way through the airlock has a picture of its own (WfBehindTheHatch).

const LONG_FRAME_MS := 100.0
const SMOOTH_SHARE := 0.6
const LAST_FRAMES := 2

static var _last_picture: Texture2D
static var _put_away: Array[CanvasLayer] = []

var _scene: Node3D
var _held_back: Array[GeometryInstance3D] = []
var _one_of_each: Array[GeometryInstance3D] = []
var _drawn_now: Array[GeometryInstance3D] = []
var _kinds_a_frame := 1
var _long_frame_ms := maxf(LONG_FRAME_MS, 1000.0 / maxf(1.0, Engine.get_frames_per_second()))      # on a slow device, no longer than its frames are anyway
var _frame_began_ms := 0
var _began_ms := Time.get_ticks_msec()
var _last_frames := LAST_FRAMES

## The picture wanted is the ship alone: readings and buttons are put away for the one frame that is kept.
static func put_the_readings_away(root: Node) -> void:
	for layer: CanvasLayer in root.find_children("*", "CanvasLayer", true, false):
		if layer.visible:
			layer.visible = false
			_put_away.append(layer)

static func take(root: Window) -> void:
	var image := root.get_texture().get_image() if DisplayServer.get_name() != "headless" else null
	_last_picture = ImageTexture.create_from_image(image) if image != null and not image.is_empty() else null
	for layer in _put_away:
		if is_instance_valid(layer):
			layer.visible = true
	_put_away.clear()

static func hold_over(scene: Node) -> WfHeldPicture:
	var held := WfHeldPicture.new()
	held._scene = scene
	WfSession.add_child(held)
	return held

func _ready() -> void:
	name = "HeldPicture"
	layer = -1
	process_priority = 2000
	process_mode = Node.PROCESS_MODE_ALWAYS
	var sheet := TextureRect.new()
	sheet.texture = _last_picture
	sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	sheet.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	sheet.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(sheet)
	_last_picture = null
	WfSession.seen.pause(true)
	_hold_back_the_scene()
	WfWebPage.leaving_for(WfSession.perspective)
	_frame_began_ms = Time.get_ticks_msec()

func _hold_back_the_scene() -> void:
	var eye := get_viewport().get_camera_3d()
	var known := {}
	var kinds := WfShaderKinds.new()
	for home: Node in [_scene, _scene.ship]:
		for item: GeometryInstance3D in home.find_children("*", "GeometryInstance3D", true, false):
			_held_back.append(item)
			_draw(item, false)
			if item is MeshInstance3D and item.is_visible_in_tree() and _in_the_picture(eye, item) and kinds.brings_a_new_one(item, known):
				_one_of_each.append(item)

static func _in_the_picture(eye: Camera3D, item: GeometryInstance3D) -> bool:
	var box := item.global_transform * item.get_aabb()
	return eye != null and eye.get_frustum().all(func(side: Plane): return side.distance_to(box.get_support(-side.normal)) <= 0.0)

static func _draw(item: GeometryInstance3D, drawn: bool) -> void:
	RenderingServer.instance_set_layer_mask(item.get_instance(), item.layers if drawn else 0)

func _process(_dt: float) -> void:
	var now := Time.get_ticks_msec()
	var frame_ms := now - _frame_began_ms
	_frame_began_ms = now
	_put_back(_drawn_now, false)
	if not _one_of_each.is_empty():
		_kinds_a_frame = _kinds_a_frame * 2 if frame_ms < SMOOTH_SHARE * _long_frame_ms else maxi(1, _kinds_a_frame / 2) if frame_ms > _long_frame_ms else _kinds_a_frame
		for i in mini(_kinds_a_frame, _one_of_each.size()):
			_drawn_now.append(_one_of_each.pop_back())
		_put_back(_drawn_now, true, false)
		return
	_put_back(_held_back, true)
	_last_frames -= 1
	if _last_frames <= 0:
		close()

func _put_back(items: Array[GeometryInstance3D], drawn: bool, done := true) -> void:
	for item in items:
		if is_instance_valid(item):
			_draw(item, drawn)
	if done:
		items.clear()

func close() -> void:
	_put_back(_held_back, true)
	WfSession.seen.pause(false)
	WfSession.views.held_for(Time.get_ticks_msec() - _began_ms)
	WfWebPage.arrived()
	queue_free()
