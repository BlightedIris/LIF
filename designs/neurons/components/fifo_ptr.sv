module fifo_ptr #(
    parameter int DEPTH
) (
    input logic clk,
    input logic rst,
    input logic push,
    input logic pop,

    output logic [DEPTH-1:0] write_ptr,
    output logic [DEPTH-1:0] read_ptr,
    output logic             full,
    output logic             empty
);
    logic last_read;

    assign full  = (write_ptr == read_ptr) && !last_read;
    assign empty = (write_ptr == read_ptr) && last_read;

    always_ff @(posedge clk) begin
        if (rst) begin
            write_ptr <= '0;
            read_ptr  <= '0;
            last_read <= '1;
        end
        else begin
            if (push && !full) begin
                write_ptr <= write_ptr + 1;
                last_read <= 0;
            end
            if (pop && !empty) begin
                read_ptr  <= read_ptr + 1;
                last_read <= 1;
            end
        end
    end
endmodule
