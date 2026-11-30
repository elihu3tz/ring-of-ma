# Base R: null center, finite shell area, normalized reservoir.
godot <- list(payload_bytes=NULL, density_matrix=NULL, bloch_vector=NULL)
envelope_area <- 4*pi
stopifnot(is.null(godot$payload_bytes), is.null(godot$density_matrix),
          is.null(godot$bloch_vector), envelope_area > 0)

density <- function(qin, qout) {
  if (is.null(qin) || is.null(qout)) return(list(status="UNOBSERVED", rho=NULL))
  stopifnot(is.finite(qin), is.finite(qout), qin>=0, qout>=0)
  if (qin+qout==0) return(list(status="NO_FLOW", rho=NULL))
  p <- qout/(qin+qout)
  rho <- diag(c(p,1-p))
  stopifnot(abs(sum(diag(rho))-1)<1e-12, min(eigen(rho, symmetric=TRUE, only.values=TRUE)$values)>=-1e-12)
  list(status=if(abs(qin-qout)<=1e-12) "BALANCED" else "RESIDUAL", rho=rho)
}
balanced <- density(1,1)
stopifnot(isTRUE(all.equal(balanced$rho, diag(2)/2)),
          density(NULL,1)$status=="UNOBSERVED", density(0,0)$status=="NO_FLOW")

reservoir <- function(qin, qreturn, dt=.05, steps=400L) {
  p <- 0
  thresholds <- c(.20,.25,.30)
  max_residual <- 0
  for (i in seq_len(steps)) {
    vents <- pmax(0,p-thresholds)
    out <- qreturn+sum(vents)
    next_p <- p+dt*(qin-out)
    max_residual <- max(max_residual, abs(next_p-p-dt*(qin-out)))
    p <- next_p
  }
  vents <- pmax(0,p-thresholds)
  out <- qreturn+sum(vents)
  list(pressure=p, vents=vents, net=qin-out, max_residual=max_residual,
       direction=density(qin,out))
}
a <- reservoir(1,1)
b <- reservoir(1,.7)
stopifnot(abs(a$pressure)<1e-12, abs(b$pressure-.35)<1e-8,
          max(abs(b$vents-c(.15,.10,.05)))<1e-8,
          abs(b$net)<1e-12, b$max_residual<1e-12)
cat(sprintf("R PASS | GODOT=NULL | envelope=%.15g | pressure=%.15g | vents=%s | residual=%.3g\n",
            envelope_area,b$pressure,paste(format(b$vents,digits=8),collapse=","),b$max_residual))

ma_hive_verify <- function(population, workers, cells, intervals) {
  stopifnot(population == workers+1, workers == 2*choose(35,2),
            cells == 64, workers == 38*19+26*18, intervals == 15)
  cat(sprintf("R HIVE PASS | %d population | %d workers | %d cells | %d intervals\n",
              population,workers,cells,intervals))
  invisible(TRUE)
}
