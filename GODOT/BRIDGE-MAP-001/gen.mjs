// gen.mjs — bridge map from git only. For every refs/heads/keep/<id>: fetch it fresh into a bare repo, fetch every
// notes ref (refs/notes/* and refs/heads/notes/*), and find a note that sits on the keep commit.
// T = the note's blob is a blob in the keep tree · F = a note sits on the keep but its blob is not in the tree
// U = no note found on that keep, or not fetchable. Only hashes; positions carry no meaning; nothing is pushed.
// Run: node gen.mjs <repo-url> > model.json
import { execFileSync } from "node:child_process";
import { mkdtempSync } from "node:fs"; import { tmpdir } from "node:os"; import { join } from "node:path";
const url = process.argv[2]; const dir = mkdtempSync(join(tmpdir(), "bmap-"));
const g = (...a) => { try { return execFileSync("git", ["-C", dir, ...a], { stdio: ["ignore", "pipe", "ignore"], maxBuffer: 1 << 26 }).toString().trim(); } catch { return ""; } };
execFileSync("git", ["init", "-q", "--bare", dir]);
const refs = g("ls-remote", url).split("\n").map(l => l.split("\t")).filter(x => x[1]);
const keeps = refs.filter(([, r]) => r.startsWith("refs/heads/keep/")).map(([, r]) => r.slice(16)).sort();
const noteRefs = refs.map(([, r]) => r).filter(r => r.startsWith("refs/notes/") || r.startsWith("refs/heads/notes/"));
g("fetch", "-q", url, ...keeps.map(id => `refs/heads/keep/${id}:refs/k/${id}`), ...noteRefs.map((r, i) => `${r}:refs/n/${i}`));
const onKeep = new Map();                                   // keep commit → [{noteRef, blob}]
noteRefs.forEach((r, i) => g("ls-tree", "-r", `refs/n/${i}`).split("\n").filter(Boolean).forEach(l => {
  const [, , blob, path] = l.split(/\s+/); const c = path.replace(/\//g, "");
  if (!onKeep.has(c)) onKeep.set(c, []); onKeep.get(c).push({ noteRef: r, blob });
}));
const C = { T: "#3f9f6b", F: "#c0392b", U: "#9aa3a8" };
const terrain = keeps.map((id, i) => {
  const keep = g("rev-parse", `refs/k/${id}`);
  const tree = new Set(g("ls-tree", "-r", `refs/k/${id}`).split("\n").filter(Boolean).map(l => l.split(/\s+/)[2]));
  const ns = keep ? onKeep.get(keep) ?? [] : [];
  const hit = ns.find(n => tree.has(n.blob));
  const v = !keep || ns.length === 0 ? "U" : hit ? "T" : "F";
  const a = (i / keeps.length) * 2 * Math.PI, R = 11;
  return { id: id.replace(/[^A-Za-z0-9_]/g, "_"), name: `keep/${id}`, role: `note+keep=blob ${v}`,
    position: [+(R * Math.cos(a)).toFixed(3), 0, +(R * Math.sin(a) * 0.7).toFixed(3)],
    radius: 1.6, height: v === "T" ? 3.2 : 1.4, color: C[v], anchor_id: (hit?.blob ?? "").slice(0, 7),
    keep, note_ref: hit?.noteRef ?? ns[0]?.noteRef ?? null, blob: hit?.blob ?? null, value: v };
});
const channels = [["ch_18", "#18", 1, "T"], ["ch_msg", "messages", 2, "T"], ["ch_slack", "Slack", 4, "F"], ["ch_git", "git refs", 8, "T"]];
const pets = channels.map(([id, label, bit, v], i) => ({ id, label: `${label} · bit ${bit} · ${v}`, glyph: v,
  position: [-6 + i * 4, 0, 0], color: C[v], visit_only: true, home: "ל" }));
console.log(JSON.stringify({ schema: "ring-of-ma/mars/1", version: "bridge-map-001",
  frame: { id: "BRIDGE_MAP_V1", unit: "synthetic", kind: "map of keep+note pairs read from git; positions carry no meaning" },
  terrain, pets, observer: { trace: { position: [0, 0, 0] } },
  semantics: { T: "a note on the keep commit names a blob that is in the keep tree", F: "a note on the keep commit names a blob not in the tree", U: "no note on that keep, or not fetchable",
    channels: "pets = ל's channel mask MA-CHANNEL-MASK-001 (knownMask 15, activeMask 11)", source: url },
  live_presence: false, current_changed: false, fuse_changed: false }, null, 2));
