module charge_calc #(
    parameter int B_DEPTH = 16,
    parameter int DECAY = 8, // not time. It corresponds to a scaling factor that dictates the curve of the algorythm.
)(                           // Please use pow2 only! Makes the algo much more efficient!
    input logic sIN, CLK,
    input logic [B_DEPTH-1:0] Q1, Q2,

    output logic [B_DEPTH-1: 0] Q0, REM
);

    logic clr;
    logic [B_DEPTH-1:0] cycle, ratio;

    logic rst;
    assign rst = sIN || clr;

    cycle_counter CC (
        .RST(rst),
        .CLK(CLK),

        .CYCLE(cycle)
    );

    sequential_unsigned_divider div (
        .RST(rst),
        .CLK(CLK),

        .NUM(Q2 << DECAY),
        .DEN(cycle + (DECAY ** 2)),

        .QUOTIENT(ratio)
        .REMAINDER(REM)
    );

    always_ff @(posedge CLK or posedge sIN) begin
        if (sIN) begin
            clr <= 1'b1;
            Q0 <= '0;
        end else begin
            if (ratio) begin
                Q0 <= (Q1 >= ratio) ? Q1 - ratio : '0;
                clr <= 1'b1;
            end else begin
                clr <= 1'b0;
                Q0 <= '0;
            end
        end
    end

endmodule