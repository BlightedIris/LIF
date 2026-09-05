// The input layer's cell: it integrates pixel intensity and nothing else.
// There is no leak, gate or bias here - an input neuron exists purely to turn
// a pixel value into a spike train, so brightness maps straight onto firing
// rate.
//
// THRESHOLD is the brightest pixel the image format can carry (255 for 8-bit),
// which makes a fully bright pixel fire on every timestep and a half-bright
// one fire on every other. Firing resets by subtraction rather than to zero so
// the leftover charge carries forward and the rate stays proportional to
// intensity instead of being rounded down to 1/ceil(THRESHOLD/pixel).
//
// Purely combinational: the parent owns the per-neuron state and clocks the
// result back into its own memory.
module pixel_accumulator #(
    parameter int POTENTIAL_DEPTH,
    parameter int DATA_DEPTH,
    parameter int THRESHOLD       = (1 << DATA_DEPTH) - 1
) (
    input logic [POTENTIAL_DEPTH-1:0] potential_in,
    input logic [     DATA_DEPTH-1:0] pixel_data_in,

    output logic [POTENTIAL_DEPTH-1:0] potential_out,
    output logic                       sOUT
);

    // One bit wider than the state so a fully charged membrane plus the
    // brightest possible pixel cannot wrap before the threshold subtraction.
    logic [POTENTIAL_DEPTH:0] accumulated;

    assign accumulated   = potential_in + pixel_data_in;
    assign sOUT          = (accumulated >= THRESHOLD);
    assign potential_out = sOUT ? (accumulated - THRESHOLD) : accumulated;

endmodule
