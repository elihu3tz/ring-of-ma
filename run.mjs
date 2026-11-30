// run.mjs — reads fet.mos as it is, and passes through it what the two files hold. Nothing in fet.mos is changed.
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { stripTypeScriptTypes } from "node:module";
import vm from "node:vm";
import { execFileSync } from "node:child_process";

const sha = f => createHash("sha256").update(readFileSync(f)).digest("hex");
const link = readFileSync("fet.mos", "utf8");
const ctx = vm.createContext({});
vm.runInContext(stripTypeScriptTypes(link) + "\n;globalThis.L = { HIGHLIGHT, CHANNEL, trafficLight, diffs };", ctx);
const { HIGHLIGHT, CHANNEL, trafficLight } = ctx.L;

// side A: bithop.go — the hop line of its own self-test (required, seen, sha2)
const go = execFileSync("go", ["run", "bithop.go"], { env: { ...process.env, GO111MODULE: "off" } }).toString();
const hop = Object.fromEntries(go.split("\n")[0].split("|").filter(x => x.includes("=")).map(x => x.split("=")));
const required = parseInt(hop.required, 2);
// side B: trafficlight.rso — its header
const head = Object.fromEntries(readFileSync("trafficlight.rso", "utf8").split("\n---\n")[0].split("\n").slice(1).map(l => [l.slice(0, l.indexOf("=")), l.slice(l.indexOf("=") + 1)]));

const b3 = n => n.toString(2).padStart(3, "0");
const row = (name, p, c) => { const r = trafficLight(p, c); console.log(name.padEnd(34), b3(p.active), "→", b3(c.active), "|", r.light, r.state, "| delta", b3(r.diffs.delta), "shared", b3(r.diffs.shared), "unknown", b3(r.diffs.unknown), "integrity", r.diffs.integrity ? 1 : 0); return r; };

console.log("fet.mos      sha256", sha("fet.mos").slice(0, 16), "| highlight", HIGHLIGHT, "| channels", Object.entries(CHANNEL).map(([k, v]) => k + "=" + b3(v)).join(" "));
console.log("bithop.go    sha256", sha("bithop.go").slice(0, 16), "| hop sha2", hop.sha2.slice(0, 16), "required", hop.required);
console.log("trafficlight sha256", sha("trafficlight.rso").slice(0, 16), "| highlight", head.highlight, "| light", head.light);
console.log("same highlight on both sides of the link:", HIGHLIGHT === head.highlight ? 1 : 0);
console.log("");
const F = (active, sha2 = hop.sha2, known = required) => ({ known, active, sha2 });
row("hop, nothing seen, twice", F(0b000), F(0b000));
row("hop: Slack seen, twice", F(0b001), F(0b001));
row("hop: 001 then 011 (GitHub joins)", F(0b001), F(0b011));
row("hop: all three, twice", F(0b111), F(0b111));
row("hop: all three, body changed", F(0b111), F(0b111, "0".repeat(64)));
row("only Slack known, seen twice", F(0b001, hop.sha2, 0b001), F(0b001, hop.sha2, 0b001));
row("only Slack known, never seen", F(0b000, hop.sha2, 0b001), F(0b000, hop.sha2, 0b001));
row("bithop ↔ rso (two different files)", F(required, hop.sha2), F(required, head.sha256));
