// MA-MARS-FLOW-001: closed-boundary synthetic tracer; not live agent traffic.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
)

const Gravity = 3.71

type Edge struct {
	From, To         int
	Length, Mobility float64
}
type Result struct {
	Flux        []float64 `json:"flux"`
	Final       []float64 `json:"final_tracer"`
	Before      float64   `json:"total_before"`
	After       float64   `json:"total_after"`
	Residual    float64   `json:"absolute_residual"`
	Nonnegative bool      `json:"nonnegative"`
}

func finite(x float64) bool { return !math.IsNaN(x) && !math.IsInf(x, 0) }
func sum(xs []float64) float64 {
	s := 0.0
	for _, x := range xs {
		s += x
	}
	return s
}
func Step(mass, height []float64, edges []Edge, dt float64) (Result, error) {
	var bad Result
	if len(mass) == 0 || len(mass) != len(height) || !finite(dt) || dt < 0 {
		return bad, errors.New("invalid dimensions or dt")
	}
	for i, v := range mass {
		if !finite(v) || v < 0 || !finite(height[i]) {
			return bad, errors.New("invalid mass or height")
		}
	}
	result := Result{Flux: make([]float64, len(edges)), Final: append([]float64(nil), mass...), Before: sum(mass), Nonnegative: true}
	if !finite(result.Before) {
		return bad, errors.New("invalid total")
	}
	outgoing := make([]float64, len(mass))
	for i, e := range edges {
		if e.From < 0 || e.To < 0 || e.From >= len(mass) || e.To >= len(mass) || e.From == e.To || !finite(e.Length) || e.Length <= 0 || !finite(e.Mobility) || e.Mobility < 0 {
			return bad, errors.New("invalid edge")
		}
		q := e.Mobility * Gravity * (height[e.From] - height[e.To]) / e.Length
		a := q * dt
		if !finite(q) || !finite(a) {
			return bad, errors.New("invalid flux")
		}
		result.Flux[i] = q
		if a >= 0 {
			outgoing[e.From] += a
		} else {
			outgoing[e.To] -= a
		}
		result.Final[e.From] -= a
		result.Final[e.To] += a
	}
	for i, v := range result.Final {
		if !finite(outgoing[i]) || outgoing[i] > mass[i] || !finite(v) || v < 0 {
			return bad, errors.New("step rejected: outgoing tracer exceeds available mass")
		}
	}
	result.After = sum(result.Final)
	result.Residual = math.Abs(result.After - result.Before)
	if !finite(result.After) || result.Residual > 1e-10*math.Max(1, result.Before) {
		return bad, errors.New("conservation failed")
	}
	return result, nil
}
func main() {
	r, err := Step([]float64{2, 2, 2}, []float64{3, 1, 0}, []Edge{{0, 1, 10, 1}, {1, 2, 10, 1}}, 1)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	if err = enc.Encode(r); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
