extends WfFoodMachine
## The culture bay of a ring: algae, yeast and cell protein. The visitor lays one of them on a plate, with a meal or alone, and sees what the jar
## brings and what it does not. How much the tanks bear is open.

const TANKS := [
	["Algae", "leaf", "Algae live on light and CO₂. They bring vitamins and some protein."],
	["Yeast", "pot", "Yeast lives on sugar. It bakes bread and makes vitamins."],
	["Cell protein", "atom", "Cells that never were an animal. They bring protein."]]

var chosen := 0
var with_a_meal := true

func _init() -> void:
	name = "Culture bay"
	icon = "science"
	bay = "Prod_RA_CULT_Yeast"
	stands_in = "Ring_1_Circ_Light_2_16"

func runs() -> bool:
	return with_a_meal

func throw_the_lever() -> void:
	with_a_meal = not with_a_meal

func choose(i: int) -> void:
	chosen = i

func more_places() -> Array:
	return range(TANKS.size()).map(func(i):
		return [WfMenuPlace.make(TANKS[i][0], TANKS[i][1], WfFoodCulturePicture.TANK + str(i), "", WfMenuPlace.Tone.ON if i == chosen else WfMenuPlace.Tone.PLAIN), choose.bind(i)])

func lever_name() -> String:
	return "Eat only this" if with_a_meal else "Add a meal"

func lever_icon() -> String:
	return "jar" if with_a_meal else "plate"

func tells() -> String:
	return TANKS[chosen][2] if with_a_meal else "A spoonful from a jar fills nobody. People stay hungry."

func touch_picture() -> WfMenuPicture:
	return WfFoodCulturePicture.new(self)

func in_ink() -> Color:
	return WfFoodLook.LAMP

func out_ink() -> Color:
	return WfFoodLook.SALAD

func parts() -> Array:
	return [
		WfMachinePart.make("Glass tubes", "light", "Algae shade each other. Thin tubes let light reach them all.", WfFoodLook.SALAD, WfFoodReasons.glass_tubes),
		WfMachinePart.make("Yeast tank", "tank", "Closed and clean. A stray germ would take over.", WfFoodLook.GRAIN, WfFoodReasons.closed_tank),
		WfMachinePart.make("Stirrer", "fan", "Cells sink and starve. The stirrer keeps them fed.", WfFoodLook.PROTEIN, WfFoodReasons.stirrer),
		WfMachinePart.make("Jars", "jar", "Dried, it keeps. Vitamins still fade, so fresh ones follow.", WfFoodLook.GRAIN, WfFoodReasons.jars),
	]

func opened_says() -> String:
	return "Press a part to see why it is there. How much this bay yields is open."
