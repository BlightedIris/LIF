module lif_layer_template #(
    parameter int N_NEURONS,
    parameter int PREV_LAYER_OUTPUTS
) (
    input logic CLK,
    input logic RST,
    input logic [PREV_LAYER_OUTPUTS-1:0] sINs,
    output logic [N_NEURONS-1:0] sOUTs
);
    
    neuron #(
        .INPUT_C(ERROR)
        .DECAY(ERROR)
        .THRESH(ERROR)
        .REFRACTORY_PERIOD(ERROR)
        .GATE(ERROR)
        .BIAS(ERROR)
        .B_DEPTH(ERROR)
        .WEIGHTS(ERROR)
    ) neuron_0 (
        .CLK(CLK)
        .sINs(ERROR)
        .sOUT(ERROR)
    );
    neuron #(
        .INPUT_C(ERROR)
        .DECAY(ERROR)
        .THRESH(ERROR)
        .REFRACTORY_PERIOD(ERROR)
        .GATE(ERROR)
        .BIAS(ERROR)
        .B_DEPTH(ERROR)
        .WEIGHTS(ERROR)
    ) neuron_1 (
        .CLK(CLK)
        .sINs(ERROR)
        .sOUT(ERROR)
    );
    neuron #(
        .INPUT_C(ERROR)
        .DECAY(ERROR)
        .THRESH(ERROR)
        .REFRACTORY_PERIOD(ERROR)
        .GATE(ERROR)
        .BIAS(ERROR)
        .B_DEPTH(ERROR)
        .WEIGHTS(ERROR)
    ) neuron_2 (
        .CLK(CLK)
        .sINs(ERROR)
        .sOUT(ERROR)
    );
    neuron #(
        .INPUT_C(ERROR)
        .DECAY(ERROR)
        .THRESH(ERROR)
        .REFRACTORY_PERIOD(ERROR)
        .GATE(ERROR)
        .BIAS(ERROR)
        .B_DEPTH(ERROR)
        .WEIGHTS(ERROR)
    ) neuron_3 (
        .CLK(CLK)
        .sINs(ERROR)
        .sOUT(ERROR)
    );
    neuron #(
        .INPUT_C(ERROR)
        .DECAY(ERROR)
        .THRESH(ERROR)
        .REFRACTORY_PERIOD(ERROR)
        .GATE(ERROR)
        .BIAS(ERROR)
        .B_DEPTH(ERROR)
        .WEIGHTS(ERROR)
    ) neuron_4 (
        .CLK(CLK)
        .sINs(ERROR)
        .sOUT(ERROR)
    );
    neuron #(
        .INPUT_C(ERROR)
        .DECAY(ERROR)
        .THRESH(ERROR)
        .REFRACTORY_PERIOD(ERROR)
        .GATE(ERROR)
        .BIAS(ERROR)
        .B_DEPTH(ERROR)
        .WEIGHTS(ERROR)
    ) neuron_5 (
        .CLK(CLK)
        .sINs(ERROR)
        .sOUT(ERROR)
    );
    neuron #(
        .INPUT_C(ERROR)
        .DECAY(ERROR)
        .THRESH(ERROR)
        .REFRACTORY_PERIOD(ERROR)
        .GATE(ERROR)
        .BIAS(ERROR)
        .B_DEPTH(ERROR)
        .WEIGHTS(ERROR)
    ) neuron_6 (
        .CLK(CLK)
        .sINs(ERROR)
        .sOUT(ERROR)
    );
    neuron #(
        .INPUT_C(ERROR)
        .DECAY(ERROR)
        .THRESH(ERROR)
        .REFRACTORY_PERIOD(ERROR)
        .GATE(ERROR)
        .BIAS(ERROR)
        .B_DEPTH(ERROR)
        .WEIGHTS(ERROR)
    ) neuron_7 (
        .CLK(CLK)
        .sINs(ERROR)
        .sOUT(ERROR)
    );
    neuron #(
        .INPUT_C(ERROR)
        .DECAY(ERROR)
        .THRESH(ERROR)
        .REFRACTORY_PERIOD(ERROR)
        .GATE(ERROR)
        .BIAS(ERROR)
        .B_DEPTH(ERROR)
        .WEIGHTS(ERROR)
    ) neuron_8 (
        .CLK(CLK)
        .sINs(ERROR)
        .sOUT(ERROR)
    );
    neuron #(
        .INPUT_C(ERROR)
        .DECAY(ERROR)
        .THRESH(ERROR)
        .REFRACTORY_PERIOD(ERROR)
        .GATE(ERROR)
        .BIAS(ERROR)
        .B_DEPTH(ERROR)
        .WEIGHTS(ERROR)
    ) neuron_9 (
        .CLK(CLK)
        .sINs(ERROR)
        .sOUT(ERROR)
    );


endmodule
