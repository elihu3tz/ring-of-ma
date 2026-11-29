module core_pi_arc_tb;
  reg clk=0, reset=1, advance=0;
  wire [3:0] step;
  wire [14:0] marker_mask;
  wire done;
  integer i;
  core_pi_arc dut(clk,reset,advance,step,marker_mask,done);
  always #5 clk=~clk;
  initial begin
    @(posedge clk); #1; reset=0;
    for(i=0;i<=15;i=i+1) begin
      if(step!==i[3:0] || marker_mask!==(15'b1 << ((1+i)%15)) || done!==(i==15))
        $fatal(1,"pi arc sample %0d mismatch",i);
      advance=1;
      @(posedge clk); #1;
    end
    if(step!==4'd15 || !done) $fatal(1,"endpoint must hold");
    $display("PASS: exact 16-sample symbolic pi arc");
    $finish;
  end
endmodule
