class_name WfSenseAlive
extends Node
## Lets a room move something of its own while nobody presses anything.

var _moves: Callable

func _init(moves: Callable) -> void:
	_moves = moves

func _process(dt: float) -> void:
	if is_instance_valid((get_parent() as WfSenseStage).host):
		_moves.call(dt)
