module neuron
#(
    parameter int INPUT_C = 1,
    parameter int DECAY = 8, // pow2 only! 
    parameter int THRESH = 4000,
    parameter int REFRACTORY_PERIOD = 2, // pow2 only!
    parameter int GATE = 2000,
    parameter int BIAS = 100,
    parameter int B_DEPTH = 16,
    parameter logic signed [INPUT_C*B_DEPTH-1:0] WEIGHTS = {INPUT_C{B_DEPTH'(1)}}
)(
    input logic clk, rst,
    input logic [INPUT_C-1:0] sINs,
    output logic sOUT
);
    // Vars
    localparam DECAY_SHIFT = $clog2(DECAY);
    localparam int POTENTIAL_WIDTH = $clog2(THRESH + 1) + 1;

    logic [POTENTIAL_WIDTH:0] membrane_v;
    logic [POTENTIAL_WIDTH:0] decayed_voltage;
    logic [POTENTIAL_WIDTH:0] refractory_voltage;
    logic [POTENTIAL_WIDTH:0] base_voltage;
    logic signed [B_DEPTH-1:0] synaptic_current;

    weight_manager #(
        .INPUT_C(INPUT_C),
        .B_DEPTH(B_DEPTH),
        .WEIGHTS(WEIGHTS)
    ) u_weight_manager (
        .sINs(sINs),
        .W_Status(synaptic_current)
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
