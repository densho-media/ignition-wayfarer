class_name WfStillShip
extends Node
## #308, #315 (off unless asked for): at the helm the ship, its engine light and the Yard are drawn into one transparent picture of their
## own, and drawn again only when something in _seen() changed. While the view turns every frame is drawn anew. --with-kept-picture keeps
## it, --with-ship-apart draws it in every frame: the reduced picture then has a viewport of its own size and holds its bright highlights.

const LAYER_BIT := 1 << 18
const SUN_TOLERANCE_RAD := 0.0017453
const ENERGY_TOLERANCE := 0.005
const ENGINE_TOLERANCE := 0.01
const PLACE_TOLERANCE_PX := 0.25
## The sky's reflections follow the sun over several frames: a picture drawn at the change is drawn once more when they have settled.
const REFLECTION_SETTLES_FRAMES := 6
const SHOW := "shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;
uniform sampler2D picture : filter_linear, repeat_disable;
uniform bool as_drawn = true;
uniform mat3 now_basis; uniform vec3 now_eye;
uniform mat3 then_basis; uniform vec3 then_eye;
uniform vec3 plane_normal; uniform vec3 plane_point;
uniform vec2 half_view;
void fragment() {
	vec2 at = UV; float seen = 1.0;
	if (!as_drawn) {
		vec3 ray = now_basis * vec3((UV.x * 2.0 - 1.0) * half_view.x, (1.0 - UV.y * 2.0) * half_view.y, -1.0);
		float s = dot(plane_point - now_eye, plane_normal) / dot(ray, plane_normal);
		vec3 p = (now_eye + ray * s - then_eye) * then_basis;
		at = vec2(0.5 + 0.5 * p.x / (-p.z * half_view.x), 0.5 - 0.5 * p.y / (-p.z * half_view.y));
		seen = (s > 0.0 && p.z < 0.0 && all(greaterThanEqual(at, vec2(0.0))) && all(lessThanEqual(at, vec2(1.0)))) ? 1.0 : 0.0;
	}
	COLOR = textureLod(picture, at, 0.0) * seen;
}"

var helm: Node3D
var carried := false
var tolerance_px := 1.0
var always := false
var settle := true
var settles_in := 0
var frames := 0
var drawings := 0
var reasons := {}
var worst_error_px := 0.0
var port := SubViewport.new()
var eye := Camera3D.new()
var sheet := CanvasLayer.new()
var show := ColorRect.new()
var look := ShaderMaterial.new()
var was := {}
var then := Transform3D()
var corners := PackedVector3Array()
var changed_layers := {}
var focus := Vector3.ZERO
var had_mask := 0
var added_light := {}

static func asked_for(helm_scene: Node3D) -> WfStillShip:
	if helm_scene.ship == null or not (WfTrial.on("kept-picture") or WfTrial.on("ship-apart")):
		return null
	var still := on(helm_scene, false, 0.0)
	still.always = WfTrial.on("ship-apart")
	return still

static func on(helm_scene: Node3D, carry: bool, tolerance: float) -> WfStillShip:
	var still := WfStillShip.new()
	still.helm = helm_scene
	still.carried = carry
	still.tolerance_px = tolerance
	still.name = "StillShip"
	still.process_priority = 900000
	still.process_mode = Node.PROCESS_MODE_ALWAYS
	helm_scene.add_child(still)
	return still

func _ready() -> void:
	for root in [helm.ship, helm.engine_glow] + ([helm.voyage_helm.yard, helm.voyage_helm.yard.tugs()] if helm.voyage_helm != null else []):
		_move(root)
	for light in helm.find_children("*", "DirectionalLight3D", true, false):
		changed_layers[light] = light.layers
		light.layers |= LAYER_BIT
	_let_the_sky_through_the_exhaust()
	had_mask = helm.cam.cull_mask
	helm.cam.cull_mask &= ~LAYER_BIT
	var hull: AABB = helm.voyage_helm._ship_box if helm.voyage_helm != null else AABB(Vector3(-190, -45, -45), Vector3(380, 90, 90))
	for i in 8:
		corners.append(hull.get_endpoint(i))
	port.transparent_bg = true
	port.render_target_update_mode = SubViewport.UPDATE_DISABLED
	port.positional_shadow_atlas_size = 0
	add_child(port)
	var env: Environment = helm.get_world_3d().environment.duplicate()
	env.background_mode = Environment.BG_CLEAR_COLOR
	eye.environment = env
	eye.cull_mask = LAYER_BIT
	port.add_child(eye)
	sheet.layer = -2
	look.shader = Shader.new()
	look.shader.code = SHOW
	look.set_shader_parameter("picture", port.get_texture())
	show.material = look
	show.set_anchors_preset(Control.PRESET_FULL_RECT)
	show.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet.add_child(show)
	add_child(sheet)
	WfSession.seen.look_again()

func _move(node: Node) -> void:
	if node is VisualInstance3D and not node in changed_layers:
		changed_layers[node] = node.layers
		node.layers = (node.layers | LAYER_BIT) if node is Light3D else LAYER_BIT
	for child in node.get_children():
		_move(child)

## The exhaust only adds light: blend_add also adds to the picture's alpha, which would hide the stars behind it.
func _let_the_sky_through_the_exhaust() -> void:
	for plume in helm.engine_glow.find_children("*", "MeshInstance3D", true, false):
		var paint := plume.material_override as ShaderMaterial
		if paint == null:
			continue
		added_light[paint] = paint.shader
		var clear := Shader.new()
		clear.code = paint.shader.code.replace("blend_add", "blend_premul_alpha").replace("ALBEDO = ", "ALPHA = 0.0;\n\tALBEDO = ")
		paint.shader = clear

func off() -> void:
	for paint in added_light:
		paint.shader = added_light[paint]
	set_process(false)
	for node in changed_layers:
		node.layers = changed_layers[node]
	helm.cam.cull_mask = had_mask
	WfSession.seen.look_again()
	queue_free()
	sheet.visible = false

func _seen() -> Dictionary:
	var main := helm.get_viewport()
	var sun: DirectionalLight3D = helm.solar.sun_light
	var glow: WfEngineGlow = helm.engine_glow
	var yard = helm.voyage_helm.yard if helm.voyage_helm != null else null
	return {"size": Vector2i(Vector2(main.size) * main.scaling_3d_scale),
		"finish": [main.msaa_3d, main.mesh_lod_threshold, helm.cam.fov, helm.cam.keep_aspect],
		"shown": [helm.ship.is_visible_in_tree(), glow.is_visible_in_tree(), yard != null and yard.is_visible_in_tree(), yard != null and yard.tugs().is_visible_in_tree()],
		"engine": [glow._shown_power, glow.heat], "sun": sun.global_basis.z, "energy": sun.light_energy, "yard": yard.global_transform if yard != null and yard.visible else Transform3D(), "eye": helm.cam.global_transform}

func _why(now: Dictionary) -> String:
	if was.is_empty(): return "first"
	for same in ["size", "finish", "shown"]:
		if now[same] != was[same]: return same
	for k in 2:
		var level: float = maxf(now["engine"][k], 0.0)
		var drawn: float = maxf(was["engine"][k], 0.0)
		if absf(level - drawn) > ENGINE_TOLERANCE or (level == 0.0) != (drawn == 0.0): return "engine"
	if absf(now["energy"] / was["energy"] - 1.0) > ENERGY_TOLERANCE or (now["sun"] as Vector3).angle_to(was["sun"]) > SUN_TOLERANCE_RAD: return "sun"
	if now["shown"][2] and _yard_moved_px(now) > PLACE_TOLERANCE_PX: return "yard"
	if now["eye"] != was["eye"]:
		if not carried or _carried_error_px(now) > tolerance_px: return "eye"
	return ""

func _focal_px(size: Vector2i) -> float:
	return size.y / (2.0 * tan(deg_to_rad(helm.cam.fov) / 2.0))

func _yard_moved_px(now: Dictionary) -> float:
	var worst := 0.0
	for corner in corners:
		worst = maxf(worst, _picture_of(was["yard"] * corner, now["eye"], now["size"]).distance_to(_picture_of(now["yard"] * corner, now["eye"], now["size"])))
	return worst

func _picture_of(point: Vector3, from: Transform3D, size: Vector2i) -> Vector2:
	var p := point * from
	return Vector2(p.x, p.y) / maxf(-p.z, 0.01) * _focal_px(size)

func _normal() -> Vector3:
	var toward := then.origin - focus
	var beside := Vector3(0, toward.y, toward.z)
	return beside.normalized() if beside.length() > 0.35 * toward.length() else toward.normalized()

func _carried_error_px(now: Dictionary) -> float:
	var worst := 0.0
	var n := _normal()
	var eye_now: Transform3D = now["eye"]
	for corner in corners:
		var ray := corner - then.origin
		var held := then.origin + ray * ((focus - then.origin).dot(n) / ray.dot(n))
		worst = maxf(worst, _picture_of(held, eye_now, now["size"]).distance_to(_picture_of(corner, eye_now, now["size"])))
	return worst

func _process(_dt: float) -> void:
	frames += 1
	var now := _seen()
	var why := "always" if always else _why(now)
	if why != "" and (was.is_empty() or (now["sun"] as Vector3).angle_to(was["sun"]) > SUN_TOLERANCE_RAD): settles_in = REFLECTION_SETTLES_FRAMES
	elif settles_in > 0:
		settles_in -= 1
		if settles_in == 0 and settle and why == "": why = "reflection"
	if why != "":
		drawings += 1
		reasons[why] = reasons.get(why, 0) + 1
		was = now
		then = now["eye"]
		port.size = now["size"]
		port.msaa_3d = now["finish"][0]
		port.mesh_lod_threshold = now["finish"][1]
		eye.fov = now["finish"][2]
		eye.near = helm.cam.near
		eye.far = helm.cam.far
		eye.keep_aspect = now["finish"][3]
		eye.global_transform = then
		port.render_target_update_mode = SubViewport.UPDATE_ONCE
	var as_drawn: bool = now["eye"] == then
	look.set_shader_parameter("as_drawn", as_drawn)
	if not as_drawn:
		worst_error_px = maxf(worst_error_px, _carried_error_px(now))
		var size: Vector2i = now["size"]
		var up := tan(deg_to_rad(helm.cam.fov) / 2.0)
		look.set_shader_parameter("half_view", Vector2(up * size.x / size.y, up))
		look.set_shader_parameter("now_basis", (now["eye"] as Transform3D).basis)
		look.set_shader_parameter("now_eye", (now["eye"] as Transform3D).origin)
		look.set_shader_parameter("then_basis", then.basis)
		look.set_shader_parameter("then_eye", then.origin)
		look.set_shader_parameter("plane_normal", _normal())
		look.set_shader_parameter("plane_point", focus)

func record() -> Dictionary:
	return {"frames": frames, "drawings": drawings, "reasons": reasons, "size": str(port.size), "worst_error_px": worst_error_px}
