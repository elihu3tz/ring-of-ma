# Read-only recovery artifact validation. No archive extraction or execution.
module RecoveryNode
using SHA, Base64
const EXPECTED = "d80fce8a3062639b4a3ee083c47d6ae4a7a21c0244c208c2c5d7d78086aef4fa"
function verify(path::AbstractString)
    raw = base64decode(strip(read(path, String)))
    bytes2hex(sha256(raw)) == EXPECTED || error("recovery hash mismatch")
    length(raw) == 61846 || error("recovery length mismatch")
    raw[1:4] == UInt8[0x50,0x4b,0x03,0x04] || error("invalid container")
    println("RECOVERY PASS: 61846 bytes; archive content not executed")
    return true
end
end
if abspath(PROGRAM_FILE) == @__FILE__
    RecoveryNode.verify(joinpath(@__DIR__, "github-recovery.ghc.b64"))
end
