-- Lean 4 model: logical positions, not a proof of live flow.
def cells : Nat := 1190
def payload : Nat := 2380
def frame (i : Nat) : Nat × Nat × Nat :=
  ((2*i) % payload, (2*i+1) % payload, (2*(i+1)) % payload)

theorem payloadCount : cells * 2 = payload := by decide
theorem representedCount : cells * 3 = 3570 := by decide
theorem overlap (i : Nat) : (frame i).2.2 = (frame (i+1)).1 := by rfl
theorem tailClosure : (frame 1189).2.2 = (frame 0).1 := by decide

inductive Bit where
  | zero | one | unknown
  deriving DecidableEq, Repr

def complement : Bit → Bit
  | .zero => .one
  | .one => .zero
  | .unknown => .unknown

theorem involution (b : Bit) : complement (complement b) = b := by
  cases b <;> rfl
