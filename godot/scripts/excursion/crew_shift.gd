class_name WfCrewShift
extends RefCounted
## Where one crew member is on their round (wf_crew_routines.json), worked out from their own time alone: duty after duty, and the way between
## two duties at walking pace. Asking for any moment costs the same, so nobody has to be simulated while out of sight, and stopping the
## time is all an interruption takes: afterwards the round goes on from the same place.

class Moment:
	var duty := 0                          # the duty being done, or the one just left
	var walking := false
	var into_s := 0.0
	var left_s := 0.0
	var deck := Vector2.ZERO               # x along the ship, metres round the floor (WfDeckPerson)
	var ahead := Vector2.ZERO              # the way being walked, in the same coordinates
	var round_left_m := 0.0                # still to walk round the ring, signed

var duties: Array = []
var ways: Array[PackedVector2Array] = []   # from each duty's stand to the next one's
var way_lengths_m := PackedFloat64Array()
var pace_m_s := 1.0
var starts_s := 0.0
var round_s := 0.0

func _init(person: Dictionary, walks_m_s: float, on: WfDeckPerson) -> void:
	duties = person["duties"]
	pace_m_s = walks_m_s
	starts_s = float(person["starts_s"])
	for duty in duties:
		var way := PackedVector2Array()
		for floor_place in duty["then_walks_m"]:
			var at := on.on_deck(WfLine.g(floor_place))
			if not way.is_empty():
				at.y = way[-1].y + on.round_the_ring(way[-1].y, at.y)
			way.append(at)
		ways.append(way)
		var length_m := 0.0
		for i in way.size() - 1:
			length_m += way[i].distance_to(way[i + 1])
		way_lengths_m.append(length_m)
		round_s += float(duty["lasts_s"]) + length_m / pace_m_s

func after(duty: int) -> int:
	return (duty + 1) % duties.size()

func moment_at(own_s: float) -> Moment:
	var m := Moment.new()
	var t := fposmod(own_s + starts_s, round_s)
	for i in duties.size():
		var lasts_s := float(duties[i]["lasts_s"])
		m.duty = i
		if t < lasts_s:
			m.into_s = t
			m.left_s = lasts_s - t
			m.deck = ways[i][0]
			return m
		t -= lasts_s
		var walk_s := way_lengths_m[i] / pace_m_s
		if t < walk_s or i == duties.size() - 1:
			m.walking = true
			m.into_s = t
			m.left_s = maxf(walk_s - t, 0.0)
			_place_on_the_way(m, ways[i], t * pace_m_s)
			return m
		t -= walk_s
	return m

func _place_on_the_way(m: Moment, way: PackedVector2Array, gone_m: float) -> void:
	for i in way.size() - 1:
		var part := way[i + 1] - way[i]
		m.ahead = part.normalized()
		m.deck = way[i] + m.ahead * minf(gone_m, part.length())
		if gone_m < part.length():
			break
		gone_m -= part.length()
	m.round_left_m = way[-1].y - m.deck.y
