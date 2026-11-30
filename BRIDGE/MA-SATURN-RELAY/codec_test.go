package relay

import (
    "bytes"
    "testing"
)

func TestAllU8ValuesRoundTrip(t *testing.T) {
    data := make([]uint8, 256)
    for i := range data { data[i] = uint8(i) }
    wire := Encode(data)
    got, err := Decode(wire)
    if err != nil || !bytes.Equal(data, got) { t.Fatalf("loss: %v", err) }
    if len(wire) != 9472 { t.Fatalf("unexpected wire length: %d", len(wire)) }
    for i := range data {
        one, err := Decode(Encode(data[i:i+1]))
        if err != nil || len(one) != 1 || one[0] != data[i] { t.Fatalf("byte %d", i) }
    }
}
func TestMalformedIsUnknown(t *testing.T) {
    for _, wire := range [][]uint8{[]uint8(" \t\n"), []uint8("\t"), []uint8("!\n")} {
        if _, err := Decode(wire); err == nil { t.Fatal("must reject malformed wire") }
    }
}
