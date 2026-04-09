module core #(
    parameter int B_DEPTH = 16,
    parameter int THRESH = 1000,
    parameter int BIAS = 56,
    parameter int RECOIL = 3
)(
    input logic sIN, CLK, RST,
    output logic sOUT
);

    logic ready;
    logic [B_DEPTH - 1: 0] Q0, Q1, Q2;
    assign sOUT = (Q0 > THRESH);

    charge_calc CC(
        // Sync
        .CLK(CLK),

        // Flags
        .sIN(sIN),
        .RST(RST),

        // Operators
        .Q1(Q1),
        .Q2(Q2),

        // Output
        .Q0(Q0),
        .READY(ready)
    );

    always_ff @(posedge sIN or posedge CLK, negedge rst_n) begin
        if (RST) begin
            Q1 <= '0;
            Q2 <= '0;
        end
        if (sIN) begin // if we get an interrupt
            Q1 <= Q2 + BIAS - RECOIL;
            Q2 <= Q2 + BIAS;
        end else begin
            if (ready) begin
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