module penc #(
    parameter int B_POW = 4
)(
    input logic [(2**B_POW) - 1 :0] IN,
    output logic [B_POW-1:0] Q
);

    logic highest;

    always_comb begin
        Q = '0;
        highest = '0;
	for (int i = (2**B_POW) - 1; i >= 0; i--) begin
            if (IN[i] && !highest) begin
                Q = B_POW'(i);
		highest = '1;
	    end
        end
    end
endmodule
