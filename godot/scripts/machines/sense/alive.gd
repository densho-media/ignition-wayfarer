class_name WfSenseAlive
extends Node
## Lets a room move something of its own while nobody presses anything.

var _moves: Callable

func _init(moves: Callable) -> void:
	_moves = moves

func _process(dt: float) -> void:
	var walk := (get_parent() as WfSenseStage).host
	if is_instance_valid(walk) and walk.is_inside_tree():
		_moves.call(dt)
