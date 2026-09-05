module image_loader #(
    parameter int ADDR_COUNT,
    parameter int ADDR_WIDTH
) (
    input logic clk,
    input logic rst,

    input logic                  load_start,
    input logic                  in_valid,
    input logic [ADDR_WIDTH-1:0] in_data,

    output logic in_ready,
    output logic busy,
    output logic image_valid,

    // pixel buffer write port
    output logic                          wr_en,
    output logic [$clog2(ADDR_COUNT)-1:0] wr_addr,
    output logic [        ADDR_WIDTH-1:0] wr_data
);

    localparam int AddrDepth = $clog2(ADDR_COUNT);

    // One bit wider than the address so the pointer can reach ADDR_COUNT when
    // ADDR_COUNT is a power of two.
    logic [AddrDepth:0] write_ptr;
    logic               accept;

    assign in_ready = busy;
    assign accept   = busy && in_valid;

    assign wr_en    = accept;
    assign wr_addr  = write_ptr[AddrDepth-1:0];
    assign wr_data  = in_data;

    always_ff @(posedge clk) begin
        if (rst) begin
            busy        <= '0;
            write_ptr   <= '0;
            image_valid <= '0;
        end
        else if (load_start) begin
            // A restart mid-transfer is honoured: the host gets to abandon a partial
            // image and begin again from address zero.
            busy        <= '1;
            write_ptr   <= '0;
            image_valid <= '0;
        end
        else if (accept) begin
            write_ptr <= write_ptr + 1;
            if (write_ptr == AddrDepth'(ADDR_COUNT - 1)) begin
                busy        <= '0;
                image_valid <= '1;
            end
        end
    end

endmodule
