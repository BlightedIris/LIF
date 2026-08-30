
module i_decay_calc #(
    parameter int THRESHOLD_DEPTH,
    parameter int GATE_DEPTH,
    parameter int DECAY_DEPTH,
    parameter int REFRACTORY_POWER_DEPTH,
    parameter int POTENTIAL_DEPTH,
    parameter int BIAS_DEPTH
) (
    input logic clk,
    input logic rst,
    input logic en,
    input logic [POTENTIAL_DEPTH-1:0] pixel_data_in,
    input logic [BIAS_DEPTH-1:0] bias,
    input logic [THRESHOLD_DEPTH-1:0] threshold,
    input logic [GATE_DEPTH-1:0] gate,
    input logic [DECAY_DEPTH-1:0] decay,
    input logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power,

    output logic [POTENTIAL_DEPTH-1:0] final_potential,
    output logic valid_o,
    output logic sOUT
);
  logic signed [POTENTIAL_DEPTH:0] membrane_v = '0;
  assign sOUT = (membrane_v >= threshold);
  assign final_potential = membrane_v;

  always_ff @(posedge clk) begin
    if (rst || !en) begin
      membrane_v <= '0;
      valid_o    <= '0;
    end else if (en) begin
      if (membrane_v < 0) begin
        membrane_v <= '0;
      end else if (membrane_v > threshold) begin
        membrane_v <= '0;
      end else begin
        membrane_v <= membrane_v + pixel_data_in;
      end
      valid_o <= 1;
    end
  end
endmodule
