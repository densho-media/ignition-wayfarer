class_name WfSceneSounds
extends RefCounted
## What can be heard in one perspective, named from what its scene already shows. Sound needs something to carry it: air (the thinner,
## the fainter and duller) or the structure that a hand, a boot or a seat touches. A change is named as an event only when it is seen
## to happen, so a scene that opens or comes back with a door open or an engine burning replays nothing.

const IN_AIR := "air"
const THROUGH_STRUCTURE := "structure"
const SIDE_FROM := 0.5
const CAPTIONS := {"machine": "life-support unit humming", "motor": "motor running", "vent": "air rushing out", "fill": "air rushing in",
	"breath": "your own breathing", "jet": "thrusters, felt through the suit", "engine": "engine rumbling through the ship", "strain": "ship creaking under the tow",
	"rumble": "ring turning on its bearings", "step": "your steps on the deck", "land": "you land", "hand": "your hands on the rail",
	"latch": "latch opens", "shut": "closes with a thud", "knock": "a bump, felt through the suit", "grip": "your glove takes hold", "boot": "boot clamps on",
	"unboot": "boots let go", "clip": "tether hook clicks", "radio": "radio", "chime": "helm signal", "clamps": "docking clamps let go",
	"moving": "moves", "turning": "ship turning", "ignition": "engine ignites", "departure": "departure music"}
const TOLD_ONCE := ["machine", "breath", "rumble", "step", "hand", "jet", "radio", "boot", "engine", "grip"]

var voices: Array = []
var events: Array = []
var message := ""                       # said just now by the scene; "" at every other time
var guidance := ""                      # the standing guidance on screen
var ear := Transform3D.IDENTITY
var _seen := {}
var _captions: Array = []
var _sounding := {}
var _told := {}

func listen(dt: float) -> void:
	voices = []
	events = []
	message = ""
	_listen(dt)
	var sounding := {}
	for sound in voices:
		sounding[sound["id"]] = true
		if not _sounding.has(sound["id"]):
			_caption(sound)
	_sounding = sounding

func _listen(_dt: float) -> void:
	pass

func keep_on_screen(_text: String) -> void:
	pass

func voice(id: String, kind: String, channel: String, by: String, gain: float, more := {}) -> void:
	if gain > 0.005:
		voices.append({"id": id, "kind": kind, "channel": channel, "by": by, "gain": snappedf(gain, 0.001), "tone": 1.0}.merged(more, true))

func event(kind: String, channel: String, by: String, gain: float, more := {}) -> void:
	if gain <= 0.005:
		return
	events.append({"kind": kind, "channel": channel, "by": by, "gain": snappedf(gain, 0.001), "tone": 1.0}.merged(more, true))
	_caption(events[-1])

## Whether a watched value has changed since the last look; the first look at it is never a change.
func turned(what: String, value) -> bool:
	var before = _seen.get(what)
	_seen[what] = value
	return before != null and before != value

func rose(what: String, value: float) -> bool:
	var before: float = _seen.get(what, INF)
	_seen[what] = value
	return value > before

func from_ear(place: Vector3) -> Array:
	var at := ear.affine_inverse() * place
	return [snappedf(at.x, 0.01), snappedf(at.y, 0.01), snappedf(at.z, 0.01)]

static func middle_of(part: Node3D) -> Vector3:
	var mesh := part as MeshInstance3D
	if mesh == null:
		var inside := part.find_children("*", "MeshInstance3D", true, false)
		if inside.is_empty():
			return part.global_position
		mesh = inside[0]
	return mesh.global_transform * mesh.get_aabb().get_center()

func take_captions() -> Array:
	var taken := _captions
	_captions = []
	return taken

func _caption(sound: Dictionary) -> void:
	var kind: String = sound.get("caption", sound["kind"])
	if not CAPTIONS.has(kind) or kind in TOLD_ONCE and _told.has(kind):
		return
	_told[kind] = true
	var what: String = sound.get("what", "")
	_captions.append("[%s%s%s]" % [what + (" " if what != "" else ""), CAPTIONS[kind], _side_of(sound)])

static func _side_of(sound: Dictionary) -> String:
	if not sound.has("at"):
		return ""
	var toward := Vector3(sound["at"][0], 0.0, sound["at"][2])
	if toward.length() < SIDE_FROM:
		return ""
	toward = toward.normalized()
	if absf(toward.x) > SIDE_FROM:
		return ", right" if toward.x > 0.0 else ", left"
	return ", ahead" if toward.z < 0.0 else ", behind"

static func breaths_per_minute(work: float) -> float:
	return lerpf(13.0, 26.0, clampf(work, 0.0, 1.0))

## The main engine, heard by whoever the ship carries: only its structure brings it.
func engine_through_the_ship(gain: float) -> void:
	var flight := WfSession.flight
	if flight != null and flight.thrusting() and not WfSession.flight_held:
		engine_at(flight.last_thrust, gain)

func engine_at(power: float, gain: float) -> void:
	voice("engine", "engine", "ship", THROUGH_STRUCTURE, gain * (0.5 + 0.5 * power), {"tone": power})

## The EVA airlock's pumps and hatches. `carried` is the share of the chamber's air sound that reaches the ear (the helmet keeps some
## out); what a hand touches is also felt when the air is gone.
func airlock(cycle: WfAirlockCycle, place: Vector3, carried: float, touching: bool) -> void:
	var state := cycle.state()
	var share := cycle.pressure_share()
	var there := {"at": from_ear(place), "air": snappedf(share, 0.01), "what": "hatch"}
	var loud := carried * sqrt(share)
	if state in ["VENTING", "FILLING"]:
		voice("chamber_air", "vent", "ship", IN_AIR, loud, there.merged({"tone": share, "what": "", "caption": "vent" if state == "VENTING" else "fill"}, true))
		if touching:
			voice("chamber_pump", "motor", "suit", THROUGH_STRUCTURE, 0.35, {"tone": 0.8, "what": "airlock pump:"})
	var moving := state.ends_with("ING") and not state in ["VENTING", "FILLING"]
	if moving:
		voice("chamber_hatch", "motor", "ship", IN_AIR, 0.7 * loud, there.merged({"tone": 0.7, "caption": "moving"}))
		if touching:
			voice("chamber_hatch_felt", "motor", "suit", THROUGH_STRUCTURE, 0.5, {"tone": 0.7, "caption": "moving", "what": "hatch"})
	if turned("chamber_hatch_moves", moving):
		var kind := "latch" if moving else "shut"
		event(kind, "ship", IN_AIR, 0.9 * loud, there.merged({"tone": 1.0, "caption": kind if not state.ends_with("OPEN") else ""}))
		if touching:
			event(kind, "suit", THROUGH_STRUCTURE, 0.8, {"tone": 1.0, "caption": kind if not state.ends_with("OPEN") else "", "what": "hatch"})
