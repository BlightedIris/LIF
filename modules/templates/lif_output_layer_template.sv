module lif_output_layer_template #(
    parameter int N_NEURONS,
    parameter int PREV_LAYER_OUTPUTS
) (
    input logic CLK, 
    input logic RST,
    input logic [PREV_LAYER_OUTPUTS-1:0] sINs,
    output logic [N_NEURONS-1:0] sOUTs
);

    // PTSV: models/neuron.sv

endmodule