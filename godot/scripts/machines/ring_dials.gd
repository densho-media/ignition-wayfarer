class_name WfRingDials
## The dials of a ring that more than one machine moves (WfMachine.dial): its air and its warmth, from the live ring.

const AIR_ENDS_AT := 1.25               # of the share at which heads ache
const HEAT_ENDS_K := 3.0                # past the hottest that people bear

static func air(live: WfLiveRing, ring: String) -> Dictionary:
	if not live.ready():
		return {}
	var now := live.co2_share(ring)
	var aches := live.headache_share()
	return {"now": now, "good_to": float(live.model.p["co2_max"]), "bad_from": aches, "ends_at": AIR_ENDS_AT * aches, "says": "CO₂ %.2f %%" % (100.0 * now)}

## Counted from the coolest the ring is meant to be.
static func heat(live: WfLiveRing, ring: String) -> Dictionary:
	if not live.ready():
		return {}
	var coolest := float(live.model.p["T_min"]) - WfLiveRing.KELVIN_AT_0_C
	var warmest := float(live.model.p["T_max"]) - WfLiveRing.KELVIN_AT_0_C
	var hottest := live.hottest_borne_c()
	var now := live.celsius(ring)
	return {"now": maxf(now - coolest, 0.0), "good_to": warmest - coolest, "bad_from": hottest - coolest, "ends_at": hottest + HEAT_ENDS_K - coolest, "says": "%.1f °C" % now}

## How unwell the ring's air and warmth make its people.
static func felt(live: WfLiveRing, ring: String) -> float:
	return maxf(WfMachineLook.unwell(air(live, ring)), WfMachineLook.unwell(heat(live, ring)))
