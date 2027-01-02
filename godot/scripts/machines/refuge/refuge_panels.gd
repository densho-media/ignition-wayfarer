class_name WfRefugePanels
extends RefCounted
## The refuge's four machines and their one panel. The walk does not call it yet (#459 puts it into the room); `bay` names where each machine stands.
## The model is loaded when the first panel opens.

const MACHINES := [
	preload("res://scripts/machines/refuge/refuge_water_wall.gd"),
	preload("res://scripts/machines/refuge/refuge_air_unit.gd"),
	preload("res://scripts/machines/refuge/refuge_power.gd"),
	preload("res://scripts/machines/refuge/refuge_storm_watch.gd")]

var machines: Array = MACHINES.map(func(kind): return kind.new())
var sheet: WfRefugeSheet
var _stay: WfRefugeStay = null

func _init(layer: CanvasLayer, rings: WfLiveRing) -> void:
	sheet = WfRefugeSheet.new(rings)
	sheet.stand_over(layer)
	sheet.left.connect(close)

func load_once() -> bool:
	if _stay == null:
		_stay = WfRefugeStay.load_package()
	if _stay == null:
		return false
	for machine: WfRefugeMachine in machines:
		if machine.stay == null:
			machine.stay = _stay
			if not machine.prepare():
				machine.stay = null
				return false
	return true

func open(index: int) -> bool:
	if not load_once():
		push_error("REFUGE: a model does not reproduce its reference")
		return false
	close()
	sheet.open_at(machines[index])
	return true

func close() -> void:
	if sheet.machine != null:
		sheet.machine.let_go()
		sheet.machine = null
	sheet.close()
