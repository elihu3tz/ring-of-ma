# MA–Saturn relay adapter (draft, not a live core)

Go module plus Julia codec. Both APIs use opaque `uint8` / `UInt8` bytes. Wire encoding is TAB=1, eight ASCII spaces=0, LF after each eight-bit byte. All 256 byte values are allowed; no UTF-8 decode or normalization at this layer. Any Hebrew address is separately encoded by the caller; this adapter preserves its bytes without reinterpretation. Decode error/nothing means U; do not equate a missing byte with 0.

Godot is local and excluded by this directory's .gitignore. This is an optional wire-codec adapter, not native MA.rs or Alefbet ring.yml execution and not a claim that Godot is installed. No automatic dispatch or cross-repo tokens. The required 100-second late observation applies to actual core dispatches; no execution has occurred on this draft. The user's 25% ignored-volume policy requires an agreed denominator and measurement; the ignore rule by itself does not prove 25%.

Related: [MA #20](https://github.com/elihu3tz/ring-of-ma/pull/20), [Alefbet #42](https://github.com/elihu3tz/ring_of_alefbet/pull/42).
