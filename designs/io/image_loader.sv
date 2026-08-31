// Refreshes the input layer's pixel buffer from a host program.
//
// Deliberately transport agnostic: it consumes a plain valid/ready stream of
// already packed bram words and writes them sequentially into the buffer.
// Whatever carries the bytes in (USB, UART, JTAG) only has to present one
// ADDR_WIDTH word at a time, so the transport can be swapped without touching
// the layer. designs/io/picture_sorter.py produces exactly this word order.
//
// Protocol:
//   pulse load_start                 -> busy rises, write pointer clears,
//                                       image_valid drops
//   drive in_valid/in_data while     -> each accepted word lands at the next
//   in_ready is high                    address
//   after ADDR_COUNT words           -> busy falls, image_valid rises
//
// image_valid stays high until the next load_start, so the layer can tell the
// difference between "no image yet" and "image ready to run".
module image_loader #(
    parameter int ADDR_COUNT,
    parameter int ADDR_WIDTH,

    localparam int AddrDepth = $clog2(ADDR_COUNT)
) (
    input logic clk,
    input logic rst,

    input logic load_start,
    input logic in_valid,
    input logic [ADDR_WIDTH-1:0] in_data,

    output logic in_ready,
    output logic busy,
    output logic image_valid,

    // pixel buffer write port
    output logic wr_en,
    output logic [AddrDepth-1:0] wr_addr,
    output logic [ADDR_WIDTH-1:0] wr_data
);

  // One bit wider than the address so the pointer can reach ADDR_COUNT when
  // ADDR_COUNT is a power of two.
  logic [AddrDepth:0] write_ptr;
  logic accept;

  assign in_ready = busy;
  assign accept   = busy && in_valid;

  assign wr_en    = accept;
  assign wr_addr  = write_ptr[AddrDepth-1:0];
  assign wr_data  = in_data;

  always_ff @(posedge clk) begin
    if (rst) begin
      busy        <= '0;
      write_ptr   <= '0;
      image_valid <= '0;
    end else if (load_start) begin
      // A restart mid-transfer is honoured: the host gets to abandon a partial
      // image and begin again from address zero.
      busy        <= '1;
      write_ptr   <= '0;
      image_valid <= '0;
    end else if (accept) begin
      write_ptr <= write_ptr + 1;
      if (write_ptr == AddrDepth'(ADDR_COUNT - 1)) begin
        busy        <= '0;
        image_valid <= '1;
      end
    end
  end

endmodule
