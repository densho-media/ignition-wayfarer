class_name WfGymReadout
extends Control
## The visitor's own weight while they run round the ring: now, the most with the spin and the least against it. It leaves by itself once both
## are known, or when the visitor is off the ring or idle. Display only; it reads the body's speed, never sets it.

const RUNS_FROM_M_S := 1.6
const STEADY_S := 0.5
const STAYS_S := 7.0
const WAITS_AT_MOST_S := 90.0
const WIDE_PX := 330.0
const TALL_PX := 84.0
const TOP_PX := 64.0

var host: WfExcursion
var gym: WfMachine
var now_g := 0.0
var ran := {}                           # sense (1, -1) -> weight
var _steady := {}
var _left_s := 0.0

func _init(of: WfExcursion, machine: WfMachine) -> void:
	host = of
	gym = machine
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false

func begin() -> void:
	ran = {}
	_steady = {1.0: 0.0, -1.0: 0.0}
	_left_s = WAITS_AT_MOST_S
	visible = true

func knows_both() -> bool:
	return ran.size() == 2

func _process(dt: float) -> void:
	if not visible:
		return
	_left_s -= dt
	if _left_s <= 0.0 or host.move != "WALK" or host.walk_zone != gym.ring:
		visible = false
		return
	var own := _spinward_m_s()
	now_g = gym.weight_g(own)
	for sense in _steady:
		_steady[sense] = _steady[sense] + dt if own * sense > RUNS_FROM_M_S else 0.0
		if _steady[sense] > STEADY_S:
			if not knows_both():
				_left_s = WAITS_AT_MOST_S if ran.size() + (0 if ran.has(sense) else 1) < 2 else STAYS_S
			ran[sense] = maxf(now_g * sense, ran.get(sense, now_g) * sense) * sense
	size = Vector2(minf(WIDE_PX, get_viewport_rect().size.x - 24.0), TALL_PX)
	position = Vector2((get_viewport_rect().size.x - size.x) * 0.5, TOP_PX)
	queue_redraw()

func _spinward_m_s() -> float:
	return host.actor.linear_velocity.dot(way_round())

## Along the deck in the sense in which the ring turns.
func way_round() -> Vector3:
	var at := host.actor.global_position
	return Vector3.RIGHT.cross(Vector3(0.0, at.y, at.z)).normalized() * signf(float(host.frames[host.ring_ids[0]]["rate"]))

func _draw() -> void:
	draw_style_box(WfMenuLook.box(Color(WfMenuLook.SPACE, 0.86), WfMenuLook.EDGE, 12, 1), Rect2(Vector2.ZERO, size))
	WfMenuLook.write(self, "%.2f g" % now_g, Vector2(66, 32), 26, WfMenuLook.INK, 0)
	_tell(1.0, "with the spin", WfMenuLook.CHOSEN, 0.55)
	_tell(-1.0, "against it", WfMenuLook.AIR, 0.84)
	WfMenuLook.write(self, _asks(), Vector2(size.x * 0.5, TALL_PX - 15), WfMenuLook.NAME_PX, WfMenuLook.INK, 0)

func _tell(sense: float, way: String, ink: Color, across: float) -> void:
	WfMenuLook.write(self, "%.2f g" % ran[sense] if ran.has(sense) else "?", Vector2(size.x * across, 22), 19, ink, 0)
	WfMenuLook.write(self, way, Vector2(size.x * across, 42), WfMenuLook.NOTE_PX, WfMenuLook.QUIET, 0)

func _asks() -> String:
	if knows_both():
		return "Same legs, same speed. The ring did that."
	return "Run along the corridor." if ran.is_empty() else "Now turn round and run back."
