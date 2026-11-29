# THE THING — Cartesian / spherical geometry executable
The assembly uses GNU Intel syntax (.byte is the GAS equivalent of NASM db),
with the same x86-64 geometry and Win64/System V ABI adapters. C validates input,
prints the results and runs independent reference checks. U+FFFD is a separate
three-byte UTF-8 marker; undefined angles are NaN and status bits, not text.
The ring torus has major radius r and minor radius r/2. Cube and 4-cube have
edge 2r; 4-ball radius r. Finite inputs only, abs <= 1e50.
Units are arbitrary consistent coordinate length; 3D and 4D measures are distinct.
Build on Linux x86-64 with GCC and Zig 0.15.2:
```sh
bash build.sh
out/the_thing.exec --test
out/the_thing.exec 3 4 0
```
Windows: run the cross-built the_thing.exe in PowerShell or cmd. The Windows
binary is cross-built; native Windows execution has not been verified here.
GitHub Actions runs the repository's 25% Godot allocation immediately after
checkout before the workload. Generated executables are uploaded as artifacts,
not force-added to Git (the repository ignores *.exe).
