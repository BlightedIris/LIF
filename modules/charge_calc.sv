// TODO: Consider how to exploit the remainder to create a leaking phase
// This is because when using only integers, there will be a point where the division only returns the remainder
// since the denominator is greater than the numerator

module charge_calc #(
    parameter int B_DEPTH = 16,
    parameter int DECAY = 8, // not time. It corresponds to a scaling factor that dictates the curve of the algorythm.
)(                           // Please use pow2 only! Makes the algo much more efficient!
    input logic sIN, CLK, RST,
    input logic [B_DEPTH-1:0] Q1, Q2,

    output logic [B_DEPTH-1: 0] sOUT
);

    logic start, valid;
    logic [B_DEPTH-1:0] cycle, ratio;

    logic rst;
    assign rst = sOUT || RST;

    assign start = !rst && !valid;

    assign sOUT = Q2 >= THRESH;

    sequential_unsigned_divider div (
        // Sync
        .CLK(CLK),

        // Flags
        .RST(rst),
        .START(start),
        .VALID(valid),

        // Operators
        .NUM({Q2, $clog2(decay)'b0}),
        .DEN(cycle + (DECAY ** 2)),

        // Outputs
        .QUOTIENT(ratio),
        .REMAINDER(REM)
    );

    always_ff @(posedge CLK or posedge sIN) begin
        if (rst) begin
            Q1      <= '0;
            Q2      <= '0;
            READY   <= '0;
            cycle   <= '0;
        end else if (sIN) begin
            Q2 <= Q1 + BIAS;
            Q1 <= Q1 + BIAS - RECOIL;
        end else if (valid) begin
            // TODO If ((ratio == 0) && remainder > 0) then do something?
            Q2 <= Q1;
            Q1 <= (Q1 >= ratio) ? Q1 - ratio : '0;
            cycle <= cycle + 1;
        end
    end

endmodule