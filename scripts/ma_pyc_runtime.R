# Embedded R runtime entry point; the standalone Rscript host remains unchanged.
ma_pyc_run <- function(path) {
  allowed <- c("scripts/ma_godot_volume.pyc", "scripts/ma_integrity.pyc")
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
