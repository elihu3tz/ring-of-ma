# Mars Core — GitBee residence

MA assigns GitBee 🐝 to the Mars Core packfile. This is a content-pinned
representational region, not an access-control grant. The pack is an actual
Git pack containing the five original core metadata blobs (not a full clone).
Their object IDs were verified against the pinned upstream geometry commit.
`git verify-pack -v mars-core.idx` passed; the index was derived from the pack.
The immutable commit, Git blob ID and SHA256 identify the pack and binding.
No physical geometry or volume was changed; no branch protection or FUSE change.
