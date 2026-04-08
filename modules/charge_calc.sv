module charge_calc #(
    parameter int B_DEPTH = 12,
    parameter int DECAY = 8, // not time. It corresponds to a scaling factor that dictates the curve of the algorythm.
)(                           // Please use pow2 only! Makes the algo much more efficient!
    input logic sIN, CLK, RST,
    input logic [B_DEPTH-1:0] BIAS,

    output logic [B_DEPTH-1: 0] sOUT
);
    // Output
    logic [B_DEPTH-1:0] q1
    assign sOUT = q1 >= THRESH;

    // Reset Conditions
    logic rst;
    assign rst = sOUT || RST;

    always_ff @(posedge CLK or posedge sIN) begin
        if (rst) begin
            q1      <= '0;
        end else if (sIN) begin
            q1      <= q1 + BIAS;
        end else begin
            q1      <= (q1 >= ratio) ? q1 - {DECAY'b0, q1[B_DEPTH-DECAY:0]} : '0;
    end

endmodule