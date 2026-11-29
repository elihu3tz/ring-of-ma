# MA Mars flow (synthetic)
Reference: DELTA/MA-MARS-FLOW-001.json at 60e71ac805021ec0f252569a234c42adb1a1cf0b.
Run `go test -v` and `go run .` from this directory.
Four tests passed with Go 1.27.4: reference, aggregate rejection, reverse/flat, invalid inputs.
The conserved quantity is synthetic tracer, not messages, tokens or actual Mars fluid.
CURRENT is not written or read by the executable.
