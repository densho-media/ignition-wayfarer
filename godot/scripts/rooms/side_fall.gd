class_name WfSideFall
extends RefCounted
## Soup or water that leaves a spout at rest in the turning ring: the stream drawn along its true way, drops that fly it, and how far beside
## the plumb mark it lands.

const DROPS := 9
const LABEL_ABOVE_M := 0.16
const DROP_COLOR := Color(0.62, 0.84, 1.0)

var beside_m := 0.0
var drawn_to: Vector3                     # where the stream of the model ends
var left_s := 0.0

var _fall: WfSpinFall
var _origin: Vector3
var _shown := Node3D.new()
var _drops: Array[MeshInstance3D] = []
var _t := 0.0

func _init(host: WfExcursion, ring: Dictionary, rec: Dictionary, stream: Node3D, drop_radius_m: float) -> void:
	_origin = ring["rest"]
	var spin := Vector3.RIGHT * absf(float(host.dyn["rings"][0]["omega_rad_s"])) * signf(float(ring["rate"]))
	var from := WfLine.g(rec["from_m"])
	_fall = WfSpinFall.new(from, Vector3(from.x, 0.0, 0.0), spin, float(rec["catch_radius_m"]))
	drawn_to = WfLine.g(rec["lands_m"])
	beside_m = _fall.lands_beside_m()
	(ring["node"] as Node3D).add_child(_shown)
	if stream != null:
		stream.reparent(_shown, true)
	var shape := SphereMesh.new()
	shape.radius = drop_radius_m
	shape.height = drop_radius_m * 2.0
	shape.radial_segments = 8
	shape.rings = 4
	for i in DROPS:
		var drop := MeshInstance3D.new()
		drop.mesh = shape
		drop.material_override = stream_material(stream)
		_shown.add_child(drop)
		_drops.append(drop)
	var label := Label3D.new()
	label.text = "%d cm beside\nstraight down" % roundi(beside_m * 100.0)
	label.font_size = 48
	label.pixel_size = 0.0011
	label.outline_size = 14
	label.modulate = DROP_COLOR
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.position = lands() - Vector3(0.0, lands().y, lands().z).normalized() * LABEL_ABOVE_M - _origin
	_shown.add_child(label)
	_shown.visible = false

func stream_material(stream: Node3D) -> Material:
	var mesh := stream as MeshInstance3D
	if mesh != null and mesh.mesh != null and mesh.get_active_material(0) != null:
		return mesh.get_active_material(0)
	return WfShipPaint.glowing(DROP_COLOR, 0.3, 0.4)

func lands() -> Vector3:
	return _fall.landing()

func starts() -> Vector3:
	return _fall.place(0.0)

func running() -> bool:
	return left_s > 0.0

func run(for_s: float) -> void:
	left_s = for_s
	_t = 0.0
	_shown.visible = true

func stop() -> void:
	left_s = 0.0
	_shown.visible = false

func step(dt: float) -> void:
	if not running():
		return
	left_s -= dt
	_t += dt
	if left_s <= 0.0:
		stop()
	for i in DROPS:
		_drops[i].position = _fall.place(fposmod(_t + _fall.falls_for_s * i / DROPS, _fall.falls_for_s)) - _origin
