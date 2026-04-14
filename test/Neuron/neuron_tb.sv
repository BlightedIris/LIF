`timescale 1ns/1ps

//vsim -voptargs="+acc" work.neuron_tb

module neuron_tb;

    // Parameters
    localparam int B_DEPTH = 12;
    localparam int DECAY   = 8;
    localparam int WEIGHT    = 500;
    localparam int THRESH  = 2000;
    localparam int CLK_PERIOD = 10;

    // DUT signals
    logic CLK, RST, sIN, sOUT;

    // DUT instantiation
    neuron #(
        .B_DEPTH(B_DEPTH),
        .DECAY(DECAY),
        .WEIGHT(WEIGHT),
        .THRESH(THRESH)
    ) dut (
        .CLK(CLK),
        .RST(RST),
        .sIN(sIN),
        .sOUT(sOUT)
    );

    // Clock
    initial CLK = 0;
    always #(CLK_PERIOD/2) CLK = ~CLK;

    // Convenience task
    task tick(input int n = 1);
        repeat(n) @(posedge CLK);
        #1; // small delta to let outputs settle
    endtask

    // Monitor
    initial begin
        $monitor("[%0t] sIN=%b sOUT=%b potential=%0d",
            $time, sIN, sOUT, dut.potential);
    end

    initial begin
        // Init
        RST = 1; sIN = 0;
        tick(2);
        RST = 0;

        // --- Test 1: single spike, watch decay ---
        $display("\n=== Test 1: single spike, observe decay ===");
        sIN = 1; tick(1);
        sIN = 0; tick(20);

        // --- Test 2: repeated spikes, reach threshold ---
        $display("\n=== Test 2: repeated spikes until fire ===");
        repeat(10) begin
            sIN = 1; tick(1);
            sIN = 0; tick(2);
        end
        tick(5); // let it decay after potential fire

        // --- Test 3: hold sIN high, should fire quickly ---
        $display("\n=== Test 3: sustained input ===");
        sIN = 1;
        tick(20);
        sIN = 0;
        tick(10);

        // --- Test 4: RST mid-accumulation ---
        $display("\n=== Test 4: RST during accumulation ===");
        sIN = 1; tick(3);
        sIN = 0; tick(1);
        RST = 1; tick(2);
        RST = 0;
        tick(5);

        // --- Test 5: decay to zero ---
        $display("\n=== Test 5: decay to zero from single spike ===");
        sIN = 1; tick(1);
        sIN = 0; tick(50);

        $display("\n=== Done ===");
        $finish;
    end

endmodule