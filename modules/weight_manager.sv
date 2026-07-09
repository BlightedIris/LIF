module weight_manager
#(  
    parameter int HD_W          = 36,                   //BRAM read head width
    parameter int HD_CNT        = 2,                    //BRAM read head count
    parameter int ENT_W         = 22,                   //BRAM entry width
    parameter int LN_CNT        = 2,                    //Number of BRAM blocks used per neuron layer
    parameter int MAX_NRN_CNT   = 1000,                 //Maximum number of neurons for the layer
    parameter int RD_W          = HD_W*HD_CNT*LN_CNT    //Number of bits to read from BRAM in one cycle

)(
    input  logic                        clk,
    input  logic                        rst,
    //input  logic [xxxxx-1:0]            wt_data_in,
    input  logic [MAX_NRN_CNT-1:0]      spk_data_in,

    output logic [RD_W-1:0]             wt_data_out,
    output logic [ENT_W*3-1:0]          nrn_attr

);

    
    logic [RD_W-1:0]        nrn_data;
    logic [RD_W-1:0]        wt_data;

endmodule