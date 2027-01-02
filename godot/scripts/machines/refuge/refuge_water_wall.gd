extends WfRefugeMachine
## The water wall: take water away and see what then comes through in a great storm, and how much sooner the room gets too hot.

var storm: WfRadiationStorm
var _row := 0

func _init() -> void:
	super()
	name = "Water wall"
	icon = "tank"
	bay = "Prod_SPINE_REFUGE_Wall_Pump"

func now() -> Dictionary:
	return stay.wall_rows[_row]

func emptied() -> Dictionary:
	return stay.wall_rows[-1]

func allowed_msv() -> float:
	return storm.p["limits"]["one_storm_msv"]

func prepare() -> bool:
	storm = WfRadiationStorm.load_package(WfRefugeStormWatch.STORM, WfRefugeStormWatch.PLACES[0])
	return storm != null

func runs() -> bool:
	return not is_loaded() or now()["filled"] > 0.0

func throw_the_lever() -> void:
	_row = (_row + 1) % stay.wall_rows.size()

func let_go() -> void:
	super()
	_row = 0

func lever_name() -> String:
	return "Let water out" if runs() else "Fill the wall"

func lever_icon() -> String:
	return "drop" if runs() else "again"

func levers() -> Array:
	return [[WfMenuPlace.make(lever_name(), lever_icon(), "", "", WfMenuPlace.Tone.MAIN), throw_the_lever]]

func state_now() -> String:
	return str(_row)

func dial() -> Dictionary:
	return {"now": now()["msv"][1], "good_to": allowed_msv(), "bad_from": storm.p["limits"]["career_msv"], "ends_at": emptied()["msv"][1],
		"says": WfRefugeLook.in_msv(now()["msv"])} if is_loaded() else {}

func people_feel() -> float:
	return WfMachineLook.unwell(dial())

func stays_cool_long_enough() -> bool:
	return now()["too_hot_after_h"] != null and now()["too_hot_after_h"] > stay.planned_h()

func said() -> String:
	if not runs():
		return "No water. Nothing stops the storm now, and nothing takes up the heat of twelve people."
	if _row == 0:
		return "A great storm of the Sun. %d cm of water stop most of it, and keep the room cool." % roundi(now()["water_cm"])
	if stays_cool_long_enough():
		return "%d cm of water. More comes through, and the room warms sooner." % roundi(now()["water_cm"])
	return "%d cm of water. Too much comes through, and after %d hours the room is too hot." % [roundi(now()["water_cm"]), int(now()["too_hot_after_h"])]

func in_ink() -> Color:
	return WfRefugeLook.PARTICLE

func out_ink() -> Color:
	return WfMachineLook.GOOD if runs() else WfMenuLook.WARNING

func touch_picture() -> WfMenuPicture:
	return WfRefugeWallPicture.new(self)

func opened_says() -> String:
	return "Press a part to see why it is there. The side to the spine has no water. What shields it is OPEN, so the higher number counts nothing there."

func parts() -> Array:
	return [
		WfMachinePart.make("Water", "drop", "Fast particles lose their way in water, a little at every step.", WfMachineLook.WATER, WfRefugeReasons.water),
		WfMachinePart.make("Cells", "sections", "One leak empties one cell. The others stay full.", WfMachineLook.WATER, WfRefugeReasons.cells),
		WfMachinePart.make("The cold in it", "cold", "Twelve people give off heat. The cold water takes it.", WfMenuLook.COOLANT, WfRefugeReasons.cold),
		WfMachinePart.make("Wall pump", "pump", "Warm water stays where it is. The pump stirs it, so all of it cools.", WfMenuLook.COOLANT, WfRefugeReasons.pump),
	]
