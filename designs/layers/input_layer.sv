// The input layer turns an image into spike trains.
//
// It follows the same shape as a hidden layer - a memory feeding a set of
// parallel cores - but the work is much smaller: there is no weight matrix, no
// protocol decode and no per-neuron configuration record, because an input
// neuron only integrates its own pixel until it crosses THRESHOLD.
//
// One pixel buffer feeds every core. Address i holds the i-th pixel of every
// core side by side (see designs/io/picture_sorter.py), so a single bram read
// keeps all CORE_COUNT cores fed and the whole layer advances one neuron per
// core per cycle:
//
//   pixel_word = | core N-1 | ... | core 1 | core 0 | packing bits |
//
// Sequencing is a two stage pipeline, because both the pixel buffer and the
// cores' membrane memories read on a clock edge:
//   stage 0  present index idx    -> pixel word and membrane state are fetched
//   stage 1  present index idx_d  -> accumulate, spike, write state back
//
// After reset the layer walks every index once with `clear` asserted to zero
// the membrane memories, then parks in idle with `done` high.
module input_layer #(
    parameter int NEURON_COUNT,
    parameter int CORE_COUNT,
    parameter int DATA_DEPTH,
    parameter int POTENTIAL_DEPTH,
    parameter int ADDR_WIDTH,
    // The brightest pixel the format can carry, so a fully bright pixel fires
    // every timestep.
    parameter int THRESHOLD = (1 << DATA_DEPTH) - 1,
    parameter string INIT_DATA = "",

    localparam int NeuronsPerCore = NEURON_COUNT / CORE_COUNT,
    localparam int PackingBits = ADDR_WIDTH - CORE_COUNT * DATA_DEPTH,
    localparam int IndexDepth = (NeuronsPerCore <= 1) ? 1 : $clog2(NeuronsPerCore)
) (
    input logic clk,
    input logic rst,
    input logic start,

    // image refresh interface, driven by whatever transport the host uses
    input logic load_start,
    input logic load_valid,
    input logic [ADDR_WIDTH-1:0] load_data,
    output logic load_ready,
    output logic image_valid,

    output logic [NEURON_COUNT-1:0] sOUTs,
    output logic done
);

  initial begin
    assert (NEURON_COUNT % CORE_COUNT == 0)
    else
      $fatal(1, "input_layer: CORE_COUNT (%0d) must divide NEURON_COUNT (%0d)",
             CORE_COUNT, NEURON_COUNT);
    assert (CORE_COUNT * DATA_DEPTH <= ADDR_WIDTH)
    else
      $fatal(1, "input_layer: %0d cores x %0d bits do not fit in a %0d bit address",
             CORE_COUNT, DATA_DEPTH, ADDR_WIDTH);
  end

  localparam logic [1:0] StClear = 2'd0;
  localparam logic [1:0] StIdle = 2'd1;
  localparam logic [1:0] StRun = 2'd2;

  // Sized so they can hold NeuronsPerCore itself, which needs one bit more
  // than an index does.
  localparam logic [IndexDepth:0] NeuronLimit = NeuronsPerCore;
  localparam logic [IndexDepth:0] LastIndex = NeuronsPerCore - 1;

  logic [1:0] state;
  // One bit wider than an index so it can reach NeuronsPerCore and stop.
  logic [IndexDepth:0] idx;
  logic [IndexDepth-1:0] idx_d;
  logic stage1_valid;

  logic clearing;
  logic fetching;
  logic accept_start;
  logic loader_busy;

  assign clearing = (state == StClear);
  assign fetching = (state == StRun) && (idx != NeuronLimit);
  assign done = (state == StIdle);
  assign accept_start = done && start && image_valid && !loader_busy;

  // ------------------------------ sequencer ------------------------------
  always_ff @(posedge clk) begin
    if (rst) begin
      state        <= StClear;
      idx          <= '0;
      idx_d        <= '0;
      stage1_valid <= '0;
    end else begin
      idx_d        <= idx[IndexDepth-1:0];
      stage1_valid <= fetching;

      case (state)
        StClear: begin
          // No pipeline needed: clearing only uses the write port.
          if (idx == LastIndex) begin
            idx   <= '0;
            state <= StIdle;
          end else begin
            idx <= idx + 1;
          end
        end

        StIdle: begin
          idx <= '0;
          if (accept_start) begin
            state <= StRun;
          end
        end

        StRun: begin
          if (fetching) begin
            idx <= idx + 1;
          end else if (!stage1_valid) begin
            // Both stages drained, the timestep is complete.
            state <= StIdle;
          end
        end

        default: state <= StIdle;
      endcase
    end
  end

  // ------------------------------ pixel buffer ------------------------------
  logic ld_wr_en;
  logic [IndexDepth-1:0] ld_wr_addr;
  logic [ADDR_WIDTH-1:0] ld_wr_data;
  logic [ADDR_WIDTH-1:0] pixel_word;

  image_loader #(
      .ADDR_COUNT(NeuronsPerCore),
      .ADDR_WIDTH(ADDR_WIDTH)
  ) loader (
      .clk(clk),
      .rst(rst),
      .load_start(load_start),
      .in_valid(load_valid),
      .in_data(load_data),
      .in_ready(load_ready),
      .busy(loader_busy),
      .image_valid(image_valid),
      .wr_en(ld_wr_en),
      .wr_addr(ld_wr_addr),
      .wr_data(ld_wr_data)
  );

  bram #(
      .ADDR_COUNT(NeuronsPerCore),
      .ADDR_WIDTH(ADDR_WIDTH),
      .INIT_DATA (INIT_DATA)
  ) pixel_buffer (
      .clk(clk),
      .rst(rst),
      .en(ld_wr_en || fetching),
      .read(fetching),
      .write(ld_wr_en),
      .write_value(ld_wr_data),
      .address(ld_wr_en ? ld_wr_addr : idx[IndexDepth-1:0]),

      .ready(),
      .invalid_addr(),
      .entry(pixel_word)
  );

  // ------------------------------ cores ------------------------------
  logic [CORE_COUNT-1:0] core_sOUT;
  logic [IndexDepth-1:0] core_wr_index;
  logic core_update;

  // Clearing walks idx directly; running writes back the delayed index.
  assign core_wr_index = clearing ? idx[IndexDepth-1:0] : idx_d;
  assign core_update = (state == StRun) && stage1_valid;

  generate
    for (genvar c = 0; c < CORE_COUNT; c++) begin : g_cores
      input_neuron_calc #(
          .NEURON_COUNT(NeuronsPerCore),
          .DATA_DEPTH(DATA_DEPTH),
          .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
          .THRESHOLD(THRESHOLD)
      ) core (
          .clk(clk),
          .rd_index(idx[IndexDepth-1:0]),
          .wr_index(core_wr_index),
          .update(core_update),
          .clear(clearing),
          .pixel(pixel_word[PackingBits+c*DATA_DEPTH+:DATA_DEPTH]),
          .sOUT(core_sOUT[c])
      );
    end
  endgenerate

  // ------------------------------ spike outputs ------------------------------
  // Core c owns neurons [c * NeuronsPerCore, (c + 1) * NeuronsPerCore), which
  // is the same mapping picture_sorter.py packs the image for.
  always_ff @(posedge clk) begin
    if (rst) begin
      sOUTs <= '0;
    end else if (accept_start) begin
      // Clear up front so a partially finished pass can never be mistaken for
      // a result; every neuron is written again before done rises.
      sOUTs <= '0;
    end else if (core_update) begin
      for (int c = 0; c < CORE_COUNT; c++) begin
        sOUTs[c*NeuronsPerCore+idx_d] <= core_sOUT[c];
      end
    end
  end

endmodule
