package main

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"regexp"
)

type Boundary struct {
	Kind   string `json:"kind"`
	Commit string `json:"commit"`
	Path   string `json:"path"`
	Status string `json:"status"`
}
type Boundaries struct {
	Schema string   `json:"schema"`
	Inner  Boundary `json:"inner_boundary"`
	Outer  Boundary `json:"outer_boundary"`
	Cells  int      `json:"cells"`
}
type Energy struct {
	Electric float64 `json:"electric_norm"`
	Magnetic float64 `json:"magnetic_norm"`
	Total    float64 `json:"total_norm"`
}

func (e *Energy) add(s Sample, weight float64) {
	e.Electric += s.Electric * weight
	e.Magnetic += s.Magnetic * weight
	e.Total += s.Total * weight
}

type ShellCell struct {
	Cell   int    `json:"cell"`
	Godot  string `json:"godot_commit"`
	Energy Energy `json:"energy"`
}
type Frame struct {
	Step       int         `json:"step"`
	Phase      float64     `json:"phase_rad"`
	Core       Energy      `json:"core_energy"`
	Shell      []ShellCell `json:"shell_projection"`
	ShellTotal Energy      `json:"shell_total"`
}
type ELS struct {
	Schema     string   `json:"schema"`
	Scope      string   `json:"scope"`
	Inner      Boundary `json:"inner_boundary"`
	Outer      Boundary `json:"outer_boundary"`
	ModelSHA   string   `json:"model_sha256"`
	Frames     []Frame  `json:"frames"`
	LiveStatus string   `json:"live_status"`
}

func projectELS(b Boundaries, out Output, modelBytes []byte) (ELS, error) {
	oid := regexp.MustCompile("^[0-9a-f]{40}$")
	if b.Schema != "ring-of-ma/beeos/1" || b.Cells != 64 || b.Inner.Kind != "GitPackfile" || b.Outer.Kind != "MarsSurface" || !oid.MatchString(b.Inner.Commit) || !oid.MatchString(b.Outer.Commit) || b.Inner.Path == "" || b.Outer.Path == "" {
		return ELS{}, fmt.Errorf("invalid boundaries")
	}
	if len(out.Edges) != 192 {
		return ELS{}, fmt.Errorf("invalid edge count")
	}
	result := ELS{Schema: "beeos/els/1", Scope: "normalized energy projection only; core and shell are two views of the same energy, not physical transfer", Inner: b.Inner, Outer: b.Outer, ModelSHA: fmt.Sprintf("%x", sha256.Sum256(modelBytes)), LiveStatus: "UNOBSERVED"}
	for k := 0; k < 16; k++ {
		f := Frame{Step: k, Phase: float64(k) * math.Pi / 15, Shell: make([]ShellCell, 64)}
		for i := range f.Shell {
			f.Shell[i].Cell = i
		}
		for _, e := range out.Edges {
			if e.A < 0 || e.B >= 64 || e.A >= e.B || len(e.Samples) != 16 || e.LiveStatus != "UNOBSERVED" {
				return ELS{}, fmt.Errorf("invalid edge")
			}
			s := e.Samples[k]
			f.Core.add(s, 1)
			for _, endpoint := range []struct {
				cell int
				id   string
			}{{e.A, e.GodotA}, {e.B, e.GodotB}} {
				c := &f.Shell[endpoint.cell]
				if c.Godot != "" && c.Godot != endpoint.id {
					return ELS{}, fmt.Errorf("inconsistent endpoint")
				}
				c.Godot = endpoint.id
				c.Energy.add(s, .5)
			}
		}
		for _, c := range f.Shell {
			f.ShellTotal.Electric += c.Energy.Electric
			f.ShellTotal.Magnetic += c.Energy.Magnetic
			f.ShellTotal.Total += c.Energy.Total
		}
		if math.Abs(f.Core.Total-96) > 1e-9 || math.Abs(f.ShellTotal.Total-f.Core.Total) > 1e-9 || math.Abs(f.ShellTotal.Electric-f.Core.Electric) > 1e-9 || math.Abs(f.ShellTotal.Magnetic-f.Core.Magnetic) > 1e-9 {
			return ELS{}, fmt.Errorf("energy mismatch")
		}
		result.Frames = append(result.Frames, f)
	}
	return result, nil
}
func writeELS(boundaryPath, outputPath string, out Output, modelBytes []byte) error {
	raw, err := os.ReadFile(boundaryPath)
	if err != nil {
		return err
	}
	var b Boundaries
	if err = json.Unmarshal(raw, &b); err != nil {
		return err
	}
	els, err := projectELS(b, out, modelBytes)
	if err != nil {
		return err
	}
	data, err := json.MarshalIndent(els, "", "  ")
	if err != nil {
		return err
	}
	return os.WriteFile(outputPath, append(data, '\n'), 0600)
}
