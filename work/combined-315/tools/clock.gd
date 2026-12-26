extends SceneTree
## clock.gd -- <out dir>: three moments of the voyage to Mars as the page's own session store holds them, to time the helm's clock from there.

const TICK_S := 1.0 / 60.0

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	await process_frame
	var out: String = OS.get_cmdline_user_args()[0]
	var session: Node = root.get_node("WfSession")
	session.fly("voyage")
	var v = session.flight
	print(v.command_helm("wait", 93))
	for i in 30:
		v.tick(TICK_S)
	_keep(session, v, out, "waiting")
	session.fly("voyage")
	v.reset()
	print(v.command_helm("go", "MARS"))
	_keep(session, v, out, "start")
	var kept := {}
	for i in 400000:
		if v.phase == "COAST" and not kept.has("coast"):
			kept["coast"] = true
			_keep(session, v, out, "coast")
		if v.phase == "BRAKE" and not kept.has("brake"):
			kept["brake"] = true
			_keep(session, v, out, "brake")
		if v.phase == "BURN" and not kept.has("burn"):
			kept["burn"] = true
			_keep(session, v, out, "burn")
		if v.phase == "PORT" and v.port == "MARS":
			break
		if not v.waiting():
			v.command_helm("warp", 4)
		v.tick(TICK_S)
	print("CLOCK ", v.phase, " met days ", v.met / 86400.0, " warps ", v.warps(), " ", kept.keys())
	quit()

func _keep(session: Node, v, out: String, moment: String) -> void:
	var record := {"schema": 1, "clock_s": 60.0, "perspective": "helm", "flight": v.save(), "flight_kind": "voyage", "flight_days": v.met / 86400.0}
	FileAccess.open(out.path_join(moment + ".json"), FileAccess.WRITE).store_string(JSON.stringify(record, "", true, true))
	print(moment, " day ", v.met / 86400.0, " phase ", v.phase, " warp_i ", v.warp_i)
