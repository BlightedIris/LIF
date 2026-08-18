module layer #(
    parameter int NEURON_C,
    parameter int PREV_LAYER_NEURONS,
    parameter int MEM_SIZE,
    parameter int REFRACTORY_POWER_DEPTH,
    parameter int THRESHOLD_DEPTH,
    parameter int GATE_DEPTH,
    parameter int DECAY_DEPTH,
    parameter int WEIGHT_DEPTH,
    parameter int POTENTIAL_DEPTH,
    parameter int BIAS_DEPTH,
    parameter int ENTRY_DEPTH,
    parameter int INDEX_DEPTH

) (
    input logic clk,
    rst,
    start,
    valid_i,
    input logic [PREV_LAYER_NEURONS-1:0] sINs,

    output logic ready,
    valid,
    done,
    output logic [NEURON_C-1:0] sOUTs
);

always_ff @(posedge clk) begin
    if (start) begin
        
    end
end
  // typedef enum {STREAM, LOADING, CALCULTING, WRITING} state_e;
  // state_e state = STREAM;
  //
  // logic [PREV_LAYER_NEURONS-1:0] neuron_states = '0;
  // logic neuron_state = 0;
  // logic in_op = 0;
  // logic output_states = '0;
  // loguc [ENTRY_DEPTH-1:0] current_entry = '0;
  // logic [BIAS_DEPTH-1:0] current_bias = '0;
  // logic [GATE_DEPTH-1:0] current_gate = '0;
  // logic [WEIGHT_DEPTH-1:0] current_weight = '0;
  // logic [THRESHOLD_DEPTH-1:0] current_threshold = '0;
  // logic [GATE_DEPTH-1:0] current_gate = '0;
  // logic [DECAY_DEPTH-1:0] current_decay = '0;
  // logic [REFRACTORY_POWER_DEPTH-1:0] current_refractory_power = '0;
  // logic [POTENTIAL_DEPTH-1:0] current_final_potential = '0;
  //
  // ram_manager #(
  //     .RAM_DEPTH(),
  //     .INIT_FILE(),
  //     .HEAD_W(),
  //     //.HEAD_CNT(),
  //     .ENTRY_W(),
  //     //.RAM_CNT(),
  //     .NRN_CNT_I(),
  //     .NRN_CNT_O(),
  //     .MAX_SYN_CNT()
  // ) ram_man (
  //     .clk(clk),
  //     .rst(rst),
  //     .start_read(start),
  //     .spk_data_in(sINs),
  //     .potential_wr_valid(decay_valid),
  //     .hdr_wr_data(current_final_potential),
  //     .entry_data_out(current_entry)
  // );
  //
  //
  // decay_interface #(
  //     .ENTRY_DEPTH(ENTRY_DEPTH),
  //     .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
  //     .GATE_DEPTH(GATE_DEPTH),
  //     .DECAY_DEPTH(DECAY_DEPTH),
  //     .REFRACTORY_POWER_DEPTH(REFRACTORY_POWER_DEPTH),
  //     .BIAS_DEPTH(BIAS_DEPTH),
  //     .THRESHOLD_DEPTH(THRESHOLD_DEPTH),
  //     .CONNECTION_DEPTH(CONNECTION_DEPTH),
  //     .WEIGHT_DEPTH(WEIGHT_DEPTH),
  //     .INDEX_DEPTH(INDEX_DEPTH)
  // ) decay_if (
  //     .en(),
  //     .clk(clk),
  //     .rst(rst),
  //     .valid,
  //     .entry(current_entry),
  //     .membrane_potential,
  //     .weight_sum,
  //     .gate,
  //     .decay,
  //     .refractory_power,
  //     .bias,
  //     .threshold,
  //     .done
  // );
  //
  // decay_calc #(
  //     .THRESHOLD_DEPTH(THRESHOLD_DEPTH),
  //     .GATE_DEPTH(GATE_DEPTH),
  //     .DECAY_DEPTH(DECAY_DEPTH),
  //     .REFRACTORY_POWER_DEPTH(REFRACTORY_POWER_DEPTH),
  //     .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
  //     .BIAS_DEPTH(BIAS_DEPTH)
  // ) decay_clc (
  //     .clk(clk),
  //     .rst(rst),
  //     .en(decay_en),
  //     .valid(valid_i),
  //     .weight_in(current_weight),
  //     .bias(current_bias),
  //     .threshold(current_threshold),
  //     .gate(current_gate),
  //     .decay(current_decay),
  //     .refractory_power(current_refractory_power),
  //     .final_potential(current_final_potential),
  //     .valid_o(decay_valid),
  //     .sOUT(current_sOUT)
  // );
  //
  // always_ff @(posedge clk) begin
  //   if (rst) begin
  //     ready <= 0;
  //     valid <= 0;
  //     done <= 0;
  //     neuron_states <= '0;
  //     output_states <= '0;
  //     sOUTs <= '0;
  //   end
  // end
  //
  // always_ff @(posedge clk) begin
  //   if (ready) begin
  //     sOUTs <= output_states;
  //   end
  // end
  //
  // always_ff @(posedge clk) begin
  //   if (start && !rst && valid_i) begin
  //     neuron_states <= sINs;
  //     in_op <= 1;
  //   end
  // end
  //
  // always_ff @(posedge clk) begin
  //   if (in_op) begin
  //     for (i = 0; i < MEM_SIZE; i++) begin
  //
  //     end
  //   end
  // end
  //
  endmodule
