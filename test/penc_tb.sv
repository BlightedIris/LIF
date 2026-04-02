`timescale 1ps/1ps

module penc_tb;
	logic [15:0] in;
	logic [3:0] out;

    int error_count;

    penc dut (
	        .IN(in), .Q(out)
	    );


	initial begin
	    $display("Starting Test");
        for (int i = 0; i < 5; i++) begin
            in = 2**i;
            $display("INT: %d, IN: %d", i, in);
            #5;
            $display("OUT: %d", out);
            if (out != i) begin
                $display("Expected %d, got %d", i, out);
                error_count++;
            end
            if (i > 0) begin
                in--;
                $display("INT: %d, IN: %d", i, in);
                #5;
                $display("OUT: %d", out);
                if (out != (i-1)) begin
                    $display("Expected %d, got %d", i, out);
                    error_count++;
                end
            end
	    end
    end
endmodule
