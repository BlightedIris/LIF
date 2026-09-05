module decay_calc #(
    parameter int THRESHOLD_DEPTH,
    parameter int GATE_DEPTH,
    parameter int DECAY_DEPTH,
    parameter int REFRACTORY_POWER_DEPTH,
    parameter int POTENTIAL_DEPTH,
    parameter int BIAS_DEPTH
) (
    input logic                              clk,
    input logic                              rst,
    input logic                              en,
    input logic [       POTENTIAL_DEPTH-1:0] weight_in,
    input logic [       POTENTIAL_DEPTH-1:0] potential_in,
    input logic [            BIAS_DEPTH-1:0] bias,
    input logic [       THRESHOLD_DEPTH-1:0] threshold,
    input logic [            GATE_DEPTH-1:0] gate,
    input logic [           DECAY_DEPTH-1:0] decay,
    input logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power,

    output logic [POTENTIAL_DEPTH-1:0] final_potential,
    output logic                       valid_o,
    output logic                       sOUT
);
    logic signed [POTENTIAL_DEPTH:0] membrane_v;
    logic                            en_d;

    // On the cycle en rises the membrane is seeded from the record's stored
    // potential, so a neuron resumes where the previous timestep left it.
    // While en stays high the module keeps integrating its own state, which
    // is what a free-running (non record-driven) parent expects.
    logic signed [POTENTIAL_DEPTH:0] seed;
    assign seed = (en && !en_d) ? potential_in : membrane_v;

    logic signed [  POTENTIAL_DEPTH:0] decayed_voltage;
    logic signed [  POTENTIAL_DEPTH:0] refractory_voltage;
    logic signed [  POTENTIAL_DEPTH:0] base_voltage;

    // weight_in and bias are two's complement: decay_proto accumulated sign
    // extended weights into weight_in, and the bias field is signed in the
    // record. Reading them as unsigned here would undo all of that.
    logic signed [POTENTIAL_DEPTH-1:0] weight_signed;
    logic signed [     BIAS_DEPTH-1:0] bias_signed;
    logic signed [  POTENTIAL_DEPTH:0] integrated;

    // gate and threshold arrive unsigned, and mixing them into an expression
    // makes the *whole* expression unsigned - at which point bias_signed is
    // zero extended rather than sign extended, and a bias of -5 is read as
    // +4091. Widening them by a zero bit and casting once here keeps every
    // arithmetic expression below signed, which is the only way the signed
    // bias and weight sum survive.
    logic signed [       GATE_DEPTH:0] gate_signed;
    logic signed [  THRESHOLD_DEPTH:0] threshold_signed;

    assign gate_signed        = $signed({1'b0, gate});
    assign threshold_signed   = $signed({1'b0, threshold});

    assign weight_signed      = weight_in;
    assign bias_signed        = bias;

    assign sOUT               = (membrane_v >= threshold_signed);
    // Arithmetic shifts, because the expressions are signed now. Both
    // differences are non-negative in the branch that selects them anyway -
    // base_voltage picks on seed against gate.
    assign decayed_voltage    = seed - ((seed - gate_signed) >>> decay) + bias_signed;
    assign refractory_voltage = seed + ((gate_signed - seed) >>> refractory_power) + bias_signed;
    assign base_voltage       = (seed < gate_signed) ? refractory_voltage : decayed_voltage;
    assign integrated         = base_voltage + weight_signed;
    assign final_potential    = membrane_v;

    always_ff @(posedge clk) begin
        en_d <= en;
        if (rst) begin
            membrane_v <= '0;
            valid_o    <= '0;
            en_d       <= '0;
        end
        else if (!en) begin
            membrane_v <= '0;
            valid_o    <= '0;
        end
        else begin
            if (seed > threshold_signed) begin
                // Reset by subtraction: the spike was visible on sOUT for one
                // cycle, carry the surplus into the next integration window.
                membrane_v <= seed - threshold_signed;
            end
            else if (integrated < 0) begin
                // Inhibition can drive the sum under; the membrane floors at rest
                // rather than going negative, which keeps final_potential a plain
                // unsigned value the record can store and read back.
                membrane_v <= '0;
            end
            else begin
                membrane_v <= integrated;
            end
            valid_o <= 1;
        end
    end
endmodule
