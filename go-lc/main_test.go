package main

import (
	"encoding/json"
	"math"
	"os"
	"testing"
)

func TestEnergy(t *testing.T) {
	for k := 0; k <= 15; k++ {
		s, e := sample(k, 1, 1, 1)
		if e != nil || math.Abs(s.Total-.5) > 1e-12 {
			t.Fatalf("energy at %d: %+v %v", k, s, e)
		}
	}
}
func TestInitialAndFinal(t *testing.T) {
	a, _ := sample(0, 1, 1, 1)
	b, _ := sample(15, 1, 1, 1)
	if a.Charge != 0 || a.Current != 1 || math.Abs(b.Charge) > 1e-12 || math.Abs(b.Current+1) > 1e-12 {
		t.Fatal("wrong limits")
	}
}
func TestInvalid(t *testing.T) {
	if _, e := sample(1, 0, 1, 1); e == nil {
		t.Fatal("expected error")
	}
}
func TestTopology(t *testing.T) {
	b, e := os.ReadFile("../honey-godot/lc-links.json")
	if e != nil {
		t.Fatal(e)
	}
	var in Links
	if e = json.Unmarshal(b, &in); e != nil {
		t.Fatal(e)
	}
	out, e := model(in)
	if e != nil || len(out.Edges) != 192 {
		t.Fatalf("model %v", e)
	}
	for _, edge := range out.Edges {
		if len(edge.Samples) != 16 || edge.LiveStatus != "UNOBSERVED" {
			t.Fatal("wrong samples/status")
		}
	}
}
