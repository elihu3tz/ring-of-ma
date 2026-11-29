# PYC reverse integrity run

A pinned read-only test of the 16 checked-hash CPython 3.12 sidecars at B commit 64710e5e3d05e2e92bb8948023fd84851544751a. Traverse bytecode entries in reverse manifest order, verifying SHA-256, byte length, magic, flags=3 and the eight-byte keyed source hash. Go implements SHA-256 and SipHash-1-3; Rust independently implements SipHash-1-3 and uses the system sha256sum for SHA-256. CPython importlib.util.source_hash independently confirms headers without loading marshal payloads or executing code. No PYC is regenerated, decompiled, or executed.

From this directory with an authorized checkout of the pinned B commit:

    python3.12 prepare.py /path/to/pinned-checkout LOCAL --ref 64710e5e3d05e2e92bb8948023fd84851544751a
    go run rust.go LOCAL/input.json
    rustc --edition=2024 -O reverse.rs -o /tmp/ma-rust-reverse
    /tmp/ma-rust-reverse LOCAL

LOCAL is ignored and is not exported. R/reticulate and GHC are unavailable on this runner; this is reverse integrity feedback, not runtime or host compatibility evidence. The checkout ref provided by the operator is an attribution; each manifest SHA independently binds actual bytes. No permissions or CURRENT changes.

## Node.jl: local marshal-only follow-up

After the previous fixture preparation has verified all PYC objects, isolate the raw marshal payloads from the 16-byte PYC headers. Julia scans the CPython 3.12 framing structurally, without constructing code objects, semantic opcode validation, decompilation, or execution. Only the marshal payload directory is supplied to Julia.

    python3.12 prepare_marshal.py LOCAL LOCAL/marshal-only
    julia --startup-file=no --history-file=no Node.jl LOCAL/marshal-only
    julia --startup-file=no --history-file=no test_node.jl LOCAL/marshal-only

Measured on Debian 13.7, Julia 1.10.14: 16/16 payloads and 5/5 additional assertions passed. The published result is an aggregate report of a local run, not a claim that the run happened on a GitHub Actions runner. Raw payloads and original source files in LOCAL are excluded from publication.
