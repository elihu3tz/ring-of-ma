extends SceneTree

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var world = load("res://main.tscn").instantiate()
	root.add_child(world)
	await process_frame
	var ok := true
	for anchor in ["ascraeus","pavonis","arsia","olympus","valles","MA","B","NULL","MA_TRACE_001"]:
		if not world.has_node(anchor):
			printerr("Missing node: ",anchor)
			ok = false
	if world.pets.size() != 3 or world.selected != 0:
		ok = false
	var tab := InputEventKey.new()
	tab.keycode = KEY_TAB
	tab.pressed = true
	world._unhandled_key_input(tab)
	if world.selected != 1:
		ok = false
	var before: float = world.camera.size
	var plus := InputEventKey.new()
	plus.keycode = KEY_EQUAL
	plus.pressed = true
	world._unhandled_key_input(plus)
	if world.camera.size >= before:
		ok = false
	var trace: Node = world.get_node_or_null("MA_TRACE_001")
	if not trace or trace.get_meta("event_id", "") != "MA-TRACE-001" or trace.get_meta("interpretation", "") != "UNOBSERVED":
		ok = false
	print("Godot semantic scene smoke: ", "PASS" if ok else "FAIL")
	quit(0 if ok else 1)
