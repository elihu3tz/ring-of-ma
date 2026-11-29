use std::{env,fs,path::Path,process::Command};
fn round(v:&mut [u64;4]){
 v[0]=v[0].wrapping_add(v[1]);v[1]=v[1].rotate_left(13)^v[0];v[0]=v[0].rotate_left(32);
 v[2]=v[2].wrapping_add(v[3]);v[3]=v[3].rotate_left(16)^v[2];
 v[0]=v[0].wrapping_add(v[3]);v[3]=v[3].rotate_left(21)^v[0];
 v[2]=v[2].wrapping_add(v[1]);v[1]=v[1].rotate_left(17)^v[2];v[2]=v[2].rotate_left(32);
}
fn keyed_hash(key:u64,b:&[u8])->u64{
 let mut v=[0x736f6d6570736575^key,0x646f72616e646f6d,0x6c7967656e657261^key,0x7465646279746573];let mut end=((b.len()&255) as u64)<<56;
 let chunks=b.chunks_exact(8);for c in chunks.clone(){let m=u64::from_le_bytes(c.try_into().unwrap());v[3]^=m;round(&mut v);v[0]^=m;}
 for (i,x) in chunks.remainder().iter().enumerate(){end|=(*x as u64)<<(8*i);}
 v[3]^=end;round(&mut v);v[0]^=end;v[2]^=255;for _ in 0..3{round(&mut v);}v[0]^v[1]^v[2]^v[3]
}
fn sha(path:&Path)->String{let out=Command::new("sha256sum").arg(path).output().unwrap();assert!(out.status.success());String::from_utf8(out.stdout).unwrap().split_whitespace().next().unwrap().to_owned()}
fn main(){let args:Vec<String>=env::args().collect();assert_eq!(args.len(),2,"usage: reverse <fixture directory>");let p=Path::new(&args[1]);let text=fs::read_to_string(p.join("pairs.tsv")).unwrap();let mut seen=std::collections::HashSet::new();let mut passed=0;for line in text.lines().rev(){let f:Vec<&str>=line.split('\t').collect();assert_eq!(f.len(),5);assert!(f[0].len()==2&&f[0].bytes().all(|x|x.is_ascii_digit())&&seen.insert(f[0]));let source=p.join(format!("{}.src",f[0]));let bytecode=p.join(format!("{}.pyc",f[0]));let src=fs::read(&source).unwrap();let pyc=fs::read(&bytecode).unwrap();assert_eq!(sha(&source),f[1]);assert_eq!(sha(&bytecode),f[2]);assert_eq!(pyc.len(),f[3].parse::<usize>().unwrap());assert!(pyc.len()>=16);assert_eq!(&pyc[..4],&[0xcb,0x0d,0x0d,0x0a]);assert_eq!(u32::from_le_bytes(pyc[4..8].try_into().unwrap()),3);let key=u32::from_le_bytes(pyc[..4].try_into().unwrap()) as u64;let h=keyed_hash(key,&src);assert_eq!(h,u64::from_le_bytes(pyc[8..16].try_into().unwrap()));assert_eq!(h.to_le_bytes().iter().map(|b|format!("{b:02x}")).collect::<String>(),f[4]);println!("ASSERT {} PASS",f[0]);passed+=1;}println!("RUST REVERSE PASS={passed}/{} executed=0",text.lines().count());}
