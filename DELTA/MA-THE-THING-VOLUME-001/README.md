# THE THING / MA volume
Run Julia 1.11+ with seven worker threads:
`julia --threads=7 volume.jl`
The 6×7×8 lattice is a normalized sphere, not a measured asteroid volume.
Latitude uses equal intervals of sin(latitude), longitude 7 equal arcs, radial
edges are cube roots of eight equal-volume cumulative fractions. Each cell has
equal volume; sparse occupancy is computed separately from the 42-body JPL
snapshot. Runtime assignment uses seven contiguous groups of six logical tasks.
The exact integration and midpoint comparison are independent of estimated
asteroid body volumes, which remain NULL. 85/15 radial span differs from volume
fraction. No actual routing, gravity coupling or site changes.
