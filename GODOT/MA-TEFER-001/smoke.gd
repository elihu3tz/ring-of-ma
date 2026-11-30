extends SceneTree
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var bridge = load("res://bridge.tscn").instantiate()
	root.add_child(bridge)
	if bridge.known != 3 or bridge.passed != 3:
		quit(1)
		return
	if bridge.observe(4,"T","wrong","synthetic") or bridge.observe(4,"U",bridge.NONCE,"unknown"):
		quit(2)
		return
	if not bridge.observe(4,"T",bridge.NONCE,"SYNTHETIC TEST ONLY"):
		quit(3)
		return
	if bridge.passed != 7 or bridge.observe(4,"T",bridge.NONCE,"SYNTHETIC TEST ONLY"):
		quit(4)
		return
	if not bridge.observe(4,"F",bridge.NONCE,"SYNTHETIC FAILURE TEST") or bridge.known != 7 or bridge.passed != 3:
		quit(5)
		return
	print("PASS: observed 03; synthetic closure 07; duplicate, unknown, wrong nonce and failure handled")
	quit(0)
