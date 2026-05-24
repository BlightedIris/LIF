`timescale 1ns/1ps

//vsim -voptargs="+acc" work.neuron_tb

module neuron_tb;

    // Parameters
    localparam int DECAY   = 8;
    localparam int THRESH  = 4000;
    localparam int CLK_PERIOD = 10;
    localparam int B_DEPTH = 16;

    // DUT signals
    logic CLK, RST, sOUT;
    logic sINs [0:0];

    // DUT instantiation
    neuron #(
        .DECAY(DECAY),
        .THRESH(THRESH),
        .BIAS(0)
    ) dut (
        .CLK(CLK),
        .RST(RST),
        .sINs(sINs),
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
            $time, sINs[0], sOUT, dut.MEMBRANE_V);
    end

    initial begin
        // Init
        RST = 1; sINs[0] = 1'b0;
        tick(2);
        RST = 0;

        // --- Test 1: single spike, watch decay ---
        $display("\n=== Test 1: single spike, observe decay ===");
        sINs[0] = 1'b1; tick(1);
        sINs[0] = 1'b0; tick(20);

        // --- Test 2: repeated spikes, reach threshold ---
        $display("\n=== Test 2: repeated spikes until fire ===");
        repeat(10) begin
            sINs[0] = 1'b1; tick(1);
            sINs[0] = 1'b0; tick(2);
        end
        tick(5); // let it decay after potential fire

        // --- Test 3: hold sIN high, should fire quickly ---
        $display("\n=== Test 3: sustained input ===");
        sINs[0] = 1'b1;
        tick(20);
        sINs[0] = 1'b0;
        tick(10);

        // --- Test 4: RST mid-accumulation ---
        $display("\n=== Test 4: RST during accumulation ===");
        sINs[0] = 1'b1; tick(3);
        sINs[0] = 1'b0; tick(1);
        RST = 1; tick(2);
        RST = 0;
        tick(5);

        // --- Test 5: decay to zero ---
        $display("\n=== Test 5: decay to zero from single spike ===");
        sINs[0] = 1'b1; tick(1);
        sINs[0] = 1'b0; tick(50);

        // --- Test 6: refractory period --- //TODO 
        $display("\n=== Test 6: refractory period ===");
        sINs[0] = 1'b1; tick(1);
        sINs[0] = 1'b0; tick(50);

        $display("\n=== Done ===");
        $finish;
    end

endmodule