class_name WfHelmVisit
extends Node3D
## HELM-001: the way from the trunk through the helm hatch to the helm seat (rig stage "helm"), its mark on the trunk wall, and the live
## pictures on the room's forward screens. Presentation only; the room, the way and the screens come from helm_room.py.

const LINE_ID := "HELM"
const REACH_S := 1.2
const SEATED_WITHIN_M := 0.02
const FACE_FORWARD_FROM_M := 1.4
const HATCH_COLOR := Color(0.35, 0.85, 0.62)
const SCREENS_LIVE_WITHIN_M := 7.0
const SCREEN_EVERY_S := 0.35
const SCREEN_PX := Vector2i(640, 270)
const SCREEN_EXPOSURE := 1.8
const PICTURE_LIFT_M := 0.0015
const VIEWS := {
	"VIEW_AHEAD": {"at": Vector3(196.0, 9.0, 0.0), "look": Vector3(400.0, 9.0, 0.0), "fov": 50.0},
	"VIEW_PORT": {"at": Vector3(118.0, 34.0, -96.0), "look": Vector3(60.0, 0.0, 0.0), "fov": 34.0},
	"VIEW_STARBOARD": {"at": Vector3(-20.0, 26.0, 62.0), "look": Vector3(-150.0, 0.0, 0.0), "fov": 38.0},
}

var host: WfExcursion
var stage: Dictionary
var centre := Vector3.ZERO
var _pictures: Array = []
var _next_picture := 0
var _wait_s := 0.0

static func add_line(host_: WfExcursion, dt: float) -> void:
	var stage_: Dictionary = host_.stages["helm"]
	var way := WfLine.new()
	way.id = LINE_ID
	for q in stage_["line"]:
		way.add(WfLine.g(q["p"]), WfLine.g(q["up"]), str(q["phase"]), float(q["s_m"]))
		if q["phase"] == "hatch":
			way.marks["hatch"] = float(q["s_m"])
	way.finish(dt)
	host_.lines[LINE_ID] = way
	var board: WfLine = host_.lines["BOARD"]
	board.marks[LINE_ID] = board.nearest_s(way.p[0])

func _init(p_host: WfExcursion) -> void:
	host = p_host
	stage = host.stages["helm"]
	centre = WfLine.g(stage["centre_m"])
	name = "HelmVisit"

func _ready() -> void:
	_mark_the_hatch()
	for q in stage["screens"]:
		if VIEWS.has(q["id"]):
			_pictures.append(_live_picture(q, VIEWS[q["id"]]))

func _mark_the_hatch() -> void:
	var port: Dictionary = stage["port"]
	var trunk_r: float = float(host.stages["trunk"]["clear_radius_m"]) - 0.015
	var at := Vector3(float(port["x_m"]), 0, 0)
	var r := float(port["clear_radius_m"])
	var rim := []
	for i in 48:
		var a := TAU * i / 48.0
		var side := r * sin(a)
		rim.append(at + Vector3(r * cos(a), sqrt(trunk_r * trunk_r - side * side), side))
	var band := MeshInstance3D.new()
	band.mesh = WfShipMap.tube_mesh(rim, 0.022, true)
	band.material_override = host._sign_material(HATCH_COLOR)
	add_child(band)
	var tag := Label3D.new()
	tag.text = "Helm"
	tag.font_size = 48
	tag.pixel_size = 0.0018
	tag.outline_size = 12
	tag.modulate = HATCH_COLOR
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.position = at + Vector3(0, trunk_r * 0.8, 0)
	tag.add_to_group(WfExcursion.SIGN_GROUP)
	add_child(tag)

func _live_picture(screen: Dictionary, view: Dictionary) -> SubViewport:
	var port := SubViewport.new()
	port.size = SCREEN_PX
	port.render_target_update_mode = SubViewport.UPDATE_DISABLED
	port.msaa_3d = Viewport.MSAA_DISABLED
	add_child(port)
	var eye := Camera3D.new()
	eye.environment = WfHeroLook.environment(WfHeroLook.record())
	eye.environment.tonemap_exposure = SCREEN_EXPOSURE
	eye.fov = view["fov"]
	eye.near = 0.5
	eye.far = 3000.0
	eye.look_at_from_position(view["at"], view["look"], Vector3.UP)
	port.add_child(eye)
	eye.current = true
	var width: float = screen["size_m"][0]
	var height: float = screen["size_m"][1]
	port.size = Vector2i(SCREEN_PX.x, int(SCREEN_PX.x * height / width))
	var quad := QuadMesh.new()
	quad.size = Vector2(width, height)
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.albedo_texture = port.get_texture()
	quad.material = glow
	var face := MeshInstance3D.new()
	face.mesh = quad
	face.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var right := WfLine.g(screen["right"])
	var up := WfLine.g(screen["up"])
	var toward_crew := right.cross(up)
	face.transform = Transform3D(Basis(right, up, toward_crew), WfLine.g(screen["centre_m"]) + toward_crew * PICTURE_LIFT_M)
	add_child(face)
	return port

func _process(dt: float) -> void:
	_wait_s -= dt
	if _wait_s > 0.0 or _pictures.is_empty():
		return
	var eye := get_viewport().get_camera_3d()
	if eye == null or eye.global_position.distance_to(centre) > SCREENS_LIVE_WITHIN_M:
		return
	_wait_s = SCREEN_EVERY_S
	(_pictures[_next_picture] as SubViewport).render_target_update_mode = SubViewport.UPDATE_ONCE
	_next_picture = (_next_picture + 1) % _pictures.size()

func draw_pictures() -> void:
	for port: SubViewport in _pictures:
		port.render_target_update_mode = SubViewport.UPDATE_ONCE

func on_the_way() -> bool:
	return host.move == "LINE" and host.line.id == LINE_ID

func in_reach() -> bool:
	return host.move == "LINE" and host.line.id == "BOARD" and host.branch_to < 0.0 and absf(host.ls - float(host.line.marks[LINE_ID])) < REACH_S

func inside() -> bool:
	return on_the_way() and host.ls > float(host.line.marks["hatch"])

func seated() -> bool:
	return on_the_way() and host.ls > host.line.length() - SEATED_WITHIN_M

func hatch_open() -> bool:
	return host.closures[stage["closure"]]["value"] >= 0.999

func faces_forward() -> bool:
	return on_the_way() and host.ls > host.line.length() - FACE_FORWARD_FROM_M

func use() -> String:
	if in_reach():
		host.closures[stage["closure"]]["target"] = 1.0
		host.branch_line = LINE_ID
		host.branch_to = float(host.line.marks[LINE_ID])
		return "branch HELM"
	if seated():
		WfSession.switch("helm")
		return "take the helm"
	return ""

func use_label() -> String:
	if in_reach():
		return "Use · into the helm room"
	return "Use · fly the ship" if seated() and not WfStormPractice.under_way() else ""

func step_text() -> String:
	if WfStormPractice.under_way():
		return "Hold %s: float back to the trunk." % host.key("player.move_back")
	if seated():
		return "The helm seat. Look round; press %s to fly the ship, hold %s to float back to the trunk." % [host.key("exc.use"), host.key("player.move_back")]
	if not hatch_open():
		return "The hatch to the helm room is opening."
	return "Hold %s: float through the hatch to the helm seat." % host.key("player.move_forward")
