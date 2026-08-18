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
    start,
    en,
    input logic [PREV_LAYER_NEURON_COUNT-1:0] sINs,

    output logic [NEURON_COUNT-1:0] sOUTs,
    output logic ready
);

  // neuron
  logic [NeuronCountDepth-1:0] neuron_ptr = '0;
  logic sOUT = 0;


  // values
  logic [ADDR_WIDTH-1:0] new_entry_value = '0;
  logic [AddrCountDepht-1:0] current_entry = '0;
  logic [AddrCountDepht-1:0] entry_address = '0;
  logic [POTENTIAL_DEPTH-1:0] final_potential = '0;

  // signals
  logic bad_address = '0;
  logic mem_ready = '0;
  logic decay_if_ready = '0;
  logic decay_if_done = '0;

// actions
  logic read_entry = '0;
  logic write_entry = '0;
  assign read_entry = decay_if_done && !write_entry;

  // resets
  logic decay_calc_rst = 0 || rst;
  logic decay_proto_rst = 0 || rst;
  logic mem_rst = 0 || rst;


  logic [WRITE_FIFO_DEPTH-1:0][ADDR_WIDTH-1:0] write_fifo_address;
  logic [WRITE_FIFO_DEPTH-1:0][POTENTIAL_DEPTH-1:0] write_fifo_value;
  logic [WRITE_FIFO_DEPTH-1:0] read_ptr;
  logic [WRITE_FIFO_DEPTH-1:0] write_ptr;
  logic full;
  logic empty;
  logic last_read;
  logic store;

  assign full  = (write_ptr - 1 == read_ptr) && !last_read;
  assign empty = (write_ptr == read_ptr) && last_read;

  always_ff @(posedge clk) begin
    if (store && !full) begin
      write_fifo_address[write_ptr] <= current_entry;
      write_fifo_value[write_ptr] <= final_potential;
      write_ptr <= write_ptr + 1;
      last_read <= 0;
      decay_calc_rst <= 0;
    end
    if (write_entry && !empty) begin
      write_entry_address <= write_fifo_address[read_ptr];
      new_entry_value <= write_fifo_value[read_ptr];
      read_ptr <= read_ptr + 1;
      last_read <= 1;
      sOUTs[neuron_ptr] <= sOUT;
      neuron_ptr <= neuron_ptr + 1;
      decay_calc_rst <= 1;
    end else begin
      decay_calc_rst <= 0;
    end
  end

  ram #(
      .ADDR_COUNT(ADDR_COUNT),
      .ADDR_WIDTH(ADDR_WIDTH),
      .INIT_DATA (INIT_DATA)
  ) memory (
      .clk(clk),
      .rst(mem_rst),
      .en(decay_if_ready || write_entry),
      .read(read_entry),
      .write(write_entry),
      .write_value(new_entry_value),
      .address(current_entry),

      .ready(mem_ready),
      .invalid_addr(bad_address),
      .entry(entry_value)
  );

  always_ff @(posedge clk) begin
    if (mem_ready) begin
      if (entry_address == ADDR_COUNT) begin
        ready <= 1;
      end else begin
        current_entry <= entry_address;
        entry_address <= entry_address + 1;
        ready <= 0;
      end
    end
  end

  assign can_read = !read_entry && mem_ready;
  assign can_write = !write_entry && mem_ready;

  assign decay_proto_en = can_write || can_read;

  logic [WEIGHT_DEPTH-1:0] weight_sum;
  logic [POTENTIAL_DEPTH-1:0] membrane_potential;
  logic [GATE_DEPTH-1:0] gate;
  logic [DECAY_DEPTH-1:0] decay;
  logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power;
  logic [BIAS_DEPTH-1:0] bias;
  logic [THRESHOLD_DEPTH-1:0] threshold;

  decay_interface #(
      .ENTRY_DEPTH(ENTRY_DEPTH),
      .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
      .GATE_DEPTH(GATE_DEPTH),
      .DECAY_DEPTH(DECAY_DEPTH),
      .REFRACTORY_POWER_DEPTH(REFRACTORY_POWER_DEPTH),
      .BIAS_DEPTH(BIAS_DEPTH),
      .THRESHOLD_DEPTH(THRESHOLD_DEPTH),
      .CONNECTION_DEPTH(CONNECTION_DEPTH),
      .WEIGHT_DEPTH(WEIGHT_DEPTH),
      .PREV_LAYER_NEURON_COUNT(PREV_LAYER_NEURON_COUNT)
  ) decay_protocol_if (
      .en(decay_proto_en && !full),
      .clk(clk),
      .rst(decay_proto_rst),
      .sINs(sINs),
      .entry(current_entry),
      .membrane_potential(membrane_potential),
      .weight_sum(weight_sum),
      .gate(gate),
      .decay(decay),
      .refractory_power(refractory_power),
      .bias(bias),
      .threshold(threshold),
      .done(decay_if_done),
      .ready(decay_if_ready),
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
      .en(decay_if_done && !full),
      .weight_in(weight_sum),
      .bias(bias),
      .threshold(threshold),
      .gate(gate),
      .decay(decay),
      .refractory_power(refractory_power),

      .final_potential(final_potential),
      .valid_o(write_entry),
      .sOUT(sOUT)
  );

endmodule

