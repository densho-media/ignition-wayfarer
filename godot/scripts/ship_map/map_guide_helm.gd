class_name WfHelmMapGuide
extends WfMapGuide

## The way starts in the helm room, whatever place in the ship the visitor walked last.
func go(place: Dictionary) -> void:
	super(place)
	WfSession.walk["on"] = WfHelmVisit.LINE_ID
	WfSession.walk.erase(WfRingExitRoom.CAME_IN)
	host.go("interior")

func map_action() -> String:
	return "helm.ship_map"

func heading() -> WfHeading:
	return host.heading()
