# GODOT NULL at the center of the Bloch sphere

GODOT is an unobserved logical center: payload bytes, density matrix and Bloch
vector are null. Its plotting location (0,0,0) is only a geometric annotation.
The envelope remains a unit sphere with surface area 4π, regardless of the
unobserved center. No physical payload size or field is inferred from geometry.

The measured balance reference is a separate valid density matrix I/2 with
Bloch vector (0,0,0) and purity 1/2; it is not assigned to GODOT. Observed
nonnegative directional flow magnitudes map to z=(Qout-Qin)/(Qout+Qin).
Missing flow gives UNOBSERVED; both measured zero gives NO_FLOW.

Pressure remains a separate normalized scalar. C dP/dt=Qin-Qreturn-sum(Qvolcano),
C=1, with three synthetic threshold outlets (Ascraeus, Pavonis, Arsia).
A positive equilibrium pressure can coexist with zero measured directional
imbalance. The null center is not a pressure source or a zero-volume assertion.

Run: python godot_bloch.py --plot godot-bloch.png (Qiskit, NumPy, Matplotlib).
Independent numerical pressure reference passed; Qiskit native run not observed.
