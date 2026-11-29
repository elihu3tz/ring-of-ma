# THE THING — Julia normalized spherical volume kernel (not asteroid body volumes)
using Base.Threads
using TOML
using SHA
using Printf

const NLAT = 6
const NLON = 7
const NRAD = 8
const R = 1.0
const DPHI = 2pi / NLON

# Equal solid-angle latitude bands in μ=sin(latitude), equal-volume radial shells.
mu = collect(range(-1.0, 1.0; length=NLAT+1))
r = [R*cbrt(k/NRAD) for k in 0:NRAD]
theta = collect(range(0.0, 2pi; length=NLON+1))
volume(r0,r1,mu0,mu1,phi0,phi1) = (r1^3-r0^3)/3 * (mu1-mu0) * (phi1-phi0)
exact = zeros(NLAT,NLON,NRAD)
midpoint = similar(exact)
workers = zeros(Int,NLON)
@threads :static for j in 1:NLON
    workers[j] = threadid()
    for i in 1:NLAT, k in 1:NRAD
        exact[i,j,k] = volume(r[k],r[k+1],mu[i],mu[i+1],theta[j],theta[j+1])
        mid = (r[k]+r[k+1])/2
        midpoint[i,j,k] = mid^2*(r[k+1]-r[k])*(mu[i+1]-mu[i])*(theta[j+1]-theta[j])
    end
end
sphere = 4pi*R^3/3
residual = sum(exact)-sphere
mse = sum((midpoint.-exact).^2)/length(exact)
rmse = sqrt(mse)
@assert isapprox(sum(exact), sphere; atol=1e-12)
@assert maximum(exact)-minimum(exact) < 1e-14

# Read the pinned 42-body JPL snapshot; source CSV has simple, comma-free fields.
source = joinpath(@__DIR__, "asteroids.csv")
rows = [split(line,',') for line in readlines(source)[2:end] if !isempty(strip(line))]
@assert length(rows)==42 && all(length(x)==12 for x in rows)
@assert all(x[5]=="2026-11-29T00:00:00 TDB" && x[12]=="OBSERVED_EPHEMERIS" for x in rows)
positions = [parse.(Float64,x[6:8]) for x in rows]
radii = [sqrt(sum(abs2,p)) for p in positions]
rmax = maximum(radii)
# Geometry is separate from semantic assignment; normalized physical radial distance.
occupied = Dict{Tuple{Int,Int,Int},Vector{String}}()
assignments = []
for q in 1:42
    x = rows[q]
    rr = radii[q]/rmax
    m = positions[q][3]/radii[q]
    phi = mod(atan(positions[q][2],positions[q][1]),2pi)
    i = clamp(searchsortedlast(mu,m),1,NLAT)
    j = clamp(searchsortedlast(theta,phi),1,NLON)
    k = clamp(searchsortedlast(r,rr),1,NRAD)
    push!(get!(occupied,(i,j,k),String[]),x[1])
    # contiguous six logical tasks per runtime; not a claim of physical location.
    push!(assignments,(slot=x[1],name=x[2],runtime=(q-1)÷6+1,task=(q-1)%6+1,cell=(i,j,k),radius_normalized=rr))
end
@assert sum(length,values(occupied))==42
@assert all(count(a->a.runtime==j,assignments)==6 for j in 1:7)

# 861 pair distances, separate from volume integration.
distances = zeros(42,42)
@threads :static for w in 1:7
    for i in (6*(w-1)+1):(6*w), j in (i+1):42
        i<j || continue
        d=sqrt(sum(abs2,positions[i].-positions[j]))
        distances[i,j]=distances[j,i]=d
    end
end
pairs = [distances[i,j] for i in 1:42 for j in i+1:42]
@assert length(pairs)==861 && all(>(0),pairs)

# Arc at normalized radius 1; not a straight chord or physical antenna.
arc = R*DPHI
chord = 2R*sin(DPHI/2)
sagitta = R*(1-cos(DPHI/2))
@assert arc > chord
# 85/15 means radial span unless separately defined as volume allocation.
inner_radial = .85
inner_volume_fraction = inner_radial^3
inner_radius_for_85_volume = cbrt(.85)
@assert isapprox(inner_volume_fraction+(1-inner_volume_fraction),1.0)

# Export logical obligations, exact volumes and approximation residuals.
open(joinpath(@__DIR__,"cells.csv"),"w") do io
    println(io,"lat_band,arc_sector,radial_shell,r_inner,r_outer,mu_lower,mu_upper,theta_lower_rad,theta_upper_rad,volume_normalized,midpoint_residual,occupied_anchors")
    for j in 1:NLON,i in 1:NLAT,k in 1:NRAD
        names=join(get(occupied,(i,j,k),String[]),";")
        println(io,join((i,j,k,r[k],r[k+1],mu[i],mu[i+1],theta[j],theta[j+1],exact[i,j,k],midpoint[i,j,k]-exact[i,j,k],names),','))
    end
end
open(joinpath(@__DIR__,"anchor-cells.csv"),"w") do io
    println(io,"slot,asteroid,runtime,task,lat_band,arc_sector,radial_shell,normalized_radius,asteroid_volume")
    for a in assignments
        println(io,join((a.slot,a.name,a.runtime,a.task,a.cell...,a.radius_normalized,"NULL"),','))
    end
end
arc_comparisons=[Dict("divisions"=>n,"angle_deg"=>360.0/n,"arc_length"=>2pi/n,"chord_length"=>2sin(pi/n),"sagitta"=>1-cos(pi/n)) for n in (6,7,8)]
@assert all(a["arc_length"]>a["chord_length"] for a in arc_comparisons)
summary=Dict(
 "schema"=>"THE_THING/MA_VOLUME/1",
 "source_sha256"=>bytes2hex(sha256(read(source))),
 "units"=>"normalized radius cubed; not km3 asteroid body volumes",
 "epoch_tdb"=>"2026-11-29T00:00:00 TDB",
 "shape"=>[NLAT,NLON,NRAD],"cells"=>length(exact),"anchors"=>42,
 "logical_runtimes"=>7,"tasks_per_runtime"=>6,"julia_threads"=>nthreads(),"worker_ids"=>workers,
 "occupied_cells"=>length(occupied),"unknown_asteroid_volumes"=>42,
 "sphere_volume"=>sphere,"sum_exact"=>sum(exact),"conservation_residual"=>residual,
 "equal_cell_volume"=>sphere/length(exact),"sum_midpoint"=>sum(midpoint),
 "quadrature_mse"=>mse,"quadrature_rmse"=>rmse,
 "arc_comparisons"=>arc_comparisons,
 "arc_angle_deg"=>rad2deg(DPHI),"arc_length_at_r1"=>arc,"chord_length_at_r1"=>chord,"sagitta_at_r1"=>sagitta,
 "normalized_physical_radius_reference_au"=>rmax,
 "pair_count"=>length(pairs),"pair_distance_min_au"=>minimum(pairs),"pair_distance_max_au"=>maximum(pairs),
 "radial_85_inner_volume_fraction"=>inner_volume_fraction,"radial_85_outer_volume_fraction"=>1-inner_volume_fraction,
 "radius_if_inner_volume_85"=>inner_radius_for_85_volume,
 "status"=>"PASS","current_changed"=>false)
open(joinpath(@__DIR__,"result.toml"),"w") do io
    TOML.print(io,summary;sorted=true)
end
println("PASS ",length(exact)," cells / 42 anchors / 861 pairs; ",nthreads()," Julia threads; ",length(occupied)," occupied cells")
@printf("V=%.15f; residual=%.3g; RMSE=%.8g\n",sum(exact),residual,rmse)
