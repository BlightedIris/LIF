`ifndef NEURON_PACKAGE_SV
`define NEURON_PACKAGE_SV
import synapse_pkg::synapse_t;
package neuron_pkg;
    parameter int CONNECTIONS = 10;
    parameter int NEIGHBOURS = 10;

    typedef struct packed {
        int bias;
        int threshold;
        int gate; 
        int decay;
        int refractory_period;
        synapse_pkg::synapse_t [CONNECTIONS-1:0] synapses;
        synapse_pkg::synapse_t [NEIGHBOURS-1:0] inhibitions;
    } neuron_t;
    
endpackage

`endif
