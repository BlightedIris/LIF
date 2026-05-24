`ifndef SYNAPSE_PKG_SV
`define SYNAPSE_PKG_SV

//keep in mind that we can have concentrations of interconnects to not have a spaghetti junction of place and route
package synapse_pkg;
    parameter int B_DEPTH = 16; //Bumped up for now (should be 13 for log2(4000), but the arithmetic still executes before clamping so logic error possible)

    typedef struct packed { //Advice was to use packed struct ultimately - I'd like to know more about why. Better for data paths 
        logic                       fire;
        logic signed [B_DEPTH-1:0]  weight; // Can be negative to facilitate inhibition
    } synapse_t; //_t added convention - improves declaration clarity in neuron.sv

endpackage

`endif // SYNAPSE_PKG_SV