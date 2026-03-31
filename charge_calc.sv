module charge_calc #(
    parameter int B_DEPTH = 16,
    parameter int T1 = 880,
    parameter int T2_POW = 5
)(
    input logic sIN, CLK,
    input logic [B_DEPTH-1:0] Q1, Q2,

    output logic [B_DEPTH-1: 0] Q0
);

    logic clr;
    logic [B_DEPTH-1:0] cycle, ratio;

    cycle_counter CC (
        .RST(sIN || clr),
        .CLK(CLK),

        .CYCLE(cycle)
    );

    divider div (
        .RST(sIN || clr),
        .CLK(CLK),

        .NUM(Q2 << T2_POW),
        .DEN(cycle + T1),

        .RATIO(ratio)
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