class_name WfThing
extends RefCounted
## One thing a visitor can come closer to and use, look at or talk to. The walk (WfThingsAboard) and the spacewalk (WfThingsOutside) list them; the
## marks on the screen (WfThingMarks) and any map read the same list.

const SHIP := "SHIP"

var id := ""
var title := ""
var invites := ""                       # what coming closer is for, two or three words: "try it", "talk"
var icon := "dot"
var kind := ""                          # machine, lesson, room, person, way, console, stop, station
var zone := SHIP                        # RING_A, RING_B or SHIP
var place := Vector3.ZERO               # aboard: with the ring at its index pose, the frame the walking body lives in; outside: in the ship
var seen_from_m := 14.0
var follows: Callable                   # where it is now, for whoever walks about
var shown_if: Callable
var tried_if: Callable                  # who else knows that it was tried; without one the visit's own note counts

static func make(id_: String, kind_: String, title_: String, invites_: String, icon_: String, zone_: String, place_: Vector3) -> WfThing:
	var thing := WfThing.new()
	thing.id = id_
	thing.kind = kind_
	thing.title = title_
	thing.invites = invites_
	thing.icon = icon_
	thing.zone = zone_
	thing.place = place_
	return thing

func here() -> Vector3:
	return follows.call() if follows.is_valid() else place

func is_there() -> bool:
	return not shown_if.is_valid() or shown_if.call()

func words() -> String:
	return "%s · %s" % [title, invites]
