// TODO read into "packed structure" because of data paths.
`ifndef SYNAPSE_PKG_SV
`define SYNAPSE_PKG_SV
package synapse_pkg;
    parameter int B_DEPTH = 16;
    parameter int MAX_CONNECTIONS = 1000;
    localparam int INDEX_W = (MAX_CONNECTIONS <= 1) ? 1 : $clog2(MAX_CONNECTIONS);
    
    typedef struct packed {
        logic [MAX_CONNECTIONS-1:0][INDEX_W-1:0] indxs;
        logic signed [MAX_CONNECTIONS-1:0][B_DEPTH-1:0] weight;
    } synapse_t;

endpackage
`endif
