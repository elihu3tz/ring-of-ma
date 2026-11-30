extends SceneTree

func _initialize():
	var m = JSON.parse_string(FileAccess.get_file_as_string("res://model.json"))
	assert(m.terrain.size() == 9)
	var counts = {"T": 0, "F": 0, "U": 0}
	for row in m.terrain:
		counts[row.value] += 1
		assert(row.color == {"T":"#3f9f6b","F":"#c0392b","U":"#e5b84c"}[row.value])
	assert(counts == {"T":6,"F":2,"U":1})
	print("SO terrain ", counts)
	quit(0)
