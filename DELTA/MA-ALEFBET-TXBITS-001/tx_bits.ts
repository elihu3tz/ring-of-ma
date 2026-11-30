// tx_bits.ts — byte + bit transmission, on top of git-agent-communication.ts v2
// Run the self-test: node tx_bits.ts
//
// Layer 1, FRAME (bytes):
//   [HEAD 1B][LEN 4B big-endian][BODY LEN bytes][CHK 1B]
//   HEAD = id6 << 2 | truth2     id6: 0..63 (62 + 2 reserved, 3E 3F)
//                                truth2: U=00  F=10  T=11  01=refused
//   CHK  = XOR of every byte before it
//
// Layer 2, BITS (whitespace, as RAW_SIGNAL in v2):
//   each byte -> one line: 8 symbols, MSB first, then LF (0x0A)
//   bit 1 = TAB (0x09)    bit 0 = INDENT spaces (0x20 x INDENT)
//
// Reading back, K3 (no binary cut):
//   a line that does not give exactly 8 readable bits -> that byte is U
//   any U byte                                       -> frame STATUS U (bytes kept as RESIDUAL)
//   all bytes read, CHK differs                      -> frame STATUS F (measured and wrong)
//   all bytes read, CHK equal                        -> frame STATUS T, truth from HEAD

export type Bit = 0 | 1;
export type TFU = "T" | "F" | "U";
export type Truth2 = "U" | "F" | "T" | "R"; // R = 01, refused
export type INDENT = 2 | 4 | 8;

const TAB = 0x09, SPACE = 0x20, LF = 0x0a;
const T2_BITS: Record<Truth2, number> = { U: 0b00, R: 0b01, F: 0b10, T: 0b11 };
const BITS_T2: Truth2[] = ["U", "R", "F", "T"];

// K3 NOT on the 2-bit truth: T<->F, U stays U, refused stays refused
export function NOT2(t: Truth2): Truth2 {
  return t === "T" ? "F" : t === "F" ? "T" : t;
}

// ---------- layer 1: frame ----------

export function HEAD(id6: number, truth: Truth2): number {
  if (!Number.isInteger(id6) || id6 < 0 || id6 > 63) throw new RangeError("id6");
  return ((id6 << 2) | T2_BITS[truth]) & 0xff;
}

export function READ_HEAD(head: number): { id6: number; truth: Truth2 } {
  return { id6: head >> 2, truth: BITS_T2[head & 0b11] };
}

function xor(bytes: Uint8Array): number {
  let c = 0;
  for (const b of bytes) c ^= b;
  return c;
}

export function FRAME(id6: number, truth: Truth2, body: Uint8Array): Uint8Array {
  if (body.length > 0xffffffff) throw new RangeError("LEN");
  const out = new Uint8Array(1 + 4 + body.length + 1);
  out[0] = HEAD(id6, truth);
  new DataView(out.buffer).setUint32(1, body.length, false); // big-endian
  out.set(body, 5);
  out[out.length - 1] = xor(out.subarray(0, out.length - 1));
  return out;
}

export interface Unframed {
  STATUS: TFU;
  id6: number | "U";
  truth: Truth2;
  body: Uint8Array | null;
  why: string;
}

export function UNFRAME(bytes: Uint8Array): Unframed {
  if (bytes.length < 6) return { STATUS: "U", id6: "U", truth: "U", body: null, why: "shorter than HEAD+LEN+CHK" };
  const len = new DataView(bytes.buffer, bytes.byteOffset).getUint32(1, false);
  if (bytes.length !== 6 + len) return { STATUS: "U", id6: "U", truth: "U", body: null, why: `LEN says ${len}, ${bytes.length - 6} body bytes came` };
  const { id6, truth } = READ_HEAD(bytes[0]);
  const chk = xor(bytes.subarray(0, bytes.length - 1));
  if (chk !== bytes[bytes.length - 1]) return { STATUS: "F", id6, truth, body: null, why: `CHK ${hex(chk)} != ${hex(bytes[bytes.length - 1])}` };
  return { STATUS: "T", id6, truth, body: bytes.slice(5, 5 + len), why: "" };
}

// ---------- layer 2: bits ----------

export function BYTE_TO_LINE(byte: number, indent: INDENT): number[] {
  const line: number[] = [];
  for (let i = 7; i >= 0; i--) {
    if ((byte >> i) & 1) line.push(TAB);
    else for (let k = 0; k < indent; k++) line.push(SPACE);
  }
  line.push(LF);
  return line;
}

export function TRANSMIT(bytes: Uint8Array, indent: INDENT): Uint8Array {
  const out: number[] = [];
  for (const b of bytes) out.push(...BYTE_TO_LINE(b, indent));
  return Uint8Array.from(out);
}

// one line (without its LF) -> a byte, or "U"
export function LINE_TO_BYTE(line: Uint8Array, indent: INDENT): number | "U" {
  const bits: Bit[] = [];
  let i = 0;
  while (i < line.length) {
    if (line[i] === TAB) { bits.push(1); i++; continue; }
    if (line[i] === SPACE) {
      let run = 0;
      while (i < line.length && line[i] === SPACE) { run++; i++; }
      if (run % indent !== 0) return "U"; // a run that is not whole zeros
      for (let k = 0; k < run / indent; k++) bits.push(0);
      continue;
    }
    return "U"; // a byte that is neither TAB nor SPACE
  }
  if (bits.length !== 8) return "U";
  return bits.reduce<number>((acc, b) => (acc << 1) | b, 0);
}

export interface Received {
  STATUS: TFU;
  bytes: (number | "U")[];
  frame: Unframed | null;
}

export function RECEIVE(stream: Uint8Array, indent: INDENT): Received {
  const bytes: (number | "U")[] = [];
  let start = 0;
  for (let i = 0; i < stream.length; i++) {
    if (stream[i] === LF) { bytes.push(LINE_TO_BYTE(stream.subarray(start, i), indent)); start = i + 1; }
  }
  if (start < stream.length) bytes.push("U"); // a last line with no LF
  if (bytes.some(b => b === "U")) return { STATUS: "U", bytes, frame: null };
  const frame = UNFRAME(Uint8Array.from(bytes as number[]));
  return { STATUS: frame.STATUS, bytes, frame };
}

// ---------- show ----------

export function hex(b: number): string { return b.toString(16).toUpperCase().padStart(2, "0"); }
export function bin(b: number): string { return b.toString(2).padStart(8, "0"); }
export function SHOW(stream: Uint8Array): string {
  return Array.from(stream, c => (c === TAB ? "→" : c === SPACE ? "·" : c === LF ? "↵\n" : "?")).join("");
}

// ---------- self-test ----------

function selfTest(): void {
  const enc = new TextEncoder();
  const body = enc.encode("CHNK|ג|ב|ping");
  const frame = FRAME(3, "T", body); // id6 3 = ג
  const wire = TRANSMIT(frame, 4);

  console.log("frame hex :", Array.from(frame, hex).join(" "));
  console.log("HEAD bits :", bin(frame[0]), "= id6", READ_HEAD(frame[0]).id6, "truth", READ_HEAD(frame[0]).truth);
  console.log("wire bytes:", wire.length, "(", frame.length, "lines )");
  console.log("first 2 lines on the wire (→ TAB=1, · SPACE, 4 per 0):");
  console.log(SHOW(wire).split("\n").slice(0, 2).join("\n"));

  const ok = RECEIVE(wire, 4);
  const okText = ok.frame?.body ? new TextDecoder().decode(ok.frame.body) : null;
  console.log("1 clean     :", ok.STATUS, ok.frame?.id6, ok.frame?.truth, JSON.stringify(okText));

  // tear line 5 (the first body byte): its first two spaces become TAB + SPACE -> a 3-space run, not whole zeros
  let lineStart = 0, seen = 0;
  for (let i = 0; i < wire.length && seen < 5; i++) if (wire[i] === LF) { seen++; lineStart = i + 1; }
  const bad = Uint8Array.from([...wire.subarray(0, lineStart), TAB, SPACE, ...wire.subarray(lineStart + 2)]);
  const u = RECEIVE(bad, 4);
  console.log("2 torn line :", u.STATUS, "bytes U at", u.bytes.map((b, i) => (b === "U" ? i : -1)).filter(i => i >= 0));

  const wrongChk = frame.slice(); wrongChk[6] ^= 0x01; // a clean bit flip in the body
  const f = RECEIVE(TRANSMIT(wrongChk, 4), 4);
  console.log("3 bit flip  :", f.STATUS, f.frame?.why);

  const short = RECEIVE(TRANSMIT(frame.subarray(0, frame.length - 3), 4), 4);
  console.log("4 cut short :", short.STATUS, short.frame?.why);

  console.log("5 NOT2      :", (["T", "F", "U", "R"] as Truth2[]).map(t => `${t}->${NOT2(t)}`).join(" "));
}

if (process.argv[1] && process.argv[1].endsWith("tx_bits.ts")) selfTest();
