module Node64

using Test
const N = 64
const NBEES = 1190
const EPS = 0.05
const TOL = 1e-12
const RUNTIME_SOURCE = "R/libdyn.so"
const RUNTIME_DRAIN = "GODOT/godot.so"

function cells()
    first = 0
    return [begin
        n = div(NBEES,N) + (i < rem(NBEES,N) ? 1 : 0)
        cell = (id=i, q=i%8, r=i÷8, first=first, last=first+n-1,
                count=n, queen=i==0)
        first += n
        cell
    end for i in 0:N-1]
end

function neighbors(id::Int)
    q,r = id%8,id÷8
    return [8*(r+dr)+q+dq for (dq,dr) in ((1,0),(-1,0),(0,1),(0,-1),(1,-1),(-1,1))
            if 0<=q+dq<8 && 0<=r+dr<8]
end

# The two FET projections carry the same event, frame, commit, quantity and unit.
function projection(runtime, event, frame, commit, value)
    @assert runtime in (RUNTIME_SOURCE,RUNTIME_DRAIN)
    @assert !isempty(event) && !isempty(frame) && occursin(r"^[0-9a-f]{40}$",commit)
    @assert ismissing(value) || (value isa Real && isfinite(value) && value>=0)
    (runtime=runtime,event=event,frame=frame,commit=commit,
     quantity="godot_volume_allocation",unit="normalized_volume",value=value)
end

function fet(source, drain)
    @assert (source.runtime,drain.runtime) in ((RUNTIME_SOURCE,RUNTIME_DRAIN),(RUNTIME_DRAIN,RUNTIME_SOURCE))
    keys=(:event,:frame,:commit,:quantity,:unit)
    if any(k->getproperty(source,k)!=getproperty(drain,k),keys)
        return (status="FRAME_MISMATCH",delta=missing,hold=missing)
    elseif ismissing(source.value) || ismissing(drain.value)
        return (status="UNOBSERVED",delta=missing,hold=missing)
    end
    delta=drain.value-source.value
    (status=abs(delta)<=TOL ? "MATCH" : "RESIDUAL",delta=delta,hold=abs(delta)<=EPS+TOL)
end

function bank(source, drain)
    @assert length(source)==N && length(drain)==N
    [merge(c,(result=fet(source[c.id+1],drain[c.id+1]),)) for c in cells()]
end

# JSONL bridge: {"cell": 0..63, "projection": <FET API projection>}.
function wire(path)
    source=Any[missing for _ in 1:N]
    drain=Any[missing for _ in 1:N]
    for line in eachline(path)
        isempty(strip(line)) && continue
        row=JSON3.read(line)
        id=Int(row.cell)
        @assert 0<=id<N
        p=row.projection
        @assert p.schema=="ring-of-ma/fet-projection/1"
        @assert p.quantity=="godot_volume_allocation" && p.unit=="normalized_volume"
        @assert p.status in ("OBSERVED","UNOBSERVED")
        @assert (p.status=="UNOBSERVED") == (p.value===nothing)
        value=p.value===nothing ? missing : p.value
        x=projection(String(p.runtime),String(p.event_id),String(p.frame),String(p.commit),value)
        dest=x.runtime==RUNTIME_SOURCE ? source : drain
        @assert ismissing(dest[id+1])
        dest[id+1]=x
    end
    for c in cells()
        a,b=source[c.id+1],drain[c.id+1]
        result=ismissing(a)||ismissing(b) ? (status="UNOBSERVED",delta=missing,hold=missing) : fet(a,b)
        println(JSON3.write((cell=c.id,members=c.count,status=result.status,
             delta=ismissing(result.delta) ? nothing : result.delta,
             hold=ismissing(result.hold) ? nothing : result.hold)))
    end
end

function run(args=String[])
    c=cells()
    @assert sum(x.count for x in c)==NBEES
    @assert count(x->x.count==19,c)==38 && count(x->x.count==18,c)==26
    @assert all(i in neighbors(j) for i in 0:63 for j in neighbors(i))
    commit="fafffe333b326c9dc9b158e4c4eec58a8bfeab2a"
    source=[projection(RUNTIME_SOURCE,"MA-NODE64","cell-"*string(i),commit,missing) for i in 0:63]
    drain=[projection(RUNTIME_DRAIN,"MA-NODE64","cell-"*string(i),commit,missing) for i in 0:63]
    if args==["--self-test"]
        @test all(x.result.status=="UNOBSERVED" for x in bank(source,drain))
        for d in (-0.051,-0.05,0.0,0.05,0.051)
            a=projection(RUNTIME_SOURCE,"test","cell-0",commit,1.0)
            b=projection(RUNTIME_DRAIN,"test","cell-0",commit,1.0+d)
            @test isapprox(fet(a,b).delta,d;atol=TOL)
            @test fet(a,b).hold==(abs(d)<=EPS)
            @test isapprox(fet(a,b).delta,-fet(b,a).delta;atol=TOL)
        end
        println("PASS | 64 cells, 1190 workers, synthetic FET cases; no live observations")
    elseif isempty(args)
        for x in bank(source,drain)
            println("cell=",x.id," members=",x.count," FET=",x.result.status)
        end
    elseif length(args)==1
        @eval import JSON3
        Base.invokelatest(wire,args[1])
    else
        error("usage: Node.jl node64 [--self-test | projections.jsonl]")
    end
end
end
