# MA Tefer Godot bridge
Three logical nodes: Slack (01), GitHub #18 (02), SendMessage (04).
The initial readback snapshot is known/pass 03, unknown 04. The Godot signal
updates a mask only upon explicit input. This is a local state model, not a
live network connector; no automatic forwarding, permissions, or FUSE changes.
The smoke test uses synthetic receipts for 07 and failure; these never count
as actual SendMessage evidence.
Run: godot --headless --path . --script smoke.gd
