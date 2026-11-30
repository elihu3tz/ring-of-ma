using Test
include("codec.jl")
using .PairedRelay

@testset "all u8 values" begin
    data = UInt8.(0:255)
    wire = PairedRelay.encode(data)
    @test length(wire) == 9472
    @test PairedRelay.decode(wire) == data
    for byte in data
        @test PairedRelay.decode(PairedRelay.encode(UInt8[byte])) == UInt8[byte]
    end
    @test isnothing(PairedRelay.decode(UInt8[0x20, 0x09, 0x0a]))
    @test isnothing(PairedRelay.decode(UInt8[0x09]))
    @test isnothing(PairedRelay.decode(UInt8[0x21, 0x0a]))
end
