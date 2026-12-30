class_name WfEyeWindow
extends TextureRect
## The view ahead through the EYE (#383): a second camera in the sky the scene already draws round the ship, taken as a still a few times a
## second. Whoever shows it says where the eye stands and which way it looks, and keeps the ship itself out of the way.

const FOV_DEG := 24.0
const TAKEN_EVERY_S := 0.4
const MOST_PIXELS_PER_POINT := 2.0

var _view := SubViewport.new()
var _eye := Camera3D.new()
var _since_s := INF

func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_eye.fov = FOV_DEG
	_eye.near = 1.0
	_eye.far = 5000.0
	_view.add_child(_eye)
	add_child(_view)
	texture = _view.get_texture()

func look_again() -> void:
	_since_s = INF

func look(dt: float, from: Vector3, toward: Vector3) -> void:
	_since_s += dt
	if _since_s < TAKEN_EVERY_S or size.x < 2.0 or size.y < 2.0:
		return
	_since_s = 0.0
	_view.size = Vector2i(size * minf(get_tree().root.content_scale_factor, MOST_PIXELS_PER_POINT))
	_eye.current = true
	_eye.look_at_from_position(from, from + toward, Vector3.UP if absf(toward.normalized().y) < 0.99 else Vector3.RIGHT)
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE
