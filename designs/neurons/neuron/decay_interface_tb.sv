module decay_interface_tb;

    localparam int ENTRY_DEPTH = 36;
    localparam int POTENTIAL_DEPTH = 24;
    localparam int GATE_DEPTH = 16;
    localparam int DECAY_DEPTH = 12;
    localparam int REFRACTORY_POWER_DEPTH = 12;
    localparam int BIAS_DEPTH = 12;
    localparam int THRESHOLD_DEPTH = 16;
    localparam int CONNECTION_DEPTH = 10;
    localparam int WEIGHT_DEPTH = 8;
    localparam int INDEX_DEPTH = 10;
    localparam int CLK_PERIOD = 4;

    logic clk;
    logic rst;
    logic en;
    logic sOUT;

    logic [POTENTIAL_DEPTH-1:0] membrane_potential;
    logic [POTENTIAL_DEPTH-1:0] weight_sum;
    logic [GATE_DEPTH-1:0] gate;
    logic [DECAY_DEPTH-1:0] decay;
    logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power;
    logic [BIAS_DEPTH-1:0] bias;
    logic [THRESHOLD_DEPTH-1:0] threshold;
    logic done;

    decay_interface #(
        .ENTRY_DEPTH(ENTRY_DEPTH),
        .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
        .GATE_DEPTH(GATE_DEPTH),
        .DECAY_DEPTH(DECAY_DEPTH),
        .REFRACTORY_POWER_DEPTH(REFRACTORY_POWER_DEPTH),
        .BIAS_DEPTH(BIAS_DEPTH),
        .THRESHOLD_DEPTH(THRESHOLD_DEPTH),
        .CONNECTION_DEPTH(CONNECTION_DEPTH),
        .WEIGHT_DEPTH(WEIGHT_DEPTH),
        .INDEX_DEPTH(INDEX_DEPTH)
    ) dut (
        .clk(clk),
        .rst(rst),
        .en(en),
        .sOUT(sOUT),
        .weight_sum(weight_sum),
        .membrane_potential(membrane_potential),
        .gate(gate),
        .decay(decay),
        .refractory_power(refractory_power),
        .bias(bias),
        .threshold(threshold),
        .done(done)
    );

    initial clk = 0;
    always #(CLK_PERIOD/2) clk = ~clk;

    task tick(input int n_ticks = 1);
        repeat (n_ticks) @(posedge CLK);
        #1;
    endtask

    always @(posedge clk) begin
        $display("[%0t] membrane_potential: %0d", $time);
    end

endmodule
