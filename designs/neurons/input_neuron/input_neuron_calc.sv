module input_neuron_calc #(
    parameter int NEURON_COUNT,

    parameter int ADDR_COUNT,
    parameter int ADDR_WIDHT,
    parameter int ENTRY_DEPTH,


    parameter int DATA_DEPTH
) (
    input logic clk,
    rst,

    output [NEURON_COUNT-1:0] sOUTs
);

  always_ff @(posedge clk) begin

  end

endmodule
