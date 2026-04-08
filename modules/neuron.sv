module charge_calc #(

    parameter int B_DEPTH = 12,
    // not time. It corresponds to a scaling factor that dictates the curve of the algorythm.
    parameter int DECAY = 8, // Please use pow2 only! Makes the algo much more efficient!
    parameter int BIAS = 1000,
    parameter int THRESH = 4000
)(
    input logic sIN, CLK, RST,
    output logic sOUT
);
    // Vars
    localparam DECAY_SHIFT = $clog2(DECAY);

    // Output
    logic [B_DEPTH-1:0] q1;
    logic fired;
    
    always_ff @(posedge CLK) begin
        fired <= (q1 >= THRESH[B_DEPTH-1:0]);
    end
    assign sOUT = fired;

    // Reset Conditions
    logic rst;
    assign rst = fired || RST;

    always_ff @(posedge CLK or posedge sIN) begin
        if (rst)
            q1 <= '0;
        else if (sIN)
            q1 <= q1 + BIAS[B_DEPTH-1:0];
        else
            q1 <= q1 - (q1 >> DECAY_SHIFT);
    end
endmodule