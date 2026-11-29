# BeeOS

BeeOS is a local logical region between GitPackfile CORE and the modeled Mars
surface. The core home is pinned by gitbee-home.json; surface geometry is
referenced by the normalized polar-surface result rather than inferred as
a real geographic shell. Exact radial coordinates are not specified.
The boundaries are references, not new access permissions.

- One queen GitBee + C(35,2) FLIP + C(35,33) FLOP = 1191.
- Every pair has complementary u35 masks, with 2 and 33 set bits.
- Every worker directly inherits the logical parent GitBee.
- 1190 workers are allocated as 38 cells of 19 and 26 cells of 18.
  Queen is additional in cell 0; total 1191.
- Base-85 positional addresses are separate from b85-encoded signal frames.
- All signals are local, typed simulation data. No actual agent spawning,
  network communication, or permission inheritance.

Run python beeos.py to generate the population JSONL and Turtle model.
Run python -m unittest -v test_beeos.
