extends SceneTree
## Starts WfRingVoyageCheck once the session is there: a script named on the command line cannot name what uses an autoload.
##   godot --headless --path godot --script res://scripts/flight/check_ring_voyage.gd -- --with-living-rings

func _init() -> void:
	process_frame.connect(func(): load("res://scripts/flight/ring_voyage_check.gd").new().run(self), CONNECT_ONE_SHOT)
