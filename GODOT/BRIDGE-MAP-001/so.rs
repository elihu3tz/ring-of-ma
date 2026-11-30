// Read-only snapshot adapter: Git object IDs -> Godot terrain (TSV).
// Only the named nine cells are selected, with the strict root .gitkeep rule.
use std::{collections::BTreeSet, env, process::Command};
const CELLS: [&str; 9] = [
    "fork","gitbee-ma-l-training-001","heirs","ma-feedback-foldo1-001",
    "ma-feedback-pair-001","ma-feedback-triple-001","ma-feedback-triple-ack-001",
    "ma-hash-ring-001","neg",
];
fn git(repo: &str, args: &[&str]) -> Option<String> {
    let out = Command::new("git").arg("-C").arg(repo).args(args).output().ok()?;
    if !out.status.success() { return None; }
    String::from_utf8(out.stdout).ok()
}
fn classify(keep: Option<&str>, notes: &BTreeSet<String>) -> char {
    if notes.is_empty() { 'U' }
    else if keep.is_some_and(|b| notes.contains(b)) { 'T' }
    else { 'F' }
}
fn main() {
    let repo = env::args().nth(1).expect("usage: so <fresh bare repo>");
    let refs = git(&repo,&["for-each-ref","--format=%(refname)","refs/notes","refs/heads/notes"])
        .expect("cannot enumerate notes");
    for name in CELLS {
        let reference=format!("refs/heads/keep/{name}");
        let commit=git(&repo,&["rev-parse","--verify",&reference]).expect("missing selected keep");
        let commit=commit.trim();
        let keep=git(&repo,&["rev-parse","--verify",&format!("{commit}:.gitkeep")]);
        let keep=keep.as_deref().map(str::trim);
        let mut notes=BTreeSet::new();
        for r in refs.lines() {
            let tree=git(&repo,&["ls-tree","-r",r]).expect("cannot read note tree");
            for line in tree.lines() {
                if let Some((meta,path))=line.split_once('\t') {
                    if path.replace('/',"")==commit {
                        let fields:Vec<_>=meta.split_whitespace().collect();
                        if fields.len()==3 && fields[1]=="blob" { notes.insert(fields[2].to_owned()); }
                    }
                }
            }
        }
        let value=classify(keep,&notes);
        let anchor=if value=='T' {keep.unwrap()} else {""};
        println!("{name}\t{value}\t{commit}\t{anchor}\t{}\t{}",keep.unwrap_or(""),notes.into_iter().collect::<Vec<_>>().join(","));
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn three_states() {
        let n=BTreeSet::from(["abc".to_string()]);
        assert_eq!(classify(Some("abc"),&n),'T');
        assert_eq!(classify(Some("def"),&n),'F');
        assert_eq!(classify(None,&n),'F');
        assert_eq!(classify(None,&BTreeSet::new()),'U');
    }
}
