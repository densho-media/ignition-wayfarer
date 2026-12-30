class_name WfPowerPicture
extends WfMenuPicture
## The ship's power as its two lines: what feeds them (the plant, the battery through a converter each), the tie between them and every load as a
## switch on the line that carries it. Lit is live, grey is dead, red has failed.

const BUSES := ["A", "B"]
const TIE := "tie"
const RESET := "reset."                 # RESET + bus: the breaker of a tripped line
const SOURCE_PX := 19.0
const CONVERTER_PX := 15.0
const FEED_WIDE_PX := 252.0             # lying: what stands before the first load
const FEED_TALL_PX := 176.0             # upright
const LOAD_TALL_PX := 58.0
const LINE_WIDE_PX := 4.0

var power := {}                         # "fusion", "battery_kwh", "tie", "bus": {A: {"live", "tripped", "converter_ok", "needs_kw"}, B}
var _line := {}                         # bus -> [from, to] of its line
var _source := {}                       # "plant", "battery", converter of a bus -> middle
var _tie := [Vector2.ZERO, Vector2.ZERO]

func _init(now: Dictionary) -> void:
	power = now

func arrange(places: Array, within: Rect2) -> void:
	area = within
	upright = within.size.y > within.size.x
	if upright:
		_stand_upright(places)
	else:
		_lie(places)
	for place in places:
		if place.spot == TIE:
			var middle: Vector2 = (_tie[0] + _tie[1]) * 0.5
			if upright:
				var wide := minf(place.wide_needed(), area.size.x * 0.5)
				place.lay(Rect2(middle.x - WfMenuPlace.DISC_TARGET_PX * 0.5, middle.y - WfMenuPlace.DISC_TARGET_PX * 0.5, wide, WfMenuPlace.DISC_TARGET_PX))
			else:
				var left := middle.x - WfMenuPlace.DISC_TARGET_PX * 0.5
				place.lay(Rect2(left, middle.y - WfMenuPlace.DISC_TARGET_PX * 0.5, minf(place.wide_needed(), area.position.x + FEED_WIDE_PX - left), WfMenuPlace.DISC_TARGET_PX))
		elif place.spot.begins_with(RESET):
			place.lay_disc((_line[place.spot.trim_prefix(RESET)] as Array)[0])

func _loads(places: Array, bus: String) -> Array:
	return places.filter(func(place): return place.spot == bus)

func _lie(places: Array) -> void:
	var tall := minf(area.size.y, 380.0)
	var top := area.position.y + (area.size.y - tall) * 0.5
	var y := {"A": top + WfMenuPlace.DISC_TARGET_PX * 0.5, "B": top + tall * 0.62}
	var left := area.position.x
	_source = {"plant": Vector2(left + 34.0, y["A"] + 6.0), "battery": Vector2(left + 34.0, y["B"] + 6.0)}
	var wide := (area.size.x - FEED_WIDE_PX) / maxi(_loads(places, "A").size(), 1)
	for bus in BUSES:
		_source[bus] = Vector2(left + 112.0, y[bus])
		_line[bus] = [Vector2(left + 160.0, y[bus]), Vector2(area.end.x - wide * 0.5, y[bus])]
		var own := _loads(places, bus)
		for i in own.size():
			own[i].lay(Rect2(left + FEED_WIDE_PX + i * wide, y[bus] - WfMenuPlace.DISC_TARGET_PX * 0.5, wide, tall * 0.38 + 6.0), false)
	_tie = [Vector2(left + 182.0, y["A"]), Vector2(left + 182.0, y["B"])]

func _stand_upright(places: Array) -> void:
	var half := area.size.x * 0.5
	var top := area.position.y
	_source = {"plant": Vector2(area.position.x + half * 0.5, top + 24.0), "battery": Vector2(area.position.x + half * 1.5, top + 24.0)}
	var most := maxi(_loads(places, "A").size(), _loads(places, "B").size())
	var tall := minf((area.size.y - FEED_TALL_PX) / maxi(most, 1), LOAD_TALL_PX)
	for i in BUSES.size():
		var bus: String = BUSES[i]
		var x := area.position.x + i * half + WfMenuPlace.DISC_TARGET_PX * 0.5
		_source[bus] = Vector2(x, top + 88.0)
		_line[bus] = [Vector2(x, top + 122.0), Vector2(x, top + FEED_TALL_PX + (most - 0.5) * tall)]
		var own := _loads(places, bus)
		for j in own.size():
			own[j].lay(Rect2(area.position.x + i * half, top + FEED_TALL_PX + j * tall, half - 4.0, tall))
	_tie = [Vector2(_source["A"].x, top + 146.0), Vector2(_source["B"].x, top + 146.0)]

func _ink(is_live: bool) -> Color:
	return WfMenuLook.CHOSEN if is_live else WfMenuLook.LINE

func draw(on: CanvasItem) -> void:
	var seconds := Time.get_ticks_msec() * 0.001
	for bus in BUSES:
		var now: Dictionary = power["bus"][bus]
		var start: Vector2 = _line[bus][0]
		WfMenuLook.flow(on, _wire(_source["battery"], _source[bus]), WfMenuLook.CHOSEN, now["converter_ok"] and not power["fusion"], seconds)
		WfMenuLook.flow(on, PackedVector2Array([_source[bus], start]), WfMenuLook.CHOSEN, now["converter_ok"] and not power["fusion"], seconds)
		WfMenuLook.flow(on, _wire(_source["plant"], start), WfMenuLook.CHOSEN, power["fusion"], seconds)
	WfMenuLook.flow(on, PackedVector2Array(_tie), WfMenuLook.CHOSEN, power["tie"], seconds)
	for bus in BUSES:
		_draw_line(on, bus, power["bus"][bus])
	_disc(on, _source["plant"], SOURCE_PX, "atom", "Fusion plant", "on" if power["fusion"] else "off", WfMenuLook.CHOSEN if power["fusion"] else WfMenuLook.SHUT)
	_disc(on, _source["battery"], SOURCE_PX, "battery", "Battery", "%.0f kWh" % power["battery_kwh"], WfMenuLook.INK)
	for bus in BUSES:
		var ok: bool = power["bus"][bus]["converter_ok"]
		_disc(on, _source[bus], CONVERTER_PX, "converter", "", "", WfMenuLook.QUIET if ok else WfMenuLook.WARNING)

func _wire(from: Vector2, to: Vector2) -> PackedVector2Array:
	var bend := Vector2(0, (to.y - from.y) * 0.5) if upright else Vector2((to.x - from.x) * 0.5, 0)
	var way := PackedVector2Array()
	for i in 15:
		way.append(from.bezier_interpolate(from + bend, to - bend, to, i / 14.0))
	return way

func _draw_line(on: CanvasItem, bus: String, now: Dictionary) -> void:
	on.draw_line(_line[bus][0], _line[bus][1], _ink(now["live"]), LINE_WIDE_PX, true)
	var said := "Line %s  %s" % [bus, "tripped" if now["tripped"] else "%.0f kW" % now["needs_kw"] if now["live"] else "dead"]
	var ink := WfMenuLook.WARNING if now["tripped"] or not now["live"] else WfMenuLook.QUIET
	var at: Vector2 = _line[bus][0]
	if upright:
		on.draw_string(ThemeDB.fallback_font, at + Vector2(26.0, -28.0), said, HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, ink)
	else:
		on.draw_string(ThemeDB.fallback_font, at + Vector2(-66.0, 34.0), said, HORIZONTAL_ALIGNMENT_LEFT, -1, WfMenuLook.NOTE_PX, ink)

func _disc(on: CanvasItem, at: Vector2, px: float, icon: String, name: String, state: String, ink: Color) -> void:
	on.draw_circle(at, px, WfMenuLook.RAISED, true, -1.0, true)
	on.draw_arc(at, px, 0.0, TAU, 40, ink, 1.8, true)
	WfMenuIcons.put(on, icon, at, px * 1.25, ink)
	var under := at + Vector2(0, px + 10.0)
	if name != "":
		WfMenuLook.write(on, name, under, WfMenuLook.NOTE_PX, WfMenuLook.INK)
		under.y += 15.0
	if state != "":
		WfMenuLook.write(on, state, under, WfMenuLook.NOTE_PX, ink if ink != WfMenuLook.INK else WfMenuLook.QUIET)
