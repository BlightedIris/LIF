import neuron_pkg::neuron_t;
import synapse_pkg::MAX_CONNECTIONS;
import synapse_pkg::B_DEPTH;

module output_layer #(
    parameter int N_NEURONS,
    parameter int PREV_LAYER_OUTPUTS,
    parameter neuron_t IN_CONNECTION_DATA [0:N_NEURONS-1]
) (
    input logic CLK, 
    input logic RST,
    input logic [PREV_LAYER_OUTPUTS-1:0] sINs,
    output logic [N_NEURONS-1:0] sOUTs
);

    function automatic logic signed [MAX_CONNECTIONS*B_DEPTH-1:0] pack_weights(
        input logic signed [MAX_CONNECTIONS-1:0][B_DEPTH-1:0] syn_weights
    );        
        integer c;
        begin
            pack_weights = '0;
            for (c = 0; c < MAX_CONNECTIONS; c++) begin
                pack_weights[(c+1)*B_DEPTH-1 -: B_DEPTH] = syn_weights[c];
            end
        end
    endfunction

    function automatic logic signed[MAX_CONNECTIONS*B_DEPTH-1:0] pack_inhibitions(
        input logic signed [MAX_CONNECTIONS-1:0][B_DEPTH-1:0] inh_weights
    );
        integer w;
        begin
            pack_inhibitions = '0;
            for (w = 0; w < MAX_CONNECTIONS; w++) begin
                pack_inhibitions[(w+1)*B_DEPTH-1 -: B_DEPTH] = inh_weights[w];
            end
        end
    endfunction

    genvar n;
    generate
        for (n = 0; n < N_NEURONS; n++) begin : g_neuron
            localparam int N_CONN = IN_CONNECTION_DATA[n].weight_count;
            localparam int N_IHB = IN_CONNECTION_DATA[n].inhibition_count;
            localparam logic signed [MAX_CONNECTIONS*B_DEPTH-1:0] ALL_WEIGHTS = pack_weights(IN_CONNECTION_DATA[n].synapses.weight);
            localparam logic signed [MAX_CONNECTIONS*B_DEPTH-1:0] ALL_INHIBITIONS = pack_inhibitions(IN_CONNECTION_DATA[n].inhibitions.weight);
            localparam logic signed [(N_CONN+N_IHB)*B_DEPTH-1:0] NEURON_WEIGHTS = {ALL_INHIBITIONS[N_IHB*B_DEPTH-1:0], ALL_WEIGHTS[N_CONN*B_DEPTH-1:0]};
            logic [N_CONN+N_IHB-1:0] neuron_sINs;
            integer c;
            integer i;
            always_comb begin
                for (c = 0; c < N_CONN; c++) begin
                    int src_idx;
                    src_idx = int'(IN_CONNECTION_DATA[n].synapses.indxs[c]);
                    neuron_sINs[c] = sINs[src_idx];
                end
                for (i = 0; i < N_IHB; i++ ) begin
                    neuron_sINs[N_CONN+i] = sOUTs[int'(IN_CONNECTION_DATA[n].inhibitions.indxs[i])]; 
                end
            end

            neuron #(
                .INPUT_C(N_CONN+N_IHB),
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