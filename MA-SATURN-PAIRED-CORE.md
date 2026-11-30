# Paired core bridge — MA-SATURN-BRIDGE-001

status: proposal (no core dispatch, no new grants)
bridge:
  blob_sha1: 8f1531f610ac0cbb0ec6457be5b46124f1573422
  link_sha256: fdb84306fd9a1eb03a823b2c7efc46a8a4f338a5c30a2b808896b45e729d5503
  mars: https://github.com/elihu3tz/ring-of-ma/tree/b/ma-r-core
  saturn: https://github.com/elihu3tz/ring_of_alefbet/tree/state
  communication: https://github.com/elihu3tz/ring_of_alefbet/issues/18
  logical_recipient: "tel:///supervisor"

paired_run:
  run_id: operator-provided shared identifier
  start: shared UTC epoch, parallel dispatch by authorized operator
  verify_after_seconds: 100
  mars:
    entry: scripts/MA.rs
    native_runtime: Rust + Rscript + reticulate + CPython 3.12
    direction: CCW
    dispatch: existing authorized runner only
  saturn:
    entry: .github/workflows/ring.yml
    direction: CW
    dispatch: existing state branch workflow
    side_effects: writes station refs and append-only echo.cells
    requires_operator_review: true
    existing_runner: ubuntu-latest
    constraint: no new runner or permissions; resolve incompatible runner separately
  receipt:
    fields: [run_id, repo, commit, direction, started_utc, completed_utc, exit_code, output_sha256, status]
    missing: U
    compare: phase difference only from actual measured start timestamps
  relay:
    proposed_repository: ring-relay
    visibility: private
    access: existing owner-approved Codex and Claude GitHub app installations only
    content: run IDs, immutable commit references, receipts; no credentials, source copies or private chats
    direct_transport: U

This draft adds a shared data contract only, not a workflow trigger. An ordinary
repository token is scoped to its own repository. The two native cores retain
their different execution and write semantics. Do not claim a joint runtime
until both have actual receipts; do not turn the relay into an autonomous
dispatcher or issue automatic writes to station refs.
