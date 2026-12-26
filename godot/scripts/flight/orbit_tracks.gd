class_name WfOrbitTracks
extends RefCounted
## The catalogue's bodies as smooth tracks a flight can be integrated through (#202): each body about its centre is read from WfSolarCatalogue
## at fixed moments and joined by cubic Hermite pieces, so the pull on the ship and the picture come from one Solar System. The pieces depend
## only on the date, never on who asks or in which order.

const PIECES_PER_TURN := 400.0
const LONGEST_PIECE_S := 15.0 * 86400.0
const VELOCITY_HALF_SPAN_S := 1800.0
const DAY_S := 86400.0
const PIECES_KEPT := 96

var catalogue: WfSolarCatalogue
var epoch_jd := 0.0
var _piece_s := {}
var _chains := {}
var _pieces := {}                     # id -> {index: [x0 y0 z0 vx0 vy0 vz0 x1 ... vz1]}

func setup(from: WfSolarCatalogue, epoch: float) -> WfOrbitTracks:
	catalogue = from
	epoch_jd = epoch
	return self

func jd(t_s: float) -> float:
	return epoch_jd + t_s / DAY_S

## Heliocentric ecliptic J2000 [x y z vx vy vz] (m, m/s).
func state(id: String, t_s: float) -> PackedFloat64Array:
	var total := PackedFloat64Array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
	for link in chain(id):
		var part := about_centre(link, t_s)
		for i in 6:
			total[i] += part[i]
	return total

## The body and the centres it goes round, the Sun left out.
func chain(id: String) -> Array:
	if not _chains.has(id):
		var links := []
		var next = id
		while next != null and next != "SUN":
			links.append(next)
			next = catalogue.bodies[next]["centre"]
		_chains[id] = links
	return _chains[id]

func about_centre(id: String, t_s: float) -> PackedFloat64Array:
	var span := piece_s(id)
	var index := floori(t_s / span)
	var p := piece(id, index)
	var u := t_s / span - index
	var w := u * u * (3.0 - 2.0 * u)
	var h10 := u * (1.0 - u) * (1.0 - u) * span
	var h11 := u * u * (u - 1.0) * span
	var d01 := 6.0 * u * (1.0 - u) / span
	var d10 := (1.0 - u) * (1.0 - 3.0 * u)
	var d11 := u * (3.0 * u - 2.0)
	return PackedFloat64Array([
		p[0] + w * (p[6] - p[0]) + h10 * p[3] + h11 * p[9], p[1] + w * (p[7] - p[1]) + h10 * p[4] + h11 * p[10],
		p[2] + w * (p[8] - p[2]) + h10 * p[5] + h11 * p[11],
		d01 * (p[6] - p[0]) + d10 * p[3] + d11 * p[9], d01 * (p[7] - p[1]) + d10 * p[4] + d11 * p[10], d01 * (p[8] - p[2]) + d10 * p[5] + d11 * p[11]])

func piece_s(id: String) -> float:
	if not _piece_s.has(id):
		var body: Dictionary = catalogue.bodies[id]
		_piece_s[id] = piece_s(body["reflex"]["of"]) if body.has("reflex") else minf(LONGEST_PIECE_S, _turn_s(body) / PIECES_PER_TURN)
	return _piece_s[id]

static func _turn_s(body: Dictionary) -> float:
	var orbit: Dictionary = body["orbit"]
	var rate: Array = orbit["mean_longitude_deg"] if orbit["form"] == "ELLIPSE" else orbit["longitude_deg"]["polynomial"]
	return 360.0 / absf(float(rate[1])) * WfSolarCatalogue.DAYS_PER_CENTURY * DAY_S

func piece(id: String, index: int) -> PackedFloat64Array:
	var held: Dictionary = _pieces.get_or_add(id, {})
	if not held.has(index):
		if held.size() >= PIECES_KEPT:
			held.clear()
		var from: PackedFloat64Array = held[index - 1].slice(6) if held.has(index - 1) else _knot(id, index * piece_s(id))
		var to: PackedFloat64Array = held[index + 1].slice(0, 6) if held.has(index + 1) else _knot(id, (index + 1) * piece_s(id))
		held[index] = from + to
	return held[index]

func _knot(id: String, t_s: float) -> PackedFloat64Array:
	var here := catalogue.about_centre(id, jd(t_s))
	var before := catalogue.about_centre(id, jd(t_s - VELOCITY_HALF_SPAN_S))
	var after := catalogue.about_centre(id, jd(t_s + VELOCITY_HALF_SPAN_S))
	for i in 3:
		here.append((after[i] - before[i]) / (2.0 * VELOCITY_HALF_SPAN_S))
	return here
