# Node.jl: portable coordinator; requires a provisioned Julia host.
using SHA
using Dates

const ROOT = normpath(joinpath(@__DIR__, ".."))
cd(ROOT)
const PY = something(Sys.which("python3"), Sys.which("python"), "python")
const R = something(Sys.which("Rscript"), "Rscript")
const GHC = something(Sys.which("ghc"), "ghc")
const LOCAL = joinpath(ROOT, "LOCAL", "godot")

function invoke(cmd::Cmd)
    println("NODE | ", cmd)
    run(cmd)
end

function integrity()
    mkpath(LOCAL)
    get!(ENV, "GITHUB_STEP_SUMMARY", joinpath(LOCAL, "summary.md"))
    ENV["RETICULATE_PYTHON"] = PY
    invoke(`$R scripts/ma_pyc_host.R scripts/ma_godot_volume.pyc`)
    note = "DELTA/MA-BYTE-078.gitnote"
    fields = split(strip(read(`$PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['observed_model_ack'],d['required'],d['missing'])" $note`, String)))
    length(fields) == 3 || error("invalid note fields")
    mktempdir() do tmp
        exe = joinpath(tmp, Sys.iswindows() ? "ma-ghc.exe" : "ma-ghc")
        invoke(`$GHC -outputdir $tmp -o $exe scripts/ma_integrity.hs`)
        ppath, hpath = joinpath(LOCAL,"pyc.log"), joinpath(LOCAL,"ghc.log")
        open(ppath,"w") do pio
            open(hpath,"w") do hio
                p = run(pipeline(`$R scripts/ma_pyc_host.R scripts/ma_integrity.pyc`, stdout=pio, stderr=pio); wait=false)
                h = run(pipeline(`$exe $fields`, stdout=hio, stderr=hio); wait=false)
                wait(p); wait(h)
                success(p) && success(h) || error("feedback engine failed")
            end
        end
        ptext, htext = read(ppath,String), read(hpath,String)
        print(ptext, htext)
        observation(s) = filter(l -> startswith(l,"Recorded observation:"), split(s,'\n'))
        a,b = observation(ptext),observation(htext)
        length(a)==1 && a==b || error("independent feedback mismatch")
        println("NODE PASS | integrity; FUSE unchanged")
    end
end

function integrity_pyc()
    mkpath(LOCAL)
    get!(ENV, "GITHUB_STEP_SUMMARY", joinpath(LOCAL, "summary.md"))
    invoke(`$PY scripts/ma_godot_volume.pyc`)
    invoke(`$PY scripts/ma_integrity.pyc`)
    println("NODE PASS | PYC integrity; FUSE unchanged")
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

length(ARGS)==1 || error("usage: julia scripts/Node.jl integrity|party")
println("NODE | UTC ", Dates.now(Dates.UTC), " | Julia ", VERSION, " | ", Sys.KERNEL)
ARGS[1]=="integrity" ? integrity() : ARGS[1]=="integrity-pyc" ? integrity_pyc() : ARGS[1]=="party" ? party() : error("unknown mode")
