// TODO: We will have to change decay_proto at some point from
// handling BRAM data from taking in a stream to requesting data
// This is because the entry might not be the same size as the
// address - Python code for now hardcodes these to be in sync
// but shouldn't have to

module neuron_calc #(
    // globals
    parameter int PREV_LAYER_NEURON_COUNT,
    parameter int NEURON_COUNT,

    localparam int NeuronCountDepth = $clog2(NEURON_COUNT) + 1,

    // memory
    parameter int ADDR_COUNT,
    parameter int ADDR_WIDTH,
    parameter string INIT_DATA,

    localparam int AddrCountDepht = $clog2(ADDR_COUNT),

    // decay interface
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

    // WRITE_FIFO
    parameter int WRITE_FIFO_DEPTH
) (
    input logic clk,
    rst,
    input logic [PREV_LAYER_NEURON_COUNT-1:0] sINs,

    output logic [NEURON_COUNT-1:0] sOUTs,
    output logic ready
);

  // entry_value is read out of `ram` at ADDR_WIDTH and fed straight into
  // decay_proto's ENTRY_DEPTH-wide entry input, so the two must agree.
  initial begin
    assert (ADDR_WIDTH == ENTRY_DEPTH)
    else
      $fatal(
          1, "neuron_calc: ADDR_WIDTH (%0d) must equal ENTRY_DEPTH (%0d)", ADDR_WIDTH, ENTRY_DEPTH
      );
  end

  // neuron
  logic [NeuronCountDepth-1:0] neuron_ptr = '0;
  logic sOUT = 0;


  // values
  logic [ADDR_WIDTH-1:0] new_value = '0;
  logic [AddrCountDepht-1:0] current_entry = '0;
  logic [ADDR_WIDTH-1:0] entry_value = '0;
  logic [AddrCountDepht-1:0] next_entry = '0;
  logic [AddrCountDepht-1:0] write_f_address = '0;
  logic [POTENTIAL_DEPTH-1:0] final_potential = '0;

  // signals
  logic bad_address = '0;
  logic mem_ready = '0;
  logic decay_if_done = '0;

  // actions
  logic read_f = '0;
  logic write_f = '0;
  assign read_f = decay_proto_start;

  // resets
  logic decay_calc_rst = 0 || rst;
  logic decay_proto_rst = 0 || rst;
  logic mem_rst = 0 || rst;


  logic [WRITE_FIFO_DEPTH-1:0][AddrCountDepht-1:0] write_fifo_address;
  logic [WRITE_FIFO_DEPTH-1:0][POTENTIAL_DEPTH-1:0] write_fifo_value;
  logic [WRITE_FIFO_DEPTH-1:0] read_ptr;
  logic [WRITE_FIFO_DEPTH-1:0] write_ptr;
  logic full;
  logic empty;
  logic store;

  fifo_ptr #(
      .DEPTH(WRITE_FIFO_DEPTH)
  ) write_fifo_ptr (
      .clk (clk),
      .rst (rst),
      .push(store),
      .pop (write_f),

      .write_ptr(write_ptr),
      .read_ptr(read_ptr),
      .full(full),
      .empty(empty)
  );

  always_ff @(posedge clk) begin
    if (store && !full) begin
      write_fifo_address[write_ptr] <= current_entry;
      write_fifo_value[write_ptr] <= final_potential;
      decay_calc_rst <= 0;
    end
    if (write_f && !empty) begin
      write_f_address <= write_fifo_address[read_ptr];
      new_value <= write_fifo_value[read_ptr];
      sOUTs[neuron_ptr] <= sOUT;
      neuron_ptr <= neuron_ptr + 1;
      decay_calc_rst <= 1;
    end else begin
      decay_calc_rst <= 0;
    end
  end

  bram #(
      .ADDR_COUNT(ADDR_COUNT),
      .ADDR_WIDTH(ADDR_WIDTH),
      .INIT_DATA (INIT_DATA)
  ) memory (
      .clk(clk),
      .rst(mem_rst),
      .en(read_f || write_f),
      .read(read_f),
      .write(write_f),
      .write_value(new_value),
      .address(write_f ? write_f_address : current_entry),

      .ready(mem_ready),
      .invalid_addr(bad_address),
      .entry(entry_value)
  );

  always_ff @(posedge clk) begin
    if (rst) begin
      ready <= 0;
    end else if (mem_ready && decay_proto_start) begin
      if (next_entry == ADDR_COUNT) begin
        ready <= 1;
      end else begin
        current_entry <= next_entry;
        next_entry <= next_entry + 1;
        ready <= 0;
      end
    end
  end
  logic [POTENTIAL_DEPTH - 1 : 0] ctxt_potential = 0;
  logic [WRITE_FIFO_DEPTH-1 : 0][POTENTIAL_DEPTH - 1 : 0] potential_store;
  logic [GATE_DEPTH - 1 : 0] ctxt_gate = 0;
  logic [WRITE_FIFO_DEPTH-1 : 0][GATE_DEPTH - 1 : 0] gate_store;
  logic [DECAY_DEPTH - 1 : 0] ctxt_decay = 0;
  logic [WRITE_FIFO_DEPTH-1 : 0][DECAY_DEPTH - 1 : 0] decay_store;
  logic [REFRACTORY_POWER_DEPTH - 1 : 0] ctxt_refractory_power = 0;
  logic [WRITE_FIFO_DEPTH-1 : 0][REFRACTORY_POWER_DEPTH - 1 : 0] refractory_power_store;
  logic [BIAS_DEPTH - 1 : 0] ctxt_bias = 0;
  logic [WRITE_FIFO_DEPTH-1 : 0][BIAS_DEPTH-1 : 0] bias_store;
  logic [THRESHOLD_DEPTH - 1 : 0] ctxt_threshold = 0;
  logic [WRITE_FIFO_DEPTH-1 : 0][THRESHOLD_DEPTH - 1 : 0] threshold_store;
  logic [POTENTIAL_DEPTH - 1 : 0] ctxt_weight_sum = 0;
  logic [WRITE_FIFO_DEPTH-1 : 0][POTENTIAL_DEPTH - 1 : 0] weight_sum_store;
  logic [WRITE_FIFO_DEPTH-1:0] read_ptr_ctxt;
  logic [WRITE_FIFO_DEPTH-1:0] write_ptr_ctxt;
  logic full_ctxt;
  logic empty_ctxt;
  logic ctxt_data_valid = '0;

  fifo_ptr #(
      .DEPTH(WRITE_FIFO_DEPTH)
  ) ctxt_fifo_ptr (
      .clk (clk),
      .rst (rst),
      .push(decay_if_done),
      .pop (write_f),

      .write_ptr(write_ptr_ctxt),
      .read_ptr(read_ptr_ctxt),
      .full(full_ctxt),
      .empty(empty_ctxt)
  );

  always_ff @(posedge clk) begin
    if (rst) begin
      ctxt_data_valid <= '0;
    end else begin
      if (decay_if_done && !full_ctxt) begin
        potential_store[write_ptr_ctxt] <= ctxt_potential;
        decay_store[write_ptr_ctxt] <= ctxt_decay;
        gate_store[write_ptr_ctxt] <= ctxt_gate;
        threshold_store[write_ptr_ctxt] <= ctxt_threshold;
        weight_sum_store[write_ptr_ctxt] <= ctxt_weight_sum;
        refractory_power_store[write_ptr_ctxt] <= ctxt_refractory_power;
        bias_store[write_ptr_ctxt] <= ctxt_bias;
      end
      if (write_f && !empty_ctxt) begin
        membrane_potential <= potential_store[read_ptr_ctxt];
        decay <= decay_store[read_ptr_ctxt];
        threshold <= threshold_store[read_ptr_ctxt];
        weight_sum <= weight_sum_store[read_ptr_ctxt];
        refractory_power <= refractory_power_store[read_ptr_ctxt];
        gate <= gate_store[read_ptr_ctxt];
        bias <= bias_store[read_ptr_ctxt];
        ctxt_data_valid <= 1;
      end else begin
        ctxt_data_valid <= 0;
      end
    end
  end

  assign decay_proto_start = !decay_if_done && !full_ctxt && !write_f && !ready;

  logic [POTENTIAL_DEPTH-1:0] weight_sum;
  logic [POTENTIAL_DEPTH-1:0] membrane_potential;
  logic [GATE_DEPTH-1:0] gate;
  logic [DECAY_DEPTH-1:0] decay;
  logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power;
  logic [BIAS_DEPTH-1:0] bias;
  logic [THRESHOLD_DEPTH-1:0] threshold;

  decay_proto #(
      .ENTRY_DEPTH(ENTRY_DEPTH),
      .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
      .GATE_DEPTH(GATE_DEPTH),
      .DECAY_DEPTH(DECAY_DEPTH),
      .REFRACTORY_POWER_DEPTH(REFRACTORY_POWER_DEPTH),
      .BIAS_DEPTH(BIAS_DEPTH),
      .THRESHOLD_DEPTH(THRESHOLD_DEPTH),
      .CONNECTION_DEPTH(CONNECTION_DEPTH),
      .WEIGHT_DEPTH(WEIGHT_DEPTH),
      .INDEX_DEPTH(INDEX_DEPTH),
      .PREV_LAYER_NEURON_COUNT(PREV_LAYER_NEURON_COUNT)
  ) decay_protocol_if (
      .clk(clk),
      .start(decay_proto_start),
      .ack(decay_if_done && !full_ctxt),
      .rst(decay_proto_rst),
      .sINs(sINs),
      .entry(entry_value),
      .membrane_potential(ctxt_potential),
      .weight_sum(ctxt_weight_sum),
      .gate(ctxt_gate),
      .decay(ctxt_decay),
      .refractory_power(ctxt_refractory_power),
      .bias(ctxt_bias),
      .threshold(ctxt_threshold),
      .done(decay_if_done),
      .store(store)
  );

  decay_calc #(
      .THRESHOLD_DEPTH(THRESHOLD_DEPTH),
      .GATE_DEPTH(GATE_DEPTH),
      .DECAY_DEPTH(DECAY_DEPTH),
      .REFRACTORY_POWER_DEPTH(REFRACTORY_POWER_DEPTH),
      .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
      .BIAS_DEPTH(BIAS_DEPTH)
  ) decay_calc (
      .clk(clk),
      .rst(decay_calc_rst),
      .en(ctxt_data_valid),
      .weight_in(weight_sum),
      .bias(bias),
      .threshold(threshold),
      .gate(gate),
      .decay(decay),
      .refractory_power(refractory_power),

      .final_potential(final_potential),
      .valid_o(write_f),
      .sOUT(sOUT)
  );

endmodule

