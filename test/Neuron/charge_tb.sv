`timescale 1ps/1ps

module charge_tb;
    import synapse_pkg::*;

    // Parameters
    localparam int DECAY = 8;
    localparam int THRESH = 4000;
    localparam int GATE = 300;
    localparam int CLK_PERIOD = 10;
    localparam int N_BIASES = 5;
    localparam int BIASES [0:N_BIASES-1] = '{0, 100, 200, 400, 800};

    // Shared stimulus
    logic CLK, RST;
    synapse_t sIN;

    // One output per DUT instance
    logic [N_BIASES-1:0] sOUT_all;

    genvar n;
    generate
        for (n = 0; n < N_BIASES; n++) begin : g_neuron
            neuron #(
                .DECAY(DECAY),
                .THRESH(THRESH),
                .GATE(GATE),
                .BIAS(BIASES[n])
            ) dut (
                .CLK(CLK),
                .RST(RST),
                .synapse_in(sIN),
                .sOUT(sOUT_all[n])
            );
        end
    endgenerate

    // Clock
    initial CLK = 0;
    always #(CLK_PERIOD/2) CLK = ~CLK;

    task tick(input int n_ticks = 1);
        repeat (n_ticks) @(posedge CLK);
        #1;
    endtask

    // Observe all DUTs side-by-side.
    always @(posedge CLK) begin
        $display("[%0t] sIN=%0b w=%0d v[0/100/200/400/800]=%0d %0d %0d %0d %0d sOUT[0/100/200/400/800]=%0b %0b %0b %0b %0b",
            $time,
            sIN.fire,
            sIN.weight,
            g_neuron[0].dut.MEMBRANE_V,
            g_neuron[1].dut.MEMBRANE_V,
            g_neuron[2].dut.MEMBRANE_V,
            g_neuron[3].dut.MEMBRANE_V,
            g_neuron[4].dut.MEMBRANE_V,
            sOUT_all[0], sOUT_all[1], sOUT_all[2], sOUT_all[3], sOUT_all[4]
        );
    end

    initial begin
        $display("=== Starting Bias Sweep Test ===");

        RST = 1;
        sIN = '{fire: 1'b0, weight: '0};
        tick(2);
        RST = 0;

        // No input: higher bias should tend to reach threshold sooner.
        $display("\n=== Phase 1: No synaptic input ===");
        tick(60);

        // // Positive pulse train.
        // $display("\n=== Phase 2: Positive pulses ===");
        // repeat (10) begin
        //     sIN = '{fire: 1'b1, weight: 16'sd500};
        //     tick(1);
        //     sIN = '{fire: 1'b0, weight: 16'sd0};
        //     tick(2);
        // end

        // // Negative pulse train.
        // $display("\n=== Phase 3: Negative pulses ===");
        // repeat (10) begin
        //     sIN = '{fire: 1'b1, weight: -16'sd300};
        //     tick(1);
        //     sIN = '{fire: 1'b0, weight: 16'sd0};
        //     tick(2);
        // end

        $display("\n=== Done ===");
        $finish;
    end

endmodule
