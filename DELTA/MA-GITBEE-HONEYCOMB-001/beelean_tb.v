module beelean_tb;
  reg valid;
  reg signed [31:0] delta;
  wire known, transition;
  beelean_eps dut(valid,delta,known,transition);
  task check(input v, input signed [31:0] d, input k, input t);
    begin
      valid=v; delta=d; #1;
      if (known !== k || transition !== t) $fatal(1,"EPS mismatch");
    end
  endtask
  initial begin
    check(0,0,0,0);
    check(1,-51,1,1);
    check(1,-50,1,0);
    check(1,0,1,0);
    check(1,50,1,0);
    check(1,51,1,1);
    $display("PASS: six synthetic EPS inputs");
    $finish;
  end
endmodule
