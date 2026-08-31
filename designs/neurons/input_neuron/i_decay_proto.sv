module i_decay_proto #(
    parameter int ENTRY_DEPTH,
    parameter int POTENTIAL_DEPTH,
    parameter int GATE_DEPTH,
    parameter int DECAY_DEPTH,
    parameter int REFRACTORY_POWER_DEPTH,
    parameter int BIAS_DEPTH,
    parameter int THRESHOLD_DEPTH
) (
    input  logic                              start,
    input  logic                              ack,
    input  logic                              clk,
    input  logic                              rst,
    input  logic [           ENTRY_DEPTH-1:0] entry,
    output logic [       POTENTIAL_DEPTH-1:0] membrane_potential,
    output logic [            GATE_DEPTH-1:0] gate,
    output logic [           DECAY_DEPTH-1:0] decay,
    output logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power,
    output logic [            BIAS_DEPTH-1:0] bias,
    output logic [       THRESHOLD_DEPTH-1:0] threshold,
    output logic                              done,
    store
);
    // Protocol contract:
    //   start is level-driven by the parent: held high while it keeps
    //   streaming words on `entry`, dropped once `done` is observed.
    //   While start, one entry is consumed per cycle:
    //     count 0        : { membrane_potential, pad, connection_count }
    //     count 1        : { gate, pad, threshold }
    //     count 2        : { bias, decay, refractory_power }
    //   done asserts the cycle after the last entry and holds it, with
    //   all outputs stable, until the parent pulses ack to say it captured
    //   the record; the module then clears done/count so
    //   the next start pulse begins a fresh record. rst clears everything.

    logic [2:0] count  /*verilator public*/;
    always_ff @(posedge clk) begin
        if (rst) begin
            done               <= '0;
            count              <= '0;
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
                done  <= '0;
                count <= '0;
            end

        end
        else if (start && !done) begin
            count <= count + 1'b1;
            // Depends on packing structure. If that changes this will change as well!!!
            if (count == 0) begin
                membrane_potential <= entry[ENTRY_DEPTH-1-:POTENTIAL_DEPTH];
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
                done             <= 1;
            end
        end
    end
endmodule
