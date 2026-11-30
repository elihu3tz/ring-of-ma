// bithop.go
// BITHOP — a bitmask of channels over one hashed hop, kept in a bare git.
//
//	SHA2 [ SHA1 │ SHA3 │ MD5 ]
//	       001    010    100
//	      Slack  GitHub  SendMessage
//
// SHA-256 is the spine: the hard integrity anchor of the whole hop.
// SHA-1 and MD5 are channel labels only: they say on which channel a hop was seen.
// SHA3-256 is the GitHub label and may also serve as a second verification.
// A label is never used to decide integrity; the anchor is never used as a channel.
//
// Run:
//
//	go run bithop.go        (Go 1.24 or newer: crypto/sha3 is in the standard library)
//
// The self-test works in a temporary bare repository on this machine.
// It performs no fetch and no push.
package main

import (
	"bytes"
	"crypto/md5"
	"crypto/sha1"
	"crypto/sha256"
	"crypto/sha3"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"strings"
)

// ============================================================
// 01 — DOMAINS
// ============================================================

type TFU string

const (
	T TFU = "T"
	F TFU = "F"
	U TFU = "U"
)

type Channel uint8

const (
	Slack       Channel = 0b001 // label: SHA-1
	GitHub      Channel = 0b010 // label: SHA3-256, also a second verification
	SendMessage Channel = 0b100 // label: MD5
	AllChannels Channel = 0b111
)

var ORDER = [...]Channel{Slack, GitHub, SendMessage}

var NAME = map[Channel]string{Slack: "Slack", GitHub: "GitHub", SendMessage: "SendMessage"}
var ALGO = map[Channel]string{Slack: "SHA1", GitHub: "SHA3", SendMessage: "MD5"}

func BIN3(c Channel) string { return fmt.Sprintf("%03b", uint8(c)&0b111) }

func VALID_MASK(c Channel) bool { return c <= AllChannels }

// ============================================================
// 02 — HASHES
// ============================================================

func SHA2(b []byte) string { s := sha256.Sum256(b); return hex.EncodeToString(s[:]) }
func SHA1(b []byte) string { s := sha1.Sum(b); return hex.EncodeToString(s[:]) }
func SHA3(b []byte) string { s := sha3.Sum256(b); return hex.EncodeToString(s[:]) }
func MD5(b []byte) string  { s := md5.Sum(b); return hex.EncodeToString(s[:]) }

// LABEL is the identifier a hop carries on one channel. It is not a proof.
func LABEL(c Channel, body []byte) string {
	switch c {
	case Slack:
		return SHA1(body)
	case GitHub:
		return SHA3(body)
	case SendMessage:
		return MD5(body)
	default:
		return ""
	}
}

// ============================================================
// 03 — THE HOP
// ============================================================

type Hop struct {
	From     string  `json:"FROM"`
	To       string  `json:"TO"`
	Nonce    string  `json:"NONCE"`
	Required Channel `json:"REQUIRED"` // the mask the hop must cross
	Seen     Channel `json:"SEEN"`     // the channels it was observed on
	Length   int     `json:"LENGTH"`
	SHA2     string  `json:"SHA2"` // the spine
	SHA1     string  `json:"SHA1"` // 001 Slack
	SHA3     string  `json:"SHA3"` // 010 GitHub
	MD5      string  `json:"MD5"`  // 100 SendMessage
}

func NEW_HOP(from, to, nonce string, required Channel, body []byte) (Hop, error) {
	if !VALID_MASK(required) || required == 0 {
		return Hop{}, errors.New("INVALID_MASK")
	}
	if from == "" || to == "" || nonce == "" {
		return Hop{}, errors.New("INVALID_ADDRESS")
	}
	return Hop{
		From: from, To: to, Nonce: nonce,
		Required: required, Seen: 0, Length: len(body),
		SHA2: SHA2(body), SHA1: SHA1(body), SHA3: SHA3(body), MD5: MD5(body),
	}, nil
}

func (h Hop) label(c Channel) string {
	switch c {
	case Slack:
		return h.SHA1
	case GitHub:
		return h.SHA3
	case SendMessage:
		return h.MD5
	default:
		return ""
	}
}

// ANCHOR checks the spine only. T: the body is the body that was hashed. F: it is not.
func (h Hop) ANCHOR(body []byte) TFU {
	if len(body) == h.Length && SHA2(body) == h.SHA2 {
		return T
	}
	return F
}

// SECOND is the optional second verification by SHA3. It never replaces the anchor.
func (h Hop) SECOND(body []byte) TFU {
	if SHA3(body) == h.SHA3 {
		return T
	}
	return F
}

// OBSERVE records that the hop was seen on one channel under the label that channel carried.
// T: the label is this hop's label on that channel, the bit is set.
// F: a label came on that channel and it is not this hop's. The bit is not set.
// U: the channel is not in the required mask, or it is not one channel.
func (h *Hop) OBSERVE(c Channel, label string) TFU {
	if c != Slack && c != GitHub && c != SendMessage {
		return U
	}
	if h.Required&c == 0 {
		return U
	}
	if label != h.label(c) {
		return F
	}
	h.Seen |= c
	return T
}

// STATE reads one channel of the hop in K3: T seen, U required and not yet seen, F never asked.
func (h Hop) STATE(c Channel) TFU {
	switch {
	case h.Required&c == 0:
		return F
	case h.Seen&c != 0:
		return T
	default:
		return U
	}
}

// COMPLETE: T when every required channel was seen; otherwise U. A missing channel is not F.
func (h Hop) COMPLETE() TFU {
	if h.Seen&h.Required == h.Required {
		return T
	}
	return U
}

func (h Hop) MISSING() Channel { return h.Required &^ h.Seen }

// JOIN merges two observations of the same hop (same spine): the seen bits are OR-ed.
func JOIN(a, b Hop) (Hop, error) {
	if a.SHA2 != b.SHA2 || a.Nonce != b.Nonce {
		return Hop{}, errors.New("DIFFERENT_HOP")
	}
	a.Seen |= b.Seen & a.Required
	return a, nil
}

// LINE is the hop as one CHNK line.
func (h Hop) LINE() string {
	return fmt.Sprintf(
		"CHNK|%s|%s|bithop|%s|required=%s|seen=%s|complete=%s|len=%d|sha2=%s|sha1=%s|sha3=%s|md5=%s",
		h.From, h.To, h.Nonce, BIN3(h.Required), BIN3(h.Seen), h.COMPLETE(),
		h.Length, h.SHA2, h.SHA1, h.SHA3, h.MD5,
	)
}

// ============================================================
// 04 — GIT BARE
//
// A hop is kept as one commit whose tree holds two blobs:
//
//	body      the bytes of the hop, exactly
//	hop.json  the record above
//
// under refs/heads/keep/bithop-<first 16 of SHA2>. The commit's parents are what it pulled.
// Git's own blob id is SHA-1 of "blob <len>\0" + body: it is not the Slack label SHA1(body).
// No push here. No force, no merge, no checkout.
// ============================================================

type Bare struct{ Dir string }

func (g Bare) git(input []byte, args ...string) (string, error) {
	cmd := exec.Command("git", append([]string{"--git-dir", g.Dir}, args...)...)
	cmd.Env = append(os.Environ(),
		"GIT_AUTHOR_NAME=bithop", "GIT_AUTHOR_EMAIL=bithop@localhost",
		"GIT_COMMITTER_NAME=bithop", "GIT_COMMITTER_EMAIL=bithop@localhost")
	if input != nil {
		cmd.Stdin = bytes.NewReader(input)
	}
	var stderr bytes.Buffer
	cmd.Stderr = &stderr
	out, err := cmd.Output()
	if err != nil {
		return "", fmt.Errorf("%w: %s", err, strings.TrimSpace(stderr.String()))
	}
	return strings.TrimRight(string(out), "\n"), nil
}

func KEEP_REF(h Hop) string { return "refs/heads/keep/bithop-" + h.SHA2[:16] }

// KEEP writes the hop and its body and returns the commit and the git blob id of the body.
func (g Bare) KEEP(h Hop, body []byte, parents ...string) (commit, blob string, err error) {
	if h.ANCHOR(body) != T {
		return "", "", errors.New("ANCHOR_F")
	}
	record, err := json.MarshalIndent(h, "", "  ")
	if err != nil {
		return "", "", err
	}
	if blob, err = g.git(body, "hash-object", "-w", "--stdin"); err != nil {
		return "", "", err
	}
	recordBlob, err := g.git(append(record, '\n'), "hash-object", "-w", "--stdin")
	if err != nil {
		return "", "", err
	}
	tree, err := g.git([]byte(fmt.Sprintf("100644 blob %s\tbody\n100644 blob %s\thop.json\n", blob, recordBlob)), "mktree")
	if err != nil {
		return "", "", err
	}
	args := []string{"commit-tree", tree, "-m", "bithop " + h.Nonce + " " + BIN3(h.Required) + " " + BIN3(h.Seen)}
	for _, p := range parents {
		args = append(args, "-p", p)
	}
	if commit, err = g.git(nil, args...); err != nil {
		return "", "", err
	}
	ref := KEEP_REF(h)
	if old, e := g.git(nil, "rev-parse", "-q", "--verify", ref); e == nil && old != "" {
		// the ref exists: the new commit must descend from it, nothing is overwritten
		if _, e := g.git(nil, "merge-base", "--is-ancestor", old, commit); e != nil {
			return "", "", errors.New("NOT_FAST_FORWARD")
		}
		_, err = g.git(nil, "update-ref", ref, commit, old)
	} else {
		_, err = g.git(nil, "update-ref", ref, commit, strings.Repeat("0", 40))
	}
	return commit, blob, err
}

// READ returns the hop and the body kept under a ref.
func (g Bare) READ(ref string) (Hop, []byte, error) {
	var h Hop
	record, err := g.git(nil, "cat-file", "blob", ref+":hop.json")
	if err != nil {
		return h, nil, err
	}
	if err = json.Unmarshal([]byte(record), &h); err != nil {
		return h, nil, err
	}
	cmd := exec.Command("git", "--git-dir", g.Dir, "cat-file", "blob", ref+":body")
	body, err := cmd.Output()
	return h, body, err
}

// ============================================================
// 05 — SELF-TEST. Local only.
// ============================================================

func ASSERT(ok bool, label string) {
	if !ok {
		panic(label)
	}
}

func main() {
	body := []byte("CHNK|GitBee|א|hello|MA-SLACK-SENDMESSAGE-001|HELLO 🐝→🍊")

	// 01 — a hop that must cross all three channels
	h, err := NEW_HOP("GitBee", "א", "MA-BITHOP-001", AllChannels, body)
	ASSERT(err == nil, "NEW_HOP")
	fmt.Println("01 HOP      :", h.LINE())
	ASSERT(h.ANCHOR(body) == T && h.SECOND(body) == T, "ANCHOR")
	ASSERT(h.COMPLETE() == U && h.MISSING() == AllChannels, "NOT_YET")

	// 02 — observed channel by channel: the mask fills, the hop closes
	for _, c := range ORDER {
		got := h.OBSERVE(c, LABEL(c, body))
		ASSERT(got == T, "OBSERVE")
		fmt.Printf("02 OBSERVE  : %-11s %s label=%s…  seen=%s complete=%s\n",
			NAME[c], BIN3(c), h.label(c)[:12], BIN3(h.Seen), h.COMPLETE())
	}
	ASSERT(h.COMPLETE() == T && h.MISSING() == 0, "COMPLETE")

	// 03 — one byte of the body flipped: the spine says F; the channel bits say nothing about it
	bad := bytes.Clone(body)
	bad[7] ^= 0x01
	ASSERT(h.ANCHOR(bad) == F && h.SECOND(bad) == F, "FLIP")
	fmt.Println("03 FLIP     : anchor", h.ANCHOR(bad), "second", h.SECOND(bad), "seen still", BIN3(h.Seen))

	// 04 — a wrong label on one channel: that bit stays 0, the anchor is untouched
	g, _ := NEW_HOP("GitBee", "א", "MA-BITHOP-002", Slack|SendMessage, body)
	ASSERT(g.OBSERVE(Slack, LABEL(Slack, body)) == T, "SLACK")
	ASSERT(g.OBSERVE(SendMessage, LABEL(Slack, body)) == F, "WRONG_LABEL")
	ASSERT(g.OBSERVE(GitHub, LABEL(GitHub, body)) == U, "NOT_REQUIRED")
	ASSERT(g.ANCHOR(body) == T && g.COMPLETE() == U && g.MISSING() == SendMessage, "PARTIAL")
	fmt.Println("04 LABEL    : required", BIN3(g.Required), "seen", BIN3(g.Seen),
		"missing", BIN3(g.MISSING()), "anchor", g.ANCHOR(body), "complete", g.COMPLETE())

	// 05 — every mask: which labels it asks for, and the K3 state of each channel
	for m := Channel(1); m <= AllChannels; m++ {
		x, _ := NEW_HOP("a", "b", "n", m, body)
		var ask []string
		for _, c := range ORDER {
			if m&c != 0 {
				ask = append(ask, ALGO[c])
			}
		}
		fmt.Printf("05 MASK     : %s  SHA2 [ %s ]  slack=%s github=%s sendmessage=%s\n",
			BIN3(m), strings.Join(ask, " │ "), x.STATE(Slack), x.STATE(GitHub), x.STATE(SendMessage))
	}
	_, err = NEW_HOP("a", "b", "n", 0, body)
	ASSERT(err != nil, "MASK_0")
	_, err = NEW_HOP("a", "b", "n", 0b1000, body)
	ASSERT(err != nil, "MASK_8")

	// 06 — two observers of the same hop, joined: 001 and 100 make 101
	a, _ := NEW_HOP("GitBee", "א", "MA-BITHOP-003", AllChannels, body)
	b := a
	a.OBSERVE(Slack, LABEL(Slack, body))
	b.OBSERVE(SendMessage, LABEL(SendMessage, body))
	j, err := JOIN(a, b)
	ASSERT(err == nil && j.Seen == Slack|SendMessage && j.COMPLETE() == U, "JOIN")
	other, _ := NEW_HOP("GitBee", "א", "MA-BITHOP-003", AllChannels, bad)
	_, err = JOIN(a, other)
	ASSERT(err != nil, "JOIN_DIFFERENT")
	fmt.Println("06 JOIN     :", BIN3(a.Seen), "|", BIN3(b.Seen), "=", BIN3(j.Seen), "missing", BIN3(j.MISSING()))

	// 07 — kept in a bare git and read back; then a second commit on the same keep, fast-forward only
	dir, err := os.MkdirTemp("", "bithop-*.git")
	ASSERT(err == nil, "TEMP")
	defer os.RemoveAll(dir)
	ASSERT(exec.Command("git", "init", "-q", "--bare", dir).Run() == nil, "INIT")
	repo := Bare{Dir: dir}

	c1, blob, err := repo.KEEP(a, body)
	ASSERT(err == nil, "KEEP")
	c2, _, err := repo.KEEP(j, body, c1)
	ASSERT(err == nil, "KEEP_FF")
	_, _, err = repo.KEEP(b, body) // no parent: would overwrite the keep
	ASSERT(err != nil, "KEEP_NOT_FF")

	back, got, err := repo.READ(KEEP_REF(j))
	ASSERT(err == nil, "READ")
	ASSERT(bytes.Equal(got, body) && back.ANCHOR(got) == T && back.Seen == j.Seen, "ROUNDTRIP")
	ASSERT(blob != SHA1(body), "GIT_BLOB_IS_NOT_THE_SLACK_LABEL")
	fmt.Println("07 GIT BARE :", KEEP_REF(j))
	fmt.Println("              commits", c1[:7], "→", c2[:7], "| body blob", blob[:12], "| SHA1(body)", SHA1(body)[:12])
	fmt.Println("              read back: anchor", back.ANCHOR(got), "seen", BIN3(back.Seen), "complete", back.COMPLETE())

	fmt.Println("RETURN      : T | GIT_PUSH NOT_EXECUTED")
}
