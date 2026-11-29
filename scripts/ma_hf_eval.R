# R evaluation ledger: no solver or model grader is emulated.
sizes <- c(gsm8k=1319L, math_500=500L)
epochs <- 4L
expected <- sum(sizes)*epochs
ledger <- function(x) {
  stopifnot(all(c("dataset","row","epoch","correct") %in% names(x)))
  stopifnot(all(x$dataset %in% names(sizes)), all(x$row >= 0 & x$row < sizes[x$dataset]),
    all(x$row == as.integer(x$row)), all(x$epoch %in% seq_len(epochs)),
    all(is.na(x$correct) | x$correct %in% c(0,1)),
    !anyDuplicated(x[c("dataset","row","epoch")]))
  observed <- sum(!is.na(x$correct))
  complete <- observed == expected
  list(expected=expected, observed=observed, missing=expected-observed,
       observed_accuracy=if(observed) mean(x$correct,na.rm=TRUE) else NA_real_,
       pass_at_1=if(complete) mean(x$correct) else NA_real_, complete=complete)
}
empty <- data.frame(dataset=character(),row=integer(),epoch=integer(),correct=numeric())
stopifnot(ledger(empty)$missing==7276L, is.na(ledger(empty)$pass_at_1))
fixture <- data.frame(dataset=c("gsm8k","gsm8k"),row=c(0L,0L),epoch=c(1L,2L),correct=c(1,0))
stopifnot(ledger(fixture)$observed_accuracy==0.5,is.na(ledger(fixture)$pass_at_1))
stopifnot(inherits(try(ledger(rbind(fixture,fixture)),silent=TRUE),"try-error"))
args <- Sys.getenv("MA_EVAL_LEDGER",unset="")
result <- ledger(if(nzchar(args)) read.csv(args,stringsAsFactors=FALSE) else empty)
print(result)
cat("R PREFLIGHT PASS; full model evaluation is not implied.\n")
