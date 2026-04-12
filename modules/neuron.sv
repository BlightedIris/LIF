module neuron #(
    parameter int B_DEPTH = 12,
    // not time. It corresponds to a scaling factor that dictates the curve of the algorythm.
    parameter int DECAY = 8, // Please use pow2 only! Makes the algo much more efficient!
    parameter int WEIGHT = 1000,
    parameter int THRESH = 4000,
    parameter int GATE = 30, // Not implemented
    parameter int INHIBIT = 2000 // Not implemented
    
)(
    input logic sIN, CLK, RST,
    output logic sOUT
);
    // Vars
    localparam DECAY_SHIFT = $clog2(DECAY);

    // Output
    logic [B_DEPTH-1:0] q1;

    always_comb begin
        sOUT <= (q1 >= THRESH[B_DEPTH-1:0]);
    end

    // Reset Conditions
    logic rst;
    assign rst = sOUT || RST;

    always_ff @(posedge CLK or posedge sIN) begin
        if (rst)
            q1 <= '0;
        else if (sIN)
            q1 <= q1 + WEIGHT[B_DEPTH-1:0];
        else
            q1 <= q1 - (q1 >> DECAY_SHIFT);
    end
endmodule