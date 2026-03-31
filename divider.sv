module divider #(
    parameter int B_DEPTH = 16
)(
    input logic RST, CLK,
    input logic [B_DEPTH-1:0] NUM, DEN,
    output logic [B_DEPTH-1:0] RATIO
);

    logic [$clog2(B_DEPTH)-1:0] num_mag, den_mag, mag_delta;
    logic [B_DEPTH-1:0] num_acc, ratio_acc;

    penc num_pec (
        .IN(num_acc),
        .Q(num_mag)
    );

    penc den_pec (
        .IN(DEN),
        .Q(den_mag)
    );

    assign mag_delta = (num_mag > den_mag) ? num_mag - den_mag : 0;

    always_ff @(posedge CLK or posedge RST) begin
        if (RST) begin
            RATIO <= '0;
            num_acc <= '0;
            ratio_acc <= '0;
        end else begin
            if (!num_acc)
                num_acc <= NUM;
                ratio_acc <= '0;
            if (num_acc < DEN)
                RATIO <= ratio_acc;
            else begin
                if (num_acc < (DEN << mag_delta)) begin
                    num_acc <= num_acc - (DEN << (mag_delta - '1));
                    ratio_acc <= ratio_acc + (1 << (mag_delta - '1));
                end else begin
                    num_acc <= num_acc - (DEN << mag_delta);
                    ratio_acc <= ratio_acc + (1 << mag_delta);
                end
            end
        end
    end
endmodule