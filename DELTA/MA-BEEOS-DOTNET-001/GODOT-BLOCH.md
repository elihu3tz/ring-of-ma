# GODOT at the center of the Bloch sphere

The normalized direction basis maps outgoing flux to |0> (+Z) and incoming
flux to |1> (-Z). For observed nonnegative flow magnitudes, z=(Qout-Qin)/
(Qout+Qin). Equal opposed flows give rho=I/2, Bloch vector (0,0,0), purity 1/2.
GODOT is a logical center with zero payload bytes, not a physical zero-energy
qubit or a literal empty quantum state. Missing flow is UNOBSERVED; both
measured zero gives NO_FLOW rather than a defined direction mixture.

Pressure is a separate normalized scalar: C dP/dt=Qin-Qreturn-sum(Qvolcano),
C=1, and each vent opens above a synthetic threshold. The three outlets
refer to Ascraeus, Pavonis, Arsia. No physical prediction or conversion from
symbolic mA to fluid flow is asserted. At equilibrium pressure can remain
positive while the Bloch direction imbalance returns to zero.

Run: python godot_bloch.py --plot godot-bloch.png (requires Qiskit, NumPy,
Matplotlib). Python syntax check passed; independent numerical reference
passed, but Qiskit is not installed here, so its native run/plot remains
unverified. See godot-bloch-result.json.
