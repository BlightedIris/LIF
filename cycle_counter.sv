module cycle_counter #(
    parameter int B_DEPTH = 16
)(
    input logic RST, CLK,
    output logic [B_DEPTH-1:0] CYCLE
);

    always_ff @(posedge CLK or posedge RST) begin
        if (RST) begin
            CYCLE <= '0;
        end else begin
            CYCLE <= CYCLE + 1;
        end
    end

endmodule