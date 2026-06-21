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
    input logic CLK, 
    input logic RST,
    input logic [INPUT_C-1:0] sINs,
    input logic signed [B_DEPTH-1:0] WEIGHTS [0:INPUT_C-1],
    output logic sOUT
);
    // Vars
    localparam DECAY_SHIFT = $clog2(DECAY);
    localparam int POTENTIAL_WIDTH = $clog2(THRESH + 1) + 1;

    logic [POTENTIAL_WIDTH:0] MEMBRANE_V;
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
            next_voltage = $signed(B_DEPTH'(base_voltage)) + $signed(W_SUM);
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
