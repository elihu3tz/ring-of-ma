package main

import (
	"crypto/sha256"
	"encoding/base64"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math/bits"
	"os"
)

type File struct {
	Source      string `json:"source"`
	Bytecode    string `json:"bytecode"`
	SourceSHA   string `json:"source_sha256"`
	PYC_SHA     string `json:"pyc_sha256"`
	Bytes       int    `json:"bytes"`
	SourceB64   string `json:"source_b64"`
	BytecodeB64 string `json:"bytecode_b64"`
}
type Input struct {
	Ref   string `json:"ref"`
	Magic string `json:"magic_hex"`
	Files []File `json:"files"`
}

func digest(b []byte) string { v := sha256.Sum256(b); return hex.EncodeToString(v[:]) }
func sipRound(v *[4]uint64) {
	v[0] += v[1]
	v[1] = bits.RotateLeft64(v[1], 13)
	v[1] ^= v[0]
	v[0] = bits.RotateLeft64(v[0], 32)
	v[2] += v[3]
	v[3] = bits.RotateLeft64(v[3], 16)
	v[3] ^= v[2]
	v[0] += v[3]
	v[3] = bits.RotateLeft64(v[3], 21)
	v[3] ^= v[0]
	v[2] += v[1]
	v[1] = bits.RotateLeft64(v[1], 17)
	v[1] ^= v[2]
	v[2] = bits.RotateLeft64(v[2], 32)
}
func keyedHash(key uint64, b []byte, c, d int) uint64 {
	v := [4]uint64{0x736f6d6570736575 ^ key, 0x646f72616e646f6d, 0x6c7967656e657261 ^ key, 0x7465646279746573}
	end := uint64(len(b)&255) << 56
	for len(b) >= 8 {
		m := binary.LittleEndian.Uint64(b)
		v[3] ^= m
		for i := 0; i < c; i++ {
			sipRound(&v)
		}
		v[0] ^= m
		b = b[8:]
	}
	for i, x := range b {
		end |= uint64(x) << (8 * i)
	}
	v[3] ^= end
	for i := 0; i < c; i++ {
		sipRound(&v)
	}
	v[0] ^= end
	v[2] ^= 255
	for i := 0; i < d; i++ {
		sipRound(&v)
	}
	return v[0] ^ v[1] ^ v[2] ^ v[3]
}
func main() {
	if len(os.Args) != 2 {
		panic("usage: rust.go input.json")
	}
	raw, e := os.ReadFile(os.Args[1])
	if e != nil {
		panic(e)
	}
	var in Input
	if e = json.Unmarshal(raw, &in); e != nil {
		panic(e)
	}
	magic, e := hex.DecodeString(in.Magic)
	if e != nil || len(magic) != 4 {
		panic("invalid magic")
	}
	key := uint64(binary.LittleEndian.Uint32(magic))
	seen := map[string]bool{}
	pass := 0
	matches13, matches24 := 0, 0
	for i := len(in.Files) - 1; i >= 0; i-- {
		f := in.Files[i]
		src, e := base64.StdEncoding.DecodeString(f.SourceB64)
		if e != nil {
			panic(e)
		}
		pyc, e := base64.StdEncoding.DecodeString(f.BytecodeB64)
		if e != nil {
			panic(e)
		}
		if seen[f.Bytecode] || len(pyc) < 16 || len(pyc) != f.Bytes || digest(pyc) != f.PYC_SHA || digest(src) != f.SourceSHA || hex.EncodeToString(pyc[:4]) != in.Magic || binary.LittleEndian.Uint32(pyc[4:8]) != 3 {
			panic("integrity failure: " + f.Bytecode)
		}
		seen[f.Bytecode] = true
		h := binary.LittleEndian.Uint64(pyc[8:16])
		if keyedHash(key, src, 1, 3) == h {
			matches13++
		}
		if keyedHash(key, src, 2, 4) == h {
			matches24++
		}
		fmt.Printf("ASSERT %02d PASS %s\n", i+1, f.Bytecode)
		pass++
	}
	if matches13 != pass && matches24 != pass {
		panic("source hash algorithm mismatch")
	}
	fmt.Printf("REVERSE PASS=%d/%d source_hash_sip13=%d source_hash_sip24=%d executed=0\n", pass, len(in.Files), matches13, matches24)
}
