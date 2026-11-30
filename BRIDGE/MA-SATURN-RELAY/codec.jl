module PairedRelay
const INDENT = 8

# Opaque byte API; no String conversion and no UTF-8 validation.
function encode(data::AbstractVector{UInt8})::Vector{UInt8}
    out = UInt8[]
    for byte in data
        for bit in 7:-1:0
            if ((byte >> bit) & UInt8(1)) == UInt8(1)
                push!(out, 0x09)
            else
                append!(out, fill(UInt8(0x20), INDENT))
            end
        end
        push!(out, 0x0a)
    end
    out
end

function decode(wire::AbstractVector{UInt8})::Union{Vector{UInt8},Nothing}
    out = UInt8[]
    byte = UInt8(0)
    bits = 0
    spaces = 0
    for c in wire
        if c == 0x20
            spaces += 1
            if spaces == INDENT
                byte <<= 1; bits += 1; spaces = 0
            end
        elseif c == 0x09
            spaces == 0 || return nothing
            byte = (byte << 1) | UInt8(1); bits += 1
        elseif c == 0x0a
            bits == 8 && spaces == 0 || return nothing
            push!(out, byte); byte = UInt8(0); bits = 0; spaces = 0
        else
            return nothing
        end
        bits <= 8 || return nothing
    end
    bits == 0 && spaces == 0 || return nothing
    out
end
end
