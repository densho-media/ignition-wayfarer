class_name WfMenuMap
extends Control
## A drawn menu: a picture (WfMenuPicture) and the places on it, joined by lines. The places are its children, in the order of the keys.

var picture := WfMenuPicture.new()
var backdrop := Control.new()           # behind the lines: the lit worlds of a picture

func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE

func show_picture(drawn: WfMenuPicture) -> void:
	for child in backdrop.get_children():
		child.queue_free()
	picture = drawn
	picture.attach(backdrop)

func places() -> Array:
	return get_children().filter(func(child): return not child.is_queued_for_deletion())

func _draw() -> void:
	picture.draw(self)
