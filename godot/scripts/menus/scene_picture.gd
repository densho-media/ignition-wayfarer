class_name WfScenePicture
extends WfMenuPicture
## A drawing to look at beside a text (the ring or the two rings), with nothing on it to press.

const EDGE_PX := 26.0

var scene                               # WfRingScene or WfShipScene

func _init(shown) -> void:
	scene = shown

func arrange(_places: Array, within: Rect2) -> void:
	area = within
	scene.fit(within, EDGE_PX)

func draw(on: CanvasItem) -> void:
	scene.draw(on)
