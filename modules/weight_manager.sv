module weight_manager
#(  
    parameter  int HEAD_W       = 36,                                   //BRAM read head width
    parameter  int HEAD_CNT     = 2,                                    //BRAM read head count
    parameter  int ENTRY_W      = 36,                                   //Synapse entry width, must be a multiple of HEAD_W
    parameter  int RAM_CNT      = 2,                                    //Number of BRAM blocks used per neuron layer
    parameter  int NRN_CNT      = 1000,                                 //Number of neurons for the layer (change to MAX_NRN_CNT for dynamic layer)
    parameter  int MAX_SYN_CNT  = 100,                                  //Maximum number of possible synapses
    localparam int RD_PER_CYC   = (HEAD_W/ENTRY_W)*HEAD_CNT*RAM_CNT,    //Synapse entry reads performed per cycle
    localparam int NRN_CNT_W    = $clog2(NRN_CNT),                      //Width used to count through neurons
    localparam int SYN_CNT_W    = $clog2(MAX_SYN_CNT)                   //Width used to count through synapses
)(
    input  logic                        clk,
    input  logic                        rst,
    input  logic [ENTRY_W-1:0]          weight_data_in [RD_PER_CYC],
    input  logic [NRN_CNT-1:0]          spk_data_in,

    output logic [ENTRY_W:0]              weight_data_out [RD_PER_CYC]
);

    //Ensure HEAD_W is a multiple of ENTRY_W
    if (HEAD_W % ENTRY_W != 0) begin : gen_check_mult $fatal(1, "Elaboration Error: HEAD_W (%0d) must be a multiple of ENTRY_W (%0d)", HEAD_W, ENTRY_W); end 

    //Pre-spike mask weight data
    logic [ENTRY_W-1:0]       syn_data [RD_PER_CYC];  

    //Counters
    logic [NRN_CNT_W-1:0]   write_data_cnt, read_cnt, write_potential_cnt;  //Count neurons when writing and reading synapse data, and writing potentials 
    logic [SYN_CNT_W-1:0]   syn_cnt;                                        //Count synapses when inside a neuron
    logic [SYN_CNT_W-1:0]   syn_num;                                        //Stores the number of synapses in the current neuron
    logic write_data_done, read_done, write_potential_done;                 //Indicates to the FSM and always_ff when the count is complete

    typedef enum logic [1:0] {
        WRT_DT, //Writes synapse and neuron data to the BRAM
        RD_WT,  //Outputs the synapse and neuron data from the BRAM
        WRT_PT  //Writes potentials to the BRAM
    } state_t;

    state_t state, state_next; 

    //rst - seperate to allow BRAM inference
    always_ff @(posedge clk) begin
        if (rst) begin
            syn_data                <= '0;
            weight_data_out         <= '0;
            write_data_cnt          <= '0;
            read_cnt                <= '0;
            write_potential_cnt     <= '0;
            syn_cnt                 <= '0;
        end
    end

    //RAM IO
    always_ff @(posedge clk) begin
        //No reset - prevents inferring BRAM and BRAM can't be reset
        state <= state_next;

        if (state == WRT_DT) begin
            if (syn_cnt == syn_num) begin
                write_data_cnt <= write_data_done ? '0 : write_data_cnt + 1'b1;
            end else begin
                    //TODO BRAM inference and assignment
            end
        
        end else if (state == RD_WT) begin
            if (syn_cnt == syn_num) begin
                read_cnt <= read_done ? '0 : read_cnt + 1'b1;
            end else begin
                    //TODO BRAM inference and assignment
            end

        end else begin
            if (syn_cnt == syn_num) begin
                write_potential_cnt <= write_potential_done ? '0 : write_potential_cnt + 1'b1;
            end else begin
                    //TODO BRAM inference and assignment
            end

        end
    end
        
    //Each state reaches the next when the full number of neurons has been iterated through, for read or write. rst is used to reach WRT_DT at any point
    always_comb begin
        state_next = state; // Prevents state machine from inferring latch
    case (state)
        WRT_DT: 
            if (write_data_done) state_next = RD_WT;
        
        RD_WT: begin
            if (rst) 
                state_next = WRT_DT;
            else if (read_done) 
                state_next = WRT_PT;
        end
        
        WRT_PT: begin
            if (rst) 
                state_next = WRT_DT;
            else if (write_potential_done) 
                state_next = RD_WT;
        end
        
        default: 
            state_next = WRT_DT;
    endcase
end

assign write_data_done      = (write_data_cnt       == NRN_CNT_W'(NRN_CNT-1));
assign read_done            = (read_cnt             == NRN_CNT_W'(NRN_CNT-1));
assign write_potential_done = (write_potential_cnt  == NRN_CNT_W'(NRN_CNT-1));

endmodule
