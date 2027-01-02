class_name WfShipPlaces
extends RefCounted
## Every place of the ship a visitor can pick on the map, inside and outside, with where it lies (WfShipPlan) and from how near its name is
## worth reading. The ids are those of the tours and of the ring's bays.

enum Named {ALWAYS, INSIDE_VIEW, CLOSE_UP}

const LADDER := {0: "LADDER_A", 1: "LADDER_B"}
const SAME_PLACE := {"DECK_B": "LADDER_B", "BACK_A": "LADDER_A", "LAP_A": "LADDER_A", "LAP_B": "LADDER_B"}
const TUBE_MIDDLE := Vector3(1.0, 0.5, 0.5)
const OUTSIDE_NEARBY_M := 60.0
const OUTSIDE_SEEN_FROM_M := 170.0
const INSIDE_SEEN_WITHIN_M := 230.0
const BAYS_SEEN_WITHIN_M := 80.0
const BAY_STANDS_ABOVE_THE_FLOOR_M := 0.9

static var _all: Array = []

static func all() -> Array:
	if _all.is_empty():
		_all = _rooms_of_the_rings() + _along_the_trunk() + _outside()
	return _all

static func by_id(id: String) -> Dictionary:
	var wanted: String = SAME_PLACE.get(id, id)
	for place in all():
		if place["id"] == wanted:
			return place
	return {}

static func is_outside(place: Dictionary) -> bool:
	return place.get("zone", "") == WfShipPlan.OUTSIDE

static func title_in_full(place: Dictionary) -> String:
	return "%s, ring %s" % [place["title"], "AB"[place["ring"]]] if place["ring"] >= 0 and not "ing " in str(place["title"]) else str(place["title"])

static func _place(id: String, title: String, short: String, zone: String, p: Vector3, named: Named) -> Dictionary:
	return {"id": id, "title": title, "short": short, "zone": zone, "ring": WfShipPlan.ring_of(zone), "p": p, "named": named}

static func _rooms_of_the_rings() -> Array:
	var plan := WfShipPlan.of_the_ship()
	var out := []
	for k in 2:
		var circuit := plan.circuit(k)
		var zone := "RING_" + "AB"[k]
		for sector in range(1, WfRooms.SECTORS + 1):
			var middle := WfDeckWay.room_middle(plan, k, sector)
			if middle != Vector3.INF:
				var id := "%s%d" % ["AB"[k], sector]
				out.append(_place("SECTOR_" + id, WfRooms.name_of(circuit, id), WfRooms.short_name_of(circuit, id), zone, middle, Named.INSIDE_VIEW))
		var foot := WfDeckWay.ladder_foot(plan, k)
		out.append(_place(LADDER[k], "Ladder of ring %s" % "AB"[k], "Ladder", zone, foot, Named.CLOSE_UP))
		out.append(_place("TUBE_" + "AB"[k], "Ring %s's crew tube" % "AB"[k], "Crew tube", "ACCESS_" + "AB"[k], foot * TUBE_MIDDLE, Named.CLOSE_UP))
		out.append_array(_bays(circuit, zone))
	return out

static func _bays(circuit: Dictionary, zone: String) -> Array:
	var named := {}
	for bay in circuit["bays"]:
		if bay.get("state", "") == "open" and bay.has("t_rad") and not named.has(bay["map_name"]):
			var angle := (float(bay["t_rad"][0]) + float(bay["t_rad"][1])) * 0.5 + float(circuit["phase_rad"])
			var r := float(circuit["floor_radius_m"]) - BAY_STANDS_ABOVE_THE_FLOOR_M
			var across: Array = bay["u_m"]
			var at := Vector3(float(circuit["centre_x_m"]) + (float(across[0]) + float(across[1])) * 0.5, r * sin(angle), -r * cos(angle))
			named[bay["map_name"]] = _place("BAY_" + str(bay["id"]), str(bay["map_name"]), str(bay["map_name"]), zone, at, Named.CLOSE_UP)
	return named.values()

static func _along_the_trunk() -> Array:
	var plan := WfShipPlan.of_the_ship()
	var out := [_place("TRUNK", "The trunk", "Trunk", WfShipPlan.TRUNK, Vector3(plan.access_way(0)[0].x, 0, 0), Named.CLOSE_UP)]
	if not plan.side_way(WfShipPlan.HELM).is_empty():
		out.append(_place(WfShipPlan.HELM, "Helm room", "Helm", WfShipPlan.HELM, plan.side_way(WfShipPlan.HELM)[-1], Named.INSIDE_VIEW))
	if not plan.side_way(WfShipPlan.SUITS).is_empty():
		var with_the_suits := WfSuitRoomPlan.on()
		out.append(_place("SUITS", "Suit room" if with_the_suits else "EVA airlock", "Suits" if with_the_suits else "Airlock", WfShipPlan.SUITS, plan.suit_room, Named.INSIDE_VIEW))
	if not plan.side_way(WfShipPlan.REFUGE).is_empty():
		out.append(_place(WfShipPlan.REFUGE, "Storm refuge", "Refuge", WfShipPlan.REFUGE, plan.side_way(WfShipPlan.REFUGE)[-1], Named.INSIDE_VIEW))
	return out

static func _outside() -> Array:
	return (WfEvaPkg.load_package().get("tour", {}).get("stops", []) as Array).map(func(stop):
		var place := _place(stop["id"], stop["title"], stop["title"], WfShipPlan.OUTSIDE, WfEvaPkg.v(stop["p"]), Named.ALWAYS)
		place["look"] = WfEvaPkg.v(stop["look"])
		place["caption"] = stop["caption"]
		return place)
