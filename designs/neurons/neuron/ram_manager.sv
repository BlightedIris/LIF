//TODO: Include an output_valid output flag so the downstream doesn't have to hardcode this block's latency
//TODO: Include an input_ready to confirm that the connections have finished being rewritten to RAM after a read pass
//TODO: Write module spec

module ram_manager #(
    parameter int ADDR_INDEXES,
    parameter string HEX_FILE,
    parameter int HEAD_W,
    parameter int ADDRESS_W,
    parameter int NRN_CNT_I = 1000,
    parameter int NRN_CNT_O = 1000,
    localparam int ADDR_INDEXES_W = $clog2(ADDR_INDEXES),
    localparam int NRN_CNT_W_I = $clog2(NRN_CNT_I),
    localparam int NRN_CNT_W_O = $clog2(NRN_CNT_O),
    localparam int HQ_LOG2 = 2
) (
    input logic clk,
    input logic rst,

    input  logic                 potential_wr_valid,
    input  logic [ADDRESS_W-1:0] hdr_wr_data,
    output logic                 valid_o,
    output logic [ADDRESS_W-1:0] entry_data_out
);

  //Ensure HEAD_W is a multiple of ADDRESS_W
  if (HEAD_W % ADDRESS_W != 0) begin : gen_check_mult
    $fatal(
        1,
        "Elaboration Error: HEAD_W (%0d) must be a multiple of ADDRESS_W (%0d)",
        HEAD_W,
        ADDRESS_W
    );
  end

  //Layer weight RAM - initialised from the packer's hex, header words written back by compute
  (* ram_style = "block" *)
  logic [ADDRESS_W-1:0] ram[ADDR_INDEXES];
  initial if (HEX_FILE != "") $readmemh(HEX_FILE, ram);

  logic [ADDRESS_W-1:0] entry_data;
  logic [NRN_CNT_W_O-1:0] nrn_cnt;
  logic [ENTRY_CNT_W-1:0] entry_cnt;  //Count entries when inside a neuron
  logic [ENTRY_CNT_W-1:0]     entry_num;          //Index of the final entry in the current neuron (packer stores total entries - 1)

  //RAM addressing
  logic [ADDR_INDEXES_W-1:0] ram_read_addr;  //Read address used for addressing the RAM
  logic [ADDR_INDEXES_W-1:0] ram_read_addr_r;  //Address of the word currently held on entry_data

  logic [NRN_CNT_W_I-1:0] spk_nrn_idx[0:1];  //Used to index the neuron associated with a spike

  //Stream state
  logic read_active;  //Signals when a read is active
  logic read_valid;  //Signals entry_data holds a live word
  logic read_done;  //Indicates to the always_ff when the count is complete
  logic header_beat;  //Flag to indicate the word on entry_data is a neuron header
  logic last_entry;  //Flag to indicate final entry in a neuron
  logic last_nrn;  //Flag to indicate final neuron in a layer

  //Header address queue - captures each header's address as it streams past, popped by compute's write-back
  logic [ADDR_INDEXES_W-1:0] header_addr_queue[2**HQ_LOG2];
  logic [HQ_LOG2:0] hq_write_pt, hq_read_pt;
  logic header_queue_empty;

  //Control block
  always_ff @(posedge clk) begin
    if (rst) begin
      entry_data_out <= '0;
      nrn_cnt <= '0;
      entry_cnt <= '0;
      read_active <= '0;
      read_valid <= '0;
      entry_num       <= ENTRY_CNT_W'(MAX_SYN_CNT-1); //Not used after the first header beat latches the real value
    end else begin
      if (start_read && header_queue_empty) read_active <= 1'b1;
      else if (read_done) read_active <= 1'b0;

      read_valid <= read_active && !read_done;  //!read_done discards the one-word prefetch overrun
      ram_read_addr_r <= ram_read_addr; //Delays address by one cycle as address read on cycle n produces data on cycle n+1. This register synchronises the addresss to the same cycle as the

      if (read_valid) begin
        entry_cnt <= last_entry ? '0 : entry_cnt + 1'b1;
        if (last_entry) nrn_cnt <= read_done ? '0 : nrn_cnt + 1'b1;

        if (header_beat) begin
          entry_num      <= entry_data[ADDRESS_W-1-:ENTRY_CNT_W];
          entry_data_out <= entry_data;
        end else if (entry_cnt <= 2) begin //For the next two entries (containing gate, threshold, bias, etc) pass it straight through to the neuron
          entry_data_out <= entry_data;
        end else begin
          entry_data_out[27:18] <= entry_data[27:18];  //Unaffected connection reassignment
          entry_data_out[9:0] <= entry_data[9:0];  //Unaffected connection reassignment
          entry_data_out[35-:8] <= spk_data_in[spk_nrn_idx[1]] ? entry_data[35-:8] : '0; //Uses spk_data_in as a mask to zero the input if a spike associated with a weight has not fired
          entry_data_out[17-:8] <= spk_data_in[spk_nrn_idx[0]] ? entry_data[17-:8] : '0;
        end
      end
    end
  end

  //Read address generator
  always_ff @(posedge clk) begin
    if (rst || read_done) ram_read_addr <= '0;
    else if (read_active) ram_read_addr <= ram_read_addr + 1'b1;
  end

  //Header address queue
  always_ff @(posedge clk) begin
    if (rst) begin
      hq_write_pt <= '0;
      hq_read_pt  <= '0;
    end else begin
      if (header_beat) begin
        header_addr_queue[hq_write_pt[HQ_LOG2-1:0]] <= ram_read_addr_r;
        hq_write_pt <= hq_write_pt + 1'b1;
      end
      if (potential_wr_valid) hq_read_pt <= hq_read_pt + 1'b1;
    end
  end

  //RAM Read
  always_ff @(posedge clk) entry_data <= ram[ram_read_addr];

  //RAM Write
  always_ff @(posedge clk)
    if (potential_wr_valid)
      ram[header_addr_queue[hq_read_pt[HQ_LOG2-1:0]]] <= hdr_wr_data;

  assign spk_nrn_idx[1]     = entry_data[27:18];
  assign spk_nrn_idx[0]     = entry_data[9:0];

  assign header_beat        = read_valid && (entry_cnt == '0);
  assign last_entry         = read_valid && (entry_cnt == entry_num);
  assign last_nrn           = (nrn_cnt == NRN_CNT_W_O'(NRN_CNT_O - 1));
  assign read_done          = last_entry && last_nrn;

  assign header_queue_empty = (hq_write_pt == hq_read_pt);

endmodule
