class_name WfSeenParts
extends RefCounted
## Draws only the ship parts that can be seen from where the eye is (lists baked by tools/visibility.py). Every doubt draws everything:
## no file, another model, an eye outside the baked places, a cut-open or remote picture. A part left out moves to a layer no camera
## draws, so its lamps, colliders, mechanisms, animation and picking stay as they are. WfSeenShip decides when.

const FILE := "res://generated/wf_seen_parts.json"
const FORMAT := 1
const UNSEEN_LAYER := 1 << 25
const EVERYTHING := -1
const DEEPEST_NEAR_M := 0.1

var why_everything := "not attached"
var shown_list := EVERYTHING
var parts_moved := 0

var _spec := {}
var _bits := PackedByteArray()
var _row_bytes := 0
var _grids: Array = []
var _items := {}
var _layers := {}
var _hidden := {}
var _pushed_out := {}                     # the front layers and what stands behind them: seen from the helm once they are out

static func model_key(manifest: Dictionary) -> String:
	var names := PackedStringArray()
	for record in manifest.get("nodes", []):
		names.append("%s|%s|%s" % [record["node"], record.get("frame", ""), record.get("closure", "")])
	for field in ["spec_hash", "source_map_hash", "triangles"]:
		names.append(str(manifest.get(field, "")))
	return "\n".join(names).sha256_text()

func open(manifest: Dictionary, spec: Dictionary) -> bool:
	_spec = {}
	if spec.is_empty():
		return _fails("no lists in the package")
	if int(spec.get("format", 0)) != FORMAT:
		return _fails("lists of another format")
	if str(spec.get("model_key", "")) != model_key(manifest):
		return _fails("lists of another ship model")
	var nodes: Array = manifest.get("nodes", [])
	_row_bytes = (nodes.size() + 7) / 8
	var lists := int(spec["lists"])
	_bits = _unpacked(spec["bits"], lists * _row_bytes)
	if _bits.size() != lists * _row_bytes:
		return _fails("damaged lists")
	_grids = []
	for g in spec["grids"]:
		var size: Array = g["size"]
		var cells := _unpacked(g["cells"], int(size[0]) * int(size[1]) * int(size[2]) * 2)
		if cells.size() != int(size[0]) * int(size[1]) * int(size[2]) * 2:
			return _fails("damaged grid")
		_grids.append({"frame": g["frame"], "from": Vector3(g["from"][0], g["from"][1], g["from"][2]), "size": Vector3i(size[0], size[1], size[2]),
			"voxel_m": float(g["voxel_m"]), "cells": cells})
	_spec = spec
	why_everything = ""
	return true

func _fails(why: String) -> bool:
	why_everything = why
	return false

static func _unpacked(text: String, bytes: int) -> PackedByteArray:
	return Marshalls.base64_to_raw(text).decompress(bytes, FileAccess.COMPRESSION_DEFLATE)

static func load_spec(path := FILE) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var spec = JSON.parse_string(FileAccess.get_file_as_string(path))
	return spec if spec is Dictionary else {}

func forget_the_ship() -> void:
	_items = {}
	_layers = {}
	_hidden = {}
	_pushed_out = {}
	shown_list = EVERYTHING

func attach(ship: Node, manifest: Dictionary) -> void:
	everything()
	forget_the_ship()
	if _spec.is_empty():
		return
	var index := {}
	for i in manifest["nodes"].size():
		if _listed(int(_spec["managed_list"]), i):
			index[str(manifest["nodes"][i]["node"])] = i
			if "Assembly_FORWARD_SHIELD" in manifest["nodes"][i]["lineage"]:
				_pushed_out[i] = true
	for item: GeometryInstance3D in ship.find_children("WF_*", "GeometryInstance3D", true, false):
		var i: int = index.get(str(item.name).get_slice(".", 0), -1)
		if i >= 0:
			_items[i] = _items.get(i, []) + [item]
			_layers[item] = item.layers

func _listed(list: int, part: int) -> bool:
	return _bits[list * _row_bytes + (part >> 3)] & (1 << (part & 7)) != 0

## `frames`: the walk's pivots {id: {node, rest}}; the lists are kept in the frame that carries the eye.
func list_at(eye_world: Vector3, frames: Dictionary, near_m := 0.03) -> int:
	if _spec.is_empty() or near_m > DEEPEST_NEAR_M:
		return EVERYTHING
	for g in _grids:
		var frame: Dictionary = frames.get(g["frame"], {})
		if frame.is_empty():
			continue
		var at: Vector3 = (frame["node"] as Node3D).global_transform.affine_inverse() * eye_world + (frame["rest"] as Vector3)
		var cell := Vector3i(((at - g["from"]) / g["voxel_m"]).floor())
		var size: Vector3i = g["size"]
		if cell.x < 0 or cell.y < 0 or cell.z < 0 or cell.x >= size.x or cell.y >= size.y or cell.z >= size.z:
			continue
		var list: int = g["cells"].decode_u16(2 * (cell.x + size.x * (cell.y + size.y * cell.z)))
		if list > 0:
			return list - 1
	return EVERYTHING

## The helm: one list for every eye outside the box round the whole ship, in every direction and at every distance.
func list_outside(eye_in_ship: Vector3) -> int:
	if _spec.is_empty():
		return EVERYTHING
	var box: Array = _spec["outside_box_m"]
	return EVERYTHING if AABB(Vector3(box[0], box[1], box[2]), Vector3(box[3], box[4], box[5])).has_point(eye_in_ship) else int(_spec["outside_list"])

func contains(list: int, part: int) -> bool:
	return list == EVERYTHING or not _listed(int(_spec["managed_list"]), part) or _listed(list, part)

func show_only(list: int) -> void:
	parts_moved = 0
	if list == shown_list:
		return
	shown_list = list
	for part: int in _items:
		var seen := list == EVERYTHING or _listed(list, part) or list == int(_spec["outside_list"]) and _pushed_out.has(part)
		if seen == not _hidden.has(part):
			continue
		parts_moved += 1
		for item: GeometryInstance3D in _items[part]:
			if seen:
				item.layers = _layers[item]
			else:
				_layers[item] = item.layers
				item.layers = UNSEEN_LAYER
		if seen:
			_hidden.erase(part)
		else:
			_hidden[part] = true

func left_out() -> int:
	return _hidden.size()

func everything() -> void:
	show_only(EVERYTHING)
