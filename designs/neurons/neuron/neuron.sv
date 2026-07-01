module neuron
#(
    parameter int INPUT_C,
    parameter int DECAY,
    parameter int THRESH,
    parameter int REFRACTORY_PERIOD,
    parameter int GATE,
    parameter int BIAS,
    parameter int B_DEPTH
)(
    input logic clk, 
    input logic rst,
    input logic [INPUT_C-1:0] sINs,
    input logic signed [B_DEPTH-1:0] WEIGHTS [0:INPUT_C-1],
    output logic sOUT
);
    // Vars
    localparam DECAY_SHIFT = $clog2(DECAY);
    localparam int POTENTIAL_WIDTH = $clog2(THRESH + 1) + 1;

    logic [POTENTIAL_WIDTH:0] membrane_v;
    logic [POTENTIAL_WIDTH:0] decayed_voltage;
    logic [POTENTIAL_WIDTH:0] refractory_voltage;
    logic [POTENTIAL_WIDTH:0] base_voltage;
    logic signed [B_DEPTH-1:0] W_SUM;

    weight_manager #(
        .INPUT_C(INPUT_C),
        .B_DEPTH(B_DEPTH)
    ) u_weight_manager (
        .WEIGHTS(WEIGHTS),
        .sINs(sINs),
        .W_SUM(W_SUM)
    );

    assign sOUT = (membrane_v >= (POTENTIAL_WIDTH+1)'(THRESH));
    assign decayed_voltage = membrane_v - ((membrane_v - (POTENTIAL_WIDTH+1)'(GATE)) >> DECAY_SHIFT) + (POTENTIAL_WIDTH+1)'(BIAS);
    assign refractory_voltage = membrane_v + (((POTENTIAL_WIDTH+1)'(GATE) - membrane_v) >> REFRACTORY_PERIOD) + (POTENTIAL_WIDTH+1)'(BIAS);
    assign base_voltage = (membrane_v < (POTENTIAL_WIDTH+1)'(GATE)) ? refractory_voltage : decayed_voltage;
    
    always_ff @(posedge clk) begin
        logic signed [B_DEPTH-1:0] next_voltage;

        if (rst) begin
            membrane_v          <= '0;
            decayed_voltage     <= '0;
            refractory_voltage  <= '0;
            base_voltage        <= '0;
            synaptic_current    <= '0;
        end else begin
            // Decay is supposed to always occur
            if (sOUT) begin
                membrane_v <= '0;
            end else begin
                next_voltage = $signed(B_DEPTH'(base_voltage)) + $signed(synaptic_current);
                // Clamp to [0, THRESH] so membrane potential never goes negative or wraps.
                if (next_voltage < 0) begin
                    membrane_v <= '0;
                end else if (next_voltage > B_DEPTH'(THRESH)) begin
                    membrane_v <= (POTENTIAL_WIDTH+1)'(THRESH);
                end else begin
                    membrane_v <= (POTENTIAL_WIDTH+1)'(next_voltage);
                end
            end
        end
    end

endmodule
