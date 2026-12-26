extends SceneTree
func _initialize() -> void:
	_begin.call_deferred()
func _begin() -> void:
	await process_frame
	root.size = Vector2i(844, 390)
	change_scene_to_file("res://scenes/excursion.tscn")
	root.add_child(load(get_script().resource_path.get_base_dir().path_join("passage_film_node.gd")).new())
