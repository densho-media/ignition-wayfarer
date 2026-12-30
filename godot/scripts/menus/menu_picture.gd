class_name WfMenuPicture
extends RefCounted
## What a drawn menu shows behind its places (WfMenuPlace): where each stands and which part of the drawing its line leads to. This plain one
## has no drawing and sets the places in rows; the others draw a ship, a way, a screen or lines.

const WIDEST_PLACE_PX := 290.0
const PLACE_GAP_PX := 12.0
const ROW_GAP_PX := 6.0

var area := Rect2()
var upright := false

## Adds what the drawing needs beside plain lines (lit worlds, a part to press) behind the map it is shown on.
func attach(_backdrop: Control) -> void:
	pass

func arrange(places: Array, within: Rect2) -> void:
	area = within
	rows(places, within)

func draw(_on: CanvasItem) -> void:
	pass

## Rows from the top, each place as wide as its words need; returns how tall they are.
static func rows(places: Array, within: Rect2) -> float:
	var x := within.position.x
	var y := within.position.y
	var tall := 0.0
	for place in places:
		var wide := minf(minf(place.wide_needed(), WIDEST_PLACE_PX), within.size.x)
		if x + wide > within.end.x and x > within.position.x:
			x = within.position.x
			y += tall + ROW_GAP_PX
			tall = 0.0
		place.lay(Rect2(x, y, wide, place.tall_for(wide)))
		tall = maxf(tall, place.size.y)
		x += wide + PLACE_GAP_PX
	return y + tall - within.position.y

## Widths that fit a room together: what each needs, the widest ones cut first.
static func fitting(needed: Array, room: float) -> Array:
	var at_most := WIDEST_PLACE_PX
	while needed.reduce(func(sum, wide): return sum + minf(wide, at_most), 0.0) > room and at_most > 60.0:
		at_most -= 2.0
	return needed.map(func(wide): return minf(wide, at_most))
