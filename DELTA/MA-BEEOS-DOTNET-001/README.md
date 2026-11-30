# BeeOS .NET mirror

API-authored C#/.NET 8 mirror of GitBee revision ae853201659cf6b4e74ec8f6f05cd8245d556215.
Not an agent spawn or a replacement for the independent BeeOS branch.

- 1,191 logical bees, exact C(35,2) / C(35,33) complementary u35 masks.
- 64 population cells (38 × 19 workers, 26 × 18 workers), queen additional.
- Separate 19-cell honeycomb / 42 adjacency graph, pi arc 16 samples,
  and decimal EPS gate with null distinct from zero.
- Three independent carrier TAR identities, not additional workers.
- Positional radix 85 is distinct from binary Base85 frames.

Run from the repository root:
`dotnet run --project DELTA/MA-BEEOS-DOTNET-001/BeeOS.csproj -- --repo .`
or use `--self-test` for the pure model. No args emits population JSONL.
The exported population is intended to match the pinned Python reference
byte-for-byte; SHA256 09561b51c8849274664eeb7cb1401c76c482b673ee202af3a412f1ba818bbda7 was calculated independently
from that reference. The .NET runtime was not available in the current
environment, so C# native compilation/execution remains unverified.
No live routing, runner operation, FUSE or access change.

## Parallel reverse stream

`dotnet run --project DELTA/MA-BEEOS-DOTNET-001/BeeOS.csproj -- --flow` emits 16 joined positions across the normalized shell. Two tasks model equal signed currents: +1 mA core-to-shell and -1 mA shell-to-core. Join by position, not simultaneous time; actual temporal synchronization and physical current are unobserved. Missing current remains null; measured zero is separate. The independent Python simulation passed 16 position checks; .NET native runtime remains unavailable.

## Spherical shell CFD-style benchmark

`--cfd` runs a finite-volume radial continuity and 16-step first-order upwind tracer benchmark. The 42 angular sectors are 6 equal-sine-latitude bands × 7 equal longitude arcs; 8 equal-volume radial layers give 336 cells. 21 sectors flow each way, with normalized total flux 1 per direction (the symbolic 1 mA label is not a fluid-unit conversion). The idealized inner and outer radii are sqrt(0.1) and 1, based on the earlier surface-area ratio, not Mars physical geometry or archive sizes. Boundaries are exchange surfaces, not impermeable walls. No angular flux or pressure/momentum solve; the benchmark checks conservation for a prescribed divergence-free radial field. JavaScript independent calculation verified continuity and tracer mass conservation; .NET native run remains unverified. See shell-cfd-result.json.
