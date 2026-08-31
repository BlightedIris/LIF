// Feeds the network's image refresh port from a JTAG virtual instrument.
//
// The board only has its USB-Blaster, so this is how an image gets in: the
// host shifts words down the same cable it programs the FPGA with, into
// Altera's sld_virtual_jtag primitive, and this module turns that into the
// plain valid/ready word stream designs/io/image_loader.sv expects.
//
// The primitive itself is instantiated in the generated top level, not here,
// so this module stays ordinary RTL that a simulator can elaborate. Everything
// on the tck side is presented as normal ports.
//
// Register map, selected by the virtual IR:
//   IR_DATA    one image word; each update-DR delivers it
//   IR_CONTROL {run, load_start} in the low two bits, each a one shot
//   IR_STATUS  read only, {sOUTs, done, image_valid}
//
// Every register is shifted as ShiftWidth bits, whatever it actually uses, so
// a value always lands in the low bits of the shift register no matter which
// one is selected. The host pads accordingly - see host/transport.py.
//
// Clock domains: tck is the JTAG clock, asynchronous to clk and far slower.
// Words cross with a toggle handshake - the shifted value is stable long
// before the toggle is seen on the other side, because the host cannot shift
// a new word without another full pass through update-DR.
module jtag_image_source #(
    parameter int ADDR_WIDTH,
    parameter int STATUS_WIDTH,

    localparam int ShiftWidth = (ADDR_WIDTH > STATUS_WIDTH) ? ADDR_WIDTH : STATUS_WIDTH
) (
    // ------------------------- JTAG side (tck) -------------------------
    input  logic       tck,
    input  logic       tdi,
    output logic       tdo,
    input  logic [1:0] ir_in,
    input  logic       virtual_state_cdr,
    input  logic       virtual_state_sdr,
    input  logic       virtual_state_udr,

    // ------------------------- design side (clk) -------------------------
    input logic clk,
    input logic rst,

    output logic                  load_start,
    output logic                  load_valid,
    output logic [ADDR_WIDTH-1:0] load_data,
    output logic                  run,

    input logic [STATUS_WIDTH-1:0] status
);

    localparam logic [1:0] IrData = 2'd1;
    localparam logic [1:0] IrControl = 2'd2;
    localparam logic [1:0] IrStatus = 2'd3;

    // ------------------------------ tck domain ------------------------------
    logic [  ShiftWidth-1:0] shift_reg;
    logic [  ADDR_WIDTH-1:0] word_tck;
    logic                    word_toggle;
    logic                    start_toggle;
    logic                    run_toggle;

    // Status is sampled into the tck domain before capture. It only moves
    // between timesteps, so two flops are enough to make it safe to read.
    logic [STATUS_WIDTH-1:0] status_meta;
    logic [STATUS_WIDTH-1:0] status_tck;

    assign tdo = shift_reg[0];

    always_ff @(posedge tck) begin
        status_meta <= status;
        status_tck  <= status_meta;

        if (virtual_state_cdr) begin
            // Capture-DR: preload whatever this register reads back as.
            shift_reg <= '0;
            if (ir_in == IrStatus) begin
                shift_reg[STATUS_WIDTH-1:0] <= status_tck;
            end
        end
        else if (virtual_state_sdr) begin
            // Shift-DR: least significant bit first, which is what the host's
            // device_virtual_dr_shift sends.
            shift_reg <= {tdi, shift_reg[ShiftWidth-1:1]};
        end
        else if (virtual_state_udr) begin
            case (ir_in)
                IrData: begin
                    word_tck    <= shift_reg[ADDR_WIDTH-1:0];
                    word_toggle <= ~word_toggle;
                end
                IrControl: begin
                    if (shift_reg[0]) start_toggle <= ~start_toggle;
                    if (shift_reg[1]) run_toggle <= ~run_toggle;
                end
                default: ;
            endcase
        end
    end

    // ------------------------------ clk domain ------------------------------
    // Each toggle becomes a single cycle pulse. word_tck is not synchronised
    // itself: it settled several tck edges before its toggle arrives, and the
    // toggle takes two more clk edges on top of that.
    logic [2:0] word_sync;
    logic [2:0] start_sync;
    logic [2:0] run_sync;

    always_ff @(posedge clk) begin
        if (rst) begin
            // Start the synchronisers at whatever the toggles currently are, not at
            // zero. Clearing them would leave a difference against a toggle that had
            // already flipped, and the first cycle out of reset would see an edge
            // that never happened - a phantom word, or worse a phantom start.
            word_sync  <= {3{word_toggle}};
            start_sync <= {3{start_toggle}};
            run_sync   <= {3{run_toggle}};
            load_valid <= '0;
            load_start <= '0;
            run        <= '0;
            load_data  <= '0;
        end
        else begin
            word_sync  <= {word_sync[1:0], word_toggle};
            start_sync <= {start_sync[1:0], start_toggle};
            run_sync   <= {run_sync[1:0], run_toggle};

            load_valid <= word_sync[2] ^ word_sync[1];
            load_start <= start_sync[2] ^ start_sync[1];
            run        <= run_sync[2] ^ run_sync[1];

            if (word_sync[2] ^ word_sync[1]) begin
                load_data <= word_tck;
            end
        end
    end

endmodule
