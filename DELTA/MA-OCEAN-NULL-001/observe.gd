extends SceneTree

func _initialize():
    call_deferred("check_scene")

func check_scene():
    var v = Vector3(3.0, 4.0, 5.0)
    var n = Vector3(0.0, 0.0, 1.0)
    var normal = v.dot(n) * n
    var tangent = v - normal
    assert((tangent + normal).is_equal_approx(v))
    assert(is_zero_approx(tangent.dot(normal)))
    var sample: Dictionary = {"zero": 0, "missing": null, "empty": []}
    assert(sample.zero == 0 and sample.missing == null and sample.empty.is_empty())
    var node = Node3D.new()
    node.position = tangent
    var child = Node3D.new()
    child.position = normal
    node.add_child(child)
    root.add_child(node)
    assert(child.global_position.is_equal_approx(v))
    print("GODOT PASS: tangent/normal decomposition, missing/zero/empty, Node3D reconstruction")
    quit()
