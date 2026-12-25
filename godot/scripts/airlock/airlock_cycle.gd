class_name WfAirlockCycle
extends RefCounted
## The EVA airlock's pressure cycle and hatch interlocks (package `passage`, PROTOTYPE training pace). The outer hatch moves only in
## vacuum, the inner one only at cabin pressure, and neither moves unless the other is shut.

signal reached(state: String)

enum { SHUT, OPEN }

var spec: Dictionary
var kpa := 0.0
var inner := 0.0
var outer := 0.0
var filling := true
var inner_goal := SHUT
var outer_goal := SHUT
var fill_once_shut := false
var _was := ""

func _init(passage: Dictionary) -> void:
	spec = passage
	kpa = cabin_kpa()
	_was = state()

func cabin_kpa() -> float:
	return float(spec["cabin_kpa"])

func at_cabin_pressure() -> bool:
	return cabin_kpa() - kpa <= float(spec["equal_kpa"])

func in_vacuum() -> bool:
	return kpa <= float(spec["vacuum_kpa"])

func pressure_share() -> float:
	return kpa / cabin_kpa()

func state() -> String:
	if outer > 0.0 or outer_goal == OPEN:
		return "OUTER_OPEN" if outer >= 1.0 and outer_goal == OPEN else "OUTER_OPENING" if outer_goal == OPEN else "OUTER_CLOSING"
	if inner > 0.0 or inner_goal == OPEN:
		return "INNER_OPEN" if inner >= 1.0 and inner_goal == OPEN else "INNER_OPENING" if inner_goal == OPEN else "INNER_CLOSING"
	if filling:
		return "CABIN" if kpa >= cabin_kpa() else "FILLING"
	return "VACUUM" if kpa <= 0.0 else "VENTING"

func open_inner() -> String:
	if outer > 0.0 or outer_goal == OPEN:
		return "The outer hatch is open: the inner one stays locked."
	if not at_cabin_pressure():
		return "The inner hatch stays locked until the chamber has cabin pressure (%.0f of %.0f kPa)." % [kpa, cabin_kpa()]
	inner_goal = OPEN
	return ""

func shut_inner() -> void:
	inner_goal = SHUT

func open_outer() -> String:
	if inner > 0.0 or inner_goal == OPEN:
		return "The inner hatch is open: the outer one stays locked."
	if not in_vacuum():
		return "The outer hatch stays locked until the chamber is empty (%.0f kPa)." % kpa
	outer_goal = OPEN
	fill_once_shut = false
	return ""

func shut_outer(then_fill := false) -> void:
	outer_goal = SHUT
	fill_once_shut = then_fill

func vent() -> String:
	if inner > 0.0 or inner_goal == OPEN:
		return "Shut the inner hatch first."
	filling = false
	return ""

func fill() -> String:
	if outer > 0.0 or outer_goal == OPEN:
		return "Shut the outer hatch first."
	filling = true
	return ""

func step(dt: float) -> void:
	var swing := dt / float(spec["hatch_moves_s"])
	inner = move_toward(inner, float(inner_goal), swing)
	outer = move_toward(outer, float(outer_goal), swing)
	if fill_once_shut and outer <= 0.0:
		fill_once_shut = false
		filling = true
	if outer <= 0.0 and inner <= 0.0:
		kpa = move_toward(kpa, cabin_kpa() if filling else 0.0, cabin_kpa() * dt / float(spec["cycle_s"]))
	var now := state()
	if now != _was:
		_was = now
		reached.emit(now)

func record() -> Dictionary:
	return {"kpa": kpa, "inner": inner, "outer": outer, "filling": filling, "inner_goal": inner_goal, "outer_goal": outer_goal,
		"fill_once_shut": fill_once_shut}

## Takes back a kept state; one that breaks the interlocks is refused and the chamber starts shut at cabin pressure.
func restore(kept: Dictionary) -> bool:
	var pressure := float(kept.get("kpa", cabin_kpa()))
	var inner_ajar: bool = float(kept.get("inner", 0.0)) > 0.0 or int(kept.get("inner_goal", SHUT)) == OPEN
	var outer_ajar: bool = float(kept.get("outer", 0.0)) > 0.0 or int(kept.get("outer_goal", SHUT)) == OPEN
	if inner_ajar and outer_ajar or outer_ajar and pressure > float(spec["vacuum_kpa"]) or inner_ajar and cabin_kpa() - pressure > float(spec["equal_kpa"]):
		return false
	kpa = clampf(pressure, 0.0, cabin_kpa())
	inner = clampf(float(kept.get("inner", 0.0)), 0.0, 1.0)
	outer = clampf(float(kept.get("outer", 0.0)), 0.0, 1.0)
	filling = bool(kept.get("filling", true))
	inner_goal = int(kept.get("inner_goal", SHUT))
	outer_goal = int(kept.get("outer_goal", SHUT))
	fill_once_shut = bool(kept.get("fill_once_shut", false))
	_was = state()
	return true
