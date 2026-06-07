module lif_input_layer_template #(
    parameter int N_NEURONS,
    parameter int INPUT_VALUE_RANGE
) (
    input logic CLK, 
    input logic RST,
    input logic [N_NEURONS-1:0][INPUT_RANGE-1:0] DATA_IN,
    output logic [N_NEURONS-1:0] sOUTs
);

    // PTSV: models/input_neuron.sv

endmodule