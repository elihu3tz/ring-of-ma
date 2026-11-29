use serde_json::{json, Value};
use sha1::{Digest, Sha1};
use std::{fs, path::Path};
fn load(p: &Path) -> Value { serde_json::from_slice(&fs::read(p).unwrap()).unwrap() }
fn main() {
    let input = Path::new("../msic-go");
    let blackbox = load(&input.join("blackbox.json"));
    let music = load(&input.join("ocean.json"));
    let cells = load(&input.join("node64.json"));
    let original = load(&input.join("site.msic"));
    let raw = fs::read(input.join("ocean.json")).unwrap();
    let mut sha = Sha1::new();
    sha.update(format!("blob {}\0",raw.len()).as_bytes());sha.update(&raw);
    let blob=format!("{:x}",sha.finalize());
    let tracks:Vec<Value>=music["tracks"].as_array().unwrap().iter().map(|t|json!({"title":t["title"],"uri":t["uri"],"embed":t["embed"],"duration_ms":t["duration_ms"]})).collect();
    let path=music["path"].as_array().unwrap().iter().map(|s|s.as_str().unwrap()).collect::<Vec<_>>().join(" → ");
    let cell_list=cells["cells"].as_array().unwrap();
    let workers:u64=cell_list.iter().map(|c|c["count"].as_u64().unwrap()).sum();
    assert_eq!(workers,1190);assert_eq!(cell_list.len(),64);
    assert_eq!(blackbox["binding"]["hive"]["cycle"]["frames"],workers);
    let reconstructed=json!({
      "schema":"ma/msic/1","format":"custom JSON reference format; not an audio codec","site":blackbox["site"]["url"],
      "channels":{
        "music":{"path":path,"source":{"commit":"ae7a10444e3e7939147131ce83fc031457eae81f","path":"DELTA/MA-OCEAN-MUSIC-001.json","blob":blob},"tracks":tracks},
        "blackbox":{"commit":"ddbda71b17a2e0ecfc0fd2eb12c0078b5320edda","path":"DELTA/MA-GITBEE-ESP-001/blackbox-binding.json","ports":blackbox["binding"]["ports"]},
        "hive":{"frames_per_pi":workers,"cells":cell_list.len()}
      },
      "sampling":{"frames_per_earth_s":24,"mars_clock_rate":1.0f64/1.0274912517f64,"phase_modulus":blackbox["binding"]["hive"]["cycle"]["unit"]},
      "audio_signal":Value::Null,"live_observation":Value::Null,"local_telemetry":"gitignored; not published","fuse_changed":false,"actual_access_changes":false
    });
    // Compare semantic JSON, not serialization whitespace or key order.
    let exact=reconstructed==original;
    let reconstructed_rate=reconstructed["sampling"]["mars_clock_rate"].as_f64().unwrap();
    let original_rate=original["sampling"]["mars_clock_rate"].as_f64().unwrap();
    let residual=reconstructed_rate-original_rate;
    let mut left=reconstructed.clone(); let mut right=original.clone();
    left["sampling"]["mars_clock_rate"]=Value::Null;
    right["sampling"]["mars_clock_rate"]=Value::Null;
    assert_eq!(left,right,"non-clock fields differ");
    assert!(residual.abs()<=1e-12,"clock residual exceeds tolerance");
    fs::write("reconstructed.msic",serde_json::to_string_pretty(&reconstructed).unwrap()+"\n").unwrap();
    println!("{}",serde_json::to_string_pretty(&json!({"status":"PASS","direction":"Blackbox + music + Node64 → MSIC","semantic_exact":exact,"non_clock_fields_exact":true,"clock_rate_original":original_rate,"clock_rate_reconstructed":reconstructed_rate,"clock_residual":residual,"tracks":tracks.len(),"cells":cell_list.len(),"workers":workers,"audio_signal":null,"live_observation":null,"scope":"local Rust reconstruction; no site deployment or live signal"})).unwrap());
}
