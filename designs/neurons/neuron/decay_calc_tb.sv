`timescale 1ps/1ps

module decay_calt_tb;

    localparam int clk_period = 2;

    localparam int THRESHOLD_DEPTH = 16;
    localparam int GATE_DEPTH = 16;
    localparam int DECAY_DEPTH = 12;
    localparam int REFRACTORY_POWER_DEPTH = 12;
    localparam int POTENTIAL_DEPTH = 24;
    localparam int BIAS_DEPTH = 12;

    logic clk;
    logic rst;
    logic en;
    logic valid;
    logic [POTENTIAL_DEPTH-1:0] weight_in;
    logic [BIAS_DEPTH-1:0] bias;
    logic [THRESHOLD_DEPTH-1:0] threshold;
    logic [GATE_DEPTH-1:0] gate;
    logic [DECAY_DEPTH-1:0] decay;
    logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power;

    logic [POTENTIAL_DEPTH-1:0] final_potential;
    logic valid_o;
    logic sOUT;

    decay_calc #(
        .THRESHOLD_DEPTH(THRESHOLD_DEPTH),
        .GATE_DEPTH(GATE_DEPTH),
        .DECAY_DEPTH(DECAY_DEPTH),
        .REFRACTORY_POWER_DEPTH(REFRACTORY_POWER_DEPTH),
        .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
        .BIAS_DEPTH(BIAS_DEPTH)
    ) dut (
        .clk(clk),
        .rst(rst),
        .en(en),
        .weight_in(weight_in),
        .bias(bias),
        .threshold(threshold),
        .gate(gate),
        .decay(decay),
        .refractory_power(refractory_power),
        .final_potential(final_potential),
        .valid(valid),
        .valid_o(valid_o),
        .sOUT(sOUT)
     );

    // clock
    initial clk = 0;
    initial weight_in = 0;
    initial bias = 0;
    initial threshold = 2000;
    initial gate = 0;
    initial decay = 8;
    initial refractory_power = 0;

    always #(clk_period/2) clk = ~clk;

    // convenience task
    task tick(input int n = 1);
        repeat(n) @(posedge clk);
        #1; // small delta to let outputs settle
    endtask

    // monitor
    initial begin
        $monitor("[%0t] sin=%b sout=%b final_potential=%b",
            $time, weight_in, sOUT, final_potential);
    end

    initial begin
        rst = 1;
        weight_in = 0;
        tick(2);
        rst = 0;

        $display("\n=== Test 1: single spike, observe decay ===");
        valid = 1;
        en = 1;
        weight_in = 1000;
        tick(2);
    
    
        valid = 0;
        tick(10);

        $finish;
    end

endmodule

