// Synthetic fixed-point residual: input is signed milli-units; valid=0 means U.
module beelean_eps(input wire valid, input wire signed [31:0] delta_milli,
                   output wire known, output wire transition);
  assign known = valid;
  assign transition = valid && ((delta_milli < -32'sd50) || (delta_milli > 32'sd50));
endmodule

module beelean_nand(input wire a_known,a_value,b_known,b_value,
                    output wire y_known,y_value);
  assign y_known = (a_known && !a_value) || (b_known && !b_value) ||
                   (a_known && b_known);
  assign y_value = y_known && !(a_known && a_value && b_known && b_value);
endmodule
