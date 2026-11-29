use serde_json::{json,Value};
use flate2::read::ZlibDecoder;
use std::{collections::{BTreeSet,HashMap},fs,io::{BufRead,BufReader,Cursor,Read,Write},process::{Command,Stdio}};
const GIT:&str="../esp/adjacency/adjacency.git";
fn git(args:&[&str])->Vec<u8>{let p=Command::new("git").arg(format!("--git-dir={GIT}")).args(args).output().unwrap();assert!(p.status.success());p.stdout}
fn main(){
 let trace:Vec<Value>=fs::read_to_string("../esp/hive.esp").unwrap().lines().map(|l|serde_json::from_str(l).unwrap()).collect();assert_eq!(trace.len(),1190);
 let node:Value=serde_json::from_slice(&fs::read("../msic-go/node64.json").unwrap()).unwrap();let mut cell=vec![usize::MAX;1190];
 for c in node["cells"].as_array().unwrap(){let id=c["id"].as_u64().unwrap() as usize;for i in c["bee_first"].as_u64().unwrap()..=c["bee_last"].as_u64().unwrap(){assert_eq!(cell[i as usize],usize::MAX);cell[i as usize]=id;}}
 assert!(cell.iter().all(|&x|x<64));
 let tree=String::from_utf8(git(&["ls-tree","-r","refs/heads/esp"])).unwrap();let paths:HashMap<String,String>=tree.lines().map(|l|{let (h,p)=l.split_once('\t').unwrap();(p.to_owned(),h.split_whitespace().nth(2).unwrap().to_owned())}).collect();assert_eq!(paths.len(),14280);
 let notes=String::from_utf8(git(&["notes","--ref=esp","list"])).unwrap();let notes:HashMap<String,String>=notes.lines().map(|l|{let (a,b)=l.split_once(' ').unwrap();(b.to_owned(),a.to_owned())}).collect();assert_eq!(notes.len(),3570);
 let ids:BTreeSet<&String>=paths.values().collect();let mut request=fs::File::create("object-requests.tmp").unwrap();for id in &ids{writeln!(request,"{id}").unwrap();}drop(request);
 let batch=Command::new("git").arg(format!("--git-dir={GIT}")).args(["cat-file","--batch"]).stdin(Stdio::from(fs::File::open("object-requests.tmp").unwrap())).output().unwrap();assert!(batch.status.success());fs::remove_file("object-requests.tmp").unwrap();
 let mut reader=BufReader::new(Cursor::new(batch.stdout));let mut objects=HashMap::new();for id in ids{let mut line=String::new();reader.read_line(&mut line).unwrap();let p:Vec<&str>=line.split_whitespace().collect();assert_eq!(p[0],id);assert_eq!(p[1],"blob");let mut bytes=vec![0;p[2].parse().unwrap()];reader.read_exact(&mut bytes).unwrap();let mut newline=[0];reader.read_exact(&mut newline).unwrap();assert_eq!(newline,[10]);objects.insert(id.clone(),bytes);}
 let mut out=fs::File::create("link-by-link.jsonl").unwrap();let mut count=0;
 for(i,bee)in trace.iter().enumerate(){assert_eq!(bee["bee"].as_u64().unwrap(),i as u64);assert_eq!(bee["local_tail"],trace[(i+1)%trace.len()]["local_head"]);
  for(kind,target)in [("core",&bee["core"]),("envelope",&bee["envelope"]),("head-to-tail",&bee["local_tail"])]{
   let p=format!("{kind}/{i:04}");let keep=&paths[&format!("{p}/.gitkeep")];let blob=&paths[&format!("{p}/edge.gitblob")];let note=&paths[&format!("{p}/edge.gitnote")];let zipped=&paths[&format!("{p}/edge.zlib")];assert!(objects[keep].is_empty());assert_eq!(&notes[blob],note);
   let actual:Value=serde_json::from_slice(&objects[blob]).unwrap();let expected=json!({"bee":i,"from":bee["local_head"],"kind":kind,"to":target});assert_eq!(actual,expected);
   let meta:Value=serde_json::from_slice(&objects[note]).unwrap();assert_eq!(meta["edge"],actual);assert_eq!(meta["gitblob"],blob.as_str());let mut decoded=Vec::new();ZlibDecoder::new(&objects[zipped][..]).read_to_end(&mut decoded).unwrap();assert_eq!(decoded,objects[blob]);
   writeln!(out,"{}",json!({"bee":i,"cell":cell[i],"kind":kind,"from":actual["from"],"to":target,"gitblob":blob,"gitnote":note,"zlib":zipped,"status":"PASS"})).unwrap();count+=1;
  }
 }
 assert_eq!(count,3570);println!("{}",serde_json::to_string_pretty(&json!({"status":"PASS","links":count,"bees":trace.len(),"cells":64,"verified_each":["gitkeep","gitblob","gitnote","zlib"],"scope":"local Git adjacency data; no live network or site execution"})).unwrap());
}
