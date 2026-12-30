extends WfMachine
## The clinic's life-size body with the seven Burnmods as seven layers. Take six away and the seventh hurts what is left of the body; put them back
## and they carry each other. The figure in the room wears what the panel shows. Burnmods are fiction; the weights are what a model of the
## body gives for them, copied from lab/studies/human-acceleration (results/human_g.json: ladder, envelope couch:only-heart).

const LAYERS_IN_THE_ROOM := {"breath": "Breath", "heart": "Heart", "vessels": "Vessels", "web": "Web", "bone": "Bone", "blood": "Blood", "nerve": "Neural"}
## What the body wears, how many g it stands lying down for a minute and for a week, and what that shows.
const STAGES := [
	{"wears": ["breath", "heart", "vessels", "web", "bone", "blood", "nerve"], "minute_g": 18.0, "week_g": 5.2, "lever": "Leave only the heart", "said": "All seven work as one. Fiction, worked out with a model of a real body."},
	{"wears": ["heart"], "minute_g": 9.6, "week_g": 1.6, "hurts": "vessels", "lever": "Add lungs and vessels", "said": "A strong heart in ordinary vessels: they leak. Worse than no Burnmod."},
	{"wears": ["breath", "heart", "vessels"], "minute_g": 11.0, "week_g": 1.8, "lever": "Add The Web", "said": "The vessels hold. Now the organs sag."},
	{"wears": ["breath", "heart", "vessels", "web"], "minute_g": 15.1, "week_g": 1.8, "hurts": "bone", "lever": "Add Bone", "said": "The Web holds the organs, but it hangs on ordinary bones."},
	{"wears": ["breath", "heart", "vessels", "web", "bone"], "minute_g": 18.0, "week_g": 1.8, "lever": "Add Deep Blood", "said": "The bones carry the net. Now a minute is easy, a week is not."},
	{"wears": ["breath", "heart", "vessels", "web", "bone", "blood"], "minute_g": 18.0, "week_g": 1.9, "hurts": "nerve", "lever": "Add Neural Cradle", "said": "The muscles hold out. The brain does not yet."},
]
const NATURAL := {"minute_g": 9.6, "week_g": 1.8}

var _stage := 0
var _layers := {}                       # mod -> [mesh, its render layers]

func _init() -> void:
	name = "Seven Burnmods"
	icon = "heart"
	bay = "Prod_RA90_CLINIC_Figure"
	stands_in = "Ring_1_Circ_Light_1_14"

func settle_in(points: WfMachinePoints) -> void:
	for mod in LAYERS_IN_THE_ROOM:
		var mesh := points.part("Prod_RA90_CLINIC_Mod_" + LAYERS_IN_THE_ROOM[mod])
		if mesh != null:
			_layers[mod] = [mesh, mesh.layers]

func wears() -> Array:
	return STAGES[_stage]["wears"]

func pace_h_s() -> float:
	return SHIP_TIME_H_S

func throw_the_lever() -> void:
	_stage = (_stage + 1) % STAGES.size()
	for mod in _layers:
		(_layers[mod][0] as MeshInstance3D).layers = _layers[mod][1] if mod in wears() else 0

func said() -> String:
	return STAGES[_stage]["said"]

func lever_name() -> String:
	return STAGES[_stage]["lever"]

func lever_icon() -> String:
	return "minus" if _stage == 0 else "plus"

func out_ink() -> Color:
	return WfMenuLook.WARNING if STAGES[_stage].has("hurts") else WfMachineLook.GOOD

func touch_picture() -> WfMenuPicture:
	var before: Array = STAGES[posmod(_stage - 1, STAGES.size())]["wears"]
	return WfBurnmodPicture.new(STAGES[_stage], NATURAL, wears().filter(func(mod): return _stage > 1 and not mod in before))

func opened_picture(already_out: bool) -> WfMachineOpened:
	return WfBodyOpened.new(self, already_out, WfBurnmodBody.MODS.map(func(mod): return WfBurnmodBody.spot(mod)),
		func(on: CanvasItem, within: Rect2, now_s: float): WfBurnmodBody.draw(on, within, WfBurnmodBody.MODS, now_s), WfBurnmodBody.WIDE_FOR_ITS_HEIGHT)

func opened_says() -> String:
	return "Fiction, worked out with a model of a real body. Press a layer to see what it does and which partner it needs."

func parts() -> Array:
	return [
		_part("Breath", "lungs", "breath", "The chest is too heavy to lift. Stiff small lung rooms stay open. Needs the heart.", WfBurnmodReasons.breath),
		_part("Burn Heart", "heart", "heart", "Under load the blood sinks. This heart still lifts it to the head. Needs the vessels.", WfBurnmodReasons.heart),
		_part("Vascular Flow", "vessels", "vessels", "The heart pushes hard. These vessels squeeze back and do not leak.", WfBurnmodReasons.vessels),
		_part("The Web", "net", "web", "Organs hang on soft threads. A second net holds them up. Needs the bones.", WfBurnmodReasons.web),
		_part("Bone", "bone", "bone", "Every bone carries many times its load. Needs the Web.", WfBurnmodReasons.bone),
		_part("Deep Blood", "drop", "blood", "Muscles and brain keep a store of oxygen, like a seal's.", WfBurnmodReasons.blood),
		_part("Neural Cradle", "brain", "nerve", "The brain fails first. A stiff cushion keeps it awake.", WfBurnmodReasons.nerve),
	]

func _part(called: String, drawn_as: String, mod: String, because: String, shown_by: Callable) -> WfMachinePart:
	return WfMachinePart.make(called, drawn_as, because, WfBurnmodBody.INKS[mod], shown_by)

func check_in_the_room(check: WfMachinesCheck, points: WfMachinePoints, index: int) -> void:
	if points.part(bay) == null:
		return
	check._expect(_layers.size() == LAYERS_IN_THE_ROOM.size(), "the figure has %d of its layers" % _layers.size())
	throw_the_lever()
	check._expect(_layers.keys().all(func(mod): return ((_layers[mod][0] as MeshInstance3D).layers != 0) == (mod == "heart")), "the figure does not wear only the heart")
	await check.player.shot("clinic_only_the_heart", points.centre(index))
	while _stage != 0:
		throw_the_lever()
	await check.player.shot("clinic_all_seven", points.centre(index))
