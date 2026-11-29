package main

import (
	"math"
	"testing"
)

func TestReference(t *testing.T) {
	msg, err := Step([]float64{2, 2, 2}, []float64{3, 1, 0}, []Edge{{0, 1, 10, 1}, {1, 2, 10, 1}}, 1)
	if err != nil {
		t.Fatal(err)
	}
	for i, want := range []float64{1.258, 2.371, 2.371} {
		if math.Abs(msg.Final[i]-want) > 1e-12 {
			t.Fatalf("node %d: %g", i, msg.Final[i])
		}
	}
	if msg.Residual > 1e-12 || !msg.Nonnegative {
		t.Fatal(msg)
	}
}
func TestRejectAggregate(t *testing.T) {
	_, err := Step([]float64{1, 0, 0}, []float64{1, 0, 0}, []Edge{{0, 1, 5, 1}, {0, 2, 5, 1}}, 1)
	if err == nil {
		t.Fatal("aggregate outgoing exceeds initial tracer")
	}
}
func TestReverseAndFlat(t *testing.T) {
	r, err := Step([]float64{2, 2}, []float64{0, 1}, []Edge{{0, 1, 10, 1}}, 1)
	if err != nil || r.Flux[0] >= 0 || r.Final[0] <= 2 || r.Residual > 1e-12 {
		t.Fatal(r, err)
	}
	r, err = Step([]float64{2, 2}, []float64{1, 1}, []Edge{{0, 1, 10, 1}}, 1)
	if err != nil || r.Flux[0] != 0 || r.Final[0] != 2 {
		t.Fatal(r, err)
	}
}
func TestInvalid(t *testing.T) {
	for _, x := range []float64{-1, math.NaN(), math.Inf(1)} {
		if _, err := Step([]float64{x}, []float64{0}, nil, 1); err == nil {
			t.Fatal("invalid accepted")
		}
	}
}
