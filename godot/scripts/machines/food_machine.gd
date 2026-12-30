class_name WfFoodMachine
extends WfMachine
## What the machines of the food bays share: one lever that Use always goes on with, further places to choose from, and a slow ring clock.

const PACE_H_S := 0.25

func throw_the_lever() -> void:
	pass

## What a visitor can choose beside the lever: [place, what it does].
func more_places() -> Array:
	return []

func levers() -> Array:
	return super() + more_places()

func lever_after(_pulled: int) -> int:
	return 0

func state_now() -> String:
	return lever_name()

func people_feel() -> float:
	return WfRingDials.felt(live, letter())

func pace_h_s() -> float:
	return minf(super(), PACE_H_S)

func said() -> String:
	if live.waits() != WfLiveRing.Waits.FOR_NOTHING:
		return "Time waits until the ring has good air and cooling again."
	return tells()

## The sentence of the machine's own state.
func tells() -> String:
	return ""
