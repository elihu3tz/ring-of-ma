extends RefCounted
## Project-local resource contract; no external mount or network loader.
const SOURCE := "res://sources.json"
const LC := "res://lc-links.json"
const LC_SHA256 := "21792c01e9d297e81607e4c9938d78524ec5ae2cbdce4aff016e26d1e744d1f7"
const SOURCE_SHA256 := "05c5aaf799c1bd0c48dafeb82ff3dc8c5fc0505553e1c59c986f0366a2959012"

static func allows(path: String) -> bool:
	return path == SOURCE or path == LC

static func read_source(path: String = SOURCE) -> Variant:
	if path != SOURCE:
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


static func read_links(cells: Array[Dictionary], path: String = LC) -> Variant:
	if path != LC or not FileAccess.file_exists(LC):
		return null
	if FileAccess.get_sha256(LC) != LC_SHA256:
		return null
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(LC))
	if not parsed is Dictionary or parsed.get("schema") != "beeos/lc-links/1":
		return null
	if not parsed.get("links") is Array or parsed["links"].size() != 192:
		return null
	var degree: Array[int] = []
	degree.resize(64)
	degree.fill(0)
	var seen: Dictionary = {}
	for link: Variant in parsed["links"]:
		if not link is Dictionary:
			return null
		var a: int = int(link.get("a", -1))
		var b: int = int(link.get("b", -1))
		if a < 0 or b >= 64 or a >= b:
			return null
		var key: String = "%d:%d" % [a, b]
		if seen.has(key):
			return null
		seen[key] = true
		if link.get("godot_a") != cells[a]["godot_commit"] or link.get("godot_b") != cells[b]["godot_commit"]:
			return null
		degree[a] += 1
		degree[b] += 1
	for d: int in degree:
		if d != 6:
			return null
	return parsed["links"]
