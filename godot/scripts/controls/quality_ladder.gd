class_name WfQualityLadder
extends RefCounted
## #124 adaptive graphics quality: the rungs of 3-D quality a device can take and the frame-time rule that moves between them.
## Rendering only: a rung sets the 3-D render scale, the mesh LOD threshold and ambient occlusion, never geometry, materials, IDs or
## simulation input.
## Rung 0 is the best; each later rung costs fewer pixels or primitives. The rule (lab/studies/runtime-decision section 6) judges
## fixed windows of frame times by their 95th percentile: two slow windows in a row step down one rung, two fast windows in a row
## step up one rung. A rung that turned out slow right after a step up is barred for a back-off that doubles each time, so a device
## on the edge of a rung settles instead of swinging.

const WINDOW_S := 10.0
const SHORT_WINDOW_S := 2.0
const SLOW_P95_MS := 50.0
const FAST_P95_MS := 28.0
const WINDOWS_TO_STEP := 2
const BARRED_FIRST_S := 60.0
const BARRED_MAX_S := 480.0
const SCALE_STEP := 0.85
const LOD_FULL_PX := 1.0
const LOD_REDUCED_PX := 4.0

var rungs: Array = []
var window_length_s := SHORT_WINDOW_S if WfTrial.on("short-windows") else WINDOW_S
var rung := 0
var slow_windows := 0
var fast_windows := 0
var window_ms: PackedFloat32Array = PackedFloat32Array()
var window_s := 0.0
var clock_s := 0.0
var last_p95_ms := 0.0
var stepped_up_from := -1
var barred_until_s := {}
var barred_for_s := {}
var steps: Array = []

## The rungs between a top render scale and a floor: full detail with screen-space ambient occlusion (#148), then the reduced LOD
## threshold at the top scale without it, then the scale in SCALE_STEP ratios down to the floor (the floor always the last rung).
static func rungs_between(top_scale: float, floor_scale: float) -> Array:
	var out := [{"scale": top_scale, "lod_px": LOD_FULL_PX, "ambient_occlusion": true}, {"scale": top_scale, "lod_px": LOD_REDUCED_PX}]
	var s := top_scale * SCALE_STEP
	while s > floor_scale + 1e-3:
		out.append({"scale": s, "lod_px": LOD_REDUCED_PX})
		s *= SCALE_STEP
	if top_scale > floor_scale + 1e-3:
		out.append({"scale": floor_scale, "lod_px": LOD_REDUCED_PX})
	return out

func _init(top_scale := 1.0, floor_scale := 1.0) -> void:
	rungs = rungs_between(top_scale, floor_scale)

func current() -> Dictionary:
	return rungs[rung]

## A new start (scene change, resize, pause): the frames so far say nothing about the next ones.
func restart_window() -> void:
	window_ms = PackedFloat32Array()
	window_s = 0.0
	slow_windows = 0
	fast_windows = 0

## One frame of `frame_ms`. Returns true when the rung changed.
func feed(frame_ms: float) -> bool:
	window_ms.append(frame_ms)
	window_s += frame_ms / 1000.0
	clock_s += frame_ms / 1000.0
	if window_s < window_length_s:
		return false
	last_p95_ms = percentile(window_ms, 0.95)
	window_ms = PackedFloat32Array()
	window_s = 0.0
	return _judge(last_p95_ms)

func _judge(p95_ms: float) -> bool:
	var was_just_raised := stepped_up_from >= 0
	stepped_up_from = -1
	if p95_ms > SLOW_P95_MS:
		fast_windows = 0
		slow_windows += 1
		if was_just_raised:
			_bar(rung)
		if slow_windows >= WINDOWS_TO_STEP and rung < rungs.size() - 1:
			return _move(rung + 1, p95_ms)
	elif p95_ms < FAST_P95_MS:
		slow_windows = 0
		fast_windows += 1
		if fast_windows >= WINDOWS_TO_STEP and rung > 0 and clock_s >= float(barred_until_s.get(rung - 1, 0.0)):
			stepped_up_from = rung
			return _move(rung - 1, p95_ms)
	else:
		slow_windows = 0
		fast_windows = 0
	return false

func _bar(r: int) -> void:
	var span := minf(float(barred_for_s.get(r, BARRED_FIRST_S / 2.0)) * 2.0, BARRED_MAX_S)
	barred_for_s[r] = span
	barred_until_s[r] = clock_s + span

func _move(to: int, p95_ms: float) -> bool:
	steps.append({"t_s": snappedf(clock_s, 0.1), "from": rung, "to": to, "p95_ms": snappedf(p95_ms, 0.1)})
	rung = to
	slow_windows = 0
	fast_windows = 0
	return true

static func percentile(values: PackedFloat32Array, q: float) -> float:
	if values.is_empty():
		return 0.0
	var sorted := values.duplicate()
	sorted.sort()
	return sorted[clampi(int(ceil(q * sorted.size())) - 1, 0, sorted.size() - 1)]
