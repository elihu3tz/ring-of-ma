# MA FET API — channel handoff

The channel owns GODOT/godot.so; API owns R/libdyn.so. Each publishes one
projection in the JSONL input contract, with the same event ID, frame,
pinned model commit, quantity and unit. An unobserved projection uses
status UNOBSERVED and value null; measured zero is numerical zero.

`python3 fet_api.py < example.jsonl` compares the projections without
loading either shared library. The sample is synthetic, not evidence of
Godot execution. The same frame uses the common model commit, not each
engine's implementation revision. The FET residual is drain minus source.
No FUSE, CURRENT, or access changes.

`python3 -m unittest -v test_fet_api.py`: local synthetic tests passed 8/8.

The seventh test reverses the input order (Godot → R). The signed residual
changes sign, while MATCH/RESIDUAL and missing information retain their meaning.

The eighth assert pins the real GitHub run observation in run-evidence.json: queued, no steps, no numerical output. It therefore requires UNOBSERVED, not a successful execution. The Godot bypass is the inclusive numerical deadband [-0.05,+0.05], width 0.10; activation is null until a same-frame delta exists. It does not alter MATCH/RESIDUAL, FUSE, or permissions.
