// TODO: Implement tonic depolarization which is a constant input current that makes the neuron more likely to fire. 
//       This could be implemented as a bias in the linear layer, or as a constant input added to the MEMBRANE_V.
// TODO: If the input is negative we need to make sure we handle a negative representation of the weight and make sure we don't underflow the MEMBRANE_V below 0.
// TODO: In our python model we are assuming that the decay ALWAYS happens before anything, so in every timestep we have decay + everything else. Need to change the logic here to reflect that.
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
    localparam int calc_potential = 0;

    // Output
    logic signed [POTENTIAL_WIDTH-1:0] MEMBRANE_V;

    assign sOUT = (MEMBRANE_V >= POTENTIAL_WIDTH'(THRESH));

    always_ff @(posedge CLK) begin
        if (MEMBRANE_V < GATE)
            calc_potential = MEMBRANE_V + ((GATE - MEMBRANE_V) >> REFRACTORY_PERIOD);
        else
            calc_potential = MEMBRANE_V - ((MEMBRANE_V - GATE) >> DECAY_SHIFT);

        if (RST || (!synapse_in.fire && sOUT)) begin
            MEMBRANE_V <= '0;
        end else if (synapse_in.fire && !sOUT) begin
            // Perform math and saturation check in the same step
            //TODO
            //Check if MEMBRANE_V truncation to threshold is necessary or problematic

            //TODO
            //Handle underflow with negative weight causing MEMBRANE_V to drop below 0

            //TODO
            //Handle negative weight underflow at the same time as neuron fire
            
            // Truncation doesn't seem to be part of Norse, it seems to just allow the voltage to go above the threshold and then fire, but we can try both and see what happens.
            if ((MEMBRANE_V + synapse_in.weight) >= THRESH)
                MEMBRANE_V <= POTENTIAL_WIDTH'(THRESH); 
            else
                if ((MEMBRANE_V + synapse_in.weight) >= 0)
                    MEMBRANE_V <= POTENTIAL_WIDTH'(MEMBRANE_V + synapse_in.weight);
                else
                    MEMBRANE_V <= '0;
        end else if (synapse_in.fire && sOUT) begin
            MEMBRANE_V <= POTENTIAL_WIDTH'(synapse_in.weight);
    end

endmodule