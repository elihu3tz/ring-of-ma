# Embedded R runtime entry point; the standalone Rscript host remains unchanged.
ma_pyc_run <- function(path) {
  allowed <- c("scripts/ma_godot_volume.pyc", "scripts/ma_integrity.pyc", "scripts/ma_comm_probe.pyc")
  if (length(path) != 1L || !(path %in% allowed)) stop("expected a known PYC path")
  if (!file.exists(path)) stop("PYC missing")
  cfg <- reticulate::py_config()
  if (!startsWith(as.character(cfg$version), "3.12")) stop("CPython 3.12 required")
  py <- reticulate::py
  py$ma_pyc_path <- normalizePath(path, mustWork = TRUE)
  reticulate::py_capture_output(reticulate::py_run_string(paste(
    "import importlib.util, pathlib, runpy, sys",
    "p = pathlib.Path(ma_pyc_path)",
    "assert sys.implementation.name == 'cpython'",
    "data = p.read_bytes()",
    "assert data[:4] == importlib.util.MAGIC_NUMBER",
    "assert data[4:8] == b'\\x03\\x00\\x00\\x00'",
    "assert data[8:16] == importlib.util.source_hash(p.with_suffix('.py').read_bytes())",
    "runpy.run_path(str(p), run_name='__main__')",
    "sys.stdout.flush()",
    sep = "\n"
  )), type = "stdout")
}

# Native library is a local R-runtime artifact, never a tracked binary.
ma_dyn_init <- function(path) {
  if (!file.exists(path)) stop("libdyn.so missing; build the R runtime native library")
  dll <- dyn.load(normalizePath(path, mustWork=TRUE), local=TRUE, now=TRUE)
  sym <- function(name) getNativeSymbolInfo(name, PACKAGE=dll)
  abi <- .C(sym("ma_dyn_r_abi"), version=integer(1))$version
  if (abi != 1L) stop("libdyn ABI mismatch")
  s <- .C(sym("ma_dyn_r_sphere"), xyz=as.double(c(3,4,0)), out=double(3), status=integer(1))
  a <- .C(sym("ma_dyn_r_split"), volume=as.double(pi), out=double(3), status=integer(1))
  stopifnot(s$status == 0L, isTRUE(all.equal(s$out, c(5,100*pi,500*pi/3))),
            a$status == 0L, isTRUE(all.equal(a$out, c(pi/4,3*pi/4,0))))
  assign(".ma_dyn_dll", dll, envir=.GlobalEnv)
  cat("LIBDYN | ABI 1 | sphere and 25/75 split PASS\n")
  invisible(TRUE)
}

# Compare the native calculation to the actual packed, pinned core geometry.
ma_dyn_verify_core <- function(radius, area, volume) {
  stopifnot(is.finite(radius), radius >= 0, is.finite(area), is.finite(volume))
  sym <- getNativeSymbolInfo("ma_dyn_r_sphere", PACKAGE=.ma_dyn_dll)
  s <- .C(sym, xyz=as.double(c(radius,0,0)), out=double(3), status=integer(1))
  stopifnot(s$status == 0L,
            isTRUE(all.equal(s$out, c(radius,area,volume), tolerance=1e-12)))
  cat("LIBDYN | PACKED MARS CORE | geometry PASS\n")
  invisible(TRUE)
}
