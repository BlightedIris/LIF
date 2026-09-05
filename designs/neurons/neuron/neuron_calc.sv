// TODO: We will have to change decay_proto at some point from
// handling BRAM data from taking in a stream to requesting data
// This is because the entry might not be the same size as the
// address - Python code for now hardcodes these to be in sync
// but shouldn't have to

module neuron_calc #(
    // globals
    parameter int PREV_LAYER_NEURON_COUNT,
    parameter int NEURON_COUNT,

    // memory
    parameter int ADDR_COUNT,
    parameter int ADDR_WIDTH,
    // Untyped rather than `string`; see bram.sv.
    parameter     INIT_DATA = "",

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
    // fifo_ptr counts in WRITE_FIFO_DEPTH-bit pointers, so it holds
    // 2**WRITE_FIFO_DEPTH records before wrapping. Every array indexed by one
    // of its pointers has to be that big or the pointer runs off the end of
    // it once a core has more neurons than the array has slots.
    parameter int WRITE_FIFO_DEPTH
) (
    input logic                               clk,
    rst,
    input logic [PREV_LAYER_NEURON_COUNT-1:0] sINs,

    output logic [NEURON_COUNT-1:0] sOUTs,
    output logic                    ready
);

    // Derived widths. These live here rather than in the parameter list above
    // because Quartus' Verilog front end rejects `localparam` inside an ANSI
    // parameter port list - that is a SystemVerilog-2009 feature and Quartus
    // stops at 2005.
    localparam int NeuronCountDepth = $clog2(NEURON_COUNT) + 1;
    localparam int AddrCountDepht = $clog2(ADDR_COUNT);
    localparam int WriteFifoSlots = 1 << WRITE_FIFO_DEPTH;

    // entry_value is read out of `ram` at ADDR_WIDTH and fed straight into
    // decay_proto's ENTRY_DEPTH-wide entry input, so the two must agree.
    initial begin
        assert (ADDR_WIDTH == ENTRY_DEPTH)
        else $fatal(1, "neuron_calc: ADDR_WIDTH (%0d) must equal ENTRY_DEPTH (%0d)", ADDR_WIDTH, ENTRY_DEPTH);
    end

    // neuron bookkeeping: ready once every neuron's result has been captured
    // AND its write-back has committed, so a consumer seeing ready can trust
    // that the stored state in the bram is up to date.
    logic [NeuronCountDepth-1:0] neuron_ptr;
    assign ready = (neuron_ptr == NEURON_COUNT) && !wb_pending;

    // ------------------------------ fetch stage ------------------------------
    // The bram output lags the address by one cycle, so entry_valid tracks
    // whether entry_value currently holds a word decay_proto hasn't consumed
    // yet. A word fetched right before decay_proto raises done is simply held
    // (the bram output only changes on a read) until streaming resumes.
    //
    // fetch_addr is one bit wider than the address so it can reach ADDR_COUNT
    // when ADDR_COUNT is a power of two.
    logic [  AddrCountDepht:0] fetch_addr;
    logic [AddrCountDepht-1:0] entry_addr;  // address of the word in entry_value
    logic [AddrCountDepht-1:0] consumed_addr;  // address of the last consumed word
    logic [    ADDR_WIDTH-1:0] entry_value;
    logic                      entry_valid;

    logic                      decay_if_done;
    logic                      store;
    logic                      full_ctxt;
    logic                      empty_ctxt;
    logic                      wb_pending;

    // decay_proto consumes one word per cycle whenever it is fed and not done
    logic                      consume;
    assign consume = entry_valid && !decay_if_done;

    // fetch when there are words left, the bram isn't writing back, and the
    // output buffer is free or being consumed this very cycle
    logic can_fetch;
    assign can_fetch = (fetch_addr != ADDR_COUNT) && !wb_pending && (!entry_valid || consume);

    always_ff @(posedge clk) begin
        if (rst) begin
            fetch_addr    <= '0;
            entry_addr    <= '0;
            consumed_addr <= '0;
            entry_valid   <= '0;
        end
        else begin
            if (can_fetch) begin
                entry_addr  <= fetch_addr[AddrCountDepht-1:0];
                fetch_addr  <= fetch_addr + 1;
                entry_valid <= 1;
            end
            else if (consume) begin
                entry_valid <= 0;
            end
            if (consume) begin
                consumed_addr <= entry_addr;
            end
        end
    end

    // ------------------------------ memory ------------------------------
    // ready/invalid_addr are left unconnected: the fetch stage sequences the
    // reads itself and neuron_calc has no error channel to report a bad
    // address on.
    logic [AddrCountDepht-1:0] write_f_address;
    logic [    ADDR_WIDTH-1:0] new_value;

    bram #(
        .ADDR_COUNT(ADDR_COUNT),
        .ADDR_WIDTH(ADDR_WIDTH),
        .INIT_DATA (INIT_DATA)
    ) neuron_state (
        .clk        (clk),
        .rst        (rst),
        .en         (can_fetch || wb_pending),
        .read       (can_fetch),
        .write      (wb_pending),
        .write_value(new_value),
        .address    (wb_pending ? write_f_address : fetch_addr[AddrCountDepht-1:0]),

        .ready       (),
        .invalid_addr(),
        .entry       (entry_value)
    );

    // --------------------- record address fifo (write-back) ---------------------
    // store pulses one cycle after decay_proto consumed a record's first word,
    // so consumed_addr is that word's address and connection_count is decoded.
    logic [  WriteFifoSlots-1:0][  AddrCountDepht-1:0] write_fifo_address;
    logic [  WriteFifoSlots-1:0][CONNECTION_DEPTH-1:0] write_fifo_conn;
    logic [WRITE_FIFO_DEPTH-1:0]                       read_ptr;
    logic [WRITE_FIFO_DEPTH-1:0]                       write_ptr;
    logic                                              full;
    logic                                              empty;
    logic                                              capture;
    logic [CONNECTION_DEPTH-1:0]                       proto_connection_count;

    // decay_proto holds store high from the cycle after word 0 until word 1 is
    // consumed, which is more than one cycle whenever the fetch stalls. Edge
    // detect it so each record is pushed exactly once.
    logic                                              store_d;
    logic                                              push_record;
    assign push_record = store && !store_d;

    fifo_ptr #(
        .DEPTH(WRITE_FIFO_DEPTH)
    ) neuron_state_ptr (
        .clk (clk),
        .rst (rst),
        .push(push_record),
        .pop (capture),

        .write_ptr(write_ptr),
        .read_ptr (read_ptr),
        .full     (full),
        .empty    (empty)
    );

    always_ff @(posedge clk) begin
        if (rst) begin
            store_d <= '0;
        end
        else begin
            store_d <= store;
        end
        if (push_record && !full) begin
            write_fifo_address[write_ptr] <= consumed_addr;
            write_fifo_conn[write_ptr]    <= proto_connection_count;
        end
    end

    // ------------------------ decoded record context fifo ------------------------
    logic [       POTENTIAL_DEPTH - 1 : 0]                                 ctxt_potential;
    logic [          WriteFifoSlots-1 : 0][       POTENTIAL_DEPTH - 1 : 0] potential_store;
    logic [            GATE_DEPTH - 1 : 0]                                 ctxt_gate;
    logic [          WriteFifoSlots-1 : 0][            GATE_DEPTH - 1 : 0] gate_store;
    logic [           DECAY_DEPTH - 1 : 0]                                 ctxt_decay;
    logic [          WriteFifoSlots-1 : 0][           DECAY_DEPTH - 1 : 0] decay_store;
    logic [REFRACTORY_POWER_DEPTH - 1 : 0]                                 ctxt_refractory_power;
    logic [          WriteFifoSlots-1 : 0][REFRACTORY_POWER_DEPTH - 1 : 0] refractory_power_store;
    logic [            BIAS_DEPTH - 1 : 0]                                 ctxt_bias;
    logic [          WriteFifoSlots-1 : 0][              BIAS_DEPTH-1 : 0] bias_store;
    logic [       THRESHOLD_DEPTH - 1 : 0]                                 ctxt_threshold;
    logic [          WriteFifoSlots-1 : 0][       THRESHOLD_DEPTH - 1 : 0] threshold_store;
    logic [       POTENTIAL_DEPTH - 1 : 0]                                 ctxt_weight_sum;
    logic [          WriteFifoSlots-1 : 0][       POTENTIAL_DEPTH - 1 : 0] weight_sum_store;
    logic [          WRITE_FIFO_DEPTH-1:0]                                 read_ptr_ctxt;
    logic [          WRITE_FIFO_DEPTH-1:0]                                 write_ptr_ctxt;
    logic                                                                  ctxt_data_valid;
    logic                                                                  calc_valid;

    // dispatch a pending record into decay_calc once the previous one retired;
    // en (ctxt_data_valid) is a one-shot so the calc integrates exactly once
    logic                                                                  dispatch;
    assign dispatch = !empty_ctxt && !ctxt_data_valid && !calc_valid;

    fifo_ptr #(
        .DEPTH(WRITE_FIFO_DEPTH)
    ) ctxt_fifo_ptr (
        .clk (clk),
        .rst (rst),
        .push(decay_if_done),
        .pop (dispatch),

        .write_ptr(write_ptr_ctxt),
        .read_ptr (read_ptr_ctxt),
        .full     (full_ctxt),
        .empty    (empty_ctxt)
    );

    logic [       POTENTIAL_DEPTH-1:0] weight_sum;
    logic [       POTENTIAL_DEPTH-1:0] membrane_potential;
    logic [            GATE_DEPTH-1:0] gate;
    logic [           DECAY_DEPTH-1:0] decay;
    logic [REFRACTORY_POWER_DEPTH-1:0] refractory_power;
    logic [            BIAS_DEPTH-1:0] bias;
    logic [       THRESHOLD_DEPTH-1:0] threshold;

    always_ff @(posedge clk) begin
        if (rst) begin
            ctxt_data_valid <= '0;
        end
        else begin
            if (decay_if_done && !full_ctxt) begin
                potential_store[write_ptr_ctxt]        <= ctxt_potential;
                decay_store[write_ptr_ctxt]            <= ctxt_decay;
                gate_store[write_ptr_ctxt]             <= ctxt_gate;
                threshold_store[write_ptr_ctxt]        <= ctxt_threshold;
                weight_sum_store[write_ptr_ctxt]       <= ctxt_weight_sum;
                refractory_power_store[write_ptr_ctxt] <= ctxt_refractory_power;
                bias_store[write_ptr_ctxt]             <= ctxt_bias;
            end
            if (dispatch) begin
                membrane_potential <= potential_store[read_ptr_ctxt];
                decay              <= decay_store[read_ptr_ctxt];
                threshold          <= threshold_store[read_ptr_ctxt];
                weight_sum         <= weight_sum_store[read_ptr_ctxt];
                refractory_power   <= refractory_power_store[read_ptr_ctxt];
                gate               <= gate_store[read_ptr_ctxt];
                bias               <= bias_store[read_ptr_ctxt];
                ctxt_data_valid    <= 1;
            end
            else begin
                ctxt_data_valid <= 0;
            end
        end
    end

    // ------------------------------ write-back ------------------------------
    // Two stages: capture the calc result (address, packed word, spike) while
    // valid_o is up, then spend the next cycle writing it into the bram. The
    // written word keeps the record layout: { potential, connection_count }.
    logic [POTENTIAL_DEPTH-1:0] final_potential;
    logic                       sOUT;

    assign capture = calc_valid && !empty && !wb_pending;

    always_ff @(posedge clk) begin
        if (rst) begin
            sOUTs           <= '0;
            neuron_ptr      <= '0;
            wb_pending      <= '0;
            write_f_address <= '0;
            new_value       <= '0;
        end
        else if (capture) begin
            write_f_address   <= write_fifo_address[read_ptr];
            new_value         <= {final_potential, write_fifo_conn[read_ptr]};
            sOUTs[neuron_ptr] <= sOUT;
            neuron_ptr        <= neuron_ptr + 1;
            wb_pending        <= 1;
        end
        else begin
            wb_pending <= 0;
        end
    end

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
        .clk               (clk),
        .start             (consume),
        .ack               (decay_if_done && !full_ctxt),
        .rst               (rst),
        .sINs              (sINs),
        .entry             (entry_value),
        .membrane_potential(ctxt_potential),
        .weight_sum        (ctxt_weight_sum),
        .connection_count  (proto_connection_count),
        .gate              (ctxt_gate),
        .decay             (ctxt_decay),
        .refractory_power  (ctxt_refractory_power),
        .bias              (ctxt_bias),
        .threshold         (ctxt_threshold),
        .done              (decay_if_done),
        .store             (store)
    );

    decay_calc #(
        .THRESHOLD_DEPTH(THRESHOLD_DEPTH),
        .GATE_DEPTH(GATE_DEPTH),
        .DECAY_DEPTH(DECAY_DEPTH),
        .REFRACTORY_POWER_DEPTH(REFRACTORY_POWER_DEPTH),
        .POTENTIAL_DEPTH(POTENTIAL_DEPTH),
        .BIAS_DEPTH(BIAS_DEPTH)
    ) decay_calc (
        .clk             (clk),
        .rst             (rst),
        .en              (ctxt_data_valid),
        .weight_in       (weight_sum),
        .potential_in    (membrane_potential),
        .bias            (bias),
        .threshold       (threshold),
        .gate            (gate),
        .decay           (decay),
        .refractory_power(refractory_power),

        .final_potential(final_potential),
        .valid_o        (calc_valid),
        .sOUT           (sOUT)
    );

endmodule
