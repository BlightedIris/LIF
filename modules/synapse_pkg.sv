// TODO read into "packed structure" because of data paths.
`ifndef SYNAPSE_PKG_SV
`define SYNAPSE_PKG_SV
package synapse_pkg;
    parameter int B_DEPTH = 16;
    parameter int N_CONNECTIONS = 100;

    localparam int INDEX_W = (N_CONNECTIONS <= 1) ? 1 : $clog2(N_CONNECTIONS);

    typedef struct packed { 
        logic [N_CONNECTIONS-1:0][INDEX_W-1:0] indxs;
        logic signed [N_CONNECTIONS-1:0][B_DEPTH-1:0] weight;
    } synapse_t;

endpackage
`endif
