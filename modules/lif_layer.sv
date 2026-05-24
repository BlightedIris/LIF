import neuron_pkg::neuron_t;
import neuron_pkg::CONNECTIONS;
import synapse_pkg::B_DEPTH;

module lif_layer #(
    parameter int N_NEURONS = 1,
    parameter int PREV_LAYER_OUTPUTS = 1000,
    parameter neuron_t IN_CONNECTION_DATA [0:N_NEURONS-1] = '{ // Example of what will be the structure of what gets compiled
        '{
            bias: 100,
            threshold: 4000,
            gate: 2000,
            decay: 8,
            refractory_period: 2,
            synapses: '{
                default: '{indxs: {100{7'd0}}, weight: {100{16'sd0}}},
                0: '{
                    indxs: '{default: 7'd0, 0: 7'd3},
                    weight: '{default: 16'sd0, 0: 16'sd1}
                }
            }
        }
    }
) (
    input logic CLK,
    input logic RST,
    input logic sINs [0:PREV_LAYER_OUTPUTS-1],
    output logic sOUTs [0:N_NEURONS-1]
);

    function automatic logic signed [CONNECTIONS*B_DEPTH-1:0] pack_weights(input logic signed [CONNECTIONS-1:0][B_DEPTH-1:0] syn_weights);
        integer c;
        begin
            pack_weights = '0;
            for (c = 0; c < CONNECTIONS; c++) begin
                pack_weights[(c+1)*B_DEPTH-1 -: B_DEPTH] = syn_weights[c];
            end
        end
    endfunction

    genvar n;
    generate
        for (n = 0; n < N_NEURONS; n++) begin : g_neuron
            localparam logic signed [CONNECTIONS*B_DEPTH-1:0] NEURON_WEIGHTS = pack_weights(IN_CONNECTION_DATA[n].synapses[0].weight[CONNECTIONS-1:0]);
            logic neuron_sINs [0:CONNECTIONS-1];
            integer c;

            always_comb begin
                for (c = 0; c < CONNECTIONS; c++) begin
                    int src_idx;
                    src_idx = int'(IN_CONNECTION_DATA[n].synapses[0].indxs[c]);
                    if (src_idx < PREV_LAYER_OUTPUTS) begin
                        neuron_sINs[c] = sINs[src_idx];
                    end else begin
                        neuron_sINs[c] = 1'b0;
                    end
                end
            end

            neuron #(
                .INPUT_C(CONNECTIONS),
                .DECAY(IN_CONNECTION_DATA[n].decay),
                .THRESH(IN_CONNECTION_DATA[n].threshold),
                .REFRACTORY_PERIOD(IN_CONNECTION_DATA[n].refractory_period),
                .GATE(IN_CONNECTION_DATA[n].gate),
                .BIAS(IN_CONNECTION_DATA[n].bias),
                .B_DEPTH(B_DEPTH),
                .WEIGHTS(NEURON_WEIGHTS)
            ) u_neuron (
                .CLK(CLK),
                .RST(RST),
                .sINs(neuron_sINs),
                .sOUT(sOUTs[n])
            );
        end
    endgenerate

endmodule

