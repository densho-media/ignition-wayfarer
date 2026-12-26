class_name WfKeptViewsCheck
extends WfSharedShipCheck
## #317 headless check (-- --check-kept-views): lists of visible parts that are missing, damaged or made for another ship leave the whole
## ship drawn, a zoomed view and a place to watch a departure from draw everything, and the views that stay loaded are as many as the
## memory allows (--visits-died=N, --without-kept-views). Impatient presses during a change of view end in the view asked for first.
## Lives on the tree root. Prints one WF_GODOT_KEPT_VIEWS line and quits.

const EVERY_VIEW := ["interior", "exterior", "helm"]

func _run() -> void:
	await _opened("interior")
	await _lists()
	await _rooms_for_views()
	await _impatience()
	_end()

func _lists() -> void:
	var good := WfSeenParts.load_spec()
	await _draws("the lists of this ship", good, true)
	await _draws("no lists", {}, false)
	await _draws("lists of another ship", good.merged({"model_key": "another ship"}, true), false)
	await _draws("lists of another format", good.merged({"format": 99}, true), false)
	await _draws("damaged lists", good.merged({"bits": Marshalls.raw_to_base64(PackedByteArray([1]).compress(FileAccess.COMPRESSION_DEFLATE))}, true), false)
	await _draws("the lists of this ship again", good, true)

func _draws(what: String, spec: Dictionary, leaves_some_out: bool) -> void:
	var seen: WfSeenShip = WfSession.seen
	seen.look_again()
	seen.open(spec)
	seen.parts.attach(get_tree().current_scene.ship, WfSession.manifest())
	await _ticks(5)
	_expect_left_out(what, leaves_some_out)

func _expect_left_out(what: String, some: bool) -> void:
	var record: Dictionary = WfSession.seen.record()
	notes[what] = record["left_out"]
	if (int(record["left_out"]) > 0) != some:
		fail("%s: %d parts left out (%s)" % [what, record["left_out"], record["why_everything"]])

func _rooms_for_views() -> void:
	await _go("exterior")
	_expect_left_out("the spacewalk", false)
	await _go("helm")
	_expect_left_out("the helm", true)
	var helm = get_tree().current_scene
	helm.watch.go_to("drone")
	await _ticks(5)
	_expect_left_out("a departure from the drone", false)
	helm.watch.go_to(WfDepartureWatch.FOLLOW)
	helm.cam.fov = 7.0
	await _ticks(5)
	_expect_left_out("a telescope", false)
	helm.cam.fov = WfDepartureWatch.FOLLOW_FOV_DEG
	await _go("interior")
	var kept: Array = WfSession.views.parked.keys()
	kept.sort()
	notes["kept"] = kept
	if kept != _views_with_room():
		fail("beside the walk stay %s, there is room for %s" % [kept, _views_with_room()])

func _views_with_room() -> Array:
	if not WfTrial.on(WfTrial.KEPT_VIEWS):
		return []
	return ["exterior", "helm"] if WfMemoryLimit.visits_died() == 0 else ["helm"]

func _impatience() -> void:
	for asked in ["helm", "exterior", "interior", "exterior", "helm", "interior"]:
		for pressed in [asked] + EVERY_VIEW:
			WfSession.switch(pressed)
		await _opened(asked)
		if get_tree().root.find_children("*", "WfHeldPicture", false, false).size() > 0:
			fail("the last picture still lies over the %s" % asked)

func _end() -> void:
	print("WF_GODOT_KEPT_VIEWS " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if fails.is_empty() else 1)
