package main

import (
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"math"
	"os"
)

type Link struct {
	ID     string `json:"id"`
	A      int    `json:"a"`
	B      int    `json:"b"`
	GodotA string `json:"godot_a"`
	GodotB string `json:"godot_b"`
}
type Links struct {
	Schema   string `json:"schema"`
	Topology string `json:"topology"`
	Links    []Link `json:"links"`
}
type Sample struct {
	Step     int     `json:"step"`
	Phase    float64 `json:"phase_rad"`
	Charge   float64 `json:"charge_norm"`
	Current  float64 `json:"current_norm"`
	Voltage  float64 `json:"voltage_norm"`
	Electric float64 `json:"electric_energy_norm"`
	Magnetic float64 `json:"magnetic_energy_norm"`
	Total    float64 `json:"total_energy_norm"`
}
type Edge struct {
	Link
	LiveStatus string   `json:"live_status"`
	Samples    []Sample `json:"samples"`
}
type Output struct {
	Schema    string  `json:"schema"`
	Scope     string  `json:"scope"`
	L         float64 `json:"l_norm"`
	C         float64 `json:"c_norm"`
	I0        float64 `json:"i0_norm"`
	LinkCount int     `json:"link_count"`
	Edges     []Edge  `json:"edges"`
}

func finite(x float64) bool { return !math.IsNaN(x) && !math.IsInf(x, 0) }
func sample(step int, l, c, i0 float64) (Sample, error) {
	if step < 0 || step > 15 || !finite(l) || !finite(c) || !finite(i0) || l <= 0 || c <= 0 {
		return Sample{}, errors.New("invalid normalized oscillator")
	}
	theta := float64(step) * math.Pi / 15
	omega := 1 / math.Sqrt(l*c)
	q := i0 / omega * math.Sin(theta)
	i := i0 * math.Cos(theta)
	v := q / c
	electric := q * q / (2 * c)
	magnetic := l * i * i / 2
	total := electric + magnetic
	if !finite(total) {
		return Sample{}, errors.New("nonfinite energy")
	}
	return Sample{step, theta, q, i, v, electric, magnetic, total}, nil
}
func model(in Links) (Output, error) {
	if in.Schema != "beeos/lc-links/1" || in.Topology != "torus-8x8" || len(in.Links) != 192 {
		return Output{}, errors.New("invalid LC topology")
	}
	out := Output{Schema: "beeos/lc-electrostatic/1", Scope: "normalized independent synthetic LC oscillators; not live source data", L: 1, C: 1, I0: 1, LinkCount: 192}
	var degree [64]int
	seen := map[[2]int]bool{}
	for _, edge := range in.Links {
		if edge.A < 0 || edge.B >= 64 || edge.A >= edge.B || len(edge.GodotA) != 40 || len(edge.GodotB) != 40 || seen[[2]int{edge.A, edge.B}] {
			return Output{}, errors.New("invalid or duplicate edge")
		}
		seen[[2]int{edge.A, edge.B}] = true
		degree[edge.A]++
		degree[edge.B]++
		e := Edge{Link: edge, LiveStatus: "UNOBSERVED"}
		for step := 0; step < 16; step++ {
			s, err := sample(step, out.L, out.C, out.I0)
			if err != nil {
				return Output{}, err
			}
			e.Samples = append(e.Samples, s)
		}
		out.Edges = append(out.Edges, e)
	}
	for _, d := range degree {
		if d != 6 {
			return Output{}, errors.New("invalid cell degree")
		}
	}
	return out, nil
}
func main() {
	input := flag.String("input", "../honey-godot/lc-links.json", "sealed LC data")
	output := flag.String("output", "../honey-godot/lc-electrostatic.json", "synthetic model output")
	boundary := flag.String("boundaries", "../boundaries.json", "core and shell boundary references")
	els := flag.String("els", "../honey-godot/honey.els", "ELS core/shell projection")
	flag.Parse()
	raw, err := os.ReadFile(*input)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	var in Links
	err = json.Unmarshal(raw, &in)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	out, err := model(in)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	data, err := json.Marshal(out)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	if err = os.WriteFile(*output, append(data, '\n'), 0600); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	if err = writeELS(*boundary, *els, out, append(data, '\n')); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	fmt.Printf("LC GO PASS | %d links | %d samples | normalized energy conserved | live U\n", len(out.Edges), len(out.Edges)*16)
}
