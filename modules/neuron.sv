// TODO: If the input is negative we need to make sure we handle a negative representation of the weight and make sure we don't underflow the MEMBRANE_V below 0.
import synapse_pkg::*; // Fully visible import

module neuron
#(
    // not time. It corresponds to a scaling factor that dictates the curve of the algorythm.
    parameter int DECAY = 8, // Please use pow2 only! Makes the algo much more efficient!
    parameter int THRESH = 4000,
    parameter int REFRACTORY_PERIOD = 2, // Higher is slower recovery
    parameter int GATE = 2000,
    parameter int BIAS = 100
)(
    input logic CLK, RST,
    input synapse_t synapse_in,
    output logic sOUT
);
    // Vars
    localparam DECAY_SHIFT = $clog2(DECAY);
    localparam int POTENTIAL_WIDTH = $clog2(THRESH + 1) + 1;

    logic [POTENTIAL_WIDTH:0] MEMBRANE_V;
    logic [POTENTIAL_WIDTH:0] decayed_voltage;
    logic [POTENTIAL_WIDTH:0] refractory_voltage;
    logic [POTENTIAL_WIDTH:0] base_voltage;

    assign sOUT = (MEMBRANE_V >= (POTENTIAL_WIDTH+1)'(THRESH));
    assign decayed_voltage = MEMBRANE_V - ((MEMBRANE_V - (POTENTIAL_WIDTH+1)'(GATE)) >> DECAY_SHIFT) + (POTENTIAL_WIDTH+1)'(BIAS);
    assign refractory_voltage = MEMBRANE_V + (((POTENTIAL_WIDTH+1)'(GATE) - MEMBRANE_V) >> REFRACTORY_PERIOD) + (POTENTIAL_WIDTH+1)'(BIAS);
    assign base_voltage = (MEMBRANE_V < (POTENTIAL_WIDTH+1)'(GATE)) ? refractory_voltage : decayed_voltage;
    
    always_ff @(posedge CLK) begin
        logic signed [POTENTIAL_WIDTH+1:0] next_voltage;

        // Decay is supposed to always occurr
        if (RST || sOUT) begin
            MEMBRANE_V <= '0;
        end else begin
            next_voltage = $signed({1'b0, base_voltage});
            if (synapse_in.fire) begin
                next_voltage = next_voltage + $signed(synapse_in.weight);
            end

            // Clamp to [0, THRESH] so membrane potential never goes negative or wraps.
            if (next_voltage < 0) begin
                MEMBRANE_V <= '0;
            end else if (next_voltage > THRESH) begin
                MEMBRANE_V <= (POTENTIAL_WIDTH+1)'(THRESH);
            end else begin
                MEMBRANE_V <= (POTENTIAL_WIDTH+1)'(next_voltage);
            end
        end

    end

endmodule