module lif_input_layer_template #(
    parameter int N_NEURONS,
    parameter int INPUT_RANGE
) (
    input logic CLK, 
    input logic RST,
    input logic [N_NEURONS-1:0][INPUT_RANGE-1:0] DATA_IN,
    output logic [N_NEURONS-1:0] sOUTs
);

    input_layer #(
        .N_NEURONS(N_NEURONS),
        .INPUT_RANGE(INPUT_RANGE)
    ) layer (
        .CLK(CLK),
        .RST(RST),
        .DATA_IN(DATA_IN),
        .sOUTs(sOUTs)
    );

endmodule