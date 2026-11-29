extends SceneTree

func _initialize() -> void:
	var cases = [0.0, 1.0, PI, 100.0]
	for volume in cases:
		var allocation = volume * 0.25
		print("HONEYCOMB_SYNTHETIC " + JSON.stringify({"volume": volume, "godot_allocation": allocation}))
	quit()
