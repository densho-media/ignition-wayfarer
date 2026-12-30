extends Node
## The drone by thumb: hand control over, release it, fly forward, stop, turn, and the button that flies it.
func play(p):
	var o = get_tree().current_scene
	p.watched = {"v": func(): return snappedf(o.drone.linear_velocity.length(), 0.001)}
	await p.wait(1.0)
	await p.tap_button("Drone")
	await p.wait(1.0)
	await p.look("1_drone_control")
	await p.tap_button("Undock")
	await p.wait(6.0)
	await p.look("2_undocked")
	var at: Vector3 = o.drone.global_position
	await p.thumb_for(p.LEFT, Vector2(0, 1), 5.0)
	p.note("forward 5 s: %.2f m/s, %.1f m" % [o.drone.linear_velocity.length(), o.drone.global_position.distance_to(at)])
	await p.look("3_forward")
	var from: float = p.t
	while o.drone.linear_velocity.length() > 0.03 and p.t - from < 30.0: await p.wait(0.05)
	p.note("stands after %.1f s" % (p.t - from))
	var facing: Vector3 = o.drone.global_transform.basis.z
	await p.thumb_for(p.RIGHT, Vector2(1, 0), 3.0)
	p.note("turn 3 s: %.0f deg" % rad_to_deg(facing.angle_to(o.drone.global_transform.basis.z)))
	await p.look("4_turned")
