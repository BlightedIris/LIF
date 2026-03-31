module penc #(
    parameter int B_POW = 4
)(
    input logic [2**B_POW - 1 :0] IN,
    output logic [B_POW-1:0] Q
);
    always_comb begin
        Q = '0;
        for (int i = B_POW - 1; i >= 0; i--) begin
            if (IN[i]) begin
                Q = B_POW'(i);
            end
        end
    end
endmodule