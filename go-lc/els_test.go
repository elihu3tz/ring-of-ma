package main

import (
	"encoding/json"
	"math"
	"os"
	"testing"
)

func TestELS(t *testing.T) {
	raw, err := os.ReadFile("../boundaries.json")
	if err != nil {
		t.Fatal(err)
	}
	var b Boundaries
	if err = json.Unmarshal(raw, &b); err != nil {
		t.Fatal(err)
	}
	raw, err = os.ReadFile("../honey-godot/lc-links.json")
	if err != nil {
		t.Fatal(err)
	}
	var in Links
	if err = json.Unmarshal(raw, &in); err != nil {
		t.Fatal(err)
	}
	out, err := model(in)
	if err != nil {
		t.Fatal(err)
	}
	els, err := projectELS(b, out, raw)
	if err != nil {
		t.Fatal(err)
	}
	if len(els.Frames) != 16 || els.LiveStatus != "UNOBSERVED" {
		t.Fatal("invalid frames")
	}
	for _, f := range els.Frames {
		if len(f.Shell) != 64 || math.Abs(f.Core.Total-96) > 1e-9 {
			t.Fatal("invalid total")
		}
		for _, c := range f.Shell {
			if math.Abs(c.Energy.Total-1.5) > 1e-9 || len(c.Godot) != 40 {
				t.Fatal("invalid shell energy")
			}
		}
	}
	b.Outer.Commit = "bad"
	if _, err = projectELS(b, out, raw); err == nil {
		t.Fatal("invalid boundary accepted")
	}
}
