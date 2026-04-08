module sequential_unsigned_divider #(
    parameter int B_DEPTH = 16
)(
    input  logic                 CLK, RST, START, VALID
    input  logic [B_DEPTH-1:0]   NUM, DEN,
    output logic [B_DEPTH-1:0]   QUOTIENT, REMAINDER,
);

    logic [B_DEPTH-1:0]   num_shift, quotient_acc;
    logic [B_DEPTH:0]     remainder_acc; // one extra bit to detect overflow
    logic [$clog2(B_DEPTH)-1:0] count;

    wire  [B_DEPTH:0]     rem_trial = (remainder_acc << 1) | ((num_shift >> (B_DEPTH-1)) & 1);

    always_ff @(posedge CLK or posedge RST) begin
        if (RST) begin
            QUOTIENT      <= '0;
            REMAINDER     <= '0;
            VALID         <= '0;
            num_shift     <= NUM;
            remainder_acc <= '0;
            quotient_acc  <= '0;
            count         <= '0;
        end else begin
            end else if (START) begin
                if (rem_trial >= {1'b0, DEN}) begin
                    remainder_acc <= rem_trial - {1'b0, DEN};
                    quotient_acc  <= (quotient_acc << 1) | 1'b1;
                end else begin
                    remainder_acc <= rem_trial;
                    quotient_acc  <= quotient_acc << 1;
                end

                num_shift <= num_shift << 1;
                count     <= count + 1;

                if (count == B_DEPTH - 1) begin
                    QUOTIENT  <= quotient_acc;
                    REMAINDER <= rem_trial >= {1'b0, DEN} // TODO Figure out what to do with remainder
                                 ? rem_trial - {1'b0, DEN}
                                 : rem_trial;
                    VALID <= 1'b1;
                end
            end
        end
    end

endmodule