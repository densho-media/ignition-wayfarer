extends Node
## The astronaut as a first visitor flies. Args: --part=first (from the hatch, as it starts) | open (well away from the hull) | target (by hand after the arrow) | button (Fly there)
var o
func place() -> Vector3: return o.suit.global_position
func speed() -> float: return snappedf(o.suit.linear_velocity.length(), 0.001)
func spin() -> float: return snappedf(rad_to_deg(o.suit.angular_velocity.length()), 0.01)
func cam() -> Camera3D: return get_viewport().get_camera_3d()
func ahead() -> Vector3: return -cam().global_transform.basis.z
func said() -> Array: return o.messages.slice(-2).map(func(m): return m["t"])
func until(p, done: Callable, limit_s: float) -> float:
	var from: float = p.t
	while not done.call() and p.t - from < limit_s: await p.wait(0.05)
	return snappedf(p.t - from, 0.01)
func part() -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--part="): return a.trim_prefix("--part=")
	return "first"
func play(p):
	o = get_tree().current_scene
	p.watched = {"v": speed, "spin": spin, "held": func(): return o.suit.held, "turned_by_itself": func(): return snappedf(rad_to_deg(o.camera_turn.length()), 0.1),
		"p": func(): return [snappedf(place().x, 0.01), snappedf(place().y, 0.01), snappedf(place().z, 0.01)], "gas": func(): return snappedf(o.backpack.tank.fraction(), 0.0001)}
	await p.wait(1.0)
	await call(part(), p)

func first(p):
	await p.look("1_start")
	var from := place()
	await p.thumb(p.LEFT, Vector2(0, 1))
	for i in 5:
		var facing := ahead()
		await p.wait(3.0)
		p.note("stick forward %d s: %.2f m/s, %.1f m from the start, view moved %.0f deg by itself, camera swung %.0f deg, gas %.0f %%" % [3 * (i + 1), speed(), place().distance_to(from), rad_to_deg(facing.angle_to(ahead())), rad_to_deg(o.camera_turn.length()), o.backpack.tank.fraction() * 100.0])
		if i in [0, 2, 4]: await p.look("2_stick_%ds" % (3 * (i + 1)))
	await p.lift(p.LEFT)
	p.note("says %s" % str(said()))
	await p.wait(6.0)
	await p.look("3_after_6s_idle")

func into_the_open():
	o.let_go_for_flight()
	o._set_body(o.suit, Transform3D(Basis.looking_at(Vector3(0, -0.2, -1), Vector3.UP, true), o.world.hatch + Vector3(0, 60, 160)), Vector3.ZERO, Vector3.ZERO)

func open(p):
	into_the_open()
	await p.wait(2.0)
	await p.look("1_open")
	var at := place()
	await p.thumb(p.LEFT, Vector2(0, 1))
	var one := await until(p, func(): return speed() >= 1.0, 20.0)
	var most := await until(p, func(): return speed() >= 2.5, 20.0)
	p.note("FORWARD 1 m/s after %.2f s, 2.5 m/s after %.2f s, %.1f m" % [one, one + most, place().distance_to(at)])
	await p.look("2_flying")
	var v := speed()
	at = place()
	await p.lift(p.LEFT)
	var stop_s := await until(p, func(): return speed() < 0.05, 40.0)
	p.note("LET GO at %.2f m/s: stands after %.2f s and %.2f m" % [v, stop_s, place().distance_to(at)])
	for push in [1.0, 0.7, 0.4]:
		var facing := ahead()
		await p.thumb(p.RIGHT, Vector2(push, 0))
		var first_deg := await until(p, func(): return rad_to_deg(facing.angle_to(ahead())) > 2.0, 10.0)
		await p.wait(3.0 - minf(first_deg, 3.0))
		var turned := rad_to_deg(facing.angle_to(ahead()))
		var rate := spin()
		await p.lift(p.RIGHT)
		var still := await until(p, func(): return spin() < 0.3, 20.0)
		p.note("TURN %.1f: 2 deg after %.2f s, %.1f deg in 3 s, %.1f deg/s, then %.1f deg more in %.1f s" % [push, first_deg, turned, rate, rad_to_deg(facing.angle_to(ahead())) - turned, still])
	var facing2 := ahead()
	var body_from: Vector3 = o.suit.global_transform.basis.z
	await p.thumb(p.RIGHT, Vector2(1, 0))
	var half := await until(p, func(): return rad_to_deg(body_from.angle_to(o.suit.global_transform.basis.z)) > 175.0, 60.0)
	await p.lift(p.RIGHT)
	p.note("TURN ROUND 180 deg: %.1f s" % half)
	await p.wait(2.0)
	for up in [1.0, -1.0]:
		var y := ahead().y
		await p.thumb_for(p.RIGHT, Vector2(0, up), 3.0)
		await p.wait(1.0)
		p.note("PITCH stick %s 3 s: view height %.2f to %.2f" % ["up" if up > 0 else "down", y, ahead().y])
	var side := cam().global_transform.basis.x
	at = place()
	await p.thumb_for(p.LEFT, Vector2(1, 0), 3.0)
	p.note("SIDEWAYS 3 s: %.1f m to the right" % (place() - at).dot(side))
	at = place()
	facing2 = ahead()
	await p.thumb(p.LEFT, Vector2(0, 1))
	await p.thumb(p.RIGHT, Vector2(1, 0))
	await p.wait(4.0)
	await p.look("3_both_thumbs")
	p.note("BOTH THUMBS 4 s: %.1f m, turned %.0f deg, flies %.0f deg off the view" % [place().distance_to(at), rad_to_deg(facing2.angle_to(ahead())), rad_to_deg(o.suit.linear_velocity.angle_to(ahead()))])
	await p.lift(p.LEFT)
	await p.lift(p.RIGHT)
	await p.wait(6.0)
	await p.look("4_idle")

func goal() -> Vector3:
	var w: Dictionary = o.tour.waypoint()
	return place() + ahead() * 5.0 if w.is_empty() else o.tour.waypoint_world(w)
func target(p):
	var stop: Dictionary = o.tour.checkpoints[o.tour.suggested]
	var there: Vector3 = stop["p"]
	p.note("going by hand after the arrow to %s, %.0f m" % [stop["title"], there.distance_to(place())])
	p.watched["to_go"] = func(): return snappedf(there.distance_to(place()), 0.1)
	var facing := ahead()
	await p.thumb_for(p.RIGHT, Vector2(1, 0), 4.0)
	p.note("turn stick 4 s while holding the rail: view moved %.1f deg, says %s" % [rad_to_deg(facing.angle_to(ahead())), str(said())])
	await p.tap_button("Release")
	await p.wait(1.0)
	p.film(20.0)
	var r: Dictionary = await follow(p, there)
	p.film(0.0)
	p.note("RESULT %s, gas %.0f %%, says %s" % [r, o.backpack.tank.fraction() * 100.0, str(said())])
	await p.look("9_end")
func follow(p, there: Vector3) -> Dictionary:
	var began: float = p.t
	var legs := 0
	while p.t - began < 150.0 and not o.tour.is_done(o.tour.checkpoints[0]):
		legs += 1
		await p.fly_to(goal, place, 1.5, 25.0)
	return {"legs": legs, "s": snappedf(p.t - began, 0.1), "left_m": snappedf(there.distance_to(place()), 0.1), "reached": o.tour.is_done(o.tour.checkpoints[0])}

func button(p):
	await p.tap_button("Fly there")
	var began: float = p.t
	p.film(8.0)
	var turning := await until(p, func(): return speed() > 0.1, 40.0)
	p.note("BUTTON: moves after %.1f s" % turning)
	var done := await until(p, func(): return o.tour.is_done(o.tour.checkpoints[0]), 240.0)
	p.film(0.0)
	p.note("BUTTON: at the stop after %.1f s, view %s" % [p.t - began, str(said())])
	await p.look("9_there")
	await p.wait(6.0)
	await p.look("9_there_idle")
