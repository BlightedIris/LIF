// One input-layer core: it owns the membrane state for its slice of the input
// neurons and folds one pixel into one neuron per cycle.
//
// The parent sequences it as a two stage pipeline, because the state memory
// reads on a clock edge:
//   stage 0  drive rd_index         -> the state for that neuron is fetched
//   stage 1  drive wr_index + pixel -> accumulate, spike, write the state back
// wr_index is just rd_index delayed by the parent, so the parent can walk the
// neurons one per cycle and keep both stages busy.
//
// Membrane state is not reset by rst: the parent walks every index once with
// `clear` asserted after reset, which zeroes the memory without needing a
// reset fanout across the whole array.
module input_neuron_calc #(
    parameter int NEURON_COUNT,
    parameter int DATA_DEPTH,
    parameter int POTENTIAL_DEPTH,
    parameter int THRESHOLD       = (1 << DATA_DEPTH) - 1
) (
    input logic                            clk,
    input logic [$clog2(NEURON_COUNT)-1:0] rd_index,
    input logic [$clog2(NEURON_COUNT)-1:0] wr_index,
    input logic                            update,
    input logic                            clear,
    input logic [          DATA_DEPTH-1:0] pixel,

    output logic sOUT
);

    // `ramstyle`, not `ram_style`: that is the spelling Quartus recognises.
    // With the wrong one it silently ignores the hint and tries to build the
    // memory out of registers.
    (* ramstyle = "M10K" *)
    logic [POTENTIAL_DEPTH-1:0] membrane      [NEURON_COUNT]  /*verilator public*/;
    logic [POTENTIAL_DEPTH-1:0] state_q;

    logic [POTENTIAL_DEPTH-1:0] potential_out;

    pixel_accumulator #(
        .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
        .DATA_DEPTH(DATA_DEPTH),
        .THRESHOLD(THRESHOLD)
    ) accumulator (
        .potential_in (state_q),
        .pixel_data_in(pixel),
        .potential_out(potential_out),
        .sOUT         (sOUT)
    );

    always_ff @(posedge clk) begin
        state_q <= membrane[rd_index];
        if (clear) begin
            membrane[wr_index] <= '0;
        end
        else if (update) begin
            membrane[wr_index] <= potential_out;
        end
    end

endmodule
