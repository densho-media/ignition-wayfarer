class_name WfSmoothSpacewalk
extends RefCounted
## The spacewalk's picture between two physics steps (docs/SMOOTH_PICTURE.md): what is seen of a body hangs on a node of its own below the
## body, so the solid stays where the physics has it.

class Seen extends RefCounted:
	var body: Node3D
	var picture: Node3D
	var pose := WfSmoothPose.new()

	func draw() -> void:
		var live := body.global_transform
		var place := pose.drawn(live)
		if place != live:
			picture.transform = live.affine_inverse() * place
		else:
			put_back()

	func put_back() -> void:
		if picture.transform != Transform3D.IDENTITY:
			picture.transform = Transform3D.IDENTITY

var _ops
var _seen := {}                      # body instance id -> Seen
var _nodes := WfSmoothNodes.new()
var _rail := WfSmoothPose.new()

func _init(ops) -> void:
	_ops = ops

## The node below `body` that carries its picture.
func picture_of(body: Node3D) -> Node3D:
	var id := body.get_instance_id()
	if not _seen.has(id):
		var node := Node3D.new()
		node.name = "Picture"
		body.add_child(node)
		_show_with(body, node)
	return (_seen[id] as Seen).picture

func _show_with(body: Node3D, node: Node3D) -> void:
	var seen := Seen.new()
	seen.body = body
	seen.picture = node
	_seen[body.get_instance_id()] = seen

## Something set the body to another place: shown there at once.
func jumped(body: Node3D) -> void:
	var seen: Seen = _seen.get(body.get_instance_id())
	if seen != null:
		seen.pose.jump()
		seen.put_back()

func put_back() -> void:
	for seen: Seen in _seen.values():
		if is_instance_valid(seen.picture):
			seen.put_back()

func take(step_s: float) -> void:
	_watch_the_cartridges()
	for seen: Seen in _seen.values():
		seen.pose.take(seen.body.global_transform, step_s)
	_nodes.take(_carried(), step_s)
	if _ops.rail.on():
		_rail.take(_rail_now(), step_s)

func draw() -> void:
	for seen: Seen in _seen.values():
		if is_instance_valid(seen.picture) and is_instance_valid(seen.body):
			seen.draw()
	_nodes.draw()

func suit_frame() -> Transform3D:
	return picture_of(_ops.suit).global_transform * Transform3D(Basis.IDENTITY, -_ops.body_offset())

func drone_frame() -> Transform3D:
	return picture_of(_ops.drone).global_transform * Transform3D(Basis.IDENTITY, -_ops.drone_com)

func rail_basis() -> Basis:
	return _rail.drawn(_rail_now()).basis

func _rail_now() -> Transform3D:
	return Transform3D(_ops.rail.basis(), _ops.rail.rail_point())

func _watch_the_cartridges() -> void:
	for id in _seen.keys():
		var seen: Seen = _seen[id]
		if not is_instance_valid(seen.body) or not is_instance_valid(seen.picture) or seen.picture.get_parent() != seen.body:
			_seen.erase(id)
	for cartridge: WfCartridge in _ops.cartridges:
		if cartridge.where == WfCartridge.Where.FREE and cartridge.body != null and not _seen.has(cartridge.body.get_instance_id()):
			_show_with(cartridge.body, cartridge.node)

func _carried() -> Array:
	var nodes := [_ops.transport.model]
	for cartridge: WfCartridge in _ops.cartridges:
		if cartridge.where in [WfCartridge.Where.HELD, WfCartridge.Where.SEATED]:
			nodes.append(cartridge.node)
	return nodes
