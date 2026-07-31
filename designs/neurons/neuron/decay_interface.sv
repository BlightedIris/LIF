module decay_interface #(
    parameter int ENTRY_DEPTH,
    parameter int POTENTIAL_DEPTH,
    parameter int GATE_DEPTH,
    parameter int DECAY_DEPTH,
    parameter int REFRACTORY_POWER_DEPTH,
    parameter int BIAS_DEPTH,
    parameter int THRESHOLD_DEPTH,
    parameter int CONNECTION_DEPTH,
    parameter int WEIGHT_DEPTH,
    parameter int INDEX_DEPTH
) (
    input  logic                              en,
    input  logic                              clk,
    input  logic                              rst,
    input  logic                              valid,
    input  logic [ENTRY_DEPTH-1:0]            entry,
    output logic [POTENTIAL_DEPTH-1:0]        membrane_potential,
    output logic [POTENTIAL_DEPTH-1:0]        weight_sum,
    output logic [GATE_DEPTH-1:0]             gate,
    output logic [DECAY_DEPTH-1:0]            decay,
    output logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power,
    output logic [BIAS_DEPTH-1:0]             bias,
    output logic [THRESHOLD_DEPTH-1:0]        threshold,
    output logic                              done
);
    // Protocol contract:
    //   en pulse (1 cycle) arms the loader and clears previous state.
    //   While ready, one entry is consumed per cycle:
    //     count 0        : { membrane_potential, pad, connection_count }
    //     count 1        : { gate, pad, threshold }
    //     count 2        : { bias, decay, refractory_power }
    //     count 3..N+2   : { weight, index, weight, index }
    //   where N = connection_count = number of weight ENTRIES (2 weights each).
    //   done asserts the cycle after the last weight entry and holds until
    //   the next en pulse or rst. connection_count must be >= 1.

    // count must reach connection_count + 2, so one bit wider than
    // CONNECTION_DEPTH covers the full range.
    logic [CONNECTION_DEPTH:0]   count;
    logic [CONNECTION_DEPTH-1:0] connection_count;
    logic [POTENTIAL_DEPTH-1:0]  current_weight_sum;
    logic                        ready;

    always_ff @(posedge clk) begin
        if (rst) begin
            ready              <= '0;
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
        end else if (en && valid) begin
            ready              <= '1;
            done               <= '0;
            count              <= '0;
            current_weight_sum <= '0;
        end else if (ready) begin
            count <= count + 1'b1;
            // Depends on packing structure. If that changes this will change as well!!!
            if (count == 0) begin
                membrane_potential <= entry[ENTRY_DEPTH-1 -: POTENTIAL_DEPTH];
                connection_count   <= entry[CONNECTION_DEPTH-1:0];
            end else if (count == 1) begin
                gate      <= entry[ENTRY_DEPTH-1 -: GATE_DEPTH];
                threshold <= entry[THRESHOLD_DEPTH-1:0];
            end else if (count == 2) begin
                bias             <= entry[ENTRY_DEPTH-1 -: BIAS_DEPTH];
                decay            <= entry[ENTRY_DEPTH-BIAS_DEPTH-1 -: DECAY_DEPTH];
                refractory_power <= entry[REFRACTORY_POWER_DEPTH-1:0];
            end else begin
                // Entry layout (MSB first): weight, index, weight, index.
                // Indices are ignored here; only weights are accumulated.
                current_weight_sum <= current_weight_sum
                    + entry[ENTRY_DEPTH-1 -: WEIGHT_DEPTH]
                    + entry[ENTRY_DEPTH-WEIGHT_DEPTH-INDEX_DEPTH-1 -: WEIGHT_DEPTH];
                if (count == connection_count + 2) begin
                    ready <= '0;
                    done  <= '1;
                end
            end
        end
    end

    assign weight_sum = done ? current_weight_sum : '0;

endmodule
