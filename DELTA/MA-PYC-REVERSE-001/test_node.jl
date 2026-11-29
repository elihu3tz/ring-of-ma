using Test
include("Node.jl")
@testset "marshal-only structural checks" begin
    dir=ARGS[1];files=sort(filter(f->endswith(f,".marshal"),readdir(dir)))
    @test length(files)==16
    @test all(f->validate(joinpath(dir,f)).code_nodes>=1,files)
    sample=read(joinpath(dir,files[1]))
    mktempdir() do tmp
        truncated=joinpath(tmp,"truncated.marshal");write(truncated,sample[1:end-1]);@test_throws ErrorException validate(truncated)
        trailing=joinpath(tmp,"trailing.marshal");write(trailing,vcat(sample,UInt8[0]));@test_throws ErrorException validate(trailing)
    end
    invalid=MarshalNode(UInt8[0x72,0,0,0,0],1,0,0,0)
    @test_throws ErrorException obj(invalid)
end
