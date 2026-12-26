extends Node
## #124 (GFX-6, docs/WEB_GRAPHICS.md section 8): 3-D graphics quality, owned by the WfInput autoload beside the touch layer.
## The player's Graphics setting always wins: High, Medium and Low each hold one rung of WfQualityLadder, Auto lets the frame-time
## rule move between the rungs. The device default is Auto everywhere. The setting is stored apart from the control profile, in its own file and, in the browser, its own localStorage key.
## A measured run pins a setting for the visit with -- --graphics=<setting>, which is never saved.
## The render scale is bounded both ways in CSS pixels: at most RENDER_DENSITY_MAX rendered pixels per CSS pixel on a touch-first
## device (1 on a desktop), never under RENDER_DENSITY_MIN nor the absolute SCALE_MIN. The 2-D interface is never scaled here, so
## text and touch targets keep their size and sharpness on every rung.

const SETTINGS := ["default", "auto", "high", "medium", "low"]
const SETTINGS_PATH := "user://wayfarer_graphics.cfg"
const BROWSER_KEY := "wayfarer-graphics"
const RENDER_DENSITY_MAX := 1.25
const RENDER_DENSITY_MIN := 0.75
const SCALE_MIN := 0.35
const WALK_DENSITY_MIN := 1.0
const WARM_UP_S := 6.0

var I: Node
var setting := "default"
var pinned := false
var ladder := WfQualityLadder.new()
var mode := "high"
var warm_s := 0.0
var scene: Node = null
var last_usec := 0
var occluded: Environment = null

func _ready() -> void:
	I = get_parent()
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--graphics=") and a.trim_prefix("--graphics=") in SETTINGS:
			setting = a.trim_prefix("--graphics=")
			pinned = true
	if not pinned:
		setting = _load()

func _load() -> String:
	var text := ""
	if OS.has_feature("web") and Engine.has_singleton("JavaScriptBridge"):
		var v = JavaScriptBridge.eval("(function(){try{return localStorage.getItem('%s')||''}catch(e){return ''}})()" % BROWSER_KEY, true)
		text = "" if v == null else str(v)
	if text == "":
		var cf := ConfigFile.new()
		if cf.load(SETTINGS_PATH) == OK:
			text = str(cf.get_value("graphics", "setting", ""))
	return text if text in SETTINGS else "default"

func _save() -> void:
	var cf := ConfigFile.new()
	cf.set_value("graphics", "setting", setting)
	cf.save(SETTINGS_PATH)
	if OS.has_feature("web") and Engine.has_singleton("JavaScriptBridge"):
		JavaScriptBridge.eval("try{localStorage.setItem('%s','%s')}catch(e){}" % [BROWSER_KEY, setting], true)

func setting_label() -> String:
	return mode.capitalize() + (" (device default)" if setting == "default" else "")

func next_setting() -> void:
	setting = SETTINGS[(SETTINGS.find(setting) + 1) % SETTINGS.size()]
	if not pinned:
		_save()
	restart()

## The bounds for this screen, then the rung the setting asks for. Called at start, on a density change and on a new setting.
func restart() -> void:
	var touch_first: bool = I.touch != null and I.touch.primary
	var dpr: float = I.touch.dpr if touch_first else 1.0
	var top := clampf(RENDER_DENSITY_MAX / dpr, SCALE_MIN, 1.0) if touch_first else 1.0
	var floor_scale := minf(top, maxf(SCALE_MIN, RENDER_DENSITY_MIN / dpr))
	ladder = WfQualityLadder.new(top, floor_scale)
	mode = setting if setting != "default" else "auto"
	match mode:
		"medium":
			ladder.rungs = [{"scale": (top + floor_scale) / 2.0, "lod_px": WfQualityLadder.LOD_REDUCED_PX}]
		"low":
			ladder.rungs = [ladder.rungs[-1]]
		"high":
			ladder.rungs = [ladder.rungs[0]]
	warm_s = 0.0
	_apply()

func _apply() -> void:
	var vp := get_tree().root
	var r := ladder.current()
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = maxf(float(r.scale), _walk_floor())
	vp.use_hdr_2d = WfTrial.on("bright-hull")
	vp.mesh_lod_threshold = float(r.lod_px)
	if is_instance_valid(occluded):
		occluded.ssao_enabled = r.get("ambient_occlusion", false)

## Off unless asked for (--with-sharp-walk): indoors every setting draws at least one rendered pixel per CSS pixel.
func _walk_floor() -> float:
	if not WfTrial.on("sharp-walk") or WfSession.perspective != "interior":
		return 0.0
	return minf(1.0, WALK_DENSITY_MIN / (I.touch.dpr if I.touch != null else 1.0))

func view_changed() -> void:
	if WfTrial.on("sharp-walk"):
		_apply()

## #148: the walk's environment takes screen-space ambient occlusion while the rung allows it; the rung changes follow it here.
func ambient_occlusion_on(env: Environment) -> void:
	occluded = env
	env.ssao_enabled = ladder.current().get("ambient_occlusion", false)

func _process(_dt: float) -> void:
	var now := Time.get_ticks_usec()
	var frame_ms := (now - last_usec) / 1000.0
	last_usec = now
	if mode != "auto":
		return
	if get_tree().current_scene != scene:
		scene = get_tree().current_scene
		warm_s = 0.0
		ladder.restart_window()
	if get_tree().paused or I.modal():
		ladder.restart_window()
		return
	warm_s += frame_ms / 1000.0
	if warm_s < WARM_UP_S:
		return
	if ladder.feed(frame_ms):
		_apply()

func snapshot() -> Dictionary:
	var r := ladder.current()
	return {"setting": setting, "pinned": pinned, "mode": mode, "rung": ladder.rung, "rungs": ladder.rungs.size(),
		"scale": snappedf(float(r.scale), 0.001), "lod_px": r.lod_px, "ambient_occlusion": r.get("ambient_occlusion", false), "p95_ms": snappedf(ladder.last_p95_ms, 0.1), "steps": ladder.steps.slice(-8)}
