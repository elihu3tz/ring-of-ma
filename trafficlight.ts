// trafficlight.ts
// 🚦 The traffic light reads a diff and decides whether to connect.
//
//   🟢 T  lines were added and none was removed   -> connect
//   🔴 F  a line was removed                      -> do not connect
//   🟡 U  no diff, or a diff that cannot be read  -> hold
//
// The code is exported inside a writing frame as .rso, with one highlight colour only.
//
// Run (Node 22.6 or newer):
//   node --experimental-strip-types trafficlight.ts [diff-file] [out.rso]
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";

type TFU = "T" | "F" | "U";
type Light = "🟢" | "🔴" | "🟡";

const HIGHLIGHT = "#BEBBDE"; // the only colour of the frame
const WORDS = ["if", "else", "true", "false", "return", "not"]; // what the frame highlights

const not = (v: TFU): TFU => {
  if (v === "T") { return "F"; }
  else if (v === "F") { return "T"; }
  else { return "U"; }
};

// ---------- the diff ----------
type Count = { added: number; removed: number; files: number; readable: boolean };

const count = (diff: string): Count => {
  const c: Count = { added: 0, removed: 0, files: 0, readable: false };
  for (const line of diff.split("\n")) {
    if (line.startsWith("+++ ") || line.startsWith("--- ")) { c.files += line.startsWith("+++ ") ? 1 : 0; c.readable = true; }
    else if (line.startsWith("@@")) { c.readable = true; }
    else if (line.startsWith("+")) { c.added += 1; }
    else if (line.startsWith("-")) { c.removed += 1; }
  }
  return c;
};

// ---------- the light ----------
const decide = (c: Count): TFU => {
  if (not(c.readable ? "T" : "F") === "T") { return "U"; }
  else if (c.removed > 0) { return "F"; }
  else if (c.added > 0) { return "T"; }
  else { return "U"; }
};

const light = (v: TFU): Light => {
  if (v === "T") { return "🟢"; }
  else if (v === "F") { return "🔴"; }
  else { return "🟡"; }
};

// 1 connect, 0 do not connect, null hold
const connect = (v: TFU): 1 | 0 | null => {
  if (v === "T") { return 1; }
  else if (v === "F") { return 0; }
  else { return null; }
};

// ---------- the writing frame ----------
// spans are [start,end) in UTF-16 units of the line; every span has the one colour
const spans = (line: string): [number, number][] => {
  const out: [number, number][] = [];
  const re = new RegExp("\\b(" + WORDS.join("|") + ")\\b", "g");
  const code = line.split("//")[0];
  for (const m of code.matchAll(re)) { out.push([m.index, m.index + m[0].length]); }
  return out;
};

const sha256 = (s: string): string => createHash("sha256").update(s, "utf8").digest("hex");

// .rso — one header block, one line per source line:  NNNN|start-end,start-end|text
const toRSO = (name: string, source: string, diff: string): string => {
  const c = count(diff);
  const v = decide(c);
  const lines = source.split("\n");
  const head = [
    "RSO/1",
    "frame=writing",
    "highlight=" + HIGHLIGHT,
    "words=" + WORDS.join(","),
    "source=" + name,
    "sha256=" + sha256(source),
    "lines=" + lines.length,
    "diff=+" + c.added + " -" + c.removed + " files=" + c.files + " readable=" + (c.readable ? 1 : 0),
    "light=" + light(v) + " " + v,
    "connect=" + String(connect(v)),
    "---",
  ];
  const body = lines.map((text, i) =>
    String(i + 1).padStart(4, "0") + "|" + spans(text).map(([a, b]) => a + "-" + b).join(",") + "|" + text);
  return head.concat(body).join("\n") + "\n";
};

// reading it back: the header as a map, the source rebuilt from the lines
const fromRSO = (rso: string): { head: Record<string, string>; source: string; marks: number } => {
  const all = rso.replace(/\n$/, "").split("\n");
  const cut = all.indexOf("---");
  const head: Record<string, string> = {};
  for (const h of all.slice(1, cut)) { const i = h.indexOf("="); head[h.slice(0, i)] = h.slice(i + 1); }
  let marks = 0;
  const source = all.slice(cut + 1).map(l => {
    const a = l.indexOf("|"), b = l.indexOf("|", a + 1);
    marks += l.slice(a + 1, b) === "" ? 0 : l.slice(a + 1, b).split(",").length;
    return l.slice(b + 1);
  }).join("\n");
  return { head, source, marks };
};

// ---------- self-test, then the export ----------
const assert = (ok: boolean, label: string): void => { if (not(ok ? "T" : "F") === "T") { throw new Error(label); } };

const ADD = "--- a/f\n+++ b/f\n@@ -1 +1,2 @@\n one\n+two\n";
const DEL = "--- a/f\n+++ b/f\n@@ -1,2 +1 @@\n one\n-two\n";
const BOTH = "--- a/f\n+++ b/f\n@@ -1 +1 @@\n-one\n+uno\n";
assert(decide(count(ADD)) === "T" && connect("T") === 1, "ADD");
assert(decide(count(DEL)) === "F" && connect("F") === 0, "DEL");
assert(decide(count(BOTH)) === "F", "BOTH");
assert(decide(count("")) === "U" && connect("U") === null, "EMPTY");
assert(decide(count("not a diff\n")) === "U", "UNREADABLE");
assert(not("T") === "F" && not("F") === "T" && not("U") === "U", "NOT");
console.log("01 ADD  ", light("T"), "T connect=1");
console.log("02 DEL  ", light("F"), "F connect=0");
console.log("03 BOTH ", light("F"), "F connect=0   (a changed line is a removed line)");
console.log("04 EMPTY", light("U"), "U connect=null");

const self = readFileSync(process.argv[1], "utf8");
const diff = process.argv[2] ? readFileSync(process.argv[2], "utf8") : "";
const out = process.argv[3] ?? "trafficlight.rso";
const rso = toRSO("trafficlight.ts", self, diff);
writeFileSync(out, rso);

const back = fromRSO(rso);
assert(back.source === self && sha256(back.source) === back.head.sha256, "ROUNDTRIP");
assert(back.head.highlight === HIGHLIGHT, "ONE_COLOUR");
console.log("05 RSO  ", out, "|", back.head.lines, "lines |", back.marks, "marks, all", back.head.highlight);
console.log("06 LIGHT", back.head.light, "| diff", back.head.diff, "| connect=" + back.head.connect);
