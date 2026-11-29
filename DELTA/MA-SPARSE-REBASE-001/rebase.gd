extends SceneTree

const AU = [0.39,0.72,1.0,1.52,2.8,5.2,9.58,19.2,30.05,39.24]
const NAMES = ["Mercury","Venus","Earth","Mars","Ceres","Jupiter","Saturn","Uranus","Neptune","Pluto"]
func project(r: float, theta: float, base: float) -> Dictionary:
    var k = base / 100.0
    if r <= 2.8:
        return {"x":85.0*r/2.8*k, "y":0.0, "s":85.0*r/2.8*k, "phase":null, "flag":0}
    var d = 15.0*(1.0-2.8/r)
    var p = 1.5*theta
    return {"x":(85.0+d*cos(p))*k, "y":d*sin(p)*k, "s":(85.0+d)*k, "phase":p, "flag":32768}
func _initialize():
    call_deferred("run")
func run():
    var scene = Node3D.new()
    root.add_child(scene)
    var results: Array = []
    var theta = PI * 9810.429 / 14000.0
    for base in [20.0,100.0,500.0]:
        var group = Node3D.new()
        scene.add_child(group)
        var err = 0.0
        for i in range(AU.size()):
            var p = project(AU[i],theta,base)
            var ref = project(AU[i],theta,100.0)
            var node = Node3D.new()
            node.name = NAMES[i]
            group.add_child(node)
            node.position = Vector3(p.x,p.y,0)
            node.set_meta("anchor_id",NAMES[i])
            node.set_meta("phase_observed",p.phase != null)
            node.set_meta("zone_flag",p.flag)
            var recovered = node.position * (100.0/base)
            err = max(err,recovered.distance_to(Vector3(ref.x,ref.y,0)))
            results.append({"base":base,"anchor":NAMES[i],"au":AU[i],"projection":p})
        assert(err<0.0001)
        assert(group.get_child_count()==10)
        print("BASE ",base," anchors=10 max Godot Vector3 roundtrip error=",err)
    var f = FileAccess.open("res://godot-result.json",FileAccess.WRITE)
    f.store_string(JSON.stringify(results,"  "))
    f.close()
    assert(project(2.8,theta,100).phase==null)
    assert(project(2.800000001,theta,100).flag==32768)
    print("PASS: sparse anchor IDs, rebase, boundary NULL and flag")
    quit()
