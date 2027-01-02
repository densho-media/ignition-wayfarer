class_name WfSmoothStickView
extends RefCounted
## The view that the turn stick leads, as the picture shows it: it turns in every picture with the stick as it is held now, while the body
## follows WfStickView from step to step (docs/SMOOTH_PICTURE.md).

const CLOSES_IN_PER_S := 8.0
const STARTS_AFRESH_FROM_RAD := 0.25

var _steps: WfStickView
var _picture: WfStickView

func _init(steps: WfStickView) -> void:
	_steps = steps
	_picture = WfStickView.new(steps.spec)

func turn(stick: Vector3, dt: float, picture_width_rad: float) -> void:
	if not _steps.leads:
		_picture.leads = false
		return
	var since_the_step_s := WfSmoothPose.share_of_the_step(_steps.turned_in_step) * _steps.step_s
	var goal := _copy_of(_steps)
	goal.turn(stick, since_the_step_s, picture_width_rad)
	if not _picture.leads:
		_picture = goal
		return
	_picture.turn(stick, dt, picture_width_rad)
	if WfSmoothPose.turn_between(_picture.facing(), goal.facing()) > STARTS_AFRESH_FROM_RAD:
		_picture = goal
	elif stick != Vector3.ZERO:
		_picture.close_in_on(goal, 1.0 - exp(-CLOSES_IN_PER_S * dt))

func facing() -> Basis:
	return _picture.facing() if _picture.leads else _steps.facing()

static func _copy_of(view: WfStickView) -> WfStickView:
	var copy := WfStickView.new(view.spec)
	copy.leads = true
	copy.close_in_on(view, 1.0)
	return copy
