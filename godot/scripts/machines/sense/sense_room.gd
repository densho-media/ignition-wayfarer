class_name WfSenseRoom
extends WfMachine
## A room of ring B with one thing to do in it. It goes from beat to beat; a beat is either a page of the panel or something that happens in the
## room itself, with the panel out of the way and Use still in charge. A new room is one file in machines/rooms that extends this class
## (docs/IMPLEMENTATION.md, "Rooms with something to do").

signal turned
signal leaves

const FOLDER := "res://scripts/machines/rooms"

var pack := ""                          # its exported parts are called Prod_<pack>_<family>
var stands_at := ""                     # the family the visitor steps up to
var steps_back_m := 1.0                 # from there, where a visitor stands before it
var stage: WfSenseStage
var beat := ""

func _init() -> void:
	ring = "RING_B"

static func files() -> Array:
	return Array(ResourceLoader.list_directory(FOLDER)).filter(func(file): return file.ends_with(".gd")).map(func(file): return FOLDER.path_join(file))

func part_name(family: String) -> String:
	return "Prod_%s_%s" % [pack, family]

## Before the first visit: what of its own the room hangs up.
func furnish() -> void:
	pass

func first_beat() -> String:
	return ""

func go_to(next: String) -> void:
	beat = next
	turned.emit()

## {"head", "said", "picture", "choices"} for a page, {"use", "does"} for what happens in the room.
func shown() -> Dictionary:
	return {}

## While a visitor is at it.
func step(_dt: float) -> void:
	pass

func put_away() -> void:
	pass

static func choice(name: String, icon: String, does: Callable, tone := WfMenuPlace.Tone.PLAIN, spot := "", note := "") -> Array:
	return [WfMenuPlace.make(name, icon, spot, note, tone), does]

static func main_choice(name: String, icon: String, does: Callable) -> Array:
	return choice(name, icon, does, WfMenuPlace.Tone.MAIN)
