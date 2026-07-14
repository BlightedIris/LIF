module decay_interface #(
    parameter int ENTRY_DEPTH
    parameter int POTENTIAL_DEPTH
    parameter int GATE_DEPTH,
    parameter int DECAY_DEPTH,
    parameter int REFRACTORY_POWER_DEPTH,
    parameter int BIAS_DEPTH
    parameter int THRESHOLD_DEPTH,
    parameter int CONNECTION_DEPTH,
    parameter int WEIGHT_DEPTH,
    parameter int INDEX_DEPTH
) (
    input logic en,
    input logic clk,
    input logic rst,
    input [ENTRY_DEPTH-1:0] entry,

    output [POTENTIAL_DEPTH-1:0] membrane_potential,
    output [POTENTIAL_DEPTH-1:0] weight_sum,
    output [GATE_DEPTH-1:0] gate,
    output [DECAY_DEPTH-1:0] decay,
    output [REFRACTORY_POWER_DEPTH-1:0] refractory_power,
    output [BIAS_DEPTH-1:0] bias,
    output [THRESHOLD_DEPTH-1:0] threshold, 
    output logic done
);

    int   count              = '0;
    logic ready              = '0;
    logic connection_count   = '0;
    logic current_weight_sum = '0;

    always_ff @(posedge clk) begin
        if (rst) begin
            refractory_power <= 0;
            weight_sum       <= 0;
            threshold        <= 0;
            decay            <= 0;
            gate             <= 0;
            bias             <= 0;
        end else if (en) begin
            ready <= '1;
        end else if (ready) begin
            count <= count + '1; 
            // Depends on packing structure. If that changes this will change as well!!! 
            if (count == 0) begin
                membrane_potential <= entry[ENTRY_DEPTH-1: ENTRY_DEPTH-POTENTIAL_DEPTH-1];
                connection_count <= entry[ENTRY_DEPTH-POTENTIAL_DEPTH-2:0];
            end else if (count == 1) begin
                gate <= entry[ENTRY_DEPTH-1:ENTRY_DEPTH-GATE_DEPTH-1];
                threshold <= entry[ENTRY_DEPTH-GATE_DEPTH-2:0];
            end else if (count == 2) begin
                bias <= entry[ENTRY_DEPTH-1:ENTRY_DEPTH-BIAS_DEPTH-1];
                decay <= entry[ENTRY_DEPTH-BIAS_DEPTH-2:ENTRY_DEPTH-BIAS_DEPTH-DECAY_DEPTH-2];
                decay <= entry[ENTRY_DEPTH-BIAS_DEPTH-DECAY_DEPTH-3:0];
            end else begin
                // Check with Ben if we are only getting the weights or if we get the inedexes as well
                // Assuming that we get the full entry and that order is (MSB) weight index weight index
                current_weight_sum <= current_weight_sum + entry[ENTRY_DEPTH-1:WEIGHT_DEPTH] + entry[ENTRY_DEPTH-WEIGHT_DEPTH-INDEX_DEPTH-1:INDEX_DEPTH-1] 
                if (count == connection_count) begin
                    ready <= '0;
                    done  <= '1;
                end
            end
        end
    end
    
    assign weight_sum = done ? current_weight_sum : '0;
endmodule