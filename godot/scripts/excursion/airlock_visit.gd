class_name WfAirlockVisit
extends Node3D
## The walk's side of the EVA airlock (package `passage`): from the forward end of the trunk through the inner hatch into the chamber, and
## the suit that leads on into the spacewalk's airlock (WfAirlockPassage). The hatch is one pressure cycle with that side.

const LINE_ID := "AIRLOCK"
const REACH_S := 1.2
const BODY_HEIGHT_M := 1.0
const INTO_THE_PORT_M := 0.3
const UPRIGHT_IN_THE_PORT_M := 0.6
const DRAWN_WITHIN_M := 9.0

var host: WfExcursion
var spec: Dictionary
var cycle: WfAirlockCycle
var chamber: WfAirlockChamber = null
var suiting := false
var suit_view: WfSuitView = null

static func package() -> Dictionary:
	return WfEvaPkg.load_package().get("passage", {})

static func of(host_: WfExcursion) -> WfAirlockVisit:
	return WfSuitRoomVisit.new(host_, package()) if WfSuitRoomPlan.on() else WfAirlockVisit.new(host_, package())

static func add_line(host_: WfExcursion, passage: Dictionary, dt: float) -> void:
	var board: WfLine = host_.lines["BOARD"]
	var on_the_axis := range(board.p.size()).filter(func(i): return board.up[i].x < -0.999 and Vector2(board.p[i].y, board.p[i].z).length() < 1e-3)
	var from_s := float(board.s[on_the_axis[0]])
	var node: Array = board.at(from_s)
	var aft: Vector3 = node[1]
	var out := WfEvaPkg.v(WfEvaPkg.load_package()["ship"]["route"]["rail_up"]).normalized()
	board.marks[LINE_ID] = from_s
	if WfSuitRoomPlan.on():
		host_.lines[LINE_ID] = WfSuitRoomPlan.trunk_way(node[0], dt)
		return
	var port := Vector3.RIGHT * float(passage["x"])
	var way := WfLine.new()
	way.id = LINE_ID
	go_on(way, node[0], aft, "trunk")
	go_on(way, port, aft, "trunk")
	go_on(way, port + out * INTO_THE_PORT_M, (aft + out).normalized(), "turn")
	go_on(way, port + out * UPRIGHT_IN_THE_PORT_M, out, "hatch")
	way.marks["hatch"] = way.length()
	go_on(way, port + out * float(passage["suit_up_r_m"]), out, "room")
	way.finish(dt)
	host_.lines[LINE_ID] = way

static func go_on(way: WfLine, at: Vector3, head: Vector3, phase: String) -> void:
	var travel := 0.0
	if not way.p.is_empty():
		var half := BODY_HEIGHT_M * 0.5
		for end in [-half, 0.0, half]:
			travel = maxf(travel, (at + head * end).distance_to(way.p[-1] + way.up[-1] * end))
		travel += way.length()
	way.add(at, head, phase, travel)

func _init(p_host: WfExcursion, passage: Dictionary) -> void:
	host = p_host
	spec = passage
	name = "AirlockVisit"
	cycle = WfAirlockCycle.new(spec)

func _physics_process(dt: float) -> void:
	cycle.step(dt)
	if suiting and not on_the_way():
		suiting = false

func _process(_dt: float) -> void:
	if chamber == null and host.actor != null and host.actor.global_position.distance_to(Vector3.RIGHT * float(spec["x"])) < DRAWN_WITHIN_M:
		draw_the_chamber()

func draw_the_chamber() -> void:
	if chamber != null:
		return
	chamber = WfAirlockChamber.beside_the_trunk(spec, cycle, WfEvaPkg.v(WfEvaPkg.load_package()["ship"]["route"]["rail_up"]).normalized())
	add_child(chamber)
	chamber.take_the_place_of_the_fitting(host.ship, host.manifest, false)

## The walk opens in the chamber: back from the spacewalk, or where the visitor left it. Returns the place on the line it opens at.
func arrive(at_s: float) -> float:
	draw_the_chamber()
	cycle.open_inner()
	return at_s

## What the visitor has to press or read over the whole screen here.
func page() -> WfTrainingConsole:
	return null

func leads_to_the_trunk() -> bool:
	return true

func on_the_way() -> bool:
	return host.move == "LINE" and host.line.id == LINE_ID

func inside() -> bool:
	return on_the_way() and host.ls > float(host.line.marks["hatch"])

func place() -> String:
	return "EVA airlock" if inside() else "trunk"

func on_the_rail_to_it() -> String:
	return "To the inner hatch of the EVA airlock."

func at_the_suit() -> bool:
	return on_the_way() and host.ls > host.line.length() - 0.02

func hatch_open() -> bool:
	return cycle.inner >= 1.0 and cycle.inner_goal == WfAirlockCycle.OPEN

func in_reach() -> bool:
	return host.move == "LINE" and host.line.id == "BOARD" and host.branch_to < 0.0 and host.ctl.mode == "COAST" and not host.ctl.busy() \
		and absf(host.lv) < 1e-6 and not host._training() and absf(host.ls - float(host.line.marks[LINE_ID])) < REACH_S

func use() -> String:
	if suit_view != null:
		suit_view.use()
		return "suit view"
	match use_label():
		"Use · into the airlock":
			cycle.open_inner()
			host.branch_line = LINE_ID
			host.branch_to = float(host.line.marks[LINE_ID])
			return "branch AIRLOCK"
		"Use · suit up":
			return _suit_up()
	return ""

func use_label() -> String:
	if in_reach():
		return "Use · into the airlock"
	return _into_the_suit() if at_the_suit() and not suiting else ""

func ops() -> String:
	if suit_view != null:
		suit_view.ops()
		return "suit view"
	if ops_label() == "":
		return ""
	take_the_suit_apart(use)
	return "take the suit apart"

func take_the_suit_apart(climb_in: Callable) -> void:
	suit_view = WfSuitView.open_over(host.layer, climb_in)
	suit_view.closed.connect(func(): suit_view = null)

func ops_label() -> String:
	var engineer_asks := host.mentor != null and host.mentor.ops_label() != ""
	return "Ops · take the suit apart" if use_label() == _into_the_suit() and not engineer_asks and not host._training() else ""

func _into_the_suit() -> String:
	return "Use · suit up"

func _suit_up() -> String:
	if WfSession.eva_hold() != "":
		host.say(WfSession.eva_hold())
		return "held inside"
	suiting = true
	WfInspection.mark("suit")
	if WfInspection.active():
		WfInspection.set_flag("egress", true)
	cycle.shut_inner()
	WfSession.airlock = {"outside": {"cycle": cycle.record()}}
	WfSession.switch("exterior")
	return "suit up"

func leave_for_the_trunk() -> void:
	cycle.shut_inner()

func step_text() -> String:
	if suiting:
		return "The suit is sealed and checked. The inner hatch shuts."
	if at_the_suit():
		return "The EVA airlock. Press %s to suit up%s, hold %s to float back into the trunk." % [host.key("exc.use"), _look_first(), host.key("player.move_back")]
	if not hatch_open():
		return "The inner hatch of the airlock is opening."
	return "Hold %s: float through the inner hatch into the airlock." % host.key("player.move_forward")

func _look_first() -> String:
	return ", %s to take the suit apart" % host.key("exc.ops") if ops_label() != "" and not WfInput.uses_touch_labels() else ""
