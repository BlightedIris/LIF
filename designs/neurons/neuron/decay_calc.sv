module decay_calc #(
    parameter int THRESHOLD_DEPTH,
    parameter int GATE_DEPTH,
    parameter int DECAY_DEPTH,
    parameter int REFRACTORY_POWER_DEPTH,
    parameter int POTENTIAL_DEPTH,
    parameter int BIAS_DEPTH
) 
(
    input logic clk,
    input logic rst,
    input logic en,
    input logic [POTENTIAL_DEPTH-1:0] weight_in,
    input logic [BIAS_DEPTH-1:0] bias,
    input logic [THRESHOLD_DEPTH-1:0] threshold,
    input logic [GATE_DEPTH-1:0] gate,
    input logic [DECAY_DEPTH-1:0] decay,
    input logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power,

    output logic [POTENTIAL_DEPTH-1:0] final_potential,
    output logic valid,
    output logic sOUT
);
    logic signed [POTENTIAL_DEPTH:0] membrane_v = '0;
    logic signed [POTENTIAL_DEPTH:0] decayed_voltage = '0;
    logic signed [POTENTIAL_DEPTH:0] refractory_voltage = '0;
    logic signed [POTENTIAL_DEPTH:0] base_voltage = '0;

    assign sOUT = (membrane_v >= threshold);
    assign decayed_voltage = membrane_v - ((membrane_v - gate) >> decay) + bias;
    assign refractory_voltage = membrane_v + ((gate - membrane_v) >> refractory_power) + bias;
    assign base_voltage = (membrane_v < gate) ? refractory_voltage : decayed_voltage;

    always_ff @(posedge clk) begin
        logic signed [POTENTIAL_DEPTH:0] next_voltage;

        if (rst || !en) begin
            final_potential <= '0;
            membrane_v      <= '0;
            valid           <= '0;
            sOUT            <= '0;
        end else if (en) begin
            next_voltage <= base_voltage + membrane_v;
            if (next_voltage < 0) begin
                membrane_v <= membrane_v - threshold;
            end else if (next_voltage > threshold) begin
                membrane_v <= threshold;
            end else begin
                membrane_v <= next_voltage;
            end
            valid <= 1;
        end
    end
endmodule
