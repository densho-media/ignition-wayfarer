class_name WfKeptViews
extends RefCounted
## The walk, the spacewalk and the helm stay whole once opened and share one instance of the ship: a change of view takes the old scene out
## of the tree and puts the other one back where it was. A scene takes up again in
## resume() what the others changed meanwhile, and puts to rest in park() what it left on the ship.

const INDOOR_SHADOW_PX := 256
const OUTDOOR_SHADOW_PX := 4096

var ship: Node3D = null
var parked := {}
var just_left := ""
var log: Array = []
var _home: Node
var _dressed := false
var _held: Array = []

func _init(home: Node) -> void:
	_home = home
	shadow_map(INDOOR_SHADOW_PX)

static func shadow_map(px: int) -> void:
	if WfTrial.on("small-shadow"):
		RenderingServer.directional_shadow_atlas_set_size(px, true)

func ship_for(scene: Node, source: PackedScene) -> Node3D:
	if not WfTrial.on(WfTrial.KEPT_VIEWS):
		_dressed = false
		var own: Node3D = source.instantiate()
		scene.add_child(own)
		return own
	if ship == null:
		ship = source.instantiate()
		_home.add_child(ship)
	return ship

func dress(it: Node3D, manifest: Dictionary) -> void:
	if _dressed:
		return
	_dressed = WfTrial.on(WfTrial.KEPT_VIEWS)
	WfProductionLayer.apply(it, manifest)
	WfFractalShield.apply(it, manifest.get("look", {}).get("exterior", {}).get("grammar", {}).get("fractal_shield", {}))
	WfShipSkin.apply(it, manifest)

## Puts `to` on the screen in place of the current scene, which is kept under the name `from`, or closed with its ship for `another_visit`.
func change(from: String, to: String, path: String, another_visit := false) -> void:
	var tree := _home.get_tree()
	var old := tree.current_scene
	var began := Time.get_ticks_usec()
	WfViewCarry.leave(tree.root.get_camera_3d())
	var stays := not another_visit and WfTrial.on(WfTrial.KEPT_VIEWS) and WfMemoryLimit.has_room_for(from)
	if WfTrial.on(WfTrial.KEPT_VIEWS) and not another_visit and old.has_method("park"):
		old.park()
	tree.root.remove_child(old)
	if stays:
		_hold_the_signals_of(old)
		parked[from] = old
	else:
		old.free()
	if another_visit:
		_close_the_ship()
	just_left = from
	var opened := Time.get_ticks_usec()
	var fresh := not parked.has(to)
	var scene: Node = load(path).instantiate() if fresh else parked[to]
	parked.erase(to)
	tree.root.add_child(scene)
	tree.current_scene = scene
	if not fresh:
		_give_back_the_signals_of(scene)
		WfSession.ship_reused()
		scene.resume()
	_place_for_the_first_picture(scene)
	if fresh and WfTrial.on("held-picture") and scene.is_node_ready() and not _through_the_airlock(scene):
		WfHeldPicture.hold_over(scene)
	log.append({"to": to, "fresh": fresh, "park_ms": snappedf((opened - began) / 1000.0, 0.1), "open_ms": snappedf((Time.get_ticks_usec() - opened) / 1000.0, 0.1)})
	log = log.slice(-12)

## The change comes after this frame's processing: without this the first picture is drawn from wherever the new camera was made.
func _place_for_the_first_picture(scene: Node) -> void:
	scene._process(0.0)

static func _through_the_airlock(scene: Node) -> bool:
	return scene is WfEvaOps and scene.airlock.inside() or scene is WfExcursion and WfSession.walk.get("on", "") == WfAirlockVisit.LINE_ID \
		and WfSession.walk.get("suited", not WfSuitRoomPlan.on())

func held_for(ms: int) -> void:
	log[-1]["held_ms"] = ms

func let_go(name: String) -> void:
	if not parked.has(name):
		return
	var scene: Node = parked[name]
	parked.erase(name)
	_held = _held.filter(func(h): return h["scene"] != scene)
	scene.free()
	if name == "interior":
		for part in hung_on_the_ship():
			part.free()

func _close_the_ship() -> void:
	if ship != null:
		ship.free()
	ship = null
	_dressed = false

func let_all_go() -> void:
	for name in parked.keys():
		let_go(name)

func _signals() -> Array[Signal]:
	return [WfSession.keeping, WfSession.engine_waits, _home.get_tree().root.size_changed]

func _hold_the_signals_of(scene: Node) -> void:
	for heard in _signals():
		for c in heard.get_connections():
			var listener = c["callable"].get_object()
			if listener is Node and (listener == scene or scene.is_ancestor_of(listener)):
				heard.disconnect(c["callable"])
				_held.append({"scene": scene, "signal": heard, "listener": c["callable"]})

func _give_back_the_signals_of(scene: Node) -> void:
	var resized := _home.get_tree().root.size_changed
	for h in _held.filter(func(x): return x["scene"] == scene):
		(h["signal"] as Signal).connect(h["listener"])
		if h["signal"] == resized:
			(h["listener"] as Callable).call_deferred()
	_held = _held.filter(func(x): return x["scene"] != scene)

## What a view hung on the shared ship (people, signs, lamps, the station's boom), without the ship's own parts and their pivots.
func hung_on_the_ship() -> Array[Node3D]:
	var found: Array[Node3D] = []
	if ship != null:
		_find_hung(ship, found)
	return found

func _find_hung(node: Node, found: Array[Node3D]) -> void:
	for child in node.get_children():
		var of_the_ship := str(child.name).begins_with("WF_") or not child.find_children("WF_*", "", true, false).is_empty()
		if child.owner == null and child is Node3D and not of_the_ship:
			found.append(child)
		else:
			_find_hung(child, found)
