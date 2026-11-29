# Synthetic fixture analysis only. Values supplied as exact milli-units.
eps <- function(delta_milli) {
  ifelse(is.na(delta_milli), "U", ifelse(abs(delta_milli) <= 50, "HOLD", "TRANSITION"))
}
stopifnot(identical(eps(c(NA,-51,-50,0,50,51)),
                    c("U","TRANSITION","HOLD","HOLD","HOLD","TRANSITION")))
