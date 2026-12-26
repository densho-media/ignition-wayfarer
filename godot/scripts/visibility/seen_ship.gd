class_name WfSeenShip
extends Node
## Draws only the ship parts that can be seen from where the view stands (WfSeenParts, #351): in the rings, and from the helm's outside
## view. Everywhere else, and for a remote picture, a film set, a place to watch a departure from (#250) or lists that do not fit this ship, the whole ship is drawn.

const NARROWEST_VIEW_DEG := 30.0          # a telescope shows parts that the lists leave out as too small to see

var parts := WfSeenParts.new()
var _ship: Node3D = null
var _opened := false
var _paused := false

func _ready() -> void:
	name = "SeenShip"
	process_priority = 1000
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_process(WfTrial.on("lists"))

func _process(_dt: float) -> void:
	var scene := get_tree().current_scene
	var ship = scene.get("ship") if scene != null and scene.is_node_ready() else null
	if ship == null or WfSession.perspective == "":
		return
	if ship != _ship:
		_take(ship)
	parts.show_only(WfSeenParts.EVERYTHING if _paused else _list_for(scene))

func _take(ship: Node3D) -> void:
	if not is_instance_valid(_ship):
		parts.forget_the_ship()
	_ship = ship
	if not _opened:
		_opened = true
		open(WfSeenParts.load_spec())
	parts.attach(ship, WfSession.manifest())

func open(spec: Dictionary) -> void:
	if not parts.open(WfSession.manifest(), spec):
		print("WF_LISTS the whole ship is drawn: ", parts.why_everything)

func _list_for(scene: Node) -> int:
	var eye := get_viewport().get_camera_3d()
	if eye == null or eye.fov < NARROWEST_VIEW_DEG:
		return WfSeenParts.EVERYTHING
	if WfSession.perspective == "helm":
		return WfSeenParts.EVERYTHING if scene.watch.watching() else parts.list_outside(_ship.global_transform.affine_inverse() * eye.global_position)
	if WfSession.perspective != "interior" or scene.shows_another_place():
		return WfSeenParts.EVERYTHING
	return parts.list_at(eye.global_position, scene.frames, eye.near)

## Before another view takes over the ship or changes its render layers: every part is back on its own layer.
func look_again() -> void:
	parts.everything()

func pause(paused: bool) -> void:
	_paused = paused
	look_again()

func record() -> Dictionary:
	return {"list": parts.shown_list, "left_out": parts.left_out(), "why_everything": parts.why_everything}
