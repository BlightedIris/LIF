//bug 1: blocking assignment in comb statement (caused issues with overcharging)
//bug 2: removed sIN from sensitivity list - means routing time becomes a function of gate delays and routing - plus neuron firing double dip
//bug 3: neurons charge above membrane potential (do we want this?) normally a spike would top out at the membrane potential

module neuron #(
    parameter int B_DEPTH = 12,
    // not time. It corresponds to a scaling factor that dictates the curve of the algorythm.
    parameter int DECAY = 8, // Please use pow2 only! Makes the algo much more efficient!
    parameter int WEIGHT = 4000,
    parameter int THRESH = 4000,
    parameter int GATE = 30, // Not implemented
    parameter int INHIBIT = 2000 // Not implemented
    
)(
    input logic sIN, CLK, RST,
    output logic sOUT
);

/*     typedef struct {
        logic        fire;
        logic [6:0]  weight;
    } synapse; */
    
    // Vars
    localparam DECAY_SHIFT = $clog2(DECAY);

    // Output
    logic [B_DEPTH-1:0] potential, potential_next;

    assign sOUT = (potential >= B_DEPTH'(THRESH));

    // Reset Conditions
    logic rst;

    always_ff @(posedge CLK) begin
        if (RST || (!sIN && sOUT)) begin
            potential <= '0;
        end else if (sIN && !sOUT) begin
            // Perform math and saturation check in the same step
            //TODO
            //Check if potential truncation to threshold is necessary or problematic
            if ((potential + WEIGHT) >= THRESH)
                potential <= B_DEPTH'(THRESH);
            else
                potential <= B_DEPTH'(potential + WEIGHT);
        end else if (sIN && sOUT) begin
            potential <= B_DEPTH'(WEIGHT);
        end else begin
            // Leaky decay
            potential <= potential - (potential >> DECAY_SHIFT);
        end
    end

endmodule