//bug 1: blocking assignment in comb statement (caused issues with overcharging)
//bug 2: removed sIN from sensitivity list - means routing time becomes a function of gate delays and routing - plus neuron firing double dip
//bug 3: neurons charge above membrane POTENTIAL (do we want this?) normally a spike would top out at the membrane POTENTIAL

module neuron #(
    parameter int B_DEPTH = 12,
    // not time. It corresponds to a scaling factor that dictates the curve of the algorythm.
    parameter int DECAY   = 8,     // Please use pow2 only! Makes the algo much more efficient!
    parameter int WEIGHT  = 4000,
    parameter int THRESH  = 4000,
    parameter int GATE    = 30,    // Not implemented
    parameter int INHIBIT = 2000   // Not implemented

) (
    input  logic sIN,
    CLK,
    RST,
    output logic sOUT
);

    /*     typedef struct {
        logic        fire;
        logic [6:0]  weight;
    } synapse; */

    // Vars
    localparam DECAY_SHIFT = $clog2(DECAY);
    localparam int POTENTIAL_WIDTH = $clog2(THRESH + 1) + 1;

    // Output
    logic [B_DEPTH-1:0] POTENTIAL, POTENTIAL_next;

    assign sOUT = (POTENTIAL >= B_DEPTH'(THRESH));

    // Reset Conditions
    logic rst;

    assign sOUT = (MEMBRANE_V >= (POTENTIAL_WIDTH+1)'(THRESH));
    assign decayed_voltage = MEMBRANE_V - ((MEMBRANE_V - (POTENTIAL_WIDTH+1)'(GATE)) >> DECAY_SHIFT) + (POTENTIAL_WIDTH+1)'(BIAS);
    assign refractory_voltage = MEMBRANE_V + (((POTENTIAL_WIDTH+1)'(GATE) - MEMBRANE_V) >> REFRACTORY_PERIOD) + (POTENTIAL_WIDTH+1)'(BIAS);
    assign base_voltage = (MEMBRANE_V < (POTENTIAL_WIDTH+1)'(GATE)) ? refractory_voltage : decayed_voltage;
    
    always_ff @(posedge CLK) begin
        if (RST || (!sIN && sOUT)) begin
            POTENTIAL <= '0;
        end
        else if (sIN && !sOUT) begin
            // Perform math and saturation check in the same step
            //TODO
            //Check if POTENTIAL truncation to threshold is necessary or problematic
            if ((POTENTIAL + WEIGHT) >= THRESH) POTENTIAL <= B_DEPTH'(THRESH);
            else POTENTIAL <= B_DEPTH'(POTENTIAL + WEIGHT);
        end
        else if (sIN && sOUT) begin
            POTENTIAL <= B_DEPTH'(WEIGHT);
        end
        else begin
            // Leaky decay
            POTENTIAL <= POTENTIAL - (POTENTIAL >> DECAY_SHIFT);
        end

    end

endmodule
