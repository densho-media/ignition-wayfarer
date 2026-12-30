extends WfMakingRoom
## The drone dock: one of the ship's own inside drones to open, repair and send out. It goes first; a person goes to what it could not finish,
## and knows what waits there.

enum Arm {WORN, OFF, NEW}
enum Job {FILTER, DOOR}
enum Trip {DOCKED, OUT, WORKS, HOME, PERSON_OUT, PERSON_HOME}

const LID_S := 0.8
const ARM_S := 0.7
const TRIP_S := {Trip.OUT: 2.4, Trip.WORKS: 2.2, Trip.HOME: 2.0, Trip.PERSON_OUT: 2.4, Trip.PERSON_HOME: 2.0}
const JOB_NAMES := ["a filter to change", "a stuck door"]

var open := false
var lid := 0.0                          # 0 shut, 1 lifted
var arm := Arm.WORN
var arm_away := 0.0                     # 0 in place, 1 beside the drone
var job := Job.FILTER
var trip := Trip.DOCKED
var trip_share := 0.0
var slipped := false
var looked := false                     # the drone has seen this job and could not finish it
var done: Array = []
var refusal := ""

func _init() -> void:
	super()
	id = "drone"
	name = "Drone dock"
	icon = "drone"

func begin() -> void:
	open = false
	arm = Arm.WORN
	job = Job.FILTER
	trip = Trip.DOCKED
	slipped = false
	looked = false
	done = []
	refusal = ""

func runs() -> bool:
	return trip != Trip.DOCKED or (not open and arm != Arm.OFF)

func in_ink() -> Color:
	return WfMenuLook.CHOSEN

func out_ink() -> Color:
	return WfMachineLook.GOOD if arm == Arm.NEW else WfMenuLook.CHOSEN

func can_finish() -> bool:
	return arm == Arm.NEW and job == Job.FILTER

func finished_all() -> bool:
	return done.size() == Job.size()

func said() -> String:
	if refusal != "":
		return refusal
	match trip:
		Trip.OUT: return "The drone goes first."
		Trip.WORKS: return "The worn arm slips." if arm == Arm.WORN else "It changes the filter." if job == Job.FILTER else "The door does not move. It looks, and stops."
		Trip.HOME: return "It could not finish." if slipped or looked else "Done, and nobody had to go."
		Trip.PERSON_OUT: return "A person goes, with the right tool."
		Trip.PERSON_HOME: return "The door opens. The person comes back."
	if finished_all():
		return "One job for the drone, one it could not finish. Only then a person went."
	if open:
		return ["Battery, drives and brain. The arm is worn.", "The new arm fits the same mount.", "The new arm is on. Shut the lid."][arm]
	if looked:
		return "The drone could not finish. It shows what waits: a bent rail."
	if slipped:
		return "The worn arm could not hold the filter. Open the drone."
	if arm == Arm.WORN:
		return "This drone works inside the ship. Its arm is worn."
	return "Next: " + JOB_NAMES[job] + "."

func choices() -> Array:
	if trip != Trip.DOCKED:
		return []
	if finished_all():
		return [next_step("Start again", "again", start_again)]
	if open:
		if arm == Arm.NEW:
			return [next_step("Shut the lid", "shut", open_the_lid.bind(false))]
		var swap := next_step("Take the arm off", "part_out", change_the_arm) if arm == Arm.WORN else next_step("Put the new arm on", "part_in", change_the_arm)
		return [swap, other_step("Shut the lid", "shut", open_the_lid.bind(false))]
	if looked:
		return [next_step("Send a person", "walk", send_a_person)]
	var send := other_step("Send it out", "drone", send_it)
	var lid_choice := other_step("Open the drone", "part_out", open_the_lid.bind(true))
	(lid_choice if arm == Arm.WORN else send)[0].tone = WfMenuPlace.Tone.MAIN
	return [lid_choice, send, other_step("Send a person first", "walk", send_a_person)]

func open_the_lid(to_open: bool) -> void:
	if not to_open and arm == Arm.OFF:
		refusal = "Not without an arm. It could not do its job."
	else:
		refusal = ""
		open = to_open
	changed.emit()

func change_the_arm() -> void:
	refusal = ""
	arm = Arm.OFF if arm == Arm.WORN else Arm.NEW
	changed.emit()

func send_it() -> void:
	refusal = ""
	slipped = false
	_begin(Trip.OUT)

func send_a_person() -> void:
	if not looked:
		refusal = "Nobody has looked yet. The drone goes first."
		changed.emit()
		return
	refusal = ""
	_begin(Trip.PERSON_OUT)

func start_again() -> void:
	begin()
	changed.emit()

func _begin(next: Trip) -> void:
	trip = next
	trip_share = 0.0
	changed.emit()

func pass_seconds(dt: float) -> void:
	lid = move_toward(lid, 1.0 if open else 0.0, dt / LID_S)
	arm_away = move_toward(arm_away, 1.0 if arm == Arm.OFF else 0.0, dt / ARM_S)
	if trip == Trip.DOCKED:
		return
	trip_share += dt / float(TRIP_S[trip])
	if trip_share >= 1.0:
		_go_on()

func _go_on() -> void:
	match trip:
		Trip.OUT:
			_begin(Trip.WORKS)
		Trip.WORKS:
			slipped = arm != Arm.NEW
			looked = not slipped and not can_finish()
			_begin(Trip.HOME)
		Trip.HOME:
			if not slipped and not looked:
				_finish_the_job()
			_begin(Trip.DOCKED)
		Trip.PERSON_OUT:
			_begin(Trip.PERSON_HOME)
		Trip.PERSON_HOME:
			looked = false
			_finish_the_job()
			_begin(Trip.DOCKED)

func _finish_the_job() -> void:
	done.append(job)
	if job == Job.FILTER:
		job = Job.DOOR

func touch_picture() -> WfMenuPicture:
	return WfDronePicture.new(self)

func rule() -> WfMachinePart:
	return WfMachinePart.make("Robots go first", "drone", "A person goes only when the robot cannot finish, and then knows what waits.", WfMachineLook.GOOD, WfDronePicture.reason)
