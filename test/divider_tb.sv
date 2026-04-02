module divider_tb;

	logic clk, rst;
	logic [15:0] num, den;
	logic [15:0] out;

	divider dut (
		.CLK(clk), .RST(rst), .NUM(num), .DEN(den), .RATIO(out)
	)

	assign #5 clk = ~clk;

	task reset (input logic clk, rst);
		begin
			$display("Reseting");
			rst = '1;
			@(posedge clk);
			@(posedge clk);
			#2 rst = '0;
			@(posedge clk);
		end
	endtask

	initial begin
		reset(clk, rst)
		
	end

endmodule
