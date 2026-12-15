extends Node
## #116 lab prototype: the staged build's main scene. Mounts the packs the requested perspective needs, then opens the walk scene,
## which routes to EVA Operations or the helm exactly as the production build does.

func _ready() -> void:
	var label := Label.new()
	label.text = "Loading the ship…"
	label.position = Vector2(32, 32)
	add_child(label)
	var perspective := WfWebPage.requested()
	if perspective == "":
		perspective = "interior"
	var t0 := Time.get_ticks_usec()
	await WfPacks.ensure(perspective)
	print("WF_PACKS boot " + JSON.stringify({"perspective": perspective, "ms": roundi((Time.get_ticks_usec() - t0) / 1000.0)}))
	get_tree().change_scene_to_file.call_deferred("res://scenes/excursion.tscn")
