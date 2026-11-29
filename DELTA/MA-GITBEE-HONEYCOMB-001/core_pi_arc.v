// Synthetic discrete traversal of MA's pi arc.
// Step 0 and step 15 share a symbolic marker position but are different samples.
module core_pi_arc(
    input wire clk, reset, advance,
    output reg [3:0] step,
    output wire [14:0] marker_mask,
    output wire done
);
  wire [3:0] position = (step == 4'd14) ? 4'd0 :
                         (step == 4'd15) ? 4'd1 : step + 4'd1;
  assign marker_mask = 15'b1 << position;
  assign done = step == 4'd15;
  always @(posedge clk) begin
    if(reset) step <= 0;
    else if(advance && !done) step <= step + 4'd1;
  end
endmodule
