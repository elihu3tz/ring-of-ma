# R base: symbolic positions and geometric points are separate.
step <- 0:15
theta <- step * pi / 15
position <- (step + 1) %% 15
x <- cos(theta)
y <- sin(theta)
stopifnot(length(theta)==16L,
          isTRUE(all.equal(x, -rev(x))),
          isTRUE(all.equal(y, rev(y))),
          position[1]==position[16],
          !any(abs(theta-pi/2) < 1e-12))
data.frame(step,theta,position,x,y)
