import synapse_pkg::B_DEPTH;

module input_layer #(
    parameter int N_NEURONS,
    parameter int INPUT_VALUE_RANGE
) (
    input logic CLK, RST,
    input logic [N_NEURONS-1:0][INPUT_RANGE-1:0] DATA_IN,
    output logic [N_NEURONS-1:0] sOUTs
);
    genvar n;
    generate
        for (n=0; n < N_NEURONS; n++) begin: gen_in
            input_neuron #(
                .INPUT_VALUE_RANGE(INPUT_RANGE),
                .B_DEPTH(B_DEPTH)
            ) u_neuron (
                .CLK(CLK),
                .RST(RST),
                .STIMULUS(DATA_IN[n]),
                .sOUT(sOUTs[n])
            );
        end
    endgenerate

endmodule