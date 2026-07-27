`timescale 1ns/1ns

module decay_interface_tb;
    localparam int ENTRY_DEPTH            = 36;
    localparam int POTENTIAL_DEPTH        = 24;
    localparam int GATE_DEPTH             = 16;
    localparam int DECAY_DEPTH            = 12;
    localparam int REFRACTORY_POWER_DEPTH = 12;
    localparam int BIAS_DEPTH             = 12;
    localparam int THRESHOLD_DEPTH        = 16;
    localparam int CONNECTION_DEPTH       = 10;
    localparam int WEIGHT_DEPTH           = 8;
    localparam int INDEX_DEPTH            = 10;
    localparam int CLK_PERIOD             = 4;

    logic                              clk;
    logic                              rst;
    logic                              en;
    logic [ENTRY_DEPTH-1:0]            entry;
    logic [POTENTIAL_DEPTH-1:0]        membrane_potential;
    logic [POTENTIAL_DEPTH-1:0]        weight_sum;
    logic [GATE_DEPTH-1:0]             gate;
    logic [DECAY_DEPTH-1:0]            decay;
    logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power;
    logic [BIAS_DEPTH-1:0]             bias;
    logic [THRESHOLD_DEPTH-1:0]        threshold;
    logic                              done;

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
        .clk               (clk),
        .rst               (rst),
        .en                (en),
        .entry             (entry),
        .membrane_potential(membrane_potential),
        .weight_sum        (weight_sum),
        .gate              (gate),
        .decay             (decay),
        .refractory_power  (refractory_power),
        .bias              (bias),
        .threshold         (threshold),
        .done              (done)
    );

    initial clk = 0;
    always #(CLK_PERIOD/2) clk = ~clk;

    task tick(input int n_ticks = 1);
        repeat (n_ticks) @(posedge clk);
        #1;
    endtask

    // ------------------------------------------------------------------
    // Scoreboard
    // ------------------------------------------------------------------
    int errors = 0;

    task automatic check(input string name,
                         input logic [31:0] got,
                         input logic [31:0] expd);
        if (got !== expd) begin
            errors++;
            $error("[%0t] %s mismatch: got %0d, expected %0d",
                   $time, name, got, expd);
        end
    endtask

    // ------------------------------------------------------------------
    // Expected values
    //
    // Assumed packing (MSB first), per the comments in the DUT:
    //   entry 0 : { membrane_potential[23:0], pad, connection_count[9:0] }
    //   entry 1 : { gate[15:0],              pad, threshold[15:0]       }
    //   entry 2 : { bias[11:0], decay[11:0], refractory_power[11:0]     }
    //   entry 3+: { weight[7:0], index[9:0], weight[7:0], index[9:0]    }
    //
    // Assumption: connection_count = number of *weight entries* that
    // follow the three header entries. If it actually counts individual
    // connections (2 per entry), halve N below — check with Ben.
    // ------------------------------------------------------------------
    localparam int N_WEIGHT_ENTRIES = 3;

    localparam logic [POTENTIAL_DEPTH-1:0]        EXP_POTENTIAL  = 24'hABCDE;
    localparam logic [GATE_DEPTH-1:0]             EXP_GATE       = 16'h1234;
    localparam logic [THRESHOLD_DEPTH-1:0]        EXP_THRESHOLD  = 16'h0F0F;
    localparam logic [BIAS_DEPTH-1:0]             EXP_BIAS       = 12'h0AB;
    localparam logic [DECAY_DEPTH-1:0]            EXP_DECAY      = 12'h05C;
    localparam logic [REFRACTORY_POWER_DEPTH-1:0] EXP_REFRACTORY = 12'h021;

    logic [WEIGHT_DEPTH-1:0] w_hi, w_lo;
    logic [INDEX_DEPTH-1:0]  i_hi, i_lo;
    int exp_weight_sum;

    // ------------------------------------------------------------------
    // Stimulus
    // ------------------------------------------------------------------
    initial begin
        rst   = 1;
        en    = 0;
        entry = '0;
        tick(2);
        rst = 0;
        tick();

        // Arm the loader. NOTE: the DUT only advances while en is LOW
        // and ready is high, so en must be a single-cycle pulse.
        en = 1;
        tick();
        en = 0;

        // entry 0: potential + connection count
        entry = '0;
        entry[ENTRY_DEPTH-1 -: POTENTIAL_DEPTH] = EXP_POTENTIAL;
        entry[CONNECTION_DEPTH-1:0]             = N_WEIGHT_ENTRIES;
        tick();

        // entry 1: gate + threshold
        entry = '0;
        entry[ENTRY_DEPTH-1 -: GATE_DEPTH] = EXP_GATE;
        entry[THRESHOLD_DEPTH-1:0]         = EXP_THRESHOLD;
        tick();

        // entry 2: bias + decay + refractory power (exactly 36 bits)
        entry = {EXP_BIAS, EXP_DECAY, EXP_REFRACTORY};
        tick();

        // weight entries: {weight, index, weight, index}
        exp_weight_sum = 0;
        for (int k = 0; k < N_WEIGHT_ENTRIES; k++) begin
            w_hi = $urandom;
            i_hi = $urandom;
            w_lo = $urandom;
            i_lo = $urandom;
            entry = {w_hi, i_hi, w_lo, i_lo};
            exp_weight_sum += w_hi + w_lo;
            tick();
        end

        // Bounded wait for done
        fork
            wait (done);
            begin
                tick(20);
                errors++;
                $error("[%0t] timeout waiting for done", $time);
            end
        join_any
        disable fork;
        tick();

        check("membrane_potential", membrane_potential, EXP_POTENTIAL);
        check("gate",               gate,               EXP_GATE);
        check("threshold",          threshold,          EXP_THRESHOLD);
        check("bias",               bias,               EXP_BIAS);
        check("decay",              decay,              EXP_DECAY);
        check("refractory_power",   refractory_power,   EXP_REFRACTORY);
        check("weight_sum",         weight_sum,         exp_weight_sum);

        if (errors == 0) $display("PASS");
        else             $display("FAIL: %0d error(s)", errors);
        $finish;
    end

    // ------------------------------------------------------------------
    // Trace
    // ------------------------------------------------------------------
    always @(posedge clk) begin
        $display("[%0t] entry=%h  mp=%0d  ws=%0d  done=%b",
                 $time, entry, membrane_potential, weight_sum, done);
    end

endmodule