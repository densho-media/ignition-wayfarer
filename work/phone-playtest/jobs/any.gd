extends Node
## Any experience: first look, walk or steer with the left thumb, drag to look, then every open menu button named with --taps=A,B
func play(p):
	var s = get_tree().current_scene
	p.note("scene %s, move '%s', actions %s, utility %s" % [s.name, WfInput.touch.state.get("move", ""), WfInput.touch.state.get("actions", []).map(func(a): return a[1]), WfInput.touch.state.get("utility", []).map(func(a): return a[1])])
	await p.wait(2.0)
	await p.look("1_start")
	var probe = WfInput.touch.state.get("probe")
	if probe is Callable: p.note("probe %s" % str(probe.call()).left(300))
	await p.thumb_for(p.LEFT, Vector2(0, 1), 3.0)
	await p.look("2_after_3s_forward")
	if probe is Callable and probe.is_valid(): p.note("probe %s" % str(probe.call()).left(300))
	await p.swipe(Vector2(-120, 0))
	await p.look("3_after_drag")
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--taps="):
			for b in a.trim_prefix("--taps=").split(","):
				await p.tap_button(b)
				await p.wait(0.6)
				await p.look("4_" + b.replace(" ", "_"))
