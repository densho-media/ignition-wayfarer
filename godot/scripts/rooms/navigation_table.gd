class_name WfNavigationTable
extends RefCounted
## The chart table in ring B's navigation room: Use opens the sky over the table (WfChartTable) on the ship's own voyage, and the course that is
## chosen there waits at the helm.

const SURFACE := "Prod_RB_NAV_CHART_Chart_Surface"
const RING := 1
const REACH_M := 1.7
const READS_THE_ANSWER_S := 1.2

var table: WfChartTable = null

var _host: WfExcursion
var _at: Vector3
var _closes_in_s := INF

static func of(host: WfExcursion, by_source: Dictionary) -> WfNavigationTable:
	var surface := by_source.get(SURFACE) as Node3D
	return WfNavigationTable.new(host, surface) if surface != null else null

func _init(host: WfExcursion, surface: Node3D) -> void:
	_host = host
	var glass: MeshInstance3D = surface if surface is MeshInstance3D else surface.find_children("*", "MeshInstance3D", true, false)[0]
	var ring: Dictionary = host.frames[host.ring_ids[RING]]
	_at = (ring["node"] as Node3D).global_transform.affine_inverse() * glass.global_transform * glass.get_aabb().get_center() + ring["rest"]

func _voyage() -> WfVoyage:
	return WfSession.flight as WfVoyage

func _in_reach() -> bool:
	return _host.move == "WALK" and WfFrames.ring_index(_host.walk_zone) == RING and _voyage() != null and _host.actor.global_position.distance_to(_at) < REACH_M

func busy() -> bool:
	return table != null and table.visible

func page() -> Control:
	return table if busy() else null

func place_in_reach() -> Vector3:
	return _at

func use_label() -> String:
	if busy():
		return "Use · close the chart"
	return "Use · choose a course" if _in_reach() else ""

func use() -> String:
	if busy():
		_close()
		return "close the chart"
	if table == null or table.voyage != _voyage():
		_set_up()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	table.open()
	return "chart table"

func _set_up() -> void:
	if table != null:
		table.queue_free()
	table = WfChartTable.new().setup(_voyage())
	table.closed.connect(_close)
	table.course_kept.connect(func(_id): _closes_in_s = READS_THE_ANSWER_S)
	_host.layer.add_child(table)

func _close() -> void:
	table.close()
	if _closes_in_s != INF:
		_closes_in_s = INF
		_host.say("The course to %s waits at the helm." % _voyage().destinations[_voyage().planned]["name"])

func step(dt: float) -> void:
	if not busy() or _closes_in_s == INF:
		return
	_closes_in_s -= dt
	if _closes_in_s <= 0.0:
		_close()
