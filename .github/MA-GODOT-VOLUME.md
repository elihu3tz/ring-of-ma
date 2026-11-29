# MA runtime rules

- Godot volume: V/4; elapsed Earth: 3V/4. Default V = π when no total is supplied.
- Build and retain Python source. Prepare its genuine CPython 3.12 PYC manually before publishing an execution revision. GitHub workflows execute the prepared PYC only, without compilation, direct PY fallback, or extension renaming.
- JS workloads require a manually authored Julia equivalent before execution, with no automatic transpilation or JavaScript fallback.
- Godot's allocation is a model volume; generated runtime state is ignored under /LOCAL/godot/. It does not claim to physically absorb compiler work.
- Failures remain visible. Apply to existing and future repository-owned workloads.

## Blocking law

For each GitHub run observation, a confirmed admission or execution block is represented in the existing Godot allocation, V/4. No extra volume is added. Earth elapsed retains 3V/4 as a model allocation, not a claim of actual runtime. A blocked run remains blocked/failed; no permission, billing, CI status, or FUSE change. Since a pre-run admission block cannot execute workflow steps, record it with the read-only external observer `scripts/ma_godot_block.sh RUN_ID`. Generated observations are ignored under LOCAL/godot/; only explicitly published evidence is tracked.
