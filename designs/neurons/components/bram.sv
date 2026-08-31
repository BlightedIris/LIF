module bram #(
    parameter int    ADDR_COUNT,
    parameter int    ADDR_WIDTH,
    parameter string INIT_DATA,

    localparam int AddrCountDepth = $clog2(ADDR_COUNT)

) (
    input logic                      rst,
    clk,
    en,
    read,
    write,
    input logic [    ADDR_WIDTH-1:0] write_value,
    input logic [AddrCountDepth-1:0] address,

    output logic                  ready,
    invalid_addr,
    output logic [ADDR_WIDTH-1:0] entry
);

    (* ram_style = "block" *)
    logic [ADDR_WIDTH-1:0] ram[ADDR_COUNT]  /*verilator public*/;
    initial if (INIT_DATA != "") $readmemh(INIT_DATA, ram);

    always_ff @(posedge clk) begin
        if (rst) begin
            entry <= 0;
        end
        else if (en) begin
            if (write) begin
                ram[address] <= write_value;
            end
            else if (read) begin
                entry <= ram[address];
            end
        end
    end

    assign invalid_addr = address >= ADDR_COUNT;
    assign ready        = !read && !write && !rst;

endmodule
