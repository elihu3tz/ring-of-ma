# GitBee Honeycomb experiment

Independent synthetic model, based on the API handoff 3355e0021a8588e185e0aa668c8c2b571db4fe09.
Each hex cell has six URI links. Local neighbor masks distinguish known and active
signals; unknown is not measured zero. These masks are local to the cell and do
not allocate any global ACK bits. The FET comparison retains event, frame,
model commit, quantity and unit; direction reversal changes the residual sign.
The inclusive EPS deadband is ±0.05. No device connection or FUSE mutation.

Run:
- Python: python -m unittest -v test_honeycomb
- RDF sample: python honeycomb.py
- Verilog: iverilog -g2012 -s beelean_tb -o /tmp/beelean beelean.v beelean_tb.v; vvp /tmp/beelean
- R: Rscript eps.R

Python tests executed locally; Verilog and R sources are unexecuted because
their runtimes are absent. Fixed-point Verilog/R examples use milli-units for
the six synthetic cases; they do not replace the original FET decimal payload.
