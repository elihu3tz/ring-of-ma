// MA core: R runtime binding, separate from Zig-only CI.
use std::process::{Command, ExitCode};

fn main() -> ExitCode {
    let probe = Command::new("Rscript")
        .args(["--vanilla", "-e",
               "stopifnot(requireNamespace('reticulate', quietly=TRUE)); print(R.version.string)"])
        .status();
    match probe {
        Ok(s) if s.success() => (),
        _ => {
            eprintln!("R runtime or reticulate unavailable");
            return ExitCode::FAILURE;
        }
    }
    // Workload is the existing prepared PYC, hosted by R.
    for path in ["scripts/ma_godot_volume.pyc", "scripts/ma_integrity.pyc"] {
        match Command::new("Rscript")
            .args(["--vanilla", "scripts/ma_pyc_host.R", path])
            .status() {
            Ok(s) if s.success() => (),
            _ => return ExitCode::FAILURE,
        }
    }
    ExitCode::SUCCESS
}
