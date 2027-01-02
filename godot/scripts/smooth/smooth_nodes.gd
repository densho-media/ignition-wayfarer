class_name WfSmoothNodes
extends RefCounted
## Nodes whose place only a physics step sets, drawn between their last two steps in the frame of their parent (docs/SMOOTH_PICTURE.md).

class Follower extends RefCounted:
	var node: Node3D
	var parent: Node
	var pose := WfSmoothPose.new()
	var shown: Transform3D

var _followers := {}                 # instance id -> Follower

func take(nodes: Array, step_s: float) -> void:
	var still_there := {}
	for node: Node3D in nodes:
		var id := node.get_instance_id()
		var follower: Follower = _followers.get(id)
		if follower == null:
			follower = Follower.new()
			follower.node = node
		if follower.parent != node.get_parent():
			follower.parent = node.get_parent()
			follower.pose.jump()
			follower.shown = node.transform
		var rested := follower.pose.taken_in_step >= 0 and node.transform == follower.shown
		follower.pose.take(follower.pose.now if rested else node.transform, step_s)
		still_there[id] = follower
	_followers = still_there

func draw() -> void:
	for follower: Follower in _followers.values():
		if not is_instance_valid(follower.node) or follower.node.get_parent() != follower.parent:
			continue
		var live := follower.node.transform
		var place := follower.pose.drawn(follower.pose.now if live == follower.shown else live)
		if place != live:
			follower.node.transform = place
		follower.shown = follower.node.transform
