`ifndef NEURON_PACKAGE_SV
`define NEURON_PACKAGE_SV
import synapse_pkg::*;
package neuron_pkg;
    parameter int B_DEPTH = 16;
    parameter int CONNECTIONS = 10;

    typedef struct packed {
        int bias;
        int threshold;
        int gate; 
        int decay;
        int refractory_period;
        synapse_t [CONNECTIONS-1:0] synapses;
    } neuron_t;
    
endpackage

`endif 