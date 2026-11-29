# MA runtime rules

- Godot volume: V/4; elapsed Earth: 3V/4. Default V = π when no total is supplied.
- Build and retain Python source. Prepare its genuine CPython 3.12 PYC manually before publishing an execution revision. GitHub workflows execute the prepared PYC only, without compilation, direct PY fallback, or extension renaming.
- JS workloads require a manually authored Julia equivalent before execution, with no automatic transpilation or JavaScript fallback.
- Godot's allocation is a model volume; generated runtime state is ignored under /LOCAL/godot/. It does not claim to physically absorb compiler work.
- Failures remain visible. Apply to existing and future repository-owned workloads.
