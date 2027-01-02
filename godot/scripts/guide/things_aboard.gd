class_name WfThingsAboard
extends WfThings
## The things of the rings and the trunk, gathered from what the walk already offers: machines, rooms, learning points, the Atlas, the places of the
## living rooms, the suits and the chart table, the crew, the ladder, and from the trunk the helm room and the suit
## room (the rings' openings carry their own names). A training shows its own consoles instead.

const WALL_BEFORE_IT_M := 1.8            # a machine stands in its bay, behind the lane the body walks in
const WALL_BEFORE_A_LADDER_M := 0.6
const SAME_SPOT_M := 2.0
const TRUNK_SEEN_FROM_M := 40.0
const LIVING := {
	"soup": ["Soup station", "pour the soup", "pot"], "table": ["Long table", "turn it", "again"],
	"shower": ["Shower", "turn it on", "shower"], "washer": ["Washers", "start them", "again"]}
const CONSOLES := {"bay": ["ECLSS bay", "fan"], "console": ["Ops console", "plug"], "hygiene": ["Hygiene store", "shower"]}

var host: WfExcursion
var _crew_is_listed := false

func _init(of: WfExcursion) -> void:
	host = of
	_gather_the_learning_and_machines()
	if host.equipment != null:
		_gather_the_consoles()
	if WfExcursion.training_requested():
		return
	_gather_the_living_rooms()
	_gather_the_places_that_lead_on()
	_gather_the_ways()

func _gather_the_learning_and_machines() -> void:
	var points := host.learning
	for i in points.all_count():
		var kind := points.kind_of(i)
		var thing := add(WfThing.make(points.id_of(i), kind, points.title(i), {"lesson": "learn", "machine": "try it", "room": "look closer"}[kind],
			points.icon_of(i), points.ring_of(i), points.centre(i)))
		_points[thing.id] = i
	for lesson in all.filter(func(q: WfThing): return q.kind == "lesson"):
		for machine in all.filter(func(q: WfThing): return q.kind != "lesson" and q.zone == lesson.zone and q.place.distance_to(lesson.place) < SAME_SPOT_M):
			lesson.shown_if = func(): return was_tried(machine)

var _points := {}                       # thing id -> its number among the walk's points (WfLearning and its heirs)

func _gather_the_consoles() -> void:
	for id in host.equipment.points:
		var named: Array = CONSOLES.get(id, [str(id).capitalize(), "machines"])
		add(WfThing.make("console_%s" % id, "console", named[0], "check it", named[1], str(host.equipment.points[id]["ring"]), host.equipment.centre(id)))

func _gather_the_living_rooms() -> void:
	if host.living_rooms == null:
		return
	for ring in 2:
		var rooms := host.living_rooms.of_ring(ring)
		var places := rooms.places()
		for what in places:
			add(WfThing.make("%s_%s" % ["ring_" + "ab"[ring], what], "living", LIVING[what][0], LIVING[what][1], LIVING[what][2], "RING_" + "AB"[ring], places[what]))

func _gather_the_places_that_lead_on() -> void:
	if host.ring_places == null:
		return
	var suits := host.ring_places.exit_room
	if suits != null:
		var thing := add(WfThing.make("ring_suits", "place", "Space suits", "climb in", "outside", "RING_A", Vector3.ZERO))
		thing.follows = suits.place_of_the_suits
		thing.shown_if = func(): return not suits.suits.is_empty()
	var chart := host.ring_places.navigation
	if chart != null:
		add(WfThing.make("chart_table", "place", "Chart table", "choose a course", "course", "RING_B", chart.place_in_reach()))

func _gather_the_crew() -> void:
	var crew := host.mentor.crew
	_crew_is_listed = true
	for m in crew.members:
		var thing := add(WfThing.make("crew_%s" % m.id, "person", m.role.capitalize(), "talk", "voice", "RING_" + "AB"[m.ring], Vector3.ZERO))
		thing.follows = crew.face.bind(m)
		thing.shown_if = func(): return m.in_sight and m.body.figure != null

func _gather_the_ways() -> void:
	for ring in 2:
		add(WfThing.make("ladder_%s" % "ab"[ring], "way", "Ladder", "climb to the trunk", "ladder", "RING_" + "AB"[ring], host.lines["ACCESS_" + "AB"[ring]].p[-1]))
	_from_the_trunk("helm_room", "Helm room", "fly the ship", "helm", host.lines[WfHelmVisit.LINE_ID].p[0])
	if host.airlock_visit != null:
		_from_the_trunk("suit_room", "Suit room" if host.airlock_visit is WfSuitRoomVisit else "Airlock", "go outside", "outside", host.lines[WfAirlockVisit.LINE_ID].p[0])
	if host.refuge_store != null:
		_from_the_trunk("refuge", "Refuge", "go in", "place", host.lines["REFUGE"].p[0])
		_from_the_trunk("store", "Storeroom", "go in", "place", host.lines["STORE"].p[0])

func _from_the_trunk(id: String, title: String, invites: String, icon: String, at: Vector3) -> void:
	add(WfThing.make(id, "way", title, invites, icon, WfThing.SHIP, at)).seen_from_m = TRUNK_SEEN_FROM_M

# What the marks ask ------------------------------------------------------------------------------------------------------------------------------

func _zone() -> String:
	if host.move == "WALK":
		return host.walk_zone
	return WfThing.SHIP if host.move == "LINE" and host.line.id == "BOARD" else ""

func around() -> Array[WfThing]:
	if not _crew_is_listed and host.mentor != null and host.mentor.crew != null:
		_gather_the_crew()
	var zone := _zone()
	return super().filter(func(thing: WfThing): return thing.zone == zone)

func from_m(thing: WfThing) -> float:
	return host.actor.global_position.distance_to(thing.here())

func place_in_the_picture(thing: WfThing) -> Vector3:
	if thing.zone == WfThing.SHIP:
		return thing.here()
	return WfDeckWay.world_place({"p": thing.here(), "frame": host.frames[host.ring_ids[WfFrames.ring_index(thing.zone)]]})

func is_hidden(thing: WfThing) -> bool:
	var to := thing.here()
	var ray := PhysicsRayQueryParameters3D.create(host.actor.global_position + host.actor.up_now * WfExcursion.EYE_UP, to, WfExcursion.LAYER, [host.actor.get_rid()])
	var hit := host.get_world_3d().direct_space_state.intersect_ray(ray)
	return not hit.is_empty() and (hit["position"] as Vector3).distance_to(to) > (WALL_BEFORE_A_LADDER_M if thing.kind == "way" else WALL_BEFORE_IT_M)

func at_hand() -> WfThing:
	if host.move != "WALK":
		return _the_way_at_hand()
	if host.equipment != null:
		var console := host.equipment.point_in_reach(host.actor.global_position, host.walk_zone)
		if console != "":
			return by_id("console_%s" % console)
	var target := host._walk_target()
	var point := host._learning_in_reach()
	if point >= 0 and (target == "" or host.learning.open == point):
		var id = _points.find_key(point)
		return by_id(id) if id != null else null
	match target:
		WfLivingRooms.WALK_TARGET:
			return nearest_to(host.living_rooms.place_in_reach(), ["living"])
		WfRingPlaces.WALK_TARGET:
			return nearest_to(host.ring_places.place_in_reach(), ["place"])
		"mentor":
			return nearest_to(host.mentor.use_place(), ["person"])
		"ladder":
			return by_id("ladder_%s" % "ab"[host.ring_index()])
	return null

func _the_way_at_hand() -> WfThing:
	if host.move != "LINE" or host.line.id != "BOARD":
		return null
	if host.helm_visit.in_reach():
		return by_id("helm_room")
	if host.airlock_visit != null and host.airlock_visit.in_reach():
		return by_id("suit_room")
	if host.refuge_store != null and host.refuge_store.port_in_reach() != "":
		return by_id(host.refuge_store.port_in_reach().to_lower())
	return null

func rests() -> bool:
	return host._page() != null or host.ending.showing or host._held_by_a_place() or host._in_the_suit_room() or host.ctl.busy() \
		or host.ship_map != null and host.ship_map.visible or host._tour_sight() != null and host._tour_sight().is_open() \
		or host.set_view != null and host.set_view.active or host.mentor != null and host.mentor.has_the_word() \
		or host.tour != null and not host.tour.guide_on or host.worker != null and not host.worker.guide_on

func only_at_hand() -> bool:
	return host._reads_a_prompt()
