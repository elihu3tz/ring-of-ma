# BeeOS Honey / CNOT

Godot 4 scene of a toroidal 8×8 bank. Amber hex markers represent missing
source communication; observed zero is not honey. Source and projection
commits are actual local Git commits in the sibling honey-godit.git bare
repository. The .coml file is a project-defined TOML-like arc contract;
arc.dot is standard Graphviz. CNOT(.godot) is a classical symbolic projection;
both unknown inputs remain unknown. No real runtime/agent telemetry is fabricated.

Run: godot --path honey-godot
Headless test: godot --headless --path honey-godot -- --self-test

## Mount seal
The project data loader accepts only the pinned res://sources.json and rejects
all other input paths. SHA-256 and schema are verified before rendering. This
is a project-level read contract, not an OS-level firewall or permission change.

## LC / MOS.FET
The sealed LC resource contains 192 undirected torus adjacencies (six per
cell). Every simulation tick produces one symbolic MOS.FET record per
adjacency, with both endpoint commit IDs. Unknown source projections remain
null; this is not a live R/Godot FET measurement. The headless
`--emit-mos-fet` mode exports current records on stdout. No external mount
or network loader was introduced.
