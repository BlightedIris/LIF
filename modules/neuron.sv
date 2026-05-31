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
    input logic CLK, RST,
    input logic [INPUT_C-1:0] sINs,
    output logic sOUT
);
    // Vars
    localparam DECAY_SHIFT = $clog2(DECAY);
    localparam int POTENTIAL_WIDTH = $clog2(THRESH + 1) + 1;

    logic [POTENTIAL_WIDTH:0] MEMBRANE_V;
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

    assign sOUT = (MEMBRANE_V >= (POTENTIAL_WIDTH+1)'(THRESH));
    assign decayed_voltage = MEMBRANE_V - ((MEMBRANE_V - (POTENTIAL_WIDTH+1)'(GATE)) >> DECAY_SHIFT) + (POTENTIAL_WIDTH+1)'(BIAS);
    assign refractory_voltage = MEMBRANE_V + (((POTENTIAL_WIDTH+1)'(GATE) - MEMBRANE_V) >> REFRACTORY_PERIOD) + (POTENTIAL_WIDTH+1)'(BIAS);
    assign base_voltage = (MEMBRANE_V < (POTENTIAL_WIDTH+1)'(GATE)) ? refractory_voltage : decayed_voltage;
    
    always_ff @(posedge CLK) begin
        logic signed [B_DEPTH-1:0] next_voltage;

        // Decay is supposed to always occurr
        if (RST || sOUT) begin
            MEMBRANE_V <= '0;
        end else begin
                next_voltage = $signed(B_DEPTH'(base_voltage)) + $signed(synaptic_current);

            // Clamp to [0, THRESH] so membrane potential never goes negative or wraps.
            if (next_voltage < 0) begin
                MEMBRANE_V <= '0;
            end else if (next_voltage > B_DEPTH'(THRESH)) begin
                MEMBRANE_V <= (POTENTIAL_WIDTH+1)'(THRESH);
            end else begin
                MEMBRANE_V <= (POTENTIAL_WIDTH+1)'(next_voltage);
            end
        end

    end

endmodule
