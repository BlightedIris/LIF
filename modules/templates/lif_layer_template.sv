import neuron_pkg::neuron_t;
module lif_layer_template #(
    parameter int N_NEURONS,
    parameter int PREV_LAYER_OUTPUTS,
    parameter neuron_t IN_CONNECTION_DATA [0:N_NEURONS-1]
) (
    input logic CLK,
    input logic RST,
    input logic sINs [0:PREV_LAYER_OUTPUTS-1],
    output logic sOUTs [0:N_NEURONS-1]
);
    lif_layer #(
        .N_NEURONS(N_NEURONS),
        .PREV_LAYER_OUTPUTS(PREV_LAYER_OUTPUTS),
        .IN_CONNECTION_DATA(IN_CONNECTION_DATA)
    ) layer (.CLK(CLK), .RST(RST), .sINs(sINs), .sOUTs(sOUTs));

endmodule