module input_neuron_calc #(
    parameter  int NEURON_COUNT,
    localparam int NeuronCountDepth = $clog2(NEURON_COUNT),

    parameter  int ADDR_COUNT,
    localparam int AddrCountDepht = $clog2(ADDR_COUNT),
    parameter  int ADDR_WIDTH,
    parameter  int ENTRY_DEPTH,

    parameter string INIT_DATA,

    parameter int POTENTIAL_DEPTH,
    parameter int GATE_DEPTH,
    parameter int DECAY_DEPTH,
    parameter int REFRACTORY_POWER_DEPTH,
    parameter int BIAS_DEPTH,
    parameter int THRESHOLD_DEPTH,

    parameter  int DATA_DEPTH,
    localparam int AddressPackingBits = ADDR_WIDTH % DATA_DEPTH,
    localparam int PixelsPerAddress   = ADDR_WIDTH / DATA_DEPTH,

    parameter int WRITE_FIFO_DEPTH
) (
    input logic clk,
    rst,
    input logic [ADDR_WIDTH-1:0] pixel_data,

    output logic done,
    output [NEURON_COUNT-1:0] sOUTs
);

  logic ready = 0;
  logic [NeuronCountDepth-1:0] neuron_ptr = '0;
  logic sOUT = 0;
  logic [ADDR_WIDTH-1:0] pixel_store = '0;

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
  assign read_f = !decay_if_done && !write_f && !ready;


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
  ) neuron_state_ptr (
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

  always_ff @(posedge clk) begin
    if (rst) begin
      ready <= 0;
    end else if (mem_ready && read_f) begin
      if (next_entry == ADDR_COUNT) begin
        ready <= 1;
      end else begin
        current_entry <= next_entry;
        next_entry <= next_entry + 1;
        ready <= 0;
      end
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

  logic [POTENTIAL_DEPTH-1:0] membrane_potential;
  logic [GATE_DEPTH-1:0] gate;
  logic [DECAY_DEPTH-1:0] decay;
  logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power;
  logic [BIAS_DEPTH-1:0] bias;
  logic [THRESHOLD_DEPTH-1:0] threshold;

  i_decay_proto #(
      .ENTRY_DEPTH(ENTRY_DEPTH),
      .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
      .GATE_DEPTH(GATE_DEPTH),
      .DECAY_DEPTH(DECAY_DEPTH),
      .REFRACTORY_POWER_DEPTH(REFRACTORY_POWER_DEPTH),
      .BIAS_DEPTH(BIAS_DEPTH),
      .THRESHOLD_DEPTH(THRESHOLD_DEPTH)
  ) decay_protocol_if (
      .clk(clk),
      .start(read_f),
      .ack(decay_if_done),
      .rst(decay_proto_rst),
      .entry(entry_value),
      .membrane_potential(membrane_potential),
      .gate(gate),
      .decay(decay),
      .refractory_power(refractory_power),
      .bias(bias),
      .threshold(threshold),
      .done(decay_if_done),
      .store(store)
  );

  i_decay_calc #(
      .THRESHOLD_DEPTH,
      .GATE_DEPTH,
      .DECAY_DEPTH,
      .REFRACTORY_POWER_DEPTH,
      .POTENTIAL_DEPTH,
      .BIAS_DEPTH
  ) decay_calc (
      .clk(clk),
      .rst(decay_calc_rst),
      .en(decay_if_done),
      .pixel_data_in(pixel_data),
      .bias(bias),
      .threshold(threshold),
      .refractory_power(refractory_power),
      .decay(decay),
      .gate(gate),
      .final_potential(final_potential),
      .valid_o(write_f),
      .sOUT(sOUT)
  );

endmodule

