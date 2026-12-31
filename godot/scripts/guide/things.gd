class_name WfThings
extends RefCounted
## What a visitor can do something with in one view of the ship. A view says what there is, where it stands in the picture, what is hidden behind a
## wall and which thing the Use button works now; what was tried is kept for the visit.

const KEPT_AS := "tried"

var all: Array[WfThing] = []

func add(thing: WfThing) -> WfThing:
	all.append(thing)
	return thing

func by_id(id: String) -> WfThing:
	for thing in all:
		if thing.id == id:
			return thing
	return null

func nearest_to(at: Vector3, kinds: Array) -> WfThing:
	var best: WfThing = null
	for thing in all:
		if thing.kind in kinds and (best == null or thing.here().distance_squared_to(at) < best.here().distance_squared_to(at)):
			best = thing
	return best

static func was_tried(thing: WfThing) -> bool:
	return thing.tried_if.call() if thing.tried_if.is_valid() else (WfSession.habitat.get(KEPT_AS, {}) as Dictionary).has(thing.id)

## A way on is never used up, so it keeps its full mark.
static func note_tried(thing: WfThing) -> void:
	if thing != null and thing.kind != "way":
		WfSession.habitat.get_or_add(KEPT_AS, {})[thing.id] = true

## Those of the zone the visitor is in.
func around() -> Array[WfThing]:
	return all.filter(func(thing: WfThing): return thing.is_there())

func from_m(_thing: WfThing) -> float:
	return INF

func place_in_the_picture(thing: WfThing) -> Vector3:
	return thing.here()

func is_hidden(_thing: WfThing) -> bool:
	return false

func at_hand() -> WfThing:
	return null

## The visitor reads, talks or looks at a map: no marks at all.
func rests() -> bool:
	return false

## Only the thing at hand keeps its mark.
func only_at_hand() -> bool:
	return false
