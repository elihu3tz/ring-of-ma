# Node.jl: portable coordinator; requires a provisioned Julia host.
using SHA
using Dates

const ROOT = normpath(joinpath(@__DIR__, ".."))
cd(ROOT)
const PY = something(Sys.which("python3"), Sys.which("python"), "python")
ENV["RETICULATE_PYTHON"] = PY
using RCall
const GHC = something(Sys.which("ghc"), "ghc")
const LOCAL = joinpath(ROOT, "LOCAL", "godot")

function invoke(cmd::Cmd)
    println("NODE | ", cmd)
    run(cmd)
end

function r_runtime_init()
    rcall(:source, joinpath(ROOT,"scripts","ma_pyc_runtime.R"))
    rcall(:ma_dyn_init, joinpath(ROOT,"scripts","NodeRuntime","libdyn.so"))
    core = get(ENV,"MA_CORE_RESULT","")
    if !isempty(core)
        fields = split(strip(read(`$PY -c "import json,sys; s=json.load(open(sys.argv[1]))['shell']; print(s['r'],s['area'],s['volume'])" $core`, String)))
        length(fields)==3 || error("core geometry fields missing")
        radius, area, volume = parse.(Float64, fields)
        rcall(:ma_dyn_verify_core, radius, area, volume)
    end
    println("NODE | embedded R ", rcopy(String, reval("as.character(getRversion())")))
    rcopy(Int, reval("as.integer(1 + 1)")) == 2 || error("R runtime smoke failed")
end

function embedded_pyc(path::String)
    rcopy(String, rcall(:ma_pyc_run, path))
end

function pyc_comm()
    r_runtime_init()
    output=embedded_pyc("scripts/ma_comm_probe.pyc")
    println(output)
    occursin("\"status\":\"PASS\"", output) || error("communication PYC probe failed")
    println("NODE PASS | embedded R / CPython communication probe")
end

function integrity()
    mkpath(LOCAL)
    get!(ENV, "GITHUB_STEP_SUMMARY", joinpath(LOCAL, "summary.md"))
    r_runtime_init()
    println(embedded_pyc("scripts/ma_godot_volume.pyc"))
    note = "DELTA/MA-BYTE-078.gitnote"
    fields = split(strip(read(`$PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['observed_model_ack'],d['required'],d['missing'])" $note`, String)))
    length(fields) == 3 || error("invalid note fields")
    mktempdir() do tmp
        exe = joinpath(tmp, Sys.iswindows() ? "ma-ghc.exe" : "ma-ghc")
        invoke(`$GHC -outputdir $tmp -o $exe scripts/ma_integrity.hs`)
        ppath, hpath = joinpath(LOCAL,"pyc.log"), joinpath(LOCAL,"ghc.log")
        open(hpath,"w") do hio
            h = run(pipeline(`$exe $fields`, stdout=hio, stderr=hio); wait=false)
            try
                write(ppath, embedded_pyc("scripts/ma_integrity.pyc"))
            finally
                wait(h)
            end
            success(h) || error("GHC feedback failed")
        end
        ptext, htext = read(ppath,String), read(hpath,String)
        print(ptext, htext)
        observation(s) = filter(l -> startswith(l,"Recorded observation:"), split(s,'\n'))
        a,b = observation(ptext),observation(htext)
        length(a)==1 && a==b || error("independent feedback mismatch")
        println("NODE PASS | integrity; FUSE unchanged")
    end
end

function party()
    invoke(`$PY scripts/ma_godot_volume.pyc`)
    invoke(`$PY scripts/ma_party.pyc build --out artifacts`)
    cd("artifacts") do
        for line in eachline("SHA256SUMS")
            hash, name = split(line; limit=2)
            bytes2hex(open(sha256, strip(name))) == lowercase(hash) || error("artifact hash mismatch")
        end
    end
    mktempdir() do tmp
        replay = joinpath(tmp,"replay")
        invoke(`git clone -b main artifacts/ma-party.bundle $replay`)
        cd(replay) do
            invoke(`$PY scripts/ma_party.pyc replay`)
        end
    end
    println("NODE PASS | archive")
end

length(ARGS)==1 || error("usage: julia scripts/Node.jl integrity|party|r-smoke|pyc-comm")
println("NODE | UTC ", Dates.now(Dates.UTC), " | Julia ", VERSION, " | ", Sys.KERNEL)
ARGS[1]=="pyc-comm" ? pyc_comm() : ARGS[1]=="r-smoke" ? r_runtime_init() : ARGS[1]=="integrity" ? integrity() : ARGS[1]=="party" ? party() : error("unknown mode")
