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
The project data loader accepts only the four pinned data resources and rejects
all other input paths. SHA-256 and schema are verified before rendering. This
is a project-level read contract, not an OS-level firewall or permission change.

## LC / MOS.FET
The sealed LC resource contains 192 undirected torus adjacencies (six per
cell). Every simulation tick produces one symbolic MOS.FET record per
adjacency, with both endpoint commit IDs. Unknown source projections remain
null; this is not a live R/Godot FET measurement. The headless
`--emit-mos-fet` mode exports current records on stdout. No external mount
or network loader was introduced.

## Go electrostatic model
From go-lc, run `go test ./...` and `go run .`. The standard-library model
produces 16 samples along a pi arc per LC link with normalized L=C=I0=1.
Each independent ideal oscillator has Q=sin(theta), I=cos(theta),
E_C=Q²/2, E_L=I²/2 and conserved total energy 0.5. No coupled-network
physics or real telemetry is inferred. Godot reads the pinned output and
uses a ping-pong traversal of the half arc for simulated emission. All live
source statuses remain UNOBSERVED. Regeneration requires updating the SHA-256
in mount_seal.gd and mount-seal.json if the resource bytes change.

## ELS
Go additionally generates honey.els (project-defined JSON), anchored to the inner and outer commit references in boundaries.json. Each link contributes half its energy to each endpoint; core and shell are equal projections, not two separate energies or physical transfer. Godot uses the shell cell energy for emission.
