extends Node3D

const ARC_VIEW = preload("res://arc_view.gd")
const MOUNT_SEAL = preload("res://mount_seal.gd")
const HONEY := Color("#eeb649")
const KNOWN := Color("#58aaa7")
const SELECTED := Color("#fff0a2")
var cells: Array[Dictionary] = []
var markers: Array[MeshInstance3D] = []
var graph: Node3D
var details: Label
var picker: OptionButton
var selected: int = 0
var lc_links: Array[Dictionary] = []
var encounters: Array[Dictionary] = []
var lc_tick: int = 0
var electro: Array = []
var els_frames: Array = []
var lc_info: Label
var camera: Camera3D
var yaw: float = 0.8

func is_honey(source_status: String, value: Variant) -> bool:
	return source_status == "UNOBSERVED" and value == null

func cnot(control: Variant, target: Variant) -> Variant:
	if control == null or target == null:
		return null
	return int(control) ^ int(target)

func _ready() -> void:
	var parsed: Variant = MOUNT_SEAL.read_source()
	if parsed == null:
		push_error("HONEY mount seal: source denied or integrity mismatch")
		get_tree().quit(2)
		return
	for entry: Variant in parsed["arcs"]:
		assert(entry is Dictionary)
		cells.append(entry)
	assert(cells.size() == 64)
	var links: Variant = MOUNT_SEAL.read_links(cells)
	if links == null:
		push_error("LC mount seal: resource denied or integrity mismatch")
		get_tree().quit(2)
		return
	for link: Variant in links:
		lc_links.append(link)
	var energy: Variant = MOUNT_SEAL.read_electro(lc_links)
	if energy == null:
		push_error("LC electrostatic resource denied")
		get_tree().quit(2)
		return
	electro = energy
	var els: Variant = MOUNT_SEAL.read_els(cells)
	if els == null:
		push_error("ELS resource denied")
		get_tree().quit(2)
		return
	els_frames = els
	run_lc_step()
	graph = Node3D.new()
	add_child(graph)
	var torus := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 1.9
	tm.outer_radius = 3.9
	tm.rings = 64
	tm.ring_segments = 32
	torus.mesh = tm
	torus.material_override = material(Color("#29464a"))
	graph.add_child(torus)
	for entry: Dictionary in cells:
		var id: int = int(entry["cell"])
		var q: int = id / 8
		var r: int = id % 8
		var u := TAU * float(q) / 8.0
		var v := TAU * float(r) / 8.0
		var normal := Vector3(cos(u) * cos(v), sin(v), sin(u) * cos(v))
		var position_on_torus := Vector3((2.9 + 1.0 * cos(v)) * cos(u), sin(v), (2.9 + 1.0 * cos(v)) * sin(u))
		var mesh := CylinderMesh.new()
		mesh.radial_segments = 6
		mesh.top_radius = 0.23
		mesh.bottom_radius = 0.23
		mesh.height = 0.15
		var marker := MeshInstance3D.new()
		marker.mesh = mesh
		marker.position = position_on_torus + normal * 0.11
		marker.quaternion = Quaternion(Vector3.UP, normal.normalized())
		marker.material_override = material(HONEY if is_honey(str(entry["source_status"]), entry["value"]) else KNOWN)
		graph.add_child(marker)
		markers.append(marker)
	camera = Camera3D.new()
	add_child(camera)
	camera.current = true
	update_camera()
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-45, -30, 0)
	light.light_energy = 1.6
	add_child(light)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("#0e171a")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color("#c5bfaa")
	env.environment.ambient_light_energy = 0.65
	add_child(env)
	build_ui()
	select_cell(0)
	if "--emit-mos-fet" in OS.get_cmdline_user_args():
		for record: Dictionary in encounters:
			print("MOSFET " + JSON.stringify(record))
		get_tree().quit()
		return
	if "--self-test" in OS.get_cmdline_user_args():
		assert(MOUNT_SEAL.allows("res://sources.json"))
		assert(not MOUNT_SEAL.allows("user://sources.json"))
		assert(not MOUNT_SEAL.allows("https://example.invalid/sources.json"))
		assert(not MOUNT_SEAL.allows("/external/sources.json"))
		assert(not MOUNT_SEAL.allows("res://other.json"))
		assert(MOUNT_SEAL.read_source("res://other.json") == null)
		assert(els_frames.size() == 16)
		assert(MOUNT_SEAL.read_els(cells, "user://honey.els") == null)
		assert(electro.size() == 192)
		assert(MOUNT_SEAL.read_electro(lc_links, "res://other.json") == null)
		for e: Dictionary in electro:
			for sample: Dictionary in e["samples"]:
				assert(absf(float(sample["total_energy_norm"]) - 0.5) < 0.000001)
		assert(markers.size() == 64)
		assert(lc_links.size() == 192 and encounters.size() == 192)
		for record: Dictionary in encounters:
			assert(record["status"] == "UNOBSERVED" and record["delta"] == null)
		assert(MOUNT_SEAL.read_links(cells, "res://other.json") == null)
		var missing: int = 0
		for item: Dictionary in cells:
			if is_honey(str(item["source_status"]), item["value"]):
				missing += 1
		assert(missing == 64)
		assert(not is_honey("OBSERVED", 0))
		assert(cnot(null, null) == null)
		assert(cnot(1, 0) == 1 and cnot(1, 1) == 0 and cnot(0, 1) == 1)
		print("HONEY PASS | 64/64 absent sources | CNOT U preserved | measured zero distinct | mount seal PASS | 192 LC → MOS.FET | Go LC energy PASS | ELS PASS")
		get_tree().quit()

func material(color: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 0.48
	return mat

func update_camera() -> void:
	camera.position = Vector3(8.8 * cos(yaw), 5.6, 8.8 * sin(yaw))
	camera.look_at(Vector3.ZERO)

func build_ui() -> void:
	var canvas := CanvasLayer.new()
	add_child(canvas)
	var panel := PanelContainer.new()
	panel.position = Vector2(18, 18)
	panel.custom_minimum_size = Vector2(360, 0)
	canvas.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 12)
	panel.add_child(box)
	var title := Label.new()
	title.text = "BEEOS  /  HONEY"
	title.add_theme_font_size_override("font_size", 24)
	box.add_child(title)
	var subtitle := Label.new()
	subtitle.text = "64 cells • torus • 1,191 bees\nAmber = no source communication (U)"
	box.add_child(subtitle)
	picker = OptionButton.new()
	for i in range(64):
		picker.add_item("Cell %02d" % i, i)
	picker.item_selected.connect(select_cell)
	box.add_child(picker)
	details = Label.new()
	details.custom_minimum_size = Vector2(335, 0)
	box.add_child(details)
	var arc := ARC_VIEW.new()
	arc.custom_minimum_size = Vector2(300, 140)
	box.add_child(arc)
	lc_info = Label.new()
	box.add_child(lc_info)
	var step := Button.new()
	step.text = "LC encounter step"
	step.pressed.connect(func(): lc_tick += 1; run_lc_step(); select_cell(selected))
	box.add_child(step)
	var rotate := Button.new()
	rotate.text = "Rotate torus"
	rotate.pressed.connect(func(): yaw += PI / 4.0; update_camera())
	box.add_child(rotate)

func select_cell(index: int) -> void:
	markers[selected].material_override = material(HONEY if is_honey(str(cells[selected]["source_status"]), cells[selected]["value"]) else KNOWN)
	selected = index
	markers[selected].material_override = material(SELECTED)
	var c: Dictionary = cells[index]
	var neighbors: PackedStringArray = []
	for link: Dictionary in lc_links:
		if int(link["a"]) == index:
			neighbors.append(str(link["b"]))
		elif int(link["b"]) == index:
			neighbors.append(str(link["a"]))
	lc_info.text = "LC neighbors: " + ", ".join(neighbors) + "\nMOS.FET events: %d · tick %d" % [encounters.size(), lc_tick]
	var phase_step: int = lc_tick % 30
	if phase_step > 15:
		phase_step = 30 - phase_step
	var sample: Dictionary = electro[0]["samples"][phase_step]
	var frame: Dictionary = els_frames[phase_step]
	for i in range(markers.size()):
		var marker: MeshInstance3D = markers[i]
		var glow: float = float(frame["shell_projection"][i]["energy"]["electric_norm"]) / 1.5
		var mat: StandardMaterial3D = marker.material_override
		mat.emission_enabled = true
		mat.emission = HONEY
		mat.emission_energy_multiplier = glow
	lc_info.text += "\nGo LC (synthetic): Q %.3f · I %.3f\nElectric %.3f · magnetic %.3f" % [sample["charge_norm"], sample["current_norm"], sample["electric_energy_norm"], sample["magnetic_energy_norm"]]
	lc_info.text += "\nELS core %.3f / shell %.3f" % [frame["core_energy"]["total_norm"], frame["shell_total"]["total_norm"]]
	details.text = "GODIT: %s\nGODOT: %s\nCNOT(.godot) → U\nπ arc · 16 samples\nWorkers: %d" % [str(c["godit_commit"]).left(12), str(c["godot_commit"]).left(12), int(c["workers"])]


func run_lc_step() -> void:
	encounters.clear()
	for link: Dictionary in lc_links:
		var a: Dictionary = cells[int(link["a"])]
		var b: Dictionary = cells[int(link["b"])]
		var delta: Variant = null
		var hold: Variant = null
		var status := "UNOBSERVED"
		if a["value"] != null and b["value"] != null and a["source_status"] == "OBSERVED" and b["source_status"] == "OBSERVED":
			delta = float(b["value"]) - float(a["value"])
			hold = absf(float(delta)) <= 0.05
			status = "OBSERVED"
		encounters.append({"schema":"beeos/lc-mos-fet/1","scope":"synthetic Godot adjacency","event_id":str(link["id"]) + ":" + str(lc_tick),"tick":lc_tick,"lc":link["id"],"godot_a":link["godot_a"],"godot_b":link["godot_b"],"delta":delta,"hold":hold,"status":status})
