import neuron_pkg::*;

module lifLayer #(
    parameter int N_NEURONS = 1,
    parameter int INPUT_C = 1,
    parameter int B_DEPTH = 16,
    parameter logic signed [N_NEURONS*INPUT_C*B_DEPTH-1:0] WEIGHTS = {N_NEURONS{{INPUT_C{B_DEPTH'(1)}}}},
    parameter neuron_t NEURONS [0:N_NEURONS-1] = '{default: '{bias: 100, threshold: 4000, gate: 2000, decay: 8, refractory_period: 2}}
) (
    input logic CLK,
    input logic RST,
    input logic synapse_in [0:INPUT_C-1],
    output logic sOUT [0:N_NEURONS-1]
);

    genvar n;
    generate
        for (n = 0; n < N_NEURONS; n++) begin : g_neuron
            localparam logic signed [INPUT_C*B_DEPTH-1:0] NEURON_WEIGHTS = WEIGHTS[(n+1)*(INPUT_C*B_DEPTH)-1 -: INPUT_C*B_DEPTH];
            neuron #(
                .INPUT_C(INPUT_C),
                .DECAY(NEURONS[n].decay),
                .THRESH(NEURONS[n].threshold),
                .REFRACTORY_PERIOD(NEURONS[n].refractory_period),
                .GATE(NEURONS[n].gate),
                .BIAS(NEURONS[n].bias),
                .B_DEPTH(B_DEPTH),
                .WEIGHTS(NEURON_WEIGHTS)
            ) u_neuron (
                .CLK(CLK),
                .RST(RST),
                .sINs(synapse_in),
                .sOUT(sOUT[n])
            );
        end
    endgenerate


endmodule