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

This API branch retains its existing PYC-only integrity mode; it does not claim R/GHC comparison.
