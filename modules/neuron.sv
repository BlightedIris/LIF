module neuron 
    import synapse_pkg::*; //Fully visible import 
#(
    // not time. It corresponds to a scaling factor that dictates the curve of the algorythm.
    parameter int DECAY = 8, // Please use pow2 only! Makes the algo much more efficient!
    parameter int THRESH = 4000,
    parameter int REFRACTORY_PERIOD = 2, // Higher is slower recovery
    parameter int GATE = 2000

    
)(
    input logic CLK, RST,
    input synapse_t synapse_in,
    output logic sOUT
);


    // Vars
    localparam DECAY_SHIFT = $clog2(DECAY);
    localparam int POTENTIAL_WIDTH = $clog2(THRESH + 1) + 1;

    // Output
    logic signed [POTENTIAL_WIDTH-1:0] potential;

    assign sOUT = (potential >= POTENTIAL_WIDTH'(THRESH));


    always_ff @(posedge CLK) begin
        if (RST || (!synapse_in.fire && sOUT)) begin
            potential <= '0;
        end else if (synapse_in.fire && !sOUT) begin
            // Perform math and saturation check in the same step
            //TODO
            //Check if potential truncation to threshold is necessary or problematic

            //TODO
            //Handle underflow with negative weight causing potential to drop below 0

            //TODO
            //Handle negative weight underflow at the same time as neuron fire

            if ((potential + synapse_in.weight) >= THRESH)
                potential <= POTENTIAL_WIDTH'(THRESH);
            else
                if ((potential + synapse_in.weight) >= 0)
                    potential <= POTENTIAL_WIDTH'(potential + synapse_in.weight);
                else
                    potential <= '0;
        end else if (synapse_in.fire && sOUT) begin
            potential <= POTENTIAL_WIDTH'(synapse_in.weight);
        end else begin
            // Leaky decay
            if (potential < GATE)
                potential <= potential + ((GATE- potential) >> REFRACTORY_PERIOD); // how does settling to a non zero value implement a refractory period
            else
                potential <= potential - (potential >> DECAY_SHIFT);
        end
    end

endmodule