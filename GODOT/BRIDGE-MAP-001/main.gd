extends Node3D

var model: Dictionary
var pets: Array[Node3D] = []
var selected := 0
var camera: Camera3D
var hud: Label
var zoom := 30.0
var yaw := 0.0
var center := Vector3.ZERO

func material(hex: String) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(hex)
	m.roughness = 0.9
	return m

func sphere(pos: Vector3, scale_v: Vector3, hex: String, parent: Node3D) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radius = 1.0
	mesh.height = 2.0
	node.mesh = mesh
	node.material_override = material(hex)
	node.position = pos
	node.scale = scale_v
	parent.add_child(node)
	return node

func label_3d(value: String, pos: Vector3, parent: Node3D) -> void:
	var tag := Label3D.new()
	tag.text = value
	tag.font_size = 32
	tag.pixel_size = 0.018
	tag.position = pos
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.modulate = Color("#213f44")
	tag.outline_modulate = Color("#ffffff")
	parent.add_child(tag)

func vec(p: Array) -> Vector3:
	return Vector3(float(p[0]), float(p[1]), float(p[2]))

func _ready() -> void:
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://model.json"))
	if not data is Dictionary:
		push_error("Missing model")
		get_tree().quit(1)
		return
	model = data
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(34, 24)
	ground.mesh = plane
	ground.material_override = material("#f0d9c6")
	add_child(ground)
	for item in model.terrain:
		var p := vec(item.position)
		var root := Node3D.new()
		root.name = item.id
		root.position = p
		add_child(root)
		var r: float = item.radius
		var h: float = item.height
		# Fixed synthetic shield-volcano contours, not real elevation data.
		for i in range(5):
			var t := float(i) / 5.0
			sphere(Vector3(0, h*t*0.62, 0), Vector3(r*(1-t*0.72),h*0.19,r*(1-t*0.72)),item.color,root)
		label_3d(str(item.get("anchor_id", ""))+" "+item.name+"\n"+item.role, Vector3(0,h+1.1,0),root)
	for item in model.pets:
		var pet := Node3D.new()
		pet.name = item.id
		pet.position = vec(item.position)
		add_child(pet)
		sphere(Vector3(0,0.65,0),Vector3(.38,.65,.38),item.color,pet)
		sphere(Vector3(0,1.40,0),Vector3(.42,.42,.42),item.color,pet)
		label_3d(item.label,Vector3(0,2.1,0),pet)
		pets.append(pet)
	var trace := load("res://MA-TRACE-001.tscn") as PackedScene
	if trace:
		var marker := trace.instantiate() as Node3D
		add_child(marker)
		marker.position = vec(model.observer.trace.position)
		label_3d("跡 · DOT / UNOBSERVED",Vector3(0,0.8,0),marker)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55,-30,0)
	sun.light_energy = 1.4
	add_child(sun)
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	add_child(camera)
	camera.current = true
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Label.new()
	hud.position = Vector2(22,18)
	hud.add_theme_font_size_override("font_size", 22)
	hud.add_theme_color_override("font_color",Color("#213f44"))
	layer.add_child(hud)
	update_camera()

func update_camera() -> void:
	camera.size = zoom
	camera.position = center + Vector3(sin(yaw)*25,28,cos(yaw)*25)
	camera.look_at(center)
	var p := pets[selected].position
	hud.text = "MA + ALEFBET  ·  SO TERRAIN 9\nPET: %s   x %.1f  z %.1f\nWASD move · Tab PET · +/- zoom · Q/E rotate\nLocal projection, not live presence" % [pets[selected].name,p.x,p.z]

func _process(delta: float) -> void:
	if pets.is_empty():
		return
	var d := Vector3.ZERO
	if Input.is_physical_key_pressed(KEY_W): d.z -= 1
	if Input.is_physical_key_pressed(KEY_S): d.z += 1
	if Input.is_physical_key_pressed(KEY_A): d.x -= 1
	if Input.is_physical_key_pressed(KEY_D): d.x += 1
	if d.length_squared() > 0:
		var p := pets[selected].position + d.normalized()*delta*5
		p.x = clampf(p.x,-15,15)
		p.z = clampf(p.z,-10,10)
		pets[selected].position = p
		update_camera()

func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo or pets.is_empty():
		return
	match event.keycode:
		KEY_TAB: selected = (selected+1)%pets.size()
		KEY_EQUAL, KEY_KP_ADD: zoom = maxf(8,zoom-2)
		KEY_MINUS, KEY_KP_SUBTRACT: zoom = minf(42,zoom+2)
		KEY_Q: yaw -= 0.2
		KEY_E: yaw += 0.2
		KEY_F: center = pets[selected].position
		_: return
	update_camera()
