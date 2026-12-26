class_name WfSharedJson
extends RefCounted
## Reads the ship's large data packages from their compact form (tools/shared_json.py), in which every distinct value exists once and each
## place that uses it points at that one value. A package is read-only for every perspective, whichever form it came from. The JSON beside it
## is the authority: it is read instead when the compact file is missing, damaged or made from another JSON.

const MAGIC := "WFSHARED1"
const OBJECT := 1

static func exists(path: String) -> bool:
	return FileAccess.file_exists(path) or FileAccess.file_exists(_compact(path))

static func read(path: String) -> Variant:
	var package = _read_compact(path)
	if package != null:
		return package
	if not FileAccess.file_exists(path):
		push_error("%s: no readable package" % path)
		return null
	package = JSON.parse_string(FileAccess.get_file_as_string(path))
	_lock(package)
	return package

static func is_current(path: String) -> bool:
	var file := FileAccess.open(_compact(path), FileAccess.READ)
	return file != null and not _header(file, path).is_empty()

static func _compact(path: String) -> String:
	return path.get_basename() + ".shared"

static func _header(file: FileAccess, path: String) -> Dictionary:
	if file.get_line() != MAGIC:
		return {}
	var header = JSON.parse_string(file.get_line())
	if not header is Dictionary or file.get_length() - file.get_position() != header["values_bytes"] + header["words"] * header["word_bytes"]:
		return {}
	if FileAccess.file_exists(path) and FileAccess.get_sha256(path) != header["source_sha256"]:
		return {}
	return header

static func _read_compact(path: String) -> Variant:
	var file := FileAccess.open(_compact(path), FileAccess.READ)
	if file == null:
		return null
	var header := _header(file, path)
	if header.is_empty():
		push_warning("%s does not belong to its JSON; the JSON is read instead" % _compact(path))
		return null
	var values: Array = JSON.parse_string(file.get_buffer(int(header["values_bytes"])).get_string_from_utf8())
	var words := _words(file.get_buffer(int(header["words"] * header["word_bytes"])), int(header["word_bytes"]))
	var at := 0
	while at < words.size():
		var first := at + 2
		var after := first + words[at + 1]
		if words[at] == OBJECT:
			var object := {}
			for i in range(first, after, 2):
				object[values[words[i]]] = values[words[i + 1]]
			object.make_read_only()
			values.append(object)
		else:
			var list := []
			list.resize(after - first)
			for i in range(first, after):
				list[i - first] = values[words[i]]
			list.make_read_only()
			values.append(list)
		at = after
	return values.back()

static func _words(bytes: PackedByteArray, word_bytes: int) -> PackedInt32Array:
	if word_bytes == 4:
		return bytes.to_int32_array()
	var words := PackedInt32Array()
	words.resize(bytes.size() / 2)
	for i in words.size():
		words[i] = bytes.decode_u16(i * 2)
	return words

static func _lock(value: Variant) -> void:
	if value is Dictionary:
		value.values().map(_lock)
		value.make_read_only()
	elif value is Array:
		value.map(_lock)
		value.make_read_only()
