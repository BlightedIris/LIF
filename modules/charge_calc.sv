// TODO: Consider how to exploit the remainder to create a leaking phase
// This is because when using only integers, there will be a point where the division only returns the remainder
// since the denominator is greater than the numerator

module charge_calc #(
    parameter int B_DEPTH = 16,
    parameter int DECAY = 8, // not time. It corresponds to a scaling factor that dictates the curve of the algorythm.
)(                           // Please use pow2 only! Makes the algo much more efficient!
    input logic sIN, CLK, RST,
    input logic [B_DEPTH-1:0] Q1, Q2,

    output logic READY,
    output logic [B_DEPTH-1: 0] Q0, REM
);

    logic clr, start, valid;
    logic [B_DEPTH-1:0] cycle, ratio;

    logic rst;
    assign rst = sIN || RST || clr;
    assign start = !rst && !valid

    cycle_counter CC (
        // Sync
        .CLK(CLK),

        // Flag
        .RST(rst),

        // Output
        .CYCLE(cycle)
    );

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
            Q0      <= '0;
            READY   <= 1'b0;
        end else begin
            if (valid) begin
                // TODO If ((ratio == 0) && remainder > 0) then do something?
                Q0        <= (Q1 >= ratio) ? Q1 - ratio : '0;
                READY     <= 1'b1;
                clr       <= 1'b1;
            end else begin
                clr       <= 1'b0;
                READY   <= 1'b0;
                Q0        <= '0;
            end
        end
    end

endmodule