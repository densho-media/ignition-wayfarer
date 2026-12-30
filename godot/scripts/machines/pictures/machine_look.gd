class_name WfMachineLook
## Small drawings the machine panels share: people and how they feel, a fan, molecules and drops. Every one of them stands still for visitors
## who asked for less motion.

const FAN_TURNS_S := 0.8
const BLADES := 3
const TANK_FOOT_PX := 6.0
const RAY_STEPS := 24
const RAY_WAVE_PX := 3.0
const PILL_TALL_PX := 22.0
const PILL_PAD_PX := 10.0
const PILL_GAP_PX := 8.0
const CARBON := Color("8b95a3")
const OXYGEN := Color("ff8a78")
const HYDROGEN := Color("e6edf5")
const WATER := Color("6f9df0")
const VAPOUR := Color("c79bf2")
const USED_WATER := Color("a9925f")
const SLIME := Color("86a84f")
const WET_WASTE := Color("b27a4a")
const PRESSED := Color("c9b48c")
const GOOD := Color(0.6, 1.0, 0.85)

static var _calm := WfWebPage.reduced_motion()

static func is_calm() -> bool:
	return _calm

static func seconds() -> float:
	return 0.0 if _calm else Time.get_ticks_msec() * 0.001

static func ink_of(dial: Dictionary) -> Color:
	if dial.is_empty():
		return WfMenuLook.AIR
	var now := float(dial["now"])
	var good_to := float(dial["good_to"])
	if now <= good_to:
		return WfMenuLook.AIR.lerp(WfMenuLook.CHOSEN, 0.85 * clampf(now / good_to, 0.0, 1.0) ** 2)
	return WfMenuLook.CHOSEN.lerp(WfMenuLook.WARNING, clampf((now - good_to) / (float(dial["bad_from"]) - good_to), 0.0, 1.0))

## 0 well, 1 unwell.
static func unwell(dial: Dictionary) -> float:
	return clampf((float(dial["now"]) - float(dial["good_to"])) / (float(dial["bad_from"]) - float(dial["good_to"])), 0.0, 1.0) if not dial.is_empty() else 0.0

## Other dials in a row, each only its number in its colour.
static func pills(on: CanvasItem, dials: Array, middle: Vector2) -> void:
	var wide := dials.map(func(reads): return WfMenuLook.size_of(reads["says"], WfMenuLook.NOTE_PX).x + PILL_PAD_PX * 2.0)
	var left: float = middle.x - (wide.reduce(func(sum, one): return sum + one, 0.0) + PILL_GAP_PX * (dials.size() - 1)) * 0.5
	for i in dials.size():
		var ink := ink_of(dials[i])
		var pill := Rect2(left, middle.y - PILL_TALL_PX * 0.5, wide[i], PILL_TALL_PX)
		on.draw_style_box(WfMenuLook.box(WfMenuLook.SPACE, ink, 11, 1), pill)
		WfMenuLook.write(on, dials[i]["says"], pill.get_center(), WfMenuLook.NOTE_PX, ink, 0)
		left += wide[i] + PILL_GAP_PX

static func fan(on: CanvasItem, middle: Vector2, radius: float, turned_s: float, ink: Color) -> void:
	on.draw_circle(middle, radius, WfMenuLook.SPACE, true, -1.0, true)
	on.draw_arc(middle, radius, 0.0, TAU, 64, ink, maxf(radius * 0.05, 1.6), true)
	for i in BLADES:
		var turn := TAU * (turned_s * FAN_TURNS_S + float(i) / BLADES)
		var blade := PackedVector2Array([middle])
		for j in 13:
			var along := j / 12.0
			blade.append(middle + Vector2.from_angle(turn + along * 1.25) * radius * (0.40 + 0.46 * sin(PI * minf(along * 1.25, 1.0) * 0.5)))
		on.draw_colored_polygon(blade, Color(ink, 0.85))
	on.draw_circle(middle, radius * 0.16, WfMenuLook.RAISED, true, -1.0, true)
	on.draw_arc(middle, radius * 0.16, 0.0, TAU, 24, ink, 1.6, true)

## Head and shoulders; the mouth and the colour tell how the person feels, 0 well to 1 unwell.
static func person(on: CanvasItem, head: Vector2, head_px: float, feels: float) -> void:
	var ink := GOOD.lerp(WfMenuLook.CHOSEN, minf(feels * 2.0, 1.0)).lerp(WfMenuLook.WARNING, maxf(feels * 2.0 - 1.0, 0.0))
	var line := maxf(head_px * 0.12, 1.5)
	var droops := Vector2(head_px * 0.22, head_px * 0.16) * feels
	var shoulders := PackedVector2Array()
	for i in 17:
		shoulders.append(head + Vector2(-cos(PI * i / 16.0) * head_px * 1.55, head_px * 2.75 - sin(PI * i / 16.0) * head_px * 1.35))
	on.draw_colored_polygon(shoulders, Color(ink, 0.22))
	on.draw_polyline(shoulders, ink, line, true)
	var face := head + droops
	on.draw_circle(face, head_px, WfMenuLook.SPACE, true, -1.0, true)
	on.draw_arc(face, head_px, 0.0, TAU, 40, ink, line, true)
	for side in [-1.0, 1.0]:
		var eye := face + Vector2(side * head_px * 0.36, -head_px * 0.16)
		if feels > 0.75:
			on.draw_line(eye + Vector2(-0.15, -0.12) * head_px, eye + Vector2(0.15, 0.12) * head_px, ink, line * 0.8, true)
			on.draw_line(eye + Vector2(-0.15, 0.12) * head_px, eye + Vector2(0.15, -0.12) * head_px, ink, line * 0.8, true)
		else:
			on.draw_circle(eye, head_px * 0.10, ink, true, -1.0, true)
	var mouth := PackedVector2Array()
	for i in 9:
		var across := i / 4.0 - 1.0
		mouth.append(face + Vector2(across * head_px * 0.42, head_px * (0.42 + lerpf(0.20, -0.22, feels) * (1.0 - across * across))))
	on.draw_polyline(mouth, ink, line, true)

static func mouth_of(head: Vector2, head_px: float) -> Vector2:
	return head + Vector2(0, head_px * 0.45)

static func _atom(on: CanvasItem, at: Vector2, px: float, ink: Color, letter: String) -> void:
	on.draw_circle(at, px, ink, true, -1.0, true)
	on.draw_arc(at, px, 0.0, TAU, 20, WfMenuLook.SPACE, 1.0, true)
	if px >= 6.5:
		WfMenuLook.write(on, letter, at, int(px * 1.35), WfMenuLook.ON_CHOSEN, 0)

static func co2(on: CanvasItem, at: Vector2, px: float) -> void:
	_atom(on, at + Vector2(-1.45, 0) * px, px * 0.85, OXYGEN, "O")
	_atom(on, at + Vector2(1.45, 0) * px, px * 0.85, OXYGEN, "O")
	_atom(on, at, px, CARBON, "C")

static func oxygen(on: CanvasItem, at: Vector2, px: float) -> void:
	_atom(on, at + Vector2(-0.8, 0) * px, px, OXYGEN, "O")
	_atom(on, at + Vector2(0.8, 0) * px, px, OXYGEN, "O")

static func hydrogen(on: CanvasItem, at: Vector2, px: float) -> void:
	_atom(on, at + Vector2(-0.6, 0) * px, px * 0.72, HYDROGEN, "H")
	_atom(on, at + Vector2(0.6, 0) * px, px * 0.72, HYDROGEN, "H")

static func water(on: CanvasItem, at: Vector2, px: float) -> void:
	_atom(on, at + Vector2(-0.95, 0.75) * px, px * 0.72, HYDROGEN, "H")
	_atom(on, at + Vector2(0.95, 0.75) * px, px * 0.72, HYDROGEN, "H")
	_atom(on, at, px, OXYGEN, "O")

static func methane(on: CanvasItem, at: Vector2, px: float) -> void:
	for corner in [Vector2(-1, -0.8), Vector2(1, -0.8), Vector2(-1, 0.8), Vector2(1, 0.8)]:
		_atom(on, at + corner * px, px * 0.72, HYDROGEN, "H")
	_atom(on, at, px, CARBON, "C")

static func drop(on: CanvasItem, at: Vector2, px: float, ink := WATER) -> void:
	var shape := PackedVector2Array([at + Vector2(0, -1.5) * px])
	for i in 13:
		shape.append(at + Vector2.from_angle(lerpf(-0.35, PI + 0.35, i / 12.0)) * px)
	on.draw_colored_polygon(shape, ink)

## A bit of heat, 0 cool to 1 hot.
static func warmth(on: CanvasItem, at: Vector2, px: float, hot: float) -> void:
	on.draw_circle(at, px, ink_of_heat(hot), true, -1.0, true)

static func ink_of_heat(hot: float) -> Color:
	return WfMenuLook.COOLANT.lerp(WfMenuLook.CHOSEN, minf(hot * 2.0, 1.0)).lerp(WfMenuLook.WARNING, maxf(hot * 2.0 - 1.0, 0.0))

## Light on its way out, as short waves behind each other.
static func ray(on: CanvasItem, from: Vector2, to: Vector2, now_s: float, ink: Color) -> void:
	var ahead := (to - from).normalized()
	var wave := PackedVector2Array()
	for i in RAY_STEPS + 1:
		var walked := from.distance_to(to) * i / RAY_STEPS
		wave.append(from + ahead * walked + ahead.orthogonal() * RAY_WAVE_PX * sin(walked * 0.6 - now_s * 6.0))
	on.draw_polyline(wave, ink, 2.0, true)

static func tank(on: CanvasItem, within: Rect2, filled: float, ink: Color, holds := WATER) -> void:
	var level := within.size.y * filled
	if level >= TANK_FOOT_PX:
		on.draw_style_box(WfMenuLook.box(Color(holds, 0.75), Color.TRANSPARENT, 5, 0), Rect2(within.position + Vector2(0, within.size.y - level), Vector2(within.size.x, level)))
	on.draw_style_box(WfMenuLook.box(Color.TRANSPARENT, ink, 7, 2), within)

## Where the i-th of `count` travellers is on its way, 0 to 1.
static func under_way(i: int, count: int, now_s: float, trip_s: float) -> float:
	return fposmod(now_s / trip_s + float(i) / count, 1.0)

## The same scattered places for every picture.
static func scattered(i: int) -> Vector2:
	return Vector2(fposmod(0.5 + i * 0.754877666, 1.0), fposmod(0.5 + i * 0.569840291, 1.0))
