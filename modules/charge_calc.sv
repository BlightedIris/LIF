module charge_calc #(
    parameter int B_DEPTH = 12,
    parameter int DECAY = 8, // not time. It corresponds to a scaling factor that dictates the curve of the algorythm.
)(                           // Please use pow2 only! Makes the algo much more efficient!
    input logic sIN, CLK, RST,
    input logic [B_DEPTH-1:0] Q1, BIAS,

    output logic [B_DEPTH-1: 0] sOUT
);
    // Output
    assign sOUT = Q1 >= THRESH;

    // Reset Conditions
    logic rst;
    assign rst = sOUT || RST;

    // Division stuff
    logic start, valid;
    assign start = !rst && !valid;
    logic [B_DEPTH-1:0] ratio;

    always_ff @(posedge CLK or posedge sIN) begin
        if (rst) begin
            Q1      <= '0;
            Q2      <= '0;
            READY   <= '0;
            cycle   <= '0;
        end else if (sIN) begin
            Q1      <= Q1 + BIAS;
        end else begin
            Q1      <= (Q1 >= ratio) ? Q1 - {DECAY'b0, Q1[B_DEPTH-DECAY:0]} : '0;
    end

endmodule