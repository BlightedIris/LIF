module weight_manager
#(  
    parameter  int HEAD_W       = 36,                                   //BRAM read head width
    //parameter  int HEAD_CNT     = 2,                                    //BRAM read head count
    parameter  int ENTRY_W      = 36,                                   //Synapse entry width, must be a multiple of HEAD_W
    //parameter  int RAM_CNT      = 2,                                    //Number of BRAM blocks used per neuron layer
    parameter  int NRN_CNT_I      = 1000,                                   //Number of neurons for the input layer (change to MAX_NRN_CNT for dynamic layer)
    parameter  int NRN_CNT_0      = 1000,                                 //Number of neurons for the output layer (change to MAX_NRN_CNT for dynamic layer)
    parameter  int MAX_SYN_CNT  = 4096,                                  //Maximum number of possible synapses. Must be 4096 for neuron packing protocol.
    //localparam int RD_PER_CYC   = (HEAD_W/ENTRY_W)*HEAD_CNT*RAM_CNT,    //Synapse entry reads performed per cycle
    localparam int NRN_CNT_W_I    = $clog2(NRN_CNT),                      //Width used to count through input neurons
    localparam int NRN_CNT_W_O    = $clog2(NRN_CNT),                      //Width used to count through output neurons
    localparam int SYN_CNT_W    = $clog2(MAX_SYN_CNT-1)                   //Width used to count through synapses
)(
    input  logic                clk,
    input  logic                rst,
    input  logic [ENTRY_W-1:0]  syn_data_in, //[RD_PER_CYC],
    input  logic [NRN_CNT-1:0]  spk_data_in,

    output logic [ENTRY_W-1:0]  syn_data_out //[RD_PER_CYC]
);

    //Ensure ENTRY_W is a multiple of HEAD_W
    if (HEAD_W % ENTRY_W != 0) begin : gen_check_mult $fatal(1, "Elaboration Error: HEAD_W (%0d) must be a multiple of ENTRY_W (%0d)", HEAD_W, ENTRY_W); end 

    //Ensures neuron packing protocol is adhered to (Static 12 bits for SYN_CNT_W). Deprecate once dynamic packing implemented.
    if (SYN_CNT_W != 12) begin : gen_check_prtcl $fatal(1, "Elaboration Error: SYN_CNT_W (%0d) must be 12", SYN_CNT_W); end 

    //Pre-spike mask weight data
    logic [ENTRY_W-1:0]     syn_data; //[RD_PER_CYC];  

    //Counters
    logic [NRN_CNT_W_O-1:0]   write_data_cnt, read_cnt, write_potential_cnt;  //Count neurons when writing and reading synapse data, and writing potentials 
    logic [NRN_CNT_W_O-1:0]   entry_cnt;                                        //Count synapses when inside a neuron
    logic [NRN_CNT_W_O-1:0]   entry_num;                                        //Stores the number of synapses in the current neuron
    logic                   write_data_done, read_done, write_potential_done;                 //Indicates to the FSM and always_ff when the count is complete

    //TODO: Remove hardcoded array size. Should be the number of synapses stored per entry
    logic [NRN_CNT_W_I-1:0]   spk_nrn_idx [0:1]; //Used to index the neuron associated with a spike

    typedef enum logic [1:0] {
        WR_DATA, //Writes synapse and neuron data to the BRAM
        RD_WEIGHT,  //Outputs the synapse and neuron data from the BRAM
        WR_POTENTIAL  //Writes potentials to the BRAM
    } state_t;

    state_t state, state_next; 

    //Control block
    always_ff @(posedge clk) begin
        state <= state_next;
        if (rst) begin
            state <= WR_DATA;
            syn_data_out            <= '0;
            write_data_cnt          <= '0;
            read_cnt                <= '0;
            write_potential_cnt     <= '0;
            entry_cnt               <= '0;
            entry_num               <= SYN_CNT_W'(MAX_SYN_CNT-1);
        end else begin
            if (state == WR_DATA) begin
                if (entry_cnt == entry_num) begin
                    write_data_cnt  <= write_data_done ? '0 : write_data_cnt + 1'b1;
                    entry_cnt       <= '0;
                end else begin
                    
                end
            end else if (state == RD_WEIGHT) begin
                if (entry_cnt == entry_num) begin
                    read_cnt <= read_done ? '0 : read_cnt + 1'b1;
                end else begin
                    entry_cnt       <= entry_cnt + 1'b1;
                    if (entry_cnt == '0) begin
                        entry_num       <= syn_data[ENTRY_W-1 -: SYN_CNT_W]; //Takes SYN_CNT_W bits (12) down from the most significant bit of the first neuron entry (synapse count and potential)
                        syn_data_out    <= syn_data;
                    end else if (entry_cnt <= 2) begin //For the next two entries (containing gate, threshold, bias, etc) pass it straight through to the neuron
                        syn_data_out <= syn_data;
                    end else begin
                        //TODO Use a for loop so we don't have to just hardcode the syn_data_out slicing (if we want more than two neurons packed per entry)
                        syn_data_out[35:18]     <= spk_data_in[spk_nrn_idx[1]]  ? syn_data[35:18] : '0; //Uses spk_data_in as a mask to zero the input if a spike associated with a weight has not fired
                        syn_data_out[17:0]      <= spk_data_in[spk_nrn_idx[0]]  ? syn_data[17:0]  : '0;
                    end
                end
            end else begin
                if (entry_cnt == entry_num) begin
                    write_potential_cnt <= write_potential_done ? '0 : write_potential_cnt + 1'b1;
                end else begin
                    entry_cnt <= entry_cnt + 1'b1;
                        //TODO BRAM inference and assignment
                end
            end
        end
    end

    //RAM Read
    always_ff @(posedge clk) syn_data <= ram[ram_raddr];

    //RAM Write
   //always_ff @(posedge clk) if (ram_write_en) ram[ram_write_addr] <= ram_write_data;
        


    //Each state reaches the next when the full number of neurons has been iterated through, for read or write. rst is used to reach WR_DATA at any point
    always_comb begin
        state_next = state; // Prevents state machine from inferring latch
        case (state)
            WR_DATA:        if (write_data_done)        state_next = RD_WEIGHT;
            RD_WEIGHT:      if (read_done)              state_next = WR_POTENTIAL; 
            WR_POTENTIAL:   if (write_potential_done)   state_next = RD_WEIGHT; 
            default: 
                state_next = WR_DATA;
        endcase
    end
    
    //TODO remove hardcoded index slicing
    assign spk_nrn_idx[1] = syn_data[27:18];
    assign spk_nrn_idx[0] = syn_data[9:0];


    assign write_data_done      = (write_data_cnt       == NRN_CNT_W'(NRN_CNT-1) && entry_cnt == entry_num);
    assign read_done            = (read_cnt             == NRN_CNT_W'(NRN_CNT-1) && entry_cnt == entry_num);
    assign write_potential_done = (write_potential_cnt  == NRN_CNT_W'(NRN_CNT-1) && entry_cnt == entry_num);



endmodule
