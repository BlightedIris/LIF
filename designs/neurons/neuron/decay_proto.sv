module decay_proto #(
    parameter int ENTRY_DEPTH,
    parameter int POTENTIAL_DEPTH,
    parameter int GATE_DEPTH,
    parameter int DECAY_DEPTH,
    parameter int REFRACTORY_POWER_DEPTH,
    parameter int BIAS_DEPTH,
    parameter int THRESHOLD_DEPTH,
    parameter int CONNECTION_DEPTH,
    parameter int WEIGHT_DEPTH,
    parameter int INDEX_DEPTH,
    parameter int PREV_LAYER_NEURON_COUNT
) (
    input  logic                               start,
    input  logic                               ack,
    input  logic                               clk,
    input  logic                               rst,
    input  logic [PREV_LAYER_NEURON_COUNT-1:0] sINs,
    input  logic [            ENTRY_DEPTH-1:0] entry,
    output logic [        POTENTIAL_DEPTH-1:0] membrane_potential,
    output logic [        POTENTIAL_DEPTH-1:0] weight_sum,
    output logic [       CONNECTION_DEPTH-1:0] connection_count,
    output logic [             GATE_DEPTH-1:0] gate,
    output logic [            DECAY_DEPTH-1:0] decay,
    output logic [ REFRACTORY_POWER_DEPTH-1:0] refractory_power,
    output logic [             BIAS_DEPTH-1:0] bias,
    output logic [        THRESHOLD_DEPTH-1:0] threshold,
    output logic                               done,
    store
);
    // Protocol contract:
    //   start is level-driven by the parent: held high while it keeps
    //   streaming words on `entry`, dropped once `done` is observed.
    //   While start, one entry is consumed per cycle:
    //     count 0        : { membrane_potential, pad, connection_count }
    //     count 1        : { gate, pad, threshold }
    //     count 2        : { bias, decay, refractory_power }
    //     count 3..N+2   : { weight, index, weight, index }
    //   where N = connection_count = number of weight ENTRIES (2 weights each).
    //   done asserts the cycle after the last weight entry and holds, with
    //   all outputs stable, until the parent pulses ack to say it captured
    //   the record; the module then clears done/count/current_weight_sum so
    //   the next start pulse begins a fresh record. rst clears everything.
    //   connection_count must be >= 1.
    //
    // count must reach connection_count + 2, so one bit wider than
    // CONNECTION_DEPTH covers the full range.
    logic        [ CONNECTION_DEPTH:0] count  /*verilator public*/;
    logic        [POTENTIAL_DEPTH-1:0] current_weight_sum  /*verilator public*/;

    // ------------------------- weight word decode -------------------------
    // A weight is stored in two's complement in the same WEIGHT_DEPTH bits it
    // always occupied - the packing has not changed, only how the top bit is
    // read. Sign extending here is what makes 8'hFF mean -1 rather than +255;
    // without it a negative weight would be the strongest excitatory synapse
    // in the layer. The sum itself stays a plain vector, because two's
    // complement addition is the same bits either way - it is decay_calc that
    // has to read the total as signed.
    logic signed [   WEIGHT_DEPTH-1:0] weight_hi;
    logic signed [   WEIGHT_DEPTH-1:0] weight_lo;
    logic        [    INDEX_DEPTH-1:0] index_hi;
    logic        [    INDEX_DEPTH-1:0] index_lo;
    logic        [POTENTIAL_DEPTH-1:0] contribution_hi;
    logic        [POTENTIAL_DEPTH-1:0] contribution_lo;

    assign weight_hi       = entry[ENTRY_DEPTH-1-:WEIGHT_DEPTH];
    assign index_hi        = entry[ENTRY_DEPTH-WEIGHT_DEPTH-1-:INDEX_DEPTH];
    assign weight_lo       = entry[ENTRY_DEPTH-WEIGHT_DEPTH-INDEX_DEPTH-1-:WEIGHT_DEPTH];
    assign index_lo        = entry[INDEX_DEPTH-1-:INDEX_DEPTH];

    // The size cast sign extends because the operand is signed.
    assign contribution_hi = sINs[index_hi] ? POTENTIAL_DEPTH'(weight_hi) : '0;
    assign contribution_lo = sINs[index_lo] ? POTENTIAL_DEPTH'(weight_lo) : '0;

    always_ff @(posedge clk) begin
        if (rst) begin
            done               <= '0;
            count              <= '0;
            connection_count   <= '0;
            current_weight_sum <= '0;
            membrane_potential <= '0;
            gate               <= '0;
            threshold          <= '0;
            bias               <= '0;
            decay              <= '0;
            refractory_power   <= '0;
            store              <= '0;

        end
        else if (done) begin
            // Hold the finished record (done + all decoded outputs) until the
            // parent acks having captured it, then clear for the next record.
            if (ack) begin
                done               <= '0;
                count              <= '0;
                connection_count   <= '0;
                current_weight_sum <= '0;
            end

        end
        else if (start && !done) begin
            count <= count + 1'b1;
            // Depends on packing structure. If that changes this will change as well!!!
            if (count == 0) begin
                membrane_potential <= entry[ENTRY_DEPTH-1-:POTENTIAL_DEPTH];
                connection_count   <= entry[CONNECTION_DEPTH-1:0];
                store              <= 1;
            end
            else if (count == 1) begin
                gate      <= entry[ENTRY_DEPTH-1-:GATE_DEPTH];
                threshold <= entry[THRESHOLD_DEPTH-1:0];
                store     <= 0;
            end
            else if (count == 2) begin
                bias             <= entry[ENTRY_DEPTH-1-:BIAS_DEPTH];
                decay            <= entry[ENTRY_DEPTH-BIAS_DEPTH-1-:DECAY_DEPTH];
                refractory_power <= entry[REFRACTORY_POWER_DEPTH-1:0];
                store            <= '0;
            end
            else begin
                // Entry layout (MSB first): weight, index, weight, index.
                store              <= '0;
                current_weight_sum <= current_weight_sum + contribution_hi + contribution_lo;
                if (count >= connection_count / 2 + connection_count % 2 + 2) begin
                    done <= '1;
                end
            end
        end
    end

    assign weight_sum = done ? current_weight_sum : '0;

endmodule
