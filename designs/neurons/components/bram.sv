module bram #(
    parameter int ADDR_COUNT,
    parameter int ADDR_WIDTH,
    // Untyped rather than `string`: Quartus treats a string-typed parameter as
    // an aggregate value and refuses it outright.
    parameter     INIT_DATA = ""
) (
    input logic                          rst,
    clk,
    en,
    read,
    write,
    input logic [        ADDR_WIDTH-1:0] write_value,
    input logic [$clog2(ADDR_COUNT)-1:0] address,

    output logic                  ready,
    invalid_addr,
    output logic [ADDR_WIDTH-1:0] entry
);

    // `ramstyle`, not `ram_style`; see input_neuron_calc.sv.
    (* ramstyle = "M10K" *)
    logic [ADDR_WIDTH-1:0] ram[ADDR_COUNT]  /*verilator public*/;
    initial if (INIT_DATA != "") $readmemh(INIT_DATA, ram);

    // Shaped for Quartus' RAM inference, which is fussy in two ways that cost
    // an M10K block each if ignored:
    //
    //   - the write and the read have to be independent `if`s. Nesting the
    //     read inside `else if (en)` gives a read enable Quartus cannot map
    //     onto the block's rden, and it falls back to registers.
    //   - `entry` cannot be reset. It is the RAM's output register, and a
    //     reset on it cannot live inside the block.
    //
    // `!write` in the read condition keeps the original semantics exactly:
    // a read only happens on a cycle that is not writing.
    always_ff @(posedge clk) begin
        if (en && write) begin
            ram[address] <= write_value;
        end
        if (en && !write && read) begin
            entry <= ram[address];
        end
    end

    assign invalid_addr = address >= ADDR_COUNT;
    assign ready        = !read && !write && !rst;

endmodule
