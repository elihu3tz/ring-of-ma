extends RefCounted
## Project-local resource contract; no external mount or network loader.
const SOURCE := "res://sources.json"
const SOURCE_SHA256 := "05c5aaf799c1bd0c48dafeb82ff3dc8c5fc0505553e1c59c986f0366a2959012"

static func allows(path: String) -> bool:
	return path == SOURCE

static func read_source(path: String = SOURCE) -> Variant:
	if not allows(path):
		return null
	if not FileAccess.file_exists(SOURCE):
		return null
	if FileAccess.get_sha256(SOURCE) != SOURCE_SHA256:
		return null
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(SOURCE))
	if not parsed is Dictionary or parsed.get("schema") != "beeos/honey-projection/1":
		return null
	if not parsed.get("arcs") is Array or parsed["arcs"].size() != 64:
		return null
	var seen: Dictionary = {}
	var oid := RegEx.new()
	if oid.compile("^[0-9a-f]{40}$") != OK:
		return null
	for row: Variant in parsed["arcs"]:
		if not row is Dictionary:
			return null
		var id: int = int(row.get("cell", -1))
		if id < 0 or id >= 64 or seen.has(id):
			return null
		seen[id] = true
		if oid.search(str(row.get("godit_commit", ""))) == null or oid.search(str(row.get("godot_commit", ""))) == null:
			return null
		if row.get("projection") != "CNOT(.godot)":
			return null
		if row.get("source_status") != "UNOBSERVED" or row.get("value") != null:
			return null
	return parsed
