extends WfMachine
## The staple farm of ring A: harvest a planting, weigh it and lay it on twelve plates, one day of food for the crew.

const CROPS := [["farm_potato", "Potatoes", "bed"], ["farm_wheat", "Wheat", "grain"], ["farm_leaf", "Salad", "leaf"]]
const GROWS_ON_DAYS := 10.0

var chosen := 0
var weighed := {}                       # {"kg", "person_days", "age_days"} of the last harvest, until time goes on

func _init() -> void:
	name = "Staple farm"
	icon = "grain"
	bay = "Prod_RA_STAPLE_Control_Board"
	coming_at_deg = 270.0
	hours_a_second = 0.25

func prepare() -> bool:
	WfFoodBeds.join(live)
	return true

func bed() -> String:
	return CROPS[chosen][0]

func crop_name() -> String:
	return CROPS[chosen][1]

func let_go() -> void:
	weighed = {}

func choose(i: int) -> void:
	if i != chosen:
		chosen = i
		weighed = {}

func more_places() -> Array:
	return range(CROPS.size()).map(func(i):
		return [WfMenuPlace.make(CROPS[i][1], CROPS[i][2], WfFoodHarvestPicture.CROP + str(i), "", WfMenuPlace.Tone.ON if i == chosen else WfMenuPlace.Tone.PLAIN), choose.bind(i)])

func set_running(_on: bool) -> void:
	if weighed.is_empty():
		var planting := WfFoodBeds.oldest(live, bed())
		var kg := WfFoodBeds.food_kg(live, bed(), planting)
		weighed = {"kg": kg, "person_days": WfFoodBeds.person_days(live, bed(), kg), "age_days": float(WfFoodBeds.plantings(live, bed())[planting]["age_days"])}
		live.provide(["pick", WfFoodBeds.RING, bed(), planting])
	else:
		weighed = {}
		live.provide(["ahead", GROWS_ON_DAYS])

func lever_name() -> String:
	return "Harvest" if weighed.is_empty() else "Let %d days go by" % int(GROWS_ON_DAYS)

func lever_icon() -> String:
	return "hands" if weighed.is_empty() else "clock"

func said() -> String:
	if weighed.is_empty():
		var age := float(WfFoodBeds.plantings(live, bed())[WfFoodBeds.oldest(live, bed())]["age_days"])
		return "%s in four sowings. The oldest is %d of %d days old." % [crop_name(), int(age), ceili(float(WfFoodBeds.crop(live, bed())["cycle_days"]))]
	var hours := 24.0 * float(weighed["person_days"]) / WfFoodBeds.CREW
	var lasts := "%.1f days" % (hours / 24.0) if hours >= 24.0 else "%d hours" % roundi(hours) if hours >= 1.5 else "%d minutes" % roundi(60.0 * hours)
	return "%s: %d days of growing feed twelve people for %s." % [crop_name(), roundi(weighed["age_days"]), lasts]

func touch_picture() -> WfMenuPicture:
	return WfFoodHarvestPicture.new(self)

func in_ink() -> Color:
	return WfFoodLook.LAMP

func out_ink() -> Color:
	return WfFoodLook.GRAIN

func parts() -> Array:
	return [
		WfMachinePart.make("Dark trays", "bed", "Potatoes swell in the dark. Light turns them green and bitter.", WfFoodLook.POTATO, WfFoodReasons.dark_tray),
		WfMachinePart.make("Wheat lamps", "light", "Wheat wants the most light. More would overheat the ring.", WfFoodLook.LAMP, WfFoodReasons.wheat_lamps),
		WfMachinePart.make("Four sowings", "clock", "Sown one after the other, some of it is always nearly ripe.", WfFoodLook.GRAIN, WfFoodReasons.four_sowings),
		WfMachinePart.make("Scale", "ruler", "The ring's spin gives weight. Afloat, a scale would show nothing.", WfMenuLook.CHOSEN, WfFoodReasons.scale),
	]
