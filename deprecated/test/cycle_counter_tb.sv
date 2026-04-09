`timescale 1ps/1ps

module cycle_counter_tb;

    logic reset, clk;
    logic [15:0] cycle;

    initial clk = 1'b0;
    always #5 clk = ~clk;

    cycle_counter #(
	.B_DEPTH(16)
	)dut (
        .CLK(clk),
        .RST(reset),
        .CYCLE(cycle)
    );

    initial begin
        $display("Starting counter");
        reset = '1;
        @(posedge clk);
        @(posedge clk);
        #2 reset = '0;          // deassert reset between edges
        @(posedge clk); #1;

        for (int i = 0; i < 1000; i++) begin
            @(posedge clk);
            #1;
            $display("%h", cycle);
        end

    end

endmodule