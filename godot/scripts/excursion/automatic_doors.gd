class_name WfAutomaticDoors
extends RefCounted
## The ring's doors open for a visitor who walks up to them and shut behind (docs/LOCOMOTION.md "Doors"). What the visitor's own hand does with a
## door holds: one opened by hand stays open, one shut by hand stays shut until they have left it. Display only, PROTOTYPE values.

const OPENS_FROM_M := 2.4
const OPEN_BEFORE_ARRIVAL_S := WfExcursion.CLOSURE_S + 0.4
const WALKS_FROM_M_S := 0.2
const HEADS_FOR_IT_COS := 0.7
const CREW_NEAR_M := 2.4
const DOORWAY_CLEAR_M := 0.9

var _host: WfExcursion
var _opened := {}
var _shut_by_hand := {}

func _init(host: WfExcursion) -> void:
	_host = host

func worked_by_hand(id: String) -> void:
	_opened.erase(id)
	if _host.circ_doors[id]["target"] < 1.0:
		_shut_by_hand[id] = true
	else:
		_shut_by_hand.erase(id)

func step() -> void:
	for id in _host.circ_doors:
		var door: Dictionary = _host.circ_doors[id]
		if door["collider"] == null:
			continue
		var on_this_deck: bool = _host.move == "WALK" and door["ring"] == WfFrames.ring_index(_host.walk_zone)
		var to_door := _along_the_deck(door) if on_this_deck else Vector3.INF
		if to_door.length() > OPENS_FROM_M:
			_shut_by_hand.erase(id)
		if _host.learning.holds_shut(id) != "":
			if to_door.length() > DOORWAY_CLEAR_M:
				door["target"] = 0.0
			continue
		if on_this_deck and not _shut_by_hand.has(id) and _walks_up_to(to_door):
			_open(id, door)
		elif _opened.has(id) and to_door.length() > OPENS_FROM_M and not _crew_near(door):
			_opened.erase(id)
			door["target"] = 0.0

func _open(id: String, door: Dictionary) -> void:
	if door["target"] < 1.0:
		door["target"] = 1.0
		_opened[id] = true

func _along_the_deck(door: Dictionary) -> Vector3:
	var to_door := (door["collider"] as Node3D).global_position - _host.actor.global_position
	var up := _host.actor.up_now
	return to_door - up * to_door.dot(up)

func _walks_up_to(to_door: Vector3) -> bool:
	var pace_m_s := _host.actor.linear_velocity.length()
	return pace_m_s > WALKS_FROM_M_S and to_door.length() < maxf(OPENS_FROM_M, pace_m_s * OPEN_BEFORE_ARRIVAL_S) \
		and _host.actor.linear_velocity.dot(to_door) > HEADS_FOR_IT_COS * pace_m_s * to_door.length()

func _crew_near(door: Dictionary) -> bool:
	if _host.mentor == null:
		return false
	var at := (door["collider"] as Node3D).global_position
	return _host.mentor.people().any(func(person: WfDeckPerson): return person.ring == door["ring"] and person.apart_m(at) < CREW_NEAR_M)
