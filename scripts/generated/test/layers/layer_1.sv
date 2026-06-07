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
    neuron #(
        .INPUT_C(ERROR)
        .DECAY(ERROR)
        .THRESH(ERROR)
        .REFRACTORY_PERIOD(ERROR)
        .GATE(ERROR)
        .BIAS(ERROR)
        .B_DEPTH(ERROR)
        .WEIGHTS(ERROR)
    ) neuron_10 (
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
    ) neuron_11 (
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
    ) neuron_12 (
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
    ) neuron_13 (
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
    ) neuron_14 (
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
    ) neuron_15 (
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
    ) neuron_16 (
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
    ) neuron_17 (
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
    ) neuron_18 (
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
    ) neuron_19 (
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
    ) neuron_20 (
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
    ) neuron_21 (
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
    ) neuron_22 (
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
    ) neuron_23 (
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
    ) neuron_24 (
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
    ) neuron_25 (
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
    ) neuron_26 (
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
    ) neuron_27 (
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
    ) neuron_28 (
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
    ) neuron_29 (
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
    ) neuron_30 (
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
    ) neuron_31 (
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
    ) neuron_32 (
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
    ) neuron_33 (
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
    ) neuron_34 (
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
    ) neuron_35 (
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
    ) neuron_36 (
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
    ) neuron_37 (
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
    ) neuron_38 (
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
    ) neuron_39 (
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
    ) neuron_40 (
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
    ) neuron_41 (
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
    ) neuron_42 (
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
    ) neuron_43 (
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
    ) neuron_44 (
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
    ) neuron_45 (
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
    ) neuron_46 (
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
    ) neuron_47 (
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
    ) neuron_48 (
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
    ) neuron_49 (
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
    ) neuron_50 (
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
    ) neuron_51 (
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
    ) neuron_52 (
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
    ) neuron_53 (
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
    ) neuron_54 (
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
    ) neuron_55 (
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
    ) neuron_56 (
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
    ) neuron_57 (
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
    ) neuron_58 (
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
    ) neuron_59 (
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
    ) neuron_60 (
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
    ) neuron_61 (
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
    ) neuron_62 (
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
    ) neuron_63 (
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
    ) neuron_64 (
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
    ) neuron_65 (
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
    ) neuron_66 (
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
    ) neuron_67 (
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
    ) neuron_68 (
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
    ) neuron_69 (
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
    ) neuron_70 (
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
    ) neuron_71 (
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
    ) neuron_72 (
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
    ) neuron_73 (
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
    ) neuron_74 (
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
    ) neuron_75 (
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
    ) neuron_76 (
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
    ) neuron_77 (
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
    ) neuron_78 (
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
    ) neuron_79 (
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
    ) neuron_80 (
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
    ) neuron_81 (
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
    ) neuron_82 (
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
    ) neuron_83 (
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
    ) neuron_84 (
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
    ) neuron_85 (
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
    ) neuron_86 (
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
    ) neuron_87 (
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
    ) neuron_88 (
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
    ) neuron_89 (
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
    ) neuron_90 (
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
    ) neuron_91 (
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
    ) neuron_92 (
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
    ) neuron_93 (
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
    ) neuron_94 (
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
    ) neuron_95 (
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
    ) neuron_96 (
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
    ) neuron_97 (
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
    ) neuron_98 (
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
    ) neuron_99 (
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
    ) neuron_100 (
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
    ) neuron_101 (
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
    ) neuron_102 (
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
    ) neuron_103 (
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
    ) neuron_104 (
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
    ) neuron_105 (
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
    ) neuron_106 (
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
    ) neuron_107 (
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
    ) neuron_108 (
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
    ) neuron_109 (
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
    ) neuron_110 (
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
    ) neuron_111 (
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
    ) neuron_112 (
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
    ) neuron_113 (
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
    ) neuron_114 (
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
    ) neuron_115 (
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
    ) neuron_116 (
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
    ) neuron_117 (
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
    ) neuron_118 (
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
    ) neuron_119 (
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
    ) neuron_120 (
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
    ) neuron_121 (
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
    ) neuron_122 (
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
    ) neuron_123 (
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
    ) neuron_124 (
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
    ) neuron_125 (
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
    ) neuron_126 (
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
    ) neuron_127 (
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
    ) neuron_128 (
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
    ) neuron_129 (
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
    ) neuron_130 (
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
    ) neuron_131 (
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
    ) neuron_132 (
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
    ) neuron_133 (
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
    ) neuron_134 (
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
    ) neuron_135 (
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
    ) neuron_136 (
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
    ) neuron_137 (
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
    ) neuron_138 (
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
    ) neuron_139 (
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
    ) neuron_140 (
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
    ) neuron_141 (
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
    ) neuron_142 (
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
    ) neuron_143 (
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
    ) neuron_144 (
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
    ) neuron_145 (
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
    ) neuron_146 (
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
    ) neuron_147 (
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
    ) neuron_148 (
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
    ) neuron_149 (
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
    ) neuron_150 (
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
    ) neuron_151 (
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
    ) neuron_152 (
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
    ) neuron_153 (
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
    ) neuron_154 (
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
    ) neuron_155 (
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
    ) neuron_156 (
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
    ) neuron_157 (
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
    ) neuron_158 (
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
    ) neuron_159 (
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
    ) neuron_160 (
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
    ) neuron_161 (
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
    ) neuron_162 (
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
    ) neuron_163 (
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
    ) neuron_164 (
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
    ) neuron_165 (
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
    ) neuron_166 (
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
    ) neuron_167 (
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
    ) neuron_168 (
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
    ) neuron_169 (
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
    ) neuron_170 (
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
    ) neuron_171 (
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
    ) neuron_172 (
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
    ) neuron_173 (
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
    ) neuron_174 (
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
    ) neuron_175 (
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
    ) neuron_176 (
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
    ) neuron_177 (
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
    ) neuron_178 (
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
    ) neuron_179 (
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
    ) neuron_180 (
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
    ) neuron_181 (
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
    ) neuron_182 (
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
    ) neuron_183 (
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
    ) neuron_184 (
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
    ) neuron_185 (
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
    ) neuron_186 (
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
    ) neuron_187 (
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
    ) neuron_188 (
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
    ) neuron_189 (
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
    ) neuron_190 (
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
    ) neuron_191 (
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
    ) neuron_192 (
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
    ) neuron_193 (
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
    ) neuron_194 (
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
    ) neuron_195 (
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
    ) neuron_196 (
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
    ) neuron_197 (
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
    ) neuron_198 (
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
    ) neuron_199 (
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
    ) neuron_200 (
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
    ) neuron_201 (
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
    ) neuron_202 (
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
    ) neuron_203 (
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
    ) neuron_204 (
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
    ) neuron_205 (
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
    ) neuron_206 (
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
    ) neuron_207 (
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
    ) neuron_208 (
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
    ) neuron_209 (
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
    ) neuron_210 (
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
    ) neuron_211 (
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
    ) neuron_212 (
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
    ) neuron_213 (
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
    ) neuron_214 (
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
    ) neuron_215 (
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
    ) neuron_216 (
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
    ) neuron_217 (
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
    ) neuron_218 (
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
    ) neuron_219 (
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
    ) neuron_220 (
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
    ) neuron_221 (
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
    ) neuron_222 (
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
    ) neuron_223 (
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
    ) neuron_224 (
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
    ) neuron_225 (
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
    ) neuron_226 (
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
    ) neuron_227 (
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
    ) neuron_228 (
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
    ) neuron_229 (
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
    ) neuron_230 (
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
    ) neuron_231 (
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
    ) neuron_232 (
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
    ) neuron_233 (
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
    ) neuron_234 (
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
    ) neuron_235 (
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
    ) neuron_236 (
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
    ) neuron_237 (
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
    ) neuron_238 (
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
    ) neuron_239 (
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
    ) neuron_240 (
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
    ) neuron_241 (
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
    ) neuron_242 (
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
    ) neuron_243 (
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
    ) neuron_244 (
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
    ) neuron_245 (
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
    ) neuron_246 (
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
    ) neuron_247 (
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
    ) neuron_248 (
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
    ) neuron_249 (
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
    ) neuron_250 (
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
    ) neuron_251 (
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
    ) neuron_252 (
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
    ) neuron_253 (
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
    ) neuron_254 (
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
    ) neuron_255 (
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
    ) neuron_256 (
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
    ) neuron_257 (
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
    ) neuron_258 (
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
    ) neuron_259 (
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
    ) neuron_260 (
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
    ) neuron_261 (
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
    ) neuron_262 (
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
    ) neuron_263 (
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
    ) neuron_264 (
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
    ) neuron_265 (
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
    ) neuron_266 (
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
    ) neuron_267 (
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
    ) neuron_268 (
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
    ) neuron_269 (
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
    ) neuron_270 (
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
    ) neuron_271 (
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
    ) neuron_272 (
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
    ) neuron_273 (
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
    ) neuron_274 (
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
    ) neuron_275 (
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
    ) neuron_276 (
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
    ) neuron_277 (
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
    ) neuron_278 (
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
    ) neuron_279 (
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
    ) neuron_280 (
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
    ) neuron_281 (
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
    ) neuron_282 (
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
    ) neuron_283 (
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
    ) neuron_284 (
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
    ) neuron_285 (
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
    ) neuron_286 (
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
    ) neuron_287 (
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
    ) neuron_288 (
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
    ) neuron_289 (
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
    ) neuron_290 (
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
    ) neuron_291 (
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
    ) neuron_292 (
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
    ) neuron_293 (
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
    ) neuron_294 (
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
    ) neuron_295 (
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
    ) neuron_296 (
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
    ) neuron_297 (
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
    ) neuron_298 (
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
    ) neuron_299 (
        .CLK(CLK)
        .sINs(ERROR)
        .sOUT(ERROR)
    );


endmodule
