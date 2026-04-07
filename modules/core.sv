module core #(
    parameter int B_DEPTH = 16,
    parameter int THRESH = 1000,
    parameter int BIAS = 56,
    parameter int RECOIL = 3
)(
    input logic sIN, CLK, rst_n,
    output logic sOUT
);

    logic [B_DEPTH - 1: 0] Q0, Q1, Q2;
    assign sOUT = (Q0 > THRESH);

    charge_calc CC( // TODO Add flags for "ready and start"
        .CLK(CLK),
        .sIN(sIN),

        .Q1(Q1),
        .Q2(Q2),

        .Q0(Q0)
    );

    always_ff @(posedge sIN or posedge CLK, negedge rst_n) begin
        if (!rst_n) begin
            Q0 <= '0;
            Q1 <= '0;
            Q2 <= '0;
        end
        if (sIN) begin // if we get an interrupt
            Q1 <= Q2 + BIAS - RECOIL;
            Q2 <= Q2 + BIAS;
        end else begin
            if (Q0) begin // TODO Get rid of this and use a flag
                if (Q0 > THRESH) begin
                    Q0 <= '0;
                    Q1 <= '0;
                    Q2 <= '0;
                end else begin
                    Q2 <= Q1;
                    Q1 <= Q0;
                end
            end
        end
    end

endmodule