# Node.jl host binding

The GitHub Actions jobs target the self-hosted label `node-jl`. Julia is the
coordinator, not an operating system. A registered, online runner bearing that
label is required; no hosted OS fallback is configured. Runner registration is
not performed by this commit.

Host prerequisites: Julia 1.11+, CPython 3.12, R 4.4 with reticulate, GHC 9.6.7,
Git and the GitHub runner's default shell. For integrity, R launches the existing
checked PYC files; GHC is a separate process, and Node compares their observation
lines. Archive mode verifies SHA256 and replays the existing bundle. The 25%
Godot allocation and independent DOT decision remain unchanged. No changes to
CURRENT or access. Automatic jobs are restricted to trusted main pushes;
pull-request execution on this persistent host is not enabled.

## Embedded R

Node.jl now loads libR via RCall, and calls reticulate inside the same Julia process. R 4.4 shared library and reticulate must exist on the registered host; R is not bundled in Julia. The NodeRuntime project declares RCall. The manual MA Node Julia embedded R workflow checks an embedded R calculation and then compares R-hosted PYC with GHC. The separate existing Zig-only CI remains independent. No runtime success is claimed prior to runner evidence.

### libdyn.so

`libdyn.c` implements ABI 1: normalized sphere area/volume and 25/75 volume allocation. The ELF shared object is built on the node and ignored by `scripts/NodeRuntime/.gitignore`; it is loaded through R `dyn.load` inside Julia's embedded R. The R smoke verifies the ABI, sphere and allocation. The native C and R pointer ABI passed local ctypes probes; actual RCall execution remains unverified. Requires an ELF-compatible host with C compiler.
