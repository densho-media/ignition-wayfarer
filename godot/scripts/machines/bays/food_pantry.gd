extends WfFoodMachine
## The pantry of a ring: open the stores and count the days they last for twelve, with the farm bays and without them.

const A_ROOM_KG := 1250.0               # as the bay plan has it (lab/studies/habitat-bays)
const ROOMS := 4                        # two beside a spoke of each ring; the rest lies in the spine
const GOES_BY_DAYS := 7.0

var with_the_farms := true

func _init() -> void:
	name = "Pantry"
	icon = "shelf"
	bay = "Prod_RA_PANTRY_A_Latches"
	stands_in = "Ring_1_Circ_Light_3_08"
	reach_m = 1.35                       # not through the wall of the mushroom bay

func prepare() -> bool:
	WfFoodBeds.join(live, letter())
	return true

func runs() -> bool:
	return with_the_farms

func throw_the_lever() -> void:
	with_the_farms = not with_the_farms

func days() -> float:
	return WfFoodBeds.days_left(live, with_the_farms)

func eat_for_a_week() -> void:
	WfFoodBeds.let_days_go_by(live, GOES_BY_DAYS)

func more_places() -> Array:
	return [[WfMenuPlace.make("A week goes by", "clock", WfFoodPantryPicture.WEEK), eat_for_a_week]]

func lever_name() -> String:
	return "Count without the farms" if with_the_farms else "Count with the farms"

func lever_icon() -> String:
	return "leaf"

func tells() -> String:
	if not with_the_farms:
		return "From boxes alone, twelve people eat for %d days." % int(days())
	return "The farms give %.0f %% of the calories. That adds %d days, no more." % [100.0 * WfFoodBeds.share_of_calories(live), roundi(days() - WfFoodBeds.days_left(live, false))]

func touch_picture() -> WfMenuPicture:
	return WfFoodPantryPicture.new(self)

func in_ink() -> Color:
	return WfFoodLook.BOX

func out_ink() -> Color:
	return WfFoodLook.GRAIN

func parts() -> Array:
	return [
		WfMachinePart.make("Sealed packs", "bag", "Air and damp spoil food. A sealed pack keeps for years.", WfFoodLook.BOX, WfFoodReasons.sealed_pack),
		WfMachinePart.make("Oldest first", "clock", "New boxes go to the back. Nothing is forgotten there.", WfFoodLook.GRAIN, WfFoodReasons.oldest_first),
		WfMachinePart.make("Latches", "shut", "When the engine pushes, aft is down. Boxes stay in.", WfMenuLook.CHOSEN, WfFoodReasons.latch),
		WfMachinePart.make("Four rooms", "shelf", "If one room is lost, three are left.", WfFoodLook.BOX, WfFoodReasons.four_rooms),
	]
