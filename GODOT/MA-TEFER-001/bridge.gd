extends Node

signal mask_changed(known: int, passed: int, unknown: int)
const REQUIRED: int = 7
const NONCE: String = "MA-TEFER-MASK-001"
var known: int = 0
var passed: int = 0
var receipts: Dictionary = {}

func observe(bit: int, state: String, nonce: String, evidence: String) -> bool:
	if nonce != NONCE or bit not in [1, 2, 4] or state not in ["T", "F", "U"] or evidence.is_empty():
		return false
	if state == "U":
		return false
	var key := str(bit) + ":" + evidence
	if receipts.has(key):
		return false
	receipts[key] = state
	known |= bit
	if state == "T":
		passed |= bit
	else:
		passed &= ~bit
	mask_changed.emit(known, passed, REQUIRED & ~known)
	return true

func _ready() -> void:
	mask_changed.connect(_on_mask)
	observe(1, "T", NONCE, "Slack 1796058449.559049")
	observe(2, "T", NONCE, "GitHub #18 7285759773")

func _on_mask(k: int, p: int, u: int) -> void:
	print("MA | known=%02X pass=%02X unknown=%02X" % [k,p,u])
