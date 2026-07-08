module decay_calc #(
    parameter int threshold_depth,
    parameter int gate_depth,
    parameter int decay_depth,
    parameter int refractory_power_depth,
    parameter int potential_depth,
    parameter int bias_depth
) 
(
    input logic clk,
    input logic rst,
    input logic en,
    input logic [potential_depth-1:0] sIN,
    input logic [bias_depth-1:0] bias,
    input logic [threshold_depth-1:0] threshold,
    input logic [gate_depth-1:0] gate,
    input logic [decay_depth-1:0] decay,
    input logic [refractory_power_depth-1:0] refractory_power,

    output logic [potential_depth-1:0] final_potential,
    output logic valid,
    output logic sOUT
);
    logic signed [potential_depth:0] membrane_v = '0;
    logic signed [potential_depth:0] decayed_voltage = '0;
    logic signed [potential_depth:0] refractory_voltage = '0;
    logic signed [potential_depth:0] base_voltage = '0;

    assign sOUT = (membrane_v >= threshold);
    assign decayed_voltage = membrane_v - ((membrane_v - gate) >> decay) + bias;
    assign refractory_voltage = membrane_v + ((gate - membrane_v) >> refractory_power) + bias;
    assign base_voltage = (membrane_v < gate) ? refractory_voltage : decayed_voltage;

    always_ff @(posedge clk) begin
        logic signed [potential_depth:0] next_voltage;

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
