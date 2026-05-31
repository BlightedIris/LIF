import neuron_pkg::neuron_t;
module lif_output_layer_template #(
    parameter int N_NEURONS,
    parameter int PREV_LAYER_OUTPUTS,
    parameter neuron_t IN_CONNECTION_DATA [0:N_NEURONS-1]
) (
    input logic CLK, 
    input logic RST,
    input logic [PREV_LAYER_OUTPUTS-1:0] sINs,
    output logic [N_NEURONS-1:0] sOUTs
);

    output_layer #(
        .N_NEURONS(N_NEURONS),
        .PREV_LAYER_OUTPUTS(PREV_LAYER_OUTPUTS),
        .IN_CONNECTION_DATA(IN_CONNECTION_DATA)
    ) layer (
        .CLK(CLK),
        .RST(RST),
        .sINs(sINs),
        .sOUTs(sOUTs)
    );

endmodule