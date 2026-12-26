class_name WfTrialPage
extends Node
## #315: what the measuring page may ask of the running game (-- --probe): window.wayfarerTrial(name, value) sets the size of the 3D
## picture, edge smoothing, ambient occlusion and the visible-part lists, and window.wayfarerTrialState says what is drawn with.

var _asked: JavaScriptObject

func _ready() -> void:
	name = "TrialPage"
	process_mode = Node.PROCESS_MODE_ALWAYS
	if not OS.has_feature("web"):
		return
	_asked = JavaScriptBridge.create_callback(_on_asked)
	JavaScriptBridge.get_interface("window").wayfarerTrial = _asked
	_tell()

func _on_asked(given: Array) -> void:
	var value: float = given[1]
	var root := get_tree().root
	match str(given[0]):
		"scale": root.scaling_3d_scale = value
		"smoothing": root.msaa_3d = {0.0: Viewport.MSAA_DISABLED, 2.0: Viewport.MSAA_2X, 4.0: Viewport.MSAA_4X}[value]
		"occlusion": if is_instance_valid(WfInput.quality.occluded): WfInput.quality.occluded.ssao_enabled = value > 0.0
		"lists": WfSession.seen.pause(value == 0.0)
		"as-it-was": WfInput.quality.restart()
	_tell()

func _tell() -> void:
	var root := get_tree().root
	var occluded: Environment = WfInput.quality.occluded
	WfWebPage.publish("wayfarerTrialState", {"chip": RenderingServer.get_video_adapter_name(), "scale": snappedf(root.scaling_3d_scale, 0.001),
		"smoothing": [0, 2, 4, 8][root.msaa_3d], "occlusion": is_instance_valid(occluded) and occluded.ssao_enabled, "parts": WfTrial.chosen()})
