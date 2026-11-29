package main

import (
 "crypto/sha1"
 "encoding/json"
 "fmt"
 "math"
 "os"
 "reflect"
 "runtime"
)

type Track struct { Title *string `json:"title"`; URI *string `json:"uri"`; Embed *string `json:"embed"`; Duration *int `json:"duration_ms"` }
type MSIC struct {
 Schema string `json:"schema"`; Site string `json:"site"`
 Channels struct {
  Music struct { Source struct { Blob string `json:"blob"` } `json:"source"`; Tracks []Track `json:"tracks"` } `json:"music"`
  Blackbox struct { Ports []string `json:"ports"` } `json:"blackbox"`
  Hive struct { Frames int `json:"frames_per_pi"`; Cells int `json:"cells"` } `json:"hive"`
 } `json:"channels"`
 Sampling struct { Rate float64 `json:"mars_clock_rate"`; FPS int `json:"frames_per_earth_s"`; Phase string `json:"phase_modulus"` } `json:"sampling"`
 Audio json.RawMessage `json:"audio_signal"`; Live json.RawMessage `json:"live_observation"`
}
func require(ok bool, message string) { if !ok { panic(message) } }
func load(path string, dst any) []byte { b,e:=os.ReadFile(path);if e!=nil {panic(e)};if e=json.Unmarshal(b,dst);e!=nil {panic(e)};return b }
func main(){
 var m MSIC;load("site.msic",&m)
 var music struct {Tracks []Track `json:"tracks"`}; raw:=load("ocean.json",&music)
 var blackbox struct { Binding struct { Ports []string `json:"ports"` } `json:"binding"` };load("blackbox.json",&blackbox)
 var node struct { Cells []struct { Count int `json:"count"` } `json:"cells"`};load("node64.json",&node)
 require(m.Schema=="ma/msic/1" && m.Site=="https://ma-white-space.artful-koala-5917.chatgpt.site","schema/site")
 blob:=fmt.Sprintf("%x",sha1.Sum(append([]byte(fmt.Sprintf("blob %d\x00",len(raw))),raw...)))
 require(blob==m.Channels.Music.Source.Blob,"music blob identity")
 require(reflect.DeepEqual(m.Channels.Music.Tracks,music.Tracks),"music track references")
 require(reflect.DeepEqual(m.Channels.Blackbox.Ports,blackbox.Binding.Ports),"Blackbox ports")
 workers:=0;for _,c:=range node.Cells {workers+=c.Count};require(len(node.Cells)==64 && m.Channels.Hive.Cells==64 && workers==1190 && m.Channels.Hive.Frames==1190,"hive mapping")
 require(m.Sampling.FPS==24 && m.Sampling.Phase=="pi" && math.Abs(m.Sampling.Rate-1/1.0274912517)<1e-12,"MTC/phase")
 require(string(m.Audio)=="null" && string(m.Live)=="null","unobserved signals must remain null")
 out:=map[string]any{"status":"PASS","go":runtime.Version(),"tracks":len(music.Tracks),"cells":len(node.Cells),"workers":workers,"ports":blackbox.Binding.Ports,"scope":"local Go manifest and pinned reference validation, not site deployment or live audio","checks":[]string{"schema/site","music Git blob","tracks","Blackbox ports","hive mapping","MTC/phase","unknown signals"}}
 b,e:=json.MarshalIndent(out,"","  ");if e!=nil {panic(e)};fmt.Println(string(b))
}
