package relay

import "fmt"

// Indent is the number of ASCII spaces for a zero bit.
const Indent = 8

// Encode treats the payload as opaque uint8 bytes, not text.
func Encode(data []uint8) []uint8 {
    out := make([]uint8, 0, len(data)*65)
    for _, b := range data {
        for bit := 7; bit >= 0; bit-- {
            if b&(1<<uint(bit)) != 0 {
                out = append(out, '\t')
            } else {
                for k := 0; k < Indent; k++ { out = append(out, ' ') }
            }
        }
        out = append(out, '\n')
    }
    return out
}

// Decode accepts exactly eight bits per line. Errors are unobserved (U), not zero.
func Decode(wire []uint8) ([]uint8, error) {
    out := make([]uint8, 0)
    var b uint8
    bits, spaces := 0, 0
    for _, c := range wire {
        switch c {
        case ' ':
            spaces++
            if spaces == Indent { b <<= 1; bits++; spaces = 0 }
        case '\t':
            if spaces != 0 { return nil, fmt.Errorf("U: incomplete zero bit") }
            b = (b << 1) | 1; bits++
        case '\n':
            if bits != 8 || spaces != 0 { return nil, fmt.Errorf("U: incomplete byte") }
            out = append(out, b); b, bits, spaces = 0, 0, 0
        default:
            return nil, fmt.Errorf("U: invalid wire symbol")
        }
        if bits > 8 { return nil, fmt.Errorf("U: too many bits") }
    }
    if bits != 0 || spaces != 0 { return nil, fmt.Errorf("U: missing LF") }
    return out, nil
}
