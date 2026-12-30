extends WfMachine
## The gym of ring A: the ring is the track. Run with its spin and you weigh more, against it less; on the belt nothing changes. The visitor can do
## it on their own feet too, with their weight in view (WfGymReadout).

enum Runs {STANDS, WITH, AGAINST, BELT}

const LEVER_ORDER := {Runs.STANDS: Runs.WITH, Runs.WITH: Runs.AGAINST, Runs.AGAINST: Runs.BELT, Runs.BELT: Runs.STANDS}
const LEVER_NAMES := {Runs.STANDS: "Run with the spin", Runs.WITH: "Turn round", Runs.AGAINST: "Step on the belt", Runs.BELT: "Stop"}
const SAID := {
	Runs.STANDS: "The deck turns under you. Standing, you weigh half of what you weigh on Earth.",
	Runs.WITH: "With the spin you go round faster. You get heavy.",
	Runs.AGAINST: "Against the spin you go round slower. You get light.",
	Runs.BELT: "On the belt you stay in one place. Your weight stays too."}
const RING_INDEX := 0

var _host: WfExcursion                  # not the points themselves: they hold this machine, and two that hold each other are never freed
var _layer: Node
var _does := Runs.STANDS
var _readout: WfGymReadout = null

func _init() -> void:
	name = "Gym"
	icon = "runner"
	bay = "Prod_RA75_GYM_Run_Board"
	stands_in = "Ring_1_Circ_Light_1_12"

func settle_in(points: WfMachinePoints) -> void:
	_host = points.host
	_layer = points.panel.get_parent()

func pace_h_s() -> float:
	return SHIP_TIME_H_S

func throw_the_lever() -> void:
	_does = LEVER_ORDER[_does]

func let_go() -> void:
	_does = Runs.STANDS

func said() -> String:
	return SAID[_does]

func lever_name() -> String:
	return LEVER_NAMES[_does]

func lever_icon() -> String:
	return {Runs.STANDS: "runner", Runs.WITH: "return", Runs.AGAINST: "tie", Runs.BELT: "pause"}[_does]

func more_to_touch(leave: Callable) -> Array:
	return [[WfMenuPlace.make("Run it yourself", "boots"), _run_yourself.bind(leave)]]

func _run_yourself(leave: Callable) -> void:
	leave.call()
	if _readout == null:
		_readout = WfGymReadout.new(_host, self)
		_layer.add_child(_readout)
	_readout.begin()

func readout() -> WfGymReadout:
	return _readout

func deck_radius_m() -> float:
	return float(_host.dyn["rings"][RING_INDEX]["floor_radius_m"])

func deck_speed_m_s() -> float:
	return absf(float(WfFrames.ring(_host.dyn, RING_INDEX)["omega_rad_s"])) * deck_radius_m()

func run_speed_m_s() -> float:
	return _host.loco.num("run_speed_m_s", 2.4) if _host.loco != null else 2.4

## What a body weighs on the deck, as a share of its weight on Earth, while it goes this fast with the spin.
func weight_g(spinward_m_s: float) -> float:
	return WfFrames.spin_gravity_g(_host.dyn, RING_INDEX, deck_radius_m(), spinward_m_s)

func touch_picture() -> WfMenuPicture:
	var sense: float = {Runs.WITH: 1.0, Runs.AGAINST: -1.0}.get(_does, 0.0)
	return WfGymPicture.new(self, sense, _does != Runs.STANDS, _does == Runs.BELT)

func opened_picture(already_out: bool) -> WfMachineOpened:
	return WfBodyOpened.new(self, already_out, [Vector2(0.30, 0.80), Vector2(0.52, 0.52), Vector2(0.76, 0.40), Vector2(0.42, 0.30)],
		func(on: CanvasItem, within: Rect2, now_s: float): WfGymRunner.draw(on, Vector2(within.get_center().x, within.end.y), within.size.y * 0.94, 1.0, now_s, WfMenuLook.INK), 0.6)

func opened_says() -> String:
	return "Half the weight is not enough for bones and hearts. Press a part to see what it adds."

func parts() -> Array:
	return [
		WfMachinePart.make("The ring itself", "lap", "Here your run changes your weight. A belt cannot do that.", WfMenuLook.CHOSEN, WfGymReasons.ring_run),
		WfMachinePart.make("Belt and straps", "tie", "Straps hold you down, so you can run when the ring stands still.", WfMenuLook.AIR, WfGymReasons.belt),
		WfMachinePart.make("Flywheel", "again", "It pulls back as hard as you pull, with weight or without.", WfMachineLook.GOOD, WfGymReasons.flywheel),
		WfMachinePart.make("Latches", "tether", "When the engine pushes or the spin stops, nothing flies about.", WfMachineLook.VAPOUR, WfGymReasons.latches),
	]

func check_in_the_room(check: WfMachinesCheck, points: WfMachinePoints, _index: int) -> void:
	_run_yourself(points.close)
	var host := points.host as WfExcursion
	for sense in [1.0, -1.0]:
		host.run_override = true
		await check._until(func():
			host.walk_override = _readout.way_round() * sense
			return absf(_readout.ran.get(sense, weight_g(0.0)) - weight_g(sense * run_speed_m_s())) < 0.03)
		await check.player.shot("gym_run_%s" % ("with" if sense > 0.0 else "against"), host.actor.global_position + _readout.way_round() * sense * 3.0 + host.ref_basis().y * host.EYE_UP)
	host.run_override = false
	host.walk_override = Vector3.ZERO
	check._expect(_readout.knows_both(), "running does not change the visitor's weight: %s" % _readout.ran)
	check.notes["ran_g"] = _readout.ran.values().map(func(weight): return snappedf(weight, 0.01))
