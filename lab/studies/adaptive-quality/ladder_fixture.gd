extends SceneTree
## #124 fixture: feeds synthetic frame-time traces to the production rule (godot/scripts/controls/quality_ladder.gd) and to the
## rule it replaces (MOB-001: mean FPS over 2 s windows, step down under 24 fps, up over 45 fps), and writes what each did.
## Run: godot-4 --headless --path godot --script $PWD/lab/studies/adaptive-quality/ladder_fixture.gd -- <out.json>
## The traces are models, not measurements: a device draws a frame in cpu_ms + gpu_ms * pixel share * primitive share, with
## seeded jitter, optional transition stalls and optional thermal throttling.

const Ladder := preload("res://scripts/controls/quality_ladder.gd")
const PHONE_DPRS := [2.0, 3.0]
const DURATION_S := 1800.0
const FAR_PRIMITIVE_SHARE_AT_4PX := 0.79

static var TOP := 1.0
static var FLOOR := 1.0

func _init() -> void:
	var out_path := "adaptive_quality_fixture.json"
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		out_path = args[0]
	var devices := {
		"fast_phone": {"cpu_ms": 6.0, "gpu_ms": 9.0},
		"mid_phone": {"cpu_ms": 10.0, "gpu_ms": 40.0},
		"slow_phone": {"cpu_ms": 18.0, "gpu_ms": 140.0},
		"edge_phone": {"cpu_ms": 12.0, "gpu_ms": 44.0},
		"cpu_bound_phone": {"cpu_ms": 55.0, "gpu_ms": 8.0},
		"fast_phone_with_transitions": {"cpu_ms": 6.0, "gpu_ms": 9.0, "stall_every_s": 30.0, "stall_ms": 2500.0},
		"mid_phone_throttling": {"cpu_ms": 8.0, "gpu_ms": 26.0, "throttle_after_s": 300.0, "throttle": 2.0},
	}
	var report := {"note": "synthetic traces (MODEL), 1800 s each; scale bounds as wf_quality.gd computes them for the DPR", "devices": {}}
	for dpr in PHONE_DPRS:
		TOP = clampf(1.25 / dpr, 0.35, 1.0)
		FLOOR = minf(TOP, maxf(0.35, 0.75 / dpr))
		for name in devices:
			report.devices["%s_dpr%d" % [name, dpr]] = {"top_scale": TOP, "floor_scale": FLOOR, "new_rule": _run_new(devices[name]),
				"old_rule": _run_old(devices[name])}
	var f := FileAccess.open(out_path, FileAccess.WRITE)
	f.store_string(JSON.stringify(report, "  "))
	f.close()
	for name in report.devices:
		var d: Dictionary = report.devices[name]
		print("%-30s new: %3d steps, settled scale %.3f lod %d px, p95 %.1f ms | old: %3d steps, settled scale %.3f, p95 %.1f ms" % [name,
			d.new_rule.steps, d.new_rule.final_scale, d.new_rule.final_lod_px, d.new_rule.last_300s_p95_ms, d.old_rule.steps,
			d.old_rule.final_scale, d.old_rule.last_300s_p95_ms])
	quit()

static func _frame_ms(dev: Dictionary, scale: float, lod_px: float, t_s: float, rng: RandomNumberGenerator) -> float:
	var pixel_share := (scale / TOP) * (scale / TOP)
	var primitive_share := 1.0 if lod_px <= 1.0 else FAR_PRIMITIVE_SHARE_AT_4PX
	var gpu := float(dev.gpu_ms) * pixel_share * (0.6 + 0.4 * primitive_share)
	var ms := float(dev.cpu_ms) + gpu
	if dev.has("throttle_after_s") and t_s > float(dev.throttle_after_s):
		ms *= float(dev.throttle)
	ms *= 1.0 + rng.randfn(0.0, 0.08)
	if rng.randf() < 0.01:
		ms *= 2.5
	if dev.has("stall_every_s") and fmod(t_s, float(dev.stall_every_s)) < ms / 1000.0:
		ms += float(dev.stall_ms)
	return maxf(ms, 16.7)

func _run_new(dev: Dictionary) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = 124
	var ladder = Ladder.new(TOP, FLOOR)
	var t := 0.0
	var tail := PackedFloat32Array()
	while t < DURATION_S:
		var r: Dictionary = ladder.current()
		var ms := _frame_ms(dev, float(r.scale), float(r.lod_px), t, rng)
		t += ms / 1000.0
		ladder.feed(ms)
		if t > DURATION_S - 300.0:
			tail.append(ms)
	var r: Dictionary = ladder.current()
	return {"steps": ladder.steps.size(), "final_rung": ladder.rung, "rungs": ladder.rungs.size(), "final_scale": snappedf(float(r.scale), 0.001),
		"final_lod_px": int(r.lod_px), "last_300s_p95_ms": snappedf(Ladder.percentile(tail, 0.95), 0.1), "first_steps": ladder.steps.slice(0, 12)}

func _run_old(dev: Dictionary) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = 124
	var scale := TOP
	var t := 0.0
	var win_t := 0.0
	var win_n := 0
	var steps := 0
	var tail := PackedFloat32Array()
	while t < DURATION_S:
		var ms := _frame_ms(dev, scale, 1.0, t, rng)
		t += ms / 1000.0
		if t > DURATION_S - 300.0:
			tail.append(ms)
		if t < 6.0:
			continue
		win_t += ms / 1000.0
		win_n += 1
		if win_t < 2.0:
			continue
		var fps := win_n / win_t
		win_t = 0.0
		win_n = 0
		var before := scale
		if fps < 24.0 and scale > FLOOR + 1e-3:
			scale = maxf(FLOOR, scale * 0.85)
		elif fps > 45.0 and scale < TOP - 1e-3:
			scale = minf(TOP, scale / 0.9)
		if scale != before:
			steps += 1
	return {"steps": steps, "final_scale": snappedf(scale, 0.001), "last_300s_p95_ms": snappedf(Ladder.percentile(tail, 0.95), 0.1)}
